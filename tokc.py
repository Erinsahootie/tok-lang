#!/usr/bin/env python3
"""tokc — compiler for Tok, a small language for AI authors.

Compiles a Tok source file to RISC-V (RV64IM) assembly with the
source line above each block, then (with --elf) assembles+links it
with clang/ld.lld into a bare-metal ELF for the risky emulator.

    tokc.py prog.tok            -> prog.s   (assembly only)
    tokc.py prog.tok --elf      -> prog.s + prog.elf
    tokc.py prog.tok -o out.elf --elf
    tokc.py prog.tok --target x86_64 --elf --link X11
        (a program using `extern fn` links through clang/libc
        instead of bare ld; --link NAME adds -lNAME, repeatable)

Design notes live in SPEC.md. This file is deliberately one readable
pass per stage: lex -> parse -> check -> emit. No dependencies.
"""
import re, subprocess, sys, os

# ---------------------------------------------------------------- lex
KEYWORDS = {"fn","ret","if","else","for","in","break","continue",
            "true","false","extern","struct","enum","match"}
TWO = ["->","..",":=","==","!=","<=",">=","&&","||","+=","-=","*=","=>"]
ONE = set("(){}[],:;+-*/%<>=!.")
ESC = {"n":"\n","t":"\t","r":"\r","0":"\0","\\":"\\",'"':'"',"'":"'"}

class Err(Exception):
    def __init__(self, msg, line=None):
        super().__init__(f"line {line}: {msg}" if line else msg)

class Tok:
    __slots__=("kind","val","line")
    def __init__(s,kind,val,line): s.kind,s.val,s.line=kind,val,line
    def __repr__(s): return f"<{s.kind} {s.val!r} @{s.line}>"

def lex(src):
    toks=[]; i=0; line=1; n=len(src)
    while i<n:
        c=src[i]
        if c=="\n": line+=1; i+=1; continue
        if c in " \t\r": i+=1; continue
        if src.startswith("//",i):
            while i<n and src[i]!="\n": i+=1
            continue
        if c.isalpha() or c=="_":
            j=i
            while j<n and (src[j].isalnum() or src[j]=="_"): j+=1
            w=src[i:j]
            toks.append(Tok("kw" if w in KEYWORDS else "id",w,line)); i=j; continue
        if c.isdigit():
            j=i
            if src.startswith("0x",i):
                j=i+2
                while j<n and (src[j] in "0123456789abcdefABCDEF_"): j+=1
                v=int(src[i:j].replace("_",""),16)
            else:
                while j<n and (src[j].isdigit() or src[j]=="_"): j+=1
                v=int(src[i:j].replace("_",""))
            toks.append(Tok("int",v,line)); i=j; continue
        if c=='"':
            j=i+1; out=[]
            while j<n and src[j]!='"':
                if src[j]=="\\":
                    if j+1>=n or src[j+1] not in ESC: raise Err("bad escape",line)
                    out.append(ESC[src[j+1]]); j+=2
                else:
                    if src[j]=="\n": raise Err("newline in string",line)
                    out.append(src[j]); j+=1
            if j>=n: raise Err("unterminated string",line)
            toks.append(Tok("str","".join(out),line)); i=j+1; continue
        if c=="'":
            if i+2>=n: raise Err("bad char literal",line)
            if src[i+1]=="\\":
                if src[i+2] not in ESC or i+3>=n or src[i+3]!="'":
                    raise Err("bad char literal",line)
                v=ord(ESC[src[i+2]]); i+=4
            else:
                if src[i+2]!="'": raise Err("char literal is one character",line)
                v=ord(src[i+1]); i+=3
            toks.append(Tok("char",v,line)); continue
        two=src[i:i+2]
        if two in TWO:
            toks.append(Tok("sym",two,line)); i+=2; continue
        if c in ONE:
            toks.append(Tok("sym",c,line)); i+=1; continue
        raise Err(f"unexpected character {c!r}",line)
    toks.append(Tok("eof","",line))
    return toks

# ---------------------------------------------------------------- AST
# Nodes are tuples: (tag, line, ...). Types are strings: "i64","i32",
# "u8","bool","void", or "[]"+elem. Untyped int literal type: "int".

class Parser:
    def __init__(s,toks,src_lines):
        s.toks=toks; s.i=0; s.lines=src_lines
    def peek(s,k=0): return s.toks[min(s.i+k,len(s.toks)-1)]
    def peek_is(s,*vals):
        t=s.peek(); return t.kind in ("sym","kw") and t.val in vals
    def next(s):
        t=s.toks[s.i]; s.i+=1; return t
    def accept(s,val):
        if s.peek().val==val and (s.peek().kind in ("sym","kw")
                                  or val=="_"):
            s.i+=1; return True
        return False
    def expect(s,val):
        t=s.next()
        if t.val!=val: raise Err(f"expected {val!r}, got {t.val!r}",t.line)
        return t
    def expect_id(s):
        t=s.next()
        if t.kind!="id": raise Err(f"expected name, got {t.val!r}",t.line)
        return t

    def parse_program(s):
        fns=[]
        while s.peek().kind!="eof":
            if s.accept(";"): continue
            t=s.peek()
            if t.kind=="id" and s.peek(1).val==":=":
                s.next(); s.next()
                fns.append(("global",t.line,t.val,s.parse_expr()))
            elif t.kind=="kw" and t.val=="extern":
                fns.append(s.parse_fn(extern=True))
            elif t.kind=="kw" and t.val in ("struct","enum"):
                fns.append(s.parse_type_decl())
            else:
                fns.append(s.parse_fn())
        return fns

    def parse_type_decl(s):
        kw=s.next(); name=s.expect_id().val
        s.expect("{"); members=[]
        while not s.accept("}"):
            if s.peek().kind=="eof":
                raise Err(f"unterminated {kw.val} declaration",kw.line)
            m=s.expect_id().val
            if kw.val=="struct":
                s.expect(":"); members.append((m,s.parse_type()))
            elif s.accept("("):
                members.append((m,s.parse_type())); s.expect(")")
            else:
                members.append((m,None))
            if not s.accept(","): s.expect("}"); break
        return (kw.val,kw.line,name,members)

    def parse_type(s):
        if s.accept("["):
            s.expect("]")
            et=s.parse_type()
            if et.startswith("[]"):
                raise Err("nested slices are not in the subset",s.peek().line)
            return "[]"+et
        t=s.expect_id()
        return t.val  # scalar or declared struct/enum; checker validates

    def parse_fn(s,extern=False):
        if extern: s.expect("extern")
        line=s.expect("fn").line
        name=s.expect_id().val
        s.expect("("); params=[]
        if not s.accept(")"):
            while True:
                p=s.expect_id().val; s.expect(":")
                params.append((p,s.parse_type()))
                if s.accept(")"): break
                s.expect(",")
        ret="void"
        if s.accept("->"): ret=s.parse_type()
        io=False
        if s.accept("!"):
            t=s.expect_id()
            if t.val!="io": raise Err(f"unknown effect !{t.val} (only !io)",t.line)
            io=True
        if extern:
            if s.peek_is("{"):
                raise Err("extern fn has no body",line)
            s.accept(";")
            return ("fn",line,name,params,ret,io,None)
        body=s.parse_block()
        return ("fn",line,name,params,ret,io,body)

    def parse_block(s):
        s.expect("{"); stmts=[]
        while not s.accept("}"):
            if s.peek().kind=="eof": raise Err("unterminated block",s.peek().line)
            if s.accept(";"): continue
            stmts.append(s.parse_stmt())
            s.accept(";")
        return stmts

    def parse_stmt(s):
        t=s.peek()
        if t.kind=="kw" and t.val=="ret":
            s.next()
            if s.peek_is("}",";"): return ("ret",t.line,None)
            return ("ret",t.line,s.parse_expr())
        if t.kind=="kw" and t.val=="if":
            s.next(); cond=s.parse_expr(); then=s.parse_block(); els=[]
            if s.accept("else"):
                if s.peek_is("if"): els=[s.parse_stmt()]
                else: els=s.parse_block()
            return ("if",t.line,cond,then,els)
        if t.kind=="kw" and t.val=="for":
            s.next()
            # for x in a..b {} | for x in xs {} | for cond {}
            if s.peek().kind=="id" and s.peek(1).val=="in":
                var=s.next().val; s.next()
                first=s.parse_expr()
                if s.accept(".."):
                    hi=s.parse_expr()
                    return ("forrange",t.line,var,first,hi,s.parse_block())
                return ("forslice",t.line,var,first,s.parse_block())
            cond=s.parse_expr()
            return ("forcond",t.line,cond,s.parse_block())
        if t.kind=="kw" and t.val in ("break","continue"):
            s.next(); return (t.val,t.line)
        # declaration / assignment / expression statement
        if t.kind=="id" and s.peek(1).val==":=":
            s.next(); s.next()
            return ("decl",t.line,t.val,s.parse_expr())
        if t.kind=="id" and s.peek(1).val in ("=","+=","-=","*="):
            s.next(); op=s.next().val
            return ("assign",t.line,("var",t.line,t.val),op,s.parse_expr())
        e=s.parse_expr()
        if s.peek_is("=","+=","-=","*="):
            op=s.next().val
            if e[0] not in ("index","field"):
                raise Err("can only assign to a variable, xs[i] or p.field",t.line)
            return ("assign",t.line,e,op,s.parse_expr())
        return ("expr",t.line,e)

    # expressions, lowest to highest precedence
    def parse_expr(s): return s.parse_or()
    def parse_or(s):
        e=s.parse_and()
        while s.accept("||"): e=("bin",e[1],"||",e,s.parse_and())
        return e
    def parse_and(s):
        e=s.parse_cmp()
        while s.accept("&&"): e=("bin",e[1],"&&",e,s.parse_cmp())
        return e
    def parse_cmp(s):
        e=s.parse_add()
        while s.peek_is("==","!=","<","<=",">",">="):
            op=s.next().val; e=("bin",e[1],op,e,s.parse_add())
        return e
    def parse_add(s):
        e=s.parse_mul()
        while s.peek_is("+","-"):
            op=s.next().val; e=("bin",e[1],op,e,s.parse_mul())
        return e
    def parse_mul(s):
        e=s.parse_unary()
        while s.peek_is("*","/","%"):
            op=s.next().val; e=("bin",e[1],op,e,s.parse_unary())
        return e
    def parse_unary(s):
        t=s.peek()
        if t.kind=="sym" and t.val in ("-","!"):
            s.next(); return ("un",t.line,t.val,s.parse_unary())
        return s.parse_postfix()
    def parse_postfix(s):
        e=s.parse_atom()
        while True:
            if s.accept("["):
                idx=s.parse_expr(); s.expect("]")
                e=("index",e[1],e,idx); continue
            if s.accept("."):
                f=s.expect_id()
                if s.accept("("):
                    args=[]
                    if not s.accept(")"):
                        while True:
                            args.append(s.parse_expr())
                            if s.accept(")"): break
                            s.expect(",")
                    e=("dotcall",e[1],e,f.val,args)
                else:
                    e=("field",e[1],e,f.val)
                continue
            break
        return e

    def parse_match(s,t):
        scrut=s.parse_expr(); s.expect("{"); arms=[]
        while not s.accept("}"):
            if s.peek().kind=="eof": raise Err("unterminated match",t.line)
            if s.accept(";") or s.accept(","): continue
            if s.accept("_"):
                variant=None; binding=None
            else:
                variant=s.expect_id().val; binding=None
                if s.accept("("):
                    if not s.accept("_"): binding=s.expect_id().val
                    s.expect(")")
            s.expect("=>")
            if s.peek_is("{"):
                arms.append((variant,binding,s.parse_block(),True))
            else:
                arms.append((variant,binding,s.parse_expr(),False))
            s.accept(","); s.accept(";")
        return ("match",t.line,scrut,arms)
    def parse_atom(s):
        t=s.next()
        if t.kind=="int": return ("int",t.line,t.val)
        if t.kind=="char": return ("char",t.line,t.val)
        if t.kind=="str": return ("str",t.line,t.val)
        if t.kind=="kw" and t.val=="true": return ("bool",t.line,True)
        if t.kind=="kw" and t.val=="false": return ("bool",t.line,False)
        if t.kind=="kw" and t.val=="match": return s.parse_match(t)
        if t.kind=="sym" and t.val=="(":
            e=s.parse_expr(); s.expect(")"); return e
        if t.kind=="sym" and t.val=="[":
            elems=[]
            if not s.accept("]"):
                while True:
                    elems.append(s.parse_expr())
                    if s.accept("]"): break
                    s.expect(",")
            return ("array",t.line,elems)
        if t.kind=="id":
            # struct literal Name{field: expr, ...} (lookahead so a
            # following block is never swallowed)
            if s.peek_is("{") and s.peek(1).kind=="id" and \
               s.peek(2).val==":":
                s.next(); fields=[]
                while True:
                    fname=s.expect_id().val; s.expect(":")
                    fields.append((fname,s.parse_expr()))
                    if s.accept("}"): break
                    s.expect(",")
                    if s.accept("}"): break
                return ("structlit",t.line,t.val,fields)
            if s.accept("("):
                args=[]
                if not s.accept(")"):
                    while True:
                        args.append(s.parse_expr())
                        if s.accept(")"): break
                        s.expect(",")
                return ("call",t.line,t.val,args)
            return ("var",t.line,t.val)
        raise Err(f"unexpected {t.val!r}",t.line)

# ---------------------------------------------------------------- check
INTS={"i64","i32","u8"}
RANGES={"u8":(0,255),"i32":(-2**31,2**31-1),"i64":(-2**63,2**63-1)}
BUILTINS={"print","eprint","len","alloc","sub","readfile","writefile",
          "nargs","arg","exit","addr","arena_mark","arena_reset"}

def is_slice(t): return t.startswith("[]")
def elem(t): return t[2:]

SCALARS={"i64","i32","u8","bool"}
def build_types(fns):
    """Declared struct/enum types with C-compatible layout:
    natural alignment, fields in declaration order, padded;
    enum = i64 tag at 0, payload at 8, sized to max variant."""
    types={}
    for f in fns:
        if f[0] not in ("struct","enum"): continue
        if f[2] in types or f[2] in SCALARS or f[2] in BUILTINS:
            raise Err(f"duplicate type {f[2]}",f[1])
        if not f[3]:
            raise Err(f"{f[0]} {f[2]} needs at least one "
                      f"{'field' if f[0]=='struct' else 'variant'}",f[1])
        seen=set()
        for m,_ in f[3]:
            if m in seen: raise Err(f"duplicate member {m} in {f[2]}",f[1])
            seen.add(m)
        types[f[2]]={"kind":f[0],"line":f[1],"members":f[3],
                     "size":None,"align":None,"offsets":{},"tags":{}}
    def known(t,line):
        if t in SCALARS: return
        if is_slice(t):
            if is_slice(elem(t)):
                raise Err("nested slices are not in the subset",line)
            known(elem(t),line); return
        if t not in types:
            raise Err(f"unknown type {t!r} (i64 i32 u8 bool []T "
                      f"or a declared struct/enum)",line)
    for name,info in types.items():
        for m,mt in info["members"]:
            if mt is not None: known(mt,info["line"])
    def size_align(t,stack,line):
        if t=="i64": return 8,8
        if t=="i32": return 4,4
        if t in ("u8","bool"): return 1,1
        if is_slice(t): return 16,8
        info=types[t]
        if info["size"] is not None:
            return info["size"],info["align"]
        if t in stack:
            raise Err(f"{t} contains itself by value "
                      f"(use a slice for recursion)",line)
        stack=stack+(t,)
        if info["kind"]=="struct":
            off=0; align=1
            for m,mt in info["members"]:
                ms,ma=size_align(mt,stack,info["line"])
                off=(off+ma-1)//ma*ma
                info["offsets"][m]=off; off+=ms; align=max(align,ma)
            size=(off+align-1)//align*align
        else:
            align=8; payload=0
            for i,(m,mt) in enumerate(info["members"]):
                info["tags"][m]=i
                if mt is not None:
                    ms,ma=size_align(mt,stack,info["line"])
                    payload=max(payload,ms)
            size=(8+payload+7)//8*8
        info["size"],info["align"]=size,align
        return size,align
    for name,info in types.items():
        size_align(name,(),info["line"])
    return types

def is_agg(t,types): return t in types
def type_size(t,types):
    if t in types: return types[t]["size"]
    return {"i64":8,"i32":4,"u8":1,"bool":1}.get(t,16 if is_slice(t) else 8)
def type_align(t,types):
    if t in types: return types[t]["align"]
    return {"i64":8,"i32":4,"u8":1,"bool":1}.get(t,8)
def reg_slots(t,types):
    """Argument registers for a value: scalar 1, slice 2,
    aggregate <=16 bytes 2 (like a slice), >16 one hidden pointer."""
    if is_slice(t): return 2
    if is_agg(t,types): return 2 if types[t]["size"]<=16 else 1
    return 1

class Checker:
    def __init__(s,fns):
        s.types=build_types(fns)
        s.fns={}; s.globals=[]; s.global_types={}
        for f in fns:
            if f[0] in ("struct","enum"): continue
            if f[2] in BUILTINS: raise Err(f"{f[2]} is a builtin name",f[1])
            if f[2].startswith("__"):
                raise Err(f"{f[2]}: names starting __ are reserved",f[1])
            if f[0]=="global":
                if any(g[2]==f[2] for g in s.globals):
                    raise Err(f"duplicate global {f[2]}",f[1])
                s.globals.append(f); continue
            if f[2] in s.fns: raise Err(f"duplicate function {f[2]}",f[1])
            s.fns[f[2]]=f
        for g in s.globals:
            if g[2] in s.fns:
                raise Err(f"{g[2]} is both a global and a function",g[1])
            if g[2] in s.types:
                raise Err(f"{g[2]} is both a global and a type",g[1])
        for name in s.fns:
            if name in s.types:
                raise Err(f"{name} is both a function and a type",
                          s.fns[name][1])
        if "main" not in s.fns: raise Err("no main function")
        m=s.fns["main"]
        if m[3]: raise Err("main takes no arguments",m[1])
        if m[4] not in ("void","i64","i32"):
            raise Err("main must return void, i64 or i32",m[1])
        for f in s.fns.values():
            for pn,pt in f[3]: s._known(pt,f[1])
            if f[4]!="void": s._known(f[4],f[1])
        for f in s.fns.values():
            if f[6] is None:  # extern fn
                if f[2]=="main":
                    raise Err("main cannot be extern",f[1])
                if is_slice(f[4]):
                    raise Err("extern fn cannot return a slice "
                              "(C struct-return ABI differs); "
                              "return i64 and use addr/a buffer",f[1])
                if is_agg(f[4],s.types) or \
                   any(is_agg(pt,s.types) for _,pt in f[3]):
                    raise Err("extern fn cannot take or return a "
                              "struct/enum by value; pass addr(p) "
                              "as i64 (C pointer)",f[1])

    def run(s):
        # global initialisers run in order, before main; each may use
        # earlier globals and any function. Treated as !io context.
        for g in s.globals:
            s.fn=("fn",g[1],"<global>",[],"void",True,[])
            s.scopes=[s.global_types]; s.loop=0
            ty=s.expr(g[3])
            if ty=="int": ty="i64"
            if ty=="void": raise Err("cannot store void",g[1])
            s.global_types[g[2]]=ty
        for f in s.fns.values():
            if f[6] is None: continue  # extern fn: no body to check
            s.fn=f; s.scopes=[dict(s.global_types),{}]
            for name,ty in f[3]:
                # a parameter may shadow a global (locals may too);
                # only another parameter is a duplicate
                if name in s.scopes[1]: raise Err(f"duplicate parameter {name}",f[1])
                s.scopes[1][name]=ty
            s.loop=0
            s.block(f[6])
            if f[4]!="void" and not s.always_returns(f[6]):
                raise Err(f"{f[2]} may reach its end without ret",f[1])

    def always_returns(s,stmts):
        return any(st[0]=="ret" or
                   (st[0]=="if" and st[4] and s.always_returns(st[3])
                    and s.always_returns(st[4])) for st in stmts)

    def lookup(s,name,line):
        for sc in reversed(s.scopes):
            if name in sc: return sc[name]
        raise Err(f"unknown variable {name}",line)

    def block(s,stmts):
        s.scopes.append({})
        for st in stmts: s.stmt(st)
        s.scopes.pop()

    def fits(s,ty,expr,line,what):
        """expr type must equal ty; untyped int literal may adapt if in range."""
        t=s.expr(expr)
        if t=="int":
            if ty not in INTS: raise Err(f"{what}: integer literal is not {ty}",line)
            v=None
            if expr[0]=="int": v=expr[2]
            elif expr[0]=="un" and expr[2]=="-" and expr[3][0]=="int":
                v=-expr[3][2]
            if v is not None:
                lo,hi=RANGES[ty]
                if not lo<=v<=hi:
                    raise Err(f"{what}: {v} does not fit in {ty}",line)
            return ty
        if t!=ty:
            raise Err(f"{what}: expected {ty}, got {t} "
                      f"(no implicit conversion; write {ty}(x))",line)
        return ty

    def _literal_fits(s,ty,expr,line):
        v=None
        if expr[0]=="int": v=expr[2]
        elif expr[0]=="un" and expr[2]=="-" and expr[3][0]=="int":
            v=-expr[3][2]
        if v is not None:
            lo,hi=RANGES[ty]
            if not lo<=v<=hi:
                raise Err(f"{v} does not fit in {ty} "
                          f"(write {ty}({v}) to wrap explicitly)",line)

    def _known(s,t,line):
        if t in SCALARS: return
        if is_slice(t):
            if is_slice(elem(t)):
                raise Err("nested slices are not in the subset",line)
            s._known(elem(t),line); return
        if t not in s.types:
            raise Err(f"unknown type {t!r}",line)

    def stmt(s,st):
        tag,line=st[0],st[1]
        if tag=="decl":
            ty=s.expr(st[3])
            if ty=="int": ty="i64"
            if ty=="void": raise Err("cannot store void",line)
            if st[2] in s.scopes[-1]:
                raise Err(f"{st[2]} already declared in this scope",line)
            s.scopes[-1][st[2]]=ty; st_ty=ty
            return
        if tag=="assign":
            target,op,val=st[2],st[3],st[4]
            if target[0]=="var":
                ty=s.lookup(target[2],line)
            else:
                ty=s.expr(target)
            if op=="=":
                s.fits(ty,val,line,"assignment")
            else:
                if ty not in INTS: raise Err(f"{op} needs an integer, got {ty}",line)
                s.fits(ty,val,line,"assignment")
            return
        if tag=="ret":
            want=s.fn[4]
            if want=="void":
                if st[2] is not None: raise Err("void function returns a value",line)
            else:
                if st[2] is None: raise Err(f"ret needs a {want} value",line)
                s.fits(want,st[2],line,"ret")
            return
        if tag=="if":
            if s.expr(st[2])!="bool": raise Err("if condition must be bool",line)
            s.block(st[3]); s.block(st[4]); return
        if tag=="forrange":
            s.fits("i64",st[3],line,"range start")
            s.fits("i64",st[4],line,"range end")
            s.scopes.append({st[2]:"i64"}); s.loop+=1
            for x in st[5]: s.stmt(x)
            s.loop-=1; s.scopes.pop(); return
        if tag=="forslice":
            t=s.expr(st[3])
            if not is_slice(t): raise Err(f"for-in needs a slice, got {t}",line)
            s.scopes.append({st[2]:elem(t)}); s.loop+=1
            for x in st[4]: s.stmt(x)
            s.loop-=1; s.scopes.pop(); return
        if tag=="forcond":
            if s.expr(st[2])!="bool": raise Err("for condition must be bool",line)
            s.loop+=1; s.block(st[3]); s.loop-=1; return
        if tag in ("break","continue"):
            if not s.loop: raise Err(f"{tag} outside a loop",line)
            return
        if tag=="expr":
            if st[2][0]=="match":
                s.match(st[2],statement=True); return
            s.expr(st[2]); return
        raise Err(f"internal: bad statement {tag}",line)

    def match(s,e,statement=False):
        line,scrut,arms=e[1],e[2],e[3]
        st=s.expr(scrut)
        if st not in s.types or s.types[st]["kind"]!="enum":
            raise Err(f"match needs an enum value, got {st}",line)
        info=s.types[st]; variants=dict(info["members"])
        seen=set(); wildcard=False; result=None
        for ai,(variant,binding,body,is_block) in enumerate(arms):
            if variant is None:
                if ai!=len(arms)-1:
                    raise Err("match _ arm must be last",line)
                wildcard=True; payload=None
            else:
                if variant not in variants:
                    raise Err(f"{st} has no variant {variant}",line)
                if variant in seen:
                    raise Err(f"duplicate match arm {variant}",line)
                seen.add(variant); payload=variants[variant]
                if binding is not None and payload is None:
                    raise Err(f"variant {variant} has no payload "
                              f"to bind",line)
            s.scopes.append({})
            if binding is not None:
                s.scopes[-1][binding]=payload
            if is_block:
                if not statement:
                    raise Err("match with block arms is a statement, "
                              "not an expression",line)
                s.scopes.append({})
                for x in body: s.stmt(x)
                s.scopes.pop()
                bt="void"
            else:
                if statement:
                    bt=s.expr(body)
                else:
                    bt=s.expr(body)
                    if result is None:
                        result="i64" if bt=="int" else bt
                    elif bt=="int":
                        if result not in INTS:
                            raise Err("match arms have different types",line)
                        s._literal_fits(result,body,line)
                    elif result=="int":
                        result=bt
                    elif bt!=result:
                        raise Err(f"match arms differ: {result} vs {bt}",
                                  line)
            s.scopes.pop()
        missing=[v for v in variants if v not in seen]
        if missing and not wildcard:
            raise Err(f"match on {st} is not exhaustive: "
                      f"missing {', '.join(missing)} "
                      f"(or add a _ arm)",line)
        return result if result is not None else "void"

    def expr(s,e):
        tag,line=e[0],e[1]
        if tag=="int": return "int"
        if tag=="char": return "u8"
        if tag=="str": return "[]u8"
        if tag=="bool": return "bool"
        if tag=="var": return s.lookup(e[2],line)
        if tag=="array":
            if not e[2]: raise Err("empty array literal has no element type",line)
            t=s.expr(e[2][0])
            if is_slice(t):
                raise Err("nested slices are not in the subset "
                          "(array of slices)",line)
            if t=="int": t="i64"
            for x in e[2][1:]: s.fits(t,x,line,"array element")
            return "[]"+t
        if tag=="field":
            base,name=e[2],e[3]
            if base[0]=="var" and base[2] in s.types:
                info=s.types[base[2]]
                if info["kind"]!="enum":
                    raise Err(f"{base[2]} is a struct; write "
                              f"{base[2]}{{...}} to construct it",line)
                variants=dict(info["members"])
                if name not in variants:
                    raise Err(f"{base[2]} has no variant {name}",line)
                if variants[name] is not None:
                    raise Err(f"variant {name} needs a payload: "
                              f"{base[2]}.{name}(value)",line)
                return base[2]
            bt=s.expr(base)
            if bt not in s.types or s.types[bt]["kind"]!="struct":
                raise Err(f"field access on {bt}, not a struct",line)
            fields=dict(s.types[bt]["members"])
            if name not in fields:
                raise Err(f"{bt} has no field {name}",line)
            return fields[name]
        if tag=="dotcall":
            base,name,args=e[2],e[3],e[4]
            if base[0]!="var" or base[2] not in s.types or \
               s.types[base[2]]["kind"]!="enum":
                raise Err("only Enum.Variant(value) construction "
                          "uses this form",line)
            variants=dict(s.types[base[2]]["members"])
            if name not in variants:
                raise Err(f"{base[2]} has no variant {name}",line)
            if variants[name] is None:
                raise Err(f"variant {name} has no payload: "
                          f"write {base[2]}.{name}",line)
            if len(args)!=1:
                raise Err(f"variant {name} takes one payload",line)
            s.fits(variants[name],args[0],line,f"{name} payload")
            return base[2]
        if tag=="structlit":
            name,fields=e[2],e[3]
            if name not in s.types or s.types[name]["kind"]!="struct":
                raise Err(f"{name} is not a struct type",line)
            want=dict(s.types[name]["members"]); seen=set()
            for fname,fexpr in fields:
                if fname not in want:
                    raise Err(f"{name} has no field {fname}",line)
                if fname in seen:
                    raise Err(f"duplicate field {fname} in {name} literal",
                              line)
                seen.add(fname)
                s.fits(want[fname],fexpr,line,f"field {fname}")
            missing=[f for f in want if f not in seen]
            if missing:
                raise Err(f"{name} literal is missing field(s) "
                          f"{', '.join(missing)}",line)
            return name
        if tag=="match":
            return s.match(e)
        if tag=="index":
            t=s.expr(e[2])
            if not is_slice(t): raise Err(f"indexing a {t}, not a slice",line)
            s.fits("i64",e[3],line,"index")
            return elem(t)
        if tag=="un":
            t=s.expr(e[3])
            if e[2]=="-":
                if t=="int": return "int"
                if t not in ("i64","i32"): raise Err(f"- needs i64/i32, got {t}",line)
                return t
            if t!="bool": raise Err(f"! needs bool, got {t}",line)
            return "bool"
        if tag=="bin":
            op=e[2]
            if op in ("&&","||"):
                if s.expr(e[3])!="bool" or s.expr(e[4])!="bool":
                    raise Err(f"{op} needs bool operands",line)
                return "bool"
            lt,rt=s.expr(e[3]),s.expr(e[4])
            if lt=="int" and rt in INTS:
                s._literal_fits(rt,e[3],line); lt=rt
            if rt=="int" and lt in INTS:
                s._literal_fits(lt,e[4],line); rt=lt
            if lt=="int" and rt=="int": lt=rt="i64"
            if lt!=rt:
                raise Err(f"{op}: {lt} and {rt} differ "
                          f"(no implicit conversion; write {lt}(x))",line)
            if op in ("+","-","*","/","%"):
                if lt not in INTS: raise Err(f"{op} needs integers, got {lt}",line)
                return lt
            if lt not in INTS and lt!="bool":
                raise Err(f"{op} cannot compare {lt}",line)
            return "bool"
        if tag=="call":
            name,args=e[2],e[3]
            if name in INTS:  # explicit conversion i64(x)
                if len(args)!=1: raise Err(f"{name}(x) takes one argument",line)
                t=s.expr(args[0])
                if t not in INTS and t!="int":
                    raise Err(f"cannot convert {t} to {name}",line)
                return name
            if name=="addr":
                if len(args)!=1:
                    raise Err("addr(x) takes one argument",line)
                a=args[0]
                if a[0] in ("field","index"):
                    s.expr(a); return "i64"
                t=s.expr(a)
                if is_slice(t) or is_agg(t,s.types):
                    return "i64"
                raise Err("addr(x) needs a slice, struct/enum, "
                          "field or element",line)
            if name=="len":
                if len(args)!=1 or not is_slice(s.expr(args[0])):
                    raise Err("len(xs) takes one slice",line)
                return "i64"
            if name=="sub":
                if len(args)!=3: raise Err("sub(xs, lo, hi) takes three arguments",line)
                t=s.expr(args[0])
                if not is_slice(t): raise Err(f"sub needs a slice, got {t}",line)
                s.fits("i64",args[1],line,"sub start")
                s.fits("i64",args[2],line,"sub end")
                return t
            if name=="alloc":
                # alloc(u8, n): first argument names the element type
                if len(args)!=2 or args[0][0]!="var" or \
                   (args[0][2] not in INTS|{"bool"} and
                    args[0][2] not in s.types):
                    raise Err("alloc is written alloc(T, n), T = "
                              "i64/i32/u8/bool or a struct/enum",line)
                s.fits("i64",args[1],line,"alloc count")
                return "[]"+args[0][2]
            if name=="arena_mark":
                if args: raise Err("arena_mark() takes no arguments",line)
                return "i64"
            if name=="arena_reset":
                if len(args)!=1:
                    raise Err("arena_reset(mark) takes one argument",line)
                s.fits("i64",args[0],line,"arena_reset mark")
                return "void"
            if name in ("print","eprint"):
                if not s.fn[5]:
                    raise Err(f"{name} needs !io on the function signature",line)
                if len(args)!=1: raise Err(f"{name}(x) takes one argument",line)
                t=s.expr(args[0])
                if t not in INTS and t not in ("bool","[]u8","int"):
                    raise Err(f"{name} cannot print {t}",line)
                return "void"
            if name in ("readfile","writefile","nargs","arg","exit"):
                if not s.fn[5]:
                    raise Err(f"{name} needs !io on the function signature",line)
                if name=="nargs":
                    if args: raise Err("nargs() takes no arguments",line)
                    return "i64"
                if name=="arg":
                    if len(args)!=1: raise Err("arg(n) takes one argument",line)
                    s.fits("i64",args[0],line,"arg index")
                    return "[]u8"
                if name=="exit":
                    if len(args)!=1: raise Err("exit(code) takes one argument",line)
                    s.fits("i64",args[0],line,"exit code")
                    return "void"
                if name=="readfile":
                    if len(args)!=1: raise Err("readfile(path) takes one argument",line)
                    s.fits("[]u8",args[0],line,"readfile path")
                    return "[]u8"
                if len(args)!=2:
                    raise Err("writefile(path, data) takes two arguments",line)
                s.fits("[]u8",args[0],line,"writefile path")
                s.fits("[]u8",args[1],line,"writefile data")
                return "bool"
            if name not in s.fns: raise Err(f"unknown function {name}",line)
            f=s.fns[name]
            if f[5] and not s.fn[5]:
                raise Err(f"{name} has !io; caller {s.fn[2]} must declare !io",line)
            if len(args)!=len(f[3]):
                raise Err(f"{name} takes {len(f[3])} arguments, got {len(args)}",line)
            for a,(pn,pt) in zip(args,f[3]):
                s.fits(pt,a,line,f"argument {pn}")
            return f[4]
        raise Err(f"internal: bad expression {tag}",line)

# ---------------------------------------------------------------- emit
# One shared walk, two targets. Value invariant: scalar in the primary
# register (a0 / rax), i32 sign-extended, u8 zero-extended, bool 0/1;
# a slice is (ptr, len) in (primary, secondary) = (a0,a1) / (rax,rdx).
ESIZE={"i64":8,"i32":4,"u8":1,"bool":1}
MSGS={"bounds":"trap: index out of bounds\n",
      "div0":"trap: division by zero\n",
      "alloc":"trap: arena exhausted\n",
      "arena":"trap: bad arena mark\n",
      "true":"true","false":"false"}

class Target:
    name="?"
    argregs=[]
    def __init__(s): s.out=[]
    def e(s,line=""): s.out.append(line)
    def comment(s,text): s.e(f"# {text}")

class RiscV(Target):
    name="riscv64"; argregs=[f"a{i}" for i in range(8)]
    def push(s): s.e("  addi sp, sp, -16"); s.e("  sd a0, 0(sp)")
    def push2(s): s.e("  addi sp, sp, -16"); s.e("  sd a1, 0(sp)")
    def pop(s,r): s.e(f"  ld {r}, 0(sp)"); s.e("  addi sp, sp, 16")
    def const(s,v): s.e(f"  li a0, {v}")
    def mov(s,d,src):
        if d!=src: s.e(f"  mv {d}, {src}")
    def load_local(s,off):
        if isinstance(off,tuple) and off[0]=="r": s.e(f"  mv a0, {off[1]}")
        elif isinstance(off,tuple):
            s.e(f"  la t0, __g_{off[1]}"); s.e("  ld a0, 0(t0)")
        else: s.e(f"  ld a0, {off}(s0)")
    def load_local2(s,off):  # second half of a slice slot/global
        if isinstance(off,tuple):
            s.e(f"  la t0, __g_{off[1]}"); s.e("  ld a1, 8(t0)")
        else: s.e(f"  ld a1, {off+8}(s0)")
    def store_local(s,off):
        if isinstance(off,tuple) and off[0]=="r": s.e(f"  mv {off[1]}, a0")
        elif isinstance(off,tuple):
            s.e(f"  la t0, __g_{off[1]}"); s.e("  sd a0, 0(t0)")
        else: s.e(f"  sd a0, {off}(s0)")
    def store_local2(s,off):
        if isinstance(off,tuple):
            s.e(f"  la t0, __g_{off[1]}"); s.e("  sd a1, 8(t0)")
        else: s.e(f"  sd a1, {off+8}(s0)")
    def store_secondary(s,off): s.e(f"  sd a1, {off}(s0)")
    def jmp(s,l): s.e(f"  j {l}")
    def jmp_false(s,l): s.e(f"  beqz a0, {l}")
    def call(s,name): s.e(f"  call {name}")
    def label(s,l): s.e(f"{l}:")

class X86(Target):
    name="x86_64"; argregs=["rdi","rsi","rdx","rcx","r8","r9"]
    def push(s): s.e("  push rax")
    def push2(s): s.e("  push rdx")
    def pop(s,r): s.e(f"  pop {r}")
    def const(s,v): s.e(f"  mov rax, {v}")
    def mov(s,d,src):
        if d!=src: s.e(f"  mov {d}, {src}")
    def load_local(s,off):
        if isinstance(off,tuple) and off[0]=="r": s.e(f"  mov rax, {off[1]}")
        elif isinstance(off,tuple): s.e(f"  mov rax, [rip+__g_{off[1]}]")
        else: s.e(f"  mov rax, [rbp{off:+d}]")
    def load_local2(s,off):
        if isinstance(off,tuple): s.e(f"  mov rdx, [rip+__g_{off[1]}+8]")
        else: s.e(f"  mov rdx, [rbp{off+8:+d}]")
    def store_local(s,off):
        if isinstance(off,tuple) and off[0]=="r": s.e(f"  mov {off[1]}, rax")
        elif isinstance(off,tuple): s.e(f"  mov [rip+__g_{off[1]}], rax")
        else: s.e(f"  mov [rbp{off:+d}], rax")
    def store_local2(s,off):
        if isinstance(off,tuple): s.e(f"  mov [rip+__g_{off[1]}+8], rdx")
        else: s.e(f"  mov [rbp{off+8:+d}], rdx")
    def store_secondary(s,off): s.e(f"  mov [rbp{off:+d}], rdx")
    def jmp(s,l): s.e(f"  jmp {l}")
    def jmp_false(s,l): s.e("  test rax, rax"); s.e(f"  jz {l}")
    def call(s,name): s.e(f"  call {name}")
    def label(s,l): s.e(f"{l}:")

class Gen:
    def __init__(s,fns,target,src_lines,opt=True):
        s.opt=opt; s.proven=[]
        s.types=build_types(fns)
        s.fns={f[2]:f for f in fns if f[0]=="fn"}
        s.globals=[f for f in fns if f[0]=="global"]
        s.global_types={}
        s.t=target; s.lines=src_lines
        s.has_extern=any(f[6] is None for f in s.fns.values())
        s.strings=[]; s.label_n=0; s.loops=[]
    def new_label(s,p="L"):
        s.label_n+=1; return f".L{p}{s.label_n}"
    def src_comment(s,line):
        if 1<=line<=len(s.lines):
            s.t.comment(f"tok line {line}: {s.lines[line-1].strip()[:90]}")

    def esize(s,ty): return type_size(ty,s.types)
    def is_agg(s,ty): return is_agg(ty,s.types)
    def lea_slot(s,off):
        """primary = address of a local slot / global"""
        t=s.t
        if isinstance(off,tuple):
            if t.name=="riscv64": t.e(f"  la a0, __g_{off[1]}")
            else: t.e(f"  lea rax, [rip+__g_{off[1]}]")
        elif t.name=="riscv64": t.e(f"  addi a0, s0, {off}")
        else: t.e(f"  lea rax, [rbp{off:+d}]")
    def copy_mem(s,size):
        """copy size bytes: dst primary, src pushed on stack.
        Leaves primary = dst."""
        t=s.t
        if t.name=="riscv64":
            t.pop("t1")
            for off in range(0,size,8):
                t.e(f"  ld t2, {off}(t1)"); t.e(f"  sd t2, {off}(a0)")
            for off in range(size//8*8,size):
                t.e(f"  lbu t2, {off}(t1)"); t.e(f"  sb t2, {off}(a0)")
        else:
            t.pop("rcx")
            for off in range(0,size,8):
                t.e(f"  mov rdx, [rcx+{off}]")
                t.e(f"  mov [rax+{off}], rdx")
            for off in range(size//8*8,size):
                t.e(f"  mov dl, [rcx+{off}]")
                t.e(f"  mov [rax+{off}], dl")
    def store_at(s,ty):
        """store primary (scalar/slice/agg ptr) at address pushed
        on stack; leaves primary = value/ptr as before for agg."""
        t=s.t; size=s.esize(ty)
        if is_agg(ty,s.types):
            # primary=src ptr, stack=dst
            t.push()          # src
            if t.name=="riscv64": t.e("  ld a0, 16(sp)")
            else: t.e("  mov rax, [rsp+8]")
            s.copy_mem(size)  # pops src, primary=dst
            t.e("  addi sp, sp, 16" if t.name=="riscv64"
                else "  add rsp, 8")  # drop pushed dst
            return
        if is_slice(ty):
            if t.name=="riscv64":
                t.pop("t0"); t.e("  sd a0, 0(t0)"); t.e("  sd a1, 8(t0)")
            else:
                t.pop("rcx"); t.e("  mov [rcx], rax")
                t.e("  mov [rcx+8], rdx")
            return
        if t.name=="riscv64":
            t.pop("t0")
            t.e({8:"  sd a0, 0(t0)",4:"  sw a0, 0(t0)",
                 1:"  sb a0, 0(t0)"}[size])
        else:
            t.pop("rcx")
            if size==8: t.e("  mov [rcx], rax")
            elif size==4: t.e("  mov [rcx], eax")
            else: t.e("  mov [rcx], al")
    def rotate_store(s,ty):
        """primary=dst addr, stack=value (push, plus push2 if
        slice). Stores value at dst."""
        t=s.t
        if is_slice(ty):
            if t.name=="riscv64":
                t.e("  ld t0, 16(sp)"); t.e("  ld t1, 0(sp)")
                t.e("  sd a0, 16(sp)"); t.e("  mv a1, t1")
                t.e("  mv a0, t0"); t.e("  addi sp, sp, 16")
            else:
                t.e("  mov rcx, [rsp+8]"); t.e("  mov rdx, [rsp]")
                t.e("  mov [rsp+8], rax"); t.e("  mov rax, rcx")
                t.e("  add rsp, 8")
        else:
            if t.name=="riscv64":
                t.e("  ld t0, 0(sp)"); t.e("  sd a0, 0(sp)")
                t.e("  mv a0, t0")
            else:
                t.e("  xchg rax, [rsp]")
        s.store_at(ty)
    def load_at(s,ty):
        """primary = address; load scalar/slice, agg stays ptr"""
        t=s.t
        if is_agg(ty,s.types): return
        if is_slice(ty):
            if t.name=="riscv64":
                t.e("  ld a1, 8(a0)"); t.e("  ld a0, 0(a0)")
            else:
                t.e("  mov rdx, [rax+8]"); t.e("  mov rax, [rax]")
            return
        size=s.esize(ty)
        if t.name=="riscv64":
            t.e({8:"  ld a0, 0(a0)",4:"  lw a0, 0(a0)",
                 1:"  lbu a0, 0(a0)"}[size])
        else:
            if size==8: t.e("  mov rax, [rax]")
            elif size==4: t.e("  movsxd rax, dword ptr [rax]")
            else: t.e("  movzx rax, byte ptr [rax]")

    # ---- frame layout: one distinct slot per declaration, no reuse.
    # Predictable over compact: slot numbers follow source order.
    CALLEE={"riscv64":["s1","s2","s3","s4","s5","s6"],
            "x86_64":["rbx","r12","r13","r14","r15"]}
    def layout(s,fn):
        s.slots={}; s.next_off=16
        s.free_regs=list(s.CALLEE[s.t.name]) if s.opt else []
        s.used_regs=[]
        def scalar_slot():
            if s.free_regs:
                r=s.free_regs.pop(0); s.used_regs.append(r); return ("r",r)
            return alloc_slot()
        def alloc_slot(nbytes=8):
            s.next_off+=nbytes; return -s.next_off
        def slot_for(ty):
            if is_slice(ty): return alloc_slot(16)
            if is_agg(ty,s.types):
                return alloc_slot((s.esize(ty)+7)//8*8)
            return scalar_slot()
        def walk_expr(e,env):
            if not isinstance(e,tuple): return
            if e[0] in ("structlit","variant","dotcall","match"):
                s.temp_slots[id(e)]=alloc_slot()
            if e[0]=="call" and e[2] in s.fns and \
               is_agg(s.fns[e[2]][4],s.types):
                s.temp_slots[id(e)]=alloc_slot()
            if e[0]=="match":
                walk_expr(e[2],env)
                scrut_ty=s.type_of(e[2],env)
                variants=dict(s.types[scrut_ty]["members"]) \
                    if scrut_ty in s.types else {}
                for arm in e[3]:
                    aenv=dict(env)
                    if arm[1] is not None:
                        pty=variants.get(arm[0],"i64")
                        s.arm_slots[id(arm)]=slot_for(pty)
                        aenv[arm[1]]=pty
                    if arm[3]: walk(arm[2],aenv)
                    else: walk_expr(arm[2],aenv)
                return
            def rec(x):
                if isinstance(x,tuple):
                    if x and isinstance(x[0],str) and len(x)==2 and \
                       isinstance(x[1],tuple):
                        walk_expr(x[1],env)   # structlit field pair
                    else:
                        walk_expr(x,env)
                elif isinstance(x,list):
                    for y in x: rec(y)
            for x in e[2:]: rec(x)
        def walk(stmts,env):
            for st in stmts:
                tag=st[0]
                for x in st[2:]:
                    if isinstance(x,tuple): walk_expr(x,env)
                if tag=="decl":
                    ty=s.type_of(st[3],env)
                    if ty=="int": ty="i64"
                    s.slots[id(st)]=slot_for(ty)
                    env=dict(env); env[st[2]]=ty
                elif tag=="forrange":
                    s.slots[id(st)]=(scalar_slot(),alloc_slot(),alloc_slot())
                    walk(st[-1],dict(env,**{st[2]:"i64"}))
                elif tag=="forslice":
                    et=elem(s.type_of(st[3],env))
                    s.slots[id(st)]=(alloc_slot(),alloc_slot(),alloc_slot(),
                                     slot_for(et))
                    walk(st[-1],dict(env,**{st[2]:et}))
                elif tag=="if": walk(st[3],env); walk(st[4],env)
                elif tag=="forcond": walk(st[3],env)
        # params first
        s.temp_slots={}; s.arm_slots={}
        # hidden sret pointer slot for >16-byte aggregate return
        s.sret_slot=alloc_slot() if is_agg(fn[4],s.types) and \
            s.esize(fn[4])>16 else None
        s.param_slots={}
        for name,ty in fn[3]:
            if is_slice(ty): s.param_slots[name]=alloc_slot(16)
            elif is_agg(ty,s.types):
                s.param_slots[name]=alloc_slot((s.esize(ty)+7)//8*8)
            else: s.param_slots[name]=scalar_slot()
        walk(fn[6],{**s.global_types,**dict(fn[3])})
        # hidden temps for array literals / index stores: 4 spare slots
        s.temps=[alloc_slot() for _ in range(4)]
        s.save_slots={r:alloc_slot() for r in s.used_regs}
        s.frame=(s.next_off+31)//16*16
        return s.frame

    def env_types(s,fn):
        # name->type for params; decl types are (re)derived during walk
        return dict(fn[3])

    def type_of(s,e,env):
        tag=e[0]
        if tag=="int": return "int"
        if tag=="char": return "u8"
        if tag=="str": return "[]u8"
        if tag=="bool": return "bool"
        if tag=="var": return env[e[2]]
        if tag=="array":
            t=s.type_of(e[2][0],env); return "[]"+("i64" if t=="int" else t)
        if tag=="index": return elem(s.type_of(e[2],env))
        if tag=="field":
            if e[2][0]=="var" and e[2][2] in s.types:
                return e[2][2]
            bt=s.type_of(e[2],env)
            return dict(s.types[bt]["members"])[e[3]]
        if tag=="dotcall": return e[2][2]
        if tag=="structlit": return e[2]
        if tag=="match":
            for arm in e[3]:
                if not arm[3]:
                    aenv=dict(env)
                    st=s.type_of(e[2],env)
                    if arm[1] is not None and st in s.types:
                        aenv[arm[1]]=dict(
                            s.types[st]["members"]).get(arm[0],"i64")
                    t=s.type_of(arm[2],aenv)
                    if t!="int": return t
            return "i64"
        if tag=="un": return "bool" if e[2]=="!" else s.type_of(e[3],env)
        if tag=="bin":
            if e[2] in ("&&","||","==","!=","<","<=",">",">="): return "bool"
            lt,rt=s.type_of(e[3],env),s.type_of(e[4],env)
            return rt if lt=="int" else lt
        if tag=="call":
            if e[2] in INTS: return e[2]
            if e[2] in ("len","addr","arena_mark"): return "i64"
            if e[2]=="alloc": return "[]"+e[3][0][2]
            if e[2] in ("print","eprint","exit","arena_reset"): return "void"
            if e[2] in ("readfile","arg"): return "[]u8"
            if e[2]=="writefile": return "bool"
            if e[2]=="nargs": return "i64"
            if e[2]=="sub": return s.type_of(e[3][0],env)
            return s.fns[e[2]][4]
        return "i64"

    def generate(s):
        t=s.t
        if t.name=="x86_64":
            t.e(".intel_syntax noprefix")
        t.e(".section .text")
        # With extern fn on x86-64 the C runtime owns _start and
        # calls our main; bare-metal RISC-V keeps its own _start
        # and extern symbols are the linker's problem (honestly).
        if t.name=="x86_64" and s.has_extern:
            t.e(".globl main")
        else:
            t.e(".globl _start")
        s.env={}
        for g in s.globals:
            ty=s.type_of(g[3],s.env)
            s.global_types[g[2]]="i64" if ty=="int" else ty
            s.env=dict(s.global_types)
        init_body=[("assign",g[1],("var",g[1],g[2]),"=",g[3])
                   for g in s.globals]
        s.gen_fn(("fn",1,"__init_globals",[],"void",True,init_body))
        for f in s.fns.values():
            if f[6] is not None: s.gen_fn(f)
        s.runtime()
        # data
        t.e(".section .rodata")
        for i,(txt) in enumerate(s.strings):
            t.e(f".Lstr{i}:")
            bs=txt.encode()
            t.e("  .byte "+",".join(str(b) for b in bs) if bs else "  .byte 0")
        for name,msg in MSGS.items():
            t.e(f".Lmsg_{name}:")
            t.e("  .byte "+",".join(str(b) for b in msg.encode()))
            t.e(f".Lmsg_{name}_len = {len(msg.encode())}")
        t.e(".section .bss")
        t.e(".align 16")
        for g in s.globals:
            gt=s.global_types[g[2]]
            gsize=max(16,(s.esize(gt)+7)//8*8)
            t.e(f".align 8"); t.e(f"__g_{g[2]}: .skip {gsize}")
        t.e("__arena: .skip 67108864")  # 64 MiB bump arena
        t.e("__arena_end:")
        t.e("__stack: .skip 16777216")  # 16 MiB stack
        t.e("__stack_top:")
        t.e(".section .data")
        t.e(".align 8")
        t.e("__arena_ptr: .quad __arena")
        t.e("__out_fd: .quad 1")
        t.e("__argc: .quad 0")
        t.e("__argv: .quad 0")
        if t.name=="x86_64" and s.has_extern:
            t.e("__ext_saved_rsp: .quad 0")
        if t.name=="x86_64" and s.has_extern:
            t.e('.section .note.GNU-stack,"",@progbits')
        lines=peephole(t.out,t.name) if s.opt else t.out
        return "\n".join(lines)+"\n"

    def gen_fn(s,fn):
        t=s.t; _,line,name,params,ret,io,body=fn
        frame=s.layout(fn); s._ret=ret; s._frame=frame
        s.env={**s.global_types,**dict(params)}; s.scopes=[dict(s.param_slots)]
        s.src_comment(line)
        t.label(name if name!="main" else "tok_main")
        if t.name=="riscv64":
            t.e(f"  addi sp, sp, -{frame+16}")
            t.e(f"  sd ra, {frame+8}(sp)"); t.e(f"  sd s0, {frame}(sp)")
            t.e(f"  addi s0, sp, {frame+16}")
        else:
            t.e("  push rbp"); t.e("  mov rbp, rsp")
            if frame: t.e(f"  sub rsp, {frame}")
            # save callee-saved regs in their frame slots (pushing
            # them would overlap slots at [rbp-24] and below)
            for r in s.used_regs:
                t.e(f"  mov [rbp{s.save_slots[r]:+d}], {r}")
        if t.name=="riscv64":
            for r in s.used_regs: t.e(f"  sd {r}, {s.save_slots[r]}(s0)")
        # spill params from arg registers to their slots
        # (>16-byte aggregate return: hidden sret pointer first)
        reg_i=0
        if s.sret_slot is not None:
            src="a0" if t.name=="riscv64" else t.argregs[0]
            reg_i=1
            if t.name=="riscv64": t.e(f"  sd {src}, {s.sret_slot}(s0)")
            else: t.e(f"  mov [rbp{s.sret_slot:+d}], {src}")
        big_params=[]
        for pname,pty in params:
            off=s.param_slots[pname]
            src=f"a{reg_i}" if t.name=="riscv64" else t.argregs[reg_i]
            reg_i+=1
            if isinstance(off,tuple) and off[0]=="r":
                t.mov(off[1],src)
            elif t.name=="riscv64":
                t.e(f"  sd {src}, {off}(s0)")
            else:
                t.e(f"  mov [rbp{off:+d}], {src}")
            if is_slice(pty) or (is_agg(pty,s.types)
                                 and s.esize(pty)<=16):
                src2=f"a{reg_i}" if t.name=="riscv64" else t.argregs[reg_i]
                reg_i+=1
                if t.name=="riscv64": t.e(f"  sd {src2}, {off+8}(s0)")
                else: t.e(f"  mov [rbp{off+8:+d}], {src2}")
            elif is_agg(pty,s.types):
                # hidden pointer to caller's copy; copy into slot
                big_params.append((off,pty))
        for off,pty in big_params:
            t.load_local(off); t.push()
            s.lea_slot(off); s.copy_mem(s.esize(pty))
        s.ret_label=s.new_label("ret")
        s.block(body)
        if ret=="void": t.const(0)
        t.label(s.ret_label)
        s.teardown(frame)
        t.e("  ret")

    def teardown(s,frame):
        t=s.t
        if t.name=="riscv64":
            for r in s.used_regs: t.e(f"  ld {r}, {s.save_slots[r]}(s0)")
            t.e(f"  ld ra, {frame+8}(sp)"); t.e(f"  ld s0, {frame}(sp)")
            t.e(f"  addi sp, sp, {frame+16}")
        else:
            for r in s.used_regs:
                t.e(f"  mov {r}, [rbp{s.save_slots[r]:+d}]")
            t.e("  mov rsp, rbp")
            t.e("  pop rbp")

    def lookup_slot(s,name):
        for sc in reversed(s.scopes):
            if name in sc: return sc[name]
        if name in s.global_types: return ("g",name)
        raise Err(f"internal: no slot for {name}")

    def block(s,stmts):
        s.scopes.append({})
        saved=dict(s.env)
        for st in stmts: s.stmt(st)
        s.scopes.pop(); s.env=saved

    def stmt(s,st):
        t=s.t; tag,line=st[0],st[1]
        s.src_comment(line)
        if tag=="decl":
            ty=s.type_of(st[3],s.env)
            if ty=="int": ty="i64"
            s.expr(st[3],ty)
            off=s.slots[id(st)]
            if is_agg(ty,s.types):
                t.push(); s.lea_slot(off); s.copy_mem(s.esize(ty))
            else:
                t.store_local(off)
                if is_slice(ty): t.store_local2(off)
            s.scopes[-1][st[2]]=off; s.env[st[2]]=ty
            return
        if tag=="assign":
            target,op,val=st[2],st[3],st[4]
            if target[0]=="var":
                ty=s.env[target[2]]; off=s.lookup_slot(target[2])
                if op=="=":
                    s.expr(val,ty)
                    if is_agg(ty,s.types):
                        t.push(); s.lea_slot(off)
                        s.copy_mem(s.esize(ty))
                    else:
                        t.store_local(off)
                        if is_slice(ty): t.store_local2(off)
                else:
                    def has_call(x):
                        return isinstance(x,tuple) and (
                            x[0]=="call" or
                            any(has_call(y) for y in x[2:] if isinstance(y,tuple)))
                    if s.opt and isinstance(off,tuple) and off[0]=="r" and not has_call(val):
                        s.expr(val,ty)
                        if t.name=="riscv64":
                            m={"+":"add","-":"sub","*":"mul"}[op[0]]
                            t.e(f"  {m} {off[1]}, {off[1]}, a0")
                            if ty=="u8": t.e(f"  andi {off[1]}, {off[1]}, 255")
                            elif ty=="i32": t.e(f"  sext.w {off[1]}, {off[1]}")
                        else:
                            m={"+":"add","-":"sub","*":"imul"}[op[0]]
                            t.e(f"  {m} {off[1]}, rax")
                            if ty=="u8": t.e(f"  and {off[1]}, 255")
                            elif ty=="i32":
                                low={"rbx":"ebx","r12":"r12d","r13":"r13d",
                                     "r14":"r14d","r15":"r15d"}[off[1]]
                                t.e(f"  mov eax, {low}")
                                t.e(f"  movsxd {off[1]}, eax")
                    else:
                        t.load_local(off); t.push()
                        s.expr(val,ty); s.binop(op[0],ty)
                        t.store_local(off)
            elif target[0]=="field":
                s.field_store(target,op,val)
            else:
                s.index_store(target,op,val)
            return
        if tag=="ret":
            e=st[2]
            if s.opt and e is not None and e[0]=="call" and e[2] in s.fns \
               and s.fns[e[2]][6] is not None \
               and not is_agg(s.cur_ret(),s.types) \
               and not any(is_agg(pt,s.types)
                           for _,pt in s.fns[e[2]][3]):
                # tail call: args to registers, tear frame down, jump.
                # Stack depth stays constant however deep the recursion.
                f=s.fns[e[2]]
                for a,(pn,pt) in zip(e[3],f[3]):
                    s.expr(a,pt); t.push()
                    if is_slice(pt): t.push2()
                regs=[pt for pn,pt in f[3] for _ in ([1,2] if is_slice(pt) else [1])]
                for i in range(len(regs)-1,-1,-1):
                    t.pop(f"a{i}" if t.name=="riscv64" else t.argregs[i])
                s.teardown(s._frame)
                t.jmp(e[2] if e[2]!="main" else "tok_main")
                return
            if e is not None:
                s.expr(e,s.cur_ret())
                rt=s.cur_ret()
                if is_agg(rt,s.types):
                    if s.esize(rt)<=16:
                        if t.name=="riscv64":
                            t.e("  ld a1, 8(a0)"); t.e("  ld a0, 0(a0)")
                        else:
                            t.e("  mov rdx, [rax+8]")
                            t.e("  mov rax, [rax]")
                    else:
                        t.push(); t.load_local(s.sret_slot)
                        s.copy_mem(s.esize(rt))
            t.jmp(s.ret_label); return
        if tag=="expr":
            s.expr(st[2]); return
        if tag=="if":
            lelse=s.new_label("else"); lend=s.new_label("endif")
            s.expr(st[2]); t.jmp_false(lelse)
            s.block(st[3]); t.jmp(lend); t.label(lelse)
            s.block(st[4]); t.label(lend); return
        if tag=="forcond":
            ltop=s.new_label("for"); lend=s.new_label("endfor")
            t.label(ltop); s.expr(st[2]); t.jmp_false(lend)
            s.loops.append((lend,ltop)); s.block(st[3]); s.loops.pop()
            t.jmp(ltop); t.label(lend); return
        if tag=="forrange":
            var_off,hi_off,_=s.slots[id(st)]
            s.expr(st[3],"i64"); t.store_local(var_off)
            s.expr(st[4],"i64"); t.store_local(hi_off)
            ltop=s.new_label("for"); lcont=s.new_label("cont"); lend=s.new_label("endfor")
            t.label(ltop)
            if s.opt and isinstance(var_off,tuple) and var_off[0]=="r":
                if t.name=="riscv64":
                    t.e(f"  ld t0, {hi_off}(s0)")
                    t.e(f"  bge {var_off[1]}, t0, {lend}")
                else:
                    t.e(f"  cmp {var_off[1]}, [rbp{hi_off:+d}]")
                    t.e(f"  jge {lend}")
            else:
                t.load_local(var_off); t.push(); t.load_local(hi_off)
                s.binop("<","i64"); t.jmp_false(lend)
            s.scopes.append({st[2]:var_off}); saved=dict(s.env); s.env[st[2]]="i64"
            proven=False
            if s.opt and st[3][0]=="int" and st[3][2]==0 and \
               st[4][0]=="call" and st[4][2]=="len" and st[4][3][0][0]=="var":
                s.proven.append((st[4][3][0][2],st[2])); proven=True
                t.comment(f"bounds check for {st[4][3][0][2]}[{st[2]}] proven, omitted")
            s.loops.append((lend,lcont))
            for x in st[5]: s.stmt(x)
            s.loops.pop(); s.scopes.pop(); s.env=saved
            if proven: s.proven.pop()
            t.label(lcont)
            if s.opt and isinstance(var_off,tuple) and var_off[0]=="r":
                t.e(f"  addi {var_off[1]}, {var_off[1]}, 1"
                    if t.name=="riscv64" else f"  add {var_off[1]}, 1")
            else:
                t.load_local(var_off)
                t.e("  addi a0, a0, 1" if t.name=="riscv64" else "  add rax, 1")
                t.store_local(var_off)
            t.jmp(ltop); t.label(lend); return
        if tag=="forslice":
            ptr_off,len_off,idx_off,elem_off=s.slots[id(st)]
            ty=s.type_of(st[3],s.env); et=elem(ty)
            s.expr(st[3]); t.store_local(ptr_off); t.store_secondary(len_off)
            t.const(0); t.store_local(idx_off)
            # element slot: reuse a temp slot below frame? use scopes slot
            ltop=s.new_label("for"); lcont=s.new_label("cont"); lend=s.new_label("endfor")
            t.label(ltop)
            t.load_local(idx_off); t.push(); t.load_local(len_off)
            s.binop("<","i64"); t.jmp_false(lend)
            s.load_elem(ptr_off,idx_off,et)
            if is_agg(et,s.types):
                t.push(); s.lea_slot(elem_off)
                s.copy_mem(s.esize(et))
            elif is_slice(et):
                t.store_local(elem_off); t.store_local2(elem_off)
            else:
                t.store_local(elem_off)
            s.scopes.append({st[2]:elem_off}); saved=dict(s.env); s.env[st[2]]=et
            s.loops.append((lend,lcont))
            for x in st[4]: s.stmt(x)
            s.loops.pop(); s.scopes.pop(); s.env=saved
            t.label(lcont)
            t.load_local(idx_off)
            if t.name=="riscv64": t.e("  addi a0, a0, 1")
            else: t.e("  add rax, 1")
            t.store_local(idx_off); t.jmp(ltop); t.label(lend); return
        if tag=="break": t.jmp(s.loops[-1][0]); return
        if tag=="continue": t.jmp(s.loops[-1][1]); return
        raise Err(f"internal: bad stmt {tag}",line)

    def cur_ret(s):
        # return type of function being generated (set in gen_fn via env)
        return getattr(s,"_ret","i64")

    def load_elem(s,ptr_off,idx_off,et):
        """primary = base[idx] (agg: ptr to element)"""
        t=s.t; size=s.esize(et)
        if t.name=="riscv64":
            t.e(f"  ld t0, {ptr_off}(s0)"); t.e(f"  ld t1, {idx_off}(s0)")
            if size==8: t.e("  slli t1, t1, 3")
            elif size==4: t.e("  slli t1, t1, 2")
            elif size!=1:
                t.e(f"  li t2, {size}"); t.e("  mul t1, t1, t2")
            t.e("  add a0, t0, t1")
        else:
            t.e(f"  mov rcx, [rbp{ptr_off:+d}]")
            t.e(f"  mov rax, [rbp{idx_off:+d}]")
            if size==1: t.e("  lea rax, [rcx+rax]")
            elif size in (4,8): t.e(f"  lea rax, [rcx+rax*{size}]")
            else:
                t.e(f"  imul rax, rax, {size}"); t.e("  add rax, rcx")
        s.load_at(et)

    def index_addr(s,target):
        """Evaluate xs[i]; leave element address pushed on stack.
        Returns element type. Bounds-checked."""
        t=s.t; ty=s.type_of(target[2],s.env); et=elem(ty)
        s.expr(target[2])            # ptr, len
        t.push(); t.push2()          # stack: ptr, len
        s.expr(target[3],"i64")      # idx in primary
        skip_check=False
        if s.opt:
            if target[2][0]=="var" and target[3][0]=="var" and \
               (target[2][2],target[3][2]) in s.proven:
                skip_check=True
            if target[3][0]=="int" and target[2][0] in ("str","array"):
                n=len(target[2][2]) if target[2][0]=="str" else len(target[2][2])
                if 0<=target[3][2]<n: skip_check=True
            if skip_check: t.comment("bounds check proven, omitted")
        if t.name=="riscv64":
            t.pop("t2"); t.pop("t0")         # t2=len t0=ptr, a0=idx
            if not skip_check: t.e("  bgeu a0, t2, __trap_bounds")
            if s.esize(et)==8: t.e("  slli a0, a0, 3")
            elif s.esize(et)==4: t.e("  slli a0, a0, 2")
            elif s.esize(et)!=1:
                t.e(f"  li t1, {s.esize(et)}")
                t.e("  mul a0, a0, t1")
            t.e("  add a0, t0, a0")
        else:
            t.pop("rcx"); t.pop("rdx")       # rcx=len rdx=ptr, rax=idx
            if not skip_check:
                t.e("  cmp rax, rcx"); t.e("  jae __trap_bounds")
            if s.esize(et) in (4,8):
                t.e(f"  lea rax, [rdx+rax*{s.esize(et)}]")
            elif s.esize(et)==1: t.e("  lea rax, [rdx+rax]")
            else:
                t.e(f"  imul rax, rax, {s.esize(et)}")
                t.e("  add rax, rdx")
        t.push()                     # address on stack
        return et

    def index_store(s,target,op,val):
        t=s.t
        et=s.index_addr(target)      # addr pushed
        s.expr(val,et)               # value in primary
        if op=="=" and (is_agg(et,s.types) or is_slice(et)):
            s.store_at(et); return
        if op!="=":
            t.push()                 # value
            # load old: addr is below value
            if t.name=="riscv64":
                t.e("  ld t0, 16(sp)")
                t.e({8:"  ld a0, 0(t0)",4:"  lw a0, 0(t0)",1:"  lbu a0, 0(t0)"}[s.esize(et)])
            else:
                t.e("  mov rcx, [rsp+8]")
                if s.esize(et)==8: t.e("  mov rax, [rcx]")
                elif s.esize(et)==4: t.e("  movsxd rax, dword ptr [rcx]")
                else: t.e("  movzx rax, byte ptr [rcx]")
            t.push()                 # old
            # stack: addr, value, old -> want old op value:
            # pop old to primary is already there; rearrange via regs
            if t.name=="riscv64":
                t.pop("a0"); t.pop("t1")     # a0=old? see below
            else:
                t.pop("rax"); t.pop("rcx")
            # primary=old, secondary-reg=value is NOT set up; do it manually:
            s.binop_regs(op[0],et)
        # store primary to address on stack top
        if t.name=="riscv64":
            t.pop("t0")
            t.e({8:"  sd a0, 0(t0)",4:"  sw a0, 0(t0)",1:"  sb a0, 0(t0)"}[s.esize(et)])
        else:
            t.pop("rcx")
            if s.esize(et)==8: t.e("  mov [rcx], rax")
            elif s.esize(et)==4: t.e("  mov [rcx], eax")
            else: t.e("  mov [rcx], al")

    def field_addr(s,target):
        """primary = address of target field; returns field type"""
        t=s.t; base,name=target[2],target[3]
        bt=s.type_of(base,s.env)
        off=s.types[bt]["offsets"][name]
        s.expr(base)                 # agg ptr
        if off:
            t.e(f"  addi a0, a0, {off}" if t.name=="riscv64"
                else f"  add rax, {off}")
        return dict(s.types[bt]["members"])[name]

    def field_store(s,target,op,val):
        t=s.t
        ft=s.field_addr(target); t.push()   # field addr
        if op=="=":
            s.expr(val,ft); s.store_at(ft); return
        # compound scalar: load old, op, store
        if t.name=="riscv64": t.e("  ld a0, 0(sp)")
        else: t.e("  mov rax, [rsp]")
        s.load_at(ft); t.push()
        s.expr(val,ft); s.binop(op[0],ft)
        # stack: addr, old(popped by binop) -> addr on top? binop
        # popped old; addr is now top of stack
        s.store_at(ft)

    def gen_match(s,e):
        t=s.t; line,scrut,arms=e[1],e[2],e[3]
        st=s.type_of(scrut,s.env)
        info=s.types[st]; variants=dict(info["members"])
        s.expr(scrut)                # enum ptr
        tmp=s.temp_slots[id(e)]; t.store_local(tmp)
        lend=s.new_label("matchend")
        for arm in arms:
            variant,binding,body,is_block=arm
            lnext=s.new_label("matchnext")
            if variant is not None:
                t.load_local(tmp)
                if t.name=="riscv64":
                    t.e("  ld a0, 0(a0)")
                    t.e(f"  li t1, {info['tags'][variant]}")
                    t.e(f"  bne a0, t1, {lnext}")
                else:
                    t.e("  mov rax, [rax]")
                    t.e(f"  cmp rax, {info['tags'][variant]}")
                    t.e(f"  jne {lnext}")
            s.scopes.append({}); saved=dict(s.env)
            if binding is not None:
                pty=variants[variant]; off=s.arm_slots[id(arm)]
                t.load_local(tmp)
                if t.name=="riscv64": t.e("  addi a0, a0, 8")
                else: t.e("  add rax, 8")
                s.load_at(pty)
                if is_agg(pty,s.types):
                    t.push(); s.lea_slot(off)
                    s.copy_mem(s.esize(pty))
                elif is_slice(pty):
                    t.store_local(off); t.store_local2(off)
                else:
                    t.store_local(off)
                s.scopes[-1][binding]=off; s.env[binding]=pty
            if is_block:
                s.block(body)
            else:
                s.expr(body)
            s.scopes.pop(); s.env=saved
            t.jmp(lend); t.label(lnext)
        t.label(lend)

    def binop_regs(s,op,ty):
        """primary = primary op (t1 / rcx). Used by compound index assign."""
        t=s.t
        if t.name=="riscv64":
            # a0=old, t1=value
            t.e("  mv t2, a0"); t.e("  mv a0, t1"); t.e("  mv t1, t2")
            s.binop(op,ty,left_in_t1=True)
        else:
            # rax=old, rcx=value
            t.e("  xchg rax, rcx")
            s.binop(op,ty,left_in_t1=True)

    def wrap(s,ty):
        t=s.t
        if ty=="u8":
            t.e("  andi a0, a0, 255" if t.name=="riscv64" else "  and rax, 255")
        elif ty=="i32":
            t.e("  sext.w a0, a0" if t.name=="riscv64" else "  movsxd rax, eax")

    def binop(s,op,ty,left_in_t1=False):
        """primary = left op primary. Left is popped (or in t1/rcx)."""
        t=s.t
        if t.name=="riscv64":
            if not left_in_t1: t.pop("t1")
            if op in ("/","%"):
                t.e("  beqz a0, __trap_div0")
            m={"+":"add","-":"sub","*":"mul","/":"div","%":"rem",
               "<":"slt",">":"sgt"}
            if op in m: t.e(f"  {m[op]} a0, t1, a0")
            elif op=="==": t.e("  xor a0, t1, a0"); t.e("  seqz a0, a0")
            elif op=="!=": t.e("  xor a0, t1, a0"); t.e("  snez a0, a0")
            elif op=="<=": t.e("  slt a0, a0, t1"); t.e("  xori a0, a0, 1")
            elif op==">=": t.e("  slt a0, t1, a0"); t.e("  xori a0, a0, 1")
            else: raise Err(f"internal binop {op}")
        else:
            if not left_in_t1: t.pop("rcx")   # rcx=left, rax=right
            if op in ("/","%"):
                t.e("  test rax, rax"); t.e("  jz __trap_div0")
                # i64-min / -1 wraps (defined, as on RISC-V);
                # idiv would raise #DE/SIGFPE, so special-case it
                lok=s.new_label("divok")
                t.e("  cmp rax, -1"); t.e(f"  jne {lok}")
                t.e("  mov r8, -9223372036854775808")
                t.e("  cmp rcx, r8"); t.e(f"  jne {lok}")
                if op=="/": t.e("  mov rax, rcx")
                else: t.e("  xor eax, eax")
                lend=s.new_label("divend"); t.e(f"  jmp {lend}")
                t.label(lok)
                t.e("  mov r8, rax"); t.e("  mov rax, rcx"); t.e("  cqo")
                t.e("  idiv r8")
                if op=="%": t.e("  mov rax, rdx")
                t.label(lend)
            elif op in ("+","-","*"):
                # rax = rcx op rax
                t.e("  xchg rax, rcx")
                t.e({"+" :"  add rax, rcx","-":"  sub rax, rcx",
                     "*":"  imul rax, rcx"}[op])
            else:
                t.e("  cmp rcx, rax")
                cc={"==":"sete","!=":"setne","<":"setl","<=":"setle",
                    ">":"setg",">=":"setge"}[op]
                t.e(f"  {cc} al"); t.e("  movzx rax, al")
        if op in ("+","-","*","/","%"): s.wrap(ty)

    def expr(s,e,want=None):
        t=s.t; tag,line=e[0],e[1]
        if tag=="int": t.const(e[2]); return
        if tag=="char": t.const(e[2]); return
        if tag=="bool": t.const(1 if e[2] else 0); return
        if tag=="str":
            if e[2] not in s.strings: s.strings.append(e[2])
            i=s.strings.index(e[2])
            if t.name=="riscv64":
                t.e(f"  la a0, .Lstr{i}"); t.e(f"  li a1, {len(e[2].encode())}")
            else:
                t.e(f"  lea rax, [rip+.Lstr{i}]")
                t.e(f"  mov rdx, {len(e[2].encode())}")
            return
        if tag=="var":
            off=s.lookup_slot(e[2]); ty=s.env[e[2]]
            if is_agg(ty,s.types):
                s.lea_slot(off); return
            t.load_local(off)
            if is_slice(ty): t.load_local2(off)
            return
        if tag=="field":
            if e[2][0]=="var" and e[2][2] in s.types:
                # enum variant without payload
                info=s.types[e[2][2]]
                t.const(info["size"]); t.call("__alloc")
                if t.name=="riscv64":
                    t.e(f"  li t1, {info['tags'][e[3]]}")
                    t.e("  sd t1, 0(a0)")
                else:
                    t.e(f"  mov qword ptr [rax], {info['tags'][e[3]]}")
                return
            ft=s.field_addr(e); s.load_at(ft); return
        if tag=="dotcall":
            info=s.types[e[2][2]]; variant=e[3]
            pty=dict(info["members"])[variant]
            t.const(info["size"]); t.call("__alloc")
            tmp=s.temp_slots[id(e)]; t.store_local(tmp)
            if t.name=="riscv64":
                t.e(f"  li t1, {info['tags'][variant]}")
                t.e("  sd t1, 0(a0)")
            else:
                t.e(f"  mov qword ptr [rax], {info['tags'][variant]}")
            s.expr(e[4][0],pty); t.push()
            if is_slice(pty): t.push2()
            t.load_local(tmp)
            if t.name=="riscv64": t.e("  addi a0, a0, 8")
            else: t.e("  add rax, 8")
            s.rotate_store(pty)
            t.load_local(tmp); return
        if tag=="structlit":
            info=s.types[e[2]]
            t.const(info["size"]); t.call("__alloc")
            tmp=s.temp_slots[id(e)]; t.store_local(tmp)
            fields=dict(info["members"])
            for fname,fexpr in e[3]:
                s.expr(fexpr,fields[fname]); t.push()
                if is_slice(fields[fname]): t.push2()
                t.load_local(tmp)
                off=info["offsets"][fname]
                if off:
                    t.e(f"  addi a0, a0, {off}" if t.name=="riscv64"
                        else f"  add rax, {off}")
                s.rotate_store(fields[fname])
            t.load_local(tmp); return
        if tag=="match":
            s.gen_match(e); return
        if tag=="array":
            et=elem(s.type_of(e,s.env)); n=len(e[2])
            t.const(n*s.esize(et)); t.call("__alloc")
            t.push()                        # ptr on stack (nesting-safe)
            for i,x in enumerate(e[2]):
                s.expr(x,et)
                if is_agg(et,s.types) or is_slice(et):
                    t.push()
                    if is_slice(et): t.push2()
                    depth=16 if is_slice(et) else 0
                    if t.name=="riscv64":
                        # array ptr is below pushed value(s):
                        # stack: arrptr, val[, len]
                        t.e(f"  ld a0, {depth+16}(sp)")
                    else:
                        t.e(f"  mov rax, [rsp+{(8 if is_slice(et) else 0)+8}]")
                    if i*s.esize(et):
                        t.e(f"  addi a0, a0, {i*s.esize(et)}"
                            if t.name=="riscv64"
                            else f"  add rax, {i*s.esize(et)}")
                    s.rotate_store(et)
                    continue
                if t.name=="riscv64":
                    t.e("  ld t0, 0(sp)")
                    t.e({8:f"  sd a0, {i*8}(t0)",4:f"  sw a0, {i*4}(t0)",
                         1:f"  sb a0, {i}(t0)"}[s.esize(et)])
                else:
                    t.e("  mov rcx, [rsp]")
                    if s.esize(et)==8: t.e(f"  mov [rcx+{i*8}], rax")
                    elif s.esize(et)==4: t.e(f"  mov [rcx+{i*4}], eax")
                    else: t.e(f"  mov [rcx+{i}], al")
            if t.name=="riscv64": t.pop("a0")
            else: t.pop("rax")
            if t.name=="riscv64": t.e(f"  li a1, {n}")
            else: t.e(f"  mov rdx, {n}")
            return
        if tag=="index":
            if s.opt and e[2][0]=="var" and \
               isinstance(s.lookup_slot(e[2][2]),int) and \
               elem(s.env[e[2][2]]) in INTS|{"bool"}:
                et=elem(s.env[e[2][2]]); off=s.lookup_slot(e[2][2])
                s.expr(e[3],"i64")          # idx in primary
                proven=e[3][0]=="var" and (e[2][2],e[3][2]) in s.proven
                if t.name=="riscv64":
                    if not proven:
                        t.e(f"  ld t2, {off+8}(s0)")
                        t.e("  bgeu a0, t2, __trap_bounds")
                    t.e(f"  ld t0, {off}(s0)")
                    if s.esize(et)==8: t.e("  slli a0, a0, 3")
                    elif s.esize(et)==4: t.e("  slli a0, a0, 2")
                    t.e("  add t0, t0, a0")
                    t.e({8:"  ld a0, 0(t0)",4:"  lw a0, 0(t0)",
                         1:"  lbu a0, 0(t0)"}[s.esize(et)])
                else:
                    if not proven:
                        t.e(f"  cmp rax, [rbp{off+8:+d}]")
                        t.e("  jae __trap_bounds")
                    t.e(f"  mov rcx, [rbp{off:+d}]")
                    if s.esize(et)==8: t.e("  mov rax, [rcx+rax*8]")
                    elif s.esize(et)==4: t.e("  movsxd rax, dword ptr [rcx+rax*4]")
                    else: t.e("  movzx rax, byte ptr [rcx+rax]")
                return
            et=s.index_addr(e)              # addr pushed
            t.pop("a0" if t.name=="riscv64" else "rax")
            s.load_at(et)
            return
        if tag=="un":
            s.expr(e[3])
            if e[2]=="-":
                t.e("  neg a0, a0" if t.name=="riscv64" else "  neg rax")
                s.wrap(s.type_of(e,s.env) if s.type_of(e,s.env) in INTS else "i64")
            else:
                t.e("  xori a0, a0, 1" if t.name=="riscv64" else "  xor rax, 1")
            return
        if tag=="bin":
            op=e[2]
            if op in ("&&","||"):
                lfalse=s.new_label("logic"); lend=s.new_label("logicend")
                s.expr(e[3])
                if op=="&&":
                    t.jmp_false(lfalse); s.expr(e[4]); t.jmp(lend)
                    t.label(lfalse); t.const(0); t.label(lend)
                else:
                    ltrue=s.new_label("logic")
                    if t.name=="riscv64": t.e(f"  bnez a0, {ltrue}")
                    else: t.e("  test rax, rax"); t.e(f"  jnz {ltrue}")
                    s.expr(e[4]); t.jmp(lend)
                    t.label(ltrue); t.const(1); t.label(lend)
                return
            lt=s.type_of(e[3],s.env); rt=s.type_of(e[4],s.env)
            ty=rt if lt=="int" else lt
            if ty=="int": ty="i64"
            if s.opt and op=="*":
                for const_side,other in ((e[4],e[3]),(e[3],e[4])):
                    if const_side[0]=="int" and const_side[2]>1 and \
                       const_side[2]&(const_side[2]-1)==0:
                        s.expr(other,ty)
                        k=const_side[2].bit_length()-1
                        t.comment(f"strength: *{const_side[2]} as shift")
                        t.e(f"  slli a0, a0, {k}" if t.name=="riscv64"
                            else f"  shl rax, {k}")
                        s.wrap(ty); return
            if s.opt and op in ("/","%") and ty=="u8" and \
               e[4][0]=="int" and e[4][2]>1 and e[4][2]&(e[4][2]-1)==0:
                s.expr(e[3],ty); k=e[4][2].bit_length()-1
                t.comment(f"strength: {op}{e[4][2]} on u8 as shift/mask")
                if op=="/":
                    t.e(f"  srli a0, a0, {k}" if t.name=="riscv64"
                        else f"  shr rax, {k}")
                else:
                    t.e(f"  andi a0, a0, {e[4][2]-1}" if t.name=="riscv64"
                        else f"  and rax, {e[4][2]-1}")
                return
            s.expr(e[3],ty); t.push()
            s.expr(e[4],ty)
            s.binop(op,ty)
            return
        if tag=="call":
            name,args=e[2],e[3]
            if name in INTS:
                s.expr(args[0]); s.wrap(name); return
            if name=="len":
                s.expr(args[0])
                if t.name=="riscv64": t.e("  mv a0, a1")
                else: t.e("  mov rax, rdx")
                return
            if name=="addr":
                a=args[0]
                if a[0]=="field":
                    s.field_addr(a); return
                if a[0]=="index":
                    s.index_addr(a)
                    t.pop("a0" if t.name=="riscv64" else "rax")
                    return
                s.expr(a)  # slice/agg primary is already the address
                return
            if name=="sub":
                et=elem(s.type_of(args[0],s.env))
                s.expr(args[0]); t.push(); t.push2()
                s.expr(args[1],"i64"); t.push()
                s.expr(args[2],"i64")  # hi in primary
                if t.name=="riscv64":
                    t.pop("t1"); t.pop("t2"); t.pop("t0")  # lo,len,ptr
                    t.e("  bgtu t1, t2, __trap_bounds")
                    t.e("  bgtu a0, t2, __trap_bounds")
                    t.e("  bltu a0, t1, __trap_bounds")
                    t.e("  sub a1, a0, t1")
                    if s.esize(et)==8: t.e("  slli t1, t1, 3")
                    elif s.esize(et)==4: t.e("  slli t1, t1, 2")
                    elif s.esize(et)!=1:
                        t.e(f"  li t3, {s.esize(et)}")
                        t.e("  mul t1, t1, t3")
                    t.e("  add a0, t0, t1")
                else:
                    t.pop("rcx"); t.pop("r8"); t.pop("r9")  # lo,len,ptr
                    t.e("  cmp rcx, r8"); t.e("  ja __trap_bounds")
                    t.e("  cmp rax, r8"); t.e("  ja __trap_bounds")
                    t.e("  cmp rax, rcx"); t.e("  jb __trap_bounds")
                    t.e("  mov rdx, rax"); t.e("  sub rdx, rcx")
                    if s.esize(et) in (4,8):
                        t.e(f"  lea rax, [r9+rcx*{s.esize(et)}]")
                    elif s.esize(et)==1: t.e("  lea rax, [r9+rcx]")
                    else:
                        t.e(f"  imul rcx, rcx, {s.esize(et)}")
                        t.e("  lea rax, [r9+rcx]")
                return
            if name=="alloc":
                et=args[0][2]
                s.expr(args[1],"i64")       # count
                t.push()                    # save count
                if t.name=="riscv64":
                    t.e(f"  li t0, {s.esize(et)}"); t.e("  mul a0, a0, t0")
                else:
                    t.e(f"  imul rax, rax, {s.esize(et)}")
                t.call("__alloc")           # ptr in primary
                if t.name=="riscv64": t.pop("a1")
                else: t.pop("rdx")
                return
            if name in ("print","eprint"):
                ty=s.type_of(args[0],s.env)
                s.expr(args[0])
                pre="__print" if name=="print" else "__eprint"
                if ty=="[]u8": t.call(pre+"_str")
                elif ty=="bool": t.call(pre+"_bool")
                else: t.call(pre+"_i64")
                return
            if name=="exit":
                s.expr(args[0],"i64"); t.call("__exit"); return
            if name=="arena_mark":
                t.call("__arena_mark"); return
            if name=="arena_reset":
                s.expr(args[0],"i64"); t.call("__arena_reset"); return
            if name=="nargs":
                t.call("__nargs"); return
            if name=="arg":
                s.expr(args[0],"i64"); t.call("__arg"); return
            if name=="readfile":
                s.expr(args[0]); t.call("__readfile"); return
            if name=="writefile":
                s.expr(args[0]); t.push(); t.push2()
                s.expr(args[1]); t.push(); t.push2()
                if t.name=="riscv64":
                    t.pop("a3"); t.pop("a2"); t.pop("a1"); t.pop("a0")
                else:
                    t.pop("rcx"); t.pop("rdx"); t.pop("rsi"); t.pop("rdi")
                t.call("__writefile"); return
            f=s.fns[name]
            if f[6] is None:
                # extern fn: same register convention as a Tok fn
                # (slice = ptr,len in two registers), which is the
                # platform C ABI. x86-64 additionally needs rsp
                # 16-byte aligned at the call and al=0 (no vector
                # args, for variadic callees); Tok's push/pop
                # expression stack does not guarantee alignment,
                # so align around the call, saving rsp via rbp
                # (callee-saved in C, restored after).
                for a,(pn,pt) in zip(args,f[3]):
                    s.expr(a,pt); t.push()
                    if is_slice(pt): t.push2()
                regs=[pt for pn,pt in f[3]
                      for _ in ([1,2] if is_slice(pt) else [1])]
                nreg=len(t.argregs)
                if len(regs)<=nreg:
                    for i in range(len(regs)-1,-1,-1):
                        if t.name=="riscv64": t.pop(f"a{i}")
                        else: t.pop(t.argregs[i])
                    if t.name=="x86_64":
                        t.e("  push rbp"); t.e("  mov rbp, rsp")
                        t.e("  and rsp, -16"); t.e("  xor eax, eax")
                        t.call(name)
                        t.e("  mov rsp, rbp"); t.e("  pop rbp")
                    else:
                        t.call(name)
                elif t.name=="x86_64":
                    # More args than registers (XCreateSimpleWindow
                    # takes nine): SysV passes the rest on the
                    # stack, first stack arg at [rsp], rsp
                    # 16-aligned at the call. The pushed arg values
                    # are addressed via rbp while the stack-arg
                    # area is built below them.
                    R=len(regs); K=((R-nreg)*8+15)//16*16
                    t.e("  push rbp"); t.e("  mov rbp, rsp")
                    t.e("  and rsp, -16"); t.e(f"  sub rsp, {K}")
                    for i in range(nreg,R):
                        t.e(f"  mov rax, [rbp+{8+(R-1-i)*8}]")
                        t.e(f"  mov [rsp+{(i-nreg)*8}], rax")
                    for i in range(nreg):
                        t.e(f"  mov {t.argregs[i]}, [rbp+{8+(R-1-i)*8}]")
                    t.e("  xor eax, eax"); t.call(name)
                    t.e("  mov rsp, rbp"); t.e("  pop rbp")
                    t.e(f"  add rsp, {R*8}")
                else:
                    # RISC-V: a0-a7, rest on the stack at [sp],
                    # sp 16-aligned; pushed slots are 16 bytes.
                    R=len(regs); K=((R-nreg)*8+15)//16*16
                    t.e("  addi sp, sp, -16"); t.e("  sd s0, 0(sp)")
                    t.e("  mv s0, sp"); t.e(f"  addi sp, sp, -{K}")
                    for i in range(nreg,R):
                        t.e(f"  ld t0, {16+(R-1-i)*16}(s0)")
                        t.e(f"  sd t0, {(i-nreg)*8}(sp)")
                    for i in range(nreg):
                        t.e(f"  ld a{i}, {16+(R-1-i)*16}(s0)")
                    t.call(name)
                    t.e("  mv sp, s0"); t.e("  ld s0, 0(sp)")
                    t.e(f"  addi sp, sp, {16+R*16}")
                # C leaves narrow returns in the low bits only;
                # restore Tok's sign/zero-extended invariant.
                if f[4] in ("i32","u8"): s.wrap(f[4])
                elif f[4]=="bool":
                    t.e("  andi a0, a0, 1" if t.name=="riscv64"
                        else "  and rax, 1")
                return
            # evaluate args left-to-right, push each register
            # word, pop into arg regs. Aggregate <=16 bytes: two
            # words like a slice. >16: hidden pointer to a fresh
            # copy. >16 return: hidden sret pointer first.
            nregs=0
            if is_agg(f[4],s.types) and s.esize(f[4])>16:
                t.const(s.esize(f[4])); t.call("__alloc")
                tmp=s.temp_slots[id(e)]; t.store_local(tmp)
                t.push(); nregs+=1
            for a,(pn,pt) in zip(args,f[3]):
                s.expr(a,pt)
                if is_agg(pt,s.types):
                    if s.esize(pt)<=16:
                        if t.name=="riscv64":
                            t.e("  ld t1, 8(a0)"); t.e("  ld a0, 0(a0)")
                            t.e("  mv a1, t1")
                        else:
                            t.e("  mov rdx, [rax+8]")
                            t.e("  mov rax, [rax]")
                        t.push(); t.push2(); nregs+=2
                    else:
                        t.push()      # src ptr
                        t.const(s.esize(pt)); t.call("__alloc")
                        s.copy_mem(s.esize(pt))  # primary=copy
                        t.push(); nregs+=1
                else:
                    t.push(); nregs+=1
                    if is_slice(pt): t.push2(); nregs+=1
            for i in range(nregs-1,-1,-1):
                if t.name=="riscv64": t.pop(f"a{i}")
                else: t.pop(t.argregs[i])
            t.call(name if name!="main" else "tok_main")
            if is_agg(f[4],s.types):
                if s.esize(f[4])<=16:
                    # materialise pair into arena storage
                    t.push(); t.push2()
                    t.const(16); t.call("__alloc")
                    if t.name=="riscv64":
                        t.e("  ld t1, 16(sp)"); t.e("  sd t1, 0(a0)")
                        t.e("  ld t1, 0(sp)"); t.e("  sd t1, 8(a0)")
                        t.e("  addi sp, sp, 32")
                    else:
                        t.e("  mov rcx, [rsp+8]")
                        t.e("  mov [rax], rcx")
                        t.e("  mov rcx, [rsp]")
                        t.e("  mov [rax+8], rcx")
                        t.e("  add rsp, 16")
                else:
                    t.load_local(s.temp_slots[id(e)])
            return
        raise Err(f"internal: bad expr {tag}",line)

    # ------------------------------------------------------------ runtime
    def runtime(s):
        t=s.t
        if t.name=="riscv64": s.runtime_riscv()
        else: s.runtime_x86()

    def runtime_riscv(s):
        t=s.t
        t.comment("runtime: _start, UART print, arena, traps")
        t.label("_start")
        t.e("  la sp, __stack_top")
        t.e("  call __init_globals")
        t.e("  call tok_main")
        t.e("  mv a1, a0"); t.e("  li a0, 0xdead"); t.e("  ebreak")
        # __print_str(a0=ptr,a1=len)
        t.label("__print_str")
        t.e("  li t0, 0x10000000"); t.e("  mv t1, a0"); t.e("  mv t2, a1")
        t.label(".Lps_loop"); t.e("  beqz t2, .Lps_done")
        t.e("  lbu t3, 0(t1)"); t.e("  sb t3, 0(t0)")
        t.e("  addi t1, t1, 1"); t.e("  addi t2, t2, -1"); t.e("  j .Lps_loop")
        t.label(".Lps_done"); t.e("  ret")
        # __print_i64(a0)
        t.label("__print_i64")
        t.e("  addi sp, sp, -64"); t.e("  sd ra, 56(sp)")
        t.e("  mv t0, a0"); t.e("  addi t1, sp, 48")  # buffer end
        t.e("  bgez t0, .Lpi_pos")
        t.e("  li a0, 45"); t.e("  li t3, 0x10000000"); t.e("  sb a0, 0(t3)")
        t.e("  neg t0, t0")
        t.label(".Lpi_pos")
        t.e("  bnez t0, .Lpi_loop")
        t.e("  addi t1, t1, -1"); t.e("  li t3, 48"); t.e("  sb t3, 0(t1)")
        t.e("  j .Lpi_out")
        t.label(".Lpi_loop"); t.e("  beqz t0, .Lpi_out")
        t.e("  li t3, 10"); t.e("  remu t4, t0, t3"); t.e("  divu t0, t0, t3")
        t.e("  addi t4, t4, 48"); t.e("  addi t1, t1, -1"); t.e("  sb t4, 0(t1)")
        t.e("  j .Lpi_loop")
        t.label(".Lpi_out")
        t.e("  mv a0, t1"); t.e("  addi a1, sp, 48"); t.e("  sub a1, a1, t1")
        t.e("  call __print_str")
        t.e("  ld ra, 56(sp)"); t.e("  addi sp, sp, 64"); t.e("  ret")
        # __print_bool(a0)
        t.label("__print_bool")
        t.e("  beqz a0, .Lpb_f")
        t.e("  la a0, .Lmsg_true"); t.e("  li a1, 4"); t.e("  j __print_str")
        t.label(".Lpb_f")
        t.e("  la a0, .Lmsg_false"); t.e("  li a1, 5"); t.e("  j __print_str")
        # __alloc(a0=bytes) -> a0 ptr, 16-byte aligned bump
        t.label("__alloc")
        t.e("  bltz a0, __trap_alloc")
        t.e("  addi a0, a0, 15"); t.e("  andi a0, a0, -16")
        t.e("  la t0, __arena_ptr"); t.e("  ld t1, 0(t0)")
        t.e("  add t2, t1, a0"); t.e("  la t3, __arena_end")
        t.e("  bgtu t2, t3, __trap_alloc")
        t.e("  sd t2, 0(t0)"); t.e("  mv a0, t1"); t.e("  ret")
        # __arena_mark() -> a0 = bytes used; __arena_reset(a0=mark)
        # rewinds the bump pointer. A mark beyond current use (or
        # negative) is a defined trap, never a wild pointer.
        t.label("__arena_mark")
        t.e("  la t0, __arena_ptr"); t.e("  ld a0, 0(t0)")
        t.e("  la t1, __arena"); t.e("  sub a0, a0, t1"); t.e("  ret")
        t.label("__arena_reset")
        t.e("  bltz a0, __trap_arena")
        t.e("  la t0, __arena_ptr"); t.e("  ld t1, 0(t0)")
        t.e("  la t2, __arena"); t.e("  add t3, t2, a0")
        t.e("  bgtu t3, t1, __trap_arena")
        t.e("  sd t3, 0(t0)"); t.e("  ret")
        for name in ("bounds","div0","alloc","arena"):
            t.label(f"__trap_{name}")
            t.e(f"  la a0, .Lmsg_{name}"); t.e(f"  li a1, {MSGS[name].__len__()}")
            t.e("  call __print_str")
            t.e("  li a0, 0xdead"); t.e("  li a1, 1"); t.e("  ebreak")
        # host builtins on bare metal: defined failure, no filesystem
        t.comment("host builtins: bare metal has no files/argv")
        for nm in ("__eprint_str","__eprint_i64","__eprint_bool"):
            t.label(nm); t.e(f"  j __print_{nm.split('_')[-1]}")
        t.label("__exit")
        t.e("  mv a1, a0"); t.e("  li a0, 0xdead"); t.e("  ebreak")
        t.label("__nargs"); t.e("  li a0, 0"); t.e("  ret")
        for nm in ("__arg","__readfile"):
            t.label(nm); t.e("  li a0, 0"); t.e("  li a1, 0"); t.e("  ret")
        t.label("__writefile"); t.e("  li a0, 0"); t.e("  ret")

    def runtime_x86(s):
        t=s.t
        if s.has_extern:
            t.comment("runtime: C entry main (extern fn present; "
                      "link with libc, e.g. clang prog.o -lX11)")
            t.label("main")
            t.e("  movsxd rax, edi"); t.e("  mov [rip+__argc], rax")
            t.e("  mov [rip+__argv], rsi")
            t.e("  mov [rip+__ext_saved_rsp], rsp")
            t.e("  lea rsp, [rip+__stack_top]")
            t.e("  call __init_globals")
            t.e("  call tok_main")
            t.e("  mov rsp, [rip+__ext_saved_rsp]")
            t.e("  ret")
        else:
            t.comment("runtime: _start, write(2) print, arena, traps")
            t.label("_start")
            t.e("  mov rax, [rsp]"); t.e("  mov [rip+__argc], rax")
            t.e("  lea rax, [rsp+8]"); t.e("  mov [rip+__argv], rax")
            t.e("  lea rsp, [rip+__stack_top]")
            t.e("  call __init_globals")
            t.e("  call tok_main")
            t.e("  mov rdi, rax"); t.e("  mov rax, 60"); t.e("  syscall")
        # __print_str(rax=ptr, rdx=len)
        t.label("__print_str")
        t.e("  mov rsi, rax"); t.e("  mov rdi, [rip+__out_fd]")
        t.e("  mov rax, 1"); t.e("  syscall"); t.e("  ret")
        for nm in ("str","i64","bool"):
            t.label(f"__eprint_{nm}")
            t.e("  mov qword ptr [rip+__out_fd], 2")
            t.e(f"  call __print_{nm}")
            t.e("  mov qword ptr [rip+__out_fd], 1")
            t.e("  ret")
        # __print_i64(rax)
        t.label("__print_i64")
        t.e("  sub rsp, 64"); t.e("  mov rcx, rax")
        t.e("  lea rsi, [rsp+48]")
        t.e("  test rcx, rcx"); t.e("  jns .Lpi_pos")
        t.e("  push rcx"); t.e("  push rsi")
        t.e("  lea rax, [rip+.Lminus]"); t.e("  mov rdx, 1")
        t.e("  call __print_str"); t.e("  pop rsi"); t.e("  pop rcx")
        t.e("  neg rcx")
        t.label(".Lpi_pos")
        t.e("  test rcx, rcx"); t.e("  jnz .Lpi_loop")
        t.e("  dec rsi"); t.e("  mov byte ptr [rsi], 48"); t.e("  jmp .Lpi_out")
        t.label(".Lpi_loop"); t.e("  test rcx, rcx"); t.e("  jz .Lpi_out")
        t.e("  mov rax, rcx"); t.e("  xor rdx, rdx"); t.e("  mov r8, 10")
        t.e("  div r8"); t.e("  add rdx, 48")
        t.e("  dec rsi"); t.e("  mov [rsi], dl"); t.e("  mov rcx, rax")
        t.e("  jmp .Lpi_loop")
        t.label(".Lpi_out")
        t.e("  lea rdx, [rsp+48]"); t.e("  sub rdx, rsi"); t.e("  mov rax, rsi")
        t.e("  call __print_str"); t.e("  add rsp, 64"); t.e("  ret")
        t.e(".section .rodata"); t.label(".Lminus"); t.e("  .byte 45")
        t.e(".section .text")
        t.label("__print_bool")
        t.e("  test rax, rax"); t.e("  jz .Lpb_f")
        t.e("  lea rax, [rip+.Lmsg_true]"); t.e("  mov rdx, 4")
        t.e("  jmp __print_str")
        t.label(".Lpb_f")
        t.e("  lea rax, [rip+.Lmsg_false]"); t.e("  mov rdx, 5")
        t.e("  jmp __print_str")
        t.label("__alloc")
        t.e("  test rax, rax"); t.e("  js __trap_alloc")
        t.e("  add rax, 15"); t.e("  and rax, -16")
        t.e("  mov rcx, [rip+__arena_ptr]")
        t.e("  lea rdx, [rcx+rax]"); t.e("  lea r8, [rip+__arena_end]")
        t.e("  cmp rdx, r8"); t.e("  ja __trap_alloc")
        t.e("  mov [rip+__arena_ptr], rdx"); t.e("  mov rax, rcx"); t.e("  ret")
        t.label("__arena_mark")
        t.e("  mov rax, [rip+__arena_ptr]")
        t.e("  lea rcx, [rip+__arena]"); t.e("  sub rax, rcx"); t.e("  ret")
        t.label("__arena_reset")
        t.e("  test rax, rax"); t.e("  js __trap_arena")
        t.e("  lea rcx, [rip+__arena]"); t.e("  lea rdx, [rcx+rax]")
        t.e("  cmp rdx, [rip+__arena_ptr]"); t.e("  ja __trap_arena")
        t.e("  mov [rip+__arena_ptr], rdx"); t.e("  ret")
        for name in ("bounds","div0","alloc","arena"):
            t.label(f"__trap_{name}")
            t.e(f"  lea rax, [rip+.Lmsg_{name}]")
            t.e(f"  mov rdx, {len(MSGS[name])}")
            t.e("  call __print_str")
            t.e("  mov rdi, 1"); t.e("  mov rax, 60"); t.e("  syscall")
        t.comment("host builtins: exit/nargs/arg/readfile/writefile")
        t.label("__exit")
        t.e("  mov rdi, rax"); t.e("  mov rax, 60"); t.e("  syscall")
        t.label("__nargs"); t.e("  mov rax, [rip+__argc]"); t.e("  ret")
        t.label("__arg")  # rax=index -> rax=ptr rdx=len, empty if out of range
        t.e("  cmp rax, [rip+__argc]"); t.e("  jae .Larg_empty")
        t.e("  mov rcx, [rip+__argv]"); t.e("  mov rax, [rcx+rax*8]")
        t.e("  xor rdx, rdx")
        t.label(".Larg_len"); t.e("  cmp byte ptr [rax+rdx], 0")
        t.e("  je .Larg_done"); t.e("  inc rdx"); t.e("  jmp .Larg_len")
        t.label(".Larg_done"); t.e("  ret")
        t.label(".Larg_empty")
        t.e("  xor rax, rax"); t.e("  xor rdx, rdx"); t.e("  ret")
        # __readfile(rax=path,rdx=len) -> rax=ptr rdx=len, empty on failure
        t.label("__readfile")
        t.e("  push rbx"); t.e("  push r12"); t.e("  push r13"); t.e("  push r14")
        t.e("  sub rsp, 1200")
        t.e("  cmp rdx, 1024"); t.e("  jae .Lrf_fail")
        t.e("  xor rcx, rcx")
        t.label(".Lrf_copy"); t.e("  cmp rcx, rdx"); t.e("  jae .Lrf_copied")
        t.e("  mov r8b, [rax+rcx]"); t.e("  mov [rsp+rcx], r8b")
        t.e("  inc rcx"); t.e("  jmp .Lrf_copy")
        t.label(".Lrf_copied"); t.e("  mov byte ptr [rsp+rcx], 0")
        t.e("  mov rax, 257"); t.e("  mov rdi, -100"); t.e("  mov rsi, rsp")
        t.e("  xor rdx, rdx"); t.e("  xor r10, r10"); t.e("  syscall")
        t.e("  test rax, rax"); t.e("  js .Lrf_fail")
        t.e("  mov rbx, rax")
        t.e("  mov rax, 5"); t.e("  mov rdi, rbx"); t.e("  lea rsi, [rsp+1024]")
        t.e("  syscall"); t.e("  test rax, rax"); t.e("  js .Lrf_closefail")
        t.e("  mov r12, [rsp+1072]")  # st_size
        t.e("  cmp r12, 0"); t.e("  jle .Lrf_closefail")
        t.e("  mov rax, r12"); t.e("  call __alloc")
        t.e("  mov r13, rax"); t.e("  xor r14, r14")
        t.label(".Lrf_read"); t.e("  cmp r14, r12"); t.e("  jae .Lrf_done")
        t.e("  xor rax, rax"); t.e("  mov rdi, rbx")
        t.e("  lea rsi, [r13+r14]"); t.e("  mov rdx, r12"); t.e("  sub rdx, r14")
        t.e("  syscall"); t.e("  test rax, rax"); t.e("  jle .Lrf_done")
        t.e("  add r14, rax"); t.e("  jmp .Lrf_read")
        t.label(".Lrf_done")
        t.e("  mov rax, 3"); t.e("  mov rdi, rbx"); t.e("  syscall")
        t.e("  mov rax, r13"); t.e("  mov rdx, r14"); t.e("  jmp .Lrf_out")
        t.label(".Lrf_closefail")
        t.e("  mov rax, 3"); t.e("  mov rdi, rbx"); t.e("  syscall")
        t.label(".Lrf_fail"); t.e("  xor rax, rax"); t.e("  xor rdx, rdx")
        t.label(".Lrf_out")
        t.e("  add rsp, 1200"); t.e("  pop r14"); t.e("  pop r13")
        t.e("  pop r12"); t.e("  pop rbx"); t.e("  ret")
        # __writefile(rdi=path,rsi=len,rdx=data,rcx=len) -> rax bool
        t.label("__writefile")
        t.e("  push rbx"); t.e("  push r12"); t.e("  push r13"); t.e("  push r14")
        t.e("  sub rsp, 1032")
        t.e("  mov r12, rdx"); t.e("  mov r13, rcx"); t.e("  xor r14, r14")
        t.e("  cmp rsi, 1024"); t.e("  jae .Lwf_fail")
        t.e("  xor rcx, rcx")
        t.label(".Lwf_copy"); t.e("  cmp rcx, rsi"); t.e("  jae .Lwf_copied")
        t.e("  mov r8b, [rdi+rcx]"); t.e("  mov [rsp+rcx], r8b")
        t.e("  inc rcx"); t.e("  jmp .Lwf_copy")
        t.label(".Lwf_copied"); t.e("  mov byte ptr [rsp+rcx], 0")
        t.e("  mov rax, 257"); t.e("  mov rdi, -100"); t.e("  mov rsi, rsp")
        t.e("  mov rdx, 577"); t.e("  mov r10, 420"); t.e("  syscall")
        t.e("  test rax, rax"); t.e("  js .Lwf_fail")
        t.e("  mov rbx, rax")
        t.label(".Lwf_write"); t.e("  cmp r14, r13"); t.e("  jae .Lwf_done")
        t.e("  mov rax, 1"); t.e("  mov rdi, rbx")
        t.e("  lea rsi, [r12+r14]"); t.e("  mov rdx, r13"); t.e("  sub rdx, r14")
        t.e("  syscall"); t.e("  test rax, rax"); t.e("  jle .Lwf_closefail")
        t.e("  add r14, rax"); t.e("  jmp .Lwf_write")
        t.label(".Lwf_done")
        t.e("  mov rax, 3"); t.e("  mov rdi, rbx"); t.e("  syscall")
        t.e("  mov rax, 1"); t.e("  jmp .Lwf_out")
        t.label(".Lwf_closefail")
        t.e("  mov rax, 3"); t.e("  mov rdi, rbx"); t.e("  syscall")
        t.label(".Lwf_fail"); t.e("  xor rax, rax")
        t.label(".Lwf_out")
        t.e("  add rsp, 1032"); t.e("  pop r14"); t.e("  pop r13")
        t.e("  pop r12"); t.e("  pop rbx"); t.e("  ret")

# ---------------------------------------------------------------- driver
LINK_RISCV="""ENTRY(_start)
SECTIONS { . = 0x80000000;
  .text : { *(.text) } .rodata : { *(.rodata) }
  .data : { *(.data) } .bss : { *(.bss) } }
"""

def compile_source(src,target_name,opt=True):
    lines=src.splitlines()
    fns=Parser(lex(src),lines).parse_program()
    Checker(fns).run()
    # argument-register budget differs per target; check BEFORE
    # optimisation so inlining/dead-function elimination cannot
    # make an over-budget function compile in one mode only
    tgt=RiscV() if target_name=="riscv64" else X86()
    for f in fns:
        if f[0]!="fn": continue
        types=build_types(fns)
        n=sum(reg_slots(ty,types) for _,ty in f[3])
        if f[6] is not None and is_agg(f[4],types) and \
           types[f[4]]["size"]>16:
            n+=1  # hidden sret pointer
        # Tok functions: registers only. extern fn: the C ABI
        # spills extra arguments to the stack (up to 16 slots).
        limit=16 if f[6] is None else len(tgt.argregs)
        if n>limit:
            raise Err(f"{f[2]} needs {n} argument registers; "
                      f"{target_name} subset allows {limit}",f[1])
    if opt: fns=optimise(fns)
    return Gen(fns,tgt,lines,opt=opt).generate()

def build_elf(asm_path,elf_path,target_name,libs=(),extern=False):
    obj=asm_path+".o"
    if target_name=="riscv64":
        subprocess.run(["clang","--target=riscv64","-march=rv64im",
                        "-mabi=lp64","-c",asm_path,"-o",obj],check=True)
        ld=asm_path+".ld"
        open(ld,"w").write(LINK_RISCV)
        subprocess.run(["ld.lld","-T",ld,obj,"-o",elf_path],check=True)
    else:
        subprocess.run(["clang","-c",asm_path,"-o",obj],check=True)
        if extern or libs:
            # C runtime + libc (and any --link libraries): the
            # generated main is called by crt, which initialises
            # libc before any extern fn runs.
            subprocess.run(["clang",obj,"-o",elf_path]+
                           [f"-l{lib}" for lib in libs],check=True)
        else:
            subprocess.run(["ld","-o",elf_path,obj],check=True)

def main(argv):
    args=[]; target="riscv64"; elf=False; out=None; opt=True; libs=[]
    i=1
    while i<len(argv):
        a=argv[i]
        if a=="--target": target=argv[i+1]; i+=2; continue
        if a=="--elf": elf=True
        elif a=="--no-opt": opt=False
        elif a=="-o": out=argv[i+1]; i+=1
        elif a=="--link": libs.append(argv[i+1]); i+=1
        elif a.startswith("-"):
            print(f"tokc: unknown option {a}",file=sys.stderr); return 2
        else: args.append(a)
        i+=1
    if len(args)!=1 or target not in ("riscv64","x86_64"):
        print(__doc__); return 2
    src_path=args[0]
    src=open(src_path).read()
    try:
        asm=compile_source(src,target,opt=opt)
    except Err as ex:
        print(f"tokc: {src_path}: {ex}",file=sys.stderr); return 1
    except RecursionError:
        print(f"tokc: {src_path}: expression nested too deeply",
              file=sys.stderr); return 1
    except Exception as ex:  # never a traceback for user input
        print(f"tokc: {src_path}: internal error: {ex}",
              file=sys.stderr); return 1
    base=out or os.path.splitext(src_path)[0]
    if base.endswith(".elf") or base.endswith(".s"):
        base=os.path.splitext(base)[0]
    asm_path=base+".s"; open(asm_path,"w").write(asm)
    print(f"wrote {asm_path} ({len(asm)} bytes, {target})")
    if elf:
        elf_path=base+".elf"
        build_elf(asm_path,elf_path,target,libs=libs,
                  extern="\n.globl main\n" in asm)
        print(f"wrote {elf_path} ({os.path.getsize(elf_path)} bytes)")
    return 0


# ---------------------------------------------------------------- optimise
# AST pass (both targets) + codegen flags. Every transform preserves
# defined behaviour: division by zero still traps (never folded),
# overflow wraps exactly as the runtime does, and an expression with
# a possible trap (index/call) is never deleted by an identity rule.
def _wrap64(v):
    v&= (1<<64)-1
    return v-(1<<64) if v>=(1<<63) else v

def _count_nodes(e):
    if isinstance(e,list): return sum(_count_nodes(x) for x in e)
    if not isinstance(e,tuple): return 0
    return 1+sum(_count_nodes(x) for x in e[2:])

def _subst(e,mapping):
    if isinstance(e,list): return [_subst(x,mapping) for x in e]
    if not isinstance(e,tuple): return e
    if e[0]=="var" and e[2] in mapping: return mapping[e[2]]
    return tuple(_subst(x,mapping) for x in e)

def _uses(e,name):
    if isinstance(e,list): return sum(_uses(x,name) for x in e)
    if not isinstance(e,tuple): return 0
    return (1 if e[0]=="var" and e[2]==name else 0)+\
           sum(_uses(x,name) for x in e[2:])

def optimise(fns):
    by_name={f[2]:f for f in fns if f[0]=="fn"}
    global_names={f[2] for f in fns if f[0]=="global"}
    # inline candidates: pure, one ret expression, small, no calls
    inline={}
    for f in fns:
        if f[0]!="fn" or f[2]=="main" or f[5] or f[6] is None or \
           len(f[6])!=1 or f[6][0][0]!="ret":
            continue
        body=f[6][0][2]
        if body is None or _count_nodes(body)>14: continue
        def has_call(e):
            if isinstance(e,list): return any(has_call(x) for x in e)
            return isinstance(e,tuple) and (
                (e[0]=="call" and e[2] not in INTS and e[2]!="len") or
                any(has_call(x) for x in e[2:]))
        # never inline a body that reads a global: at the call
        # site that name may be shadowed by a local, and the
        # substituted body would capture the local (wrong value)
        params={p for p,_ in f[3]}
        def reads_global(e):
            if isinstance(e,list): return any(reads_global(x) for x in e)
            return isinstance(e,tuple) and (
                (e[0]=="var" and e[2] in global_names
                 and e[2] not in params) or
                any(reads_global(x) for x in e[2:]))
        def has_agg(e):
            if isinstance(e,list): return any(has_agg(x) for x in e)
            return isinstance(e,tuple) and (
                e[0] in ("structlit","dotcall","field","match") or
                any(has_agg(x) for x in e[2:]))
        types=build_types(fns)
        if not has_call(body) and not reads_global(body) and \
           not has_agg(body) and not is_agg(f[4],types) and \
           not any(is_agg(pt,types) for _,pt in f[3]):
            inline[f[2]]=f

    def expr(e):
        tag=e[0]
        if tag=="call" and e[2] in inline:
            f=inline[e[2]]; args=[expr(a) for a in e[3]]
            body=f[6][0][2]
            ok=all(_uses(body,p)<=1 or a[0] in ("var","int","char","bool")
                   for a,(p,_) in zip(args,f[3]))
            if ok:
                return expr(_subst(body,{p:a for a,(p,_) in zip(args,f[3])}))
        if tag=="call":
            e=(e[0],e[1],e[2],[expr(a) for a in e[3]])
            if e[2]=="len" and e[3][0][0]=="str":
                return ("int",e[1],len(e[3][0][2].encode()))
            if e[2]=="len" and e[3][0][0]=="array":
                return ("int",e[1],len(e[3][0][2]))
            if e[2]=="i64" and e[3][0][0]=="int":
                return ("int",e[1],_wrap64(e[3][0][2]))
            # u8(x)/i32(x) of a literal is NOT folded to a bare
            # int: the literal is untyped, so the declaration /
            # return / element would silently become i64 and
            # narrow wrapping would be lost optimised-only
            return e
        if tag=="array":
            return (e[0],e[1],[expr(x) for x in e[2]])
        if tag=="index":
            return (e[0],e[1],expr(e[2]),expr(e[3]))
        if tag=="field":
            return (e[0],e[1],expr(e[2]),e[3])
        if tag=="dotcall":
            return (e[0],e[1],e[2],e[3],[expr(x) for x in e[4]])
        if tag=="structlit":
            return (e[0],e[1],e[2],[(n,expr(x)) for n,x in e[3]])
        if tag=="match":
            return (e[0],e[1],expr(e[2]),
                    [(v,b,stmts(body) if is_block else expr(body),
                      is_block) for v,b,body,is_block in e[3]])
        if tag=="un":
            x=expr(e[3])
            if x[0]=="int" and e[2]=="-": return ("int",e[1],_wrap64(-x[2]))
            if x[0]=="bool" and e[2]=="!": return ("bool",e[1],not x[2])
            return (e[0],e[1],e[2],x)
        if tag=="bin":
            op,l,r=e[2],expr(e[3]),expr(e[4])
            if op=="&&":
                if l[0]=="bool": return r if l[2] else ("bool",e[1],False)
                if r[0]=="bool" and not r[2] and l[0] in ("var","bool"):
                    return ("bool",e[1],False)
            if op=="||":
                if l[0]=="bool": return ("bool",e[1],True) if l[2] else r
            # identities that keep evaluation of the other side
            if op=="+" and r==("int",r[1],0): return l
            if op=="+" and l[0]=="int" and l[2]==0: return r
            if op=="-" and r[0]=="int" and r[2]==0: return l
            if op=="*" and r[0]=="int" and r[2]==1: return l
            if op=="*" and l[0]=="int" and l[2]==1: return r
            if op=="*" and r[0]=="int" and r[2]==0 and l[0]=="int":
                # not for a narrow variable: a bare int literal
                # would lose the u8/i32 type of the result
                return ("int",e[1],0)
            if op=="/" and r[0]=="int" and r[2]==1: return l
            if l[0]=="int" and r[0]=="int":
                a,b=l[2],r[2]
                if op=="+": return ("int",e[1],_wrap64(a+b))
                if op=="-": return ("int",e[1],_wrap64(a-b))
                if op=="*": return ("int",e[1],_wrap64(a*b))
                if op in ("/","%") and b!=0:
                    q=abs(a)//abs(b)
                    if (a<0)!=(b<0): q=-q
                    return ("int",e[1],_wrap64(q if op=="/" else a-q*b))
                if op in ("==","!=","<","<=",">",">="):
                    v={"==":a==b,"!=":a!=b,"<":a<b,"<=":a<=b,
                       ">":a>b,">=":a>=b}[op]
                    return ("bool",e[1],v)
            return (e[0],e[1],op,l,r)
        return e

    def stmts(ss):
        out=[]
        for st in ss:
            tag=st[0]
            if tag=="decl": st=(tag,st[1],st[2],expr(st[3]))
            elif tag=="assign":
                tgt=st[2]
                if tgt[0]=="index": tgt=(tgt[0],tgt[1],expr(tgt[2]),expr(tgt[3]))
                st=(tag,st[1],tgt,st[3],expr(st[4]))
            elif tag=="ret":
                st=(tag,st[1],expr(st[2]) if st[2] else None)
            elif tag=="expr": st=(tag,st[1],expr(st[2]))
            elif tag=="if":
                c=expr(st[2])
                # do NOT splice a constant branch into the parent
                # block: its declarations are scoped to the branch
                # and splicing would let a shadow leak out
                st=(tag,st[1],c,stmts(st[3]),stmts(st[4]))
            elif tag=="forrange":
                st=(tag,st[1],st[2],expr(st[3]),expr(st[4]),stmts(st[5]))
            elif tag=="forslice":
                st=(tag,st[1],st[2],expr(st[3]),stmts(st[4]))
            elif tag=="forcond":
                c=expr(st[2])
                if c[0]=="bool" and not c[2]: continue
                st=(tag,st[1],c,stmts(st[3]))
            out.append(st)
            if tag=="ret": break          # dead code after ret
        return out

    fns=[(f[0],f[1],f[2],expr(f[3])) if f[0]=="global" else
         f if f[0] in ("struct","enum") or f[6] is None else
         (f[0],f[1],f[2],f[3],f[4],f[5],stmts(f[6])) for f in fns]
    # dead-function elimination: keep only what main reaches
    reach={"main"}; work=["main"]
    by={f[2]:f for f in fns if f[0]=="fn"}
    def calls_in(x,acc):
        if isinstance(x,tuple):
            if x and x[0]=="call" and x[2] in by: acc.add(x[2])
            for y in x: calls_in(y,acc)
        elif isinstance(x,list):
            for y in x: calls_in(y,acc)
    # calls from global initialisers also keep functions alive
    for f in fns:
        if f[0]=="global":
            acc=set(); calls_in(f[3],acc)
            for c in acc-reach: reach.add(c); work.append(c)
    while work:
        f=by[work.pop()]; acc=set(); calls_in(f[6],acc)
        for c in acc-reach: reach.add(c); work.append(c)
    return [f for f in fns if f[0]!="fn" or f[2] in reach]

def peephole(lines,target_name):
    """Remove push/pop pairs, self-moves, jumps to the next label."""
    changed=True
    while changed:
        changed=False; out=[]; i=0
        while i<len(lines):
            if target_name=="riscv64" and i+3<len(lines) and \
               lines[i]=="  addi sp, sp, -16" and \
               re.match(r"  sd (a[01]), 0\(sp\)$",lines[i+1]) and \
               lines[i+3]=="  addi sp, sp, 16":
                m=re.match(r"  ld (\w+), 0\(sp\)$",lines[i+2])
                src=re.match(r"  sd (a[01]), 0\(sp\)$",lines[i+1]).group(1)
                if m:
                    if m.group(1)!=src: out.append(f"  mv {m.group(1)}, {src}")
                    i+=4; changed=True; continue
            if target_name=="x86_64" and i+1<len(lines):
                m1=re.match(r"  push (\w+)$",lines[i])
                m2=re.match(r"  pop (\w+)$",lines[i+1])
                if m1 and m2:
                    if m1.group(1)!=m2.group(1):
                        out.append(f"  mov {m2.group(1)}, {m1.group(1)}")
                    i+=2; changed=True; continue
            if re.match(r"  (mv|mov) (\w+), \2$",lines[i]):
                i+=1; changed=True; continue
            m=re.match(r"  (?:j|jmp) (\.L\w+)$",lines[i])
            if m and i+1<len(lines) and lines[i+1]==m.group(1)+":":
                i+=1; changed=True; continue
            out.append(lines[i]); i+=1
        lines=out
    return lines

if __name__=="__main__":
    sys.exit(main(sys.argv))
