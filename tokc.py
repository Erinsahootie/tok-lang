#!/usr/bin/env python3
"""tokc — compiler for Tok, a small language for AI authors.

Targets (--target NAME, default riscv64):
    riscv64        RISC-V bare-metal ELF, runs in risky (proven)
    riscv64-linux  RISC-V Linux ELF (lp64d): own _start + raw
                   syscalls when no extern fn (static, no libc);
                   C entry main + libc/musl when extern fn is
                   present, like x86_64-linux
    x86_64         x86-64 Linux ELF, native (proven; alias
                   x86_64-linux)
    x86_64-windows Windows x86-64 PE32+ .exe, Win32 I/O, no CRT
                   (proven on GitHub's Windows runner)
    x86_64-macos   macOS x86-64 Mach-O, libSystem (proven on
                   GitHub's Intel macOS runner)
    arm64-macos    macOS arm64 Mach-O, libSystem, ad-hoc signed
                   (both compilers; cross-linked, not run on
                   real hardware)
    wasm           WebAssembly module (.wasm bytes, both
                   compilers byte-identical; env host contract
                   in docs/WASM.md)
    wasm-wasi      WebAssembly WASI module (.wasm bytes;
                   wasi_snapshot_preview1 imports, the env
                   runtime contract via in-module wrappers;
                   docs/WASM.md)

    tokc.py prog.tok                        -> prog.s (assembly)
    tokc.py prog.tok --target x86_64 --exe  -> prog.s + prog.elf
    tokc.py prog.tok --target x86_64-windows --exe -> prog.exe
    tokc.py prog.tok --target arm64-macos --exe    -> prog
        (--elf is kept as an alias of --exe; --link NAME adds a
        library for extern fn programs, repeatable)
    tokc.py lib.tok --target x86_64 --lib   -> lib.s (no entry
        point, no main required; `export fn` symbols + tok_init
        for a C/Rust host to link)
    --arena-mib N sizes the BSS bump arena in MiB (default 64,
        1..4096; embedders such as tok-js in Pluto raise it)
    --prove checks every promise/ensures clause (math proofing
        for security, docs/PROOF.md) before emitting code; an
        unproved promise fails the build. Compile-time only,
        zero runtime cost: proved code is byte-identical.
    --no-avx2 forces the SSE2 2-lane vector path on x86-64
        (default: AVX2 4-lane behind runtime cpuid/xgetbv
        dispatch for trips of 16+, SSE2 otherwise)
    --help / -h prints this text; --version prints the version
        (both compilers; usage errors go to stderr, exit 2)

Assembly carries the source line above each block. Design notes
live in SPEC.md. One readable pass per stage: lex -> parse ->
check -> emit. No dependencies.
"""
import re, struct, subprocess, sys, os

VERSION = "0.8.0"  # keep in sync with VERSION (tests/run_version.py)

# ---------------------------------------------------------------- lex
KEYWORDS = {"fn","ret","if","else","for","in","break","continue",
            "true","false","extern","export","struct","enum","match",
            "promise","ensures","invariant","decreases"}
THREE = ["<<=",">>="]
TWO = ["->","..",":=","==","!=","<=",">=","&&","||","+=","-=","*=","/=","%=","&=","|=","^=","<<",">>","=>"]
ONE = set("(){}[],:;+-*/%<>=!.?&|^~")
ESC = {"n":"\n","t":"\t","r":"\r","0":"\0","\\":"\\",'"':'"',"'":"'"}

class Err(Exception):
    def __init__(self, msg, line=None):
        super().__init__(f"line {line}: {msg}" if line else msg)

def _enc(s):
    # Source is bytes (tokc.tok lexes bytes): non-UTF-8 bytes
    # in strings/comments round-trip via surrogateescape, so
    # both compilers accept the same files and emit the same
    # string bytes. Identifiers/digits stay ASCII (lex).
    return s.encode("utf-8","surrogateescape")

class Tok:
    __slots__=("kind","val","line")
    def __init__(s,kind,val,line): s.kind,s.val,s.line=kind,val,line
    def __repr__(s): return f"<{s.kind} {s.val!r} @{s.line}>"

# Tokenise Tok source into Tok tokens with line numbers (compiler stage 1).
def lex(src):
    toks=[]; i=0; line=1; n=len(src)
    while i<n:
        c=src[i]
        if c=="\n": line+=1; i+=1; continue
        if c in " \t\r": i+=1; continue
        if src.startswith("//",i):
            while i<n and src[i]!="\n": i+=1
            continue
        if c.isascii() and (c.isalpha() or c=="_"):
            j=i
            while j<n and src[j].isascii() and \
                    (src[j].isalnum() or src[j]=="_"): j+=1
            w=src[i:j]
            toks.append(Tok("kw" if w in KEYWORDS else "id",w,line)); i=j; continue
        if c in "0123456789":
            j=i
            if src.startswith("0x",i):
                j=i+2
                while j<n and (src[j] in "0123456789abcdefABCDEF_"): j+=1
                if not src[i+2:j].replace("_",""):
                    raise Err("hex literal needs at least one "
                              "digit after 0x",line)
                v=int(src[i:j].replace("_",""),16)
                # hex is a 64-bit pattern: 0xffff... is -1,
                # 0x8000... is -9223372036854775808 (decision
                # 2026-12-22). Decimal keeps the 2^63 cap.
                if v>2**64-1:
                    raise Err("integer literal too large (hex max "
                              "0xffffffffffffffff, a 64-bit "
                              "pattern)",line)
                if v>=2**63: v-=2**64
                toks.append(Tok("int",v,line)); i=j; continue
            while j<n and (src[j] in "0123456789" or src[j]=="_"): j+=1
            is_float=False
            # 1.5 / 1e10 / 1.5e-3; a '.' only joins if a digit
            # follows, so 0..n ranges and field access still lex
            if j+1<n and src[j]=="." and src[j+1] in "0123456789":
                is_float=True; j+=1
                while j<n and (src[j] in "0123456789" or src[j]=="_"): j+=1
            if j<n and src[j] in "eE":
                k=j+1
                if k<n and src[k] in "+-": k+=1
                if k<n and src[k] in "0123456789":
                    is_float=True; j=k
                    while j<n and (src[j] in "0123456789" or src[j]=="_"): j+=1
            text=src[i:j].replace("_","")
            if is_float:
                toks.append(Tok("float",(float(text),text),line))
            else:
                v=int(text)
                if v>2**63:
                    raise Err("integer literal too large (max "
                              "magnitude 9223372036854775808, "
                              "for -9223372036854775808)",line)
                toks.append(Tok("int",v,line))
            i=j; continue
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
                if src[i+2]!="'" or ord(src[i+1])>127:
                    raise Err("char literal is one character",line)
                v=ord(src[i+1]); i+=3
            toks.append(Tok("char",v,line)); continue
        three=src[i:i+3]
        if three in THREE:
            toks.append(Tok("sym",three,line)); i+=3; continue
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
        s.toks=toks; s.i=0; s.lines=src_lines; s.closure_n=0
        s.depth=0  # shared parser nesting cap (both compilers)
        s.fn_sig_order=[]  # fn types in intern order (wasm parity)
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

    # Parse a whole program: type declarations, globals and functions.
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
            elif t.kind=="kw" and t.val=="export":
                fns.append(s.parse_fn(export=True))
            elif t.kind=="kw" and t.val in ("struct","enum"):
                fns.append(s.parse_type_decl())
            else:
                fns.append(s.parse_fn())
        return fns

    # Parse one struct/enum type declaration.
    def parse_type_decl(s):
        kw=s.next(); name=s.expect_id().val
        s.expect("{"); members=[]; invariant=None
        while not s.accept("}"):
            if s.peek().kind=="eof":
                raise Err(f"unterminated {kw.val} declaration",kw.line)
            if s.peek_is("invariant"):
                # struct invariant (docs/PROOF.md phase 2): one
                # clause, after the fields, before }
                if kw.val!="struct":
                    raise Err("enum cannot carry an invariant clause",
                              s.peek().line)
                if invariant is not None:
                    raise Err("duplicate invariant clause",
                              s.peek().line)
                s.next(); invariant=s.parse_expr()
                s.accept(","); s.expect("}"); break
            m=s.expect_id().val
            if kw.val=="struct":
                s.expect(":"); members.append((m,s.parse_type()))
            elif s.accept("("):
                members.append((m,s.parse_type())); s.expect(")")
            else:
                members.append((m,None))
            if not s.accept(","):
                if s.peek_is("invariant"): continue
                s.expect("}"); break
        return (kw.val,kw.line,name,members,invariant)

    # Parse a type annotation, including slice and result types.
    def parse_type(s):
        # Parser recursion cap, mirrored in tokc.tok (whose
        # 16 MiB BSS stack corrupts the arena past it): 4096
        # nested parse_expr/parse_stmt/parse_type frames
        # along one path, then a clean error in both.
        s.depth+=1
        if s.depth>4096:
            raise Err("type nested too deeply",s.peek().line)
        try: return s.parse_type_inner()
        finally: s.depth-=1
    def parse_type_inner(s):
        if s.accept("!"):
            inner=s.parse_type()
            if inner.startswith("!"):
                raise Err("!!T is not a type; one ! is enough",
                          s.peek().line)
            return "!"+inner
        if s.accept("["):
            s.expect("]")
            et=s.parse_type()
            if et.startswith("!"):
                raise Err("slice of !T is not in the subset",s.peek().line)
            return "[]"+et
        if s.peek_is("fn"):
            # fn value type: fn(i64,i64) -> i64 / fn(i64) !io
            s.next(); s.expect("("); pts=[]
            if not s.accept(")"):
                while True:
                    pts.append(s.parse_type())
                    if s.accept(")"): break
                    s.expect(",")
                    if s.accept(")"): break  # trailing comma
            ret="void"
            if s.accept("->"):
                ret="void" if s.peek().val=="void" and \
                    s.peek().kind=="id" and s.next() else s.parse_type()
            io=False
            if s.accept("!"):
                t=s.expect_id()
                if t.val!="io":
                    raise Err(f"unknown effect !{t.val} (only !io)",t.line)
                io=True
            ty=fn_type(pts,ret,io)
            if ty not in s.fn_sig_order: s.fn_sig_order.append(ty)
            return ty
        t=s.expect_id()
        return t.val  # scalar or declared struct/enum; checker validates

    # Parse one function declaration with signature, clauses and body.
    def parse_fn(s,extern=False,export=False):
        if extern: s.expect("extern")
        if export: s.expect("export")
        line=s.expect("fn").line
        name=s.expect_id().val
        s.expect("("); params=[]
        if not s.accept(")"):
            while True:
                p=s.expect_id().val; s.expect(":")
                params.append((p,s.parse_type()))
                if s.accept(")"): break
                s.expect(",")
                if s.accept(")"): break  # trailing comma
        ret="void"
        if s.accept("->"): ret=s.parse_type()
        io=False
        if s.accept("!"):
            t=s.expect_id()
            if t.val!="io": raise Err(f"unknown effect !{t.val} (only !io)",t.line)
            io=True
        # promise/ensures/decreases clauses (docs/PROOF.md): on
        # the signature, after the effect, before the body; each
        # at most once. decreases is the termination measure
        # (phase 4): recursive calls must strictly decrease it.
        promise=ensures=decreases=None
        while s.peek_is("promise","ensures","decreases"):
            kw=s.next()
            if kw.val=="promise" and promise is not None:
                raise Err("duplicate promise clause",kw.line)
            if kw.val=="ensures" and ensures is not None:
                raise Err("duplicate ensures clause",kw.line)
            if kw.val=="decreases" and decreases is not None:
                raise Err("duplicate decreases clause",kw.line)
            e=s.parse_expr()
            if kw.val=="promise": promise=e
            elif kw.val=="ensures": ensures=e
            else: decreases=e
        clauses=(promise,ensures,decreases) \
            if (promise or ensures or decreases) else None
        if extern:
            if clauses:
                raise Err("extern fn cannot carry "
                          "promise/ensures/decreases clauses "
                          "(promises prove pure Tok fns)",line)
            if s.peek_is("{"):
                raise Err("extern fn has no body",line)
            s.accept(";")
            return ("fn",line,name,params,ret,io,None,False,None,None,None)
        body=s.parse_block()
        # f[8]/f[9] are closure captures/env (synth fns);
        # promise clauses ride at f[10]
        return ("fn",line,name,params,ret,io,body,export,None,None,clauses)

    # Parse a { ... } statement block.
    def parse_block(s):
        s.expect("{"); stmts=[]
        while not s.accept("}"):
            if s.peek().kind=="eof": raise Err("unterminated block",s.peek().line)
            if s.accept(";"): continue
            stmts.append(s.parse_stmt())
            s.accept(";")
        return stmts

    # Parse one statement, attaching any leading invariant/decreases clauses.
    def parse_stmt(s):
        s.depth+=1
        if s.depth>4096:
            raise Err("blocks nested too deeply",s.peek().line)
        try: return s.parse_stmt_inner()
        finally: s.depth-=1
    def parse_stmt_inner(s):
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
            # each may carry `invariant F` before the block
            # (docs/PROOF.md phase 2); a for-cond invariant may
            # add `decreases E` (phase 4 termination measure),
            # riding as a ("bin",line,"decreases",F,E) node.
            # The invariant rides as the last tuple element,
            # never reaches codegen.
            def loop_inv():
                if not s.accept("invariant"): return None
                inv=s.parse_expr()
                if s.accept("decreases"):
                    inv=("bin",t.line,"decreases",inv,
                         s.parse_expr())
                return inv
            if s.peek().kind=="id" and s.peek(1).val=="in":
                var=s.next().val; s.next()
                first=s.parse_expr()
                if s.accept(".."):
                    hi=s.parse_expr()
                    inv=loop_inv()
                    return ("forrange",t.line,var,first,hi,
                            s.parse_block(),inv)
                inv=loop_inv()
                return ("forslice",t.line,var,first,s.parse_block(),inv)
            cond=s.parse_expr()
            inv=loop_inv()
            return ("forcond",t.line,cond,s.parse_block(),inv)
        if t.kind=="kw" and t.val in ("break","continue"):
            s.next(); return (t.val,t.line)
        # declaration / assignment / expression statement
        if t.kind=="id" and s.peek(1).val==":=":
            s.next(); s.next()
            return ("decl",t.line,t.val,s.parse_expr())
        if t.kind=="id" and s.peek(1).val in ("=","+=","-=","*=","/=","%=","&=","|=","^=","<<=",">>="):
            s.next(); op=s.next().val
            return ("assign",t.line,("var",t.line,t.val),op,s.parse_expr())
        e=s.parse_expr()
        if s.peek_is("=","+=","-=","*=","/=","%=","&=","|=","^=","<<=",">>="):
            op=s.next().val
            if e[0] not in ("index","field"):
                raise Err("can only assign to a variable, xs[i] or p.field",t.line)
            return ("assign",t.line,e,op,s.parse_expr())
        return ("expr",t.line,e)

    # expressions, lowest to highest precedence
    def parse_expr(s):
        s.depth+=1
        if s.depth>4096:
            raise Err("expression nested too deeply",
                      s.peek().line)
        try: return s.parse_or()
        finally: s.depth-=1
    def parse_or(s):
        e=s.parse_and()
        while s.accept("||"): e=("bin",e[1],"||",e,s.parse_and())
        return e
    def parse_and(s):
        e=s.parse_cmp()
        while s.accept("&&"): e=("bin",e[1],"&&",e,s.parse_cmp())
        return e
    def parse_cmp(s):
        # Rust-like: bitwise binds tighter than comparison, so
        # x & 0xff == 0 is (x & 0xff) == 0 (unlike C)
        e=s.parse_bitor()
        while s.peek_is("==","!=","<","<=",">",">="):
            op=s.next().val; e=("bin",e[1],op,e,s.parse_bitor())
        return e
    def parse_bitor(s):
        e=s.parse_bitxor()
        while s.accept("|"): e=("bin",e[1],"|",e,s.parse_bitxor())
        return e
    def parse_bitxor(s):
        e=s.parse_bitand()
        while s.accept("^"): e=("bin",e[1],"^",e,s.parse_bitand())
        return e
    def parse_bitand(s):
        e=s.parse_shift()
        while s.accept("&"): e=("bin",e[1],"&",e,s.parse_shift())
        return e
    def parse_shift(s):
        # shift below + - (Rust): a << 1 + 2 is a << (1 + 2)
        e=s.parse_add()
        while s.peek_is("<<",">>"):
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
        if t.kind=="sym" and t.val in ("-","!","~"):
            s.next(); return ("un",t.line,t.val,s.parse_unary())
        return s.parse_postfix()
    def parse_postfix(s):
        e=s.parse_atom()
        while True:
            if s.accept("["):
                idx=s.parse_expr(); s.expect("]")
                e=("index",e[1],e,idx); continue
            if s.accept("?"):
                e=("try",e[1],e); continue
            if s.accept("."):
                f=s.expect_id()
                if s.accept("("):
                    args=[]
                    if not s.accept(")"):
                        while True:
                            args.append(s.parse_expr())
                            if s.accept(")"): break
                            s.expect(",")
                            if s.accept(")"): break  # trailing comma
                    e=("dotcall",e[1],e,f.val,args)
                else:
                    e=("field",e[1],e,f.val)
                continue
            if s.accept("("):
                # indirect call: handlers[i](x), make()(x), (cb)(x)
                args=[]
                if not s.accept(")"):
                    while True:
                        args.append(s.parse_expr())
                        if s.accept(")"): break
                        s.expect(",")
                        if s.accept(")"): break  # trailing comma
                e=("icall",e[1],e,args)
                continue
            break
        return e

    # Parse a match expression and its arms.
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
    # Parse a primary expression: literal, name, call target or grouping.
    def parse_atom(s):
        t=s.next()
        if t.kind=="int": return ("int",t.line,t.val)
        if t.kind=="float": return ("float",t.line,t.val[0],t.val[1])
        if t.kind=="char": return ("char",t.line,t.val)
        if t.kind=="str": return ("str",t.line,t.val)
        if t.kind=="kw" and t.val=="ret":
            # `ret` as a variable names the return value, only
            # meaningful in an ensures clause (docs/PROOF.md);
            # anywhere else the checker/prover rejects it
            return ("var",t.line,"ret")
        if t.kind=="kw" and t.val=="true": return ("bool",t.line,True)
        if t.kind=="kw" and t.val=="false": return ("bool",t.line,False)
        if t.kind=="kw" and t.val=="match": return s.parse_match(t)
        if t.kind=="kw" and t.val=="fn":
            # inline closure: fn(x: i64) -> i64 { ... } or, in a
            # fn(...) context, shorthand fn(x) { ... } (param/ret/
            # effect filled from the context by the checker)
            s.expect("("); params=[]
            if not s.accept(")"):
                while True:
                    pn=s.expect_id().val
                    pt=s.parse_type() if s.accept(":") else None
                    params.append((pn,pt))
                    if s.accept(")"): break
                    s.expect(",")
                    if s.accept(")"): break  # trailing comma
            ret=None
            if s.accept("->"):
                ret="void" if s.peek().val=="void" and \
                    s.peek().kind=="id" and s.next() else s.parse_type()
            io=None
            if s.accept("!"):
                et=s.expect_id()
                if et.val!="io":
                    raise Err(f"unknown effect !{et.val} (only !io)",
                              et.line)
                io=True
            body=s.parse_block()
            s.closure_n+=1
            return ("closure",t.line,s.closure_n,params,ret,io,body)
        if t.kind=="sym" and t.val=="(":
            e=s.parse_expr(); s.expect(")"); return e
        if t.kind=="sym" and t.val=="[":
            elems=[]
            if not s.accept("]"):
                while True:
                    elems.append(s.parse_expr())
                    if s.accept("]"): break
                    s.expect(",")
                    if s.accept("]"): break  # trailing comma
            # [None] is the checker-filled type slot: an empty
            # literal's slice type comes from its context
            # (fits), like nty[] in tokc.tok
            return ("array",t.line,elems,[None])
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
                if t.val=="alloc" and (s.peek_is("fn") or s.peek_is("[")):
                    # alloc(fn(i64) -> i64, n) / alloc([]u8, n):
                    # slice of fn values / nested slices
                    fty=s.parse_type(); s.expect(",")
                    cnt=s.parse_expr(); s.accept(",")
                    s.expect(")")
                    return ("call",t.line,t.val,
                            [("typename",t.line,fty),cnt])
                args=[]
                if not s.accept(")"):
                    while True:
                        args.append(s.parse_expr())
                        if s.accept(")"): break
                        s.expect(",")
                        if s.accept(")"): break  # trailing comma
                return ("call",t.line,t.val,args)
            return ("var",t.line,t.val)
        raise Err(f"unexpected {t.val!r}",t.line)

# ---------------------------------------------------------------- check
INTS={"i64","i32","u8"}
RANGES={"u8":(0,255),"i32":(-2**31,2**31-1),"i64":(-2**63,2**63-1)}
BUILTINS={"print","eprint","len","alloc","sub","readfile","writefile",
          "nargs","arg","exit","addr","arena_mark","arena_reset",
          "ok","err","tryreadfile","trywritefile"}
# Math builtins (SPEC section 4): f64 -> f64, pure (no !io).
# Unlike BUILTINS these names are NOT reserved: a user fn or
# extern fn with the same name shadows the builtin, so existing
# code that declares `extern fn sqrt(...)` keeps compiling.
# Stage 1 lowers to hardware instructions on every target;
# stage 2 (LIBM) lowers to an auto-declared extern libm call
# (see _inject_libm) and needs a libc/libm at link time.
MATH1={"sqrt":1,"fabs":1,"floor":1,"ceil":1,"round":1,"trunc":1,
       "fmin":2,"fmax":2}
LIBM={"sin":1,"cos":1,"tan":1,"asin":1,"acos":1,"atan":1,
      "exp":1,"log":1,"log2":1,"log10":1,
      "atan2":2,"pow":2,"hypot":2}
def _math1_fold(name,vals):
    """Exact stage-1 result for literal arguments (optimiser).
    round is round-half-to-even; fmin/fmax propagate NaN and
    order -0 below +0; sqrt of a negative is NaN. NaN payloads
    are unspecified (hardware and fold may differ in bits)."""
    import math
    x=vals[0]
    if name=="sqrt":
        return math.sqrt(x) if x>=0 or x==0 else float("nan")
    if name=="fabs": return math.fabs(x)
    if name in ("floor","ceil","round","trunc"):
        if x!=x or x in (float("inf"),float("-inf")) or \
           abs(x)>=2.0**52:
            return x
        r=float({"floor":math.floor,"ceil":math.ceil,
                 "trunc":math.trunc}[name](x)) \
            if name!="round" else float(round(x))
        return math.copysign(r,x) if r==0 else r
    y=vals[1]
    if x!=x or y!=y: return float("nan")
    if x==y:  # also settles -0 vs +0
        sx=math.copysign(1.0,x); sy=math.copysign(1.0,y)
        if name=="fmin": return x if sx<sy else y
        return x if sx>sy else y
    return min(x,y) if name=="fmin" else max(x,y)
# Whether a type string is a result type (!T).
def is_result(t): return t.startswith("!")
# Inner type of a result type (!T -> T).
def result_inner(t): return t[1:]

# Whether a type string is a slice type ([]T).
def is_slice(t): return t.startswith("[]")
# Element type of a slice type ([]T -> T).
def elem(t): return t[2:]

# fn value type, canonical string: "fn(i64,i64) -> i64" or
# "fn(i64) -> void !io". A fat pointer (code_ptr, env_ptr),
# 16 bytes / 2 registers like a slice; the code pointer takes a
# hidden __tok_env first argument. Effects are strictly
# invariant: the whole string must match, !io included.
def is_fn(t): return t.startswith("fn(")
# Whether a type is fat (slice or function: pointer + length/env pair).
def is_fat(t): return is_slice(t) or is_fn(t)
# Build the canonical type string for a function signature.
def fn_type(pts,ret,io):
    return f"fn({','.join(pts)}) -> {ret}" + (" !io" if io else "")
# Split a function type string into (params, return, io) parts.
def fn_sig(t):
    # -> (param types, return type, io)
    depth=0; i=2
    while True:
        if t[i]=="(": depth+=1
        elif t[i]==")":
            depth-=1
            if depth==0: break
        i+=1
    inner=t[3:i]; rest=t[i+1:].strip()
    pts=[]
    if inner:
        depth=0; start=0
        for j,c in enumerate(inner):
            if c=="(": depth+=1
            elif c==")": depth-=1
            elif c=="," and depth==0:
                pts.append(inner[start:j]); start=j+1
        pts.append(inner[start:])
    io=rest.endswith("!io")
    if io: rest=rest[:-3].strip()
    ret=rest[2:].strip() if rest.startswith("->") else "void"
    return pts,ret,io
# Whether a type mentions a function type anywhere inside it.
def contains_fn(t):
    if is_fn(t): return True
    if is_slice(t): return contains_fn(elem(t))
    if is_result(t): return contains_fn(result_inner(t))
    return False
def fn_types_in(t):
    """Every fn type nested in t (itself included)."""
    if is_fn(t):
        pts,ret,_=fn_sig(t)
        out=[t]
        for pt in pts: out+=fn_types_in(pt)
        if ret!="void": out+=fn_types_in(ret)
        return out
    if is_slice(t): return fn_types_in(elem(t))
    if is_result(t): return fn_types_in(result_inner(t))
    return []

SCALARS={"i64","i32","u8","bool","f64"}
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
                     "size":None,"align":None,"offsets":{},"tags":{},
                     "invariant":f[4] if len(f)>4 else None}
    # error values: !T is a synthetic enum Ok(T) / Err(i64 code),
    # tag at 0, payload at 8 — same layout machinery as enums,
    # zero-cost (no boxing beyond the enum value itself)
    def collect_result(t):
        if is_result(t):
            if t not in types:
                types[t]={"kind":"enum","line":1,
                          "members":[("Ok",result_inner(t)),
                                     ("Err","i64")],
                          "size":None,"align":None,"offsets":{},
                          "tags":{}}
            collect_result(result_inner(t))
        elif is_slice(t):
            collect_result(elem(t))
        elif is_fn(t):
            pts,ret,_=fn_sig(t)
            for pt in pts: collect_result(pt)
            if ret!="void": collect_result(ret)
    collect_result("![]u8"); collect_result("!bool")
    for f in fns:
        if f[0]=="fn":
            for _,pt in f[3]: collect_result(pt)
            collect_result(f[4])
        elif f[0] in ("struct","enum"):
            for _,mt in f[3]:
                if mt: collect_result(mt)
    def known(t,line):
        if t in SCALARS: return
        if is_result(t):
            if result_inner(t)=="void":
                raise Err("!void is not a type",line)
            known(result_inner(t),line); return
        if is_slice(t):
            known(elem(t),line); return
        if is_fn(t):
            pts,ret,_=fn_sig(t)
            for pt in pts: known(pt,line)
            if ret!="void": known(ret,line)
            return
        if t not in types:
            raise Err(f"unknown type {t!r} (i64 i32 u8 bool []T "
                      f"or a declared struct/enum)",line)
    for name,info in types.items():
        for m,mt in info["members"]:
            if mt is not None: known(mt,info["line"])
    def size_align(t,stack,line):
        if t in ("i64","f64"): return 8,8
        if t=="i32": return 4,4
        if t in ("u8","bool"): return 1,1
        if is_fat(t): return 16,8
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

# Whether a type is an aggregate (struct/enum) in the type table.
def is_agg(t,types): return t in types
# Size in bytes of a type under the target layout rules.
def type_size(t,types):
    if t in types: return types[t]["size"]
    return {"i64":8,"f64":8,"i32":4,"u8":1,"bool":1}.get(t,16 if is_fat(t) else 8)
# Alignment in bytes of a type under the target layout rules.
def type_align(t,types):
    if t in types: return types[t]["align"]
    return {"i64":8,"f64":8,"i32":4,"u8":1,"bool":1}.get(t,8)
def reg_slots(t,types):
    """Argument registers for a value: scalar 1, slice 2,
    aggregate <=16 bytes 2 (like a slice), >16 one hidden pointer."""
    if is_fat(t): return 2
    if is_agg(t,types): return 2 if types[t]["size"]<=16 else 1
    return 1

class Checker:
    def __init__(s,fns,lib=False,fn_sig_order=None):
        s.lib=lib
        s.fn_sig_order=list(fn_sig_order or [])
        s.all_fns=fns
        s.closures={}      # closure id -> dict(synth,captures,env,ty)
        s.wrappers={}      # top-level fn name -> wrapper synth name
        s.indirect_ids=set()  # named indirect call node ids (optimiser)
        s.readonly=set()   # capture names in the closure being checked
        s.synth_n=0
        s.types=build_types(fns)
        s.fns={}; s.globals=[]; s.global_types={}
        for f in fns:
            if f[0] in ("struct","enum"): continue
            if f[2] in BUILTINS: raise Err(f"{f[2]} is a builtin name",f[1])
            if f[2].startswith("__") and not f[2].startswith("__tok_"):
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
        if "main" not in s.fns and not s.lib:
            raise Err("no main function")
        if "main" in s.fns:
            m=s.fns["main"]
            if m[3]: raise Err("main takes no arguments",m[1])
            if m[4] not in ("void","i64","i32"):
                raise Err("main must return void, i64 or i32",m[1])
        for f in s.fns.values():
            for pn,pt in f[3]: s._known(pt,f[1])
            if f[4]!="void": s._known(f[4],f[1])
        for f in s.fns.values():
            if f[6] is None or (len(f)>7 and f[7]):
                kind="extern" if f[6] is None else "export"
                if contains_fn(f[4]) or \
                   any(contains_fn(pt) for _,pt in f[3]):
                    raise Err(f"{kind} fn cannot take or return a "
                              f"fn value (no C ABI for a closure); "
                              f"pass an i64 handle (index into a "
                              f"table of fn values) and {kind} a "
                              f"dispatch function instead",f[1])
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
            if len(f)>7 and f[7]:  # export fn: extern in reverse
                if f[2]=="main":
                    raise Err("main cannot be export",f[1])
                if f[2]=="tok_init":
                    raise Err("tok_init is reserved for --lib "
                              "global initialisation",f[1])
                if is_slice(f[4]):
                    raise Err("export fn cannot return a slice "
                              "(C struct-return ABI differs); "
                              "return i64 and use addr/a buffer",f[1])
                if is_result(f[4]) or \
                   any(is_result(pt) for _,pt in f[3]):
                    raise Err("export fn cannot take or return "
                              "!T; return a scalar status and "
                              "use an out buffer",f[1])
                if is_agg(f[4],s.types) or \
                   any(is_agg(pt,s.types) for _,pt in f[3]):
                    raise Err("export fn cannot take or return a "
                              "struct/enum by value; pass addr(p) "
                              "as i64 (C pointer)",f[1])
            if f[2]=="tok_init" and s.lib:
                raise Err("tok_init is reserved for --lib "
                          "global initialisation",f[1])

    def run(s):
        # global initialisers run in order, before main; each may use
        # earlier globals and any function. Treated as !io context.
        for g in s.globals:
            s.fn=("fn",g[1],"<global>",[],"void",True,[])
            s.scopes=[s.global_types]; s.loop=0
            if g[3][0]=="closure" and \
               g[2] in s._free_vars(g[3][6],[p for p,_ in g[3][3]]) and \
               g[2] not in s.global_types and g[2] not in s.fns:
                raise Err(f"closure cannot refer to itself "
                          f"({g[2]}) in v1; use a top-level fn, or "
                          f"pass the fn value to itself as an "
                          f"argument",g[1])
            ty=s.expr(g[3])
            if ty=="int":
                s._literal_fits("i64",g[3],g[1]); ty="i64"
            if ty=="void": raise Err("cannot store void",g[1])
            s.global_types[g[2]]=ty
        for f in list(s.fns.values()):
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

    def _litval(s,expr):
        """Signed value of an int literal through a unary-minus
        chain, else None. --300 is 300: each minus flips the sign,
        so a narrow context range-checks the true value; wrapping
        happens only via an explicit conversion, u8(300)."""
        sign=1; e=expr
        while e[0]=="un" and e[2]=="-": sign=-sign; e=e[3]
        return sign*e[2] if e[0]=="int" else None

    def _has_empty_array(s,e):
        """An empty array literal nested in an array/match
        expression: its type must come from the context
        (expected type, sibling element, earlier match arm,
        other equality operand), never from itself."""
        if e[0]=="array":
            return not e[2] or any(s._has_empty_array(x)
                                   for x in e[2])
        if e[0]=="match":
            return any(not arm[3] and s._has_empty_array(arm[2])
                       for arm in e[3])
        return False
    def fits(s,ty,expr,line,what):
        """expr type must equal ty; untyped int literal may adapt if in range.
        An empty array literal takes ty when ty is a slice:
        f([]), ret [], xs = [], P{xs: []}, E.V([]), ok([])."""
        if expr[0]=="array" and not expr[2]:
            if not is_slice(ty):
                raise Err(f"{what}: empty array literal is not "
                          f"{ty} (it needs a slice type; write "
                          f"alloc(T, 0) for a typed empty slice)",
                          line)
            expr[3][0]=ty
            return ty
        if expr[0]=="array" and is_slice(ty) and \
           s._has_empty_array(expr):
            # nested empties take the outer context elementwise:
            # f([[], []]) for [][]T. A non-empty literal with no
            # empty inside keeps its first-element type, so
            # f([1, 2]) for []u8 stays an error.
            for x in expr[2]:
                s.fits(elem(ty),x,line,"array element")
            expr[3][0]=ty
            return ty
        if expr[0]=="match" and s._has_empty_array(expr):
            return s.match(expr,expected=ty)
        if expr[0]=="closure":
            if not is_fn(ty):
                raise Err(f"{what}: closure is not {ty}",line)
            return s._check_closure(expr,ty)
        if expr[0]=="call" and expr[2] in ("ok","err"):
            if not is_result(ty):
                raise Err(f"{expr[2]}(x) needs a !T context, "
                          f"got {ty}",line)
            if len(expr[3])!=1:
                raise Err(f"{expr[2]}(x) takes one argument",line)
            s.fits(result_inner(ty) if expr[2]=="ok" else "i64",
                   expr[3][0],line,f"{expr[2]} payload")
            return ty
        t=s.expr(expr)
        if t=="int":
            v=s._litval(expr)
            if ty=="f64":
                # literal adapts: f(2) for f64; +2^63 has no i64
                # value to convert from, write a float literal
                if v is not None and not -2**63<=v<2**63:
                    raise Err(f"{what}: {v} does not fit in i64 "
                              f"(write a float literal)",line)
                return ty
            if ty not in INTS: raise Err(f"{what}: integer literal is not {ty}",line)
            if v is not None:
                lo,hi=RANGES[ty]
                if not lo<=v<=hi:
                    raise Err(f"{what}: {v} does not fit in {ty}",line)
            return ty
        if t!=ty:
            if is_fn(ty) or is_fn(t):
                raise Err(f"{what}: expected {ty}, got {t} "
                          f"(fn types are invariant: parameters, "
                          f"return and the !io effect must match "
                          f"exactly; no implicit effect widening)",
                          line)
            raise Err(f"{what}: expected {ty}, got {t} "
                      f"(no implicit conversion; write {ty}(x))",line)
        return ty

    def _literal_fits(s,ty,expr,line):
        v=s._litval(expr)
        if v is not None:
            if ty=="f64":
                if not -2**63<=v<2**63:
                    raise Err(f"{v} does not fit in i64 "
                              f"(write a float literal)",line)
                return
            lo,hi=RANGES[ty]
            if not lo<=v<=hi:
                raise Err(f"{v} does not fit in {ty} "
                          f"(write {ty}({v}) to wrap explicitly)",line)

    def _known(s,t,line):
        if t in SCALARS: return
        if is_result(t):
            s._known(result_inner(t),line); return
        if is_slice(t):
            s._known(elem(t),line); return
        if is_fn(t):
            pts,ret,_=fn_sig(t)
            for pt in pts: s._known(pt,line)
            if ret!="void": s._known(ret,line)
            return
        if t not in s.types:
            raise Err(f"unknown type {t!r}",line)

    def _invariant_ty(s,e,ghost=False,elem_var=None):
        """Type/shape-check a loop invariant expression in the
        current scope (always, with or without --prove, so an
        invariant is never silently meaningless). Linear i64
        subset only; sum/len/each over []i64; seen/count are
        i64 ghosts in a for-slice invariant. Returns the type:
        i64, bool, a struct type, or []i64 (the last two only
        as a field/sum/len/each base)."""
        tag,line=e[0],e[1]
        if tag=="int": return "i64"
        if tag=="bool": return "bool"
        if tag=="var":
            if ghost and e[2] in ("seen","count"): return "i64"
            if elem_var is not None and e[2]==elem_var:
                raise Err(f"loop invariant cannot reference the "
                          f"element variable {elem_var} (it has no "
                          f"value at the loop head; use seen/count)",
                          line)
            for sc in reversed(s.scopes[1:]):
                if e[2] in sc:
                    ty=sc[e[2]]
                    if ty=="i64" or ty=="[]i64" or \
                       (ty in s.types and
                        s.types[ty]["kind"]=="struct"):
                        return ty
                    raise Err(f"invariant variable {e[2]} is {ty}, "
                              f"not i64",line)
            if e[2] in s.global_types:
                raise Err(f"invariant cannot reference global "
                          f"{e[2]}",line)
            raise Err(f"unknown variable {e[2]}",line)
        if tag=="field":
            bt=s._invariant_ty(e[2],ghost,elem_var)
            if bt not in s.types or s.types[bt]["kind"]!="struct":
                raise Err(f"field access on {bt}, not a struct "
                          f"in invariant",line)
            fields=dict(s.types[bt]["members"])
            if e[3] not in fields:
                raise Err(f"{bt} has no field {e[3]}",line)
            ty=fields[e[3]]
            if ty not in ("i64","[]i64"):
                raise Err(f"invariant field {e[3]} is {ty}, "
                          f"not i64",line)
            return ty
        if tag=="index":
            bt=s._invariant_ty(e[2],ghost,elem_var)
            if bt!="[]i64":
                raise Err(f"invariant index needs a []i64 "
                          f"variable or field, got {bt}",line)
            if s._invariant_ty(e[3],ghost,elem_var)!="i64":
                raise Err("invariant index needs an i64 index",
                          line)
            return "i64"
        if tag=="call" and e[2] in ("sum","len","each"):
            if e[2]=="each":
                raise Err("each(xs) is only allowed as a top-level "
                          "conjunct comparison, e.g. each(xs) >= 0",
                          line)
            if len(e[3])!=1:
                raise Err(f"{e[2]}(xs) takes one slice",line)
            at=s._invariant_ty(e[3][0],ghost,elem_var)
            if at!="[]i64":
                raise Err(f"{e[2]} needs a []i64 variable or "
                          f"field, got {at}",line)
            return "i64"
        if tag=="un" and e[2] in ("-","!"):
            t=s._invariant_ty(e[3],ghost,elem_var)
            want="i64" if e[2]=="-" else "bool"
            if t!=want:
                raise Err(f"invariant {e[2]} needs {want}, got {t}",
                          line)
            return want
        if tag=="bin":
            op=e[2]
            if op in ("&&","||"):
                for x in (e[3],e[4]):
                    if s._invariant_ty(x,ghost,elem_var)!="bool":
                        raise Err(f"invariant {op} needs bool "
                                  f"operands",line)
                return "bool"
            if op in ("+","-","*","/","%","==","!=","<","<=",
                      ">",">="):
                for x in (e[3],e[4]):
                    if s._invariant_ty(x,ghost,elem_var)!="i64":
                        raise Err(f"invariant {op} needs i64 "
                                  f"operands",line)
                return "i64" if op in ("+","-","*","/","%") \
                    else "bool"
            raise Err(f"unsupported operator {op} in invariant "
                      f"(arithmetic only)",line)
        raise Err(f"unsupported expression ({tag}) in invariant",
                  line)
    def _check_loop_invariant(s,e,ghost=False,elem_var=None):
        if e[0]=="bin" and e[2]=="decreases":
            s._check_loop_invariant(e[3],ghost,elem_var)
            if s._invariant_ty(e[4],ghost,elem_var)!="i64":
                raise Err("decreases measure must be i64",e[1])
            return
        # each(xs) comparisons only as top-level conjuncts
        if e[0]=="bin" and e[2]=="&&":
            s._check_loop_invariant(e[3],ghost,elem_var)
            s._check_loop_invariant(e[4],ghost,elem_var)
            return
        if e[0]=="bin" and e[2] in ("==","!=","<","<=",">",">="):
            sides=[x for x in (e[3],e[4])
                   if x[0]=="call" and x[2]=="each"]
            if sides:
                if len(sides)!=1 or e[2]=="!=":
                    raise Err("each(xs) comparison must be "
                              "each(xs) >= c, <= c or == c",e[1])
                call=sides[0]
                if len(call[3])!=1 or \
                   s._invariant_ty(call[3][0],ghost,elem_var)!="[]i64":
                    raise Err("each needs a []i64 variable or field",
                              e[1])
                other=e[4] if call is e[3] else e[3]
                if s._invariant_ty(other,ghost,elem_var)!="i64":
                    raise Err("each(xs) comparison needs an i64 "
                              "right-hand side",e[1])
                return
        ty=s._invariant_ty(e,ghost,elem_var)
        if ty not in ("i64","bool"):
            raise Err(f"invariant must be bool, got {ty}",e[1])

    def stmt(s,st):
        tag,line=st[0],st[1]
        if tag=="decl":
            if st[2] in s.readonly:
                raise Err(f"cannot redeclare captured variable "
                          f"{st[2]} inside its closure (captures "
                          f"are read-only)",line)
            if st[3][0]=="closure" and \
               st[2] in s._free_vars(st[3][6],
                                     [p for p,_ in st[3][3]]) and \
               not any(st[2] in sc for sc in s.scopes) and \
               st[2] not in s.fns:
                raise Err(f"closure cannot refer to itself "
                          f"({st[2]}) in v1; use a top-level fn, or "
                          f"pass the fn value to itself as an "
                          f"argument",line)
            ty=s.expr(st[3])
            if ty=="int":
                s._literal_fits("i64",st[3],line); ty="i64"
            if ty=="void": raise Err("cannot store void",line)
            if st[2] in s.scopes[-1]:
                raise Err(f"{st[2]} already declared in this scope",line)
            s.scopes[-1][st[2]]=ty; st_ty=ty
            return
        if tag=="assign":
            target,op,val=st[2],st[3],st[4]
            if target[0]=="var":
                if target[2] in s.readonly:
                    raise Err(f"captured variable {target[2]} is "
                              f"read-only inside its closure "
                              f"(capture a slice or use a global "
                              f"for shared mutable state)",line)
                ty=s.lookup(target[2],line)
            else:
                ty=s.expr(target)
            if op=="=":
                s.fits(ty,val,line,"assignment")
            else:
                if op in ("&=","|=","^=","<<=",">>="):
                    if ty!="i64":
                        raise Err(f"{op} needs i64, got {ty} "
                                  f"(bitwise is i64-only; write i64(x))",line)
                elif op=="%=" and ty=="f64":
                    raise Err("%= needs integers, got f64",line)
                elif ty not in INTS and ty!="f64": raise Err(f"{op} needs a number, got {ty}",line)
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
            if st[2] in s.readonly:
                raise Err(f"cannot redeclare captured variable "
                          f"{st[2]} inside its closure",line)
            s.fits("i64",st[3],line,"range start")
            s.fits("i64",st[4],line,"range end")
            s.scopes.append({st[2]:"i64"}); s.loop+=1
            if len(st)>6 and st[6] is not None:
                if st[6][0]=="bin" and st[6][2]=="decreases":
                    raise Err("decreases is only for for-cond "
                              "loops (for-range terminates by "
                              "construction)",st[1])
                s._check_loop_invariant(st[6])
            for x in st[5]: s.stmt(x)
            s.loop-=1; s.scopes.pop(); return
        if tag=="forslice":
            if st[2] in s.readonly:
                raise Err(f"cannot redeclare captured variable "
                          f"{st[2]} inside its closure",line)
            t=s.expr(st[3])
            if not is_slice(t): raise Err(f"for-in needs a slice, got {t}",line)
            s.scopes.append({st[2]:elem(t)}); s.loop+=1
            if len(st)>5 and st[5] is not None:
                if st[5][0]=="bin" and st[5][2]=="decreases":
                    raise Err("decreases is only for for-cond "
                              "loops (for-slice terminates by "
                              "construction)",st[1])
                s._check_loop_invariant(st[5],ghost=True,
                                        elem_var=st[2])
            for x in st[4]: s.stmt(x)
            s.loop-=1; s.scopes.pop(); return
        if tag=="forcond":
            if s.expr(st[2])!="bool": raise Err("for condition must be bool",line)
            if len(st)>4 and st[4] is not None:
                s._check_loop_invariant(st[4])
            s.loop+=1; s.block(st[3]); s.loop-=1; return
        if tag in ("break","continue"):
            if not s.loop: raise Err(f"{tag} outside a loop",line)
            return
        if tag=="expr":
            if st[2][0]=="match":
                s.match(st[2],statement=True); return
            if s.expr(st[2])=="int":
                s._literal_fits("i64",st[2],line)
            return
        raise Err(f"internal: bad statement {tag}",line)

    def match(s,e,statement=False,expected=None):
        line,scrut,arms=e[1],e[2],e[3]
        st=s.expr(scrut)
        if st not in s.types or s.types[st]["kind"]!="enum":
            raise Err(f"match needs an enum value, got {st}"
                      + (" (fn values cannot be matched on)"
                         if is_fn(st) else ""),line)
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
            if binding is not None and binding in s.readonly:
                raise Err(f"cannot redeclare captured variable "
                          f"{binding} inside its closure",line)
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
                    if bt=="int":
                        s._literal_fits("i64",body,line)
                elif expected is not None:
                    # ret/argument match: the expected type is
                    # the context for an empty-literal arm
                    bt=s.fits(expected,body,line,"match arm")
                    result=expected
                elif body[0]=="closure" and result is not None \
                        and is_fn(result):
                    bt=s.fits(result,body,line,"match arm")
                elif result is not None and \
                        s._has_empty_array(body):
                    bt=s.fits(result,body,line,"match arm")
                else:
                    bt=s.expr(body)
                    if result is None:
                        if bt=="int":
                            s._literal_fits("i64",body,line)
                        result="i64" if bt=="int" else bt
                    elif bt=="int":
                        if result not in INTS and result!="f64":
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


    # ---- closures / fn values
    def _note_fn_ty(s,ty):
        if ty not in s.fn_sig_order: s.fn_sig_order.append(ty)
    def _fn_value_type(s,f):
        return fn_type([pt for _,pt in f[3]],f[4],f[5])
    def _wrapper(s,name,line):
        """Wrapper thunk for a top-level fn used as a value:
        __tok_wrap_<name>(__tok_env, args...) calls name(args...).
        Direct calls are unchanged."""
        if name in s.wrappers: return s.wrappers[name]
        f=s.fns[name]
        wname="__tok_wrap_"+name
        args=[("var",line,pn) for pn,_ in f[3]]
        call=("call",line,name,args)
        body=[("ret",line,call)] if f[4]!="void" else \
             [("expr",line,call)]
        w=("fn",line,wname,[("__tok_env","i64")]+list(f[3]),
           f[4],f[5],body,False,[],None)
        s._note_fn_ty(s._fn_value_type(f))
        s.wrappers[name]=wname
        s.fns[wname]=w; s.all_fns.append(w)
        return wname
    def _free_vars(s,stmts,params):
        """Free variable names referenced by a closure body, in
        first-reference order. Bound: params, decls, loop vars,
        match bindings. Call names count only when they are not
        a top-level fn / builtin / conversion (a captured fn
        value being called). Nested closures contribute their
        own free vars."""
        free=[]
        def ref(name,bound):
            if name not in bound and name not in free:
                free.append(name)
        def expr(e,bound):
            if not isinstance(e,tuple) or not e: return
            tag=e[0]
            if tag=="var":
                ref(e[2],bound); return
            if tag=="closure":
                for nm in s._free_vars(e[6],[pn for pn,_ in e[3]]):
                    ref(nm,bound)
                return
            if tag=="call":
                name=e[2]
                if name not in BUILTINS and name not in MATH1 and \
                   name not in LIBM and name not in INTS and \
                   name!="f64" and name not in s.fns:
                    ref(name,bound)
                for a in e[3]:
                    if a[0]!="typename": expr(a,bound)
                return
            if tag=="field":
                base=e[2]
                if base[0]=="var" and base[2] in s.types and \
                   base[2] not in bound:
                    return  # Enum.Variant
                expr(base,bound); return
            if tag=="dotcall":
                base=e[2]
                if not (base[0]=="var" and base[2] in s.types and
                        base[2] not in bound):
                    expr(base,bound)
                for a in e[4]: expr(a,bound)
                return
            if tag=="structlit":
                for _,fe in e[3]: expr(fe,bound)
                return
            if tag=="match":
                expr(e[2],bound)
                for variant,binding,body,is_block in e[3]:
                    b2=set(bound)
                    if binding is not None: b2.add(binding)
                    if is_block: block(body,b2)
                    else: expr(body,b2)
                return
            for x in e[2:]:
                if isinstance(x,tuple): expr(x,bound)
                elif isinstance(x,list):
                    for y in x:
                        if isinstance(y,tuple): expr(y,bound)
        def block(stmts,bound):
            bound=set(bound)
            for st in stmts:
                tag=st[0]
                if tag=="decl":
                    expr(st[3],bound); bound.add(st[2])
                elif tag=="assign":
                    tgt=st[2]
                    if tgt[0]=="var": ref(tgt[2],bound)
                    else: expr(tgt,bound)
                    expr(st[4],bound)
                elif tag=="ret":
                    if st[2] is not None: expr(st[2],bound)
                elif tag=="expr":
                    expr(st[2],bound)
                elif tag=="if":
                    expr(st[2],bound)
                    block(st[3],bound); block(st[4],bound)
                elif tag=="forrange":
                    expr(st[3],bound); expr(st[4],bound)
                    block(st[5],bound|{st[2]})
                elif tag=="forslice":
                    expr(st[3],bound)
                    block(st[4],bound|{st[2]})
                elif tag=="forcond":
                    expr(st[2],bound); block(st[3],bound)
        block(stmts,set(params))
        return free
    def _check_closure(s,e,expected=None):
        """Check an inline closure; lower it to a synthetic
        top-level fn __tok_closure_N(__tok_env, params...) plus,
        when it captures, an arena env struct __tok_env_N.
        Captures are by value, read-only inside."""
        _,line,cid,params,ret,io,body=e
        if cid in s.closures:
            return s.closures[cid]["ty"]
        exp_pts=exp_ret=exp_io=None
        if expected is not None:
            exp_pts,exp_ret,exp_io=fn_sig(expected)
            if len(params)!=len(exp_pts):
                raise Err(f"closure takes {len(params)} parameters, "
                          f"expected {expected}",line)
        pts=[]
        seen=set()
        for i,(pn,pt) in enumerate(params):
            if pn in seen:
                raise Err(f"duplicate parameter {pn}",line)
            seen.add(pn)
            if pn=="__tok_env":
                raise Err("__tok_env is reserved (hidden closure "
                          "environment parameter)",line)
            if pt is None:
                if exp_pts is None:
                    raise Err(f"closure parameter {pn} needs a "
                              f"type: fn({pn}: i64) {{ ... }}, or a "
                              f"fn(...) context to infer it from",
                              line)
                pt=exp_pts[i]
            elif exp_pts is not None and pt!=exp_pts[i]:
                raise Err(f"closure parameter {pn}: expected "
                          f"{exp_pts[i]}, got {pt} (fn types are "
                          f"invariant)",line)
            s._known(pt,line); pts.append(pt)
        if ret is None:
            ret=exp_ret if exp_ret is not None else "void"
        elif exp_ret is not None and ret!=exp_ret:
            raise Err(f"closure returns {ret}, expected "
                      f"{expected} (fn types are invariant)",line)
        if ret!="void": s._known(ret,line)
        if io is None:
            io=exp_io if exp_io is not None else False
        elif exp_io is not None and io!=exp_io:
            raise Err(f"closure effect does not match {expected} "
                      f"(fn types are invariant: no implicit "
                      f"effect widening)",line)
        ty=fn_type(pts,ret,io)
        s._note_fn_ty(ty)
        # captures: free vars resolving to enclosing locals/params
        # (globals are referenced directly, never captured)
        captures=[]
        for name in s._free_vars(body,[pn for pn,_ in params]):
            for sc in reversed(s.scopes[1:]):
                if name in sc:
                    if name=="__tok_env":
                        raise Err("__tok_env is reserved (hidden "
                                  "closure environment parameter)",
                                  line)
                    captures.append((name,sc[name])); break
        s.synth_n+=1; n=s.synth_n
        env_name=None
        if captures:
            env_name=f"__tok_env_{n}"
            members=list(captures)
            # layout exactly like a declared struct
            off=0; align=1; offsets={}
            for m,mt in members:
                if is_result(mt) and mt not in s.types:
                    s.types[mt]=build_types(
                        [("fn",1,"_x",[],mt,False,[])])[mt]
                ms,ma=type_size(mt,s.types),type_align(mt,s.types)
                off=(off+ma-1)//ma*ma; offsets[m]=off
                off+=ms; align=max(align,ma)
            size=(off+align-1)//align*align
            s.types[env_name]={"kind":"struct","line":line,
                               "members":members,"size":size,
                               "align":align,"offsets":offsets,
                               "tags":{}}
            s.all_fns.append(("struct",line,env_name,members))
        synth=f"__tok_closure_{n}"
        full_params=[("__tok_env","i64")]+list(zip(
            [pn for pn,_ in params],pts))
        fn_tuple=("fn",line,synth,full_params,ret,io,body,False,
                  list(captures),env_name)
        s.fns[synth]=fn_tuple; s.all_fns.append(fn_tuple)
        s.closures[cid]={"synth":synth,"captures":list(captures),
                         "env":env_name,"ty":ty}
        # check the body now, in its own scope/effect/ret context
        saved=(s.fn,s.scopes,s.loop,s.readonly)
        s.fn=fn_tuple
        scope=dict(zip([pn for pn,_ in params],pts))
        for cn,ct in captures: scope[cn]=ct
        s.scopes=[dict(s.global_types),scope]
        s.loop=0; s.readonly={cn for cn,_ in captures}
        try:
            s.block(body)
            if ret!="void" and not s.always_returns(body):
                raise Err("closure may reach its end without ret",
                          line)
        finally:
            s.fn,s.scopes,s.loop,s.readonly=saved
        return ty
    def _check_indirect(s,sig,args,line,what="fn value"):
        pts,ret,io=fn_sig(sig)
        if io and not s.fn[5]:
            raise Err(f"calling this {what} has !io; caller "
                      f"{s.fn[2]} must declare !io",line)
        if len(args)!=len(pts):
            raise Err(f"{what} of type {sig} takes {len(pts)} "
                      f"arguments, got {len(args)}",line)
        for a,pt in zip(args,pts):
            s.fits(pt,a,line,"argument")
        return ret

    def expr(s,e):
        tag,line=e[0],e[1]
        if tag=="int": return "int"
        if tag=="float": return "f64"
        if tag=="char": return "u8"
        if tag=="str": return "[]u8"
        if tag=="bool": return "bool"
        if tag=="var":
            for sc in reversed(s.scopes):
                if e[2] in sc: return sc[e[2]]
            if e[2] in s.fns:
                f=s.fns[e[2]]
                if f[6] is None:
                    raise Err(f"extern fn {e[2]} cannot be used as "
                              f"a fn value (no C ABI for a closure); "
                              f"wrap it in a Tok fn",line)
                s._wrapper(e[2],line)
                return s._fn_value_type(f)
            if e[2] in BUILTINS or e[2] in MATH1 or e[2] in LIBM:
                raise Err(f"builtin {e[2]} cannot be used as a fn "
                          f"value; wrap it in a fn",line)
            return s.lookup(e[2],line)
        if tag=="closure":
            return s._check_closure(e)
        if tag=="icall":
            ct=s.expr(e[2])
            if not is_fn(ct):
                raise Err(f"calling a {ct}, not a fn value",line)
            return s._check_indirect(ct,e[3],line)
        if tag=="array":
            if not e[2]:
                raise Err("empty array literal has no element "
                          "type here (it needs a slice context: "
                          "argument, ret, assignment, field, "
                          "payload, element, match arm or == "
                          "operand; or write alloc(T, 0))",line)
            # [[], [1]]: a leading empty element takes its
            # type from the first sibling without one
            first=0
            if s._has_empty_array(e[2][0]):
                sib=[i for i,x in enumerate(e[2])
                     if not s._has_empty_array(x)]
                if not sib:
                    raise Err("empty array literal has no "
                              "element type here (it needs a "
                              "slice context; or write "
                              "alloc(T, 0))",line)
                first=sib[0]
            t=s.expr(e[2][first])
            if is_result(t):
                raise Err("array of !T is not in the subset",line)
            if t=="int":
                s._literal_fits("i64",e[2][first],line); t="i64"
            for i,x in enumerate(e[2]):
                if i!=first: s.fits(t,x,line,"array element")
            e[3][0]="[]"+t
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
            if base[0]=="var" and base[2] in s.types and \
               s.types[base[2]]["kind"]!="enum" and \
               not any(base[2] in sc for sc in s.scopes):
                raise Err(f"{base[2]} is a struct; write "
                          f"{base[2]}{{...}} to construct it",line)
            if base[0]!="var" or base[2] not in s.types or \
               s.types[base[2]]["kind"]!="enum" or \
               any(base[2] in sc for sc in s.scopes):
                # btn.on_click(x): field holding a fn value
                ft=s.expr(("field",line,base,name))
                if not is_fn(ft):
                    raise Err(f"calling field {name} of type {ft}, "
                              f"not a fn value",line)
                return s._check_indirect(ft,args,line,
                                         f"field {name}")
            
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
        if tag=="try":
            t=s.expr(e[2])
            if not is_result(t):
                raise Err(f"? needs a !T value, got {t}",line)
            if not is_result(s.fn[4]):
                raise Err("? propagates an error, so the enclosing "
                          "function must return !T",line)
            return result_inner(t)
        if tag=="index":
            t=s.expr(e[2])
            if not is_slice(t): raise Err(f"indexing a {t}, not a slice",line)
            s.fits("i64",e[3],line,"index")
            return elem(t)
        if tag=="un":
            t=s.expr(e[3])
            if e[2]=="-":
                if t=="int": return "int"
                if t not in ("i64","i32","f64"): raise Err(f"- needs i64/i32/f64, got {t}",line)
                return t
            if e[2]=="~":
                if t=="int":
                    s._literal_fits("i64",e[3],line); return "int"
                if t!="i64":
                    raise Err(f"~ needs i64, got {t} "
                              f"(bitwise is i64-only; write i64(x))",line)
                return "i64"
            if t!="bool": raise Err(f"! needs bool, got {t}",line)
            return "bool"
        if tag=="bin":
            op=e[2]
            if op in ("&&","||"):
                if s.expr(e[3])!="bool" or s.expr(e[4])!="bool":
                    raise Err(f"{op} needs bool operands",line)
                return "bool"
            if op in ("==","!=") and \
               s._has_empty_array(e[3]) != \
               s._has_empty_array(e[4]):
                # xs == [] / [] == xs: the typed operand is
                # the empty literal's context
                if s._has_empty_array(e[3]):
                    rt=s.expr(e[4]); lt=s.fits(rt,e[3],line,
                                               "comparison")
                else:
                    lt=s.expr(e[3]); rt=s.fits(lt,e[4],line,
                                               "comparison")
            else:
                lt,rt=s.expr(e[3]),s.expr(e[4])
            if is_fn(lt) or is_fn(rt):
                if op in ("==","!="):
                    raise Err("fn values cannot be compared with "
                              f"{op} (equality is not defined for "
                              "closures; compare a tag/handle "
                              "instead)",line)
                raise Err(f"{op} cannot be applied to a fn value",
                          line)
            if op in ("&","|","^","<<",">>"):
                # i64-only (SWAR width); literals adapt, every
                # other type converts explicitly: i64(x) & mask
                if lt not in ("i64","int") or rt not in ("i64","int"):
                    raise Err(f"{op} needs i64 operands, got {lt} and {rt} "
                              f"(bitwise is i64-only; write i64(x))",line)
                if lt=="int": s._literal_fits("i64",e[3],line)
                if rt=="int": s._literal_fits("i64",e[4],line)
                return "i64"
            if lt=="int" and rt in INTS:
                s._literal_fits(rt,e[3],line); lt=rt
            if rt=="int" and lt in INTS:
                s._literal_fits(lt,e[4],line); rt=lt
            if lt=="int" and rt=="f64":
                s._literal_fits("i64",e[3],line); lt=rt
            if rt=="int" and lt=="f64":
                s._literal_fits("i64",e[4],line); rt=lt
            if lt=="int" and rt=="int":
                s._literal_fits("i64",e[3],line)
                s._literal_fits("i64",e[4],line); lt=rt="i64"
            if lt!=rt:
                raise Err(f"{op}: {lt} and {rt} differ "
                          f"(no implicit conversion; write {lt}(x))",line)
            if op in ("+","-","*","/","%"):
                if lt=="f64" and op=="%":
                    raise Err("% needs integers, got f64",line)
                if lt not in INTS and lt!="f64":
                    raise Err(f"{op} needs numbers, got {lt}",line)
                return lt
            if is_slice(lt):
                # slice equality: == / != only, scalar elements,
                # elementwise (lengths first). Aggregates would
                # need fieldwise semantics (padding, nested
                # slices, fn fields), so they stay rejected.
                if op not in ("==","!="):
                    raise Err(f"{op} cannot compare {lt} "
                              f"(slice equality is == and != only; "
                              f"no ordering)",line)
                if elem(lt) not in SCALARS:
                    raise Err(f"slice equality needs scalar "
                              f"elements, got {lt} (compare "
                              f"fields/elements in a loop)",line)
                return "bool"
            if lt not in INTS and lt not in ("bool","f64"):
                raise Err(f"{op} cannot compare {lt}",line)
            return "bool"
        if tag=="call":
            name,args=e[2],e[3]
            if name in INTS or name=="f64":  # explicit conversion
                if len(args)!=1: raise Err(f"{name}(x) takes one argument",line)
                t=s.expr(args[0])
                if t not in INTS and t not in ("int","f64"):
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
                # alloc(u8, n): first argument names the element
                # type; alloc(fn(i64) -> i64, n) for fn values
                if len(args)==2 and args[0][0]=="typename":
                    s._known(args[0][2],line)
                    s.fits("i64",args[1],line,"alloc count")
                    return "[]"+args[0][2]
                if len(args)!=2 or args[0][0]!="var" or \
                   (args[0][2] not in INTS|{"bool","f64"} and
                    args[0][2] not in s.types):
                    raise Err("alloc is written alloc(T, n), T = "
                              "i64/i32/u8/bool/f64, a struct/enum, "
                              "[]T, or fn(...) for fn values",line)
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
                if t not in INTS and t not in ("bool","[]u8","int","f64"):
                    raise Err(f"{name} cannot print {t}",line)
                if t=="int": s._literal_fits("i64",args[0],line)
                return "void"
            if name in ("ok","err"):
                raise Err(f"{name}(x) needs a !T context "
                          f"(ret, argument, assignment)",line)
            if name in ("tryreadfile","trywritefile"):
                if not s.fn[5]:
                    raise Err(f"{name} needs !io on the function signature",line)
                if name=="tryreadfile":
                    if len(args)!=1: raise Err("tryreadfile(path) takes one argument",line)
                    s.fits("[]u8",args[0],line,"tryreadfile path")
                    # ensure synthetic type exists for codegen
                    if "![]u8" not in s.types:
                        s.types["![]u8"]=build_types(
                            [("fn",1,"_x",[],"![]u8",False,[])])["![]u8"]
                    return "![]u8"
                if len(args)!=2:
                    raise Err("trywritefile(path, data) takes two arguments",line)
                s.fits("[]u8",args[0],line,"trywritefile path")
                s.fits("[]u8",args[1],line,"trywritefile data")
                if "!bool" not in s.types:
                    s.types["!bool"]=build_types(
                        [("fn",1,"_x",[],"!bool",False,[])])["!bool"]
                return "!bool"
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
            # local/global fn value called by name: cb(a, b).
            # A fn-typed local shadows a top-level fn of the same
            # name; a non-fn local does not (existing behaviour).
            local_ty=None
            for sc in reversed(s.scopes):
                if name in sc: local_ty=sc[name]; break
            if local_ty is not None and is_fn(local_ty):
                s.indirect_ids.add(id(e))
                return s._check_indirect(local_ty,args,line,name)
            if name in ("sum","each") and name not in s.fns:
                raise Err(f"{name} is promise-only (docs/PROOF.md): "
                          f"it has no runtime value; use it in a "
                          f"promise/ensures/invariant clause",line)
            if name not in s.fns and name in MATH1:
                if len(args)!=MATH1[name]:
                    raise Err(f"{name} takes {MATH1[name]} f64 "
                              f"argument(s), got {len(args)}",line)
                for a in args:
                    s.fits("f64",a,line,f"{name} argument")
                return "f64"
            if name not in s.fns:
                if local_ty is not None:
                    raise Err(f"{name} is a {local_ty}, not callable",
                              line)
                raise Err(f"unknown function {name}",line)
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
ESIZE={"i64":8,"f64":8,"i32":4,"u8":1,"bool":1}
MSGS={"bounds":"trap: index out of bounds\n",
      "div0":"trap: division by zero\n",
      "alloc":"trap: arena exhausted\n",
      "arena":"trap: bad arena mark\n",
      "true":"true","false":"false"}

class Target:
    name="?"; arch="?"; os="?"
    argregs=[]
    def __init__(s): s.out=[]
    def e(s,line=""): s.out.append(line)
    def comment(s,text): s.e(f"# {text}")
    # Symbol as the platform C ABI spells it (Mach-O prefixes _).
    # Darwin x86-64 only: the stat/dirent family carries a
    # $INODE64 suffix for the 64-bit-inode struct layouts; the
    # plain symbols are the legacy 32-bit-inode variants with
    # different struct offsets. arm64 macOS is 64-bit-inode-only
    # and uses the plain names. A C compiler emits the suffixed
    # spelling on x86-64; match it.
    INODE64={"stat","lstat","fstat","fstatat","opendir","readdir",
             "readdir_r","scandir","alphasort","statfs","fstatfs",
             "getfsstat"}
    def csym(s,name):
        if s.os!="macos": return name
        if s.arch=="x86" and name in s.INODE64:
            return "_"+name+"$INODE64"
        return "_"+name

class RiscV(Target):
    # One RISC-V codegen, two operating environments: bare metal
    # (UART, ebreak exit, FPU enabled by _start) and Linux
    # (lp64d, raw syscalls, C entry when extern fn is present).
    # Only the entry point and runtime I/O differ.
    arch="riscv"
    def __init__(s,os_name="bare"):
        super().__init__(); s.os=os_name; s.far_n=0
        s.name="riscv64" if os_name=="bare" else "riscv64-linux"
    argregs=[f"a{i}" for i in range(8)]
    # Frame slots are s0-relative; the 12-bit load/store offset
    # only reaches +-2048, and real functions (tok-ui runtime
    # main, tok-js) have larger frames. Expand via t6 (unused
    # elsewhere in codegen) only when out of range, so small
    # frames keep byte-identical assembly.
    def _addr(s,base,off):
        if -2048<=off<=2047:
            s.e(f"  addi t6, {base}, {off}")
        else:
            s.e(f"  li t6, {off}"); s.e(f"  add t6, {base}, t6")
    def ld_off(s,reg,off,base="s0"):
        if -2048<=off<=2047: s.e(f"  ld {reg}, {off}({base})")
        else: s._addr(base,off); s.e(f"  ld {reg}, 0(t6)")
    def sd_off(s,reg,off,base="s0"):
        if -2048<=off<=2047: s.e(f"  sd {reg}, {off}({base})")
        else: s._addr(base,off); s.e(f"  sd {reg}, 0(t6)")
    def fld_off(s,reg,off,base="s0"):
        if -2048<=off<=2047: s.e(f"  fld {reg}, {off}({base})")
        else: s._addr(base,off); s.e(f"  fld {reg}, 0(t6)")
    def fsd_off(s,reg,off,base="s0"):
        if -2048<=off<=2047: s.e(f"  fsd {reg}, {off}({base})")
        else: s._addr(base,off); s.e(f"  fsd {reg}, 0(t6)")
    def addi_big(s,dst,src,imm):
        if -2048<=imm<=2047: s.e(f"  addi {dst}, {src}, {imm}")
        else:
            s.e(f"  li t6, {imm}"); s.e(f"  add {dst}, {src}, t6")
    def push(s): s.e("  addi sp, sp, -16"); s.e("  sd a0, 0(sp)")
    def push2(s): s.e("  addi sp, sp, -16"); s.e("  sd a1, 0(sp)")
    def pop(s,r): s.e(f"  ld {r}, 0(sp)"); s.e("  addi sp, sp, 16")
    def const(s,v): s.e(f"  li a0, {v}")
    def mov(s,d,src):
        if d!=src: s.e(f"  mv {d}, {src}")
    def load_local(s,off):
        if isinstance(off,tuple) and off[0]=="f":
            s.e(f"  fmv.x.d a0, {off[1]}")
        elif isinstance(off,tuple) and off[0]=="r": s.e(f"  mv a0, {off[1]}")
        elif isinstance(off,tuple):
            s.e(f"  la t0, __g_{off[1]}"); s.e("  ld a0, 0(t0)")
        else: s.ld_off("a0",off)
    def load_local2(s,off):  # second half of a slice slot/global
        if isinstance(off,tuple):
            s.e(f"  la t0, __g_{off[1]}"); s.e("  ld a1, 8(t0)")
        else: s.ld_off("a1",off+8)
    def store_local(s,off):
        if isinstance(off,tuple) and off[0]=="f":
            s.e(f"  fmv.d.x {off[1]}, a0")
        elif isinstance(off,tuple) and off[0]=="r": s.e(f"  mv {off[1]}, a0")
        elif isinstance(off,tuple):
            s.e(f"  la t0, __g_{off[1]}"); s.e("  sd a0, 0(t0)")
        else: s.sd_off("a0",off)
    def store_local2(s,off):
        if isinstance(off,tuple):
            s.e(f"  la t0, __g_{off[1]}"); s.e("  sd a1, 8(t0)")
        else: s.sd_off("a1",off+8)
    def store_secondary(s,off): s.sd_off("a1",off)
    # jal reaches +-1MiB and conditional branches +-4KiB; a
    # real program (tok-ui runtime: 11MB of asm, >2MB text)
    # exceeds both, so every codegen jump is far-safe:
    # auipc+jalr via t6 (unused elsewhere in codegen).
    # Conditional branches invert over the far jump.
    def jmp(s,l):
        s.far_n+=1; n=s.far_n
        s.e(f".Lfar{n}: auipc t6, %pcrel_hi({l})")
        s.e(f"  jalr x0, %pcrel_lo(.Lfar{n})(t6)")
    def branch_far(s,inv,l):
        # inv: inverse conditional insn without target, e.g.
        # "bltu a0, t2"; falls into the far jump when the
        # original condition holds.
        s.far_n+=1; n=s.far_n
        s.e(f"  {inv}, .Lfarskip{n}")
        s.jmp(l)
        s.e(f".Lfarskip{n}:")
    def jmp_false(s,l): s.branch_far("bnez a0",l)
    def call(s,name): s.e(f"  call {name}")
    def label(s,l): s.e(f"{l}:")

class X86(Target):
    # One x86-64 codegen, three operating systems. Tok's internal
    # calling convention (rdi,rsi,rdx,rcx,r8,r9; slice in rax,rdx)
    # is the same everywhere; only the entry point, the runtime
    # I/O, section directives, and the extern-fn C ABI differ:
    # Linux/macOS = System V, Windows = Win64 (rcx,rdx,r8,r9 +
    # 32-byte shadow space). See runtime_x86_* below.
    arch="x86"; argregs=["rdi","rsi","rdx","rcx","r8","r9"]
    def __init__(s,os_name="linux"):
        super().__init__(); s.os=os_name
        s.name="x86_64" if os_name=="linux" else f"x86_64-{os_name}"
    def push(s): s.e("  push rax")
    def push2(s): s.e("  push rdx")
    def pop(s,r): s.e(f"  pop {r}")
    def const(s,v): s.e(f"  mov rax, {v}")
    def mov(s,d,src):
        if d!=src: s.e(f"  mov {d}, {src}")
    def load_local(s,off):
        if isinstance(off,tuple) and off[0]=="f":
            s.e(f"  movq rax, {off[1]}")
        elif isinstance(off,tuple) and off[0]=="r": s.e(f"  mov rax, {off[1]}")
        elif isinstance(off,tuple): s.e(f"  mov rax, [rip+__g_{off[1]}]")
        else: s.e(f"  mov rax, [rbp{off:+d}]")
    def load_local2(s,off):
        if isinstance(off,tuple): s.e(f"  mov rdx, [rip+__g_{off[1]}+8]")
        else: s.e(f"  mov rdx, [rbp{off+8:+d}]")
    def store_local(s,off):
        if isinstance(off,tuple) and off[0]=="f":
            s.e(f"  movq {off[1]}, rax")
        elif isinstance(off,tuple) and off[0]=="r": s.e(f"  mov {off[1]}, rax")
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

class Arm64(Target):
    # macOS arm64 (Apple Silicon), AAPCS64. Primary x0, secondary
    # x1 (slice = x0,x1), args x0-x7, frame x29, callee-saved
    # x19-x24 hold register locals. sp stays 16-byte aligned:
    # every push/pop moves it by 16. Both compilers emit it
    # (tokc.tok target 6); cross-built, not executed yet.
    name="arm64-macos"; arch="arm64"; os="macos"
    argregs=[f"x{i}" for i in range(8)]
    def comment(s,text): s.e(f"// {text}")
    def push(s): s.e("  str x0, [sp, #-16]!")
    def push2(s): s.e("  str x1, [sp, #-16]!")
    def pop(s,r): s.e(f"  ldr {r}, [sp], #16")
    def const(s,v): s.const_reg("x0",v)
    def const_reg(s,r,v):
        v&= (1<<64)-1
        chunks=[(v>>(16*i))&0xffff for i in range(4)]
        if not any(chunks): s.e(f"  movz {r}, #0"); return
        first=True
        for i,c in enumerate(chunks):
            if not c: continue
            if first:
                s.e(f"  movz {r}, #{c}" + (f", lsl #{16*i}" if i else ""))
                first=False
            else:
                s.e(f"  movk {r}, #{c}, lsl #{16*i}")
    def mov(s,d,src):
        if d!=src: s.e(f"  mov {d}, {src}")
    def _slot_addr(s,off,addr="x16"):
        # addr = x29+off, for offsets ldur/stur cannot reach
        if -4095<=off<=4095:
            if off<0: s.e(f"  sub {addr}, x29, #{-off}")
            else: s.e(f"  add {addr}, x29, #{off}")
        else:
            s.const_reg(addr,off); s.e(f"  add {addr}, x29, {addr}")
    def _load_slot(s,off,reg):
        if -256<=off<=255: s.e(f"  ldur {reg}, [x29, #{off}]")
        else:
            s._slot_addr(off); s.e(f"  ldr {reg}, [x16]")
    def _store_slot(s,off,reg):
        if -256<=off<=255: s.e(f"  stur {reg}, [x29, #{off}]")
        else:
            s._slot_addr(off); s.e(f"  str {reg}, [x16]")
    def _global_addr(s,name,addr="x16"):
        s.e(f"  adrp {addr}, __g_{name}@PAGE")
        s.e(f"  add {addr}, {addr}, __g_{name}@PAGEOFF")
    def load_local(s,off):
        if isinstance(off,tuple) and off[0]=="r": s.mov("x0",off[1])
        elif isinstance(off,tuple):
            s._global_addr(off[1]); s.e("  ldr x0, [x16]")
        else: s._load_slot(off,"x0")
    def load_local2(s,off):
        if isinstance(off,tuple):
            s._global_addr(off[1]); s.e("  ldr x1, [x16, #8]")
        else: s._load_slot(off+8,"x1")
    def store_local(s,off):
        if isinstance(off,tuple) and off[0]=="r": s.mov(off[1],"x0")
        elif isinstance(off,tuple):
            s._global_addr(off[1]); s.e("  str x0, [x16]")
        else: s._store_slot(off,"x0")
    def store_local2(s,off):
        if isinstance(off,tuple):
            s._global_addr(off[1]); s.e("  str x1, [x16, #8]")
        else: s._store_slot(off+8,"x1")
    def store_secondary(s,off): s._store_slot(off,"x1")
    def jmp(s,l): s.e(f"  b {l}")
    def jmp_false(s,l): s.e(f"  cbz x0, {l}")
    def call(s,name): s.e(f"  bl {name}")
    def label(s,l): s.e(f"{l}:")

TARGETS=("riscv64","riscv64-linux","x86_64","x86_64-linux",
         "x86_64-windows","x86_64-macos","arm64-macos","wasm",
         "wasm-wasi")
# Target descriptor (registers, calling convention) for a target name.
def make_target(name):
    if name=="riscv64": return RiscV()
    if name=="riscv64-linux": return RiscV("linux")
    if name in ("x86_64","x86_64-linux"): return X86("linux")
    if name=="x86_64-windows": return X86("windows")
    if name=="x86_64-macos": return X86("macos")
    if name=="arm64-macos": return Arm64()
    if name in ("wasm","wasm-wasi"): return WasmTarget()
    raise Err(f"unknown target {name}")

class Gen:
    def __init__(s,fns,target,src_lines,opt=True,lib=False,
                 arena_mib=64,avx2=True,closures=None,wrappers=None):
        s.closures=closures or {}
        s.wrappers=wrappers or {}
        s.lib=lib; s.arena_mib=arena_mib; s.avx2=avx2
        s.exports=[f for f in fns if f[0]=="fn" and len(f)>7 and f[7]]
        s.opt=opt; s.proven=[]
        s.types=build_types(fns)
        s.fns={f[2]:f for f in fns if f[0]=="fn"}
        s.globals=[f for f in fns if f[0]=="global"]
        s.global_types={}
        s.t=target; s.lines=src_lines
        s.has_extern=any(f[6] is None for f in s.fns.values())
        s.strings=[]; s.fconsts=[]; s.used_fregs=[]
        s.label_n=0; s.loops=[]
    def new_label(s,p="L"):
        s.label_n+=1; return f".L{p}{s.label_n}"
    def src_comment(s,line):
        if 1<=line<=len(s.lines):
            # Never emit a backslash in an asm comment: a trailing
            # one splices the next line into the comment under
            # Mach-O's assembler (LLVM MC line-splicing; ELF MC
            # does not), silently deleting the following
            # instruction. That was the first real-Mac segfault:
            # a 90-char-truncated comment ending in "FAIL glob\"
            # swallowed the lea of the "*.o" slice, so glob_match
            # dereferenced a null pointer in tokpack --selftest.
            txt=s.lines[line-1].strip()[:90].replace("\\","/")
            s.t.comment(f"tok line {line}: {txt}")

    def fconst(s,bits):
        """Intern an f64 literal's bits in the constant pool;
        returns its .Lf label index. Used only by the optimised
        float fast paths, so --no-opt assembly is unchanged."""
        if bits not in s.fconsts: s.fconsts.append(bits)
        return s.fconsts.index(bits)
    def float_literal_bits(s,e):
        """Bits if e is an f64 literal (or int literal adapting
        to f64, optionally negated), else None."""
        if e[0]=="float":
            return struct.unpack("<q",struct.pack("<d",e[2]))[0]
        if e[0]=="int":
            return struct.unpack("<q",struct.pack("<d",float(e[2])))[0]
        if e[0]=="un" and e[2]=="-":
            b=s.float_literal_bits(e[3])
            if b is not None: return b ^ (-9223372036854775808)
        return None
    # Float expression temps: a pure f64 arithmetic tree (no
    # calls anywhere in it, so nothing can clobber caller-saved
    # xmm/fa temps mid-tree) is evaluated register-to-register
    # in a small temp pool instead of round-tripping every
    # sub-result through the integer primary + push/pop.
    # Anything impure (calls, match, conversions) keeps the
    # generic stack-machine path. Depth is capped by the pool.
    FTEMP={"x86":["xmm1","xmm0","xmm2","xmm3","xmm4","xmm5",
                  "xmm6","xmm7"],
           "riscv":["fa1","fa0","fa2","fa3","fa4","fa5","fa6",
                    "fa7"]}
    def pure_f(s,e):
        tag=e[0]
        if tag=="bin" and e[2] in ("+","-","*","/"):
            return s.pure_f(e[3]) and s.pure_f(e[4])
        if tag=="un" and e[2]=="-": return s.pure_f(e[3])
        if tag=="call" and e[2] in ("sqrt","fabs","fmin","fmax") \
           and e[2] not in s.fns:
            return all(s.pure_f(a) for a in e[3])
        if tag in ("float","int","var"): return True
        if tag in ("index","field"):
            def has_call(x):
                return isinstance(x,tuple) and (
                    x[0]=="call" or
                    any(has_call(y) for y in x[2:]
                        if isinstance(y,tuple)))
            return not has_call(e)
        return False
    def f_depth(s,e):
        if e[0]=="bin":
            return 1+max(s.f_depth(e[3]),s.f_depth(e[4]))
        if e[0]=="un": return s.f_depth(e[3])
        if e[0]=="call" and len(e[3])==2:
            return 1+max(s.f_depth(e[3][0]),s.f_depth(e[3][1]))
        if e[0]=="call": return s.f_depth(e[3][0])
        return 0
    def eval_f(s,e,depth):
        """Evaluate pure f64 tree e into FTEMP[depth]."""
        t=s.t; dst=s.FTEMP[t.arch][depth]
        bits=s.float_literal_bits(e)
        if bits is not None:
            if t.arch=="x86":
                t.e(f"  movsd {dst}, [rip+.Lf{s.fconst(bits)}]")
            else:
                t.e(f"  la t0, .Lf{s.fconst(bits)}")
                t.e(f"  fld {dst}, 0(t0)")
            return
        if e[0]=="var":
            off=s.lookup_slot(e[2])
            if isinstance(off,tuple) and off[0]=="f":
                if t.arch=="x86": t.e(f"  movaps {dst}, {off[1]}")
                else: t.e(f"  fmv.d {dst}, {off[1]}")
                return
            s.expr(e)
        elif e[0]=="bin":
            s.eval_f(e[3],depth)
            s.eval_f(e[4],depth+1)
            src=s.FTEMP[t.arch][depth+1]
            if t.arch=="x86":
                m={"+":"addsd","-":"subsd","*":"mulsd",
                   "/":"divsd"}[e[2]]
                t.e(f"  {m} {dst}, {src}")
            else:
                m={"+":"fadd","-":"fsub","*":"fmul",
                   "/":"fdiv"}[e[2]]
                t.e(f"  {m}.d {dst}, {dst}, {src}")
            return
        elif e[0]=="call":  # sqrt/fabs/fmin/fmax, in-register
            s.eval_f(e[3][0],depth)
            if len(e[3])==2: s.eval_f(e[3][1],depth+1)
            s.math1_regs(e[2],dst,
                         s.FTEMP[t.arch][depth+1]
                         if len(e[3])==2 else None)
            return
        elif e[0]=="un":  # unary minus: flip the sign bit
            s.eval_f(e[3],depth)
            if t.arch=="x86":
                sign=s.fconst(-9223372036854775808)
                t.e(f"  xorpd {dst}, [rip+.Lf{sign}]")
            else:
                t.e(f"  fneg.d {dst}, {dst}")
            return
        else:  # index / field: bits arrive in the primary
            s.expr(e)
        if t.arch=="x86": t.e(f"  movq {dst}, rax")
        else: t.e(f"  fmv.d.x {dst}, a0")
    def f_tree_ok(s,e):
        return s.opt and s.t.arch in s.FTEMP and s.pure_f(e) \
            and s.f_depth(e)<len(s.FTEMP[s.t.arch])
    def f_store(s,val,off):
        """decl/assign of a pure f64 tree straight into its
        slot/register, skipping the integer primary."""
        if val[0] not in ("bin","un") or not s.f_tree_ok(val):
            return False
        s.eval_f(val,0)
        t=s.t
        if isinstance(off,tuple) and off[0]=="f":
            if t.arch=="x86": t.e(f"  movaps {off[1]}, xmm1")
            else: t.e(f"  fmv.d {off[1]}, fa1")
        else:
            if t.arch=="x86": t.e("  movq rax, xmm1")
            else: t.e("  fmv.x.d a0, fa1")
            t.store_local(off)
        return True
    def math1_regs(s,name,dst,src):
        """sqrt/fabs/fmin/fmax with operands already in float
        registers (dst = left/only, src = right). fmin/fmax
        propagate NaN and order -0 below +0 on every target:
        RISC-V fmin.d/fmax.d already order the zeros but return
        the non-NaN operand, so NaN is checked first there;
        x86 minsd/maxsd return the second operand on NaN or
        equal zeros, so the fixup is explicit."""
        t=s.t
        if t.arch=="x86":
            if name=="sqrt": t.e(f"  sqrtsd {dst}, {dst}")
            elif name=="fabs":
                m=s.fconst(9223372036854775807)
                t.e(f"  andpd {dst}, [rip+.Lf{m}]")
            else:
                lnan=s.new_label("mnan"); ldone=s.new_label("mdone")
                leq=s.new_label("meq")
                t.e(f"  ucomisd {dst}, {src}")
                t.e(f"  jp {lnan}")
                t.e(f"  {'ja' if name=='fmin' else 'jb'} {ldone}2")
                t.e(f"  je {leq}")
                t.e(f"  jmp {ldone}")
                t.label(ldone+"2"); t.e(f"  movaps {dst}, {src}")
                t.e(f"  jmp {ldone}")
                t.label(leq)
                t.e(f"  {'orpd' if name=='fmin' else 'andpd'} "
                    f"{dst}, {src}")
                t.e(f"  jmp {ldone}")
                t.label(lnan); t.e(f"  addsd {dst}, {src}")
                t.label(ldone)
        else:  # riscv
            if name=="sqrt": t.e(f"  fsqrt.d {dst}, {dst}")
            elif name=="fabs": t.e(f"  fabs.d {dst}, {dst}")
            else:
                lnan=s.new_label("mnan"); ldone=s.new_label("mdone")
                t.e(f"  feq.d t1, {dst}, {dst}")
                t.e(f"  feq.d t2, {src}, {src}")
                t.e("  and t1, t1, t2")
                t.branch_far("bnez t1",lnan)
                t.e(f"  {'fmin' if name=='fmin' else 'fmax'}.d "
                    f"{dst}, {dst}, {src}")
                t.jmp(ldone)
                t.label(lnan); t.e(f"  fadd.d {dst}, {dst}, {src}")
                t.label(ldone)
    def gen_math1(s,name,args):
        """Stage-1 math builtin, generic path: argument bits in
        the primary register, result bits back in the primary.
        floor/ceil/round/trunc: x86-64 baseline is SSE2 (no
        roundsd guarantee), so guard |x|>=2^52 / inf / NaN to
        identity, then cvttsd2si+cvtsi2sd (exact below 2^52)
        plus a one-step adjustment; RISC-V uses fcvt.l.d with
        the matching rounding mode under the same guard;
        arm64 has frintm/p/n/z. round is half-to-even."""
        t=s.t
        if len(args)==2:
            s.expr(args[0],"f64"); t.push(); s.expr(args[1],"f64")
        else:
            s.expr(args[0],"f64")
        if t.arch=="arm64":
            if len(args)==2:
                t.pop("x2"); t.e("  fmov d1, x2"); t.e("  fmov d0, x0")
                t.e(f"  {'fmin' if name=='fmin' else 'fmax'} d0, d1, d0")
            elif name=="fabs":
                t.e("  fmov d0, x0"); t.e("  fabs d0, d0")
            elif name=="sqrt":
                t.e("  fmov d0, x0"); t.e("  fsqrt d0, d0")
            else:
                m={"floor":"frintm","ceil":"frintp",
                   "round":"frintn","trunc":"frintz"}[name]
                t.e("  fmov d0, x0"); t.e(f"  {m} d0, d0")
            t.e("  fmov x0, d0"); return
        if name=="fabs":
            if t.arch=="x86":
                t.e("  mov rcx, 9223372036854775807")
                t.e("  and rax, rcx")
            else:
                t.e("  li t1, 9223372036854775807")
                t.e("  and a0, a0, t1")
            return
        if name=="sqrt":
            if t.arch=="x86":
                t.e("  movq xmm0, rax"); t.e("  sqrtsd xmm0, xmm0")
                t.e("  movq rax, xmm0")
            else:
                t.e("  fmv.d.x fa0, a0"); t.e("  fsqrt.d fa0, fa0")
                t.e("  fmv.x.d a0, fa0")
            return
        if name in ("fmin","fmax"):
            if t.arch=="x86":
                t.pop("rcx")
                t.e("  movq xmm1, rcx"); t.e("  movq xmm0, rax")
                s.math1_regs(name,"xmm1","xmm0")
                t.e("  movq rax, xmm1")
            else:
                t.pop("t3")
                t.e("  fmv.d.x fa1, t3"); t.e("  fmv.d.x fa0, a0")
                s.math1_regs(name,"fa1","fa0")
                t.e("  fmv.x.d a0, fa1")
            return
        # floor / ceil / round / trunc
        ldone=s.new_label("rnd")
        if t.arch=="x86":
            t.e("  mov rdx, rax")            # original bits (sign)
            t.e("  mov rcx, 9223372036854775807")
            t.e("  and rcx, rax")
            t.e("  mov r8, 4841369599423283200")  # bits of 2^52
            t.e("  cmp rcx, r8"); t.e(f"  jae {ldone}")
            t.e("  movq xmm0, rax")
            t.e("  cvttsd2si rcx, xmm0")     # trunc, exact here
            t.e("  cvtsi2sd xmm1, rcx")
            if name in ("floor","ceil"):
                # floor: trunc > x (negative fraction) -> -1
                # ceil:  x > trunc (positive fraction) -> +1
                if name=="floor": t.e("  ucomisd xmm1, xmm0")
                else: t.e("  ucomisd xmm0, xmm1")
                lskip=s.new_label("rndskip")
                t.e(f"  jbe {lskip}")
                t.e("  mov r8, 4607182418800017408")  # 1.0
                t.e("  movq xmm2, r8")
                t.e("  subsd xmm1, xmm2" if name=="floor"
                    else "  addsd xmm1, xmm2")
                t.label(lskip)
            elif name=="round":
                # diff = x - trunc in (-1,1); step away from
                # zero past .5, and on an exact .5 tie step
                # only when trunc is odd (half-to-even)
                ladd=s.new_label("rndadd"); lsub=s.new_label("rndsub")
                lfin=s.new_label("rndfin")
                t.e("  movaps xmm2, xmm0"); t.e("  subsd xmm2, xmm1")
                t.e("  mov r8, 4602678819172646912")  # 0.5
                t.e("  movq xmm3, r8")
                t.e("  ucomisd xmm2, xmm3"); t.e(f"  ja {ladd}")
                t.e("  mov r8, -4620693217682128896")  # -0.5 bits
                t.e("  movq xmm3, r8")
                t.e("  ucomisd xmm2, xmm3"); t.e(f"  jb {lsub}")
                t.e("  ucomisd xmm2, xmm3"); t.e(f"  je {lfin}2")
                t.e("  mov r8, 4602678819172646912")
                t.e("  movq xmm3, r8")
                t.e("  ucomisd xmm2, xmm3"); t.e(f"  jne {lfin}")
                t.label(lfin+"2")
                t.e("  test rcx, 1"); t.e(f"  jz {lfin}")
                t.e("  xorpd xmm3, xmm3")
                t.e("  ucomisd xmm2, xmm3"); t.e(f"  ja {ladd}")
                t.label(lsub)
                t.e("  mov r8, 4607182418800017408")
                t.e("  movq xmm3, r8"); t.e("  subsd xmm1, xmm3")
                t.e(f"  jmp {lfin}")
                t.label(ladd)
                t.e("  mov r8, 4607182418800017408")
                t.e("  movq xmm3, r8"); t.e("  addsd xmm1, xmm3")
                t.label(lfin)
            t.e("  movq rax, xmm1")
            # signed zero: a zero result takes x's sign
            # (floor(-0.5)=-1 and friends are nonzero, and a
            # positive result only comes from a positive x)
            t.e("  mov rcx, -9223372036854775808")
            t.e("  and rcx, rdx"); t.e("  or rax, rcx")
            t.label(ldone)
        else:  # riscv
            t.e("  mv t3, a0")               # original bits (sign)
            t.e("  li t1, 9223372036854775807")
            t.e("  and t1, t1, a0")
            t.e("  li t2, 4841369599423283200")  # bits of 2^52
            t.branch_far("bltu t1, t2",ldone)
            t.e("  fmv.d.x fa0, a0")
            rm={"floor":"rdn","ceil":"rup","round":"rne",
                "trunc":"rtz"}[name]
            t.e(f"  fcvt.l.d a1, fa0, {rm}")
            t.e("  fcvt.d.l fa1, a1")
            t.e("  fmv.x.d a0, fa1")
            t.e("  li t1, -9223372036854775808")
            t.e("  and t1, t1, t3"); t.e("  or a0, a0, t1")
            t.label(ldone)
    def spill_fregs(s):
        # x86-64 SysV/macOS: xmm regs are caller-saved, so a
        # callee (Tok, runtime or extern C) may clobber xmm8-15.
        # Park f64 locals in their home slots across the call.
        # RISC-V fs regs are callee-saved: nothing to do. The
        # spill uses [rbp+home], so callers must emit it while
        # rbp is still the frame pointer (extern-call alignment
        # sequences re-purpose rbp; see the extern path).
        if s.t.arch=="x86":
            for r,home in s.used_fregs:
                s.t.e(f"  movsd [rbp{home:+d}], {r}")
    def reload_fregs(s):
        if s.t.arch=="x86":
            for r,home in s.used_fregs:
                s.t.e(f"  movsd {r}, [rbp{home:+d}]")
    def call(s,name):
        s.spill_fregs(); s.t.call(name); s.reload_fregs()
    def esize(s,ty): return type_size(ty,s.types)
    def is_agg(s,ty): return is_agg(ty,s.types)
    def lea_slot(s,off):
        """primary = address of a local slot / global"""
        t=s.t
        if isinstance(off,tuple):
            if t.arch=="riscv": t.e(f"  la a0, __g_{off[1]}")
            elif t.arch=="arm64": t._global_addr(off[1],"x0")
            else: t.e(f"  lea rax, [rip+__g_{off[1]}]")
        elif t.arch=="riscv": t.addi_big("a0","s0",off)
        elif t.arch=="arm64": t._slot_addr(off,"x0")
        else: t.e(f"  lea rax, [rbp{off:+d}]")
    def copy_mem(s,size):
        """copy size bytes: dst primary, src pushed on stack.
        Leaves primary = dst."""
        t=s.t
        if t.arch=="riscv":
            t.pop("t1")
            for off in range(0,size,8):
                if off<=2047:
                    t.e(f"  ld t2, {off}(t1)")
                    t.e(f"  sd t2, {off}(a0)")
                else:
                    t.e(f"  li t6, {off}")
                    t.e("  add t6, t1, t6"); t.e("  ld t2, 0(t6)")
                    t.e(f"  li t5, {off}")
                    t.e("  add t5, a0, t5"); t.e("  sd t2, 0(t5)")
            for off in range(size//8*8,size):
                if off<=2047:
                    t.e(f"  lbu t2, {off}(t1)")
                    t.e(f"  sb t2, {off}(a0)")
                else:
                    t.e(f"  li t6, {off}")
                    t.e("  add t6, t1, t6"); t.e("  lbu t2, 0(t6)")
                    t.e(f"  li t5, {off}")
                    t.e("  add t5, a0, t5"); t.e("  sb t2, 0(t5)")
        elif t.arch=="arm64":
            t.pop("x2")
            for off in range(0,size,8):
                t.e(f"  ldr x3, [x2, #{off}]")
                t.e(f"  str x3, [x0, #{off}]")
            for off in range(size//8*8,size):
                t.e(f"  ldrb w3, [x2, #{off}]")
                t.e(f"  strb w3, [x0, #{off}]")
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
            if t.arch=="riscv": t.e("  ld a0, 16(sp)")
            elif t.arch=="arm64": t.e("  ldr x0, [sp, #16]")
            else: t.e("  mov rax, [rsp+8]")
            s.copy_mem(size)  # pops src, primary=dst
            if t.arch=="riscv": t.e("  addi sp, sp, 16")
            elif t.arch=="arm64": t.e("  add sp, sp, #16")
            else: t.e("  add rsp, 8")  # drop pushed dst
            return
        if is_fat(ty):
            if t.arch=="riscv":
                t.pop("t0"); t.e("  sd a0, 0(t0)"); t.e("  sd a1, 8(t0)")
            elif t.arch=="arm64":
                t.pop("x2"); t.e("  str x0, [x2]")
                t.e("  str x1, [x2, #8]")
            else:
                t.pop("rcx"); t.e("  mov [rcx], rax")
                t.e("  mov [rcx+8], rdx")
            return
        if t.arch=="riscv":
            t.pop("t0")
            t.e({8:"  sd a0, 0(t0)",4:"  sw a0, 0(t0)",
                 1:"  sb a0, 0(t0)"}[size])
        elif t.arch=="arm64":
            t.pop("x2")
            t.e({8:"  str x0, [x2]",4:"  str w0, [x2]",
                 1:"  strb w0, [x2]"}[size])
        else:
            t.pop("rcx")
            if size==8: t.e("  mov [rcx], rax")
            elif size==4: t.e("  mov [rcx], eax")
            else: t.e("  mov [rcx], al")
    def rotate_store(s,ty):
        """primary=dst addr, stack=value (push, plus push2 if
        slice). Stores value at dst."""
        t=s.t
        if is_fat(ty):
            if t.arch=="riscv":
                t.e("  ld t0, 16(sp)"); t.e("  ld t1, 0(sp)")
                t.e("  sd a0, 16(sp)"); t.e("  mv a1, t1")
                t.e("  mv a0, t0"); t.e("  addi sp, sp, 16")
            elif t.arch=="arm64":
                t.e("  ldr x2, [sp, #16]"); t.e("  ldr x3, [sp]")
                t.e("  str x0, [sp, #16]"); t.e("  mov x1, x3")
                t.e("  mov x0, x2"); t.e("  add sp, sp, #16")
            else:
                t.e("  mov rcx, [rsp+8]"); t.e("  mov rdx, [rsp]")
                t.e("  mov [rsp+8], rax"); t.e("  mov rax, rcx")
                t.e("  add rsp, 8")
        else:
            if t.arch=="riscv":
                t.e("  ld t0, 0(sp)"); t.e("  sd a0, 0(sp)")
                t.e("  mv a0, t0")
            elif t.arch=="arm64":
                t.e("  ldr x2, [sp]"); t.e("  str x0, [sp]")
                t.e("  mov x0, x2")
            else:
                t.e("  xchg rax, [rsp]")
        s.store_at(ty)
    def load_at(s,ty):
        """primary = address; load scalar/slice, agg stays ptr"""
        t=s.t
        if is_agg(ty,s.types): return
        if is_fat(ty):
            if t.arch=="riscv":
                t.e("  ld a1, 8(a0)"); t.e("  ld a0, 0(a0)")
            elif t.arch=="arm64":
                t.e("  ldr x1, [x0, #8]"); t.e("  ldr x0, [x0]")
            else:
                t.e("  mov rdx, [rax+8]"); t.e("  mov rax, [rax]")
            return
        size=s.esize(ty)
        if t.arch=="riscv":
            t.e({8:"  ld a0, 0(a0)",4:"  lw a0, 0(a0)",
                 1:"  lbu a0, 0(a0)"}[size])
        elif t.arch=="arm64":
            t.e({8:"  ldr x0, [x0]",4:"  ldrsw x0, [x0]",
                 1:"  ldrb w0, [x0]"}[size])
        else:
            if size==8: t.e("  mov rax, [rax]")
            elif size==4: t.e("  movsxd rax, dword ptr [rax]")
            else: t.e("  movzx rax, byte ptr [rax]")

    def load_agg_pair(s,ty):
        """primary = aggregate address; load its two register
        words into primary/secondary for a <=16B return. An
        aggregate of <=8 bytes has no second word: zero it
        instead of reading past the object (the word above a
        frame slot, array element or arena allocation is not
        part of the value)."""
        t=s.t
        if s.esize(ty)<=8:
            if t.arch=="riscv":
                t.e("  li a1, 0"); t.e("  ld a0, 0(a0)")
            elif t.arch=="arm64":
                t.e("  mov x1, #0"); t.e("  ldr x0, [x0]")
            else:
                t.e("  xor edx, edx"); t.e("  mov rax, [rax]")
        elif t.arch=="riscv":
            t.e("  ld a1, 8(a0)"); t.e("  ld a0, 0(a0)")
        elif t.arch=="arm64":
            t.e("  ldr x1, [x0, #8]"); t.e("  ldr x0, [x0]")
        else:
            t.e("  mov rdx, [rax+8]"); t.e("  mov rax, [rax]")

    # ---- frame layout: one distinct slot per declaration, no reuse.
    # Predictable over compact: slot numbers follow source order.
    CALLEE={"riscv":["s1","s2","s3","s4","s5","s6"],
            "x86":["rbx","r12","r13","r14","r15"],
            "arm64":["x19","x20","x21","x22","x23","x24"]}
    # Float registers for f64 locals/params (opt only). x86-64:
    # xmm8-xmm15, above every internal/extern-argument use
    # (xmm0/xmm1 temps, xmm0-xmm7 SysV args, xmm0-xmm3 Win64);
    # SysV/macOS xmm are caller-saved, so Gen.call spills them
    # to home slots around every call, and Win64 (xmm6-xmm15
    # callee-saved) also saves/restores them in the prologue.
    # RISC-V: fs0-fs7, callee-saved in lp64d, saved/restored in
    # the prologue, no call spill needed. arm64-macos keeps f64
    # as bits in GPRs (no f64 register locals; stated in SPEC).
    # A scalar local's address is never taken (addr()
    # rejects scalars), so an f-register local cannot be aliased.
    FREG={"riscv":[f"fs{i}" for i in range(8)],
          "x86":[f"xmm{i}" for i in range(8,16)],
          "arm64":[]}
    def layout(s,fn):
        s.slots={}; s.next_off=16
        s.free_regs=list(s.CALLEE[s.t.arch]) if s.opt else []
        s.used_regs=[]
        s.free_fregs=list(s.FREG[s.t.arch]) if s.opt else []
        s.used_fregs=[]  # (reg, home_slot) in allocation order
        def scalar_slot():
            if s.free_regs:
                r=s.free_regs.pop(0); s.used_regs.append(r); return ("r",r)
            return alloc_slot()
        def alloc_slot(nbytes=8):
            s.next_off+=nbytes; return -s.next_off
        def slot_for(ty):
            if is_fat(ty): return alloc_slot(16)
            if is_agg(ty,s.types):
                # 16-byte minimum: a <=16B aggregate travels in
                # two registers and the callee spills both words
                # into its param slot, so an 8-byte struct's slot
                # must still reserve the second word — otherwise
                # the spill overwrites the slot above it (saved
                # s0 on riscv, corrupting every caller local
                # addressed through it; Gemini batch 4, 212)
                return alloc_slot(max(16,(s.esize(ty)+7)//8*8))
            if ty=="f64" and s.free_fregs:
                r=s.free_fregs.pop(0); home=alloc_slot()
                s.used_fregs.append((r,home))
                return ("f",r,home)
            return scalar_slot()
        def walk_expr(e,env):
            if not isinstance(e,tuple): return
            if e[0] in ("structlit","variant","dotcall","match",
                        "closure"):
                s.temp_slots[id(e)]=alloc_slot()
            if e[0]=="icall":
                ct=s.type_of(e[2],env)
                if is_fn(ct) and is_agg(fn_sig(ct)[1],s.types):
                    s.temp_slots[id(e)]=alloc_slot()
            if e[0]=="try":
                s.temp_slots[id(e)]=(alloc_slot(),alloc_slot())
            if e[0]=="call" and e[2] in ("ok","err"):
                s.temp_slots[id(e)]=alloc_slot()
            if e[0]=="call" and e[2] in s.fns and \
               is_agg(s.fns[e[2]][4],s.types):
                s.temp_slots[id(e)]=alloc_slot()
            if e[0]=="call" and e[2] in env and is_fn(env[e[2]]) and \
               is_agg(fn_sig(env[e[2]])[1],s.types):
                s.temp_slots[id(e)]=alloc_slot()
            if e[0]=="dotcall" and not \
               (e[2][0]=="var" and e[2][2] in s.types and
                e[2][2] not in env):
                # field fn-value call returning an aggregate
                try:
                    ft=s.type_of(("field",e[1],e[2],e[3]),env)
                except Exception:
                    ft=None
                if ft and is_fn(ft) and \
                   is_agg(fn_sig(ft)[1],s.types):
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
                # loop invariants (last element) are compile-time
                # only: never walk them for slots (zero cost)
                parts=st[2:-1] if tag in ("forrange","forslice",
                                          "forcond") else st[2:]
                for x in parts:
                    if isinstance(x,tuple): walk_expr(x,env)
                if tag=="decl":
                    ty=s.type_of(st[3],env)
                    if ty=="int": ty="i64"
                    s.slots[id(st)]=slot_for(ty)
                    env=dict(env); env[st[2]]=ty
                elif tag=="forrange":
                    s.slots[id(st)]=(scalar_slot(),alloc_slot(),alloc_slot())
                    walk(st[5],dict(env,**{st[2]:"i64"}))
                elif tag=="forslice":
                    et=elem(s.type_of(st[3],env))
                    s.slots[id(st)]=(alloc_slot(),alloc_slot(),scalar_slot(),
                                     slot_for(et))
                    walk(st[4],dict(env,**{st[2]:et}))
                elif tag=="if": walk(st[3],env); walk(st[4],env)
                elif tag=="forcond": walk(st[3],env)
        # params first
        s.temp_slots={}; s.arm_slots={}
        # hidden sret pointer slot for >16-byte aggregate return
        s.sret_slot=alloc_slot() if is_agg(fn[4],s.types) and \
            s.esize(fn[4])>16 else None
        s.param_slots={}
        for name,ty in fn[3]:
            if is_fat(ty): s.param_slots[name]=alloc_slot(16)
            elif is_agg(ty,s.types):
                # 16-byte minimum, as in slot_for: both register
                # words are spilled here (see slot_for)
                s.param_slots[name]=alloc_slot(
                    max(16,(s.esize(ty)+7)//8*8))
            else: s.param_slots[name]=slot_for(ty)
        # closure captures materialise as locals at entry
        s.capture_slots={}
        captures=fn[8] if len(fn)>8 and fn[8] else []
        for cn,ct in captures:
            s.capture_slots[cn]=slot_for(ct)
        walk(fn[6],{**s.global_types,**dict(fn[3]),
                    **dict(captures)})
        # hidden temps for array literals / index stores: 4 spare slots
        s.temps=[alloc_slot() for _ in range(4)]
        s.save_slots={r:alloc_slot() for r in s.used_regs}
        s.fsave_slots={r:alloc_slot() for r,_ in s.used_fregs}
        s.frame=(s.next_off+31)//16*16
        return s.frame

    def env_types(s,fn):
        # name->type for params; decl types are (re)derived during walk
        return dict(fn[3])

    def type_of(s,e,env):
        tag=e[0]
        if tag=="int": return "int"
        if tag=="float": return "f64"
        if tag=="char": return "u8"
        if tag=="str": return "[]u8"
        if tag=="bool": return "bool"
        if tag=="var":
            if e[2] in env: return env[e[2]]
            # top-level fn as value (the fn itself may have been
            # inlined away; its wrapper thunk carries the type)
            f=s.fns[s.wrappers[e[2]]]
            return fn_type([pt for _,pt in f[3][1:]],f[4],f[5])
        if tag=="closure": return s.closures[e[2]]["ty"]
        if tag=="icall": return fn_sig(s.type_of(e[2],env))[1]
        if tag=="array":
            if not e[2]: return e[3][0] or "[]i64"
            t=s.type_of(e[2][0],env); return "[]"+("i64" if t=="int" else t)
        if tag=="index": return elem(s.type_of(e[2],env))
        if tag=="field":
            if e[2][0]=="var" and e[2][2] in s.types:
                return e[2][2]
            bt=s.type_of(e[2],env)
            return dict(s.types[bt]["members"])[e[3]]
        if tag=="dotcall":
            if e[2][0]=="var" and e[2][2] in s.types and \
               e[2][2] not in env:
                return e[2][2]
            ft=s.type_of(("field",e[1],e[2],e[3]),env)
            return fn_sig(ft)[1]
        if tag=="structlit": return e[2]
        if tag=="try":
            return result_inner(s.type_of(e[2],env))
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
            if e[2] in INTS or e[2]=="f64": return e[2]
            if e[2] in MATH1 and e[2] not in s.fns: return "f64"
            if e[2] in ("len","addr","arena_mark"): return "i64"
            if e[2]=="alloc": return "[]"+e[3][0][2]
            if e[2] in ("print","eprint","exit","arena_reset"): return "void"
            if e[2] in ("readfile","arg"): return "[]u8"
            if e[2]=="tryreadfile": return "![]u8"
            if e[2]=="trywritefile": return "!bool"
            if e[2]=="writefile": return "bool"
            if e[2]=="nargs": return "i64"
            if e[2]=="sub": return s.type_of(e[3][0],env)
            if e[2] in env and is_fn(env[e[2]]):
                return fn_sig(env[e[2]])[1]
            return s.fns[e[2]][4]
        return "i64"

    def sections(s):
        # (text, rodata, bss, data) section directives per OS
        if s.t.os=="macos":
            return (".section __TEXT,__text",".section __TEXT,__const",
                    ".section __DATA,__bss",".section __DATA,__data")
        if s.t.os=="windows":
            return (".section .text",".section .rdata",
                    ".section .bss",".section .data")
        return (".section .text",".section .rodata",
                ".section .bss",".section .data")

    def generate(s):
        t=s.t
        text,rodata,bss,data=s.sections()
        if t.arch=="x86":
            t.e(".intel_syntax noprefix")
        t.e(text)
        # Entry point per platform. Linux x86-64 with extern fn:
        # the C runtime owns _start and calls our main; without
        # externs we are _start ourselves. macOS: libSystem calls
        # _main (argc,argv) either way. Windows: no CRT, the PE
        # entry is tok_entry and the runtime parses the command
        # line itself. Bare-metal RISC-V: _start, extern symbols
        # are the linker's problem (honestly).
        if s.lib:
            # library: no entry point; the host owns main/_start
            # and calls tok_init / the export wrappers below
            t.comment("library (--lib): no entry point; host "
                      "calls tok_init and export fn symbols")
        elif t.os=="macos":
            t.e(".globl _main")
        elif t.os=="windows":
            t.e(".globl tok_entry")
        elif t.os=="linux" and s.has_extern:
            # x86-64 and RISC-V Linux alike: libc owns _start
            t.e(".globl main")
        else:
            t.e(".globl _start")
        if s.lib or s.exports:
            t.e(f".globl {t.csym('tok_init')}")
            for f in s.exports:
                t.e(f".globl {t.csym(f[2])}")
        s.env={}
        for g in s.globals:
            ty=s.type_of(g[3],s.env)
            s.global_types[g[2]]="i64" if ty=="int" else ty
            s.env=dict(s.global_types)
        init_body=[("assign",g[1],("var",g[1],g[2]),"=",g[3])
                   for g in s.globals]
        s.gen_fn(("fn",1,"__init_globals",[],"void",True,init_body,False))
        for f in s.fns.values():
            if f[6] is not None: s.gen_fn(f)
        if s.lib or s.exports:
            s.gen_tok_init()
            for f in s.exports: s.gen_export(f)
        s.runtime()
        # data
        t.e(rodata)
        for i,(txt) in enumerate(s.strings):
            t.e(f".Lstr{i}:")
            bs=_enc(txt)
            t.e("  .byte "+",".join(str(b) for b in bs) if bs else "  .byte 0")
        for i,bits in enumerate(s.fconsts):
            if bits in (-9223372036854775808,9223372036854775807):
                # xorpd/andpd masks: memory operand must be
                # 16-byte aligned, and 16 bytes wide
                al=".align 4" if t.os=="macos" else ".align 16"
                t.e(al); t.e(f".Lf{i}: .quad {bits}, 0")
            else:
                al=".align 3" if t.os=="macos" else ".align 8"
                t.e(al); t.e(f".Lf{i}: .quad {bits}")
        for name,msg in MSGS.items():
            t.e(f".Lmsg_{name}:")
            t.e("  .byte "+",".join(str(b) for b in msg.encode()))
            t.e(f".Lmsg_{name}_len = {len(msg.encode())}")
        # Mach-O .align is a power of two, ELF/COFF a byte count
        al16,al8=(".align 4",".align 3") if t.os=="macos" \
            else (".align 16",".align 8")
        t.e(bss)
        t.e(al16)
        for g in s.globals:
            gt=s.global_types[g[2]]
            gsize=max(16,(s.esize(gt)+7)//8*8)
            t.e(al8); t.e(f"__g_{g[2]}: .skip {gsize}")
        # bump arena, --arena-mib MiB (default 64)
        t.e(f"__arena: .skip {s.arena_mib*1048576}")
        t.e("__arena_end:")
        if not s.lib:
            # library code runs on the host's stack; the 16 MiB
            # Tok stack is only for the entry point to switch to
            if t.name=="riscv64-linux":
                # lp64d sp must be 16-byte aligned at C calls
                t.e(al16)
            t.e("__stack: .skip 16777216")  # 16 MiB stack
            t.e("__stack_top:")
        if t.os=="windows":
            # command-line copy + parsed argv pointers (runtime)
            t.e("__cmdline_buf: .skip 32768")
            t.e("__argv_buf: .skip 8192")
        t.e(data)
        t.e(al8)
        if s.lib or s.exports:
            t.e("__tok_inited: .quad 0")
        t.e("__arena_ptr: .quad __arena")
        t.e("__out_fd: .quad 1")
        t.e("__argc: .quad 0")
        t.e("__argv: .quad 0")
        if t.arch=="x86" and t.os in ("linux","macos"):
            t.e("__ext_saved_rsp: .quad 0")
        if t.name=="riscv64-linux" and s.has_extern and not s.lib:
            t.e("__ext_saved_sp: .quad 0")
            t.e("__ext_saved_ra: .quad 0")
        if t.os=="linux" and t.arch in ("x86","riscv") and \
           (s.has_extern or s.lib or s.exports):
            t.e('.section .note.GNU-stack,"",@progbits')
        lines=peephole(t.out,t.arch) if s.opt else t.out
        return "\n".join(lines)+"\n"

    def fn_label(s,name):
        # export fns: the C symbol is the wrapper, so the Tok
        # body gets a reserved internal label
        f=s.fns.get(name)
        if name=="main": return "tok_main"
        if f is not None and len(f)>7 and f[7]:
            return "__tok_export_"+name
        return name

    def gen_fn(s,fn):
        t=s.t; _,line,name,params,ret,io,body=fn[:7]
        frame=s.layout(fn); s._ret=ret; s._frame=frame
        captures=fn[8] if len(fn)>8 and fn[8] else []
        s.env={**s.global_types,**dict(params),**dict(captures)}
        s.scopes=[{**s.param_slots,**s.capture_slots}]
        s.src_comment(line)
        t.label(s.fn_label(name))
        if t.arch=="riscv":
            t.addi_big("sp","sp",-(frame+16))
            t.sd_off("ra",frame+8,"sp"); t.sd_off("s0",frame,"sp")
            t.addi_big("s0","sp",frame+16)
        elif t.arch=="arm64":
            t.e("  stp x29, x30, [sp, #-16]!")
            t.e("  mov x29, sp")
            if frame<=4080: t.e(f"  sub sp, sp, #{frame}")
            else:
                t.const_reg("x16",frame); t.e("  sub sp, sp, x16")
            for r in s.used_regs:
                t._store_slot(s.save_slots[r],r)
        else:
            t.e("  push rbp"); t.e("  mov rbp, rsp")
            if frame: t.e(f"  sub rsp, {frame}")
            # save callee-saved regs in their frame slots (pushing
            # them would overlap slots at [rbp-24] and below)
            for r in s.used_regs:
                t.e(f"  mov [rbp{s.save_slots[r]:+d}], {r}")
            if t.os=="windows":
                # Win64 xmm6-xmm15 are callee-saved
                for r,_ in s.used_fregs:
                    t.e(f"  movsd [rbp{s.fsave_slots[r]:+d}], {r}")
        if t.arch=="riscv":
            for r in s.used_regs: t.sd_off(r,s.save_slots[r])
            for r,_ in s.used_fregs: t.fsd_off(r,s.fsave_slots[r])
        # spill params from arg registers to their slots
        # (>16-byte aggregate return: hidden sret pointer first)
        reg_i=0
        if s.sret_slot is not None:
            src="a0" if t.arch=="riscv" else t.argregs[0]
            reg_i=1
            if t.arch=="riscv": t.sd_off(src,s.sret_slot)
            elif t.arch=="arm64": t._store_slot(s.sret_slot,src)
            else: t.e(f"  mov [rbp{s.sret_slot:+d}], {src}")
        big_params=[]
        for pname,pty in params:
            off=s.param_slots[pname]
            src=f"a{reg_i}" if t.arch=="riscv" else t.argregs[reg_i]
            reg_i+=1
            if isinstance(off,tuple) and off[0]=="f":
                if t.arch=="riscv": t.e(f"  fmv.d.x {off[1]}, {src}")
                else: t.e(f"  movq {off[1]}, {src}")
            elif isinstance(off,tuple) and off[0]=="r":
                t.mov(off[1],src)
            elif t.arch=="riscv":
                t.sd_off(src,off)
            elif t.arch=="arm64":
                t._store_slot(off,src)
            else:
                t.e(f"  mov [rbp{off:+d}], {src}")
            if is_fat(pty) or (is_agg(pty,s.types)
                                 and s.esize(pty)<=16):
                src2=f"a{reg_i}" if t.arch=="riscv" else t.argregs[reg_i]
                reg_i+=1
                if t.arch=="riscv": t.sd_off(src2,off+8)
                elif t.arch=="arm64": t._store_slot(off+8,src2)
                else: t.e(f"  mov [rbp{off+8:+d}], {src2}")
            elif is_agg(pty,s.types):
                # hidden pointer to caller's copy; copy into slot
                big_params.append((off,pty))
        for off,pty in big_params:
            t.load_local(off); t.push()
            s.lea_slot(off); s.copy_mem(s.esize(pty))
        # materialise captures from the env struct (__tok_env)
        if captures:
            env_ty=fn[9]
            offsets=s.types[env_ty]["offsets"]
            for cn,ct in captures:
                off=s.capture_slots[cn]
                t.load_local(s.param_slots["__tok_env"])
                fo=offsets[cn]
                if fo:
                    if t.arch=="riscv": t.addi_big("a0","a0",fo)
                    elif t.arch=="arm64":
                        if fo<=4095: t.e(f"  add x0, x0, #{fo}")
                        else:
                            t.const_reg("x16",fo)
                            t.e("  add x0, x0, x16")
                    else: t.e(f"  add rax, {fo}")
                s.load_at(ct)
                if is_agg(ct,s.types):
                    t.push(); s.lea_slot(off)
                    s.copy_mem(s.esize(ct))
                else:
                    t.store_local(off)
                    if is_fat(ct): t.store_local2(off)
        s.ret_label=s.new_label("ret")
        s.block(body)
        # label BEFORE the void zeroing: a bare `ret` jumps here
        # and must not skip it (stale rax/a0/x0 became the exit
        # code of a void main — Claude corpus find, 2026-12-20)
        t.label(s.ret_label)
        if ret=="void": t.const(0)
        s.teardown(frame)
        t.e("  ret")

    def teardown(s,frame):
        t=s.t
        if t.arch=="riscv":
            for r,_ in s.used_fregs: t.fld_off(r,s.fsave_slots[r])
            for r in s.used_regs: t.ld_off(r,s.save_slots[r])
            t.ld_off("ra",frame+8,"sp"); t.ld_off("s0",frame,"sp")
            t.addi_big("sp","sp",frame+16)
        elif t.arch=="arm64":
            for r in s.used_regs: t._load_slot(s.save_slots[r],r)
            t.e("  mov sp, x29")
            t.e("  ldp x29, x30, [sp], #16")
        else:
            if t.os=="windows":
                for r,_ in s.used_fregs:
                    t.e(f"  movsd {r}, [rbp{s.fsave_slots[r]:+d}]")
            for r in s.used_regs:
                t.e(f"  mov {r}, [rbp{s.save_slots[r]:+d}]")
            t.e("  mov rsp, rbp")
            t.e("  pop rbp")

    # ------------------------------------------------ export / --lib
    # `export fn` is `extern fn` in reverse: a C-ABI wrapper symbol
    # (verbatim name; leading _ on Mach-O) that auto-initialises
    # globals once, shuffles C arguments into Tok's internal
    # register convention, calls the Tok function, and returns a
    # scalar in rax/xmm0 (a0/fa0, x0/d0). Code runs on the host's
    # stack: Tok frames save every callee-saved register they use,
    # and extern-call sequences align rsp themselves, so no stack
    # switch is needed (or wanted: host callbacks may re-enter).
    # Argument words are bounded by the internal register budget
    # (6 x86-64, 8 RISC-V/arm64), so on SysV/lp64d/AAPCS64 every
    # argument arrives in a register; Win64 positions 4-5 arrive
    # on the stack and are read from there.
    def e_init_globals(s):
        # Entry points must go through tok_init when exports
        # exist: export wrappers auto-call it, and a direct
        # __init_globals here would leave __tok_inited clear,
        # so the first export call from C would re-run every
        # global initialiser (arena exhausted on big pools).
        t=s.t
        if s.exports:
            op="bl" if t.arch=="arm64" else "call"
            t.e(f"  {op} {t.csym('tok_init')}")
        elif t.arch=="arm64":
            t.e("  bl __init_globals")
        else:
            t.e("  call __init_globals")

    def gen_tok_init(s):
        t=s.t
        t.comment("tok_init: run global initialisers exactly "
                  "once (idempotent; exports auto-call it)")
        t.label(t.csym("tok_init"))
        if t.arch=="riscv":
            t.e("  la t0, __tok_inited"); t.e("  ld t1, 0(t0)")
            t.e("  bnez t1, .Ltok_init_done")
            t.e("  li t1, 1"); t.e("  sd t1, 0(t0)")
            if t.os=="bare":
                # bare metal: enable the FPU like _start does
                # (mstatus is privileged: illegal under Linux,
                # where the kernel enables the FPU for us)
                t.e("  li t0, 0x6000"); t.e("  csrs mstatus, t0")
            t.e("  addi sp, sp, -16"); t.e("  sd ra, 8(sp)")
            t.e("  call __init_globals")
            t.e("  ld ra, 8(sp)"); t.e("  addi sp, sp, 16")
            t.label(".Ltok_init_done")
            t.e("  li a0, 0"); t.e("  ret")
        elif t.arch=="arm64":
            t.e("  adrp x16, __tok_inited@PAGE")
            t.e("  add x16, x16, __tok_inited@PAGEOFF")
            t.e("  ldr x17, [x16]"); t.e("  cbnz x17, .Ltok_init_done")
            t.e("  mov x17, #1"); t.e("  str x17, [x16]")
            t.e("  str x30, [sp, #-16]!")
            t.e("  bl __init_globals")
            t.e("  ldr x30, [sp], #16")
            t.label(".Ltok_init_done")
            t.e("  mov x0, #0"); t.e("  ret")
        else:
            t.e("  cmp qword ptr [rip+__tok_inited], 0")
            t.e("  jne .Ltok_init_done")
            t.e("  mov qword ptr [rip+__tok_inited], 1")
            t.e("  push rbp"); t.e("  mov rbp, rsp")
            t.e("  and rsp, -16")
            if t.os=="windows": t.e("  sub rsp, 32")
            t.e("  call __init_globals")
            t.e("  mov rsp, rbp"); t.e("  pop rbp")
            t.label(".Ltok_init_done")
            t.e("  xor eax, eax"); t.e("  ret")

    def gen_export(s,f):
        t=s.t; _,line,name,params,ret,io,body=f[:7]
        words=[w for pn,pt in params
               for w in (["i64","i64"] if is_slice(pt) else [pt])]
        s.src_comment(line)
        t.comment(f"export fn {name}: C ABI wrapper")
        t.label(t.csym(name))
        if t.arch=="x86" and t.os=="windows":
            winregs=["rcx","rdx","r8","r9"]
            t.e("  push rbp"); t.e("  mov rbp, rsp")
            t.e("  sub rsp, 64")
            for i in range(4):
                t.e(f"  mov [rbp{-8*(i+1):+d}], {winregs[i]}")
                t.e(f"  movsd [rbp{-8*(i+5):+d}], xmm{i}")
            t.e("  call tok_init")
            for i,w in enumerate(words):
                dst=t.argregs[i]
                if i<4:
                    src=f"[rbp{-8*(i+5):+d}]" if w=="f64" \
                        else f"[rbp{-8*(i+1):+d}]"
                else:
                    # Win64 stack args: [rsp+40..] at entry,
                    # rbp is 8 below entry rsp
                    src=f"[rbp+{48+(i-4)*8}]"
                t.e(f"  mov {dst}, {src}")
                s._wrap_export_arg(dst,w)
            t.e(f"  call {s.fn_label(name)}")
            if ret=="f64": t.e("  movq xmm0, rax")
            t.e("  mov rsp, rbp"); t.e("  pop rbp"); t.e("  ret")
        elif t.arch=="x86":
            t.e("  push rbp"); t.e("  mov rbp, rsp")
            t.e("  sub rsp, 112")
            for i,r in enumerate(t.argregs):
                t.e(f"  mov [rbp{-8*(i+1):+d}], {r}")
            for i in range(8):
                t.e(f"  movsd [rbp{-8*(i+7):+d}], xmm{i}")
            t.e(f"  call {t.csym('tok_init')}")
            ii=fi=0
            for i,w in enumerate(words):
                dst=t.argregs[i]
                if w=="f64":
                    t.e(f"  mov {dst}, [rbp{-8*(fi+7):+d}]"); fi+=1
                else:
                    t.e(f"  mov {dst}, [rbp{-8*(ii+1):+d}]"); ii+=1
                s._wrap_export_arg(dst,w)
            t.e(f"  call {s.fn_label(name)}")
            if ret=="f64": t.e("  movq xmm0, rax")
            t.e("  mov rsp, rbp"); t.e("  pop rbp"); t.e("  ret")
        elif t.arch=="arm64":
            t.e("  stp x29, x30, [sp, #-176]!")
            t.e("  mov x29, sp")
            for i in range(8):
                t.e(f"  str x{i}, [sp, #{16+i*8}]")
                t.e(f"  str d{i}, [sp, #{80+i*8}]")
            t.e(f"  bl {t.csym('tok_init')}")
            ii=fi=0
            for i,w in enumerate(words):
                if w=="f64":
                    t.e(f"  ldr x{i}, [sp, #{80+fi*8}]"); fi+=1
                else:
                    t.e(f"  ldr x{i}, [sp, #{16+ii*8}]"); ii+=1
                s._wrap_export_arg(f"x{i}",w)
            t.e(f"  bl {s.fn_label(name)}")
            if ret=="f64": t.e("  fmov d0, x0")
            t.e("  ldp x29, x30, [sp], #176"); t.e("  ret")
        else:  # riscv64 lp64d
            t.e("  addi sp, sp, -176"); t.e("  sd ra, 168(sp)")
            for i in range(8):
                t.e(f"  sd a{i}, {i*8}(sp)")
                t.e(f"  fsd fa{i}, {64+i*8}(sp)")
            t.e("  call tok_init")
            ii=fi=0
            for i,w in enumerate(words):
                if w=="f64":
                    t.e(f"  ld a{i}, {64+fi*8}(sp)"); fi+=1
                else:
                    t.e(f"  ld a{i}, {ii*8}(sp)"); ii+=1
                s._wrap_export_arg(f"a{i}",w)
            t.e(f"  call {s.fn_label(name)}")
            if ret=="f64": t.e("  fmv.d.x fa0, a0")
            t.e("  ld ra, 168(sp)"); t.e("  addi sp, sp, 176")
            t.e("  ret")

    def _wrap_export_arg(s,reg,ty):
        # C leaves narrow arguments in the low bits only; restore
        # Tok's sign/zero-extended invariant (as extern returns do)
        t=s.t
        if ty=="i32":
            if t.arch=="riscv": t.e(f"  sext.w {reg}, {reg}")
            elif t.arch=="arm64": t.e(f"  sxtw {reg}, w{reg[1:]}")
            else: t.e(f"  movsxd {reg}, {reg.replace('r','e',1) if reg[1].isdigit()==False else reg+'d'}")
        elif ty in ("u8","bool"):
            mask=255 if ty=="u8" else 1
            if t.arch=="riscv": t.e(f"  andi {reg}, {reg}, {mask}")
            elif t.arch=="arm64": t.e(f"  and {reg}, {reg}, #{mask}")
            else: t.e(f"  and {reg}, {mask}")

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

    # ---- vectorisation (x86-64 AVX2 4 lanes behind runtime
    # cpuid/xgetbv dispatch for n>=16, SSE2 2 lanes otherwise;
    # --no-avx2 forces SSE2; bench/VECTORISATION.md)
    # Only proven idioms: elementwise map/fill/copy and i64 sum
    # reduction over 0..len(x). Runtime length + overlap checks
    # gate the vector path; any doubt falls back to the scalar
    # loop unchanged, so bounds traps and aliasing semantics are
    # preserved exactly. f64 reductions are NOT vectorised: FP
    # reassociation is not licensed, order must be preserved.
    # i64 multiply is not vectorised: SSE2 has no packed 64-bit
    # multiply. Unaligned loads/stores throughout: alloc is
    # 16-byte aligned but sub() views may shift by one element.
    def vec_pattern(s,st):
        if not s.opt or s.t.arch!="x86": return None
        if st[3][0]!="int" or st[3][2]!=0: return None
        if st[4][0]!="call" or st[4][2]!="len" or \
           len(st[4][3])!=1 or st[4][3][0][0]!="var": return None
        hi_name=st[4][3][0][2]; ivar=st[2]
        if len(st[5])!=1 or st[5][0][0]!="assign": return None
        _,_,tgt,op,val=st[5][0]
        def slice_et(name):
            ty=s.env.get(name)
            if ty in ("[]i64","[]f64"): return ty[2:]
            return None
        def is_index(e):
            return e[0]=="index" and e[2][0]=="var" and \
                   e[3][0]=="var" and e[3][2]==ivar and \
                   slice_et(e[2][2]) is not None
        def scalar(e,et):
            bits=s.float_literal_bits(e)
            if et=="f64" and bits is not None:
                return ("const",bits)
            if et=="i64" and e[0]=="int":
                return ("const",_wrap64(e[2]))
            if e[0]=="var" and e[2]!=ivar and \
               s.env.get(e[2])==et:
                return ("var",e[2])
            return None
        # i64 sum reduction: s += a[i]  /  s = s + a[i]
        if tgt[0]=="var" and s.env.get(tgt[2])=="i64" and \
           tgt[2]!=ivar:
            src=None
            if op=="+=" and is_index(val) and \
               slice_et(val[2][2])=="i64":
                src=val[2][2]
            elif op=="=" and val[0]=="bin" and val[2]=="+" and \
                 ((val[3][0]=="var" and val[3][2]==tgt[2] and
                   is_index(val[4])) or
                  (val[4][0]=="var" and val[4][2]==tgt[2] and
                   is_index(val[3]))):
                idx=val[4] if val[3][0]=="var" else val[3]
                if slice_et(idx[2][2])=="i64": src=idx[2][2]
            if src and hi_name==src:
                return {"kind":"sum","src":src,"acc":tgt[2],
                        "hi":hi_name,"et":"i64"}
            return None
        # elementwise: a[i] = expr / a[i] op= expr
        if not is_index(tgt): return None
        dst=tgt[2][2]; et=slice_et(dst)
        if op in ("+=","-=","*=","&=","|=","^="):
            if et=="i64" and op=="*=": return None
            if et!="i64" and op in ("&=","|=","^="): return None
            val=("bin",val[1],op[:-1],tgt,val); op="="
        if op!="=": return None
        pat={"kind":"map","dst":dst,"et":et,"hi":hi_name,
             "src":None,"src2":None,"scalar":None,"op":None,
             "swap":False,"prescale":False}
        if is_index(val):
            if slice_et(val[2][2])!=et: return None
            pat["src"]=val[2][2]; return pat
        sc=scalar(val,et)
        if sc is not None:
            pat["scalar"]=sc; return pat
        if val[0]=="bin" and val[2] in ("+","-") and et=="f64" and \
           val[3][0]=="bin" and val[3][2]=="*" and \
           is_index(val[3][3]) and scalar(val[3][4],et) is not None and \
           is_index(val[4]):
            # a[i] = b[i] * c +/- d[i]: mul then add, no FMA
            if slice_et(val[3][3][2][2])!=et or \
               slice_et(val[4][2][2])!=et: return None
            pat["src"]=val[3][3][2][2]; pat["src2"]=val[4][2][2]
            pat["scalar"]=scalar(val[3][4],et); pat["op"]=val[2]
            pat["prescale"]=True
            return pat
        if val[0]=="bin" and val[2] in ("+","-","*","&","|","^"):
            if et=="i64" and val[2]=="*": return None
            if et!="i64" and val[2] in ("&","|","^"): return None
            l,r=val[3],val[4]; pat["op"]=val[2]
            if is_index(l) and is_index(r):
                if slice_et(l[2][2])!=et or \
                   slice_et(r[2][2])!=et: return None
                pat["src"]=l[2][2]; pat["src2"]=r[2][2]
                return pat
            if is_index(l) and scalar(r,et) is not None:
                if slice_et(l[2][2])!=et: return None
                pat["src"]=l[2][2]; pat["scalar"]=scalar(r,et)
                return pat
            if is_index(r) and scalar(l,et) is not None:
                if slice_et(r[2][2])!=et: return None
                pat["src"]=r[2][2]; pat["scalar"]=scalar(l,et)
                pat["swap"]=val[2]=="-"
                return pat
        return None

    def vec_slice(s,name,ptr_reg):
        """ptr_reg = slice ptr; rax = slice len (x86 only)."""
        t=s.t; off=s.lookup_slot(name)
        if isinstance(off,tuple):
            t.e(f"  mov {ptr_reg}, [rip+__g_{off[1]}]")
            t.e(f"  mov rax, [rip+__g_{off[1]}+8]")
        else:
            t.e(f"  mov {ptr_reg}, [rbp{off:+d}]")
            t.e(f"  mov rax, [rbp{off+8:+d}]")

    def vec_scalar_rax(s,sc):
        t=s.t
        if sc[0]=="const":
            t.e(f"  mov rax, {sc[1]}"); return
        off=s.lookup_slot(sc[1])
        if isinstance(off,tuple) and off[0]=="f":
            t.e(f"  movq rax, {off[1]}")
        elif isinstance(off,tuple) and off[0]=="r":
            t.e(f"  mov rax, {off[1]}")
        elif isinstance(off,tuple):
            t.e(f"  mov rax, [rip+__g_{off[1]}]")
        else:
            t.e(f"  mov rax, [rbp{off:+d}]")

    def emit_vec(s,pat,var_off,hi_off,lscalar,lend):
        t=s.t; et=pat["et"]
        if s.avx2:
            t.comment("vectorised loop (AVX2 4-lane if CPU/OS "
                      "support it and n>=16, else SSE2 2-lane); "
                      "runtime length/overlap checks, scalar "
                      "fallback")
        else:
            t.comment("vectorised loop (SSE2 2-lane); runtime "
                      "length/overlap checks, scalar fallback")
        t.e(f"  mov rdx, [rbp{hi_off:+d}]")   # n
        t.e("  cmp rdx, 2"); t.e(f"  jl {lscalar}")
        t.e("  mov rax, 1152921504606846976")
        t.e("  cmp rdx, rax"); t.e(f"  jae {lscalar}")
        slices=[]
        if pat["kind"]=="map": slices.append((pat["dst"],"rsi"))
        if pat["src"]: slices.append((pat["src"],"rdi"))
        if pat.get("src2"): slices.append((pat["src2"],"r8"))
        seen=set()
        for name,reg in slices:
            if name in seen:
                # same slice again: ptr already loaded in its
                # first register; copy if a different reg wants it
                first=[r for n2,r in slices if n2==name][0]
                if reg!=first: t.e(f"  mov {reg}, {first}")
                continue
            seen.add(name)
            s.vec_slice(name,reg)
            if name!=pat["hi"]:
                t.e("  cmp rax, rdx"); t.e(f"  jl {lscalar}")
        if pat["kind"]=="map":
            for name,reg in slices[1:]:
                if name==pat["dst"]: continue
                lok=s.new_label("vecok")
                t.e(f"  cmp {reg}, rsi"); t.e(f"  je {lok}")
                t.e("  lea r9, [rsi+rdx*8]")
                t.e(f"  cmp {reg}, r9"); t.e(f"  jae {lok}")
                t.e(f"  lea r9, [{reg}+rdx*8]")
                t.e("  cmp rsi, r9"); t.e(f"  jae {lok}")
                t.e(f"  jmp {lscalar}"); t.label(lok)
        if pat.get("scalar") is not None:
            s.vec_scalar_rax(pat["scalar"])
            t.e("  mov r9, rax")
            t.e("  movq xmm2, rax")
            t.e("  shufpd xmm2, xmm2, 0")
        # AVX2 4-lane path (bench/VECTORISATION.md): taken only
        # for n>=16 (cpuid cost) after every guard above has
        # passed, and only if runtime dispatch proves CPU+OS
        # ymm support. Dispatch runs before any AVX instruction;
        # cpuid clobbers rax/rbx/rcx/rdx and xgetbv rax/rdx, so
        # rbx (callee-saved) and rdx (n) are pushed/popped around
        # it; slice ptrs rsi/rdi/r8, scalar r9/xmm2 are untouched
        # by both instructions. Remainder cascades AVX 4 -> the
        # SSE2 pair loop below -> scalar tail; vzeroupper on the
        # AVX exit before any legacy SSE/scalar code. No FMA:
        # prescale multiply and add/sub stay separate, exactly
        # as scalar rounding requires.
        lsse=lavxno=lavx=lavxrem=None
        if s.avx2:
            lsse=s.new_label("vecsse"); lavxno=s.new_label("vecavxno")
            lavx=s.new_label("vecavx"); lavxrem=s.new_label("vecavxrem")
        lvec=s.new_label("vec"); lrem=s.new_label("vecrem")
        if s.avx2:
            t.e("  cmp rdx, 16"); t.e(f"  jl {lsse}")
            t.e("  push rbx"); t.e("  push rdx")
            t.e("  xor eax, eax"); t.e("  cpuid")
            t.e("  cmp eax, 7"); t.e(f"  jb {lavxno}")
            t.e("  mov eax, 1"); t.e("  cpuid")
            # ECX OSXSAVE(27) + AVX(28) both required
            t.e("  and ecx, 402653184")
            t.e("  cmp ecx, 402653184"); t.e(f"  jne {lavxno}")
            t.e("  xor ecx, ecx"); t.e("  xgetbv")
            # XCR0 bits 1 (xmm) + 2 (ymm): OS saves ymm state
            t.e("  and eax, 6"); t.e("  cmp eax, 6")
            t.e(f"  jne {lavxno}")
            t.e("  mov eax, 7"); t.e("  xor ecx, ecx"); t.e("  cpuid")
            # EBX AVX2(5)
            t.e("  test ebx, 32"); t.e(f"  jz {lavxno}")
            t.e("  pop rdx"); t.e("  pop rbx")
            if pat.get("scalar") is not None:
                t.e("  vbroadcastsd ymm2, xmm2")
            t.e("  xor rcx, rcx")
            t.e("  mov r10, rdx"); t.e("  and r10, -4")
            if pat["kind"]=="sum": t.e("  vpxor ymm0, ymm0, ymm0")
            t.label(lavx)
            t.e("  cmp rcx, r10"); t.e(f"  jae {lavxrem}")
            if pat["kind"]=="sum":
                t.e("  vmovupd ymm1, [rdi+rcx*8]")
                t.e("  vpaddq ymm0, ymm0, ymm1")
            else:
                if pat["src"]:
                    t.e("  vmovupd ymm0, [rdi+rcx*8]")
                else:
                    t.e("  vmovaps ymm0, ymm2")
                if pat.get("prescale"):
                    t.e("  vmulpd ymm0, ymm0, ymm2")
                if pat["op"]:
                    if pat.get("src2"):
                        t.e("  vmovupd ymm1, [r8+rcx*8]"); rhs="ymm1"
                    else:
                        rhs="ymm2"
                    if et=="f64":
                        m={"+":"vaddpd","-":"vsubpd",
                           "*":"vmulpd"}[pat["op"]]
                    else:
                        m={"+":"vpaddq","-":"vpsubq","&":"vpand",
                           "|":"vpor","^":"vpxor"}[pat["op"]]
                    if pat["swap"]:
                        t.e(f"  {m} ymm1, ymm2, ymm0")
                        t.e("  vmovaps ymm0, ymm1")
                    else:
                        t.e(f"  {m} ymm0, ymm0, {rhs}")
                t.e("  vmovupd [rsi+rcx*8], ymm0")
            t.e("  add rcx, 4"); t.e(f"  jmp {lavx}")
            t.label(lavxrem)
            if pat["kind"]=="sum":
                t.e("  vextracti128 xmm1, ymm0, 1")
                t.e("  vpaddq xmm0, xmm0, xmm1")
            t.e("  vzeroupper")
            t.e("  mov r10, rdx"); t.e("  and r10, -2")
            t.e(f"  jmp {lvec}")
            t.label(lavxno)
            t.e("  pop rdx"); t.e("  pop rbx")
            t.label(lsse)
        t.e("  xor rcx, rcx")
        t.e("  mov r10, rdx"); t.e("  and r10, -2")
        if pat["kind"]=="sum": t.e("  pxor xmm0, xmm0")
        t.label(lvec)
        t.e("  cmp rcx, r10"); t.e(f"  jae {lrem}")
        if pat["kind"]=="sum":
            t.e("  movupd xmm1, [rdi+rcx*8]")
            t.e("  paddq xmm0, xmm1")
        else:
            if pat["src"]:
                t.e("  movupd xmm0, [rdi+rcx*8]")
            else:
                t.e("  movaps xmm0, xmm2")
            if pat.get("prescale"):
                t.e("  mulpd xmm0, xmm2")
            if pat["op"]:
                if pat.get("src2"):
                    t.e("  movupd xmm1, [r8+rcx*8]"); rhs="xmm1"
                else:
                    rhs="xmm2"
                if et=="f64":
                    m={"+":"addpd","-":"subpd","*":"mulpd"}[pat["op"]]
                else:
                    m={"+":"paddq","-":"psubq","&":"pand","|":"por",
                       "^":"pxor"}[pat["op"]]
                if pat["swap"]:
                    t.e("  movaps xmm1, xmm2")
                    t.e(f"  {m} xmm1, xmm0")
                    t.e("  movaps xmm0, xmm1")
                else:
                    t.e(f"  {m} xmm0, {rhs}")
            t.e("  movupd [rsi+rcx*8], xmm0")
        t.e("  add rcx, 2"); t.e(f"  jmp {lvec}")
        t.label(lrem)
        if pat["kind"]=="sum":
            t.e("  movq rax, xmm0")
            t.e("  psrldq xmm0, 8"); t.e("  movq r9, xmm0")
            t.e("  add rax, r9")
            ldone=s.new_label("vecdone")
            t.e("  cmp rcx, rdx"); t.e(f"  jae {ldone}")
            t.e("  add rax, [rdi+rcx*8]")
            t.label(ldone)
            off=s.lookup_slot(pat["acc"])
            if isinstance(off,tuple) and off[0]=="r":
                t.e(f"  add {off[1]}, rax")
            elif isinstance(off,tuple):
                t.e(f"  add [rip+__g_{off[1]}], rax")
            else:
                t.e(f"  add [rbp{off:+d}], rax")
        else:
            ldone=s.new_label("vecdone")
            t.e("  cmp rcx, rdx"); t.e(f"  jae {ldone}")
            if et=="f64":
                if pat["src"]:
                    t.e("  movsd xmm0, [rdi+rcx*8]")
                else:
                    t.e("  movaps xmm0, xmm2")
                if pat.get("prescale"):
                    t.e("  mulsd xmm0, xmm2")
                if pat["op"]:
                    if pat.get("src2"):
                        t.e("  movsd xmm1, [r8+rcx*8]"); rhs="xmm1"
                    else:
                        rhs="xmm2"
                    m={"+":"addsd","-":"subsd","*":"mulsd"}[pat["op"]]
                    if pat["swap"]:
                        t.e("  movaps xmm1, xmm2")
                        t.e(f"  {m} xmm1, xmm0")
                        t.e("  movaps xmm0, xmm1")
                    else:
                        t.e(f"  {m} xmm0, {rhs}")
                t.e("  movsd [rsi+rcx*8], xmm0")
            else:
                if pat["src"]:
                    t.e("  mov rax, [rdi+rcx*8]")
                else:
                    t.e("  mov rax, r9")
                if pat["op"]:
                    if pat.get("src2"):
                        t.e("  mov r11, [r8+rcx*8]"); rhs="r11"
                    else:
                        rhs="r9"
                    m={"+":"add","-":"sub","&":"and","|":"or",
                       "^":"xor"}[pat["op"]]
                    if pat["swap"]:
                        t.e("  mov r11, r9")
                        t.e(f"  {m} r11, rax")
                        t.e("  mov rax, r11")
                    else:
                        t.e(f"  {m} rax, {rhs}")
                t.e("  mov [rsi+rcx*8], rax")
            t.label(ldone)
        if isinstance(var_off,tuple) and var_off[0]=="r":
            t.e(f"  mov {var_off[1]}, rdx")
        else:
            t.e(f"  mov [rbp{var_off:+d}], rdx")
        t.e(f"  jmp {lend}")
        t.label(lscalar)

    def bce_body_invalidates(s,body,slice_name,ivar):
        # The forrange proof 0<=ivar<len(slice) is taken once at
        # loop entry (hi is a snapshot of len(slice)); only the
        # upper bound is rechecked per iteration. Anything in the
        # body that can change what ivar/slice_name mean breaks
        # it: assigning either (Gemini corpus batch 3, 149/150:
        # `i += 5` / `xs = [99]` before xs[i] must trap, not
        # read out of bounds), or shadowing either with a decl, a
        # nested loop variable or a match binding (the proof is
        # keyed by name). A global slice gets no proof at all
        # (checked by the caller): any call in the body could
        # reassign it. Element mutation (xs[i] = ...) and
        # addr(xs) are safe: neither changes the slice's
        # ptr/len or the loop variable. Conservative whole-loop:
        # one hit, no proof anywhere in the body; the bounds
        # check simply stays.
        names={slice_name,ivar}
        def walk(x):
            if isinstance(x,list):
                return any(walk(y) for y in x)
            if not isinstance(x,tuple) or not x: return False
            tag=x[0]
            if tag=="assign" and x[2][0]=="var" and x[2][2] in names:
                return True
            if tag=="decl" and x[2] in names: return True
            if tag in ("forrange","forslice") and x[2] in names:
                return True
            if tag=="match" and any(arm[1] in names for arm in x[3]):
                return True
            return any(walk(y) for y in x[1:]
                       if isinstance(y,(tuple,list)))
        return walk(body)

    def stmt(s,st):
        t=s.t; tag,line=st[0],st[1]
        s.src_comment(line)
        if tag=="decl":
            ty=s.type_of(st[3],s.env)
            if ty=="int": ty="i64"
            off=s.slots[id(st)]
            if ty=="f64" and s.f_store(st[3],off):
                s.scopes[-1][st[2]]=off; s.env[st[2]]=ty
                return
            s.expr(st[3],ty)
            if is_agg(ty,s.types):
                t.push(); s.lea_slot(off); s.copy_mem(s.esize(ty))
            else:
                t.store_local(off)
                if is_fat(ty): t.store_local2(off)
            s.scopes[-1][st[2]]=off; s.env[st[2]]=ty
            return
        if tag=="assign":
            target,op,val=st[2],st[3],st[4]
            if target[0]=="var":
                ty=s.env[target[2]]; off=s.lookup_slot(target[2])
                if op=="=":
                    if ty=="f64" and s.f_store(val,off):
                        return
                    s.expr(val,ty)
                    if is_agg(ty,s.types):
                        t.push(); s.lea_slot(off)
                        s.copy_mem(s.esize(ty))
                    else:
                        t.store_local(off)
                        if is_fat(ty): t.store_local2(off)
                else:
                    def has_call(x):
                        return isinstance(x,tuple) and (
                            x[0]=="call" or
                            any(has_call(y) for y in x[2:] if isinstance(y,tuple)))
                    if s.opt and ty=="f64" and op[0] in "+-*/" and isinstance(off,tuple) \
                       and off[0] in ("f","r"):
                        # Direct FP compound assign: the value
                        # stays in its float register (or, when
                        # float registers ran out / on arm64, in
                        # its GPR as bits) across the operation.
                        # RHS is evaluated first; a call in it
                        # cannot touch this local (address never
                        # taken, register callee-saved or spilled
                        # around the call by Gen.call).
                        bits=s.float_literal_bits(val)
                        if bits is None and s.f_tree_ok(val) \
                           and val[0] in ("bin","un","index",
                                          "field","var"):
                            s.eval_f(val,1)  # xmm0 / fa0
                            if t.arch=="x86":
                                m={"+":"addsd","-":"subsd",
                                   "*":"mulsd","/":"divsd"}[op[0]]
                                if off[0]=="f":
                                    t.e(f"  {m} {off[1]}, xmm0")
                                else:
                                    t.e(f"  movq xmm1, {off[1]}")
                                    t.e(f"  {m} xmm1, xmm0")
                                    t.e(f"  movq {off[1]}, xmm1")
                            else:
                                m={"+":"fadd","-":"fsub",
                                   "*":"fmul","/":"fdiv"}[op[0]]
                                if off[0]=="f":
                                    t.e(f"  {m}.d {off[1]}, "
                                        f"{off[1]}, fa0")
                                else:
                                    t.e(f"  fmv.d.x fa1, {off[1]}")
                                    t.e(f"  {m}.d fa1, fa1, fa0")
                                    t.e(f"  fmv.x.d {off[1]}, fa1")
                        elif t.arch=="x86":
                            m={"+":"addsd","-":"subsd",
                               "*":"mulsd","/":"divsd"}[op[0]]
                            if off[0]=="f" and bits is not None:
                                t.e(f"  {m} {off[1]}, "
                                    f"[rip+.Lf{s.fconst(bits)}]")
                            elif off[0]=="f":
                                s.expr(val,ty)
                                t.e("  movq xmm0, rax")
                                t.e(f"  {m} {off[1]}, xmm0")
                            elif bits is not None:
                                t.e(f"  movsd xmm1, "
                                    f"[rip+.Lf{s.fconst(bits)}]")
                                t.e(f"  movq xmm0, {off[1]}")
                                t.e(f"  {m} xmm0, xmm1")
                                t.e(f"  movq {off[1]}, xmm0")
                            else:
                                s.expr(val,ty)
                                t.e("  movq xmm0, rax")
                                t.e(f"  movq xmm1, {off[1]}")
                                t.e(f"  {m} xmm1, xmm0")
                                t.e(f"  movq {off[1]}, xmm1")
                        elif t.arch=="riscv":
                            m={"+":"fadd","-":"fsub",
                               "*":"fmul","/":"fdiv"}[op[0]]
                            if bits is not None:
                                t.e(f"  la t0, .Lf{s.fconst(bits)}")
                                t.e("  fld fa0, 0(t0)")
                            else:
                                s.expr(val,ty)
                                t.e("  fmv.d.x fa0, a0")
                            if off[0]=="f":
                                t.e(f"  {m}.d {off[1]}, {off[1]}, fa0")
                            else:
                                t.e(f"  fmv.d.x fa1, {off[1]}")
                                t.e(f"  {m}.d fa1, fa1, fa0")
                                t.e(f"  fmv.x.d {off[1]}, fa1")
                        else:  # arm64: f64 in a GPR as bits
                            s.expr(val,ty)
                            m={"+":"fadd","-":"fsub",
                               "*":"fmul","/":"fdiv"}[op[0]]
                            t.e("  fmov d0, x0")
                            t.e(f"  fmov d1, {off[1]}")
                            t.e(f"  {m} d1, d1, d0")
                            t.e(f"  fmov {off[1]}, d1")
                    elif s.opt and ty!="f64" and op not in ("/=","%=") and isinstance(off,tuple) and off[0]=="r" and not has_call(val):
                        s.expr(val,ty)
                        if t.arch=="riscv":
                            m={"+":"add","-":"sub","*":"mul","&":"and",
                               "|":"or","^":"xor","<<":"sll",
                               ">>":"sra"}[op[:-1]]
                            t.e(f"  {m} {off[1]}, {off[1]}, a0")
                            if ty=="u8": t.e(f"  andi {off[1]}, {off[1]}, 255")
                            elif ty=="i32": t.e(f"  sext.w {off[1]}, {off[1]}")
                        elif t.arch=="arm64":
                            m={"+":"add","-":"sub","*":"mul","&":"and",
                               "|":"orr","^":"eor","<<":"lsl",
                               ">>":"asr"}[op[:-1]]
                            t.e(f"  {m} {off[1]}, {off[1]}, x0")
                            if ty=="u8": t.e(f"  and {off[1]}, {off[1]}, #255")
                            elif ty=="i32": t.e(f"  sxtw {off[1]}, w{off[1][1:]}")
                        elif op in ("<<=",">>="):
                            t.e("  mov rcx, rax")
                            t.e(f"  {'shl' if op=='<<=' else 'sar'} {off[1]}, cl")
                        else:
                            m={"+":"add","-":"sub","*":"imul","&":"and",
                               "|":"or","^":"xor"}[op[:-1]]
                            t.e(f"  {m} {off[1]}, rax")
                            if ty=="u8": t.e(f"  and {off[1]}, 255")
                            elif ty=="i32":
                                low={"rbx":"ebx","r12":"r12d","r13":"r13d",
                                     "r14":"r14d","r15":"r15d"}[off[1]]
                                t.e(f"  mov eax, {low}")
                                t.e(f"  movsxd {off[1]}, eax")
                    else:
                        t.load_local(off); t.push()
                        s.expr(val,ty); s.binop(op[:-1],ty)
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
                    if is_fat(pt): t.push2()
                regs=[pt for pn,pt in f[3] for _ in ([1,2] if is_fat(pt) else [1])]
                for i in range(len(regs)-1,-1,-1):
                    t.pop(t.argregs[i])
                s.teardown(s._frame)
                t.jmp(s.fn_label(e[2]))
                return
            if e is not None:
                s.expr(e,s.cur_ret())
                rt=s.cur_ret()
                if is_agg(rt,s.types):
                    if s.esize(rt)<=16:
                        s.load_agg_pair(rt)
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
            pat=s.vec_pattern(st)
            if pat is not None:
                s.emit_vec(pat,var_off,hi_off,
                           s.new_label("vecscalar"),lend)
            t.label(ltop)
            if s.opt and isinstance(var_off,tuple) and var_off[0]=="r":
                if t.arch=="riscv":
                    t.ld_off("t0",hi_off)
                    t.branch_far(f"blt {var_off[1]}, t0",lend)
                elif t.arch=="arm64":
                    t._load_slot(hi_off,"x16")
                    t.e(f"  cmp {var_off[1]}, x16")
                    t.e(f"  b.ge {lend}")
                else:
                    t.e(f"  cmp {var_off[1]}, [rbp{hi_off:+d}]")
                    t.e(f"  jge {lend}")
            else:
                t.load_local(var_off); t.push(); t.load_local(hi_off)
                s.binop("<","i64"); t.jmp_false(lend)
            s.scopes.append({st[2]:var_off}); saved=dict(s.env); s.env[st[2]]="i64"
            proven=False
            if s.opt and st[3][0]=="int" and st[3][2]==0 and \
               st[4][0]=="call" and st[4][2]=="len" and st[4][3][0][0]=="var" and \
               any(st[4][3][0][2] in sc for sc in s.scopes) and \
               not s.bce_body_invalidates(st[5],st[4][3][0][2],st[2]):
                s.proven.append((st[4][3][0][2],st[2])); proven=True
                t.comment(f"bounds check for {st[4][3][0][2]}[{st[2]}] proven, omitted")
            s.loops.append((lend,lcont))
            for x in st[5]: s.stmt(x)
            s.loops.pop(); s.scopes.pop(); s.env=saved
            if proven: s.proven.pop()
            t.label(lcont)
            if s.opt and isinstance(var_off,tuple) and var_off[0]=="r":
                if t.arch=="riscv": t.e(f"  addi {var_off[1]}, {var_off[1]}, 1")
                elif t.arch=="arm64": t.e(f"  add {var_off[1]}, {var_off[1]}, #1")
                else: t.e(f"  add {var_off[1]}, 1")
            else:
                t.load_local(var_off)
                if t.arch=="riscv": t.e("  addi a0, a0, 1")
                elif t.arch=="arm64": t.e("  add x0, x0, #1")
                else: t.e("  add rax, 1")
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
            if isinstance(idx_off,tuple) and idx_off[0]=="r":
                # index in a callee-saved register: compare directly
                if t.arch=="riscv":
                    t.ld_off("t0",len_off)
                    t.branch_far(f"blt {idx_off[1]}, t0",lend)
                elif t.arch=="arm64":
                    t._load_slot(len_off,"x2")
                    t.e(f"  cmp {idx_off[1]}, x2"); t.e(f"  b.ge {lend}")
                else:
                    t.e(f"  cmp {idx_off[1]}, [rbp{len_off:+d}]")
                    t.e(f"  jge {lend}")
            else:
                t.load_local(idx_off); t.push(); t.load_local(len_off)
                s.binop("<","i64"); t.jmp_false(lend)
            s.load_elem(ptr_off,idx_off,et)
            if is_agg(et,s.types):
                t.push(); s.lea_slot(elem_off)
                s.copy_mem(s.esize(et))
            elif is_fat(et):
                t.store_local(elem_off); t.store_local2(elem_off)
            else:
                t.store_local(elem_off)
            s.scopes.append({st[2]:elem_off}); saved=dict(s.env); s.env[st[2]]=et
            s.loops.append((lend,lcont))
            for x in st[4]: s.stmt(x)
            s.loops.pop(); s.scopes.pop(); s.env=saved
            t.label(lcont)
            if isinstance(idx_off,tuple) and idx_off[0]=="r":
                if t.arch=="riscv": t.e(f"  addi {idx_off[1]}, {idx_off[1]}, 1")
                elif t.arch=="arm64": t.e(f"  add {idx_off[1]}, {idx_off[1]}, #1")
                else: t.e(f"  add {idx_off[1]}, 1")
            else:
                t.load_local(idx_off)
                if t.arch=="riscv": t.e("  addi a0, a0, 1")
                elif t.arch=="arm64": t.e("  add x0, x0, #1")
                else: t.e("  add rax, 1")
                t.store_local(idx_off)
            t.jmp(ltop); t.label(lend); return
        if tag=="break": t.jmp(s.loops[-1][0]); return
        if tag=="continue": t.jmp(s.loops[-1][1]); return
        raise Err(f"internal: bad stmt {tag}",line)

    def cur_ret(s):
        # return type of function being generated (set in gen_fn via env)
        return getattr(s,"_ret","i64")

    def load_elem(s,ptr_off,idx_off,et):
        """primary = base[idx] (agg: ptr to element)"""
        t=s.t; size=s.esize(et)
        if t.arch=="riscv":
            t.ld_off("t0",ptr_off)
            if isinstance(idx_off,tuple) and idx_off[0]=="r":
                t.e(f"  mv t1, {idx_off[1]}")
            else: t.ld_off("t1",idx_off)
            if size==8: t.e("  slli t1, t1, 3")
            elif size==4: t.e("  slli t1, t1, 2")
            elif size!=1:
                t.e(f"  li t2, {size}"); t.e("  mul t1, t1, t2")
            t.e("  add a0, t0, t1")
        elif t.arch=="arm64":
            t._load_slot(ptr_off,"x2")
            if isinstance(idx_off,tuple) and idx_off[0]=="r":
                t.e(f"  mov x0, {idx_off[1]}")
            else: t._load_slot(idx_off,"x0")
            if size==8: t.e("  lsl x0, x0, #3")
            elif size==4: t.e("  lsl x0, x0, #2")
            elif size!=1:
                t.const_reg("x3",size); t.e("  mul x0, x0, x3")
            t.e("  add x0, x2, x0")
        else:
            t.e(f"  mov rcx, [rbp{ptr_off:+d}]")
            if isinstance(idx_off,tuple) and idx_off[0]=="r":
                t.e(f"  mov rax, {idx_off[1]}")
            else: t.e(f"  mov rax, [rbp{idx_off:+d}]")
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
        if t.arch=="riscv":
            t.pop("t2"); t.pop("t0")         # t2=len t0=ptr, a0=idx
            if not skip_check: t.branch_far("bltu a0, t2","__trap_bounds")
            if s.esize(et)==8: t.e("  slli a0, a0, 3")
            elif s.esize(et)==4: t.e("  slli a0, a0, 2")
            elif s.esize(et)!=1:
                t.e(f"  li t1, {s.esize(et)}")
                t.e("  mul a0, a0, t1")
            t.e("  add a0, t0, a0")
        elif t.arch=="arm64":
            t.pop("x2"); t.pop("x3")         # x2=len x3=ptr, x0=idx
            if not skip_check:
                t.e("  cmp x0, x2"); t.e("  b.hs __trap_bounds")
            if s.esize(et)==8: t.e("  lsl x0, x0, #3")
            elif s.esize(et)==4: t.e("  lsl x0, x0, #2")
            elif s.esize(et)!=1:
                t.const_reg("x4",s.esize(et)); t.e("  mul x0, x0, x4")
            t.e("  add x0, x3, x0")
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
        if op=="=" and (is_agg(et,s.types) or is_fat(et)):
            s.store_at(et); return
        if op!="=":
            t.push()                 # value
            # load old: addr is below value
            if t.arch=="riscv":
                t.e("  ld t0, 16(sp)")
                t.e({8:"  ld a0, 0(t0)",4:"  lw a0, 0(t0)",1:"  lbu a0, 0(t0)"}[s.esize(et)])
            elif t.arch=="arm64":
                t.e("  ldr x2, [sp, #16]")
                t.e({8:"  ldr x0, [x2]",4:"  ldrsw x0, [x2]",
                     1:"  ldrb w0, [x2]"}[s.esize(et)])
            else:
                t.e("  mov rcx, [rsp+8]")
                if s.esize(et)==8: t.e("  mov rax, [rcx]")
                elif s.esize(et)==4: t.e("  movsxd rax, dword ptr [rcx]")
                else: t.e("  movzx rax, byte ptr [rcx]")
            t.push()                 # old
            # stack: addr, value, old -> want old op value:
            # pop old to primary is already there; rearrange via regs
            if t.arch=="riscv":
                t.pop("a0"); t.pop("t1")     # a0=old? see below
            elif t.arch=="arm64":
                t.pop("x0"); t.pop("x2")
            else:
                t.pop("rax"); t.pop("rcx")
            # primary=old, secondary-reg=value is NOT set up; do it manually:
            s.binop_regs(op[:-1],et)
        # store primary to address on stack top
        if t.arch=="riscv":
            t.pop("t0")
            t.e({8:"  sd a0, 0(t0)",4:"  sw a0, 0(t0)",1:"  sb a0, 0(t0)"}[s.esize(et)])
        elif t.arch=="arm64":
            t.pop("x2")
            t.e({8:"  str x0, [x2]",4:"  str w0, [x2]",
                 1:"  strb w0, [x2]"}[s.esize(et)])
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
            if t.arch=="riscv": t.addi_big("a0","a0",off)
            elif t.arch=="arm64":
                if off<=4095: t.e(f"  add x0, x0, #{off}")
                else:
                    t.const_reg("x16",off); t.e("  add x0, x0, x16")
            else: t.e(f"  add rax, {off}")
        return dict(s.types[bt]["members"])[name]

    def field_store(s,target,op,val):
        t=s.t
        ft=s.field_addr(target); t.push()   # field addr
        if op=="=":
            s.expr(val,ft); s.store_at(ft); return
        # compound scalar: load old, op, store
        if t.arch=="riscv": t.e("  ld a0, 0(sp)")
        elif t.arch=="arm64": t.e("  ldr x0, [sp]")
        else: t.e("  mov rax, [rsp]")
        s.load_at(ft); t.push()
        s.expr(val,ft); s.binop(op[:-1],ft)
        # stack: addr, old(popped by binop) -> addr on top? binop
        # popped old; addr is now top of stack
        s.store_at(ft)

    def gen_match(s,e):
        t=s.t; line,scrut,arms=e[1],e[2],e[3]
        st=s.type_of(scrut,s.env)
        result_ty=s.type_of(e,s.env)
        info=s.types[st]; variants=dict(info["members"])
        s.expr(scrut)                # enum ptr
        tmp=s.temp_slots[id(e)]; t.store_local(tmp)
        lend=s.new_label("matchend")
        for arm in arms:
            variant,binding,body,is_block=arm
            lnext=s.new_label("matchnext")
            if variant is not None:
                t.load_local(tmp)
                if t.arch=="riscv":
                    t.e("  ld a0, 0(a0)")
                    t.e(f"  li t1, {info['tags'][variant]}")
                    t.branch_far("beq a0, t1",lnext)
                elif t.arch=="arm64":
                    t.e("  ldr x0, [x0]")
                    t.e(f"  cmp x0, #{info['tags'][variant]}")
                    t.e(f"  b.ne {lnext}")
                else:
                    t.e("  mov rax, [rax]")
                    t.e(f"  cmp rax, {info['tags'][variant]}")
                    t.e(f"  jne {lnext}")
            s.scopes.append({}); saved=dict(s.env)
            if binding is not None:
                pty=variants[variant]; off=s.arm_slots[id(arm)]
                t.load_local(tmp)
                if t.arch=="riscv": t.e("  addi a0, a0, 8")
                elif t.arch=="arm64": t.e("  add x0, x0, #8")
                else: t.e("  add rax, 8")
                s.load_at(pty)
                if is_agg(pty,s.types):
                    t.push(); s.lea_slot(off)
                    s.copy_mem(s.esize(pty))
                elif is_fat(pty):
                    t.store_local(off); t.store_local2(off)
                else:
                    t.store_local(off)
                s.scopes[-1][binding]=off; s.env[binding]=pty
            if is_block:
                s.block(body)
            else:
                # int literal arm adapting to an f64 match needs
                # the want, or its bits land as a denormal
                s.expr(body,"f64" if result_ty=="f64" else None)
            s.scopes.pop(); s.env=saved
            t.jmp(lend); t.label(lnext)
        t.label(lend)

    def binop_regs(s,op,ty):
        """primary = primary op (t1 / rcx). Used by compound index assign."""
        t=s.t
        if t.arch=="riscv":
            # a0=old, t1=value
            t.e("  mv t2, a0"); t.e("  mv a0, t1"); t.e("  mv t1, t2")
            s.binop(op,ty,left_in_t1=True)
        elif t.arch=="arm64":
            # x0=old, x2=value
            t.e("  mov x3, x0"); t.e("  mov x0, x2"); t.e("  mov x2, x3")
            s.binop(op,ty,left_in_t1=True)
        else:
            # rax=old, rcx=value
            t.e("  xchg rax, rcx")
            s.binop(op,ty,left_in_t1=True)

    def wrap(s,ty):
        t=s.t
        if ty=="u8":
            if t.arch=="riscv": t.e("  andi a0, a0, 255")
            elif t.arch=="arm64": t.e("  and x0, x0, #255")
            else: t.e("  and rax, 255")
        elif ty=="i32":
            if t.arch=="riscv": t.e("  sext.w a0, a0")
            elif t.arch=="arm64": t.e("  sxtw x0, w0")
            else: t.e("  movsxd rax, eax")

    def binop(s,op,ty,left_in_t1=False):
        """primary = left op primary. Left is popped (or in t1/rcx)."""
        t=s.t
        if ty=="f64":
            # bits in integer regs -> hardware FP -> bits back.
            # IEEE-754 double, round-to-nearest, no traps: x/0.0
            # is inf/nan, never a trap (unlike integer division).
            if t.arch=="riscv":
                if not left_in_t1: t.pop("t1")
                t.e("  fmv.d.x fa1, t1"); t.e("  fmv.d.x fa0, a0")
                if op in ("+","-","*","/"):
                    m={"+":"fadd","-":"fsub","*":"fmul","/":"fdiv"}[op]
                    t.e(f"  {m}.d fa0, fa1, fa0")
                    t.e("  fmv.x.d a0, fa0")
                else:
                    m={"==":"feq","<":"flt","<=":"fle"} 
                    if op in m:
                        t.e(f"  {m[op]}.d a0, fa1, fa0")
                    elif op=="!=":
                        t.e("  feq.d a0, fa1, fa0")
                        t.e("  xori a0, a0, 1")
                    elif op==">":
                        t.e("  flt.d a0, fa0, fa1")
                    else:  # >=
                        t.e("  fle.d a0, fa0, fa1")
            elif t.arch=="arm64":
                if not left_in_t1: t.pop("x2")
                t.e("  fmov d1, x2"); t.e("  fmov d0, x0")
                if op in ("+","-","*","/"):
                    m={"+":"fadd","-":"fsub","*":"fmul","/":"fdiv"}[op]
                    t.e(f"  {m} d0, d1, d0")
                    t.e("  fmov x0, d0")
                else:
                    t.e("  fcmp d1, d0")
                    cc={"==":"eq","!=":"ne","<":"mi","<=":"ls",
                        ">":"gt",">=":"ge"}[op]
                    t.e(f"  cset x0, {cc}")
            else:
                if not left_in_t1: t.pop("rcx")
                t.e("  movq xmm1, rcx"); t.e("  movq xmm0, rax")
                if op in ("+","-","*","/"):
                    m={"+":"addsd","-":"subsd","*":"mulsd",
                       "/":"divsd"}[op]
                    t.e(f"  {m} xmm1, xmm0")
                    t.e("  movq rax, xmm1")
                else:
                    # ucomisd sets CF/PF/ZF like unsigned compare;
                    # unordered (nan) sets all three, so <,<=,==
                    # come out false and != true, as IEEE wants.
                    # > and >= swap operands to reuse that.
                    if op in (">",">="):
                        # left>right <=> right<left (setb);
                        # left>=right <=> right<=left (setbe);
                        # nan sets CF so both come out false
                        t.e("  ucomisd xmm0, xmm1")
                        cc="setb" if op==">" else "setbe"
                    else:
                        t.e("  ucomisd xmm1, xmm0")
                        cc={"==":"sete","!=":"setne","<":"setb",
                            "<=":"setbe"}[op]
                        if op=="==":
                            # sete alone is true for nan (ZF=1);
                            # require PF=0 too
                            t.e("  sete al"); t.e("  setnp ah")
                            t.e("  and al, ah")
                            t.e("  movzx rax, al"); return
                        if op=="!=":
                            t.e("  setne al"); t.e("  setp ah")
                            t.e("  or al, ah")
                            t.e("  movzx rax, al"); return
                    t.e(f"  {cc} al"); t.e("  movzx rax, al")
            return
        if t.arch=="riscv":
            if not left_in_t1: t.pop("t1")
            if op in ("/","%"):
                t.branch_far("bnez a0","__trap_div0")
            m={"+":"add","-":"sub","*":"mul","/":"div","%":"rem",
               "<":"slt",">":"sgt","&":"and","|":"or","^":"xor",
               "<<":"sll",">>":"sra"}  # sra: arithmetic; count & 63 by hw
            if op in m: t.e(f"  {m[op]} a0, t1, a0")
            elif op=="==": t.e("  xor a0, t1, a0"); t.e("  seqz a0, a0")
            elif op=="!=": t.e("  xor a0, t1, a0"); t.e("  snez a0, a0")
            elif op=="<=": t.e("  slt a0, a0, t1"); t.e("  xori a0, a0, 1")
            elif op==">=": t.e("  slt a0, t1, a0"); t.e("  xori a0, a0, 1")
            else: raise Err(f"internal binop {op}")
        elif t.arch=="arm64":
            if not left_in_t1: t.pop("x2")    # x2=left, x0=right
            if op in ("/","%"):
                t.e("  cbz x0, __trap_div0")
                # sdiv wraps on i64-min / -1, as Tok defines
                if op=="/": t.e("  sdiv x0, x2, x0")
                else:
                    t.e("  sdiv x3, x2, x0")
                    t.e("  msub x0, x3, x0, x2")
            elif op in ("+","-","*","&","|","^","<<",">>"):
                m={"+":"add","-":"sub","*":"mul","&":"and","|":"orr",
                   "^":"eor","<<":"lsl",">>":"asr"}[op]
                t.e(f"  {m} x0, x2, x0")  # asr arithmetic; count mod 64
            else:
                t.e("  cmp x2, x0")
                cc={"==":"eq","!=":"ne","<":"lt","<=":"le",
                    ">":"gt",">=":"ge"}[op]
                t.e(f"  cset x0, {cc}")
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
            elif op in ("<<",">>"):
                # rax=count, rcx=left -> rax=left, rcx=count (cl);
                # hw masks count to 6 bits; sar is arithmetic
                t.e("  xchg rax, rcx")
                t.e("  shl rax, cl" if op=="<<" else "  sar rax, cl")
            elif op in ("+","-","*","&","|","^"):
                # rax = rcx op rax
                t.e("  xchg rax, rcx")
                t.e({"+" :"  add rax, rcx","-":"  sub rax, rcx",
                     "*":"  imul rax, rcx","&":"  and rax, rcx",
                     "|":"  or rax, rcx","^":"  xor rax, rcx"}[op])
            else:
                t.e("  cmp rcx, rax")
                cc={"==":"sete","!=":"setne","<":"setl","<=":"setle",
                    ">":"setg",">=":"setge"}[op]
                t.e(f"  {cc} al"); t.e("  movzx rax, al")
        if op in ("+","-","*","/","%"): s.wrap(ty)


    def slice_eq(s,e,op,ty):
        """a == b / a != b on scalar-element slices: lengths
        first, then elementwise, stopping at the first
        mismatch. f64 elements use IEEE equality, so a slice
        containing NaN is unequal to everything (itself
        included) and -0.0 equals 0.0. Both operands are
        evaluated left to right before any comparison."""
        t=s.t; et=elem(ty); es=s.esize(et)
        eqv=1 if op=="==" else 0
        s.expr(e[3],ty); t.push(); t.push2()
        s.expr(e[4],ty)
        lloop=s.new_label("seq"); lne=s.new_label("seqne")
        lend=s.new_label("seqend")
        if t.arch=="x86":
            # rax/rdx = right ptr/len; pop left len, ptr
            t.pop("rcx"); t.pop("rsi")
            t.e("  mov rdi, rax")
            t.e("  cmp rdx, rcx"); t.e(f"  jne {lne}")
            t.e("  xor r8, r8")
            t.label(lloop)
            t.e("  cmp r8, rdx"); t.e(f"  jae {lend}")
            if et=="f64":
                t.e("  movsd xmm0, [rsi+r8*8]")
                t.e("  ucomisd xmm0, [rdi+r8*8]")
                t.e(f"  jp {lne}"); t.e(f"  jne {lne}")
            elif es==8:
                t.e("  mov rax, [rsi+r8*8]")
                t.e("  cmp rax, [rdi+r8*8]"); t.e(f"  jne {lne}")
            elif es==4:
                t.e("  mov eax, [rsi+r8*4]")
                t.e("  cmp eax, [rdi+r8*4]"); t.e(f"  jne {lne}")
            else:
                t.e("  movzx eax, byte ptr [rsi+r8]")
                t.e("  cmp al, byte ptr [rdi+r8]")
                t.e(f"  jne {lne}")
            t.e("  inc r8"); t.e(f"  jmp {lloop}")
            t.label(lne); t.e(f"  mov rax, {1-eqv}")
            t.e(f"  jmp {lend}x")
            t.label(lend); t.e(f"  mov rax, {eqv}")
            t.label(lend+"x")
        elif t.arch=="arm64":
            # x0/x1 = right ptr/len; pop left len, ptr
            t.pop("x3"); t.pop("x2")
            t.e("  cmp x1, x3"); t.e(f"  b.ne {lne}")
            t.e("  mov x4, #0")
            t.label(lloop)
            t.e("  cmp x4, x1"); t.e(f"  b.hs {lend}")
            sh={8:3,4:2,1:0}[es]
            ls=f", lsl #{sh}" if sh else ""
            if et=="f64":
                t.e(f"  ldr d0, [x2, x4{ls}]")
                t.e(f"  ldr d1, [x0, x4{ls}]")
                t.e("  fcmp d0, d1")
            elif es==8:
                t.e(f"  ldr x5, [x2, x4{ls}]")
                t.e(f"  ldr x6, [x0, x4{ls}]")
                t.e("  cmp x5, x6")
            elif es==4:
                t.e(f"  ldr w5, [x2, x4{ls}]")
                t.e(f"  ldr w6, [x0, x4{ls}]")
                t.e("  cmp w5, w6")
            else:
                t.e("  ldrb w5, [x2, x4]")
                t.e("  ldrb w6, [x0, x4]")
                t.e("  cmp w5, w6")
            t.e(f"  b.ne {lne}")
            t.e("  add x4, x4, #1"); t.e(f"  b {lloop}")
            t.label(lne); t.const_reg("x0",1-eqv)
            t.e(f"  b {lend}x")
            t.label(lend); t.const_reg("x0",eqv)
            t.label(lend+"x")
        else:  # riscv
            # a0/a1 = right ptr/len; pop left len, ptr.
            # Direct branches: every target is a few insns away.
            t.pop("t2"); t.pop("t0")
            t.e("  mv t1, a0")
            t.e(f"  bne a1, t2, {lne}")
            t.e("  li t3, 0")
            t.label(lloop)
            t.e(f"  bgeu t3, a1, {lend}")
            if es==8: t.e("  slli t4, t3, 3")
            elif es==4: t.e("  slli t4, t3, 2")
            else: t.e("  mv t4, t3")
            t.e("  add t5, t0, t4"); t.e("  add t6, t1, t4")
            if et=="f64":
                t.e("  fld fa0, 0(t5)"); t.e("  fld fa1, 0(t6)")
                t.e("  feq.d t5, fa0, fa1")
                t.e(f"  beqz t5, {lne}")
            else:
                ld={8:"ld",4:"lw",1:"lbu"}[es]
                t.e(f"  {ld} t5, 0(t5)"); t.e(f"  {ld} t6, 0(t6)")
                t.e(f"  bne t5, t6, {lne}")
            t.e("  addi t3, t3, 1"); t.jmp(lloop)
            t.label(lne); t.e(f"  li a0, {1-eqv}")
            t.jmp(lend+"x")
            t.label(lend); t.e(f"  li a0, {eqv}")
            t.label(lend+"x")

    def load_code_ptr(s,label):
        """primary = address of label (fn value code word)"""
        t=s.t
        if t.arch=="riscv": t.e(f"  la a0, {label}")
        elif t.arch=="arm64":
            t.e(f"  adrp x0, {label}@PAGE")
            t.e(f"  add x0, x0, {label}@PAGEOFF")
        else: t.e(f"  lea rax, [rip+{label}]")
    def const_secondary(s,v):
        t=s.t
        if t.arch=="riscv": t.e(f"  li a1, {v}")
        elif t.arch=="arm64": t.const_reg("x1",v)
        else: t.e(f"  mov rdx, {v}")
    def gen_closure(s,e):
        info=s.closures[e[2]]; t=s.t
        if not info["captures"]:
            s.load_code_ptr(info["synth"]); s.const_secondary(0)
            return
        tmp=s.temp_slots[id(e)]
        t.const(s.types[info["env"]]["size"]); s.call("__alloc")
        t.store_local(tmp)
        offsets=s.types[info["env"]]["offsets"]
        for cn,ct in info["captures"]:
            s.expr(("var",e[1],cn),ct); t.push()
            if is_fat(ct): t.push2()
            t.load_local(tmp)
            fo=offsets[cn]
            if fo:
                if t.arch=="riscv": t.addi_big("a0","a0",fo)
                elif t.arch=="arm64":
                    if fo<=4095: t.e(f"  add x0, x0, #{fo}")
                    else:
                        t.const_reg("x16",fo)
                        t.e("  add x0, x0, x16")
                else: t.e(f"  add rax, {fo}")
            s.rotate_store(ct)
        t.load_local(tmp)                 # env ptr in primary
        if t.arch=="riscv": t.e("  mv a1, a0")
        elif t.arch=="arm64": t.e("  mov x1, x0")
        else: t.e("  mov rdx, rax")
        s.load_code_ptr(info["synth"])
    def gen_indirect(s,callee,sig,args,node):
        """Call a fn value: callee evaluates to (code, env);
        hidden env is the first argument register (after the
        sret pointer for a >16-byte aggregate return)."""
        t=s.t; pts,ret,io=fn_sig(sig)
        sret_tmp=None
        if is_agg(ret,s.types) and s.esize(ret)>16:
            t.const(s.esize(ret)); s.call("__alloc")
            sret_tmp=s.temp_slots[id(node)]; t.store_local(sret_tmp)
            t.push()                      # sret (bottom)
        s.expr(callee)                    # code, env
        t.push(); t.push2()               # code, then env
        nregs=1                           # env
        if sret_tmp is not None: nregs+=1
        for a,pt in zip(args,pts):
            s.expr(a,pt)
            if is_agg(pt,s.types):
                if s.esize(pt)<=16:
                    s.load_agg_pair(pt)
                    t.push(); t.push2(); nregs+=2
                else:
                    t.push()
                    t.const(s.esize(pt)); s.call("__alloc")
                    s.copy_mem(s.esize(pt))
                    t.push(); nregs+=1
            else:
                t.push(); nregs+=1
                if is_fat(pt): t.push2(); nregs+=1
        # pop arg words + env into arg regs, then code into a
        # scratch register, then sret into argreg 0
        env_reg=1 if sret_tmp is not None else 0
        for i in range(nregs-1,env_reg-1,-1):
            t.pop(t.argregs[i])
        scratch={"riscv":"t0","arm64":"x16","x86":"r10"}[t.arch]
        t.pop(scratch)
        if sret_tmp is not None:
            t.pop(t.argregs[0])
        s.spill_fregs()
        if t.arch=="riscv": t.e("  jalr ra, 0(t0)")
        elif t.arch=="arm64": t.e("  blr x16")
        else: t.e("  call r10")
        s.reload_fregs()
        if is_agg(ret,s.types):
            if s.esize(ret)<=16:
                t.push(); t.push2()
                t.const(16); s.call("__alloc")
                if t.arch=="riscv":
                    t.e("  ld t1, 16(sp)"); t.e("  sd t1, 0(a0)")
                    t.e("  ld t1, 0(sp)"); t.e("  sd t1, 8(a0)")
                    t.e("  addi sp, sp, 32")
                elif t.arch=="arm64":
                    t.e("  ldr x2, [sp, #16]"); t.e("  str x2, [x0]")
                    t.e("  ldr x2, [sp]"); t.e("  str x2, [x0, #8]")
                    t.e("  add sp, sp, #32")
                else:
                    t.e("  mov rcx, [rsp+8]"); t.e("  mov [rax], rcx")
                    t.e("  mov rcx, [rsp]"); t.e("  mov [rax+8], rcx")
                    t.e("  add rsp, 16")
            else:
                t.load_local(sret_tmp)

    def expr(s,e,want=None):
        t=s.t; tag,line=e[0],e[1]
        if tag=="int":
            if want=="f64":
                t.const(struct.unpack("<q",struct.pack("<d",float(e[2])))[0])
            else:
                t.const(e[2])
            return
        if tag=="float":
            # f64 value travels as its bits in the primary register
            t.const(struct.unpack("<q",struct.pack("<d",e[2]))[0])
            return
        if tag=="char": t.const(e[2]); return
        if tag=="bool": t.const(1 if e[2] else 0); return
        if tag=="str":
            if e[2] not in s.strings: s.strings.append(e[2])
            i=s.strings.index(e[2])
            if t.arch=="riscv":
                t.e(f"  la a0, .Lstr{i}"); t.e(f"  li a1, {len(_enc(e[2]))}")
            elif t.arch=="arm64":
                t.e(f"  adrp x0, .Lstr{i}@PAGE")
                t.e(f"  add x0, x0, .Lstr{i}@PAGEOFF")
                t.const_reg("x1",len(_enc(e[2])))
            else:
                t.e(f"  lea rax, [rip+.Lstr{i}]")
                t.e(f"  mov rdx, {len(_enc(e[2]))}")
            return
        if tag=="var":
            if e[2] not in s.env and e[2] in s.wrappers:
                # top-level fn as a value: (wrapper thunk, 0)
                s.load_code_ptr(s.wrappers[e[2]])
                s.const_secondary(0)
                return
            off=s.lookup_slot(e[2]); ty=s.env[e[2]]
            if is_agg(ty,s.types):
                s.lea_slot(off); return
            t.load_local(off)
            if is_fat(ty): t.load_local2(off)
            return
        if tag=="closure":
            s.gen_closure(e); return
        if tag=="icall":
            s.gen_indirect(e[2],s.type_of(e[2],s.env),e[3],e)
            return
        if tag=="field":
            if e[2][0]=="var" and e[2][2] in s.types:
                # enum variant without payload
                info=s.types[e[2][2]]
                t.const(info["size"]); s.call("__alloc")
                if t.arch=="riscv":
                    t.e(f"  li t1, {info['tags'][e[3]]}")
                    t.e("  sd t1, 0(a0)")
                elif t.arch=="arm64":
                    t.const_reg("x2",info['tags'][e[3]])
                    t.e("  str x2, [x0]")
                else:
                    t.e(f"  mov qword ptr [rax], {info['tags'][e[3]]}")
                return
            ft=s.field_addr(e); s.load_at(ft); return
        if tag=="dotcall":
            if not (e[2][0]=="var" and e[2][2] in s.types and
                    e[2][2] not in s.env):
                callee=("field",line,e[2],e[3])
                s.gen_indirect(callee,s.type_of(callee,s.env),
                               e[4],e)
                return
            info=s.types[e[2][2]]; variant=e[3]
            pty=dict(info["members"])[variant]
            t.const(info["size"]); s.call("__alloc")
            tmp=s.temp_slots[id(e)]; t.store_local(tmp)
            if t.arch=="riscv":
                t.e(f"  li t1, {info['tags'][variant]}")
                t.e("  sd t1, 0(a0)")
            elif t.arch=="arm64":
                t.const_reg("x2",info['tags'][variant])
                t.e("  str x2, [x0]")
            else:
                t.e(f"  mov qword ptr [rax], {info['tags'][variant]}")
            s.expr(e[4][0],pty); t.push()
            if is_fat(pty): t.push2()
            t.load_local(tmp)
            if t.arch=="riscv": t.e("  addi a0, a0, 8")
            elif t.arch=="arm64": t.e("  add x0, x0, #8")
            else: t.e("  add rax, 8")
            s.rotate_store(pty)
            t.load_local(tmp); return
        if tag=="structlit":
            info=s.types[e[2]]
            t.const(info["size"]); s.call("__alloc")
            tmp=s.temp_slots[id(e)]; t.store_local(tmp)
            fields=dict(info["members"])
            for fname,fexpr in e[3]:
                s.expr(fexpr,fields[fname]); t.push()
                if is_fat(fields[fname]): t.push2()
                t.load_local(tmp)
                off=info["offsets"][fname]
                if off:
                    if t.arch=="riscv": t.addi_big("a0","a0",off)
                    elif t.arch=="arm64":
                        if off<=4095: t.e(f"  add x0, x0, #{off}")
                        else:
                            t.const_reg("x16",off)
                            t.e("  add x0, x0, x16")
                    else: t.e(f"  add rax, {off}")
                s.rotate_store(fields[fname])
            t.load_local(tmp); return
        if tag=="match":
            s.gen_match(e); return
        if tag=="array":
            et=elem(s.type_of(e,s.env)); n=len(e[2])
            t.const(n*s.esize(et)); s.call("__alloc")
            t.push()                        # ptr on stack (nesting-safe)
            for i,x in enumerate(e[2]):
                s.expr(x,et)
                if is_agg(et,s.types) or is_fat(et):
                    t.push()
                    if is_fat(et): t.push2()
                    depth=16 if is_fat(et) else 0
                    if t.arch=="riscv":
                        # array ptr is below pushed value(s):
                        # stack: arrptr, val[, len]
                        t.ld_off("a0",depth+16,"sp")
                    elif t.arch=="arm64":
                        t.e(f"  ldr x0, [sp, #{depth+16}]")
                    else:
                        t.e(f"  mov rax, [rsp+{(8 if is_fat(et) else 0)+8}]")
                    if i*s.esize(et):
                        if t.arch=="riscv":
                            t.addi_big("a0","a0",i*s.esize(et))
                        elif t.arch=="arm64":
                            if i*s.esize(et)<=4095:
                                t.e(f"  add x0, x0, #{i*s.esize(et)}")
                            else:
                                t.const_reg("x16",i*s.esize(et))
                                t.e("  add x0, x0, x16")
                        else:
                            t.e(f"  add rax, {i*s.esize(et)}")
                    s.rotate_store(et)
                    continue
                if t.arch=="riscv":
                    t.e("  ld t0, 0(sp)")
                    _o=i*s.esize(et)
                    _ins={8:"sd",4:"sw",1:"sb"}[s.esize(et)]
                    if _o<=2047:
                        t.e(f"  {_ins} a0, {_o}(t0)")
                    else:
                        t.e(f"  li t6, {_o}")
                        t.e("  add t6, t0, t6")
                        t.e(f"  {_ins} a0, 0(t6)")
                elif t.arch=="arm64":
                    t.e("  ldr x2, [sp]")
                    t.e({8:f"  str x0, [x2, #{i*8}]",
                         4:f"  str w0, [x2, #{i*4}]",
                         1:f"  strb w0, [x2, #{i}]"}[s.esize(et)])
                else:
                    t.e("  mov rcx, [rsp]")
                    if s.esize(et)==8: t.e(f"  mov [rcx+{i*8}], rax")
                    elif s.esize(et)==4: t.e(f"  mov [rcx+{i*4}], eax")
                    else: t.e(f"  mov [rcx+{i}], al")
            t.pop(t.argregs[0] if t.arch!="x86" else "rax")
            if t.arch=="riscv": t.e(f"  li a1, {n}")
            elif t.arch=="arm64": t.const_reg("x1",n)
            else: t.e(f"  mov rdx, {n}")
            return
        if tag=="index":
            if s.opt and e[2][0]=="var" and \
               isinstance(s.lookup_slot(e[2][2]),int) and \
               elem(s.env[e[2][2]]) in INTS|{"bool","f64"}:
                et=elem(s.env[e[2][2]]); off=s.lookup_slot(e[2][2])
                s.expr(e[3],"i64")          # idx in primary
                proven=e[3][0]=="var" and (e[2][2],e[3][2]) in s.proven
                if t.arch=="riscv":
                    if not proven:
                        t.ld_off("t2",off+8)
                        t.branch_far("bltu a0, t2","__trap_bounds")
                    t.ld_off("t0",off)
                    if s.esize(et)==8: t.e("  slli a0, a0, 3")
                    elif s.esize(et)==4: t.e("  slli a0, a0, 2")
                    t.e("  add t0, t0, a0")
                    t.e({8:"  ld a0, 0(t0)",4:"  lw a0, 0(t0)",
                         1:"  lbu a0, 0(t0)"}[s.esize(et)])
                elif t.arch=="arm64":
                    t.e("  mov x2, x0")          # idx
                    if not proven:
                        t._load_slot(off+8,"x16")
                        t.e("  cmp x2, x16"); t.e("  b.hs __trap_bounds")
                    t._load_slot(off,"x0")       # ptr
                    if s.esize(et)==8: t.e("  lsl x2, x2, #3")
                    elif s.esize(et)==4: t.e("  lsl x2, x2, #2")
                    t.e("  add x0, x0, x2")
                    s.load_at(et)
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
            t.pop("rax" if t.arch=="x86" else t.argregs[0])
            s.load_at(et)
            return
        if tag=="un":
            if e[2]=="-" and want=="f64" and e[3][0]=="int":
                t.const(struct.unpack(
                    "<q",struct.pack("<d",-float(e[3][2])))[0])
                return
            s.expr(e[3],want)
            if e[2]=="-":
                if s.type_of(e[3],s.env)=="f64":
                    # flip the sign bit: exact, also for -0.0/nan
                    if t.arch=="riscv":
                        t.e("  li t1, -9223372036854775808")
                        t.e("  xor a0, a0, t1")
                    elif t.arch=="arm64":
                        t.const_reg("x2",1<<63)
                        t.e("  eor x0, x0, x2")
                    else:
                        t.e("  mov rcx, -9223372036854775808")
                        t.e("  xor rax, rcx")
                elif t.arch=="riscv": t.e("  neg a0, a0")
                elif t.arch=="arm64": t.e("  neg x0, x0")
                else: t.e("  neg rax")
                if s.type_of(e,s.env) in INTS:
                    s.wrap(s.type_of(e,s.env))
            elif e[2]=="~":
                if t.arch=="riscv": t.e("  not a0, a0")
                elif t.arch=="arm64": t.e("  mvn x0, x0")
                else: t.e("  not rax")
            else:
                if t.arch=="riscv": t.e("  xori a0, a0, 1")
                elif t.arch=="arm64": t.e("  eor x0, x0, #1")
                else: t.e("  xor rax, 1")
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
                    if t.arch=="riscv": t.branch_far("beqz a0",ltrue)
                    elif t.arch=="arm64": t.e(f"  cbnz x0, {ltrue}")
                    else: t.e("  test rax, rax"); t.e(f"  jnz {ltrue}")
                    s.expr(e[4]); t.jmp(lend)
                    t.label(ltrue); t.const(1); t.label(lend)
                return
            lt=s.type_of(e[3],s.env); rt=s.type_of(e[4],s.env)
            ty=rt if lt=="int" else lt
            if ty=="int": ty="i64"
            if s.opt and op=="*" and ty in INTS:
                for const_side,other in ((e[4],e[3]),(e[3],e[4])):
                    if const_side[0]=="int" and const_side[2]>1 and \
                       const_side[2]&(const_side[2]-1)==0:
                        s.expr(other,ty)
                        k=const_side[2].bit_length()-1
                        t.comment(f"strength: *{const_side[2]} as shift")
                        if t.arch=="riscv": t.e(f"  slli a0, a0, {k}")
                        elif t.arch=="arm64": t.e(f"  lsl x0, x0, #{k}")
                        else: t.e(f"  shl rax, {k}")
                        s.wrap(ty); return
            if s.opt and op in ("/","%") and ty=="u8" and \
               e[4][0]=="int" and e[4][2]>1 and e[4][2]&(e[4][2]-1)==0:
                s.expr(e[3],ty); k=e[4][2].bit_length()-1
                t.comment(f"strength: {op}{e[4][2]} on u8 as shift/mask")
                if op=="/":
                    if t.arch=="riscv": t.e(f"  srli a0, a0, {k}")
                    elif t.arch=="arm64": t.e(f"  lsr x0, x0, #{k}")
                    else: t.e(f"  shr rax, {k}")
                else:
                    if t.arch=="riscv": t.e(f"  andi a0, a0, {e[4][2]-1}")
                    elif t.arch=="arm64": t.e(f"  and x0, x0, #{e[4][2]-1}")
                    else: t.e(f"  and rax, {e[4][2]-1}")
                return
            if ty=="f64" and op in ("+","-","*","/") \
               and s.f_tree_ok(e):
                s.eval_f(e,0)
                if t.arch=="x86": t.e("  movq rax, xmm1")
                else: t.e("  fmv.x.d a0, fa1")
                return
            if s.opt and ty=="f64" and op in ("+","-","*","/"):
                # One operand is an f64 local in a float
                # register: operate on it in place instead of
                # round-tripping both operands through the
                # integer primary + push/pop. The other operand
                # is evaluated first (a call in it cannot touch
                # the local; see compound assign). Comparisons
                # keep the generic path (NaN flag logic lives
                # in binop, one copy).
                def freg_of(x):
                    if x[0]=="var":
                        o=s.lookup_slot(x[2])
                        if isinstance(o,tuple) and o[0]=="f":
                            return o[1]
                    return None
                lf,rf=freg_of(e[3]),freg_of(e[4])
                if lf or rf:
                    lb=s.float_literal_bits(e[3])
                    rb=s.float_literal_bits(e[4])
                    if t.arch=="x86":
                        m={"+":"addsd","-":"subsd","*":"mulsd",
                           "/":"divsd"}[op]
                        if lf and rf:
                            t.e(f"  movaps xmm1, {lf}")
                            t.e(f"  {m} xmm1, {rf}")
                        elif lf and rb is not None and op in ("+","*"):
                            # commutative: constant first, no copy
                            # of the register operand needed
                            t.e(f"  movsd xmm1, [rip+.Lf{s.fconst(rb)}]")
                            t.e(f"  {m} xmm1, {lf}")
                        elif lf and rb is not None:
                            t.e(f"  movaps xmm1, {lf}")
                            t.e(f"  {m} xmm1, [rip+.Lf{s.fconst(rb)}]")
                        elif rf and lb is not None:
                            t.e(f"  movsd xmm1, [rip+.Lf{s.fconst(lb)}]")
                            t.e(f"  {m} xmm1, {rf}")
                        elif lf and op in ("+","*"):
                            s.expr(e[4],ty)
                            t.e("  movq xmm1, rax")
                            t.e(f"  {m} xmm1, {lf}")
                        elif lf:
                            s.expr(e[4],ty)
                            t.e("  movq xmm0, rax")
                            t.e(f"  movaps xmm1, {lf}")
                            t.e(f"  {m} xmm1, xmm0")
                        else:
                            s.expr(e[3],ty)
                            t.e("  movq xmm1, rax")
                            t.e(f"  {m} xmm1, {rf}")
                        t.e("  movq rax, xmm1")
                    else:  # riscv (arm64 has no f-register locals)
                        m={"+":"fadd","-":"fsub","*":"fmul",
                           "/":"fdiv"}[op]
                        if lf and rf:
                            t.e(f"  {m}.d fa0, {lf}, {rf}")
                        elif lf and rb is not None:
                            t.e(f"  la t0, .Lf{s.fconst(rb)}")
                            t.e("  fld fa0, 0(t0)")
                            t.e(f"  {m}.d fa0, {lf}, fa0")
                        elif rf and lb is not None:
                            t.e(f"  la t0, .Lf{s.fconst(lb)}")
                            t.e("  fld fa1, 0(t0)")
                            t.e(f"  {m}.d fa0, fa1, {rf}")
                        elif lf:
                            s.expr(e[4],ty)
                            t.e("  fmv.d.x fa0, a0")
                            t.e(f"  {m}.d fa0, {lf}, fa0")
                        else:
                            s.expr(e[3],ty)
                            t.e("  fmv.d.x fa1, a0")
                            t.e(f"  {m}.d fa0, fa1, {rf}")
                        t.e("  fmv.x.d a0, fa0")
                    return
            if is_slice(ty):
                s.slice_eq(e,op,ty); return
            s.expr(e[3],ty); t.push()
            s.expr(e[4],ty)
            s.binop(op,ty)
            return
        if tag=="try":
            # expr? : Ok(v) -> v; Err(code) -> ret err(code) from
            # the enclosing !T function. One tag test on Ok path.
            inner=result_inner(s.type_of(e[2],s.env))
            s.expr(e[2])
            tmp,tmp2=s.temp_slots[id(e)]
            t.store_local(tmp)
            lok=s.new_label("tryok")
            t.load_local(tmp); s.load_at("i64")
            if t.arch=="riscv": t.branch_far("bnez a0",lok)
            elif t.arch=="arm64": t.e(f"  cbz x0, {lok}")
            else: t.e("  test rax, rax"); t.e(f"  jz {lok}")
            t.const(s.esize(s.cur_ret())); s.call("__alloc")
            t.store_local(tmp2)
            t.const(1); t.push(); t.load_local(tmp2)
            s.rotate_store("i64")
            t.load_local(tmp)
            if t.arch=="riscv": t.e("  addi a0, a0, 8")
            elif t.arch=="arm64": t.e("  add x0, x0, #8")
            else: t.e("  add rax, 8")
            s.load_at("i64"); t.push()
            t.load_local(tmp2)
            if t.arch=="riscv": t.e("  addi a0, a0, 8")
            elif t.arch=="arm64": t.e("  add x0, x0, #8")
            else: t.e("  add rax, 8")
            s.rotate_store("i64")
            t.load_local(tmp2)
            if s.esize(s.cur_ret())<=16:
                s.load_agg_pair(s.cur_ret())
            else:
                t.push(); t.load_local(s.sret_slot)
                s.copy_mem(s.esize(s.cur_ret()))
            t.jmp(s.ret_label)
            t.label(lok)
            t.load_local(tmp)
            if t.arch=="riscv": t.e("  addi a0, a0, 8")
            elif t.arch=="arm64": t.e("  add x0, x0, #8")
            else: t.e("  add rax, 8")
            s.load_at(inner)
            return
        if tag=="call":
            name,args=e[2],e[3]
            if name in ("ok","err"):
                if not want or not is_result(want):
                    raise Err(f"{name}(x) needs a !T context",line)
                info=s.types[want]
                tagv=0 if name=="ok" else 1
                pty=result_inner(want) if name=="ok" else "i64"
                t.const(info["size"]); s.call("__alloc")
                tmp=s.temp_slots[id(e)]; t.store_local(tmp)
                if t.arch=="riscv":
                    t.e(f"  li t1, {tagv}"); t.e("  sd t1, 0(a0)")
                elif t.arch=="arm64":
                    t.const_reg("x2",tagv); t.e("  str x2, [x0]")
                else:
                    t.e(f"  mov qword ptr [rax], {tagv}")
                s.expr(args[0],pty); t.push()
                if is_fat(pty): t.push2()
                t.load_local(tmp)
                if t.arch=="riscv": t.e("  addi a0, a0, 8")
                elif t.arch=="arm64": t.e("  add x0, x0, #8")
                else: t.e("  add rax, 8")
                s.rotate_store(pty)
                t.load_local(tmp); return
            if name=="f64":
                at=s.type_of(args[0],s.env)
                if at=="f64":
                    s.expr(args[0]); return
                s.expr(args[0],"i64")
                if t.arch=="riscv":
                    t.e("  fcvt.d.l fa0, a0")
                    t.e("  fmv.x.d a0, fa0")
                elif t.arch=="arm64":
                    t.e("  scvtf d0, x0"); t.e("  fmov x0, d0")
                else:
                    t.e("  cvtsi2sd xmm0, rax")
                    t.e("  movq rax, xmm0")
                return
            if name in INTS:
                at=s.type_of(args[0],s.env)
                if at=="f64":
                    # truncating conversion; out-of-range/nan give
                    # the hardware result (documented, defined)
                    s.expr(args[0])
                    if t.arch=="riscv":
                        t.e("  fmv.d.x fa0, a0")
                        t.e("  fcvt.l.d a0, fa0, rtz")
                    elif t.arch=="arm64":
                        t.e("  fmov d0, x0"); t.e("  fcvtzs x0, d0")
                    else:
                        t.e("  movq xmm0, rax")
                        t.e("  cvttsd2si rax, xmm0")
                    s.wrap(name); return
                s.expr(args[0]); s.wrap(name); return
            if name=="len":
                s.expr(args[0])
                if t.arch=="riscv": t.e("  mv a0, a1")
                elif t.arch=="arm64": t.e("  mov x0, x1")
                else: t.e("  mov rax, rdx")
                return
            if name=="addr":
                a=args[0]
                if a[0]=="field":
                    s.field_addr(a); return
                if a[0]=="index":
                    s.index_addr(a)
                    t.pop("rax" if t.arch=="x86" else t.argregs[0])
                    return
                s.expr(a)  # slice/agg primary is already the address
                return
            if name=="sub":
                et=elem(s.type_of(args[0],s.env))
                s.expr(args[0]); t.push(); t.push2()
                s.expr(args[1],"i64"); t.push()
                s.expr(args[2],"i64")  # hi in primary
                if t.arch=="riscv":
                    t.pop("t1"); t.pop("t2"); t.pop("t0")  # lo,len,ptr
                    t.branch_far("bleu t1, t2","__trap_bounds")
                    t.branch_far("bleu a0, t2","__trap_bounds")
                    t.branch_far("bgeu a0, t1","__trap_bounds")
                    t.e("  sub a1, a0, t1")
                    if s.esize(et)==8: t.e("  slli t1, t1, 3")
                    elif s.esize(et)==4: t.e("  slli t1, t1, 2")
                    elif s.esize(et)!=1:
                        t.e(f"  li t3, {s.esize(et)}")
                        t.e("  mul t1, t1, t3")
                    t.e("  add a0, t0, t1")
                elif t.arch=="arm64":
                    t.pop("x2"); t.pop("x3"); t.pop("x4")  # lo,len,ptr
                    t.e("  cmp x2, x3"); t.e("  b.hi __trap_bounds")
                    t.e("  cmp x0, x3"); t.e("  b.hi __trap_bounds")
                    t.e("  cmp x0, x2"); t.e("  b.lo __trap_bounds")
                    t.e("  sub x1, x0, x2")
                    if s.esize(et)==8: t.e("  lsl x2, x2, #3")
                    elif s.esize(et)==4: t.e("  lsl x2, x2, #2")
                    elif s.esize(et)!=1:
                        t.const_reg("x5",s.esize(et))
                        t.e("  mul x2, x2, x5")
                    t.e("  add x0, x4, x2")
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
                if t.arch=="riscv":
                    t.e(f"  li t0, {s.esize(et)}"); t.e("  mul a0, a0, t0")
                elif t.arch=="arm64":
                    t.const_reg("x2",s.esize(et)); t.e("  mul x0, x0, x2")
                else:
                    t.e(f"  imul rax, rax, {s.esize(et)}")
                s.call("__alloc")           # ptr in primary
                if t.arch=="riscv": t.pop("a1")
                elif t.arch=="arm64": t.pop("x1")
                else: t.pop("rdx")
                return
            if name in ("print","eprint"):
                ty=s.type_of(args[0],s.env)
                s.expr(args[0])
                pre="__print" if name=="print" else "__eprint"
                if ty=="[]u8": s.call(pre+"_str")
                elif ty=="bool": s.call(pre+"_bool")
                elif ty=="f64":
                    # prelude is a Tok fn: arg in first arg reg
                    if t.arch=="x86": t.e("  mov rdi, rax")
                    s.call("__tok_print_f64" if name=="print"
                           else "__tok_eprint_f64")
                else: s.call(pre+"_i64")
                return
            if name=="exit":
                s.expr(args[0],"i64"); s.call("__exit"); return
            if name=="arena_mark":
                s.call("__arena_mark"); return
            if name=="arena_reset":
                s.expr(args[0],"i64"); s.call("__arena_reset"); return
            if name=="nargs":
                s.call("__nargs"); return
            if name=="arg":
                s.expr(args[0],"i64"); s.call("__arg"); return
            if name=="readfile":
                s.expr(args[0]); s.call("__readfile"); return
            if name=="tryreadfile":
                s.expr(args[0]); s.call("__tryreadfile"); return
            if name=="writefile":
                s.expr(args[0]); t.push(); t.push2()
                s.expr(args[1]); t.push(); t.push2()
                if t.arch=="riscv":
                    t.pop("a3"); t.pop("a2"); t.pop("a1"); t.pop("a0")
                elif t.arch=="arm64":
                    t.pop("x3"); t.pop("x2"); t.pop("x1"); t.pop("x0")
                else:
                    t.pop("rcx"); t.pop("rdx"); t.pop("rsi"); t.pop("rdi")
                s.call("__writefile"); return
            if name=="trywritefile":
                s.expr(args[0]); t.push(); t.push2()
                s.expr(args[1]); t.push(); t.push2()
                if t.arch=="riscv":
                    t.pop("a3"); t.pop("a2"); t.pop("a1"); t.pop("a0")
                elif t.arch=="arm64":
                    t.pop("x3"); t.pop("x2"); t.pop("x1"); t.pop("x0")
                else:
                    t.pop("rcx"); t.pop("rdx"); t.pop("rsi"); t.pop("rdi")
                s.call("__trywritefile"); return
            if name in s.env and is_fn(s.env[name]):
                s.gen_indirect(("var",line,name),s.env[name],
                               args,e)
                return
            if name in MATH1 and name not in s.fns:
                s.gen_math1(name,args); return
            f=s.fns[name]
            if f[6] is None:
                # extern fn: the platform C ABI. A slice crosses
                # as two words (ptr,len). RISC-V/ARM64: a0-a7 /
                # x0-x7 then stack. x86-64 SysV (Linux/macOS):
                # rdi,rsi,rdx,rcx,r8,r9 then stack, rsp 16-aligned
                # at the call, al=0 (no vector args). x86-64
                # Windows (Win64): rcx,rdx,r8,r9, 32-byte shadow
                # space always reserved, further args at
                # [rsp+32...], rsp 16-aligned at the call. Tok's
                # push/pop expression stack does not guarantee
                # alignment, so x86 aligns around the call, saving
                # rsp via rbp (callee-saved in C, restored after).
                # Mach-O C symbols carry a leading underscore.
                # Note: variadic callees (printf) work on SysV/
                # Win64/RISC-V as declared; on arm64-macos AAPCS64
                # puts variadic args on the stack, so declare
                # only non-variadic externs there.
                for a,(pn,pt) in zip(args,f[3]):
                    s.expr(a,pt); t.push()
                    if is_slice(pt): t.push2()
                words=[w for pn,pt in f[3]
                       for w in (["i64","i64"] if is_slice(pt)
                                 else [pt])]
                R=len(words); sym=t.csym(name)
                nf=sum(1 for w in words if w=="f64")
                ni=R-nf
                if t.arch=="x86" and t.os=="windows":
                    winregs=["rcx","rdx","r8","r9"]
                    K=(32+max(0,R-4)*8+15)//16*16
                    s.spill_fregs()  # before rbp is re-purposed
                    t.e("  push rbp"); t.e("  mov rbp, rsp")
                    t.e("  and rsp, -16"); t.e(f"  sub rsp, {K}")
                    for i in range(4,R):
                        t.e(f"  mov rax, [rbp+{8+(R-1-i)*8}]")
                        t.e(f"  mov [rsp+{32+(i-4)*8}], rax")
                    for i in range(min(R,4)):
                        if words[i]=="f64":
                            # Win64: position i float goes in xmm i
                            t.e(f"  movq xmm{i}, [rbp+{8+(R-1-i)*8}]")
                        else:
                            t.e(f"  mov {winregs[i]}, "
                                f"[rbp+{8+(R-1-i)*8}]")
                    t.call(sym)
                    t.e("  mov rsp, rbp"); t.e("  pop rbp")
                    if R: t.e(f"  add rsp, {R*8}")
                    s.reload_fregs()
                elif t.arch=="x86":
                    nreg=6
                    if nf:
                        # SysV: integer and xmm registers counted
                        # separately; al = number of vector args
                        # (variadic printf %f works as declared)
                        if ni>6 or nf>8:
                            raise Err("extern fn with f64 stack "
                                      "arguments is not in the "
                                      "subset on this target",line)
                        s.spill_fregs()
                        t.e("  push rbp"); t.e("  mov rbp, rsp")
                        t.e("  and rsp, -16")
                        ii=fi=0
                        for i,w in enumerate(words):
                            off=8+(R-1-i)*8
                            if w=="f64":
                                t.e(f"  movq xmm{fi}, [rbp+{off}]")
                                fi+=1
                            else:
                                t.e(f"  mov {t.argregs[ii]}, "
                                    f"[rbp+{off}]")
                                ii+=1
                        t.e(f"  mov eax, {nf}"); t.call(sym)
                        t.e("  mov rsp, rbp"); t.e("  pop rbp")
                        if R: t.e(f"  add rsp, {R*8}")
                        s.reload_fregs()
                    elif R<=nreg:
                        for i in range(R-1,-1,-1):
                            t.pop(t.argregs[i])
                        s.spill_fregs()
                        t.e("  push rbp"); t.e("  mov rbp, rsp")
                        t.e("  and rsp, -16"); t.e("  xor eax, eax")
                        t.call(sym)
                        t.e("  mov rsp, rbp"); t.e("  pop rbp")
                        s.reload_fregs()
                    else:
                        K=((R-nreg)*8+15)//16*16
                        s.spill_fregs()
                        t.e("  push rbp"); t.e("  mov rbp, rsp")
                        t.e("  and rsp, -16"); t.e(f"  sub rsp, {K}")
                        for i in range(nreg,R):
                            t.e(f"  mov rax, [rbp+{8+(R-1-i)*8}]")
                            t.e(f"  mov [rsp+{(i-nreg)*8}], rax")
                        for i in range(nreg):
                            t.e(f"  mov {t.argregs[i]}, "
                                f"[rbp+{8+(R-1-i)*8}]")
                        t.e("  xor eax, eax"); t.call(sym)
                        t.e("  mov rsp, rbp"); t.e("  pop rbp")
                        t.e(f"  add rsp, {R*8}")
                        s.reload_fregs()
                elif nf:
                    # AAPCS64 / RISC-V lp64d: integer and FP
                    # registers counted separately
                    if ni>8 or nf>8:
                        raise Err("extern fn with f64 stack "
                                  "arguments is not in the "
                                  "subset on this target",line)
                    if t.arch=="arm64":
                        t.e("  str x29, [sp, #-16]!")
                        t.e("  mov x29, sp")
                        ii=fi=0
                        for i,w in enumerate(words):
                            off=16+(R-1-i)*16
                            if w=="f64":
                                t.e(f"  ldr d{fi}, [x29, #{off}]")
                                fi+=1
                            else:
                                t.e(f"  ldr x{ii}, [x29, #{off}]")
                                ii+=1
                        s.call(sym)
                        t.e("  mov sp, x29")
                        t.e("  ldr x29, [sp], #16")
                        t.e(f"  add sp, sp, #{R*16}")
                    else:
                        t.e("  addi sp, sp, -16")
                        t.e("  sd s0, 0(sp)"); t.e("  mv s0, sp")
                        ii=fi=0
                        for i,w in enumerate(words):
                            off=16+(R-1-i)*16
                            if w=="f64":
                                t.e(f"  fld fa{fi}, {off}(s0)")
                                fi+=1
                            else:
                                t.e(f"  ld a{ii}, {off}(s0)")
                                ii+=1
                        s.call(sym)
                        t.e("  mv sp, s0"); t.e("  ld s0, 0(sp)")
                        t.e(f"  addi sp, sp, {16+R*16}")
                elif R<=8:
                    for i in range(R-1,-1,-1):
                        t.pop(t.argregs[i])
                    s.call(sym)
                elif t.arch=="arm64":
                    # x0-x7, rest on stack at [sp], sp 16-aligned;
                    # pushed slots are 16 bytes.
                    K=((R-8)*8+15)//16*16
                    t.e("  str x29, [sp, #-16]!")
                    t.e("  mov x29, sp"); t.e(f"  sub sp, sp, #{K}")
                    for i in range(8,R):
                        t.e(f"  ldr x16, [x29, #{16+(R-1-i)*16}]")
                        t.e(f"  str x16, [sp, #{(i-8)*8}]")
                    for i in range(8):
                        t.e(f"  ldr x{i}, [x29, #{16+(R-1-i)*16}]")
                    s.call(sym)
                    t.e("  mov sp, x29"); t.e("  ldr x29, [sp], #16")
                    t.e(f"  add sp, sp, #{R*16}")
                else:
                    # RISC-V: a0-a7, rest on the stack at [sp],
                    # sp 16-aligned; pushed slots are 16 bytes.
                    K=((R-8)*8+15)//16*16
                    t.e("  addi sp, sp, -16"); t.e("  sd s0, 0(sp)")
                    t.e("  mv s0, sp"); t.e(f"  addi sp, sp, -{K}")
                    for i in range(8,R):
                        t.e(f"  ld t0, {16+(R-1-i)*16}(s0)")
                        t.e(f"  sd t0, {(i-8)*8}(sp)")
                    for i in range(8):
                        t.e(f"  ld a{i}, {16+(R-1-i)*16}(s0)")
                    s.call(sym)
                    t.e("  mv sp, s0"); t.e("  ld s0, 0(sp)")
                    t.e(f"  addi sp, sp, {16+R*16}")
                if f[4]=="f64":
                    # C returns double in xmm0/d0/fa0; Tok
                    # carries the bits in the primary register
                    if t.arch=="riscv": t.e("  fmv.x.d a0, fa0")
                    elif t.arch=="arm64": t.e("  fmov x0, d0")
                    else: t.e("  movq rax, xmm0")
                # C leaves narrow returns in the low bits only;
                # restore Tok's sign/zero-extended invariant.
                if f[4] in ("i32","u8"): s.wrap(f[4])
                elif f[4]=="bool":
                    if t.arch=="riscv": t.e("  andi a0, a0, 1")
                    elif t.arch=="arm64": t.e("  and x0, x0, #1")
                    else: t.e("  and rax, 1")
                return
            # evaluate args left-to-right, push each register
            # word, pop into arg regs. Aggregate <=16 bytes: two
            # words like a slice. >16: hidden pointer to a fresh
            # copy. >16 return: hidden sret pointer first.
            nregs=0
            if is_agg(f[4],s.types) and s.esize(f[4])>16:
                t.const(s.esize(f[4])); s.call("__alloc")
                tmp=s.temp_slots[id(e)]; t.store_local(tmp)
                t.push(); nregs+=1
            for a,(pn,pt) in zip(args,f[3]):
                s.expr(a,pt)
                if is_agg(pt,s.types):
                    if s.esize(pt)<=16:
                        s.load_agg_pair(pt)
                        t.push(); t.push2(); nregs+=2
                    else:
                        t.push()      # src ptr
                        t.const(s.esize(pt)); s.call("__alloc")
                        s.copy_mem(s.esize(pt))  # primary=copy
                        t.push(); nregs+=1
                else:
                    t.push(); nregs+=1
                    if is_fat(pt): t.push2(); nregs+=1
            for i in range(nregs-1,-1,-1):
                t.pop(t.argregs[i])
            s.call(s.fn_label(name))
            if is_agg(f[4],s.types):
                if s.esize(f[4])<=16:
                    # materialise pair into arena storage
                    t.push(); t.push2()
                    t.const(16); s.call("__alloc")
                    if t.arch=="riscv":
                        t.e("  ld t1, 16(sp)"); t.e("  sd t1, 0(a0)")
                        t.e("  ld t1, 0(sp)"); t.e("  sd t1, 8(a0)")
                        t.e("  addi sp, sp, 32")
                    elif t.arch=="arm64":
                        t.e("  ldr x2, [sp, #16]"); t.e("  str x2, [x0]")
                        t.e("  ldr x2, [sp]"); t.e("  str x2, [x0, #8]")
                        t.e("  add sp, sp, #32")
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
        if t.arch=="riscv" and t.os=="linux":
            s.runtime_riscv_linux()
        elif t.arch=="riscv": s.runtime_riscv()
        elif t.arch=="arm64": s.runtime_arm64()
        elif t.os=="windows": s.runtime_x86_windows()
        elif t.os=="macos": s.runtime_x86_macos()
        else: s.runtime_x86()
        s.runtime_try_files()

    # Emit runtime helpers for try-read/write file operations.
    def runtime_try_files(s):
        # tryreadfile -> ![]u8, trywritefile -> !bool: err(1) on
        # failure (empty file counts as failure, as readfile's
        # empty-slice convention cannot tell them apart)
        t=s.t
        t.comment("host builtins: tryreadfile/trywritefile (!T)")
        if t.arch=="x86":
            t.label("__tryreadfile")
            t.e("  push rbx"); t.e("  push r12")
            t.e("  call __readfile")
            t.e("  mov rbx, rax"); t.e("  mov r12, rdx")
            t.e("  mov rax, 24"); t.e("  call __alloc")
            t.e("  test r12, r12"); t.e("  jz .Ltrf_err")
            t.e("  mov qword ptr [rax], 0")
            t.e("  mov [rax+8], rbx"); t.e("  mov [rax+16], r12")
            t.e("  jmp .Ltrf_store")
            t.label(".Ltrf_err")
            t.e("  mov qword ptr [rax], 1")
            t.e("  mov qword ptr [rax+8], 1")
            t.e("  mov qword ptr [rax+16], 0")
            t.label(".Ltrf_store")
            t.e("  pop r12"); t.e("  pop rbx"); t.e("  ret")
            t.label("__trywritefile")
            t.e("  push rbx")
            t.e("  call __writefile")
            t.e("  mov rbx, rax")
            t.e("  mov rax, 16"); t.e("  call __alloc")
            t.e("  test rbx, rbx"); t.e("  jz .Ltwf_err")
            t.e("  mov qword ptr [rax], 0")
            t.e("  mov qword ptr [rax+8], 1"); t.e("  jmp .Ltwf_out")
            t.label(".Ltwf_err")
            t.e("  mov qword ptr [rax], 1")
            t.e("  mov qword ptr [rax+8], 1")
            t.label(".Ltwf_out")
            t.e("  pop rbx"); t.e("  ret")
        elif t.arch=="arm64":
            t.label("__tryreadfile")
            t.e("  stp x19, x30, [sp, #-32]!")
            t.e("  str x20, [sp, #16]")
            t.e("  bl __readfile")
            t.e("  mov x19, x0"); t.e("  mov x20, x1")
            t.e("  mov x0, #24"); t.e("  bl __alloc")
            t.e("  cbz x20, .Ltrf_err")
            t.e("  str xzr, [x0]")
            t.e("  str x19, [x0, #8]"); t.e("  str x20, [x0, #16]")
            t.e("  b .Ltrf_store")
            t.label(".Ltrf_err")
            t.e("  mov x2, #1"); t.e("  str x2, [x0]")
            t.e("  str x2, [x0, #8]"); t.e("  str xzr, [x0, #16]")
            t.label(".Ltrf_store")
            t.e("  ldr x20, [sp, #16]")
            t.e("  ldp x19, x30, [sp], #32"); t.e("  ret")
            t.label("__trywritefile")
            t.e("  stp x19, x30, [sp, #-16]!")
            t.e("  bl __writefile")
            t.e("  mov x19, x0")
            t.e("  mov x0, #16"); t.e("  bl __alloc")
            t.e("  cbz x19, .Ltwf_err")
            t.e("  str xzr, [x0]"); t.e("  b .Ltwf_store")
            t.label(".Ltwf_err")
            t.e("  mov x2, #1"); t.e("  str x2, [x0]")
            t.label(".Ltwf_store")
            t.e("  mov x2, #1"); t.e("  str x2, [x0, #8]")
            t.e("  ldp x19, x30, [sp], #16"); t.e("  ret")
        else:  # riscv bare metal: defined failure, err(1)
            t.label("__tryreadfile")
            t.e("  addi sp, sp, -32"); t.e("  sd ra, 24(sp)")
            t.e("  sd s1, 16(sp)"); t.e("  sd s2, 8(sp)")
            t.e("  call __readfile")
            t.e("  mv s1, a0"); t.e("  mv s2, a1")
            t.e("  li a0, 24"); t.e("  call __alloc")
            t.e("  beqz s2, .Ltrf_err")
            t.e("  sd zero, 0(a0)")
            t.e("  sd s1, 8(a0)"); t.e("  sd s2, 16(a0)")
            t.e("  j .Ltrf_store")
            t.label(".Ltrf_err")
            t.e("  li t0, 1"); t.e("  sd t0, 0(a0)")
            t.e("  sd t0, 8(a0)"); t.e("  sd zero, 16(a0)")
            t.label(".Ltrf_store")
            t.e("  ld s2, 8(sp)"); t.e("  ld s1, 16(sp)")
            t.e("  ld ra, 24(sp)"); t.e("  addi sp, sp, 32")
            t.e("  ret")
            t.label("__trywritefile")
            t.e("  addi sp, sp, -32"); t.e("  sd ra, 24(sp)")
            t.e("  sd s1, 16(sp)")
            t.e("  call __writefile")
            t.e("  mv s1, a0")
            t.e("  li a0, 16"); t.e("  call __alloc")
            t.e("  beqz s1, .Ltwf_err")
            t.e("  sd zero, 0(a0)"); t.e("  j .Ltwf_store")
            t.label(".Ltwf_err")
            t.e("  li t0, 1"); t.e("  sd t0, 0(a0)")
            t.label(".Ltwf_store")
            t.e("  li t0, 1"); t.e("  sd t0, 8(a0)")
            t.e("  ld s1, 16(sp)"); t.e("  ld ra, 24(sp)")
            t.e("  addi sp, sp, 32"); t.e("  ret")

    # Emit the bare-metal RISC-V runtime (entry, I/O, arena).
    def runtime_riscv(s):
        t=s.t
        t.comment("runtime: _start, UART print, arena, traps")
        if not s.lib:
            t.label("_start")
        # enable the FPU (mstatus.FS=Initial) so f64 code runs
        # on bare metal; harmless when no float is used
        t.e("  li t0, 0x6000"); t.e("  csrs mstatus, t0")
        t.e("  la sp, __stack_top")
        s.e_init_globals()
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

    # Emit the RISC-V Linux runtime (syscalls, entry, arena).
    def runtime_riscv_linux(s):
        # RISC-V Linux (lp64d). No extern fn: we are _start,
        # argc/argv on the initial stack, raw syscalls only,
        # static ELF with no libc. With extern fn: libc (musl)
        # owns _start and calls our main(argc, argv); we save
        # sp/ra, switch to the Tok stack, and return tok_main's
        # value as the exit status. Builtins always use raw
        # syscalls (write 64, read 63, openat 56, close 57,
        # fstat 80, exit_group 94), so they work identically in
        # both modes and in --lib objects. No csrs mstatus:
        # privileged, and the kernel enables the FPU.
        t=s.t
        if s.lib:
            t.comment("runtime: library (no entry; host calls "
                      "tok_init/exports), syscall print, arena, "
                      "traps")
        elif s.has_extern:
            t.comment("runtime: C entry main (extern fn present; "
                      "link with libc/musl), syscall print, "
                      "arena, traps")
            t.label("main")
            t.e("  la t0, __argc"); t.e("  sd a0, 0(t0)")
            t.e("  la t0, __argv"); t.e("  sd a1, 0(t0)")
            t.e("  la t0, __ext_saved_sp"); t.e("  sd sp, 0(t0)")
            t.e("  la t0, __ext_saved_ra"); t.e("  sd ra, 0(t0)")
            t.e("  la sp, __stack_top")
            s.e_init_globals()
            t.e("  call tok_main")
            t.e("  la t0, __ext_saved_sp"); t.e("  ld sp, 0(t0)")
            t.e("  la t0, __ext_saved_ra"); t.e("  ld ra, 0(t0)")
            t.e("  ret")
        else:
            t.comment("runtime: _start, write(2) print, arena, "
                      "traps, host builtins")
            t.label("_start")
            t.e("  ld a0, 0(sp)"); t.e("  addi a1, sp, 8")
            t.e("  la t0, __argc"); t.e("  sd a0, 0(t0)")
            t.e("  la t0, __argv"); t.e("  sd a1, 0(t0)")
            t.e("  la sp, __stack_top")
            s.e_init_globals()
            t.e("  call tok_main")
            t.e("  li a7, 94"); t.e("  ecall")  # exit_group
        # __print_str(a0=ptr,a1=len): write(__out_fd) until done
        # or error (a dead fd must not spin)
        t.label("__print_str")
        t.e("  mv t1, a0"); t.e("  mv t2, a1")
        t.label(".Lps_loop"); t.e("  beqz t2, .Lps_done")
        t.e("  la t0, __out_fd"); t.e("  ld a0, 0(t0)")
        t.e("  mv a1, t1"); t.e("  mv a2, t2")
        t.e("  li a7, 64"); t.e("  ecall")
        t.e("  blez a0, .Lps_done")
        t.e("  add t1, t1, a0"); t.e("  sub t2, t2, a0")
        t.e("  j .Lps_loop")
        t.label(".Lps_done"); t.e("  ret")
        for nm in ("str","i64","bool"):
            t.label(f"__eprint_{nm}")
            t.e("  addi sp, sp, -16"); t.e("  sd ra, 8(sp)")
            t.e("  la t0, __out_fd"); t.e("  li t1, 2")
            t.e("  sd t1, 0(t0)")
            t.e(f"  call __print_{nm}")
            t.e("  la t0, __out_fd"); t.e("  li t1, 1")
            t.e("  sd t1, 0(t0)")
            t.e("  ld ra, 8(sp)"); t.e("  addi sp, sp, 16")
            t.e("  ret")
        # __print_i64(a0)
        t.label("__print_i64")
        t.e("  addi sp, sp, -64"); t.e("  sd ra, 56(sp)")
        t.e("  mv t0, a0"); t.e("  addi t1, sp, 48")
        t.e("  li t5, 0"); t.e("  bgez t0, .Lpi_pos")
        t.e("  li t5, 1"); t.e("  neg t0, t0")
        t.label(".Lpi_pos")
        t.e("  bnez t0, .Lpi_loop")
        t.e("  addi t1, t1, -1"); t.e("  li t3, 48")
        t.e("  sb t3, 0(t1)"); t.e("  j .Lpi_sign")
        t.label(".Lpi_loop"); t.e("  beqz t0, .Lpi_sign")
        t.e("  li t3, 10")
        t.e("  remu t4, t0, t3"); t.e("  divu t0, t0, t3")
        t.e("  addi t4, t4, 48"); t.e("  addi t1, t1, -1")
        t.e("  sb t4, 0(t1)"); t.e("  j .Lpi_loop")
        t.label(".Lpi_sign")
        t.e("  beqz t5, .Lpi_out")
        t.e("  addi t1, t1, -1"); t.e("  li t3, 45")
        t.e("  sb t3, 0(t1)")
        t.label(".Lpi_out")
        t.e("  mv a0, t1"); t.e("  addi a1, sp, 48")
        t.e("  sub a1, a1, t1")
        t.e("  call __print_str")
        t.e("  ld ra, 56(sp)"); t.e("  addi sp, sp, 64")
        t.e("  ret")
        # __print_bool(a0)
        t.label("__print_bool")
        t.e("  beqz a0, .Lpb_f")
        t.e("  la a0, .Lmsg_true"); t.e("  li a1, 4")
        t.e("  j __print_str")
        t.label(".Lpb_f")
        t.e("  la a0, .Lmsg_false"); t.e("  li a1, 5")
        t.e("  j __print_str")
        # __alloc / arena: same bump arena as bare metal
        t.label("__alloc")
        t.e("  bltz a0, __trap_alloc")
        t.e("  addi a0, a0, 15"); t.e("  andi a0, a0, -16")
        t.e("  la t0, __arena_ptr"); t.e("  ld t1, 0(t0)")
        t.e("  add t2, t1, a0"); t.e("  la t3, __arena_end")
        t.e("  bgtu t2, t3, __trap_alloc")
        t.e("  sd t2, 0(t0)"); t.e("  mv a0, t1"); t.e("  ret")
        t.label("__arena_mark")
        t.e("  la t0, __arena_ptr"); t.e("  ld a0, 0(t0)")
        t.e("  la t1, __arena"); t.e("  sub a0, a0, t1")
        t.e("  ret")
        t.label("__arena_reset")
        t.e("  bltz a0, __trap_arena")
        t.e("  la t0, __arena_ptr"); t.e("  ld t1, 0(t0)")
        t.e("  la t2, __arena"); t.e("  add t3, t2, a0")
        t.e("  bgtu t3, t1, __trap_arena")
        t.e("  sd t3, 0(t0)"); t.e("  ret")
        for name in ("bounds","div0","alloc","arena"):
            t.label(f"__trap_{name}")
            t.e(f"  la a0, .Lmsg_{name}")
            t.e(f"  li a1, {len(MSGS[name])}")
            t.e("  call __print_str")
            t.e("  li a0, 1"); t.e("  li a7, 94"); t.e("  ecall")
        t.comment("host builtins: exit/nargs/arg/readfile/writefile")
        t.label("__exit")
        t.e("  li a7, 94"); t.e("  ecall")  # exit_group(code)
        t.label("__nargs")
        t.e("  la t0, __argc"); t.e("  ld a0, 0(t0)"); t.e("  ret")
        t.label("__arg")  # a0=index -> a0=ptr a1=len
        t.e("  la t0, __argc"); t.e("  ld t1, 0(t0)")
        t.e("  bgeu a0, t1, .Larg_empty")
        t.e("  la t0, __argv"); t.e("  ld t0, 0(t0)")
        t.e("  slli a0, a0, 3"); t.e("  add t0, t0, a0")
        t.e("  ld a0, 0(t0)"); t.e("  li a1, 0")
        t.label(".Larg_len")
        t.e("  add t0, a0, a1"); t.e("  lbu t1, 0(t0)")
        t.e("  beqz t1, .Larg_done")
        t.e("  addi a1, a1, 1"); t.e("  j .Larg_len")
        t.label(".Larg_done"); t.e("  ret")
        t.label(".Larg_empty")
        t.e("  li a0, 0"); t.e("  li a1, 0"); t.e("  ret")
        # __readfile(a0=path,a1=len) -> a0=ptr a1=len, empty on
        # failure. fstat st_size at offset 48 (asm-generic stat).
        t.label("__readfile")
        t.e("  addi sp, sp, -1248")
        t.e("  sd ra, 1240(sp)"); t.e("  sd s1, 1232(sp)")
        t.e("  sd s2, 1224(sp)"); t.e("  sd s3, 1216(sp)")
        t.e("  sd s4, 1208(sp)")
        t.e("  li t0, 1024"); t.e("  bgeu a1, t0, .Lrf_fail")
        t.e("  mv t1, a0"); t.e("  mv t2, a1"); t.e("  mv t3, sp")
        t.label(".Lrf_copy"); t.e("  beqz t2, .Lrf_copied")
        t.e("  lbu t4, 0(t1)"); t.e("  sb t4, 0(t3)")
        t.e("  addi t1, t1, 1"); t.e("  addi t3, t3, 1")
        t.e("  addi t2, t2, -1"); t.e("  j .Lrf_copy")
        t.label(".Lrf_copied"); t.e("  sb zero, 0(t3)")
        t.e("  li a0, -100"); t.e("  mv a1, sp")
        t.e("  li a2, 0"); t.e("  li a3, 0")
        t.e("  li a7, 56"); t.e("  ecall")  # openat
        t.e("  bltz a0, .Lrf_fail"); t.e("  mv s1, a0")
        t.e("  mv a0, s1"); t.e("  addi a1, sp, 1024")
        t.e("  li a7, 80"); t.e("  ecall")  # fstat
        t.e("  bltz a0, .Lrf_closefail")
        t.e("  ld s2, 1072(sp)"); t.e("  blez s2, .Lrf_closefail")
        t.e("  mv a0, s2"); t.e("  call __alloc")
        t.e("  mv s3, a0"); t.e("  li s4, 0")
        t.label(".Lrf_read"); t.e("  bge s4, s2, .Lrf_done")
        t.e("  mv a0, s1"); t.e("  add a1, s3, s4")
        t.e("  sub a2, s2, s4")
        t.e("  li a7, 63"); t.e("  ecall")  # read
        t.e("  blez a0, .Lrf_done")
        t.e("  add s4, s4, a0"); t.e("  j .Lrf_read")
        t.label(".Lrf_done")
        t.e("  mv a0, s1"); t.e("  li a7, 57"); t.e("  ecall")
        t.e("  mv a0, s3"); t.e("  mv a1, s4"); t.e("  j .Lrf_out")
        t.label(".Lrf_closefail")
        t.e("  mv a0, s1"); t.e("  li a7, 57"); t.e("  ecall")
        t.label(".Lrf_fail"); t.e("  li a0, 0"); t.e("  li a1, 0")
        t.label(".Lrf_out")
        t.e("  ld s4, 1208(sp)"); t.e("  ld s3, 1216(sp)")
        t.e("  ld s2, 1224(sp)"); t.e("  ld s1, 1232(sp)")
        t.e("  ld ra, 1240(sp)"); t.e("  addi sp, sp, 1248")
        t.e("  ret")
        # __writefile(a0=path,a1=len,a2=data,a3=len) -> a0 bool
        t.label("__writefile")
        t.e("  addi sp, sp, -1072")
        t.e("  sd ra, 1064(sp)"); t.e("  sd s1, 1056(sp)")
        t.e("  sd s2, 1048(sp)"); t.e("  sd s3, 1040(sp)")
        t.e("  sd s4, 1032(sp)")
        t.e("  mv s2, a2"); t.e("  mv s3, a3"); t.e("  li s4, 0")
        t.e("  li t0, 1024"); t.e("  bgeu a1, t0, .Lwf_fail")
        t.e("  mv t1, a0"); t.e("  mv t2, a1"); t.e("  mv t3, sp")
        t.label(".Lwf_copy"); t.e("  beqz t2, .Lwf_copied")
        t.e("  lbu t4, 0(t1)"); t.e("  sb t4, 0(t3)")
        t.e("  addi t1, t1, 1"); t.e("  addi t3, t3, 1")
        t.e("  addi t2, t2, -1"); t.e("  j .Lwf_copy")
        t.label(".Lwf_copied"); t.e("  sb zero, 0(t3)")
        t.e("  li a0, -100"); t.e("  mv a1, sp")
        t.e("  li a2, 577"); t.e("  li a3, 420")
        t.e("  li a7, 56"); t.e("  ecall")  # openat creat/trunc
        t.e("  bltz a0, .Lwf_fail"); t.e("  mv s1, a0")
        t.label(".Lwf_write"); t.e("  bge s4, s3, .Lwf_done")
        t.e("  mv a0, s1"); t.e("  add a1, s2, s4")
        t.e("  sub a2, s3, s4")
        t.e("  li a7, 64"); t.e("  ecall")  # write
        t.e("  blez a0, .Lwf_closefail")
        t.e("  add s4, s4, a0"); t.e("  j .Lwf_write")
        t.label(".Lwf_done")
        t.e("  mv a0, s1"); t.e("  li a7, 57"); t.e("  ecall")
        t.e("  li a0, 1"); t.e("  j .Lwf_out")
        t.label(".Lwf_closefail")
        t.e("  mv a0, s1"); t.e("  li a7, 57"); t.e("  ecall")
        t.label(".Lwf_fail"); t.e("  li a0, 0")
        t.label(".Lwf_out")
        t.e("  ld s4, 1032(sp)"); t.e("  ld s3, 1040(sp)")
        t.e("  ld s2, 1048(sp)"); t.e("  ld s1, 1056(sp)")
        t.e("  ld ra, 1064(sp)"); t.e("  addi sp, sp, 1072")
        t.e("  ret")

    # Emit the x86-64 Linux runtime (syscalls, entry, arena).
    def runtime_x86(s):
        t=s.t
        if s.lib:
            t.comment("runtime: library (no entry; host calls "
                      "tok_init/exports), write print, arena, traps")
        elif s.has_extern:
            t.comment("runtime: C entry main (extern fn present; "
                      "link with libc, e.g. clang prog.o -lX11)")
            t.label("main")
            t.e("  movsxd rax, edi"); t.e("  mov [rip+__argc], rax")
            t.e("  mov [rip+__argv], rsi")
            t.e("  mov [rip+__ext_saved_rsp], rsp")
            t.e("  lea rsp, [rip+__stack_top]")
            s.e_init_globals()
            t.e("  call tok_main")
            t.e("  mov rsp, [rip+__ext_saved_rsp]")
            t.e("  ret")
        else:
            t.comment("runtime: _start, write(2) print, arena, traps")
            t.label("_start")
            t.e("  mov rax, [rsp]"); t.e("  mov [rip+__argc], rax")
            t.e("  lea rax, [rsp+8]"); t.e("  mov [rip+__argv], rax")
            t.e("  lea rsp, [rip+__stack_top]")
            s.e_init_globals()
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

    # ------------------------------------------------ macOS x86-64
    def runtime_x86_macos(s):
        t=s.t; text,rodata,bss,data=s.sections()
        t.comment("runtime: _main, libSystem write/stdio, arena, traps")
        if not s.lib:
            t.label("_main")
            t.e("  movsxd rax, edi"); t.e("  mov [rip+__argc], rax")
            t.e("  mov [rip+__argv], rsi")
            t.e("  mov [rip+__ext_saved_rsp], rsp")
            t.e("  lea rsp, [rip+__stack_top]")
            s.e_init_globals()
            t.e("  call tok_main")
            t.e("  mov rsp, [rip+__ext_saved_rsp]")
            t.e("  ret")
        # __print_str(rax=ptr, rdx=len) via write(fd,ptr,len)
        t.label("__print_str")
        t.e("  push rbp"); t.e("  mov rbp, rsp"); t.e("  and rsp, -16")
        t.e("  mov rsi, rax"); t.e("  mov rdi, [rip+__out_fd]")
        t.e("  call _write")
        t.e("  mov rsp, rbp"); t.e("  pop rbp"); t.e("  ret")
        for nm in ("str","i64","bool"):
            t.label(f"__eprint_{nm}")
            t.e("  mov qword ptr [rip+__out_fd], 2")
            t.e(f"  call __print_{nm}")
            t.e("  mov qword ptr [rip+__out_fd], 1")
            t.e("  ret")
        s._x86_print_i64_bool_alloc()
        for name in ("bounds","div0","alloc","arena"):
            t.label(f"__trap_{name}")
            t.e(f"  lea rax, [rip+.Lmsg_{name}]")
            t.e(f"  mov rdx, {len(MSGS[name])}")
            t.e("  call __print_str")
            t.e("  mov edi, 1")
            t.e("  push rbp"); t.e("  mov rbp, rsp")
            t.e("  and rsp, -16"); t.e("  call _exit")
        t.comment("host builtins: exit/nargs/arg/readfile/writefile")
        t.label("__exit")
        t.e("  mov rdi, rax")
        t.e("  push rbp"); t.e("  mov rbp, rsp"); t.e("  and rsp, -16")
        t.e("  call _exit")
        s._x86_nargs_arg()
        s._x86_stdio_files()
        t.e(rodata)
        t.label(".Lmode_rb"); t.e("  .byte 114,98,0")
        t.label(".Lmode_wb"); t.e("  .byte 119,98,0")
        t.e(text)

    def _x86_print_i64_bool_alloc(s):
        # shared by Linux/macOS/Windows x86 runtimes: printing
        # integers/bools and the arena, all through __print_str
        t=s.t; text,rodata,bss,data=s.sections()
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
        t.e(rodata); t.label(".Lminus"); t.e("  .byte 45")
        t.e(text)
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

    def _x86_nargs_arg(s):
        t=s.t
        t.label("__nargs"); t.e("  mov rax, [rip+__argc]"); t.e("  ret")
        t.label("__arg")  # rax=index -> rax=ptr rdx=len
        t.e("  cmp rax, [rip+__argc]"); t.e("  jae .Larg_empty")
        t.e("  mov rcx, [rip+__argv]"); t.e("  mov rax, [rcx+rax*8]")
        t.e("  xor rdx, rdx")
        t.label(".Larg_len"); t.e("  cmp byte ptr [rax+rdx], 0")
        t.e("  je .Larg_done"); t.e("  inc rdx"); t.e("  jmp .Larg_len")
        t.label(".Larg_done"); t.e("  ret")
        t.label(".Larg_empty")
        t.e("  xor rax, rax"); t.e("  xor rdx, rdx"); t.e("  ret")

    def _x86_stdio_files(s):
        # macOS readfile/writefile through libSystem stdio
        # (fopen/fseek/ftell/fread/fwrite/fclose): no syscall
        # numbers, no struct stat layout to get wrong.
        t=s.t
        t.label("__readfile")
        t.e("  push rbx"); t.e("  push r12"); t.e("  push r13")
        t.e("  push r14"); t.e("  push rbp"); t.e("  mov rbp, rsp")
        t.e("  and rsp, -16"); t.e("  sub rsp, 1232")
        t.e("  cmp rdx, 1024"); t.e("  jae .Lrf_fail")
        t.e("  xor rcx, rcx")
        t.label(".Lrf_copy"); t.e("  cmp rcx, rdx"); t.e("  jae .Lrf_copied")
        t.e("  mov r8b, [rax+rcx]"); t.e("  mov [rsp+rcx], r8b")
        t.e("  inc rcx"); t.e("  jmp .Lrf_copy")
        t.label(".Lrf_copied"); t.e("  mov byte ptr [rsp+rcx], 0")
        t.e("  mov rdi, rsp"); t.e("  lea rsi, [rip+.Lmode_rb]")
        t.e("  call _fopen"); t.e("  test rax, rax"); t.e("  jz .Lrf_fail")
        t.e("  mov rbx, rax")
        t.e("  mov rdi, rbx"); t.e("  xor esi, esi"); t.e("  mov edx, 2")
        t.e("  call _fseek")
        t.e("  mov rdi, rbx"); t.e("  call _ftell")
        t.e("  mov r12, rax"); t.e("  cmp r12, 0"); t.e("  jle .Lrf_closefail")
        t.e("  mov rax, r12"); t.e("  call __alloc"); t.e("  mov r13, rax")
        t.e("  mov rdi, rbx"); t.e("  xor esi, esi"); t.e("  xor edx, edx")
        t.e("  call _fseek")
        t.e("  mov rdi, r13"); t.e("  mov rsi, 1"); t.e("  mov rdx, r12")
        t.e("  mov rcx, rbx"); t.e("  call _fread"); t.e("  mov r14, rax")
        t.e("  mov rdi, rbx"); t.e("  call _fclose")
        t.e("  mov rax, r13"); t.e("  mov rdx, r14"); t.e("  jmp .Lrf_out")
        t.label(".Lrf_closefail")
        t.e("  mov rdi, rbx"); t.e("  call _fclose")
        t.label(".Lrf_fail"); t.e("  xor rax, rax"); t.e("  xor rdx, rdx")
        t.label(".Lrf_out")
        t.e("  mov rsp, rbp"); t.e("  pop rbp"); t.e("  pop r14")
        t.e("  pop r13"); t.e("  pop r12"); t.e("  pop rbx"); t.e("  ret")
        # __writefile(rdi=path,rsi=len,rdx=data,rcx=len) -> rax bool
        t.label("__writefile")
        t.e("  push rbx"); t.e("  push r12"); t.e("  push r13")
        t.e("  push rbp"); t.e("  mov rbp, rsp")
        t.e("  and rsp, -16"); t.e("  sub rsp, 1232")
        t.e("  mov r12, rdx"); t.e("  mov r13, rcx")
        t.e("  cmp rsi, 1024"); t.e("  jae .Lwf_fail")
        t.e("  xor rcx, rcx")
        t.label(".Lwf_copy"); t.e("  cmp rcx, rsi"); t.e("  jae .Lwf_copied")
        t.e("  mov r8b, [rdi+rcx]"); t.e("  mov [rsp+rcx], r8b")
        t.e("  inc rcx"); t.e("  jmp .Lwf_copy")
        t.label(".Lwf_copied"); t.e("  mov byte ptr [rsp+rcx], 0")
        t.e("  mov rdi, rsp"); t.e("  lea rsi, [rip+.Lmode_wb]")
        t.e("  call _fopen"); t.e("  test rax, rax"); t.e("  jz .Lwf_fail")
        t.e("  mov rbx, rax")
        t.e("  mov rdi, r12"); t.e("  mov rsi, 1"); t.e("  mov rdx, r13")
        t.e("  mov rcx, rbx"); t.e("  call _fwrite")
        t.e("  cmp rax, r13"); t.e("  jne .Lwf_closefail")
        t.e("  mov rdi, rbx"); t.e("  call _fclose")
        t.e("  mov rax, 1"); t.e("  jmp .Lwf_out")
        t.label(".Lwf_closefail")
        t.e("  mov rdi, rbx"); t.e("  call _fclose")
        t.label(".Lwf_fail"); t.e("  xor rax, rax")
        t.label(".Lwf_out")
        t.e("  mov rsp, rbp"); t.e("  pop rbp"); t.e("  pop r13")
        t.e("  pop r12"); t.e("  pop rbx"); t.e("  ret")

    # ------------------------------------------------ Windows x86-64
    def runtime_x86_windows(s):
        t=s.t
        t.comment("runtime: tok_entry (no CRT), Win32 console/file "
                  "I/O, arena, traps")
        if not s.lib:
            t.label("tok_entry")
            t.e("  lea rsp, [rip+__stack_top]")
            t.e("  call __win_init")
            s.e_init_globals()
            t.e("  call tok_main")
            t.e("  mov rcx, rax")
            t.e("  push rbp"); t.e("  mov rbp, rsp"); t.e("  and rsp, -16")
            t.e("  sub rsp, 32"); t.e("  call ExitProcess")
        # __win_init: parse GetCommandLineA into __argc/__argv.
        # Simple rules, stated plainly: split on space/tab, double
        # quotes group (and are stripped), backslash is literal.
        # At most 1024 args, command line copied up to 32767 bytes.
        t.label("__win_init")
        t.e("  push rbx"); t.e("  push r12"); t.e("  push r13")
        t.e("  push rbp"); t.e("  mov rbp, rsp"); t.e("  and rsp, -16")
        t.e("  sub rsp, 32"); t.e("  call GetCommandLineA")
        t.e("  mov rsp, rbp"); t.e("  pop rbp")
        t.e("  mov rsi, rax"); t.e("  lea rdi, [rip+__cmdline_buf]")
        t.e("  xor rcx, rcx")
        t.label(".Lwi_copy")
        t.e("  cmp rcx, 32767"); t.e("  jae .Lwi_copied")
        t.e("  mov al, [rsi+rcx]"); t.e("  mov [rdi+rcx], al")
        t.e("  test al, al"); t.e("  jz .Lwi_copied")
        t.e("  inc rcx"); t.e("  jmp .Lwi_copy")
        t.label(".Lwi_copied")
        t.e("  mov byte ptr [rdi+rcx], 0")
        t.e("  lea rsi, [rip+__cmdline_buf]")   # read ptr
        t.e("  lea rdi, [rip+__cmdline_buf]")   # write ptr (compacts)
        t.e("  lea rbx, [rip+__argv_buf]"); t.e("  xor r12, r12")
        t.label(".Lwi_next")
        t.e("  mov al, [rsi]")
        t.e("  cmp al, 32"); t.e("  je .Lwi_skip")
        t.e("  cmp al, 9"); t.e("  jne .Lwi_tok")
        t.label(".Lwi_skip"); t.e("  inc rsi"); t.e("  jmp .Lwi_next")
        t.label(".Lwi_tok")
        t.e("  test al, al"); t.e("  jz .Lwi_done")
        t.e("  cmp r12, 1024"); t.e("  jae .Lwi_done")
        t.e("  mov [rbx+r12*8], rdi"); t.e("  xor r13, r13")
        t.label(".Lwi_char")
        t.e("  mov al, [rsi]"); t.e("  test al, al"); t.e("  jz .Lwi_endtok")
        t.e("  cmp al, 34"); t.e("  jne .Lwi_notquote")
        t.e("  xor r13, 1"); t.e("  inc rsi"); t.e("  jmp .Lwi_char")
        t.label(".Lwi_notquote")
        t.e("  test r13, r13"); t.e("  jnz .Lwi_keep")
        t.e("  cmp al, 32"); t.e("  je .Lwi_endtok")
        t.e("  cmp al, 9"); t.e("  je .Lwi_endtok")
        t.label(".Lwi_keep")
        t.e("  mov [rdi], al"); t.e("  inc rdi"); t.e("  inc rsi")
        t.e("  jmp .Lwi_char")
        # End of token: test the delimiter BEFORE writing the
        # NUL terminator. Compaction is in place, so when no
        # quotes/spaces were stripped the write ptr rdi has
        # caught up with the read ptr rsi and they point at the
        # same byte; writing the NUL first would overwrite the
        # delimiter and the end-of-string test would then
        # always fire, truncating argv to one entry (first
        # real-Windows run: tokc.exe --version saw no args).
        t.label(".Lwi_endtok")
        t.e("  cmp byte ptr [rsi], 0"); t.e("  je .Lwi_endfinal")
        t.e("  mov byte ptr [rdi], 0"); t.e("  inc rdi"); t.e("  inc r12")
        t.e("  inc rsi"); t.e("  jmp .Lwi_next")
        t.label(".Lwi_endfinal")
        t.e("  mov byte ptr [rdi], 0"); t.e("  inc rdi"); t.e("  inc r12")
        t.label(".Lwi_done")
        t.e("  mov [rip+__argc], r12")
        t.e("  lea rax, [rip+__argv_buf]"); t.e("  mov [rip+__argv], rax")
        t.e("  pop r13"); t.e("  pop r12"); t.e("  pop rbx"); t.e("  ret")
        # __print_str(rax=ptr, rdx=len) via WriteFile(GetStdHandle)
        t.label("__print_str")
        t.e("  push rbx"); t.e("  push r12"); t.e("  push rbp")
        t.e("  mov rbp, rsp"); t.e("  and rsp, -16"); t.e("  sub rsp, 48")
        t.e("  mov rbx, rax"); t.e("  mov r12, rdx")
        t.e("  mov rcx, [rip+__out_fd]"); t.e("  cmp rcx, 2")
        t.e("  je .Lps_err"); t.e("  mov rcx, -11"); t.e("  jmp .Lps_go")
        t.label(".Lps_err"); t.e("  mov rcx, -12")
        t.label(".Lps_go"); t.e("  call GetStdHandle")
        t.e("  mov rcx, rax"); t.e("  mov rdx, rbx"); t.e("  mov r8, r12")
        t.e("  lea r9, [rsp+40]"); t.e("  mov qword ptr [rsp+32], 0")
        t.e("  call WriteFile")
        t.e("  mov rsp, rbp"); t.e("  pop rbp"); t.e("  pop r12")
        t.e("  pop rbx"); t.e("  ret")
        for nm in ("str","i64","bool"):
            t.label(f"__eprint_{nm}")
            t.e("  mov qword ptr [rip+__out_fd], 2")
            t.e(f"  call __print_{nm}")
            t.e("  mov qword ptr [rip+__out_fd], 1")
            t.e("  ret")
        s._x86_print_i64_bool_alloc()
        for name in ("bounds","div0","alloc","arena"):
            t.label(f"__trap_{name}")
            t.e(f"  lea rax, [rip+.Lmsg_{name}]")
            t.e(f"  mov rdx, {len(MSGS[name])}")
            t.e("  call __print_str")
            t.e("  mov ecx, 1")
            t.e("  push rbp"); t.e("  mov rbp, rsp")
            t.e("  and rsp, -16"); t.e("  sub rsp, 32")
            t.e("  call ExitProcess")
        t.comment("host builtins: exit/nargs/arg/readfile/writefile")
        t.label("__exit")
        t.e("  mov rcx, rax")
        t.e("  push rbp"); t.e("  mov rbp, rsp"); t.e("  and rsp, -16")
        t.e("  sub rsp, 32"); t.e("  call ExitProcess")
        s._x86_nargs_arg()
        # __readfile(rax=path,rdx=len) -> rax=ptr rdx=len
        t.label("__readfile")
        t.e("  push rbx"); t.e("  push r12"); t.e("  push r13")
        t.e("  push r14"); t.e("  push rbp"); t.e("  mov rbp, rsp")
        t.e("  and rsp, -16"); t.e("  sub rsp, 1232")
        t.e("  cmp rdx, 1024"); t.e("  jae .Lrf_fail")
        t.e("  xor rcx, rcx")
        t.label(".Lrf_copy"); t.e("  cmp rcx, rdx"); t.e("  jae .Lrf_copied")
        t.e("  mov r8b, [rax+rcx]"); t.e("  mov [rsp+rcx], r8b")
        t.e("  inc rcx"); t.e("  jmp .Lrf_copy")
        t.label(".Lrf_copied"); t.e("  mov byte ptr [rsp+rcx], 0")
        t.e("  lea rcx, [rsp+64]")  # path buf above shadow/stack args
        t.e("  xor rcx, rcx")
        # copy again into the offset buffer (args live at rsp+32..)
        t.label(".Lrf_copy2"); t.e("  cmp rcx, rdx"); t.e("  jae .Lrf_copied2")
        t.e("  mov r8b, [rsp+rcx]"); t.e("  mov [rsp+rcx+64], r8b")
        t.e("  inc rcx"); t.e("  jmp .Lrf_copy2")
        t.label(".Lrf_copied2"); t.e("  mov byte ptr [rsp+rcx+64], 0")
        t.e("  lea rcx, [rsp+64]"); t.e("  mov edx, 2147483648")
        t.e("  mov r8, 1"); t.e("  xor r9, r9")
        t.e("  mov qword ptr [rsp+32], 3")    # OPEN_EXISTING
        t.e("  mov qword ptr [rsp+40], 128")  # FILE_ATTRIBUTE_NORMAL
        t.e("  mov qword ptr [rsp+48], 0")
        t.e("  call CreateFileA")
        t.e("  cmp rax, -1"); t.e("  je .Lrf_fail")
        t.e("  mov rbx, rax")
        t.e("  mov rcx, rbx"); t.e("  lea rdx, [rsp+1152]")
        t.e("  call GetFileSizeEx")
        t.e("  test eax, eax"); t.e("  jz .Lrf_closefail")
        t.e("  mov r12, [rsp+1152]")
        t.e("  cmp r12, 0"); t.e("  jle .Lrf_closefail")
        t.e("  mov rax, r12"); t.e("  call __alloc"); t.e("  mov r13, rax")
        t.e("  xor r14, r14")
        t.label(".Lrf_read"); t.e("  cmp r14, r12"); t.e("  jae .Lrf_done")
        t.e("  mov rcx, rbx"); t.e("  lea rdx, [r13+r14]")
        t.e("  mov r8, r12"); t.e("  sub r8, r14")
        t.e("  lea r9, [rsp+1160]"); t.e("  mov qword ptr [rsp+32], 0")
        t.e("  call ReadFile")
        t.e("  test eax, eax"); t.e("  jz .Lrf_done")
        t.e("  mov eax, [rsp+1160]"); t.e("  test rax, rax")
        t.e("  jle .Lrf_done"); t.e("  add r14, rax"); t.e("  jmp .Lrf_read")
        t.label(".Lrf_done")
        t.e("  mov rcx, rbx"); t.e("  call CloseHandle")
        t.e("  mov rax, r13"); t.e("  mov rdx, r14"); t.e("  jmp .Lrf_out")
        t.label(".Lrf_closefail")
        t.e("  mov rcx, rbx"); t.e("  call CloseHandle")
        t.label(".Lrf_fail"); t.e("  xor rax, rax"); t.e("  xor rdx, rdx")
        t.label(".Lrf_out")
        t.e("  mov rsp, rbp"); t.e("  pop rbp"); t.e("  pop r14")
        t.e("  pop r13"); t.e("  pop r12"); t.e("  pop rbx"); t.e("  ret")
        # __writefile(rdi=path,rsi=len,rdx=data,rcx=len) -> rax bool
        t.label("__writefile")
        t.e("  push rbx"); t.e("  push r12"); t.e("  push r13")
        t.e("  push r14"); t.e("  push rbp"); t.e("  mov rbp, rsp")
        t.e("  and rsp, -16"); t.e("  sub rsp, 1232")
        t.e("  mov r12, rdx"); t.e("  mov r13, rcx"); t.e("  xor r14, r14")
        t.e("  cmp rsi, 1024"); t.e("  jae .Lwf_fail")
        t.e("  xor rcx, rcx")
        t.label(".Lwf_copy"); t.e("  cmp rcx, rsi"); t.e("  jae .Lwf_copied")
        t.e("  mov r8b, [rdi+rcx]"); t.e("  mov [rsp+rcx+64], r8b")
        t.e("  inc rcx"); t.e("  jmp .Lwf_copy")
        t.label(".Lwf_copied"); t.e("  mov byte ptr [rsp+rcx+64], 0")
        t.e("  lea rcx, [rsp+64]"); t.e("  mov edx, 1073741824")
        t.e("  xor r8, r8"); t.e("  xor r9, r9")
        t.e("  mov qword ptr [rsp+32], 2")    # CREATE_ALWAYS
        t.e("  mov qword ptr [rsp+40], 128")
        t.e("  mov qword ptr [rsp+48], 0")
        t.e("  call CreateFileA")
        t.e("  cmp rax, -1"); t.e("  je .Lwf_fail")
        t.e("  mov rbx, rax")
        t.label(".Lwf_write"); t.e("  cmp r14, r13"); t.e("  jae .Lwf_done")
        t.e("  mov rcx, rbx"); t.e("  lea rdx, [r12+r14]")
        t.e("  mov r8, r13"); t.e("  sub r8, r14")
        t.e("  lea r9, [rsp+1160]"); t.e("  mov qword ptr [rsp+32], 0")
        t.e("  call WriteFile")
        t.e("  test eax, eax"); t.e("  jz .Lwf_closefail")
        t.e("  mov eax, [rsp+1160]"); t.e("  test rax, rax")
        t.e("  jle .Lwf_closefail"); t.e("  add r14, rax")
        t.e("  jmp .Lwf_write")
        t.label(".Lwf_done")
        t.e("  mov rcx, rbx"); t.e("  call CloseHandle")
        t.e("  mov rax, 1"); t.e("  jmp .Lwf_out")
        t.label(".Lwf_closefail")
        t.e("  mov rcx, rbx"); t.e("  call CloseHandle")
        t.label(".Lwf_fail"); t.e("  xor rax, rax")
        t.label(".Lwf_out")
        t.e("  mov rsp, rbp"); t.e("  pop rbp"); t.e("  pop r14")
        t.e("  pop r13"); t.e("  pop r12"); t.e("  pop rbx"); t.e("  ret")

    # ------------------------------------------------ macOS arm64
    def runtime_arm64(s):
        t=s.t; text,rodata,bss,data=s.sections()
        t.comment("runtime: _main, libSystem write/stdio, arena, traps")
        if not s.lib:
            t.label("_main")
            t.e("  adrp x2, __argc@PAGE")
            t.e("  add x2, x2, __argc@PAGEOFF")
            t.e("  str x0, [x2]")
            t.e("  adrp x2, __argv@PAGE"); t.e("  add x2, x2, __argv@PAGEOFF")
            t.e("  str x1, [x2]")
            t.e("  mov x28, sp")  # saved for return to libSystem
            t.e("  adrp x2, __stack_top@PAGE")
            t.e("  add x2, x2, __stack_top@PAGEOFF"); t.e("  mov sp, x2")
            s.e_init_globals()
            t.e("  bl tok_main")
            t.e("  mov sp, x28"); t.e("  ret")
        # __print_str(x0=ptr, x1=len) via write(fd,ptr,len)
        t.label("__print_str")
        t.e("  str x30, [sp, #-16]!")
        t.e("  mov x2, x1"); t.e("  mov x1, x0")
        t.e("  adrp x0, __out_fd@PAGE")
        t.e("  ldr x0, [x0, __out_fd@PAGEOFF]")
        t.e("  bl _write")
        t.e("  ldr x30, [sp], #16"); t.e("  ret")
        for nm in ("str","i64","bool"):
            t.label(f"__eprint_{nm}")
            t.e("  str x30, [sp, #-16]!")
            t.e("  adrp x2, __out_fd@PAGE")
            t.e("  add x2, x2, __out_fd@PAGEOFF")
            t.e("  mov x3, #2"); t.e("  str x3, [x2]")
            t.e(f"  bl __print_{nm}")
            t.e("  adrp x2, __out_fd@PAGE")
            t.e("  add x2, x2, __out_fd@PAGEOFF")
            t.e("  mov x3, #1"); t.e("  str x3, [x2]")
            t.e("  ldr x30, [sp], #16"); t.e("  ret")
        t.label("__print_i64")
        t.e("  stp x29, x30, [sp, #-112]!"); t.e("  mov x29, sp")
        t.e("  str x19, [x29, #16]"); t.e("  str x20, [x29, #24]")
        t.e("  mov x19, x0"); t.e("  add x20, x29, #80")
        t.e("  cmp x19, #0"); t.e("  b.ge .Lpi_pos")
        t.e("  adrp x0, .Lminus@PAGE"); t.e("  add x0, x0, .Lminus@PAGEOFF")
        t.e("  mov x1, #1"); t.e("  bl __print_str")
        t.e("  neg x19, x19")
        t.label(".Lpi_pos")
        t.e("  cbnz x19, .Lpi_loop")
        t.e("  sub x20, x20, #1"); t.e("  mov w3, #48")
        t.e("  strb w3, [x20]"); t.e("  b .Lpi_out")
        t.label(".Lpi_loop"); t.e("  cbz x19, .Lpi_out")
        t.e("  mov x3, #10"); t.e("  udiv x4, x19, x3")
        t.e("  msub x5, x4, x3, x19"); t.e("  add x5, x5, #48")
        t.e("  sub x20, x20, #1"); t.e("  strb w5, [x20]")
        t.e("  mov x19, x4"); t.e("  b .Lpi_loop")
        t.label(".Lpi_out")
        t.e("  mov x0, x20"); t.e("  add x1, x29, #80")
        t.e("  sub x1, x1, x20"); t.e("  bl __print_str")
        t.e("  ldr x19, [x29, #16]"); t.e("  ldr x20, [x29, #24]")
        t.e("  ldp x29, x30, [sp], #112"); t.e("  ret")
        t.e(rodata); t.label(".Lminus"); t.e("  .byte 45")
        t.e(text)
        t.label("__print_bool")
        t.e("  cbz x0, .Lpb_f")
        t.e("  adrp x0, .Lmsg_true@PAGE")
        t.e("  add x0, x0, .Lmsg_true@PAGEOFF"); t.e("  mov x1, #4")
        t.e("  b __print_str")
        t.label(".Lpb_f")
        t.e("  adrp x0, .Lmsg_false@PAGE")
        t.e("  add x0, x0, .Lmsg_false@PAGEOFF"); t.e("  mov x1, #5")
        t.e("  b __print_str")
        t.label("__alloc")
        t.e("  cmp x0, #0"); t.e("  b.lt __trap_alloc")
        t.e("  add x0, x0, #15"); t.e("  and x0, x0, #-16")
        t.e("  adrp x2, __arena_ptr@PAGE")
        t.e("  add x2, x2, __arena_ptr@PAGEOFF")
        t.e("  ldr x3, [x2]"); t.e("  add x4, x3, x0")
        t.e("  adrp x5, __arena_end@PAGE")
        t.e("  add x5, x5, __arena_end@PAGEOFF")
        t.e("  cmp x4, x5"); t.e("  b.hi __trap_alloc")
        t.e("  str x4, [x2]"); t.e("  mov x0, x3"); t.e("  ret")
        t.label("__arena_mark")
        t.e("  adrp x2, __arena_ptr@PAGE")
        t.e("  ldr x0, [x2, __arena_ptr@PAGEOFF]")
        t.e("  adrp x2, __arena@PAGE"); t.e("  add x2, x2, __arena@PAGEOFF")
        t.e("  sub x0, x0, x2"); t.e("  ret")
        t.label("__arena_reset")
        t.e("  cmp x0, #0"); t.e("  b.lt __trap_arena")
        t.e("  adrp x2, __arena@PAGE"); t.e("  add x2, x2, __arena@PAGEOFF")
        t.e("  add x3, x2, x0")
        t.e("  adrp x2, __arena_ptr@PAGE")
        t.e("  add x2, x2, __arena_ptr@PAGEOFF")
        t.e("  ldr x4, [x2]"); t.e("  cmp x3, x4"); t.e("  b.hi __trap_arena")
        t.e("  str x3, [x2]"); t.e("  ret")
        for name in ("bounds","div0","alloc","arena"):
            t.label(f"__trap_{name}")
            t.e("  str x30, [sp, #-16]!")
            t.e(f"  adrp x0, .Lmsg_{name}@PAGE")
            t.e(f"  add x0, x0, .Lmsg_{name}@PAGEOFF")
            t.e(f"  mov x1, #{len(MSGS[name])}")
            t.e("  bl __print_str")
            t.e("  mov x0, #1"); t.e("  bl _exit")
        t.comment("host builtins: exit/nargs/arg/readfile/writefile")
        t.label("__exit"); t.e("  b _exit")
        t.label("__nargs")
        t.e("  adrp x2, __argc@PAGE"); t.e("  ldr x0, [x2, __argc@PAGEOFF]")
        t.e("  ret")
        t.label("__arg")
        t.e("  adrp x2, __argc@PAGE"); t.e("  ldr x3, [x2, __argc@PAGEOFF]")
        t.e("  cmp x0, x3"); t.e("  b.hs .Larg_empty")
        t.e("  adrp x2, __argv@PAGE"); t.e("  ldr x2, [x2, __argv@PAGEOFF]")
        t.e("  ldr x0, [x2, x0, lsl #3]"); t.e("  mov x1, #0")
        t.label(".Larg_len"); t.e("  ldrb w3, [x0, x1]")
        t.e("  cbz w3, .Larg_done"); t.e("  add x1, x1, #1")
        t.e("  b .Larg_len")
        t.label(".Larg_done"); t.e("  ret")
        t.label(".Larg_empty")
        t.e("  mov x0, #0"); t.e("  mov x1, #0"); t.e("  ret")
        # __readfile(x0=path,x1=len) via stdio
        t.label("__readfile")
        t.e("  stp x29, x30, [sp, #-16]!"); t.e("  mov x29, sp")
        t.e("  sub sp, sp, #1232")
        t.e("  str x19, [sp, #1168]"); t.e("  str x20, [sp, #1176]")
        t.e("  str x21, [sp, #1184]"); t.e("  str x22, [sp, #1192]")
        t.e("  cmp x1, #1024"); t.e("  b.hs .Lrf_fail")
        t.e("  mov x2, #0")
        t.label(".Lrf_copy"); t.e("  cmp x2, x1"); t.e("  b.hs .Lrf_copied")
        t.e("  ldrb w3, [x0, x2]"); t.e("  strb w3, [sp, x2]")
        t.e("  add x2, x2, #1"); t.e("  b .Lrf_copy")
        t.label(".Lrf_copied"); t.e("  strb wzr, [sp, x2]")
        t.e("  mov x0, sp")
        t.e("  adrp x1, .Lmode_rb@PAGE")
        t.e("  add x1, x1, .Lmode_rb@PAGEOFF")
        t.e("  bl _fopen"); t.e("  cbz x0, .Lrf_fail")
        t.e("  mov x19, x0")
        t.e("  mov x0, x19"); t.e("  mov x1, #0"); t.e("  mov x2, #2")
        t.e("  bl _fseek")
        t.e("  mov x0, x19"); t.e("  bl _ftell")
        t.e("  mov x20, x0"); t.e("  cmp x20, #0"); t.e("  b.le .Lrf_closefail")
        t.e("  mov x0, x20"); t.e("  bl __alloc"); t.e("  mov x21, x0")
        t.e("  mov x0, x19"); t.e("  mov x1, #0"); t.e("  mov x2, #0")
        t.e("  bl _fseek")
        t.e("  mov x0, x21"); t.e("  mov x1, #1"); t.e("  mov x2, x20")
        t.e("  mov x3, x19"); t.e("  bl _fread"); t.e("  mov x22, x0")
        t.e("  mov x0, x19"); t.e("  bl _fclose")
        t.e("  mov x0, x21"); t.e("  mov x1, x22"); t.e("  b .Lrf_out")
        t.label(".Lrf_closefail")
        t.e("  mov x0, x19"); t.e("  bl _fclose")
        t.label(".Lrf_fail"); t.e("  mov x0, #0"); t.e("  mov x1, #0")
        t.label(".Lrf_out")
        t.e("  ldr x19, [sp, #1168]"); t.e("  ldr x20, [sp, #1176]")
        t.e("  ldr x21, [sp, #1184]"); t.e("  ldr x22, [sp, #1192]")
        t.e("  mov sp, x29"); t.e("  ldp x29, x30, [sp], #16")
        t.e("  ret")
        # __writefile(x0=path,x1=len,x2=data,x3=len) -> x0 bool
        t.label("__writefile")
        t.e("  stp x29, x30, [sp, #-16]!"); t.e("  mov x29, sp")
        t.e("  sub sp, sp, #1232")
        t.e("  str x19, [sp, #1168]"); t.e("  str x20, [sp, #1176]")
        t.e("  str x21, [sp, #1184]")
        t.e("  mov x20, x2"); t.e("  mov x21, x3")
        t.e("  cmp x1, #1024"); t.e("  b.hs .Lwf_fail")
        t.e("  mov x2, #0")
        t.label(".Lwf_copy"); t.e("  cmp x2, x1"); t.e("  b.hs .Lwf_copied")
        t.e("  ldrb w3, [x0, x2]"); t.e("  strb w3, [sp, x2]")
        t.e("  add x2, x2, #1"); t.e("  b .Lwf_copy")
        t.label(".Lwf_copied"); t.e("  strb wzr, [sp, x2]")
        t.e("  mov x0, sp")
        t.e("  adrp x1, .Lmode_wb@PAGE")
        t.e("  add x1, x1, .Lmode_wb@PAGEOFF")
        t.e("  bl _fopen"); t.e("  cbz x0, .Lwf_fail")
        t.e("  mov x19, x0")
        t.e("  mov x0, x20"); t.e("  mov x1, #1"); t.e("  mov x2, x21")
        t.e("  mov x3, x19"); t.e("  bl _fwrite")
        t.e("  cmp x0, x21"); t.e("  b.ne .Lwf_closefail")
        t.e("  mov x0, x19"); t.e("  bl _fclose")
        t.e("  mov x0, #1"); t.e("  b .Lwf_out")
        t.label(".Lwf_closefail")
        t.e("  mov x0, x19"); t.e("  bl _fclose")
        t.label(".Lwf_fail"); t.e("  mov x0, #0")
        t.label(".Lwf_out")
        t.e("  ldr x19, [sp, #1168]"); t.e("  ldr x20, [sp, #1176]")
        t.e("  ldr x21, [sp, #1184]")
        t.e("  mov sp, x29"); t.e("  ldp x29, x30, [sp], #16")
        t.e("  ret")
        t.e(rodata)
        t.label(".Lmode_rb"); t.e("  .byte 114,98,0")
        t.label(".Lmode_wb"); t.e("  .byte 119,98,0")
        t.e(text)


# ---------------------------------------------------------------- wasm
# Tok -> WebAssembly backend (docs/WASM.md). Both compilers emit
# byte-identical modules: this class and the w_* code in tokc.tok
# are the same algorithm. No optimiser, no dead-code elimination.
# Values: i64/i32/u8/bool in wasm i64 (canonical extension as
# native), f64 in wasm f64, slice as (ptr,len) i64 pair,
# aggregate as i64 pointer copied at value boundaries.
# Two passes over the bodies: pass 1 interns strings/float
# literals and measures scratch/shadow use (emission suppressed),
# layout is computed, pass 2 emits the real bytes.

def _uleb(n):
    out=bytearray()
    while True:
        b=n&0x7f; n>>=7
        if n: out.append(b|0x80)
        else: out.append(b); return bytes(out)

def _sleb(n):
    out=bytearray()
    while True:
        b=n&0x7f; n>>=7
        if (n==0 and not b&0x40) or (n==-1 and b&0x40):
            out.append(b); return bytes(out)
        out.append(b|0x80)

def _wname(b):
    if isinstance(b,str): b=b.encode()
    return _uleb(len(b))+b

def _wsection(sid,payload):
    return bytes([sid])+_uleb(len(payload))+payload

def _wvec(items):
    return _uleb(len(items))+b"".join(items)

_WVT={"i64":0x7e,"f64":0x7c,"i32":0x7f}
# runtime imports, fixed order (docs/WASM.md host contract)
_WIMPORTS=[
    ("__tok_write",["i64","i64","i64"],[]),
    ("__tok_exit",["i64"],[]),
    ("__tok_f64_parse",["i64","i64"],["f64"]),
    ("__tok_file_size",["i64","i64"],["i64"]),
    ("__tok_read_file",["i64","i64","i64","i64"],["i64"]),
    ("__tok_write_file",["i64","i64","i64","i64"],["i64"]),
    ("__tok_nargs",[],["i64"]),
    ("__tok_arg_len",["i64"],["i64"]),
    ("__tok_arg_copy",["i64","i64"],[]),
]
# WASI imports for --target wasm-wasi, fixed order: the env
# runtime contract above is implemented by in-module wrapper
# functions on top of these (docs/WASM.md). path_open takes
# (fd, dirflags, path, path_len, oflags, rights_base,
# rights_inheriting, fdflags, opened_fd_ptr).
_WASI_IMPORTS=[
    ("fd_write",["i32","i32","i32","i32"],["i32"]),
    ("proc_exit",["i32"],[]),
    ("args_sizes_get",["i32","i32"],["i32"]),
    ("args_get",["i32","i32"],["i32"]),
    ("path_open",["i32","i32","i32","i32","i32","i64","i64",
                  "i32","i32"],["i32"]),
    ("fd_read",["i32","i32","i32","i32"],["i32"]),
    ("fd_close",["i32"],["i32"]),
    ("fd_seek",["i32","i64","i32","i32"],["i32"]),
]
_WMSGS=[b"trap: index out of bounds\n",
        b"trap: division by zero\n",
        b"trap: arena exhausted\n",
        b"trap: bad arena mark\n",
        b"trap: stack overflow\n"]
_WSCRATCH_I=24
_WSCRATCH_F=8
_WSTACK=131072

class WasmTarget(Target):
    name="wasm"; arch="wasm"; os="wasm"
    argregs=[None]*64

class WasmGen:
    def __init__(s,fns,lib=False,arena_mib=64,closures=None,
                 wrappers=None,fn_sig_order=None,wasi=False):
        s.wasi=wasi
        s.fn_sig_order=list(fn_sig_order or [])
        s.closures=closures or {}
        s.wrappers=wrappers or {}
        s.all_fns=fns
        s.lib=lib; s.arena_mib=arena_mib
        s.types=build_types(fns)
        s.fn_list=[f for f in fns if f[0]=="fn"]
        s.fns={f[2]:f for f in s.fn_list}
        s.globals=[f for f in fns if f[0]=="global"]
        s.global_types={}
        s.scopes=[]
        # type_of memo by node identity (like float_slots):
        # a node always sits in the same lexical scope, and
        # expr() asks for subtree types at every level, so
        # without this a long operator chain is O(n^2)
        s._type_cache={}
        for g in s.globals:
            ty=s.type_of(g[3])
            s.global_types[g[2]]="i64" if ty=="int" else ty
        s.pool=bytearray(); s.pool_map={}
        s.float_slots={}; s.float_texts=[]
        s.emit_on=False; s.body=bytearray(); s.depth=0
        s.frame_sizes={}; s.scratch_max={}
        s.float_base=0; s.global_addr={}; s.stack_base=0
        s.stack_top=0; s.arena_base=0; s.arena_end=0
        s._index_functions()

    # ---- signatures / function indices
    def words(s,params):
        out=[]
        for _,pt in params:
            if is_fat(pt): out+=["i64","i64"]
            elif pt=="f64": out.append("f64")
            else: out.append("i64")
        return out
    def fn_sig(s,f):
        params=s.words(f[3])
        if is_agg(f[4],s.types):
            return (["i64"]+params,[])
        if is_fat(f[4]): return (params,["i64","i64"])
        if f[4]=="void": return (params,[])
        if f[4]=="f64": return (params,["f64"])
        return (params,["i64"])
    def export_sig(s,f):
        params=s.words(f[3])
        if f[4]=="void": return (params,[])
        if f[4]=="f64": return (params,["f64"])
        return (params,["i64"])
    def _index_functions(s):
        # imports: runtime set (env contract, or the WASI set
        # the wrapper functions build on), then extern fns in
        # decl order (always env.<name>)
        if s.wasi:
            s.imports=list(_WASI_IMPORTS)
            s.import_modules=["wasi_snapshot_preview1"]*len(s.imports)
        else:
            s.imports=list(_WIMPORTS)
            s.import_modules=["env"]*len(s.imports)
        s.extern_index={}
        runtime_names={n for n,_,_ in _WIMPORTS}
        for f in s.fn_list:
            if f[6] is None:
                if f[2] in runtime_names:
                    raise Err(f"extern fn {f[2]} clashes with the "
                              f"wasm runtime import of that name",f[1])
                s.extern_index[f[2]]=len(s.imports)
                params=s.words(f[3])
                if f[4]=="void": res=[]
                elif f[4]=="f64": res=["f64"]
                else: res=["i64"]
                s.imports.append((f[2],params,res))
                s.import_modules.append("env")
        if s.arena_mib>1024:
            raise Err("--arena-mib over 1024 does not fit wasm32 "
                      "linear memory")
        for f in s.fn_list:
            if len(f)>7 and f[7]:
                if f[2]=="memory" or (f[2]=="_start" and not s.lib):
                    raise Err(f"export fn {f[2]} clashes with a "
                              f"wasm module export",f[1])
        # defined functions, in index order
        s.defined=[]  # (kind, fn-or-None, name, sig)
        s.defined.append(("init",None,"__init_globals",([],[])))
        s.fn_index={}
        for f in s.fn_list:
            if f[6] is not None:
                s.fn_index[f[2]]=len(s.imports)+len(s.defined)
                nm="tok_main" if f[2]=="main" else f[2]
                s.defined.append(("fn",f,nm,s.fn_sig(f)))
        s.wrapper_index={}
        for f in s.fn_list:
            if len(f)>7 and f[7]:
                s.wrapper_index[f[2]]=len(s.imports)+len(s.defined)
                s.defined.append(("export",f,f[2],s.export_sig(f)))
        s.main_index=None; s.start_index=None
        if not s.lib:
            s.main_index=len(s.imports)+len(s.defined)
            s.defined.append(("mainwrap",None,"main",([],["i64"])))
            s.start_index=len(s.imports)+len(s.defined)
            s.defined.append(("start",None,"_start",([],[])))
        s.tok_init_index=len(s.imports)+len(s.defined)
        s.defined.append(("tok_init",None,"tok_init",([],["i64"])))
        s.helper_index={}
        for nm,sig in (("__alloc",(["i64"],["i64"])),
                       ("__trap",(["i64"],[])),
                       ("__print_i64",(["i64","i64"],[])),
                       ("__arena_mark",([],["i64"])),
                       ("__arena_reset",(["i64"],[])),
                       ("__readfile",(["i64","i64"],["i64","i64"]))):
            s.helper_index[nm]=len(s.imports)+len(s.defined)
            s.defined.append(("helper",None,nm,sig))
        # wasm-wasi: wrappers implementing the env runtime
        # contract (in _WIMPORTS order) over the WASI imports,
        # then the lazy argv fetch they share
        s.rt_index=[]
        s.ensure_index=None
        if s.wasi:
            for nm,pp,rr in _WIMPORTS:
                s.rt_index.append(len(s.imports)+len(s.defined))
                s.defined.append(("wasi",None,nm,(pp,rr)))
            s.ensure_index=len(s.imports)+len(s.defined)
            s.defined.append(("wasi",None,"__wasi_ensure_args",
                              ([],[])))
        # fn values: code word is a table index (the wasm
        # function index); call_indirect needs the indirect
        # signature (sret?, env, args...) in the type section
        s.indirect_sigs={}
        def note_ty(ft):
            if True:
                if ft in s.indirect_sigs: return
                pts,ret,_=fn_sig(ft)
                params=s.words([(None,pt) for pt in pts])
                if is_agg(ret,s.types):
                    sig=(["i64","i64"]+params,[])
                elif is_fat(ret):
                    sig=(["i64"]+params,["i64","i64"])
                elif ret=="void":
                    sig=(["i64"]+params,[])
                elif ret=="f64":
                    sig=(["i64"]+params,["f64"])
                else:
                    sig=(["i64"]+params,["i64"])
                s.indirect_sigs[ft]=sig
        # intern order, matching tokc.tok's signature table:
        # parsed fn types first (nested before outer), then
        # closure/wrapper signatures in checking order
        for ft in s.fn_sig_order: note_ty(ft)
        s.needs_table=bool(s.indirect_sigs)
        # type section order: imports, defined, indirect (dedup)
        s.sigs=[]
        for _,pp,rr in s.imports:
            if (pp,rr) not in s.sigs: s.sigs.append((pp,rr))
        for _,_,_,sig in s.defined:
            if sig not in s.sigs: s.sigs.append(sig)
        for sig in s.indirect_sigs.values():
            if sig not in s.sigs: s.sigs.append(sig)

    def esize(s,ty): return type_size(ty,s.types)
    def lookup_ty(s,name):
        for sc in reversed(s.scopes):
            if name in sc: return sc[name][1]
        return s.global_types[name]
    def type_of(s,e):
        r=s._type_cache.get(id(e))
        if r is None:
            r=s._type_of(e)
            s._type_cache[id(e)]=r
        return r
    def _type_of(s,e):
        tag=e[0]
        if tag=="int": return "int"
        if tag=="float": return "f64"
        if tag=="char": return "u8"
        if tag=="str": return "[]u8"
        if tag=="bool": return "bool"
        if tag=="var":
            if s._is_var(e[2]): return s.lookup_ty(e[2])
            f=s.fns[s.wrappers[e[2]]]
            return fn_type([pt for _,pt in f[3][1:]],f[4],f[5])
        if tag=="closure": return s.closures[e[2]]["ty"]
        if tag=="icall": return fn_sig(s.type_of(e[2]))[1]
        if tag=="array":
            if not e[2]: return e[3][0] or "[]i64"
            t=s.type_of(e[2][0])
            return "[]"+("i64" if t=="int" else t)
        if tag=="index": return elem(s.type_of(e[2]))
        if tag=="field":
            if e[2][0]=="var" and e[2][2] in s.types and \
               not s._is_var(e[2][2]):
                return e[2][2]
            bt=s.type_of(e[2])
            return dict(s.types[bt]["members"])[e[3]]
        if tag=="dotcall":
            if e[2][0]=="var" and e[2][2] in s.types and \
               not s._is_var(e[2][2]):
                return e[2][2]
            return fn_sig(s.type_of(
                ("field",e[1],e[2],e[3])))[1]
        if tag=="structlit": return e[2]
        if tag=="try": return result_inner(s.type_of(e[2]))
        if tag=="match":
            st=s.type_of(e[2])
            variants=dict(s.types[st]["members"]) \
                if st in s.types else {}
            result=None
            for arm in e[3]:
                if arm[3]: continue
                s.scopes.append({})
                if arm[1] is not None:
                    if is_result(st):
                        pty=result_inner(st) if arm[0]=="Ok" else "i64"
                    else:
                        pty=variants.get(arm[0],"i64")
                    s.scopes[-1][arm[1]]=(-1,pty)
                t=s.type_of(arm[2])
                s.scopes.pop()
                if result is None: result=t
                elif result=="int" and t!="int": result=t
            if result is None or result=="int": return "i64"
            return result
        if tag=="un":
            return "bool" if e[2]=="!" else s.type_of(e[3])
        if tag=="bin":
            if e[2] in ("&&","||","==","!=","<","<=",">",">="):
                return "bool"
            lt,rt=s.type_of(e[3]),s.type_of(e[4])
            ty=rt if lt=="int" else lt
            return "i64" if ty=="int" else ty
        if tag=="call":
            name=e[2]
            if name in INTS or name=="f64": return name
            if name in MATH1 and name not in s.fns: return "f64"
            if name in ("len","addr","arena_mark","nargs"):
                return "i64"
            if name=="alloc": return "[]"+e[3][0][2]
            if name in ("print","eprint","exit","arena_reset"):
                return "void"
            if name in ("readfile","arg"): return "[]u8"
            if name=="tryreadfile": return "![]u8"
            if name=="trywritefile": return "!bool"
            if name=="writefile": return "bool"
            if name=="sub": return s.type_of(e[3][0])
            if s._is_var(name):
                ty=s.lookup_ty(name)
                if is_fn(ty): return fn_sig(ty)[1]
            return s.fns[name][4]
        return "i64"
    def _is_var(s,name):
        for sc in reversed(s.scopes):
            if name in sc: return True
        return name in s.global_types

    # ---- layout + module assembly
    def _layout(s):
        addr=4096+len(s.pool)
        addr=(addr+7)//8*8
        s.float_base=addr; addr+=8*len(s.float_texts)
        addr=(addr+7)//8*8
        for g in s.globals:
            gt=s.global_types[g[2]]
            addr=(addr+7)//8*8
            s.global_addr[g[2]]=addr
            addr+=max(16,(s.esize(gt)+7)//8*8)
        addr=(addr+15)//16*16
        s.stack_base=addr; s.stack_top=addr+_WSTACK
        s.arena_base=s.stack_top
        s.arena_end=s.arena_base+s.arena_mib*1048576
    def generate(s):
        s.emit_on=False
        s._gen_all()
        s._layout()
        s.emit_on=True
        bodies=s._gen_all()
        # type section: sigs precomputed in _index_functions
        # (imports, defined, indirect; deduped)
        sigs=s.sigs
        def sig_idx(sig):
            return sigs.index(sig)
        import_types=[sig_idx((p,r)) for _,p,r in s.imports]
        defined_types=[sig_idx(sig) for _,_,_,sig in s.defined]
        type_sec=_wvec([b"\x60"+_wvec([bytes([_WVT[t]]) for t in p])
                        +_wvec([bytes([_WVT[t]]) for t in r])
                        for p,r in sigs])
        import_sec=_wvec([_wname(mod)+_wname(nm)+b"\x00"
                          +_uleb(ti)
                          for mod,(nm,_,_),ti in zip(
                              s.import_modules,s.imports,
                              import_types)])
        func_sec=_wvec([_uleb(ti) for ti in defined_types])
        init_pages=(s.arena_base+65536+65535)//65536
        max_pages=(s.arena_end+65535)//65536
        mem_sec=_wvec([b"\x01"+_uleb(init_pages)+_uleb(max_pages)])
        # globals: shadow sp, arena ptr, tok_init done flag;
        # wasm-wasi adds argv_ptr, argc (both 0 until the
        # first nargs/arg call fetches them)
        glob_vals=(s.stack_base,s.arena_base,0) \
            +((0,0) if s.wasi else ())
        glob_sec=_wvec([bytes([0x7f,0x01])+b"\x41"+_sleb(v)+b"\x0b"
                        for v in glob_vals])
        exports=[_wname("memory")+b"\x02"+_uleb(0),
                 _wname("tok_init")+b"\x00"+_uleb(s.tok_init_index)]
        for f in s.fn_list:
            if len(f)>7 and f[7]:
                exports.append(_wname(f[2])+b"\x00"
                               +_uleb(s.wrapper_index[f[2]]))
        if not s.lib:
            exports.append(_wname("main")+b"\x00"
                           +_uleb(s.main_index))
            exports.append(_wname("_start")+b"\x00"
                           +_uleb(s.start_index))
        export_sec=_wvec(exports)
        code_items=[]
        for locals_list,body in bodies:
            decls=[]
            for t in locals_list:
                if decls and decls[-1][1]==t: decls[-1][0]+=1
                else: decls.append([1,t])
            code=_wvec([_uleb(n)+bytes([_WVT[t]])
                        for n,t in decls])+body+b"\x0b"
            code_items.append(_uleb(len(code))+code)
        code_sec=_wvec(code_items)
        if s.pool:
            data_sec=_wvec([b"\x00\x41"+_sleb(4096)
                            +b"\x0b"+_uleb(len(s.pool))
                            +bytes(s.pool)])
        else:
            data_sec=_wvec([])
        names=[nm for nm,_,_ in s.imports] \
            +[nm for _,_,nm,_ in s.defined]
        name_sub=b"\x01"+_uleb(len(_wvec(
            [_uleb(i)+_wname(nm) for i,nm in enumerate(names)]))) \
            +_wvec([_uleb(i)+_wname(nm)
                    for i,nm in enumerate(names)])
        name_sec=_wname("name")+name_sub
        table_sec=elem_sec=b""
        if s.needs_table:
            total=len(s.imports)+len(s.defined)
            # one funcref table; element segment puts function i
            # at index i, so a fn value's code word is simply
            # its wasm function index
            table_sec=_wsection(4,_wvec(
                [b"\x70\x00"+_uleb(total)]))
            elem_sec=_wsection(9,_wvec(
                [b"\x00\x41"+_sleb(0)+b"\x0b"
                 +_wvec([_uleb(i) for i in range(total)])]))
        return (b"\x00asm\x01\x00\x00\x00"
                +_wsection(1,type_sec)+_wsection(2,import_sec)
                +_wsection(3,func_sec)+table_sec
                +_wsection(5,mem_sec)
                +_wsection(6,glob_sec)+_wsection(7,export_sec)
                +elem_sec
                +_wsection(10,code_sec)+_wsection(11,data_sec)
                +_wsection(0,name_sec))

    # ---- emission primitives (suppressed in pass 1)
    def e(s,*bs):
        if s.emit_on: s.body+=bytes(bs)
    def eu(s,n):
        if s.emit_on: s.body+=_uleb(n)
    def es(s,n):
        if s.emit_on: s.body+=_sleb(n)
    def const_i64(s,v):
        v=((v+2**63)%2**64)-2**63
        s.e(0x42); s.es(v)
    def const_i32(s,v):
        s.e(0x41); s.es(v)
    def get_local(s,i): s.e(0x20); s.eu(i)
    def set_local(s,i): s.e(0x21); s.eu(i)
    def get_global(s,i): s.e(0x23); s.eu(i)
    def set_global(s,i): s.e(0x24); s.eu(i)
    def call_idx(s,i): s.e(0x10); s.eu(i)
    def call_rt(s,i):
        # env runtime contract entry i (_WIMPORTS order): the
        # import itself, or its WASI wrapper on wasm-wasi
        s.call_idx(s.rt_index[i] if s.wasi else i)
    def drop(s): s.e(0x1a)
    def wrap_i32(s): s.e(0xa7)          # i32.wrap_i64
    def extend_u(s): s.e(0xad)          # i64.extend_i32_u
    def memarg(s,align,off):
        s.eu(align); s.eu(off)
    def intern(s,b):
        if b not in s.pool_map:
            s.pool_map[b]=len(s.pool)
            s.pool+=b if b else b"\x00"
        return s.pool_map[b]
    def push_str(s,b):
        off=s.intern(b)
        s.const_i64(4096+off); s.const_i64(len(b))
    def push_temp(s,off):
        s.get_local(s.frame_base)
        if off: s.const_i64(off); s.e(0x7c)   # i64.add
    def trap_if(s,code):
        # condition (i32) on stack
        s.e(0x04,0x40); s.depth+=1
        s.const_i64(code); s.call_idx(s.helper_index["__trap"])
        s.e(0x00)                              # unreachable
        s.e(0x0b); s.depth-=1
    def wrap_ty(s,ty):
        if ty=="u8" or ty=="bool":
            s.const_i64(255 if ty=="u8" else 1); s.e(0x83)
        elif ty=="i32":
            s.const_i64(32); s.e(0x86)         # i64.shl
            s.const_i64(32); s.e(0x87)         # i64.shr_s

    # ---- per-function context
    def begin_fn(s,index,nparams,ret_ty):
        s.body=bytearray(); s.depth=0; s.loops=[]
        s.cur_index=index; s.nparams=nparams; s.ret_ty=ret_ty
        s.frame_base=nparams
        reserve=s.scratch_max.get(index,(_WSCRATCH_I,_WSCRATCH_F))
        s.reserve_i,s.reserve_f=reserve
        s.scratch_i_n=0; s.scratch_f_n=0
        s.scratch_i_max=0; s.scratch_f_max=0
        s.decl_locals=[]
        s.local_base=nparams+1+s.reserve_i+s.reserve_f
        s.shadow_next=0
        s.scopes=[{}]
    def finish_fn(s):
        frame=(s.shadow_next+15)//16*16
        if frame>_WSTACK:
            raise Err("aggregate frame over the wasm shadow "
                      "stack (128 KiB)")
        s.frame_sizes[s.cur_index]=frame
        s.scratch_max[s.cur_index]=(s.scratch_i_max,
                                    s.scratch_f_max)
        body=bytearray()
        if frame:
            saved=s.body; s.body=bytearray()
            s.get_global(0); s.extend_u()
            s.set_local(s.frame_base)
            s.get_global(0); s.const_i32(frame); s.e(0x6a)
            s.set_global(0)
            s.get_global(0); s.const_i32(s.stack_top)
            s.e(0x4b)                          # i32.gt_u
            s.trap_if(4)
            body=s.body; s.body=saved
        body+=s.body
        # fallthrough
        s.body=body
        s.restore_sp()
        if s.ret_ty!="void":
            s.e(0x00)                          # unreachable
        locals_list=(["i64"]+["i64"]*s.scratch_i_max
                     +["f64"]*s.scratch_f_max+s.decl_locals)
        return (locals_list,bytes(s.body))
    def restore_sp(s):
        if s.frame_sizes.get(s.cur_index,1):
            s.get_local(s.frame_base); s.wrap_i32()
            s.set_global(0)
    def scratch_i(s):
        if s.scratch_i_n>=_WSCRATCH_I:
            raise Err("expression nested too deeply for wasm "
                      "scratch locals")
        i=s.nparams+1+s.scratch_i_n
        s.scratch_i_n+=1
        s.scratch_i_max=max(s.scratch_i_max,s.scratch_i_n)
        return i
    def release_i(s,n=1): s.scratch_i_n-=n
    def scratch_f(s):
        if s.scratch_f_n>=_WSCRATCH_F:
            raise Err("expression nested too deeply for wasm "
                      "scratch locals")
        i=s.nparams+1+s.reserve_i+s.scratch_f_n
        s.scratch_f_n+=1
        s.scratch_f_max=max(s.scratch_f_max,s.scratch_f_n)
        return i
    def release_f(s,n=1): s.scratch_f_n-=n
    def alloc_local(s,ty):
        i=s.local_base+len(s.decl_locals)
        if is_fat(ty): s.decl_locals+=["i64","i64"]
        elif ty=="f64": s.decl_locals.append("f64")
        else: s.decl_locals.append("i64")
        return i
    def shadow_alloc(s,size):
        off=s.shadow_next
        s.shadow_next+=(size+7)//8*8
        return off
    def lookup_local(s,name):
        for sc in reversed(s.scopes):
            if name in sc: return sc[name]
        return None

    # ---- memory value transfer
    def load_at(s,ty,off=0):
        # address (i64) on stack -> value
        if is_agg(ty,s.types):
            if off: s.const_i64(off); s.e(0x7c)
            return
        if is_fat(ty):
            a=s.scratch_i(); s.set_local(a)
            s.get_local(a)
            if off: s.const_i64(off); s.e(0x7c)
            s.wrap_i32(); s.e(0x29); s.memarg(3,0)
            s.get_local(a)
            if off: s.const_i64(off); s.e(0x7c)
            s.wrap_i32(); s.e(0x29); s.memarg(3,8)
            s.release_i()
            return
        s.wrap_i32()
        if ty=="f64": s.e(0x2b); s.memarg(3,off)
        elif ty=="i32": s.e(0x34); s.memarg(2,off)
        elif ty in ("u8","bool"): s.e(0x31); s.memarg(0,off)
        else: s.e(0x29); s.memarg(3,off)
    def copy_mem(s,dst_local,src_local,size):
        s.get_local(dst_local); s.wrap_i32()
        s.get_local(src_local); s.wrap_i32()
        s.const_i32(size)
        s.e(0xfc,0x0a,0x00,0x00)               # memory.copy
    def zero_temp(s,off,size):
        s.push_temp(off); s.wrap_i32()
        s.const_i32(0); s.const_i32(size)
        s.e(0xfc,0x0b,0x00)                    # memory.fill
    def store_at_addr(s,addr_local,ty):
        # value on stack; store at address held in addr_local
        if is_agg(ty,s.types):
            src=s.scratch_i(); s.set_local(src)
            s.copy_mem(addr_local,src,s.esize(ty))
            s.release_i(); return
        if is_fat(ty):
            ln=s.scratch_i(); pt=s.scratch_i()
            s.set_local(ln); s.set_local(pt)
            s.get_local(addr_local); s.wrap_i32()
            s.get_local(pt); s.e(0x37); s.memarg(3,0)
            s.get_local(addr_local); s.wrap_i32()
            s.get_local(ln); s.e(0x37); s.memarg(3,8)
            s.release_i(2); return
        if ty=="f64":
            v=s.scratch_f(); s.set_local(v)
            s.get_local(addr_local); s.wrap_i32()
            s.get_local(v); s.e(0x39); s.memarg(3,0)
            s.release_f(); return
        v=s.scratch_i(); s.set_local(v)
        s.get_local(addr_local); s.wrap_i32()
        s.get_local(v)
        if ty=="i32": s.e(0x3e); s.memarg(2,0)
        elif ty in ("u8","bool"): s.e(0x3c); s.memarg(0,0)
        else: s.e(0x37); s.memarg(3,0)
        s.release_i()
    def store_local_value(s,idx,ty):
        # value on stack -> local idx (agg: copy into its storage)
        if is_agg(ty,s.types):
            src=s.scratch_i(); s.set_local(src)
            s.copy_mem(idx,src,s.esize(ty))
            s.release_i(); return
        if is_fat(ty):
            s.set_local(idx+1); s.set_local(idx); return
        s.set_local(idx)
    def load_local_value(s,idx,ty):
        if is_fat(ty):
            s.get_local(idx); s.get_local(idx+1)
        else:
            s.get_local(idx)
    def store_global_value(s,name,ty):
        addr=s.global_addr.get(name,0)
        if is_agg(ty,s.types):
            src=s.scratch_i(); s.set_local(src)
            a=s.scratch_i(); s.const_i64(addr); s.set_local(a)
            s.copy_mem(a,src,s.esize(ty))
            s.release_i(2); return
        if is_fat(ty):
            ln=s.scratch_i(); pt=s.scratch_i()
            s.set_local(ln); s.set_local(pt)
            s.const_i32(addr); s.get_local(pt)
            s.e(0x37); s.memarg(3,0)
            s.const_i32(addr+8); s.get_local(ln)
            s.e(0x37); s.memarg(3,0)
            s.release_i(2); return
        if ty=="f64":
            v=s.scratch_f(); s.set_local(v)
            s.const_i32(addr); s.get_local(v)
            s.e(0x39); s.memarg(3,0)
            s.release_f(); return
        v=s.scratch_i(); s.set_local(v)
        s.const_i32(addr); s.get_local(v)
        if ty=="i32": s.e(0x3e); s.memarg(2,0)
        elif ty in ("u8","bool"): s.e(0x3c); s.memarg(0,0)
        else: s.e(0x37); s.memarg(3,0)
        s.release_i()
    def load_global_value(s,name,ty):
        addr=s.global_addr.get(name,0)
        if is_agg(ty,s.types):
            s.const_i64(addr); return
        if is_fat(ty):
            s.const_i32(addr); s.e(0x29); s.memarg(3,0)
            s.const_i32(addr+8); s.e(0x29); s.memarg(3,0)
            return
        s.const_i32(addr)
        if ty=="f64": s.e(0x2b); s.memarg(3,0)
        elif ty=="i32": s.e(0x34); s.memarg(2,0)
        elif ty in ("u8","bool"): s.e(0x31); s.memarg(0,0)
        else: s.e(0x29); s.memarg(3,0)
    def store_temp_const(s,off,delta,val):
        s.push_temp(off+delta); s.wrap_i32()
        s.const_i64(val); s.e(0x37); s.memarg(3,0)
    def binop(s,op,ty):
        # left, right on stack
        if ty=="f64":
            m={"+":0xa0,"-":0xa1,"*":0xa2,"/":0xa3,
               "==":0x61,"!=":0x62,"<":0x63,">":0x64,
               "<=":0x65,">=":0x66}[op]
            s.e(m)
            if op in ("==","!=","<",">","<=",">="): s.extend_u()
            return
        if op in ("/","%"):
            lhs=s.scratch_i(); rhs=s.scratch_i()
            s.set_local(rhs); s.set_local(lhs)
            s.get_local(rhs); s.e(0x50)        # i64.eqz
            s.trap_if(1)
            s.get_local(lhs); s.const_i64(-2**63); s.e(0x51)
            s.get_local(rhs); s.const_i64(-1); s.e(0x51)
            s.e(0x71)                          # i32.and
            s.e(0x04,0x7e); s.depth+=1         # if (result i64)
            if op=="/": s.get_local(lhs)
            else: s.const_i64(0)
            s.e(0x05)                          # else
            s.get_local(lhs); s.get_local(rhs)
            s.e(0x7f if op=="/" else 0x81)     # div_s / rem_s
            s.e(0x0b); s.depth-=1
            s.release_i(2)
            s.wrap_ty(ty)
            return
        m={"+":0x7c,"-":0x7d,"*":0x7e,"&":0x83,"|":0x84,
           "^":0x85,"<<":0x86,">>":0x87,
           "==":0x51,"!=":0x52,"<":0x53,">":0x55,
           "<=":0x57,">=":0x59}[op]
        s.e(m)
        if op in ("==","!=","<",">","<=",">="): s.extend_u()
        elif op in ("+","-","*"): s.wrap_ty(ty)

    # ---- statements
    def block(s,stmts):
        s.scopes.append({})
        for st in stmts: s.stmt(st)
        s.scopes.pop()
    def drop_value(s,ty):
        if ty=="void": return
        s.drop()
        if is_fat(ty): s.drop()
    def compound_op(s,op):
        return {"+=":"+","-=":"-","*=":"*","/=":"/","%=":"%","&=":"&","|=":"|",
                "^=":"^","<<=":"<<",">>=":">>"}[op]
    def stmt(s,st):
        tag=st[0]
        if tag=="decl":
            ty=s.type_of(st[3])
            if ty=="int": ty="i64"
            s.expr(st[3],ty)
            idx=s.alloc_local(ty)
            if is_agg(ty,s.types):
                off=s.shadow_alloc(s.esize(ty))
                src=s.scratch_i(); s.set_local(src)
                s.push_temp(off); s.set_local(idx)
                s.copy_mem(idx,src,s.esize(ty))
                s.release_i()
            else:
                s.store_local_value(idx,ty)
            s.scopes[-1][st[2]]=(idx,ty)
            return
        if tag=="assign":
            target,op,val=st[2],st[3],st[4]
            if target[0]=="var":
                loc=s.lookup_local(target[2])
                ty=loc[1] if loc else s.global_types[target[2]]
                if op=="=":
                    s.expr(val,ty)
                    if loc: s.store_local_value(loc[0],ty)
                    else: s.store_global_value(target[2],ty)
                else:
                    if ty=="f64":
                        old=s.scratch_f()
                        if loc: s.load_local_value(loc[0],ty)
                        else: s.load_global_value(target[2],ty)
                        s.set_local(old)
                        s.expr(val,ty)
                        rhs=s.scratch_f(); s.set_local(rhs)
                        s.get_local(old); s.get_local(rhs)
                        s.binop(s.compound_op(op),ty)
                        s.release_f(2)
                    else:
                        old=s.scratch_i()
                        if loc: s.load_local_value(loc[0],ty)
                        else: s.load_global_value(target[2],ty)
                        s.set_local(old)
                        s.expr(val,ty)
                        rhs=s.scratch_i(); s.set_local(rhs)
                        s.get_local(old); s.get_local(rhs)
                        s.binop(s.compound_op(op),ty)
                        s.release_i(2)
                    if loc: s.store_local_value(loc[0],ty)
                    else: s.store_global_value(target[2],ty)
                return
            if target[0]=="field":
                ty=s.type_of(target)
                addr=s.scratch_i()
                s.field_addr(target); s.set_local(addr)
            else:
                ty=s.type_of(target)
                addr=s.scratch_i()
                s.index_addr(target); s.set_local(addr)
            if op=="=":
                s.expr(val,ty)
                s.store_at_addr(addr,ty)
            else:
                if ty=="f64":
                    old=s.scratch_f()
                    s.get_local(addr); s.load_at(ty)
                    s.set_local(old)
                    s.expr(val,ty)
                    rhs=s.scratch_f(); s.set_local(rhs)
                    s.get_local(old); s.get_local(rhs)
                    s.binop(s.compound_op(op),ty)
                    s.release_f(2)
                else:
                    old=s.scratch_i()
                    s.get_local(addr); s.load_at(ty)
                    s.set_local(old)
                    s.expr(val,ty)
                    rhs=s.scratch_i(); s.set_local(rhs)
                    s.get_local(old); s.get_local(rhs)
                    s.binop(s.compound_op(op),ty)
                    s.release_i(2)
                s.store_at_addr(addr,ty)
            s.release_i()
            return
        if tag=="ret":
            if st[2] is not None:
                s.expr(st[2],s.ret_ty)
                if is_agg(s.ret_ty,s.types):
                    src=s.scratch_i(); s.set_local(src)
                    s.copy_mem(0,src,s.esize(s.ret_ty))
                    s.release_i()
            s.restore_sp()
            s.e(0x0f)                          # return
            return
        if tag=="expr":
            if st[2][0]=="match":
                s.gen_match(st[2],statement=True)
            else:
                s.expr(st[2])
                s.drop_value(s.type_of(st[2]))
            return
        if tag=="if":
            s.expr(st[2]); s.wrap_i32()
            s.e(0x04,0x40); s.depth+=1
            s.block(st[3])
            s.e(0x05)
            s.block(st[4])
            s.e(0x0b); s.depth-=1
            return
        if tag=="forcond":
            s.e(0x02,0x40); s.depth+=1; brk=s.depth
            s.e(0x03,0x40); s.depth+=1; top=s.depth
            s.expr(st[2]); s.wrap_i32(); s.e(0x45)
            s.e(0x0d); s.eu(s.depth-brk)
            s.e(0x02,0x40); s.depth+=1; cont=s.depth
            s.loops.append((brk,cont)); s.block(st[3])
            s.loops.pop()
            s.e(0x0b); s.depth-=1
            s.e(0x0c); s.eu(s.depth-top)
            s.e(0x0b); s.depth-=1
            s.e(0x0b); s.depth-=1
            return
        if tag=="forrange":
            var=s.alloc_local("i64"); hi=s.alloc_local("i64")
            s.expr(st[3],"i64"); s.set_local(var)
            s.expr(st[4],"i64"); s.set_local(hi)
            s.e(0x02,0x40); s.depth+=1; brk=s.depth
            s.e(0x03,0x40); s.depth+=1; top=s.depth
            s.get_local(var); s.get_local(hi); s.e(0x59)
            s.e(0x0d); s.eu(s.depth-brk)       # br_if break
            s.e(0x02,0x40); s.depth+=1; cont=s.depth
            s.scopes.append({st[2]:(var,"i64")})
            s.loops.append((brk,cont))
            for x in st[5]: s.stmt(x)
            s.loops.pop(); s.scopes.pop()
            s.e(0x0b); s.depth-=1
            s.get_local(var); s.const_i64(1); s.e(0x7c)
            s.set_local(var)
            s.e(0x0c); s.eu(s.depth-top)
            s.e(0x0b); s.depth-=1
            s.e(0x0b); s.depth-=1
            return
        if tag=="forslice":
            ty=s.type_of(st[3]); et=elem(ty)
            pt=s.alloc_local("i64"); ln=s.alloc_local("i64")
            ix=s.alloc_local("i64"); el=s.alloc_local(et)
            el_off=None
            if is_agg(et,s.types):
                el_off=s.shadow_alloc(s.esize(et))
            s.expr(st[3]); s.set_local(ln); s.set_local(pt)
            s.const_i64(0); s.set_local(ix)
            if el_off is not None:
                s.push_temp(el_off); s.set_local(el)
            s.e(0x02,0x40); s.depth+=1; brk=s.depth
            s.e(0x03,0x40); s.depth+=1; top=s.depth
            s.get_local(ix); s.get_local(ln); s.e(0x59)
            s.e(0x0d); s.eu(s.depth-brk)
            s.get_local(pt); s.get_local(ix)
            s.const_i64(s.esize(et)); s.e(0x7e); s.e(0x7c)
            s.load_at(et)
            s.store_local_value(el,et)
            s.e(0x02,0x40); s.depth+=1; cont=s.depth
            s.scopes.append({st[2]:(el,et)})
            s.loops.append((brk,cont))
            for x in st[4]: s.stmt(x)
            s.loops.pop(); s.scopes.pop()
            s.e(0x0b); s.depth-=1
            s.get_local(ix); s.const_i64(1); s.e(0x7c)
            s.set_local(ix)
            s.e(0x0c); s.eu(s.depth-top)
            s.e(0x0b); s.depth-=1
            s.e(0x0b); s.depth-=1
            return
        if tag=="break":
            s.e(0x0c); s.eu(s.depth-s.loops[-1][0]); return
        if tag=="continue":
            s.e(0x0c); s.eu(s.depth-s.loops[-1][1]); return
        raise Err(f"internal: bad stmt {tag}",st[1])
    def field_addr(s,e):
        bt=s.type_of(e[2])
        off=s.types[bt]["offsets"][e[3]]
        s.expr(e[2])
        if off: s.const_i64(off); s.e(0x7c)
    def index_addr(s,e):
        # element address on stack; bounds checked
        ty=s.type_of(e[2]); et=elem(ty)
        pt=s.scratch_i(); ln=s.scratch_i(); ix=s.scratch_i()
        s.expr(e[2]); s.set_local(ln); s.set_local(pt)
        s.expr(e[3],"i64"); s.set_local(ix)
        s.get_local(ix); s.get_local(ln); s.e(0x5a)  # ge_u
        s.trap_if(0)
        s.get_local(pt); s.get_local(ix)
        s.const_i64(s.esize(et)); s.e(0x7e); s.e(0x7c)
        s.release_i(3)
        return et
    def gen_match(s,e,statement=False):
        scrut,arms=e[2],e[3]
        st=s.type_of(scrut)
        result_ty="void" if statement else s.type_of(e)
        result_local=None; result_off=None
        if not statement:
            if is_agg(result_ty,s.types):
                result_off=s.shadow_alloc(s.esize(result_ty))
            else:
                result_local=s.alloc_local(result_ty)
        tmp=s.scratch_i()
        s.expr(scrut); s.set_local(tmp)
        s.e(0x02,0x40); s.depth+=1; end=s.depth
        for variant,binding,body,is_block in arms:
            if variant is not None:
                if is_result(st):
                    tagv=0 if variant=="Ok" else 1
                    pty=result_inner(st) if variant=="Ok" \
                        else "i64"
                else:
                    info=s.types[st]
                    tagv=info["tags"][variant]
                    pty=dict(info["members"])[variant]
                s.get_local(tmp); s.wrap_i32()
                s.e(0x29); s.memarg(3,0)
                s.const_i64(tagv); s.e(0x51)   # i64.eq -> i32
                s.e(0x04,0x40); s.depth+=1
            s.scopes.append({})
            if binding is not None:
                idx=s.alloc_local(pty)
                if is_agg(pty,s.types):
                    off=s.shadow_alloc(s.esize(pty))
                    s.get_local(tmp); s.load_at(pty,8)
                    src=s.scratch_i(); s.set_local(src)
                    s.push_temp(off); s.set_local(idx)
                    s.copy_mem(idx,src,s.esize(pty))
                    s.release_i()
                else:
                    s.get_local(tmp); s.load_at(pty,8)
                    s.store_local_value(idx,pty)
                s.scopes[-1][binding]=(idx,pty)
            if is_block:
                s.block(body)
            else:
                if statement:
                    s.expr(body)
                    s.drop_value(s.type_of(body))
                else:
                    s.expr(body,result_ty)
                    if is_agg(result_ty,s.types):
                        src=s.scratch_i(); s.set_local(src)
                        a=s.scratch_i()
                        s.push_temp(result_off); s.set_local(a)
                        s.copy_mem(a,src,s.esize(result_ty))
                        s.release_i(2)
                    else:
                        s.store_local_value(result_local,
                                            result_ty)
            s.scopes.pop()
            s.e(0x0c); s.eu(s.depth-end)       # br end
            if variant is not None:
                s.e(0x0b); s.depth-=1
        s.e(0x00)                              # unreachable
        s.e(0x0b); s.depth-=1
        s.release_i()
        if not statement:
            if is_agg(result_ty,s.types):
                s.push_temp(result_off)
            else:
                s.load_local_value(result_local,result_ty)

    # ---- expressions
    def expr(s,e,want=None):
        tag=e[0]
        if tag=="int":
            s.const_i64(e[2])
            if want=="f64": s.e(0xb9)          # convert_i64_s
            return
        if tag=="float":
            text=e[3] if len(e)>3 else repr(e[2])
            if id(e) not in s.float_slots:
                s.float_slots[id(e)]=len(s.float_texts)
                s.float_texts.append(text.encode())
            slot=s.float_slots[id(e)]
            s.const_i32(s.float_base+slot*8)
            s.e(0x2b); s.memarg(3,0)           # f64.load
            return
        if tag=="char": s.const_i64(e[2]); return
        if tag=="bool": s.const_i64(1 if e[2] else 0); return
        if tag=="str": s.push_str(_enc(e[2])); return
        if tag=="var":
            loc=s.lookup_local(e[2])
            if loc: s.load_local_value(loc[0],loc[1])
            elif e[2] in s.global_types:
                s.load_global_value(e[2],s.global_types[e[2]])
            else:
                # top-level fn as a value: (table index, 0)
                s.const_i64(s.fn_index[s.wrappers[e[2]]])
                s.const_i64(0)
            return
        if tag=="closure":
            info=s.closures[e[2]]
            if not info["captures"]:
                s.const_i64(s.fn_index[info["synth"]])
                s.const_i64(0)
                return
            env=s.scratch_i()
            s.const_i64(s.types[info["env"]]["size"])
            s.call_idx(s.helper_index["__alloc"])
            s.set_local(env)
            offsets=s.types[info["env"]]["offsets"]
            for cn,ct in info["captures"]:
                addr=s.scratch_i()
                s.get_local(env)
                if offsets[cn]:
                    s.const_i64(offsets[cn]); s.e(0x7c)
                s.set_local(addr)
                s.expr(("var",e[1],cn),ct)
                s.store_at_addr(addr,ct)
                s.release_i()
            s.const_i64(s.fn_index[info["synth"]])
            s.get_local(env)
            s.release_i()
            return
        if tag=="icall":
            s.indirect_call(e[2],s.type_of(e[2]),e[3])
            return
        if tag=="array":
            et=elem(s.type_of(e)); n=len(e[2])
            pt=s.scratch_i()
            s.const_i64(n*s.esize(et))
            s.call_idx(s.helper_index["__alloc"])
            s.set_local(pt)
            for i,x in enumerate(e[2]):
                addr=s.scratch_i()
                s.get_local(pt)
                if i*s.esize(et):
                    s.const_i64(i*s.esize(et)); s.e(0x7c)
                s.set_local(addr)
                s.expr(x,et)
                s.store_at_addr(addr,et)
                s.release_i()
            s.get_local(pt); s.const_i64(n)
            s.release_i()
            return
        if tag=="field":
            if e[2][0]=="var" and e[2][2] in s.types and \
               not s._is_var(e[2][2]):
                info=s.types[e[2][2]]
                off=s.shadow_alloc(info["size"])
                s.zero_temp(off,info["size"])
                s.store_temp_const(off,0,info["tags"][e[3]])
                s.push_temp(off)
                return
            ft=s.type_of(e)
            s.field_addr(e); s.load_at(ft)
            return
        if tag=="dotcall":
            if not (e[2][0]=="var" and e[2][2] in s.types and
                    not s._is_var(e[2][2])):
                callee=("field",e[1],e[2],e[3])
                s.indirect_call(callee,s.type_of(callee),e[4])
                return
            info=s.types[e[2][2]]
            pty=dict(info["members"])[e[3]]
            off=s.shadow_alloc(info["size"])
            s.zero_temp(off,info["size"])
            s.store_temp_const(off,0,info["tags"][e[3]])
            addr=s.scratch_i()
            s.push_temp(off+8); s.set_local(addr)
            s.expr(e[4][0],pty)
            s.store_at_addr(addr,pty)
            s.release_i()
            s.push_temp(off)
            return
        if tag=="structlit":
            info=s.types[e[2]]
            fields=dict(info["members"])
            off=s.shadow_alloc(info["size"])
            s.zero_temp(off,info["size"])
            for fname,fexpr in e[3]:
                addr=s.scratch_i()
                s.push_temp(off+info["offsets"][fname])
                s.set_local(addr)
                s.expr(fexpr,fields[fname])
                s.store_at_addr(addr,fields[fname])
                s.release_i()
            s.push_temp(off)
            return
        if tag=="match":
            s.gen_match(e)
            return
        if tag=="index":
            et=s.index_addr(e); s.load_at(et)
            return
        if tag=="un":
            op=e[2]
            if op=="-":
                ty=s.type_of(e)
                if ty=="f64" or want=="f64":
                    s.expr(e[3],"f64"); s.e(0x9a)   # f64.neg
                else:
                    s.const_i64(0); s.expr(e[3],ty)
                    s.e(0x7d)                       # i64.sub
                    s.wrap_ty(ty)
            elif op=="~":
                s.expr(e[3]); s.const_i64(-1); s.e(0x85)
            else:
                s.expr(e[3]); s.e(0x50); s.extend_u()
            return
        if tag=="bin":
            op=e[2]
            if op in ("&&","||"):
                s.expr(e[3]); s.wrap_i32()
                s.e(0x04,0x7e); s.depth+=1
                if op=="&&":
                    s.expr(e[4])
                    s.e(0x05); s.const_i64(0)
                else:
                    s.const_i64(1)
                    s.e(0x05); s.expr(e[4])
                s.e(0x0b); s.depth-=1
                return
            lt,rt=s.type_of(e[3]),s.type_of(e[4])
            ty=rt if lt=="int" else lt
            if ty=="int": ty="i64"
            if is_slice(ty):
                s.slice_eq(e,op,ty); return
            s.expr(e[3],ty); s.expr(e[4],ty)
            s.binop(op,ty)
            return
        if tag=="try":
            inner=result_inner(s.type_of(e[2]))
            tmp=s.scratch_i()
            s.expr(e[2]); s.set_local(tmp)
            s.get_local(tmp); s.wrap_i32()
            s.e(0x29); s.memarg(3,0)
            s.const_i64(0); s.e(0x52)          # i64.ne
            s.e(0x04,0x40); s.depth+=1
            off=s.shadow_alloc(s.esize(s.ret_ty))
            s.zero_temp(off,s.esize(s.ret_ty))
            s.store_temp_const(off,0,1)
            addr=s.scratch_i()
            s.push_temp(off+8); s.set_local(addr)
            s.get_local(tmp); s.load_at("i64",8)
            s.store_at_addr(addr,"i64")
            s.release_i()
            src=s.scratch_i()
            s.push_temp(off); s.set_local(src)
            s.copy_mem(0,src,s.esize(s.ret_ty))
            s.release_i()
            s.restore_sp(); s.e(0x0f)
            s.e(0x0b); s.depth-=1
            s.get_local(tmp); s.load_at(inner,8)
            s.release_i()
            return
        if tag=="call":
            s.call_expr(e,want)
            return
        raise Err(f"internal: bad expr {tag}",e[1])
    def slice_eq(s,e,op,ty):
        # scalar-element slice equality, byte-mirrored in
        # tokc.tok w_slice_eq: lengths first, elementwise,
        # f64 IEEE (NaN unequal, -0.0 == 0.0)
        et=elem(ty)
        ptl=s.scratch_i(); lnl=s.scratch_i()
        s.expr(e[3],ty); s.set_local(lnl); s.set_local(ptl)
        ptr=s.scratch_i(); lnr=s.scratch_i()
        s.expr(e[4],ty); s.set_local(lnr); s.set_local(ptr)
        idx=s.scratch_i(); res=s.scratch_i()
        s.const_i64(1); s.set_local(res)
        s.get_local(lnl); s.get_local(lnr); s.e(0x52)
        s.e(0x04,0x40); s.depth+=1
        s.const_i64(0); s.set_local(res)
        s.e(0x05)
        s.const_i64(0); s.set_local(idx)
        s.e(0x02,0x40); s.depth+=1; brk=s.depth
        s.e(0x03,0x40); s.depth+=1; top=s.depth
        s.get_local(idx); s.get_local(lnl); s.e(0x5a)
        s.e(0x0d); s.eu(s.depth-brk)
        for pt in (ptl,ptr):
            s.get_local(pt); s.get_local(idx)
            s.const_i64(s.esize(et)); s.e(0x7e); s.e(0x7c)
            s.load_at(et)
        s.e(0x62 if et=="f64" else 0x52)
        s.e(0x04,0x40); s.depth+=1
        s.const_i64(0); s.set_local(res)
        s.e(0x0c); s.eu(s.depth-brk)
        s.e(0x0b); s.depth-=1
        s.get_local(idx); s.const_i64(1); s.e(0x7c)
        s.set_local(idx)
        s.e(0x0c); s.eu(s.depth-top)
        s.e(0x0b); s.depth-=1
        s.e(0x0b); s.depth-=1
        s.e(0x0b); s.depth-=1
        s.get_local(res)
        if op=="!=":
            s.e(0x50); s.extend_u()
        s.release_i(6)
    def indirect_call(s,callee,sig,args):
        # callee -> (code=table index, env); stack for
        # call_indirect: sret?, env, args..., table index (i32)
        pts,ret,io=fn_sig(sig)
        code=s.scratch_i(); env=s.scratch_i()
        s.expr(callee)
        s.set_local(env); s.set_local(code)
        sret_off=None
        if is_agg(ret,s.types):
            sret_off=s.shadow_alloc(s.esize(ret))
            s.push_temp(sret_off)
        s.get_local(env)
        for a,pt in zip(args,pts):
            s.expr(a,pt)
            if is_agg(pt,s.types):
                src=s.scratch_i(); s.set_local(src)
                off=s.shadow_alloc(s.esize(pt))
                a2=s.scratch_i()
                s.push_temp(off); s.set_local(a2)
                s.copy_mem(a2,src,s.esize(pt))
                s.release_i(2)
                s.push_temp(off)
        s.get_local(code); s.wrap_i32()
        s.e(0x11)                              # call_indirect
        s.eu(s.sigs.index(s.indirect_sigs[sig]))
        s.eu(0)                                # table 0
        s.release_i(2)
        if sret_off is not None: s.push_temp(sret_off)
    def call_expr(s,e,want):
        name,args=e[2],e[3]
        if name in ("ok","err"):
            if not want or not is_result(want):
                raise Err(f"{name}(x) needs a !T context",e[1])
            pty=result_inner(want) if name=="ok" else "i64"
            off=s.shadow_alloc(s.esize(want))
            s.zero_temp(off,s.esize(want))
            s.store_temp_const(off,0,0 if name=="ok" else 1)
            addr=s.scratch_i()
            s.push_temp(off+8); s.set_local(addr)
            s.expr(args[0],pty)
            s.store_at_addr(addr,pty)
            s.release_i()
            s.push_temp(off)
            return
        if name=="f64":
            if s.type_of(args[0])=="f64": s.expr(args[0])
            else:
                s.expr(args[0],"i64"); s.e(0xb9)
            return
        if name in INTS:
            if s.type_of(args[0])=="f64":
                s.expr(args[0])
                s.e(0xfc,0x06)                 # trunc_sat_f64_s
            else:
                s.expr(args[0])
            s.wrap_ty(name)
            return
        if name=="len":
            s.expr(args[0])
            ln=s.scratch_i(); s.set_local(ln); s.drop()
            s.get_local(ln); s.release_i()
            return
        if name=="addr":
            a=args[0]
            if a[0]=="field": s.field_addr(a)
            elif a[0]=="index": s.index_addr(a)
            else:
                s.expr(a)
                if is_fat(s.type_of(a)): s.drop()
            return
        if name=="sub":
            et=elem(s.type_of(args[0]))
            pt=s.scratch_i(); ln=s.scratch_i()
            lo=s.scratch_i(); hi=s.scratch_i()
            s.expr(args[0]); s.set_local(ln); s.set_local(pt)
            s.expr(args[1],"i64"); s.set_local(lo)
            s.expr(args[2],"i64"); s.set_local(hi)
            s.get_local(lo); s.get_local(ln); s.e(0x56)
            s.trap_if(0)                       # lo > len (u)
            s.get_local(hi); s.get_local(ln); s.e(0x56)
            s.trap_if(0)
            s.get_local(hi); s.get_local(lo); s.e(0x54)
            s.trap_if(0)                       # hi < lo (u)
            s.get_local(pt); s.get_local(lo)
            s.const_i64(s.esize(et)); s.e(0x7e); s.e(0x7c)
            s.get_local(hi); s.get_local(lo); s.e(0x7d)
            s.release_i(4)
            return
        if name=="alloc":
            et=args[0][2]
            n=s.scratch_i()
            s.expr(args[1],"i64"); s.set_local(n)
            s.get_local(n); s.const_i64(s.esize(et)); s.e(0x7e)
            s.call_idx(s.helper_index["__alloc"])
            s.get_local(n); s.release_i()
            return
        if name in ("print","eprint"):
            err=1 if name=="eprint" else 0
            ty=s.type_of(args[0])
            if ty=="[]u8":
                s.expr(args[0]); s.const_i64(err)
                s.call_rt(0)                  # __tok_write
            elif ty=="bool":
                v=s.scratch_i()
                s.expr(args[0]); s.set_local(v)
                s.get_local(v); s.wrap_i32()
                s.e(0x04,0x40); s.depth+=1
                s.push_str(b"true"); s.const_i64(err)
                s.call_rt(0)
                s.e(0x05)
                s.push_str(b"false"); s.const_i64(err)
                s.call_rt(0)
                s.e(0x0b); s.depth-=1
                s.release_i()
            elif ty=="f64":
                s.expr(args[0],"f64")
                fn="__tok_print_f64" if name=="print" \
                    else "__tok_eprint_f64"
                s.call_idx(s.fn_index[fn])
            else:
                s.expr(args[0]); s.const_i64(err)
                s.call_idx(s.helper_index["__print_i64"])
            return
        if name=="exit":
            s.expr(args[0],"i64"); s.call_rt(1)
            s.e(0x00)
            return
        if name=="arena_mark":
            s.call_idx(s.helper_index["__arena_mark"]); return
        if name=="arena_reset":
            s.expr(args[0],"i64")
            s.call_idx(s.helper_index["__arena_reset"]); return
        if name=="nargs":
            s.call_rt(6); return
        if name=="arg":
            n=s.scratch_i(); ln=s.scratch_i(); dst=s.scratch_i()
            s.expr(args[0],"i64"); s.set_local(n)
            s.get_local(n); s.call_rt(7); s.set_local(ln)
            s.const_i64(0); s.set_local(dst)
            s.get_local(ln); s.const_i64(0); s.e(0x55)
            s.e(0x04,0x40); s.depth+=1
            s.get_local(ln)
            s.call_idx(s.helper_index["__alloc"])
            s.set_local(dst)
            s.get_local(n); s.get_local(dst); s.call_rt(8)
            s.e(0x05)
            s.const_i64(0); s.set_local(ln)
            s.e(0x0b); s.depth-=1
            s.get_local(dst); s.get_local(ln)
            s.release_i(3)
            return
        if name=="readfile":
            s.expr(args[0])
            s.call_idx(s.helper_index["__readfile"])
            return
        if name=="tryreadfile":
            pt=s.scratch_i(); ln=s.scratch_i()
            s.expr(args[0])
            s.call_idx(s.helper_index["__readfile"])
            s.set_local(ln); s.set_local(pt)
            off=s.shadow_alloc(24); s.zero_temp(off,24)
            s.get_local(ln); s.e(0x50)
            s.e(0x04,0x40); s.depth+=1
            s.store_temp_const(off,0,1)
            s.store_temp_const(off,8,1)
            s.e(0x05)
            s.store_temp_const(off,0,0)
            addr=s.scratch_i()
            s.push_temp(off+8); s.set_local(addr)
            s.get_local(pt); s.store_at_addr(addr,"i64")
            s.push_temp(off+16); s.set_local(addr)
            s.get_local(ln); s.store_at_addr(addr,"i64")
            s.release_i()
            s.e(0x0b); s.depth-=1
            s.push_temp(off)
            s.release_i(2)
            return
        if name=="writefile":
            s.expr(args[0]); s.expr(args[1])
            s.call_rt(5); s.wrap_ty("bool")
            return
        if name=="trywritefile":
            s.expr(args[0]); s.expr(args[1])
            s.call_rt(5)
            res=s.scratch_i(); s.set_local(res)
            off=s.shadow_alloc(16); s.zero_temp(off,16)
            s.get_local(res); s.e(0x50)
            s.e(0x04,0x40); s.depth+=1
            s.store_temp_const(off,0,1)
            s.e(0x05)
            s.store_temp_const(off,0,0)
            s.e(0x0b); s.depth-=1
            s.store_temp_const(off,8,1)
            s.push_temp(off)
            s.release_i()
            return
        if s._is_var(name) and is_fn(s.lookup_ty(name)):
            s.indirect_call(("var",e[1],name),
                            s.lookup_ty(name),args)
            return
        if name in MATH1 and name not in s.fns:
            for a in args: s.expr(a,"f64")
            s.e({"fabs":0x99,"ceil":0x9b,"floor":0x9c,
                 "trunc":0x9d,"round":0x9e,"sqrt":0x9f,
                 "fmin":0xa4,"fmax":0xa5}[name])
            return
        f=s.fns[name]
        sret_off=None
        if f[6] is not None and is_agg(f[4],s.types):
            sret_off=s.shadow_alloc(s.esize(f[4]))
            s.push_temp(sret_off)
        for a,(pn,pt) in zip(args,f[3]):
            s.expr(a,pt)
            if is_agg(pt,s.types):
                src=s.scratch_i(); s.set_local(src)
                off=s.shadow_alloc(s.esize(pt))
                a2=s.scratch_i()
                s.push_temp(off); s.set_local(a2)
                s.copy_mem(a2,src,s.esize(pt))
                s.release_i(2)
                s.push_temp(off)
        if f[6] is None:
            s.call_idx(s.extern_index[name])
            if f[4] in ("i32","u8","bool"): s.wrap_ty(f[4])
        else:
            s.call_idx(s.fn_index[name])
            if sret_off is not None: s.push_temp(sret_off)

    # ---- whole-module generation
    def _gen_all(s):
        bodies=[]
        for kind,f,nm,sig in s.defined:
            if kind=="init": bodies.append(s._gen_init())
            elif kind=="fn": bodies.append(s._gen_fn(f))
            elif kind=="export": bodies.append(s._gen_export(f))
            elif kind=="mainwrap": bodies.append(s._gen_mainwrap())
            elif kind=="start": bodies.append(s._gen_start())
            elif kind=="tok_init": bodies.append(s._gen_tok_init())
            elif kind=="wasi": bodies.append(s._gen_wasi(nm))
            else: bodies.append(s._gen_helper(nm))
        return bodies
    def _gen_init(s):
        s.begin_fn(len(s.imports),0,"void")
        for g in s.globals:
            ty=s.global_types[g[2]]
            s.expr(g[3],ty)
            s.store_global_value(g[2],ty)
        return s.finish_fn()
    def _gen_fn(s,f):
        nparams=len(s.words(f[3])) \
            +(1 if is_agg(f[4],s.types) else 0)
        s.begin_fn(s.fn_index[f[2]],nparams,f[4])
        idx=1 if is_agg(f[4],s.types) else 0
        for pn,pt in f[3]:
            s.scopes[0][pn]=(idx,pt)
            idx+=2 if is_fat(pt) else 1
        captures=f[8] if len(f)>8 and f[8] else []
        if captures:
            env_idx=s.scopes[0]["__tok_env"][0]
            offsets=s.types[f[9]]["offsets"]
            for cn,ct in captures:
                cidx=s.alloc_local(ct)
                if is_agg(ct,s.types):
                    off=s.shadow_alloc(s.esize(ct))
                    s.get_local(env_idx); s.load_at(ct,offsets[cn])
                    src=s.scratch_i(); s.set_local(src)
                    s.push_temp(off); s.set_local(cidx)
                    s.copy_mem(cidx,src,s.esize(ct))
                    s.release_i()
                else:
                    s.get_local(env_idx); s.load_at(ct,offsets[cn])
                    s.store_local_value(cidx,ct)
                s.scopes[0][cn]=(cidx,ct)
        s.block(f[6])
        return s.finish_fn()
    def _manual(s,index,nparams):
        s.body=bytearray(); s.depth=0; s.loops=[]
        s.cur_index=index; s.nparams=nparams; s.ret_ty="void"
        s.frame_base=nparams; s.scopes=[{}]; s.shadow_next=0
        s.scratch_i_n=0; s.scratch_f_n=0
        s.scratch_i_max=0; s.scratch_f_max=0
        s.reserve_i=_WSCRATCH_I; s.reserve_f=_WSCRATCH_F
        s.decl_locals=[]; s.local_base=nparams+1
    def _gen_export(s,f):
        s._manual(s.wrapper_index[f[2]],len(s.words(f[3])))
        s.call_idx(s.tok_init_index); s.drop()
        idx=0
        for pn,pt in f[3]:
            if is_fat(pt):
                s.get_local(idx); s.get_local(idx+1); idx+=2
            else:
                s.get_local(idx); idx+=1
                if pt in ("i32","u8","bool"): s.wrap_ty(pt)
        s.call_idx(s.fn_index[f[2]])
        return ([],bytes(s.body))
    def _gen_mainwrap(s):
        s._manual(s.main_index,0)
        s.call_idx(s.tok_init_index); s.drop()
        s.call_idx(s.fn_index["main"])
        if s.fns["main"][4]=="void": s.const_i64(0)
        return ([],bytes(s.body))
    def _gen_start(s):
        s._manual(s.start_index,0)
        s.call_idx(s.tok_init_index); s.drop()
        s.call_idx(s.fn_index["main"])
        if s.fns["main"][4]=="void": s.const_i64(0)
        s.call_rt(1); s.e(0x00)
        return ([],bytes(s.body))
    def _gen_tok_init(s):
        s._manual(s.tok_init_index,0)
        s.get_global(2)
        s.e(0x04,0x40); s.depth+=1
        s.const_i64(0); s.e(0x0f)
        s.e(0x0b); s.depth-=1
        s.const_i32(1); s.set_global(2)
        for i,text in enumerate(s.float_texts):
            s.const_i32(s.float_base+i*8)
            s.push_str(text)
            s.call_rt(2)                      # __tok_f64_parse
            s.e(0x39); s.memarg(3,0)           # f64.store
        s.call_idx(len(s.imports))             # __init_globals
        s.const_i64(0)
        return ([],bytes(s.body))
    def _gen_helper(s,nm):
        idx=s.helper_index[nm]
        if nm=="__alloc":
            s._manual(idx,1)
            s.get_local(0); s.const_i64(0); s.e(0x53)
            s.trap_if(2)
            s.get_local(0); s.const_i64(15); s.e(0x7c)
            s.const_i64(-16); s.e(0x83); s.set_local(1)
            s.get_local(1); s.const_i64(0); s.e(0x53)
            s.trap_if(2)
            s.get_global(1); s.extend_u(); s.set_local(2)
            s.get_local(2); s.get_local(1); s.e(0x7c)
            s.set_local(3)
            s.get_local(3); s.const_i64(s.arena_end); s.e(0x55)
            s.trap_if(2)
            s.get_local(3)
            s.e(0x3f,0x00); s.extend_u()
            s.const_i64(65536); s.e(0x7e); s.e(0x55)
            s.e(0x04,0x40); s.depth+=1
            s.get_local(3)
            s.e(0x3f,0x00); s.extend_u()
            s.const_i64(65536); s.e(0x7e); s.e(0x7d)
            s.const_i64(65535); s.e(0x7c)
            s.const_i64(65536); s.e(0x7f)      # i64.div_s
            s.wrap_i32()
            s.e(0x40,0x00)                     # memory.grow
            s.const_i32(-1); s.e(0x46)         # i32.eq
            s.trap_if(2)
            s.e(0x0b); s.depth-=1
            s.get_local(3); s.wrap_i32(); s.set_global(1)
            s.get_local(2)
            return (["i64","i64","i64"],bytes(s.body))
        if nm=="__trap":
            s._manual(idx,1)
            s.push_str(_WMSGS[0])
            s.set_local(2); s.set_local(1)
            for i in range(1,5):
                s.get_local(0); s.const_i64(i); s.e(0x51)
                s.e(0x04,0x40); s.depth+=1
                s.push_str(_WMSGS[i])
                s.set_local(2); s.set_local(1)
                s.e(0x0b); s.depth-=1
            s.get_local(1); s.get_local(2); s.const_i64(0)
            s.call_rt(0); s.e(0x00)
            return (["i64","i64"],bytes(s.body))
        if nm=="__print_i64":
            s._manual(idx,2)
            s.get_global(0); s.extend_u(); s.set_local(2)
            s.get_global(0); s.const_i32(32); s.e(0x6a)
            s.set_global(0)
            s.get_global(0); s.const_i32(s.stack_top); s.e(0x4b)
            s.trap_if(4)
            s.get_local(2); s.const_i64(32); s.e(0x7c)
            s.set_local(3)
            s.get_local(0); s.const_i64(0); s.e(0x53)
            s.extend_u(); s.set_local(5)
            s.get_local(0); s.set_local(4)
            s.get_local(5); s.wrap_i32()
            s.e(0x04,0x40); s.depth+=1
            s.const_i64(0); s.get_local(4); s.e(0x7d)
            s.set_local(4)
            s.e(0x0b); s.depth-=1
            s.get_local(0); s.e(0x50)
            s.e(0x04,0x40); s.depth+=1
            s.get_local(3); s.const_i64(1); s.e(0x7d)
            s.set_local(3)
            s.get_local(3); s.wrap_i32()
            s.const_i64(48); s.e(0x3c); s.memarg(0,0)
            s.e(0x05)
            s.e(0x02,0x40); s.depth+=1; brk=s.depth
            s.e(0x03,0x40); s.depth+=1; top=s.depth
            s.get_local(4); s.e(0x50)
            s.e(0x0d); s.eu(s.depth-brk)
            s.get_local(3); s.const_i64(1); s.e(0x7d)
            s.set_local(3)
            s.get_local(3); s.wrap_i32()
            s.get_local(4); s.const_i64(10); s.e(0x82)
            s.const_i64(48); s.e(0x7c)
            s.e(0x3c); s.memarg(0,0)           # i64.store8
            s.get_local(4); s.const_i64(10); s.e(0x80)
            s.set_local(4)
            s.e(0x0c); s.eu(s.depth-top)
            s.e(0x0b); s.depth-=1
            s.e(0x0b); s.depth-=1
            s.get_local(5); s.wrap_i32()
            s.e(0x04,0x40); s.depth+=1
            s.get_local(3); s.const_i64(1); s.e(0x7d)
            s.set_local(3)
            s.get_local(3); s.wrap_i32()
            s.const_i64(45); s.e(0x3c); s.memarg(0,0)
            s.e(0x0b); s.depth-=1
            s.e(0x0b); s.depth-=1
            s.get_local(3)
            s.get_local(2); s.const_i64(32); s.e(0x7c)
            s.get_local(3); s.e(0x7d)
            s.get_local(1)
            s.call_rt(0)
            s.get_local(2); s.wrap_i32(); s.set_global(0)
            return (["i64","i64","i64","i64"],bytes(s.body))
        if nm=="__arena_mark":
            s._manual(idx,0)
            s.get_global(1); s.extend_u()
            s.const_i64(s.arena_base); s.e(0x7d)
            return ([],bytes(s.body))
        if nm=="__arena_reset":
            s._manual(idx,1)
            s.get_local(0); s.const_i64(0); s.e(0x53)
            s.trap_if(3)
            s.const_i64(s.arena_base); s.get_local(0); s.e(0x7c)
            s.set_local(1)
            s.get_local(1); s.get_global(1); s.extend_u()
            s.e(0x55); s.trap_if(3)
            s.get_local(1); s.wrap_i32(); s.set_global(1)
            return (["i64"],bytes(s.body))
        # __readfile
        s._manual(idx,2)
        s.get_local(0); s.get_local(1); s.call_rt(3)
        s.set_local(2)
        s.get_local(2); s.const_i64(0); s.e(0x57)
        s.e(0x04,0x40); s.depth+=1
        s.const_i64(0); s.const_i64(0); s.e(0x0f)
        s.e(0x0b); s.depth-=1
        s.get_local(2)
        s.call_idx(s.helper_index["__alloc"]); s.set_local(3)
        s.get_local(0); s.get_local(1)
        s.get_local(3); s.get_local(2); s.call_rt(4)
        s.set_local(4)
        s.get_local(4); s.const_i64(0); s.e(0x57)
        s.e(0x04,0x40); s.depth+=1
        s.const_i64(0); s.const_i64(0); s.e(0x0f)
        s.e(0x0b); s.depth-=1
        s.get_local(3); s.get_local(4)
        return (["i64","i64","i64"],bytes(s.body))
    def _gen_wasi(s,nm):
        # wasm-wasi wrappers: the env runtime contract
        # (_WIMPORTS order) implemented over the
        # wasi_snapshot_preview1 imports (indices 0..7), plus
        # __wasi_ensure_args. Scratch in the reserved low page:
        # iovec at 64, nwritten/nread at 72, args sizes at
        # 80/84, opened fd at 88, fd_seek result at 96.
        # Globals 3/4 are argv_ptr/argc (0 until fetched).
        if nm=="__wasi_ensure_args":
            idx,nparams=s.ensure_index,0
        else:
            k=[n for n,_,_ in _WIMPORTS].index(nm)
            idx,nparams=s.rt_index[k],len(_WIMPORTS[k][1])
        s._manual(idx,nparams)
        def block():
            s.e(0x02,0x40); s.depth+=1; return s.depth
        def loop():
            s.e(0x03,0x40); s.depth+=1; return s.depth
        def iff():
            s.e(0x04,0x40); s.depth+=1; return s.depth
        def end():
            s.e(0x0b); s.depth-=1
        def br(d):
            s.e(0x0c); s.eu(s.depth-d)
        def br_if(d):
            s.e(0x0d); s.eu(s.depth-d)
        def load32(addr):
            s.const_i32(addr); s.e(0x28); s.memarg(2,0)
        def fconst(v):
            if s.emit_on:
                s.body+=b"\x44"+struct.pack("<d",v)
        def set_iovec(emit_ptr,emit_len):
            s.const_i32(64); emit_ptr(); s.wrap_i32()
            s.e(0x36); s.memarg(2,0)           # i32.store
            s.const_i32(68); emit_len(); s.wrap_i32()
            s.e(0x36); s.memarg(2,0)
        def path_open(oflags,rights):
            # preopen fd 3 is the only directory; params 0/1
            # are the path ptr/len in every file wrapper
            s.const_i32(3); s.const_i32(0)
            s.get_local(0); s.wrap_i32()
            s.get_local(1); s.wrap_i32()
            s.const_i32(oflags)
            s.const_i64(rights); s.const_i64(rights)
            s.const_i32(0); s.const_i32(88)
            s.call_idx(4)                      # path_open
        def close_fd(fd_local):
            s.get_local(fd_local); s.call_idx(6); s.drop()
        if nm=="__tok_write":
            # fd = err ? 2 : 1 (local 3); loop over partial
            # writes, stop on errno or a zero write
            s.const_i32(2); s.const_i32(1)
            s.get_local(2); s.const_i64(0); s.e(0x52)
            s.e(0x1b); s.set_local(3)          # select
            brk=block(); top=loop()
            s.get_local(1); s.e(0x50); br_if(brk)
            set_iovec(lambda: s.get_local(0),
                      lambda: s.get_local(1))
            s.get_local(3); s.const_i32(64); s.const_i32(1)
            s.const_i32(72); s.call_idx(0)     # fd_write
            br_if(brk)                         # errno
            load32(72); s.e(0x45); br_if(brk)  # n == 0
            s.get_local(0); load32(72); s.extend_u()
            s.e(0x7c); s.set_local(0)
            s.get_local(1); load32(72); s.extend_u()
            s.e(0x7d); s.set_local(1)
            br(top); end(); end()
            return (["i32"],bytes(s.body))
        if nm=="__tok_exit":
            s.get_local(0); s.wrap_i32(); s.call_idx(1)
            s.e(0x00)                          # unreachable
            return ([],bytes(s.body))
        if nm=="__tok_f64_parse":
            # in-module decimal parse (not correctly rounded):
            # sign, digits, '.', exponent; '_' skipped.
            # locals: 2 i, 3 frac_digits, 4 exp, 5 exp_sign,
            # 6 val f64, 7 sign f64, 8 c i32
            s.const_i64(1); s.set_local(5)
            fconst(1.0); s.set_local(7)
            def has():
                s.get_local(2); s.get_local(1); s.e(0x54)
            def load_c():
                s.get_local(0); s.get_local(2); s.e(0x7c)
                s.wrap_i32(); s.e(0x2d); s.memarg(0,0)
                s.set_local(8)                 # i32.load8_u
            def c_is(ch):
                s.get_local(8); s.const_i32(ch); s.e(0x46)
            def bump():
                s.get_local(2); s.const_i64(1); s.e(0x7c)
                s.set_local(2)
            def sign_phase(is_exp):
                has(); iff()
                load_c()
                c_is(45); iff()                # '-'
                if is_exp:
                    s.const_i64(-1); s.set_local(5)
                else:
                    fconst(-1.0); s.set_local(7)
                end()
                c_is(43); c_is(45); s.e(0x72); iff()
                bump(); end()
                end()
            def digit_loop(frac,is_exp):
                brk=block(); top=loop()
                has(); s.e(0x45); br_if(brk)
                load_c()
                c_is(95); iff()                # '_'
                bump(); br(top); end()
                s.get_local(8); s.const_i32(48); s.e(0x48)
                s.get_local(8); s.const_i32(57); s.e(0x4a)
                s.e(0x72); br_if(brk)          # not a digit
                if is_exp:
                    # cap the exponent: past ~400 the scale
                    # clamp below decides inf/zero anyway
                    s.get_local(4); s.const_i64(10000)
                    s.e(0x53); iff()
                    s.get_local(4); s.const_i64(10); s.e(0x7e)
                    s.get_local(8); s.const_i32(48); s.e(0x6b)
                    s.e(0xac); s.e(0x7c); s.set_local(4)
                    end()
                else:
                    s.get_local(6); fconst(10.0); s.e(0xa2)
                    s.get_local(8); s.const_i32(48); s.e(0x6b)
                    s.e(0xb7); s.e(0xa0); s.set_local(6)
                    if frac:
                        s.get_local(3); s.const_i64(1)
                        s.e(0x7c); s.set_local(3)
                bump(); br(top); end(); end()
            sign_phase(False)
            digit_loop(False,False)
            has(); iff()
            load_c(); c_is(46); iff()          # '.'
            bump(); digit_loop(True,False)
            end(); end()
            has(); iff()
            load_c(); c_is(101); c_is(69); s.e(0x72)
            iff()                              # 'e' / 'E'
            bump(); sign_phase(True); digit_loop(False,True)
            end(); end()
            # scale = exp_sign*exp - frac_digits, clamped to
            # +-400 (val is 0 or >= 1 here, so past that the
            # result is already inf or zero)
            s.get_local(5); s.get_local(4); s.e(0x7e)
            s.get_local(3); s.e(0x7d); s.set_local(4)
            s.get_local(4); s.const_i64(400); s.e(0x55); iff()
            s.const_i64(400); s.set_local(4); end()
            s.get_local(4); s.const_i64(-400); s.e(0x53); iff()
            s.const_i64(-400); s.set_local(4); end()
            brk=block(); top=loop()
            s.get_local(4); s.const_i64(0); s.e(0x57)
            br_if(brk)
            s.get_local(6); fconst(10.0); s.e(0xa2)
            s.set_local(6)
            s.get_local(4); s.const_i64(1); s.e(0x7d)
            s.set_local(4); br(top); end(); end()
            brk=block(); top=loop()
            s.get_local(4); s.const_i64(0); s.e(0x59)
            br_if(brk)
            s.get_local(6); fconst(10.0); s.e(0xa3)
            s.set_local(6)
            s.get_local(4); s.const_i64(1); s.e(0x7c)
            s.set_local(4); br(top); end(); end()
            s.get_local(7); s.get_local(6); s.e(0xa2)
            return (["i64","i64","i64","i64","f64","f64","i32"],
                    bytes(s.body))
        if nm=="__tok_file_size":
            # locals: 2 fd, 3 errno; rights FD_READ|FD_SEEK=6
            path_open(0,6); iff()
            s.const_i64(-1); s.e(0x0f); end()
            load32(88); s.set_local(2)
            s.get_local(2); s.const_i64(0); s.const_i32(2)
            s.const_i32(96); s.call_idx(7)     # fd_seek END
            s.set_local(3)
            close_fd(2)
            s.get_local(3)
            s.const_i32(96); s.e(0x29); s.memarg(3,0)
            s.e(0x50); s.e(0x72); iff()        # errno/size 0
            s.const_i64(-1); s.e(0x0f); end()
            s.const_i32(96); s.e(0x29); s.memarg(3,0)
            return (["i32","i32"],bytes(s.body))
        if nm=="__tok_read_file":
            # locals: 4 total, 5 fd, 6 errno; rights FD_READ=2
            path_open(0,2); iff()
            s.const_i64(-1); s.e(0x0f); end()
            load32(88); s.set_local(5)
            brk=block(); top=loop()
            s.get_local(4); s.get_local(3); s.e(0x59)
            br_if(brk)                         # total >= cap
            set_iovec(lambda: (s.get_local(2),
                               s.get_local(4), s.e(0x7c)),
                      lambda: (s.get_local(3),
                               s.get_local(4), s.e(0x7d)))
            s.get_local(5); s.const_i32(64); s.const_i32(1)
            s.const_i32(72); s.call_idx(5)     # fd_read
            s.set_local(6)
            s.get_local(6); iff()
            close_fd(5); s.const_i64(-1); s.e(0x0f); end()
            load32(72); s.e(0x45); br_if(brk)  # EOF
            s.get_local(4); load32(72); s.extend_u()
            s.e(0x7c); s.set_local(4)
            br(top); end(); end()
            close_fd(5); s.get_local(4)
            return (["i64","i32","i32"],bytes(s.body))
        if nm=="__tok_write_file":
            # locals: 4 total, 5 fd; oflags CREAT|TRUNC=9,
            # rights FD_WRITE=64; 1 iff every byte landed
            path_open(9,64); iff()
            s.const_i64(0); s.e(0x0f); end()
            load32(88); s.set_local(5)
            brk=block(); top=loop()
            s.get_local(4); s.get_local(3); s.e(0x59)
            br_if(brk)                         # all written
            set_iovec(lambda: (s.get_local(2),
                               s.get_local(4), s.e(0x7c)),
                      lambda: (s.get_local(3),
                               s.get_local(4), s.e(0x7d)))
            s.get_local(5); s.const_i32(64); s.const_i32(1)
            s.const_i32(72); s.call_idx(0)     # fd_write
            iff()
            close_fd(5); s.const_i64(0); s.e(0x0f); end()
            load32(72); s.e(0x45); iff()       # zero write
            close_fd(5); s.const_i64(0); s.e(0x0f); end()
            s.get_local(4); load32(72); s.extend_u()
            s.e(0x7c); s.set_local(4)
            br(top); end(); end()
            close_fd(5); s.const_i64(1)
            return (["i64","i32"],bytes(s.body))
        if nm=="__tok_nargs":
            s.call_idx(s.ensure_index)
            s.get_global(4); s.extend_u()
            return ([],bytes(s.body))
        if nm in ("__tok_arg_len","__tok_arg_copy"):
            # locals: ptr (i32), i (i64); out-of-range is
            # len 0 / a no-op, matching the env contract
            ptr=1 if nm=="__tok_arg_len" else 2
            s.call_idx(s.ensure_index)
            s.get_local(0); s.const_i64(0); s.e(0x53)
            s.get_local(0); s.get_global(4); s.extend_u()
            s.e(0x59); s.e(0x72); iff()
            if nm=="__tok_arg_len": s.const_i64(0)
            s.e(0x0f); end()
            s.get_global(3)
            s.get_local(0); s.wrap_i32(); s.const_i32(4)
            s.e(0x6c); s.e(0x6a)
            s.e(0x28); s.memarg(2,0); s.set_local(ptr)
            brk=block(); top=loop()
            s.get_local(ptr); s.get_local(ptr+1); s.wrap_i32()
            s.e(0x6a); s.e(0x2d); s.memarg(0,0)
            s.e(0x45); br_if(brk)              # NUL
            if nm=="__tok_arg_copy":
                s.get_local(1); s.get_local(3); s.e(0x7c)
                s.wrap_i32()
                s.get_local(ptr); s.get_local(3); s.wrap_i32()
                s.e(0x6a); s.e(0x2d); s.memarg(0,0)
                s.extend_u(); s.e(0x3c); s.memarg(0,0)
            s.get_local(ptr+1); s.const_i64(1); s.e(0x7c)
            s.set_local(ptr+1)
            br(top); end(); end()
            if nm=="__tok_arg_len": s.get_local(2)
            return (["i32","i64"],bytes(s.body))
        # __wasi_ensure_args: fetch argv once into one arena
        # block ((argc+1) pointers, then the NUL-terminated
        # strings). On any errno argc is 0 and argv_ptr is
        # still set, so this never re-enters.
        # locals: 0 argc, 1 bufsize/errno, 2 block
        s.get_global(3); iff(); s.e(0x0f); end()
        s.const_i32(80); s.const_i32(84); s.call_idx(2)
        iff()                                  # args_sizes_get
        s.const_i32(0); s.set_global(4)
        s.const_i32(64); s.set_global(3)
        s.e(0x0f); end()
        load32(80); s.set_local(0)
        load32(84); s.set_local(1)
        s.get_local(0); s.const_i32(1); s.e(0x6a)
        s.const_i32(4); s.e(0x6c); s.get_local(1); s.e(0x6a)
        s.extend_u()
        s.call_idx(s.helper_index["__alloc"]); s.set_local(2)
        s.get_local(2); s.wrap_i32()
        s.get_local(2)
        s.get_local(0); s.const_i32(1); s.e(0x6a)
        s.const_i32(4); s.e(0x6c); s.extend_u(); s.e(0x7c)
        s.wrap_i32()
        s.call_idx(3)                          # args_get
        s.set_local(1)
        s.get_local(2); s.wrap_i32(); s.set_global(3)
        s.get_local(1); iff()
        s.const_i32(0); s.set_global(4)
        s.e(0x05)                              # else
        s.get_local(0); s.set_global(4)
        end()
        return (["i32","i32","i64"],bytes(s.body))



# ---------------------------------------------------------------- driver
LINK_RISCV="""ENTRY(_start)
SECTIONS { . = 0x80000000;
  .text : { *(.text) } .rodata : { *(.rodata) }
  .data : { *(.data) } .bss : { *(.bss) } }
"""

# Win32 imports the runtime uses; user externs not in this set are
# assumed to live in msvcrt.dll when cross-linking (see build_exe).
KERNEL32={"GetStdHandle","WriteFile","ReadFile","CreateFileA",
          "CloseHandle","GetFileSizeEx","ExitProcess",
          "GetCommandLineA","GetTickCount","Sleep","GetLastError",
          "SetConsoleOutputCP","QueryPerformanceCounter",
          "QueryPerformanceFrequency","GetModuleHandleA",
          "LoadLibraryA","GetProcAddress","VirtualAlloc",
          "VirtualFree","HeapAlloc","GetProcessHeap"}

def expand_uses(src,base_dir=".",seen=None,stack=None,name="<main>"):
    """Modules: leading `use "path.tok"` lines include another
    file's declarations (one namespace, include-once, cycles are
    an error). Paths resolve relative to the importing file.
    Only the leading block (blank/comment/use lines) is scanned,
    so a `use` line inside code is a parse error, not magic."""
    if seen is None: seen=set()
    if stack is None: stack=[]
    out=[]; leading=True
    for line in src.splitlines():
        stripped=line.strip()
        m=re.match(r'use\s+"([^"]+)"\s*(//.*)?$',stripped)
        if leading and m:
            path=os.path.normpath(os.path.join(base_dir,m.group(1)))
            if path in stack:
                raise Err("use cycle: "+" -> ".join(stack+[path]))
            if path in seen:
                out.append(f'// use "{m.group(1)}" (already included)')
                continue
            try:
                text=open(path,encoding="utf-8",errors="surrogateescape").read()
            except OSError:
                raise Err(f'use: cannot read {path}' +
                          ('' if name=="<main>"
                           else f' (from {name})'))
            seen.add(path)
            out.append(f'// ---- use "{m.group(1)}" ({path})')
            out.append(expand_uses(text,os.path.dirname(path) or ".",
                                   seen,stack+[path],path))
            out.append(f'// ---- end use "{m.group(1)}"')
            continue
        if stripped and not stripped.startswith("//"):
            leading=False
        out.append(line)
    return "\n".join(out)+"\n"


FLOAT_PRELUDE = """
// ---- float printing prelude (injected by tokc) ----
fn __tok_out_s(s:[]u8, err:bool) !io {
  if err { eprint(s) } else { print(s) }
}
fn __tok_out_i(v:i64, err:bool) !io {
  if err { eprint(v) } else { print(v) }
}
fn __tok_print_fixed(x:f64, err:bool) !io {
  ip := i64(x)
  frac := i64((x - f64(ip)) * 1000000.0 + 0.5)
  if frac == 1000000 { ip += 1; frac = 0 }
  __tok_out_i(ip, err)
  __tok_out_s(".", err)
  if frac == 0 { __tok_out_s("0", err); ret }
  buf := alloc(u8, 6)
  d := 100000
  for i in 0..6 {
    buf[i] = u8(48 + frac / d)
    frac = frac % d
    d = d / 10
  }
  n := 6
  for n > 1 && buf[n - 1] == '0' { n -= 1 }
  __tok_out_s(sub(buf, 0, n), err)
}
fn __tok_print_f64(x:f64) !io { __tok_f64(x, false) }
fn __tok_eprint_f64(x:f64) !io { __tok_f64(x, true) }
fn __tok_f64(x:f64, err:bool) !io {
  if x != x { __tok_out_s("nan", err); ret }
  if x == 0.0 {
    if 1.0 / x < 0.0 { __tok_out_s("-0.0", err) }
    else { __tok_out_s("0.0", err) }
    ret
  }
  if x < 0.0 { __tok_out_s("-", err); x = 0.0 - x }
  if x / 2.0 == x { __tok_out_s("inf", err); ret }
  e := 0
  if x >= 1000000000000000.0 || x < 0.0001 {
    for x >= 10.0 { x = x / 10.0; e += 1 }
    for x < 1.0 { x = x * 10.0; e -= 1 }
    __tok_print_fixed(x, err)
    __tok_out_s("e", err)
    __tok_out_i(e, err)
    ret
  }
  __tok_print_fixed(x, err)
}
"""
def _inject_libm(fns,target_name,lib):
    """Stage-2 math builtins: a call to sin/cos/.../pow with no
    user fn/extern of that name becomes an auto-declared extern
    libm call, so the ordinary extern path (C ABI, libc entry,
    link) applies. Targets with no libm (bare-metal riscv64,
    the wasm host contract) are a compile error naming the
    target, unless --lib (the host provides the symbol). A
    user-declared extern of the same name shadows this and is
    the linker's problem, as for any bare-metal extern."""
    defined={f[2] for f in fns if f[0]=="fn"}
    used={}
    def scan(x):
        if isinstance(x,tuple):
            if len(x)>=4 and x[0]=="call" and x[2] in LIBM and \
               x[2] not in defined and x[2] not in used:
                used[x[2]]=x[1]
            # loop invariants are compile-time only: a libm name
            # there is a shape error, not a runtime call
            parts=x[:-1] if x and x[0] in ("forrange","forslice",
                                           "forcond") else x
            for y in parts: scan(y)
        elif isinstance(x,list):
            for y in x: scan(y)
    # clauses/struct invariants are compile-time only too
    for f in fns:
        if f[0]=="global": scan(f[3])
        elif f[0]=="fn" and f[6] is not None: scan(f[6])
    for name,line in used.items():
        if not lib and target_name in ("riscv64","wasm",
                                       "wasm-wasi"):
            if target_name=="riscv64":
                raise Err(f"{name} is a libm builtin and target "
                          f"{target_name} has no libm (no libc); "
                          f"use a stage-1 builtin (sqrt/fabs/"
                          f"floor/ceil/round/trunc/fmin/fmax), "
                          f"declare `extern fn {name}` and "
                          f"provide it yourself, or build --lib "
                          f"for a host that links libm",line)
            raise Err(f"{name} is a libm builtin and target "
                      f"wasm/wasm-wasi has no libm (no libc); use "
                      f"a stage-1 builtin (sqrt/fabs/floor/ceil/"
                      f"round/trunc/fmin/fmax), declare the "
                      f"extern fn yourself and provide it, or "
                      f"build --lib for a host that links libm",
                      line)
        params=[("x","f64")] if LIBM[name]==1 else \
               [("x","f64"),("y","f64")]
        fns.append(("fn",line,name,params,"f64",False,None,False))
    return fns

def _needs_float_prelude(src):
    # mirrors tokc.tok needs_float_prelude exactly: an f64 type,
    # a float literal, or a math-builtin CALL. The builtin name
    # alone is not enough (bench loopsum/strscan use `round` as
    # a loop variable; injecting there broke wasm byte parity),
    # and whitespace/`//` comments may sit between name and `(`,
    # exactly as the lexer skips them (`sqrt //c\n (2)` is a call).
    # `_` separators may sit before the `.`/`e` (`1_.5`,
    # `1_e5` lex as floats too), so the digit run includes them
    if re.search(r"\bf64\b|\d[0-9_]*\.\d|\d[0-9_]*[eE][+-]?\d",src):
        return True
    for m in re.finditer(
            r"\b(?:sqrt|fabs|floor|ceil|round|trunc|fmin|fmax"
            r"|sin|cos|tan|asin|acos|atan2|atan|exp|log10|log2"
            r"|log|pow|hypot)\b",src):
        k=m.end()
        while k<len(src):
            if src[k] in " \t\r\n":
                k+=1; continue
            if src.startswith("//",k):
                nl=src.find("\n",k)
                k=len(src) if nl<0 else nl
                continue
            break
        if k<len(src) and src[k]=="(":
            return True
    return False

# ---------------------------------------------------------------- prove
# Promises (docs/PROOF.md), phase 4 (finishing phase):
# promise/ensures/decreases clauses on a pure fn signature,
# struct invariants, loop invariants (for-cond may add a
# decreases termination measure), and the promise-only
# sum(xs)/each(xs) builtins, proved at compile time with
# --prove. Exact rational Fourier-Motzkin elimination over
# linear forms (sound: PROVED means no integer counterexample
# exists); nonlinear products, division/modulo and element
# reads become atoms with sound linear facts when their
# sign/bounds/nonzero side goals are provable from context.
# Every intermediate and result must also stay inside i64
# range under the promise (Tok wraps on overflow, so a math
# proof without that would lie). Unprovable is a build error
# with a counterexample when one is findable (i64-only fns).
# tokc.tok mirrors this exactly (same subset, same verdicts);
# proof/tokprove.py is the standalone subset checker.
# Zero runtime cost: clauses/invariants never reach codegen, so
# proved code is byte-identical to the same program with them
# removed (modulo source comments).
from fractions import Fraction as _Frac
_I64LO, _I64HI = -(2**63), 2**63 - 1

def _lin(c=0): return {None: _Frac(c)}
def _ladd(a, b, s=1):
    r = dict(a)
    for k, v in b.items(): r[k] = r.get(k, _Frac(0)) + s * v
    return {k: v for k, v in r.items() if v or k is None}
def _lmul(a, k): return {v: c * k for v, c in a.items()}
def _isconst(a): return all(k is None for k in a)
def _atom(key): return {None: _Frac(0), key: _Frac(1)}

def _fm_unsat(cons):
    """True if a conjunction of (lin, strict) constraints
    (lin >= 0, or lin > 0 when strict) is unsatisfiable."""
    # integer coefficients: lin > 0  <=>  lin >= 1
    cons = [(_ladd(c, _lin(-1)) if s else dict(c), False)
            for c, s in cons]
    while True:
        rest = []
        for c, s in cons:
            if _isconst(c):
                v = c.get(None, _Frac(0))
                if (s and v <= 0) or (not s and v < 0): return True
            else: rest.append((c, s))
        cons = rest
        if not cons: return False
        var = next(k for c, _ in cons for k in c if k is not None)
        pos, neg, other = [], [], []
        for c, s in cons:
            a = c.get(var, _Frac(0))
            (pos if a > 0 else neg if a < 0 else other).append((c, s))
        new = list(other)
        for c1, s1 in pos:
            for c2, s2 in neg:
                a1, a2 = c1[var], c2[var]
                comb = _ladd(_lmul(c1, -a2), _lmul(c2, a1))
                new.append((comb, s1 or s2))
        cons = new
        if len(cons) > 4000:
            raise Err("promise proof too big (phase 4 limit)")

def _prove_err(fn, msg, line=None):
    raise Err(f"promise proof: {msg} in fn {fn[2]} "
              f"(phase 4 proves pure fns over i64/[]i64/struct "
              f"fields/!T; docs/PROOF.md)",
              line if line is not None else fn[1])

class _PCtx:
    """One fn being validated/proved: types, slice identities
    (sum/len atoms per identity), havoc counter, verdict."""
    def __init__(s, fn, types, user_fns, fns=None, mutates=None,
                 recursive=None):
        s.fn = fn; s.types = types; s.user_fns = user_fns
        s.fns = fns or {}
        s.mutates = mutates or set()
        # fns that can reach this fn (recursive/mutual calls
        # owe a decreases proof when this fn carries one)
        s.recursive = recursive or set()
        s.entry_measure = None   # decreases form at entry
        s.shape_only = False     # clause shape validation
        s.prod_cache = {}        # (factor forms) -> product atom
        s.div_cache = {}         # (a, b forms) -> (q, r) atoms
        s.pcons = []      # path cons at current eval site
        s.acons = []      # facts accumulated by div/read eval
        s.slice_atoms = []      # id -> (sum_key, len_key)
        s.base_slices = []
        s.havoc_n = 0
        s.proved = True; s.reason = None
    def fail(s, reason=None):
        s.proved = False
        if reason and not s.reason: s.reason = reason
    def err(s, msg, line=None): _prove_err(s.fn, msg, line)
    def new_slice(s, base=False):
        i = len(s.slice_atoms)
        s.slice_atoms.append((f"\0sum{i}", f"\0len{i}"))
        if base: s.base_slices.append(i)
        return i
    def sum_form(s, i): return _atom(s.slice_atoms[i][0])
    def len_form(s, i): return _atom(s.slice_atoms[i][1])
    def havoc(s):
        s.havoc_n += 1
        return _atom(f"\0havoc{s.havoc_n}")
    def members(s, ty): return s.types[ty]["members"]
    def invariant(s, ty):
        info = s.types.get(ty)
        return info.get("invariant") if info else None
    def is_struct(s, ty):
        return ty in s.types and s.types[ty]["kind"] == "struct"
    def clause_ty(s, ty):
        if ty in ("i64", "[]i64"): return True
        if ty.startswith("!") and not ty.startswith("!io"):
            return s.clause_ty(ty[1:])
        return s.is_struct(ty) and all(
            mt in ("i64", "[]i64") for _, mt in s.members(ty))
    def goal(s, cons, neg_arms, reason):
        """Prove a side goal (nonzero/bounds) or record failure."""
        if not all(_fm_unsat(cons + arm) for arm in neg_arms):
            s.fail(reason)
    def proves_ge(s, cons, form, k):
        # cons |- form >= k ?
        return _fm_unsat(cons + [(_ladd(_lin(k - 1), form,
                                         -1), False)])

def _pstate():
    return {"scalars": {}, "structs": {}, "slices": {},
            "types": {}, "each": {}, "results": {},
            "elems": {}}
def _pcopy(st):
    return {"scalars": dict(st["scalars"]),
            "structs": {k: (ty, dict(f))
                        for k, (ty, f) in st["structs"].items()},
            "slices": dict(st["slices"]),
            "types": dict(st["types"]),
            "results": dict(st["results"]),
            "elems": dict(st["elems"]),
            "each": {k: list(v) for k, v in st["each"].items()}}
def _range_cons(form):
    return [(_ladd(form, _lin(-_I64LO)), False),
            (_ladd(_lin(_I64HI), form, -1), False)]

def _slice_id(ctx, e, st):
    if e[0] == "var":
        if e[2] in st["slices"]: return st["slices"][e[2]]
        if e[2] in st["results"] and \
           st["results"][e[2]][0] == "[]i64":
            return st["results"][e[2]][2]
        if e[2] in st["types"]:
            ctx.err(f"variable {e[2]} is {st['types'][e[2]]}, "
                    f"not []i64", e[1])
        ctx.err(f"unknown variable {e[2]}", e[1])
    if e[0] == "field" and e[2][0] == "var":
        base = e[2][2]
        if base in st["structs"]:
            ty, fields = st["structs"][base]
            if e[3] not in fields:
                ctx.err(f"{ty} has no field {e[3]}", e[1])
            if dict(ctx.members(ty))[e[3]] != "[]i64":
                ctx.err(f"field {e[3]} is not []i64", e[1])
            return fields[e[3]]
        if base in st["results"] and \
           ctx.is_struct(st["results"][base][0]):
            ty, fields = st["results"][base][2]
            if e[3] not in fields:
                ctx.err(f"{ty} has no field {e[3]}", e[1])
            if dict(ctx.members(ty))[e[3]] != "[]i64":
                ctx.err(f"field {e[3]} is not []i64", e[1])
            return fields[e[3]]
        if base in st["types"]:
            ctx.err(f"variable {base} is {st['types'][base]}, "
                    f"not a struct", e[1])
        ctx.err(f"unknown variable {base}", e[1])
    ctx.err("sum/len/each needs a []i64 variable or field", e[1])

def _const_bounds(cons, form):
    """Tightest constant (lo, hi) for form from proportional
    constraints in cons (direct bounds like x <= 1000); either
    side None when no direct bound. The i64 range bounds every
    atom carries do not count: a side at the range edge is
    reported as None (not a useful bound)."""
    import math
    lo = hi = None
    for lin, strict in cons:
        alpha = None; ok = True
        for k in set(lin) | set(form):
            if k is None: continue
            fv, lv = form.get(k, _Frac(0)), lin.get(k, _Frac(0))
            if fv == 0:
                if lv != 0: ok = False; break
                continue
            r = lv / fv
            if alpha is None: alpha = r
            elif alpha != r: ok = False; break
        if not ok or not alpha: continue
        k0 = lin.get(None, _Frac(0)) - alpha * form.get(None,
                                                        _Frac(0))
        # alpha*form + k0 >= 0 (or > 0 when strict)
        if alpha > 0:
            b = math.floor(-k0 / alpha) + 1 if strict else \
                math.ceil(-k0 / alpha)
            lo = b if lo is None else max(lo, b)
        else:
            b = math.ceil(-k0 / alpha) - 1 if strict else \
                math.floor(-k0 / alpha)
            hi = b if hi is None else min(hi, b)
    if lo is not None and lo <= _I64LO: lo = None
    if hi is not None and hi >= _I64HI: hi = None
    return lo, hi

def _product(ctx, a, b, line):
    """x*y with non-constant factors: a product atom (same
    factors, same atom) plus sound linear facts, when each
    factor's sign or constant bounds are provable from the
    path context. Truly unbounded nonlinear is rejected
    honestly, never approximated. Overflow of the product
    itself is an obligation at the use site (obs), like every
    intermediate."""
    cons = ctx.pcons + ctx.acons
    square = a == b
    if ctx.shape_only:
        apos = aneg = bpos = bneg = False
        alo = ahi = blo = bhi = None
    else:
        apos = ctx.proves_ge(cons, a, 0)
        aneg = ctx.proves_ge(cons, _lmul(a, _Frac(-1)), 0)
        bpos = ctx.proves_ge(cons, b, 0)
        bneg = ctx.proves_ge(cons, _lmul(b, _Frac(-1)), 0)
        alo, ahi = _const_bounds(cons, a)
        blo, bhi = _const_bounds(cons, b)
        if apos: alo = 0 if alo is None else max(alo, 0)
        if aneg: ahi = 0 if ahi is None else min(ahi, 0)
        if bpos: blo = 0 if blo is None else max(blo, 0)
        if bneg: bhi = 0 if bhi is None else min(bhi, 0)
        if ctx.proves_ge(cons, a, 1):
            alo = 1 if alo is None else max(alo, 1)
        if ctx.proves_ge(cons, _lmul(a, _Frac(-1)), 1):
            ahi = -1 if ahi is None else min(ahi, -1)
        if ctx.proves_ge(cons, b, 1):
            blo = 1 if blo is None else max(blo, 1)
        if ctx.proves_ge(cons, _lmul(b, _Frac(-1)), 1):
            bhi = -1 if bhi is None else min(bhi, -1)
        a_ok = apos or aneg or (alo is not None and
                                ahi is not None)
        b_ok = bpos or bneg or (blo is not None and
                                bhi is not None)
        if not square and not (a_ok and b_ok):
            ctx.err("nonlinear term rejected: sign/bounds of "
                    "both factors not provable (phase 4 proves "
                    "x*y only with provable sign/bounds; "
                    "docs/PROOF.md)", line)
    fa, fb = frozenset(a.items()), frozenset(b.items())
    key = (fa, fb) if str(fa) <= str(fb) else (fb, fa)
    p = ctx.prod_cache.get(key)
    if p is None:
        p = ctx.havoc(); ctx.prod_cache[key] = p
    if ctx.shape_only: return p
    facts = []
    if square or (apos and bpos) or (aneg and bneg):
        facts.append((p, False))
    if (apos and bneg) or (aneg and bpos):
        facts.append((_lmul(p, _Frac(-1)), False))
    # monotonicity: a >= 0 and b >= blo  =>  p >= blo*a, etc.
    for form, pos, neg, lo, hi in ((a, apos, aneg, blo, bhi),
                                   (b, bpos, bneg, alo, ahi)):
        if pos and lo is not None:
            facts.append((_ladd(p, _lmul(form, _Frac(lo)), -1),
                          False))
        if pos and hi is not None:
            facts.append((_ladd(_lmul(form, _Frac(hi)), p, -1),
                          False))
        if neg and lo is not None:
            facts.append((_ladd(_lmul(form, _Frac(lo)), p, -1),
                          False))
        if neg and hi is not None:
            facts.append((_ladd(p, _lmul(form, _Frac(hi)), -1),
                          False))
    # constant corner bounds when both factors are bounded
    # (capped so the corner product itself fits i64)
    if None not in (alo, ahi, blo, bhi) and \
       max(abs(alo), abs(ahi), abs(blo), abs(bhi)) <= 3037000499:
        corners = [alo * blo, alo * bhi, ahi * blo, ahi * bhi]
        facts.append((_ladd(p, _lin(-min(corners))), False))
        facts.append((_ladd(_lin(max(corners)), p, -1), False))
    ctx.acons += facts
    return p

def _nested_call(ctx, e, st, obs):
    """Proved-fn call nested inside an i64 expression (phase
    4): i64-returning, non-mutating, single-arm ensures only;
    anything else binds first (whole-RHS call). Callee promise
    checked at the site, ensures assumed as facts."""
    name = e[2]
    callee = ctx.fns.get(name)
    if callee is None:
        ctx.err(f"unsupported expression (call to {name}); only "
                f"proved fns can be called in a proved fn", e[1])
    if callee[4] != "i64":
        ctx.err(f"nested call to {name} returns {callee[4]}; "
                f"only i64-returning proved fns nest in an "
                f"expression (bind it first)", e[1])
    if name in ctx.mutates:
        ctx.err(f"nested call to {name} may mutate slices; "
                f"bind it first", e[1])
    cons_in = ctx.pcons + ctx.acons
    saved_pcons, saved_acons = ctx.pcons, ctx.acons
    branches = list(_call_arms(ctx, e, st, cons_in, []))
    ctx.pcons = saved_pcons
    if any(ty is None for ty, *_ in branches):
        ctx.err("? propagation inside a nested call is not "
                "supported; bind it first", e[1])
    if len(branches) != 1:
        ctx.err(f"nested call to {name} has disjunctive "
                f"ensures; bind it first", e[1])
    ty, value, stb, consb, obsb = branches[0]
    ctx.acons = saved_acons + consb[len(cons_in):]
    if obs is not None: obs += obsb
    return value

def _lin_ev(ctx, e, st, clause=False, obs=None, ghosts=None):
    """AST expr -> linear form. clause=True inside
    promise/ensures/invariant (sum allowed); obs collects
    overflow obligations for runtime subexpressions."""
    tag = e[0]
    if tag == "int": return _lin(e[2])
    if tag == "bool": return _lin(1 if e[2] else 0)
    if tag == "var":
        if ghosts and e[2] in ghosts: return ghosts[e[2]]
        if e[2] in st["scalars"]: return st["scalars"][e[2]]
        if e[2] in st["results"] and \
           st["results"][e[2]][0] == "i64":
            return st["results"][e[2]][2]
        if e[2] in st["types"]:
            ctx.err(f"variable {e[2]} is {st['types'][e[2]]}, "
                    f"not i64", e[1])
        ctx.err(f"unknown variable {e[2]}", e[1])
    if tag == "field" and e[2][0] == "var":
        base = e[2][2]
        if base in st["structs"]:
            ty, fields = st["structs"][base]
            if e[3] not in fields:
                ctx.err(f"{ty} has no field {e[3]}", e[1])
            if dict(ctx.members(ty))[e[3]] != "i64":
                ctx.err(f"field {e[3]} is not i64", e[1])
            return fields[e[3]]
        if base in st["results"] and \
           ctx.is_struct(st["results"][base][0]):
            ty, fields = st["results"][base][2]
            if e[3] not in fields:
                ctx.err(f"{ty} has no field {e[3]}", e[1])
            if dict(ctx.members(ty))[e[3]] != "i64":
                ctx.err(f"field {e[3]} is not i64", e[1])
            return fields[e[3]]
        if base in st["types"]:
            ctx.err(f"variable {base} is {st['types'][base]}, "
                    f"not a struct", e[1])
        ctx.err(f"unknown variable {base}", e[1])
    if tag == "call" and e[2] in ("sum", "len", "each"):
        if e[2] == "each":
            ctx.err("each(xs) is only allowed as a top-level "
                    "conjunct comparison, e.g. each(xs) >= 0", e[1])
        if e[2] == "sum" and not clause:
            if e[2] in ctx.user_fns:
                ctx.err("unsupported expression (call); a "
                        "proved-fn call nested in an expression "
                        "must return i64 and not mutate slices, "
                        "or be the whole right-hand side of a "
                        "declaration, assignment or ret", e[1])
            ctx.err("sum is promise-only (docs/PROOF.md): it has "
                    "no runtime value", e[1])
        if len(e[3]) != 1:
            ctx.err(f"{e[2]}(xs) takes one slice", e[1])
        i = _slice_id(ctx, e[3][0], st)
        return ctx.sum_form(i) if e[2] == "sum" else ctx.len_form(i)
    if tag == "call" and e[2] == "err" and clause:
        if len(e[3]) != 1 or e[3][0][0] != "var" or \
           e[3][0][2] not in st["results"]:
            ctx.err("err(x) in a clause needs a !T variable",
                    e[1])
        return st["results"][e[3][0][2]][3]
    if tag == "call" and e[2] == "ok":
        ctx.err("ok(x) in a clause is a boolean predicate over "
                "a !T variable, not an i64 value", e[1])
    if tag == "call":
        if clause:
            ctx.err("calls are not allowed in a clause "
                    "(sum/len/each/err/ok only)", e[1])
        return _nested_call(ctx, e, st, obs)
    if tag == "index":
        sid = _slice_id(ctx, e[2], st)
        idx = _lin_ev(ctx, e[3], st, clause, obs, ghosts)
        if obs is not None: obs.append(idx)
        cons = ctx.pcons + ctx.acons
        lenf = ctx.len_form(sid)
        if not ctx.shape_only:
            ctx.goal(cons,
                     [[(_lmul(idx, _Frac(-1)), True)],
                      [(_ladd(idx, lenf, -1), False)]],
                     "index bounds not proved")
        key = (sid, frozenset(idx.items()))
        if key in st["elems"]:
            v = st["elems"][key]
            ctx.acons += _range_cons(v)
            for d, rhs in st["each"].get(sid, []):
                ctx.acons.append(
                    (_ladd(v, rhs, -1) if d > 0
                     else _ladd(rhs, v, -1), False))
            return v
        v = ctx.havoc()
        st["elems"][key] = v
        ctx.acons += _range_cons(v)
        for d, rhs in st["each"].get(sid, []):
            ctx.acons.append(
                (_ladd(v, rhs, -1) if d > 0
                 else _ladd(rhs, v, -1), False))
        return v
    if tag == "un" and e[2] == "-":
        r = _lmul(_lin_ev(ctx, e[3], st, clause, obs, ghosts),
                  _Frac(-1))
        if obs is not None: obs.append(r)
        return r
    if tag == "bin" and e[2] in ("/", "%"):
        a = _lin_ev(ctx, e[3], st, clause, obs, ghosts)
        b = _lin_ev(ctx, e[4], st, clause, obs, ghosts)
        cons = ctx.pcons + ctx.acons
        # b != 0, and not (a == i64lo && b == -1): both trap
        # (in a clause the same side goals keep the clause
        # proposition defined; shape validation defers them)
        if not ctx.shape_only:
            ctx.goal(cons, [[(_ladd(b, _lin(0)), False),
                             (_lmul(b, _Frac(-1)), False)]],
                     "division by zero not proved impossible")
            ctx.goal(cons,
                     [[(_ladd(a, _lin(-_I64LO - 1)), False),
                       (_ladd(_lin(_I64LO + 1), a, -1), False),
                       (_ladd(b, _lin(2)), False),
                       (_lmul(_ladd(b, _lin(0)), _Frac(-1)),
                        False)]],
                     "division overflow not proved impossible")
        # same dividend/divisor forms, same q/r atoms: a
        # division in a clause and the same division in the
        # body are the same value
        key = (frozenset(a.items()), frozenset(b.items()))
        if key in ctx.div_cache:
            q, r = ctx.div_cache[key]
        else:
            q, r = ctx.havoc(), ctx.havoc()
            ctx.div_cache[key] = (q, r)
        ctx.acons += _range_cons(q) + _range_cons(r)
        if _isconst(b):
            c = b.get(None, _Frac(0))
            if c != 0:
                # a == c*q + r, |r| < |c| (exact once the sign
                # of a is known, below)
                eq = _ladd(a, _lmul(q, c), -1)
                eq = _ladd(eq, r, -1)
                ctx.acons += [(eq, False),
                              (_lmul(eq, _Frac(-1)), False),
                              (_ladd(_lin(abs(c) - 1), r, -1),
                               False),
                              (_ladd(r, _lin(abs(c) - 1)), False)]
        # sign/bound facts that are linear once signs are
        # proved: r takes a's sign, |r| < |b| (sign cases),
        # |q| <= |a| and |r| <= |a| when a's sign is known,
        # q's sign from both signs. Unknown signs: only the
        # facts that stay linear (sound, weaker).
        bpos = ctx.proves_ge(cons, b, 1)
        bneg = ctx.proves_ge(cons, _lmul(b, _Frac(-1)), 1)
        apos = ctx.proves_ge(cons, a, 0)
        aneg = ctx.proves_ge(cons, _lmul(a, _Frac(-1)), 0)
        if apos:
            ctx.acons += [(r, False),
                          (_ladd(a, q, -1), False),
                          (_ladd(a, q), False),
                          (_ladd(a, r, -1), False)]
        if aneg:
            ctx.acons += [(_lmul(r, _Frac(-1)), False),
                          (_ladd(q, a, -1), False),
                          (_ladd(_lmul(a, _Frac(-1)), q, -1),
                           False),
                          (_ladd(r, a, -1), False)]
        if bpos:
            ctx.acons += [(_ladd(b, r, -1), True),
                          (_ladd(r, b), True)]
        if bneg:
            ctx.acons += [(_ladd(r, b, -1), True),
                          (_ladd(_lmul(b, _Frac(-1)), r, -1),
                           True)]
        if (apos and bpos) or (aneg and bneg):
            ctx.acons.append((q, False))
        if (apos and bneg) or (aneg and bpos):
            ctx.acons.append((_lmul(q, _Frac(-1)), False))
        if obs is not None:
            obs.append(q); obs.append(r)
        return q if e[2] == "/" else r
    if tag == "bin" and e[2] in ("+", "-", "*"):
        a = _lin_ev(ctx, e[3], st, clause, obs, ghosts)
        b = _lin_ev(ctx, e[4], st, clause, obs, ghosts)
        if e[2] == "+": r = _ladd(a, b)
        elif e[2] == "-": r = _ladd(a, b, -1)
        elif _isconst(a): r = _lmul(b, a.get(None, _Frac(0)))
        elif _isconst(b): r = _lmul(a, b.get(None, _Frac(0)))
        else: r = _product(ctx, a, b, e[1])
        if obs is not None: obs.append(r)
        return r
    ctx.err(f"unsupported expression ({tag})", e[1])

def _formula(ctx, e, st, neg=False, clause=True, obs=None,
             ghosts=None):
    """Boolean AST -> DNF: list of constraint conjunctions.
    neg=True gives the DNF of NOT e."""
    if e[0] == "bin" and e[2] in ("&&", "||"):
        conj = (e[2] == "&&") != neg
        a = _formula(ctx, e[3], st, neg, clause, obs, ghosts)
        b = _formula(ctx, e[4], st, neg, clause, obs, ghosts)
        if conj: return [x + y for x in a for y in b]
        return a + b
    if e[0] == "un" and e[2] == "!":
        return _formula(ctx, e[3], st, not neg, clause, obs, ghosts)
    if e[0] == "call" and e[2] == "ok":
        if not clause:
            ctx.err("ok(x) predicate is clause-only; use match "
                    "or ? in the body", e[1])
        if len(e[3]) != 1 or e[3][0][0] != "var" or \
           e[3][0][2] not in st["results"]:
            ctx.err("ok(x) in a clause needs a !T variable", e[1])
        tag = st["results"][e[3][0][2]][1]
        # ok <=> tag == 0
        if neg:
            return [[(_ladd(tag, _lin(-1)), False)]]
        return [[(_lmul(tag, _Frac(-1)), False)]]
    if e[0] == "bin" and e[2] in ("==", "!=", ">=", "<=", ">", "<"):
        d = _ladd(_lin_ev(ctx, e[3], st, clause, obs, ghosts),
                  _lin_ev(ctx, e[4], st, clause, obs, ghosts), -1)
        nd = _lmul(d, _Frac(-1))
        table = {">=": [[(d, False)]], ">": [[(d, True)]],
                 "<=": [[(nd, False)]], "<": [[(nd, True)]],
                 "==": [[(d, False), (nd, False)]],
                 "!=": [[(d, True)], [(nd, True)]]}
        if not neg: return table[e[2]]
        flip = {">=": "<", ">": "<=", "<=": ">", "<": ">=",
                "==": "!=", "!=": "=="}
        return table[flip[e[2]]]
    d = _lin_ev(ctx, e, st, clause, obs, ghosts)
    nd = _lmul(d, _Frac(-1))
    if neg: return [[(d, False), (nd, False)]]
    return [[(d, True)], [(nd, True)]]

def _formula_list(ctx, exprs, st, neg=False, ghosts=None):
    """DNF of a conjunction of clause exprs (neg: its negation)."""
    if neg:
        out = []
        for e in exprs:
            out += _formula(ctx, e, st, neg=True, ghosts=ghosts)
        return out
    arms = [[]]
    for e in exprs:
        dnf = _formula(ctx, e, st, ghosts=ghosts)
        arms = [a + b for a in arms for b in dnf]
    return arms

def _split_each(ctx, e, st, ghosts=None):
    """Split top-level conjuncts: each(xs) comparisons become
    (slice_id, dir, rhs_form) goals/bounds (dir +1: each >= rhs,
    -1: each <= rhs); the rest stay as formula exprs."""
    rest, goals = [], []
    def walk(x):
        if x[0] == "bin" and x[2] == "&&":
            walk(x[3]); walk(x[4]); return
        if x[0] == "bin" and x[2] in ("==", "!=", ">=", "<=",
                                       ">", "<"):
            sides = [y for y in (x[3], x[4])
                     if y[0] == "call" and y[2] == "each"]
            if sides:
                if len(sides) != 1 or x[2] == "!=":
                    ctx.err("each(xs) comparison must be "
                            "each(xs) >= c, <= c or == c", x[1])
                call = sides[0]
                if len(call[3]) != 1:
                    ctx.err("each(xs) takes one slice", x[1])
                i = _slice_id(ctx, call[3][0], st)
                other = x[4] if call is x[3] else x[3]
                rhs = _lin_ev(ctx, other, st, clause=True,
                              ghosts=ghosts)
                op = x[2] if call is x[3] else \
                    {">=": "<=", ">": "<", "<=": ">=",
                     "<": ">", "==": "=="}[x[2]]
                if op in (">=", ">"):
                    goals.append((i, 1, _ladd(rhs, _lin(1))
                                  if op == ">" else rhs))
                if op in ("<=", "<"):
                    goals.append((i, -1, _ladd(rhs, _lin(-1))
                                  if op == "<" else rhs))
                if op == "==":
                    goals.append((i, 1, rhs)); goals.append((i, -1, rhs))
                return
        rest.append(x)
    walk(e)
    return rest, goals

def _record_each(ctx, st, goals):
    """Assume each-bounds: record them on st, return axiom
    constraints (constant bound c: sum >= c*len / sum <= c*len)."""
    cons = []
    for i, d, rhs in goals:
        st["each"].setdefault(i, []).append((d, rhs))
        if _isconst(rhs):
            c = rhs.get(None, _Frac(0))
            ax = _ladd(ctx.sum_form(i),
                       _lmul(ctx.len_form(i), c), -1)
            cons.append((ax if d > 0 else _lmul(ax, _Frac(-1)),
                         False))
    return cons

def _check_each(ctx, st, cons, goals):
    """Every each-goal implied by a recorded bound + cons?"""
    for i, d, rhs in goals:
        ok = False
        for kd, kform in st["each"].get(i, []):
            if kd != d: continue
            # dir +1: known >= rhs  <=>  not (rhs - known >= 1)
            # dir -1: known <= rhs  <=>  not (known - rhs >= 1)
            diff = _ladd(rhs, kform, -1) if d > 0 else \
                _ladd(kform, rhs, -1)
            if _fm_unsat(cons + [(_ladd(diff, _lin(-1)), False)]):
                ok = True; break
        if not ok: return False
    return True

def _assume_clause(ctx, e, st, cons, ghosts=None):
    """Yield (state, cons) arms assuming clause/invariant e.
    Conjuncts are assumed left to right: a division/index/
    product side goal in a later conjunct may use earlier
    conjuncts (write the guard first: b != 0 && a / b >= 0).
    Facts from clause division/index/product atoms ride along
    in cons. Each-goals are recorded first, as before."""
    ctx.pcons = cons; ctx.acons = []
    rest, goals = _split_each(ctx, e, st, ghosts)
    st2 = _pcopy(st)
    cons2 = cons + ctx.acons + _record_each(ctx, st2, goals)
    arms = [(st2, cons2)]
    for conj in rest:
        # evaluate under each current arm, so a guard that
        # splits (b != 0) still guards later conjuncts
        new_arms = []
        for sta, consa in arms:
            ctx.pcons = consa; ctx.acons = []
            dnf = _formula(ctx, conj, st2, ghosts=ghosts)
            facts = ctx.acons
            new_arms += [(sta, consa + facts + arm)
                         for arm in dnf]
        arms = new_arms
    yield from arms

def _prove_clause(ctx, e, st, cons, ghosts=None, bounds_st=None):
    """True if clause/invariant e follows from cons (+ recorded
    each-bounds on bounds_st, default st). Side goals of
    division/index/product inside e must follow from cons
    (plus facts of earlier subexpressions)."""
    ctx.pcons = cons; ctx.acons = []
    rest, goals = _split_each(ctx, e, st, ghosts)
    facts0 = ctx.acons
    if not _check_each(ctx, bounds_st or st, cons + facts0,
                       goals):
        return False
    st2 = _pcopy(st)
    each = {k: list(v) for k, v in
            (bounds_st or st)["each"].items()}
    for i, d, rhs in goals:
        each.setdefault(i, []).append((d, rhs))
    st2["each"] = each
    ctx.pcons = cons + facts0; ctx.acons = []
    neg = _formula_list(ctx, rest, st2, neg=True, ghosts=ghosts)
    return all(_fm_unsat(cons + facts0 + ctx.acons + arm)
               for arm in neg)

def _pseudo_state(ctx, ty, value, st):
    """State where a struct's bare field names are in scope
    (struct invariant translation). Shares each-bounds with st."""
    _, fields = value
    ps = _pstate(); ps["each"] = st["each"]
    for fname, fty in ctx.members(ty):
        ps["types"][fname] = fty
        if fty == "i64": ps["scalars"][fname] = fields[fname]
        else: ps["slices"][fname] = fields[fname]
    return ps

def _assume_struct_inv(ctx, ty, value, st, cons):
    inv = ctx.invariant(ty)
    if inv is None:
        yield st, cons; return
    st2 = _pcopy(st)
    ps = _pseudo_state(ctx, ty, value, st2)
    for psa, consa in _assume_clause(ctx, inv, ps, cons):
        st3 = _pcopy(st2)
        st3["each"] = psa["each"]
        yield st3, consa

def _prove_struct_inv(ctx, ty, value, st, cons):
    inv = ctx.invariant(ty)
    if inv is None: return True
    ps = _pseudo_state(ctx, ty, value, st)
    return _prove_clause(ctx, inv, ps, cons, bounds_st=st)

def _check_obs(ctx, cons, obs):
    for ob in obs:
        for bound in (_ladd(ob, _lin(-_I64LO)),
                      _ladd(_lin(_I64HI), ob, -1)):
            if not _fm_unsat(cons + [(_lmul(bound, _Frac(-1)),
                                      True)]):
                return False
    return True

def _eval_struct(ctx, e, st, obs):
    """Struct value (ty, {field: form|slice_id}) from a struct
    literal or a struct variable copy."""
    if e[0] == "var" and e[2] in st["structs"]:
        ty, fields = st["structs"][e[2]]
        return ty, dict(fields)
    if e[0] == "structlit":
        ty = e[2]
        if not ctx.clause_ty(ty) or not ctx.is_struct(ty):
            ctx.err(f"struct {ty} is not a proved struct "
                    f"(fields must be i64/[]i64)", e[1])
        fields = {}
        for fname, fexpr in e[3]:
            fty = dict(ctx.members(ty))[fname]
            if fty == "i64":
                v = _lin_ev(ctx, fexpr, st, obs=obs)
                obs.append(v); fields[fname] = v
            else:
                fields[fname] = _slice_id(ctx, fexpr, st)
        return ty, fields
    ctx.err(f"unsupported expression ({e[0]})", e[1])

def _eval_value(ctx, e, st, obs, expected=None):
    """(type, value): i64 form, []i64 slice id, struct value,
    !T (inner_ty, tag_form, payload)."""
    if e[0] == "array":
        # []i64 literal: fresh identity, exact len/sum, cached
        # elements, each-bounds when elements are constant
        vals = []
        for x in e[2]:
            v = _lin_ev(ctx, x, st, obs=obs)
            obs.append(v); vals.append(v)
        sid = ctx.new_slice()
        lenf, sumf = ctx.len_form(sid), ctx.sum_form(sid)
        total = _lin(0)
        for v in vals: total = _ladd(total, v)
        for form, want in ((lenf, _lin(len(vals))),
                           (sumf, total)):
            eq = _ladd(form, want, -1)
            ctx.acons += [(eq, False),
                          (_lmul(eq, _Frac(-1)), False)]
        for i, v in enumerate(vals):
            st["elems"][(sid, frozenset(_lin(i).items()))] = v
        if vals and all(_isconst(v) for v in vals):
            cs = [v.get(None, _Frac(0)) for v in vals]
            st["each"].setdefault(sid, []).append(
                (1, _lin(min(cs))))
            st["each"][sid].append((-1, _lin(max(cs))))
        return "[]i64", sid
    if e[0] == "structlit":
        ty, fields = _eval_struct(ctx, e, st, obs)
        return ty, (ty, fields)
    if e[0] == "var" and e[2] in st["types"]:
        ty = st["types"][e[2]]
        if ty == "[]i64": return ty, st["slices"][e[2]]
        if ty in st["results"] or e[2] in st["results"]:
            return ty, st["results"][e[2]]
        if ctx.is_struct(ty):
            return ty, (ty, dict(st["structs"][e[2]][1]))
    if e[0] == "field" and e[2][0] == "var" and \
       e[2][2] in st["structs"]:
        bty, fields = st["structs"][e[2][2]]
        if e[3] in fields and \
           dict(ctx.members(bty))[e[3]] == "[]i64":
            return "[]i64", fields[e[3]]
    if e[0] == "call" and e[2] in ("ok", "err"):
        if expected is None or not expected.startswith("!"):
            ctx.err(f"{e[2]}(...) in a proved fn needs a !T "
                    f"context (ret or assignment)", e[1])
        inner = expected[1:]
        if len(e[3]) != 1:
            ctx.err(f"{e[2]}(...) takes one value", e[1])
        if e[2] == "ok":
            ty, value = _eval_value(ctx, e[3][0], st, obs, inner)
            if ty != inner:
                ctx.err(f"ok value is {ty}, expected {inner}",
                        e[1])
            code = value if inner == "i64" else _lin(0)
            return expected, (inner, _lin(0), value, code)
        v = _lin_ev(ctx, e[3][0], st, obs=obs)
        obs.append(v)
        if inner == "i64":
            payload = v
        else:
            payload, pcons, _ = _fresh_value(ctx, inner)
            ctx.acons += pcons
        return expected, (inner, _lin(1), payload, v)
    v = _lin_ev(ctx, e, st, obs=obs)
    obs.append(v)
    return "i64", v

def _bind(st, name, ty, value):
    st["types"][name] = ty
    st["scalars"].pop(name, None); st["slices"].pop(name, None)
    st["structs"].pop(name, None); st["results"].pop(name, None)
    if ty == "i64": st["scalars"][name] = value
    elif ty == "[]i64": st["slices"][name] = value
    elif ty.startswith("!"): st["results"][name] = value
    else: st["structs"][name] = value

def _fresh_value(ctx, ty, named=None):
    """Fresh symbolic value of clause type ty + entry cons +
    fresh slice ids (empty/nonempty branching owed by caller).
    named: atom name prefix (params/ret) or None for havoc."""
    cons, fresh = [], []
    def atom(suffix=""):
        return _atom(named + suffix) if named else ctx.havoc()
    if ty == "i64":
        v = atom(); cons += _range_cons(v); return v, cons, fresh
    if ty == "[]i64":
        i = ctx.new_slice(); fresh.append(i)
        cons.append((ctx.len_form(i), False))
        return i, cons, fresh
    if ty.startswith("!"):
        inner = ty[1:]
        tag = atom("\0tag") if named else ctx.havoc()
        cons += [(tag, False), (_ladd(_lin(1), tag, -1), False)]
        payload, c2, f2 = _fresh_value(ctx, inner, named)
        if inner == "i64":
            code = payload
        else:
            code = atom("\0err") if named else ctx.havoc()
            cons += _range_cons(code)
        return (inner, tag, payload, code), cons + c2, \
            fresh + f2
    fields = {}
    for fname, fty in ctx.members(ty):
        v, c2, f2 = _fresh_value(
            ctx, fty, named + "." + fname if named else None)
        fields[fname] = v; cons += c2; fresh += f2
    return (ty, fields), cons, fresh

def _empty_arms(ctx, fresh):
    """Yield cons arms: each fresh slice empty (len=sum=0) or
    nonempty (len>=1), like base slices in _prove_fn."""
    if not fresh:
        yield []; return
    i = fresh[0]
    lenf, sumf = ctx.len_form(i), ctx.sum_form(i)
    empty = [(_lmul(lenf, _Frac(-1)), False), (sumf, False),
             (_lmul(sumf, _Frac(-1)), False)]
    nonempty = [(_ladd(lenf, _lin(-1)), False)]
    for arm in (empty, nonempty):
        for rest in _empty_arms(ctx, fresh[1:]):
            yield arm + rest

def _value_slice_ids(ctx, ty, value):
    if ty == "[]i64": return [value]
    if ty.startswith("!"):
        return _value_slice_ids(ctx, value[0], value[2]) \
            if value[0] != "i64" else []
    if ctx.is_struct(ty):
        return [value[1][f] for f, mt in ctx.members(ty)
                if mt == "[]i64"]
    return []

def _havoc_slices(ctx, st, ids):
    """Copy of st with slice ids havoced (mutation frame):
    aliases rebind to a fresh identity, len preserved, each
    bounds and element cache dropped. Returns (st, cons)."""
    st2 = _pcopy(st); cons = []
    for old in ids:
        new = ctx.new_slice()
        cons.append((_ladd(ctx.len_form(new),
                           ctx.len_form(old), -1), False))
        cons.append((_ladd(ctx.len_form(old),
                           ctx.len_form(new), -1), False))
        for name in list(st2["slices"]):
            if st2["slices"][name] == old:
                st2["slices"][name] = new
        for name, (ty, fields) in list(st2["structs"].items()):
            if old in fields.values():
                fields = {k: (new if v == old else v)
                          for k, v in fields.items()}
                st2["structs"][name] = (ty, fields)
        for name, (inner, tag, payload, code) in \
                list(st2["results"].items()):
            if inner == "[]i64" and payload == old:
                st2["results"][name] = (inner, tag, new, code)
            elif ctx.is_struct(inner) and \
                    old in payload[1].values():
                fields = {k: (new if v == old else v)
                          for k, v in payload[1].items()}
                st2["results"][name] = (inner, tag,
                                        (inner, fields), code)
        st2["each"].pop(old, None)
    if ids: st2["elems"] = {}
    return st2, cons

def _rhs_arms(ctx, e, st, cons, obs, expected=None):
    """Yield (ty, value, st, cons, obs) for a whole right-hand
    side: plain value, proved-fn call, match, try ?, ok/err.
    Branching: call ensures arms, match arms, try ok arm (the
    err arm is yielded as ty None with the ret value)."""
    ctx.pcons = cons; ctx.acons = []
    if e[0] == "call" and e[2] not in ("ok", "err", "sum",
                                       "len", "each"):
        yield from _call_arms(ctx, e, st, cons, obs)
        return
    if e[0] == "try":
        for ty, value, st1, cons1, obs1 in _rhs_arms(
                ctx, e[2], st, cons, obs):
            if not ty.startswith("!"):
                ctx.err("? needs a !T value", e[1])
            inner, tag, payload, code = value
            # err arm: propagate as ret (ty None marker)
            yield None, (ty, (inner, _lin(1), payload, code)), \
                st1, \
                cons1 + [(_ladd(tag, _lin(-1)), False)], obs1
            # ok arm: payload value
            yield inner, payload, st1, \
                cons1 + [(_lmul(tag, _Frac(-1)), False)], obs1
        return
    if e[0] == "match":
        for ty, value, st1, cons1, obs1 in _rhs_arms(
                ctx, e[2], st, cons, obs):
            if not ty.startswith("!"):
                ctx.err("match in a proved fn needs a !T value "
                        "(phase 4)", e[1])
            inner, tag, payload, code = value
            for variant, binding, arm_e, is_block in e[3]:
                if is_block:
                    ctx.err("match block arms in a proved fn "
                            "are not supported (phase 4)", e[1])
                if variant not in ("Ok", "Err", None):
                    ctx.err("match in a proved fn needs Ok/Err "
                            "arms (phase 4)", e[1])
                st2 = _pcopy(st1); cons2 = list(cons1)
                if variant == "Ok":
                    cons2.append((_lmul(tag, _Frac(-1)), False))
                    bty, bval = inner, payload
                elif variant == "Err":
                    cons2.append((_ladd(tag, _lin(-1)), False))
                    bty, bval = "i64", code
                else:
                    bty = bval = None
                if binding:
                    if binding in st2["types"]:
                        ctx.err(f"match binding {binding} shadows "
                                f"an existing variable in proved "
                                f"fn (rename it)", e[1])
                    _bind(st2, binding, bty, bval)
                for ty2, v2, st3, cons3, obs3 in _rhs_arms(
                        ctx, arm_e, st2, cons2, obs1, expected):
                    if binding:
                        st3 = _pcopy(st3)
                        for k in ("types", "scalars", "slices",
                                  "structs", "results"):
                            st3[k].pop(binding, None)
                    yield ty2, v2, st3, cons3, obs3
        return
    ty, value = _eval_value(ctx, e, st, obs, expected)
    yield ty, value, st, cons + ctx.acons, obs

def _call_arms(ctx, e, st, cons, obs):
    """Proved-fn call as whole RHS (nested i64 calls funnel
    here too): check callee promise (and struct invariants)
    at the call site, assume ensures (and return invariant)
    as facts, havoc mutated slice args. Recursion is partial
    correctness unless the caller carries decreases, in which
    case a recursive/mutual call must prove the callee
    measure nonnegative and strictly below the caller's
    entry measure (total correctness)."""
    name = e[2]
    callee = ctx.fns.get(name)
    if callee is None:
        ctx.err(f"unsupported expression (call to {name}); only "
                f"proved fns can be called in a proved fn", e[1])
    cl = _clauses(callee)
    inv_ret = ctx.is_struct(callee[4]) and \
        ctx.invariant(callee[4]) is not None
    if callee[5] or callee[6] is None:
        ctx.err(f"call to {name} in a proved fn: callee must "
                f"be pure", e[1])
    if not cl and not inv_ret:
        ctx.err(f"call to unproved fn {name} in a proved fn "
                f"(give it promise/ensures)", e[1])
    if len(e[3]) != len(callee[3]):
        ctx.err(f"call to {name} takes {len(callee[3])} "
                f"arguments", e[1])
    # evaluate args (branching: nested call/match/try args)
    def eval_args(i, st1, cons1, obs1, acc):
        if i == len(e[3]):
            yield acc, None, st1, cons1, obs1; return
        for ty, value, st2, cons2, obs2 in _rhs_arms(
                ctx, e[3][i], st1, cons1, obs1,
                callee[3][i][1]):
            if ty is None:
                yield None, value, st2, cons2, obs2; continue
            if ty != callee[3][i][1]:
                ctx.err(f"argument {i + 1} to {name} is {ty}, "
                        f"expected {callee[3][i][1]}", e[1])
            yield from eval_args(i + 1, st2, cons2, obs2,
                                 acc + [(ty, value)])
    for args, propagated, st1, cons1, obs1 in eval_args(
            0, st, cons, obs, []):
        if args is None:   # try ? err propagation in an arg
            yield None, propagated, st1, cons1, obs1
            continue
        # callee entry state: params at arg values
        entry = _pstate(); entry["each"] = st1["each"]
        for (pname, pty), (ty, value) in zip(callee[3], args):
            _bind(entry, pname, pty, value)
        promise, ensures, callee_dec = cl if cl else \
            (None, None, None)
        if promise is not None and not _prove_clause(
                ctx, promise, entry, cons1, bounds_st=st1):
            ctx.fail(f"promise of {name} not proved at call "
                     f"site")
        for (pname, pty), (ty, value) in zip(callee[3], args):
            if ctx.is_struct(pty) and \
                    ctx.invariant(pty) is not None:
                if not _prove_struct_inv(ctx, pty, value, st1,
                                         cons1):
                    ctx.fail(f"promise of {name} not proved at "
                             f"call site")
            if pty.startswith("!") and \
                    ctx.is_struct(pty[1:]) and \
                    ctx.invariant(pty[1:]) is not None:
                tag = value[1]
                if not _prove_struct_inv(
                        ctx, pty[1:], value[2], st1,
                        cons1 + [(_lmul(tag, _Frac(-1)),
                                  False)]):
                    ctx.fail(f"promise of {name} not proved at "
                             f"call site")
        if ctx.entry_measure is not None and \
           name in ctx.recursive:
            if callee_dec is None:
                ctx.fail(f"termination not proved: recursive "
                         f"call to {name} has no decreases "
                         f"clause")
            else:
                ctx.pcons = cons1; ctx.acons = []
                measure = _lin_ev(ctx, callee_dec, entry,
                                  clause=True)
                cons1 = cons1 + ctx.acons
                if not ctx.proves_ge(cons1, measure, 0):
                    ctx.fail("decreases measure not proved "
                             "nonnegative")
                elif not ctx.proves_ge(
                        cons1,
                        _ladd(ctx.entry_measure, measure, -1),
                        1):
                    ctx.fail(f"decreases measure not proved to "
                             f"decrease at recursive call to "
                             f"{name}")
        ret_ty = callee[4]
        value, vcons, fresh = _fresh_value(ctx, ret_ty)
        branches = [(st1, cons1 + vcons + arm)
                    for arm in _empty_arms(ctx, fresh)]
        if ensures is not None:
            nxt = []
            for stb, consb in branches:
                stc = _pcopy(entry); stc["each"] = stb["each"]
                _bind(stc, "ret", ret_ty, value)
                for stc2, cons2 in _assume_clause(
                        ctx, ensures, stc, consb):
                    stb2 = _pcopy(stb)
                    stb2["each"] = stc2["each"]
                    nxt.append((stb2, cons2))
            branches = nxt
        if inv_ret:
            nxt = []
            for stb, consb in branches:
                for stb2, cons2 in _assume_struct_inv(
                        ctx, ret_ty, value, stb, consb):
                    nxt.append((stb2, cons2))
            branches = nxt
        if ret_ty.startswith("!") and \
                ctx.is_struct(ret_ty[1:]) and \
                ctx.invariant(ret_ty[1:]) is not None:
            nxt = []
            for stb, consb in branches:
                tag = value[1]
                nxt.append((stb, consb +
                            [(_ladd(tag, _lin(-1)), False)]))
                for stb2, cons2 in _assume_struct_inv(
                        ctx, ret_ty[1:], value[2], stb,
                        consb + [(_lmul(tag, _Frac(-1)),
                                  False)]):
                    nxt.append((stb2, cons2))
            branches = nxt
        # mutation frame: callee may mutate slice args
        if name in ctx.mutates:
            ids = []
            for (pname, pty), (ty, avalue) in zip(callee[3],
                                                  args):
                ids += _value_slice_ids(ctx, pty, avalue)
            nxt = []
            for stb, consb in branches:
                stb2, hcons = _havoc_slices(ctx, stb, ids)
                nxt.append((stb2, consb + hcons))
            branches = nxt
        robs = list(obs1)
        if ret_ty == "i64": robs.append(value)
        elif ctx.is_struct(ret_ty):
            robs += [value[1][f] for f, mt in
                     ctx.members(ret_ty) if mt == "i64"]
        elif ret_ty.startswith("!") and value[0] == "i64":
            robs.append(value[2])
        for stb, consb in branches:
            yield ret_ty, value, stb, consb, robs


def _assigned(body, mutates=None):
    """Names assigned/mutated in a loop body, names declared,
    nested loop variables, and whole-variable assignments
    (slice rebinding in a loop stays rejected; element
    mutation and mutating calls havoc instead)."""
    assigned, declared, loopvars, whole = set(), set(), set(), set()
    mutates = mutates or set()
    def base_name(e):
        if e[0] == "var": return e[2]
        if e[0] == "field" and e[2][0] == "var": return e[2][2]
        return None
    def scan_expr(e):
        if isinstance(e, tuple):
            if e and e[0] == "call" and e[2] in mutates:
                for a in e[3]:
                    n = base_name(a)
                    if n: assigned.add(n)
            for y in e[2:]: scan_expr(y)
        elif isinstance(e, list):
            for y in e: scan_expr(y)
    def walk(stmts):
        for s in stmts:
            tag = s[0]
            scan_expr(s)
            if tag == "decl": declared.add(s[2])
            elif tag == "assign":
                t = s[2]
                if t[0] == "var":
                    assigned.add(t[2]); whole.add(t[2])
                elif t[0] in ("field", "index"):
                    n = base_name(t[2]) if t[0] == "index" \
                        else base_name(t)
                    if n: assigned.add(n)
                    if t[0] == "field" and n: whole.add(n)
            elif tag == "if": walk(s[3]); walk(s[4])
            elif tag == "forrange":
                loopvars.add(s[2]); walk(s[5])
            elif tag == "forslice":
                loopvars.add(s[2]); walk(s[4])
            elif tag == "forcond": walk(s[3])
    walk(body)
    return assigned, declared, loopvars, whole

def _havoc(ctx, st, names):
    """Copy of st with assigned/mutated vars havoced (fresh
    atoms/identities); returns (state, extra constraints).
    Mutated slices keep len, lose sum/each/element facts."""
    st2 = _pcopy(st); cons = []
    st2["elems"] = {}
    for name in sorted(names):
        if name not in st2["types"]: continue
        ty = st2["types"][name]
        if ty == "i64":
            f = ctx.havoc(); st2["scalars"][name] = f
            cons += _range_cons(f)
        elif ty == "[]i64":
            old = st2["slices"][name]
            st2, hcons = _havoc_slices(ctx, st2, [old])
            cons += hcons
        elif ty.startswith("!"):
            value, vcons, _ = _fresh_value(ctx, ty)
            st2["results"][name] = value; cons += vcons
        elif ctx.is_struct(ty):
            fields = dict(st2["structs"][name][1])
            for fname, fty in ctx.members(ty):
                if fty == "i64":
                    f = ctx.havoc(); fields[fname] = f
                    cons += _range_cons(f)
                else:
                    st2, hcons = _havoc_slices(
                        ctx, st2, [fields[fname]])
                    cons += hcons
                    fields = dict(st2["structs"][name][1])
            st2["structs"][name] = (ty, fields)
    return st2, cons

def _exec_loop(ctx, s, st, cons, obs):
    """Prove a loop invariant; yield (kind, value, state, cons,
    obs) exits: kind "end" for normal/break exit (continuation
    runs), "ret" for a ret inside the loop (ensures/struct
    invariant are proved on that path by the caller, under
    invariant + loop-condition + break/ret-path facts).
    Continue re-proves the invariant (and decreases measure)
    exactly like falling off the body end."""
    tag, line = s[0], s[1]
    inv = s[-1]
    dec = None
    if inv is not None and inv[0] == "bin" and \
       inv[2] == "decreases":
        inv, dec = inv[3], inv[4]
        if tag != "forcond":
            ctx.err("decreases is only for for-cond loops "
                    "(for-range/for-slice terminate by "
                    "construction)", line)
    body = s[5] if tag == "forrange" else \
        s[4] if tag == "forslice" else s[3]
    if inv is None:
        ctx.err("loop without invariant in proved fn "
                "(state an invariant clause)", line)
    assigned, declared, loopvars, whole = _assigned(
        body, ctx.mutates)
    outer = assigned - declared - loopvars
    def jump_exits(kind, value, ste, conse, obse):
        # break/ret path out of the preservation execution:
        # invariant at the head + condition + path facts are
        # already in conse; body overflow obligations are
        # checked on this path
        if kind == "break":
            if not _check_obs(ctx, conse, obse):
                ctx.fail("overflow in loop body not proved")
            ste2 = _pcopy(ste)
            for name in declared:
                if name not in st["types"]:
                    for k in ("types", "scalars", "slices",
                              "structs", "results"):
                        ste2[k].pop(name, None)
            yield "end", None, ste2, conse, obs
        elif kind == "ret":
            yield "ret", value, ste, conse, obs + obse
    # whole-slice rebinding must be stable across the loop;
    # element mutation / mutating calls havoc the identity
    for name in sorted(outer & whole):
        ty = st["types"].get(name)
        if ty == "[]i64":
            ctx.err(f"assignment to slice variable {name} inside "
                    f"proved loop is not supported (phase 4)", line)
        if ty and ctx.is_struct(ty) and \
           any(mt == "[]i64" for _, mt in ctx.members(ty)):
            # field assignment to an i64 field is fine (havoc
            # keeps the slice identity); whole-struct assignment
            # is caught in _exec_stmts via the same check there
            pass
    var = s[2] if tag in ("forrange", "forslice") else None
    if var is not None:
        if var in st["types"]:
            ctx.err(f"loop variable {var} shadows an existing "
                    f"variable in proved fn (rename it; phase 2)",
                    line)
        if var in assigned:
            ctx.err(f"assignment to loop variable {var} inside "
                    f"proved loop is rejected", line)
    if tag == "forrange":
        bound_vars = set()
        def collect(e):
            if isinstance(e, tuple):
                if e and e[0] == "var": bound_vars.add(e[2])
                for y in e[2:]: collect(y)
            elif isinstance(e, list):
                for y in e: collect(y)
        collect(s[3]); collect(s[4])
        bad = sorted(bound_vars & outer)
        if bad:
            ctx.err(f"assignment to loop bound variable {bad[0]} "
                    f"inside proved loop is rejected", line)
        bobs = []
        ctx.pcons = cons; ctx.acons = []
        lo = _lin_ev(ctx, s[3], st, obs=bobs)
        hi = _lin_ev(ctx, s[4], st, obs=bobs)
        cons = cons + ctx.acons
        obs = obs + bobs + [lo, hi]
        # initiation: invariant at i = lo
        st0 = _pcopy(st); _bind(st0, var, "i64", lo)
        if not _prove_clause(ctx, inv, st0, cons):
            ctx.fail("loop invariant initiation not proved")
        # preservation: havoc assigned + i, assume invariant
        # and lo <= i < hi, run body, prove invariant at i+1
        stp, hcons = _havoc(ctx, st, outer)
        iform = ctx.havoc(); _bind(stp, var, "i64", iform)
        cons_p = cons + hcons + _range_cons(iform) + \
            [(_ladd(iform, lo, -1), False),
             (_ladd(hi, iform, -1), True)]
        for stp2, cons_p2 in _assume_clause(ctx, inv, stp, cons_p):
            for kind, value, ste, conse, obse in _exec_stmts(
                    ctx, body, stp2, cons_p2, [], in_loop=True):
                if kind in ("break", "ret"):
                    yield from jump_exits(kind, value, ste,
                                          conse, obse)
                    continue
                stn = _pcopy(ste)
                _bind(stn, var, "i64", _ladd(iform, _lin(1)))
                if not _prove_clause(ctx, inv, stn, conse):
                    ctx.fail("loop invariant preservation "
                             "not proved")
                if not _check_obs(ctx, conse, obse):
                    ctx.fail("overflow in loop body not proved")
        # exit: not ran (i = lo, vars unchanged) or ran
        # (i = hi, assigned vars havoced); invariant holds
        st_a = _pcopy(st); _bind(st_a, var, "i64", lo)
        cons_a = cons + [(_ladd(lo, hi, -1), False)]
        for ste, conse in _assume_clause(ctx, inv, st_a, cons_a):
            yield "end", None, ste, conse, obs
        st_b, hcons = _havoc(ctx, st, outer)
        _bind(st_b, var, "i64", hi)
        cons_b = cons + hcons + [(_ladd(hi, lo, -1), True)]
        for ste, conse in _assume_clause(ctx, inv, st_b, cons_b):
            yield "end", None, ste, conse, obs
        return
    if tag == "forslice":
        for g in ("seen", "count"):
            if g in st["types"]:
                ctx.err(f"ghost {g} shadows an existing variable "
                        f"in proved fn (rename it; phase 2)", line)
        # slice expression type must be []i64
        sty = None
        if s[3][0] == "var": sty = st["types"].get(s[3][2])
        elif s[3][0] == "field" and s[3][2][0] == "var" and \
                s[3][2][2] in st["structs"]:
            bty = st["structs"][s[3][2][2]][0]
            sty = dict(ctx.members(bty)).get(s[3][3])
        if sty != "[]i64":
            ctx.err("proved for-slice loop needs a []i64 slice",
                    line)
        sid = _slice_id(ctx, s[3], st)
        base = s[3][2] if s[3][0] == "var" else s[3][2][2]
        if base in outer:
            ctx.err(f"assignment to loop slice variable {base} "
                    f"inside proved loop is rejected", line)
        sumf, lenf = ctx.sum_form(sid), ctx.len_form(sid)
        # initiation: seen = 0, count = 0
        ghosts0 = {"seen": _lin(0), "count": _lin(0)}
        if not _prove_clause(ctx, inv, st, cons, ghosts=ghosts0):
            ctx.fail("loop invariant initiation not proved")
        # preservation: havoc assigned, element x (each-bounds
        # apply), ghosts seen/count (count < len, seen bounded
        # by constant each-bounds times count)
        stp, hcons = _havoc(ctx, st, outer)
        xform = ctx.havoc(); _bind(stp, var, "i64", xform)
        seenf, countf = ctx.havoc(), ctx.havoc()
        ghosts = {"seen": seenf, "count": countf}
        cons_p = cons + hcons + _range_cons(xform) + \
            [(countf, False), (_ladd(lenf, countf, -1), True)]
        for d, rhs in st["each"].get(sid, []):
            cons_p.append((_ladd(xform, rhs, -1) if d > 0
                           else _ladd(rhs, xform, -1), False))
            if _isconst(rhs):
                c = rhs.get(None, _Frac(0))
                ax = _ladd(seenf, _lmul(countf, c), -1)
                cons_p.append((ax if d > 0
                               else _lmul(ax, _Frac(-1)), False))
                # remaining elements (len-count-1 of them) also
                # satisfy the bound: sum >= seen + x +
                # c*(len-count-1) for each >= c (mirrored <=)
                rem = _ladd(_ladd(lenf, countf, -1), _lin(-1))
                ax2 = _ladd(_ladd(sumf, seenf, -1), xform, -1)
                ax2 = _ladd(ax2, _lmul(rem, c), -1)
                cons_p.append((ax2 if d > 0
                               else _lmul(ax2, _Frac(-1)), False))
        for stp2, cons_p2 in _assume_clause(ctx, inv, stp, cons_p,
                                            ghosts=ghosts):
            for kind, value, ste, conse, obse in _exec_stmts(
                    ctx, body, stp2, cons_p2, [], in_loop=True):
                if kind in ("break", "ret"):
                    yield from jump_exits(kind, value, ste,
                                          conse, obse)
                    continue
                gn = {"seen": _ladd(seenf, xform),
                      "count": _ladd(countf, _lin(1))}
                if not _prove_clause(ctx, inv, ste, conse,
                                     ghosts=gn):
                    ctx.fail("loop invariant preservation "
                             "not proved")
                if not _check_obs(ctx, conse, obse):
                    ctx.fail("overflow in loop body not proved")
        # exit: seen = sum(xs), count = len(xs), assigned havoc
        ste0, hcons = _havoc(ctx, st, outer)
        ghosts_e = {"seen": sumf, "count": lenf}
        for ste, conse in _assume_clause(ctx, inv, ste0,
                                         cons + hcons,
                                         ghosts=ghosts_e):
            yield "end", None, ste, conse, obs
        return
    # forcond: partial correctness without decreases; with
    # `invariant F decreases E`, total: E >= 0 at the first
    # head (initiation) and at every next head, strictly
    # decreasing across end/continue paths. The invariant
    # must imply E is defined (divisor nonzero, index in
    # bounds) at the head.
    if not _prove_clause(ctx, inv, st, cons):
        ctx.fail("loop invariant initiation not proved")
    if dec is not None:
        ctx.pcons = cons; ctx.acons = []
        m0 = _lin_ev(ctx, dec, st, clause=True)
        if not ctx.proves_ge(cons + ctx.acons, m0, 0):
            ctx.fail("decreases measure not proved "
                     "nonnegative")
    stp, hcons = _havoc(ctx, st, outer)
    cons_p = cons + hcons
    cobs = []
    ctx.pcons = cons_p; ctx.acons = []
    cond_dnf = _formula(ctx, s[2], stp, clause=False, obs=cobs)
    cond_acons = ctx.acons
    for stp2, cons_p2 in _assume_clause(ctx, inv, stp, cons_p):
        if not _check_obs(ctx, cons_p2, cobs):
            ctx.fail("overflow in loop condition not proved")
        for arm in cond_dnf:
            body_cons = cons_p2 + cond_acons + arm
            head = None
            if dec is not None:
                ctx.pcons = body_cons; ctx.acons = []
                head = _lin_ev(ctx, dec, stp2, clause=True)
                body_cons = body_cons + ctx.acons + \
                    [(head, False)]
            for kind, value, ste, conse, obse in _exec_stmts(
                    ctx, body, stp2, body_cons, [],
                    in_loop=True):
                if kind in ("break", "ret"):
                    yield from jump_exits(kind, value, ste,
                                          conse, obse)
                    continue
                if not _prove_clause(ctx, inv, ste, conse):
                    ctx.fail("loop invariant preservation "
                             "not proved")
                if dec is not None:
                    ctx.pcons = conse; ctx.acons = []
                    nxt = _lin_ev(ctx, dec, ste, clause=True)
                    conse2 = conse + ctx.acons
                    if not ctx.proves_ge(conse2, nxt, 0):
                        ctx.fail("decreases measure not "
                                 "proved nonnegative")
                    elif not ctx.proves_ge(
                            conse2, _ladd(head, nxt, -1), 1):
                        ctx.fail("decreases measure not "
                                 "proved to decrease")
                if not _check_obs(ctx, conse, obse):
                    ctx.fail("overflow in loop body not proved")
    ste0, hcons = _havoc(ctx, st, outer)
    ctx.pcons = cons + hcons; ctx.acons = []
    neg_dnf = _formula(ctx, s[2], ste0, neg=True, clause=False)
    neg_acons = ctx.acons
    for ste, conse in _assume_clause(ctx, inv, ste0, cons + hcons):
        for arm in neg_dnf:
            yield "end", None, ste, conse + neg_acons + arm, obs

def _compound(ctx, cur, op, rhs, st, cons, obs, line):
    """Compound-assign value form; obs/cons via ctx.acons."""
    ctx.pcons = cons; ctx.acons = []
    if op in ("/=", "%="):
        v = _lin_ev(ctx, ("bin", line, op[0],
                          ("var", line, "\0cur"), rhs),
                    {**st, "scalars": {**st["scalars"],
                                       "\0cur": cur}},
                    obs=obs)
        return v, cons + ctx.acons
    v = _lin_ev(ctx, rhs, st, obs=obs)
    if op == "=": pass
    elif op == "+=": v = _ladd(cur, v)
    elif op == "-=": v = _ladd(cur, v, -1)
    elif op == "*=":
        if _isconst(v):
            v = _lmul(cur, v.get(None, _Frac(0)))
        elif _isconst(cur):
            v = _lmul(v, cur.get(None, _Frac(0)))
        else:
            v = _product(ctx, cur, v, line)
    else:
        ctx.err(f"unsupported assignment {op}", line)
    return v, cons + ctx.acons

def _exec_stmts(ctx, stmts, st, cons, obs, in_loop=False):
    """Yield (kind, ret_value, state, cons, obs) per path;
    kind is "ret" or "end" (fell off the end)."""
    if not stmts:
        yield "end", None, st, cons, obs; return
    s, rest = stmts[0], stmts[1:]
    tag = s[0]
    if tag == "ret":
        if s[2] is None: ctx.err("ret with no value", s[1])
        for ty, value, st1, cons1, obs1 in _rhs_arms(
                ctx, s[2], st, cons, [], ctx.fn[4]):
            if ty is None:
                ty, value = value
            if ty != ctx.fn[4]:
                ctx.err(f"ret is {ty}, fn returns {ctx.fn[4]}",
                        s[1])
            robs = list(obs1)
            if ctx.is_struct(ty):
                robs += [value[1][f] for f, mt in
                         ctx.members(ty) if mt == "i64"]
            yield "ret", value, st1, cons1, obs + robs
        return
    if tag == "decl":
        if s[2] in st["types"]:
            ctx.err(f"redeclaration of {s[2]} in proved fn is "
                    f"not supported (rename the local; phase 4)",
                    s[1])
        for ty, value, st1, cons1, obs1 in _rhs_arms(
                ctx, s[3], st, cons, []):
            if ty is None:
                rty, rvalue = value
                if rty != ctx.fn[4]:
                    ctx.err("? propagates Err, so the fn must "
                            "return the same !T type", s[1])
                yield "ret", rvalue, st1, cons1, obs + obs1
                continue
            st2 = _pcopy(st1); _bind(st2, s[2], ty, value)
            yield from _exec_stmts(ctx, rest, st2, cons1,
                                   obs + obs1, in_loop)
        return
    if tag == "assign":
        target, op, rhs = s[2], s[3], s[4]
        if target[0] == "index":
            # element mutation: sum updates, len kept, each
            # bounds kept only where the new value proves them
            sid = _slice_id(ctx, target[2], st)
            aobs = []
            ctx.pcons = cons; ctx.acons = []
            idx = _lin_ev(ctx, target[3], st, obs=aobs)
            cons1 = cons + ctx.acons
            old = _lin_ev(ctx, target, st, obs=aobs)
            cons1 = cons + ctx.acons
            if op == "=":
                for ty, value, st1, cons2, obs1 in _rhs_arms(
                        ctx, rhs, st, cons1, aobs, "i64"):
                    if ty is None:
                        rty, rvalue = value
                        if rty != ctx.fn[4]:
                            ctx.err("? propagates Err, so the "
                                    "fn must return the same "
                                    "!T type", s[1])
                        yield "ret", rvalue, st1, cons2, \
                            obs + obs1
                        continue
                    if ty != "i64":
                        ctx.err("element assignment is not i64",
                                s[1])
                    sid1 = _slice_id(ctx, target[2], st1)
                    old1, cons3 = old, cons2
                    if sid1 != sid:
                        old1 = ctx.havoc()
                        cons3 = cons2 + _range_cons(old1)
                        for d, rhs in st1["each"].get(sid1, []):
                            cons3.append(
                                (_ladd(old1, rhs, -1) if d > 0
                                 else _ladd(rhs, old1, -1),
                                 False))
                    yield from _mutate(ctx, sid1, idx, old1,
                                       value, st1, cons3,
                                       obs + obs1, rest,
                                       in_loop)
                return
            v, cons2 = _compound(ctx, old, op, rhs, st, cons1,
                                 aobs, s[1])
            aobs.append(v)
            yield from _mutate(ctx, sid, idx, old, v, st, cons2,
                               obs + aobs, rest, in_loop)
            return
        if target[0] == "var":
            name = target[2]
            if name not in st["types"]:
                ctx.err(f"unknown variable {name}", s[1])
            ty = st["types"][name]
            if op != "=":
                if ty != "i64":
                    ctx.err(f"unsupported assignment {op}", s[1])
                aobs = []
                v, cons1 = _compound(
                    ctx, st["scalars"][name], op, rhs, st, cons,
                    aobs, s[1])
                aobs.append(v)
                st2 = _pcopy(st); _bind(st2, name, ty, v)
                yield from _exec_stmts(ctx, rest, st2, cons1,
                                       obs + aobs, in_loop)
                return
            if in_loop and ctx.is_struct(ty) and any(
                    mt == "[]i64" for _, mt in ctx.members(ty)):
                ctx.err(f"assignment to struct {name} with "
                        f"slice fields inside proved loop is not "
                        f"supported (phase 4)", s[1])
            for vty, value, st1, cons1, obs1 in _rhs_arms(
                    ctx, rhs, st, cons, [], ty):
                if vty is None:
                    rty, rvalue = value
                    if rty != ctx.fn[4]:
                        ctx.err("? propagates Err, so the fn "
                                "must return the same !T type",
                                s[1])
                    yield "ret", rvalue, st1, cons1, obs + obs1
                    continue
                if vty != ty:
                    ctx.err(f"assignment is {vty}, variable is "
                            f"{ty}", s[1])
                st2 = _pcopy(st1); _bind(st2, name, ty, value)
                yield from _exec_stmts(ctx, rest, st2, cons1,
                                       obs + obs1, in_loop)
            return
        if target[0] == "field" and target[2][0] == "var":
            base, fname = target[2][2], target[3]
            if base not in st["structs"]:
                ctx.err(f"unknown variable {base}", s[1])
            ty, fields = st["structs"][base]
            if fname not in fields:
                ctx.err(f"{ty} has no field {fname}", s[1])
            fty = dict(ctx.members(ty))[fname]
            if op != "=":
                if fty != "i64":
                    ctx.err(f"unsupported assignment {op}", s[1])
                aobs = []
                v, cons1 = _compound(ctx, fields[fname], op,
                                     rhs, st, cons, aobs, s[1])
                aobs.append(v)
                st2 = _pcopy(st)
                fields2 = dict(st2["structs"][base][1])
                fields2[fname] = v
                st2["structs"][base] = (ty, fields2)
                yield from _exec_stmts(ctx, rest, st2, cons1,
                                       obs + aobs, in_loop)
                return
            if fty == "[]i64" and in_loop:
                ctx.err(f"assignment to slice field {fname} "
                        f"inside proved loop is not supported "
                        f"(phase 4)", s[1])
            for vty, value, st1, cons1, obs1 in _rhs_arms(
                    ctx, rhs, st, cons, [], fty):
                if vty is None:
                    rty, rvalue = value
                    if rty != ctx.fn[4]:
                        ctx.err("? propagates Err, so the fn "
                                "must return the same !T type",
                                s[1])
                    yield "ret", rvalue, st1, cons1, obs + obs1
                    continue
                if vty != fty:
                    ctx.err(f"assignment is {vty}, field is "
                            f"{fty}", s[1])
                st2 = _pcopy(st1)
                fields2 = dict(st2["structs"][base][1])
                fields2[fname] = value
                st2["structs"][base] = (ty, fields2)
                yield from _exec_stmts(ctx, rest, st2, cons1,
                                       obs + obs1, in_loop)
            return
        ctx.err("assignment to a non-variable", s[1])
    if tag == "if":
        cobs = []
        ctx.pcons = cons; ctx.acons = []
        pos = _formula(ctx, s[2], st, clause=False, obs=cobs)
        acon = ctx.acons
        ctx.pcons = cons; ctx.acons = []
        neg = _formula(ctx, s[2], st, neg=True, clause=False)
        for branch, dnf in ((s[3], pos), (s[4], neg)):
            for arm in dnf:
                yield from _exec_stmts(
                    ctx, branch + rest, st,
                    cons + acon + arm, obs + cobs, in_loop)
        return
    if tag in ("forrange", "forslice", "forcond"):
        for kind, value, ste, conse, obse in _exec_loop(
                ctx, s, st, cons, obs):
            if kind == "ret":
                yield "ret", value, ste, conse, obse
            else:
                yield from _exec_stmts(ctx, rest, ste, conse,
                                       obse, in_loop)
        return
    if tag in ("break", "continue"):
        yield tag, None, st, cons, obs
        return
    ctx.err(f"unsupported statement ({tag}) in proved fn",
            s[1])

def _mutate(ctx, sid, idx, old, value, st, cons, obs, rest,
            in_loop):
    """xs[idx] = value: fresh slice identity for every alias,
    sum' = sum - old + value, len kept, each bounds kept only
    where value proves them, element cache updated."""
    new = ctx.new_slice()
    eq = _ladd(ctx.sum_form(new), ctx.sum_form(sid), -1)
    eq = _ladd(eq, old)
    eq = _ladd(eq, value, -1)
    leq = _ladd(ctx.len_form(new), ctx.len_form(sid), -1)
    cons = cons + [(eq, False), (_lmul(eq, _Frac(-1)), False),
                   (leq, False), (_lmul(leq, _Frac(-1)), False)]
    st2 = _pcopy(st)
    for name in list(st2["slices"]):
        if st2["slices"][name] == sid:
            st2["slices"][name] = new
    for name, (ty, fields) in list(st2["structs"].items()):
        if sid in fields.values():
            st2["structs"][name] = (ty, {
                k: (new if v == sid else v)
                for k, v in fields.items()})
    for name, (inner, tg, payload, code) in \
            list(st2["results"].items()):
        if inner == "[]i64" and payload == sid:
            st2["results"][name] = (inner, tg, new, code)
        elif ctx.is_struct(inner) and sid in payload[1].values():
            st2["results"][name] = (inner, tg, (inner, {
                k: (new if v == sid else v)
                for k, v in payload[1].items()}), code)
    kept = []
    delta = _ladd(value, old, -1)
    for d, rhs in st["each"].get(sid, []):
        diff = _ladd(value, rhs, -1) if d > 0 else \
            _ladd(rhs, value, -1)
        if _fm_unsat(cons + [(_lmul(diff, _Frac(-1)), True)]):
            kept.append((d, rhs))
        elif (d < 0 and ctx.proves_ge(cons, delta, 0)) or \
                (d > 0 and ctx.proves_ge(
                    cons, _lmul(delta, _Frac(-1)), 0)):
            # weakened bound: other elements keep rhs, the
            # mutated one moves by delta
            kept.append((d, _ladd(rhs, delta)))
    if kept: st2["each"][new] = kept
    st2["elems"] = {(new, frozenset(idx.items())): value}
    yield from _exec_stmts(ctx, rest, st2, cons, obs, in_loop)

def _concrete(fn, e, vals):
    tag = e[0]
    if tag == "int": return e[2]
    if tag == "bool": return 1 if e[2] else 0
    if tag == "var": return vals[e[2]]
    if tag == "array":
        return [_concrete(fn, x, vals) for x in e[2]]
    if tag == "index":
        return _concrete(fn, e[2], vals)[_concrete(fn, e[3],
                                                   vals)]
    if tag == "call" and e[2] == "len":
        return len(_concrete(fn, e[3][0], vals))
    if tag == "un":
        v = _concrete(fn, e[3], vals)
        return -v if e[2] == "-" else (0 if v else 1)
    op = e[2]
    if op == "&&":
        return 1 if _concrete(fn, e[3], vals) and \
            _concrete(fn, e[4], vals) else 0
    if op == "||":
        return 1 if _concrete(fn, e[3], vals) or \
            _concrete(fn, e[4], vals) else 0
    a, b = _concrete(fn, e[3], vals), _concrete(fn, e[4], vals)
    if op in ("/", "%"):
        if b == 0 or (a == _I64LO and b == -1):
            raise ZeroDivisionError
        q = abs(a) // abs(b)
        if (a < 0) != (b < 0): q = -q
        return q if op == "/" else a - q * b
    return {"+": a + b, "-": a - b, "*": a * b, "==": a == b,
            "!=": a != b, ">=": a >= b, "<=": a <= b,
            ">": a > b, "<": a < b}[op]

def _run_concrete(fn, stmts, vals):
    for s in stmts:
        if s[0] == "ret": return _concrete(fn, s[2], vals)
        if s[0] == "decl": vals[s[2]] = _concrete(fn, s[3], vals)
        elif s[0] == "assign":
            v = _concrete(fn, s[4], vals)
            tgt = s[2]
            if tgt[0] == "index":
                xs = _concrete(fn, tgt[2], vals)
                i = _concrete(fn, tgt[3], vals)
                cur = xs[i]
                if s[3] == "+=": v = cur + v
                elif s[3] == "-=": v = cur - v
                elif s[3] == "*=": v = cur * v
                elif s[3] in ("/=", "%="):
                    v = _concrete(fn, ("bin", s[1], s[3][0],
                                       ("int", s[1], cur),
                                       ("int", s[1], v)), vals)
                xs[i] = v
                continue
            if s[3] == "+=": v = vals[tgt[2]] + v
            elif s[3] == "-=": v = vals[tgt[2]] - v
            elif s[3] == "*=": v = vals[tgt[2]] * v
            elif s[3] in ("/=", "%="):
                v = _concrete(fn, ("bin", s[1], s[3][0],
                                   ("int", s[1], vals[tgt[2]]),
                                   ("int", s[1], v)), vals)
            vals[tgt[2]] = v
        elif s[0] == "if":
            r = _run_concrete(fn, s[3] if _concrete(fn, s[2], vals)
                              else s[4], vals)
            if r is not None: return r
    return None

def _counterexample(fn, promise, ensures):
    """Small counterexample for i64-only fns: division/modulo
    and local-slice element mutation included (phase 4);
    struct/slice-param/loop/call fns get none."""
    if fn[4] != "i64" or any(t != "i64" for _, t in fn[3]):
        return None
    def bad(x):
        if isinstance(x, tuple):
            if x and x[0] in ("field", "structlit",
                              "forrange", "forslice", "forcond",
                              "match", "try"):
                return True
            if x and x[0] == "call" and \
                    (len(x) <= 2 or x[2] != "len"):
                return True
            return any(bad(y) for y in x)
        if isinstance(x, list):
            return any(bad(y) for y in x)
        return False
    if bad(fn[6]) or bad(promise) or bad(ensures):
        return None
    from itertools import product
    params = [p for p, _ in fn[3]]
    if len(params) > 4: return None
    for combo in product(range(-8, 65), repeat=len(params)):
        vals = dict(zip(params, combo))
        try:
            if promise and not _concrete(fn, promise, vals):
                continue
            r = _run_concrete(fn, fn[6], dict(vals))
        except Exception:
            continue
        if r is None: continue
        vals["ret"] = r
        try:
            ok = _concrete(fn, ensures, vals)
        except Exception:
            return None
        if not ok or not (_I64LO <= r <= _I64HI):
            return ", ".join(f"{k}={vals[k]}"
                             for k in params + ["ret"])
    return None

def _clauses(f):
    return f[10] if len(f) > 10 else None

def _base_state(ctx):
    """Param bindings + entry constraints. Params of
    non-clause type (only possible when proving a struct
    invariant return without clauses) are bound as opaque:
    referencing them in the body is an error."""
    st = _pstate(); cons = []
    for name, ty in ctx.fn[3]:
        if ctx.clause_ty(ty):
            value, vcons, fresh = _fresh_value(ctx, ty, name)
            ctx.base_slices += fresh
            _bind(st, name, ty, value)
            cons += vcons
        else:
            st["types"][name] = ty
    return st, cons

def _validate_fn(ctx):
    """Shape-check one clause-carrying fn (always). Division/
    index/product side goals are proof obligations, checked
    under --prove; shape validation only checks the subset,
    variables and types."""
    ctx.shape_only = True
    f = ctx.fn
    promise, ensures, decreases = _clauses(f)
    if f[5]:
        ctx.err("!io fns cannot carry promises yet")
    if f[6] is None:
        ctx.err("extern fns cannot carry promises")
    if not ctx.clause_ty(f[4]) or \
       any(not ctx.clause_ty(t) for _, t in f[3]):
        ctx.err("params and return must be i64, []i64, a "
                "struct of i64/[]i64 fields, or !T of those")
    if ensures is None and promise is not None:
        ctx.err("promise without ensures proves nothing; "
                "state what the fn guarantees")
    if ensures is None and decreases is not None:
        ctx.err("decreases without ensures proves nothing; "
                "state what the fn guarantees")
    st, _ = _base_state(ctx)
    if promise:
        rest, _ = _split_each(ctx, promise, st)
        _formula_list(ctx, rest, st)
    if decreases is not None:
        if decreases[0] == "bin" and decreases[2] in (
                "==", "!=", ">=", "<=", ">", "<", "&&", "||") or \
           decreases[0] == "un" and decreases[2] == "!":
            ctx.err("decreases measure must be i64",
                    decreases[1])
        ctx.pcons = []; ctx.acons = []
        _lin_ev(ctx, decreases, st, clause=True)
    # ensures: params at their entry values, plus ret
    st2 = _pcopy(st)
    value, _, _ = _fresh_value(ctx, f[4], "ret")
    _bind(st2, "ret", f[4], value)
    rest, _ = _split_each(ctx, ensures, st2)
    _formula_list(ctx, rest, st2)

def validate_promises(fns):
    """Shape-check struct invariants and every promise/ensures
    clause (always, with or without --prove, so a clause can
    never be silently meaningless). Returns the fns --prove
    must prove: clause fns plus fns returning an invariant
    struct (preservation is proved even without clauses)."""
    types = build_types(fns)
    user_fns = {f[2] for f in fns if f[0] == "fn"}
    for f in fns:
        if f[0] != "struct" or len(f) <= 4 or f[4] is None:
            continue
        pseudo = ("fn", f[1], f[2])
        ctx = _PCtx(pseudo, types, user_fns)
        ctx.shape_only = True
        for fname, fty in f[3]:
            if fty not in ("i64", "[]i64"):
                _prove_err(pseudo,
                           f"struct {f[2]} invariant needs "
                           f"i64/[]i64 fields, field {fname} "
                           f"is {fty}", f[1])
        st = _pstate(); fields = {}
        for fname, fty in f[3]:
            fields[fname] = _atom(fname) if fty == "i64" \
                else ctx.new_slice()
        ps = _pseudo_state(ctx, f[2], (f[2], fields), st)
        rest, _ = _split_each(ctx, f[4], ps)
        _formula_list(ctx, rest, ps)
    out = []
    for f in fns:
        if f[0] != "fn": continue
        if _clauses(f):
            _validate_fn(_PCtx(f, types, user_fns))
            out.append(f)
        elif types.get(f[4], {}).get("invariant") is not None:
            out.append(f)
    return out

def _prove_fn(ctx):
    f = ctx.fn
    cl = _clauses(f)
    promise, ensures, decreases = cl if cl else \
        (None, None, None)
    if f[5]:
        ctx.err("!io fns cannot carry promises yet" if cl else
                "fn returning an invariant struct must be pure "
                "to prove preservation")
    if f[6] is None:
        ctx.err("extern fns cannot carry promises" if cl else
                "extern fn returning an invariant struct "
                "cannot be proved")
    st, cons = _base_state(ctx)
    orig = _pcopy(st)
    branches = [(st, cons)]
    # struct invariants assumed on entry for struct params
    for name, ty in f[3]:
        if ctx.is_struct(ty) and ctx.invariant(ty) is not None:
            branches = [b2 for st1, cons1 in branches
                        for b2 in _assume_struct_inv(
                            ctx, ty, st1["structs"][name],
                            st1, cons1)]
        elif ty.startswith("!") and ctx.is_struct(ty[1:]) and \
                ctx.invariant(ty[1:]) is not None:
            nxt = []
            for st1, cons1 in branches:
                inner, tag, payload, code = \
                    st1["results"][name]
                nxt.append((st1, cons1 +
                            [(_ladd(tag, _lin(-1)), False)]))
                nxt += list(_assume_struct_inv(
                    ctx, ty[1:], payload, st1,
                    cons1 + [(_lmul(tag, _Frac(-1)), False)]))
            branches = nxt
    if promise:
        branches = [b2 for st1, cons1 in branches
                    for b2 in _assume_clause(ctx, promise,
                                             st1, cons1)]
    # empty slice: len == 0 implies sum == 0
    for i in ctx.base_slices:
        lenf, sumf = ctx.len_form(i), ctx.sum_form(i)
        empty = [(_lmul(lenf, _Frac(-1)), False),
                 (sumf, False), (_lmul(sumf, _Frac(-1)), False)]
        nonempty = [(_ladd(lenf, _lin(-1)), False)]
        branches = [(st1, cons1 + arm)
                    for st1, cons1 in branches
                    for arm in (empty, nonempty)]
    for st1, cons1 in branches:
        ctx.entry_measure = None
        if decreases is not None:
            ctx.pcons = cons1; ctx.acons = []
            measure = _lin_ev(ctx, decreases, st1, clause=True)
            cons1 = cons1 + ctx.acons
            ctx.entry_measure = measure
            if not ctx.proves_ge(cons1, measure, 0):
                ctx.fail("decreases measure not proved "
                         "nonnegative")
        for kind, value, ste, conse, obse in _exec_stmts(
                ctx, f[6], st1, cons1, []):
            if kind != "ret":
                ctx.err("a path reaches the end without ret")
            if not _check_obs(ctx, conse, obse):
                ctx.fail()
            if ensures is not None:
                stc = _pcopy(orig)
                stc["each"] = ste["each"]
                stc["elems"] = dict(ste["elems"])
                _bind(stc, "ret", f[4], value)
                if not _prove_clause(ctx, ensures, stc, conse,
                                     bounds_st=ste):
                    ctx.fail()
            if ctx.is_struct(f[4]) and \
                    ctx.invariant(f[4]) is not None:
                if not _prove_struct_inv(ctx, f[4], value,
                                         ste, conse):
                    ctx.fail()
            if f[4].startswith("!") and \
                    ctx.is_struct(f[4][1:]) and \
                    ctx.invariant(f[4][1:]) is not None:
                tag = value[1]
                if not _prove_struct_inv(
                        ctx, f[4][1:], value[2], ste,
                        conse + [(_lmul(tag, _Frac(-1)),
                                  False)]):
                    ctx.fail()
    return ctx.proved

def _mutating_fns(fns):
    """Fns that may mutate slice elements, directly or via a
    call (fixpoint; recursion-safe)."""
    mutates = set()
    def scan(x, direct):
        found = direct
        if isinstance(x, tuple):
            if x and x[0] == "assign" and len(x) > 2 and \
                    isinstance(x[2], tuple) and \
                    x[2] and x[2][0] == "index":
                found = True
            if x and x[0] == "call" and len(x) > 2 and \
                    x[2] in mutates:
                found = True
            for y in x[2:]: found = scan(y, found)
        elif isinstance(x, list):
            for y in x: found = scan(y, found)
        return found
    changed = True
    while changed:
        changed = False
        for f in fns:
            if f[0] == "fn" and f[6] is not None and \
                    f[2] not in mutates and scan(f[6], False):
                mutates.add(f[2]); changed = True
    return mutates

def _recursive_callees(fns, fn):
    """Names of fns that can reach fn through calls (fn itself
    included): a call from fn to one of these is recursive or
    mutual-recursive and owes a decreases proof when fn
    carries a decreases clause."""
    marked = {fn[2]}
    def calls_to(x, names):
        if isinstance(x, tuple):
            if x and x[0] == "call" and len(x) > 2 and \
                    x[2] in names:
                return True
            return any(calls_to(y, names) for y in x)
        if isinstance(x, list):
            return any(calls_to(y, names) for y in x)
        return False
    changed = True
    while changed:
        changed = False
        for g in fns:
            if g[0] == "fn" and g[6] is not None and \
                    g[2] not in marked and \
                    calls_to(g[6], marked):
                marked.add(g[2]); changed = True
    return marked

def prove_promises(fns):
    """--prove: prove every clause-carrying fn and every fn
    returning an invariant struct, or fail the build."""
    types = build_types(fns)
    user_fns = {f[2] for f in fns if f[0] == "fn"}
    fn_map = {f[2]: f for f in fns if f[0] == "fn"}
    mutates = _mutating_fns(fns)
    for f in validate_promises(fns):
        ctx = _PCtx(f, types, user_fns, fn_map, mutates,
                    _recursive_callees(fns, f))
        if not _prove_fn(ctx):
            cl = _clauses(f)
            promise, ensures, _dec = cl if cl else \
                (None, None, None)
            if ctx.reason:
                detail = f": {ctx.reason}"
            else:
                cex = _counterexample(f, promise, ensures) \
                    if ensures is not None else None
                detail = f": counterexample {cex}" if cex else \
                    " (no small counterexample; the promise may " \
                    "still be true, but phase 4 cannot prove it)"
            raise Err(f"promise not proved for fn {f[2]}{detail}",
                      f[1])

# Public API: compile Tok source text to assembly for a target.
def compile_source(src,target_name,opt=True,base_dir=".",lib=False,
                   arena_mib=64,avx2=True,prove=False):
    # Parser nesting is capped at 4096 in both compilers, but
    # each level is ~13 Python frames and deep operator
    # chains recurse in check/emit, so the default limit
    # (1000) rejects programs tokc.tok accepts. Raise it
    # (never lower a host's higher limit); main() also runs
    # on a big-stack thread.
    if sys.getrecursionlimit()<1000000:
        sys.setrecursionlimit(1000000)
    if type(arena_mib) is not int or not 1<=arena_mib<=4096:
        raise Err("--arena-mib needs an integer 1..4096")
    src=expand_uses(src,base_dir)
    if _needs_float_prelude(src):
        src=src.rstrip()+"\n"+FLOAT_PRELUDE
    lines=src.splitlines()
    parser=Parser(lex(src),lines)
    fns=parser.parse_program()
    fns=_inject_libm(fns,target_name,lib)
    checker=Checker(fns,lib=lib,
                    fn_sig_order=parser.fn_sig_order)
    checker.run()
    # promises: clauses always shape-checked; --prove proves them
    # before any code is emitted (zero runtime cost either way)
    if prove: prove_promises(fns)
    else: validate_promises(fns)
    # argument-register budget differs per target; check BEFORE
    # optimisation so inlining/dead-function elimination cannot
    # make an over-budget function compile in one mode only
    tgt=make_target(target_name)
    # fn-value register budget: hidden env register + argument
    # words (+ sret for a >16-byte aggregate return)
    types=build_types(fns)
    seen_fn=set()
    # Check one function body against its declared signature.
    def check_fn_ty(ty,line):
        for ft in fn_types_in(ty):
            if ft in seen_fn: continue
            seen_fn.add(ft)
            pts,ret,_=fn_sig(ft)
            n=1+sum(reg_slots(pt,types) for pt in pts)
            if ret!="void" and is_agg(ret,types) and \
               types[ret]["size"]>16:
                n+=1
            if n>len(tgt.argregs):
                raise Err(f"{ft} needs {n} argument registers "
                          f"(hidden env + arguments); "
                          f"{target_name} subset allows "
                          f"{len(tgt.argregs)}",line)
    for f in fns:
        if f[0]=="fn":
            for _,pt in f[3]: check_fn_ty(pt,f[1])
            if f[4]!="void": check_fn_ty(f[4],f[1])
        elif f[0] in ("struct","enum"):
            for _,mt in f[3]:
                if mt: check_fn_ty(mt,f[1])
    for ft in checker.fn_sig_order:
        check_fn_ty(ft,1)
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
    if target_name in ("wasm","wasm-wasi"):
        # wasm: no optimiser in either compiler (host optimises);
        # returns .wasm bytes, not assembly text
        return WasmGen(fns,lib=lib,arena_mib=arena_mib,
                       closures=checker.closures,
                       wrappers=checker.wrappers,
                       fn_sig_order=checker.fn_sig_order,
                       wasi=target_name=="wasm-wasi").generate()
    if opt:
        fns=optimise(fns,checker.closures,checker.wrappers,
                     checker.indirect_ids)
    return Gen(fns,tgt,lines,opt=opt,lib=lib,
               arena_mib=arena_mib,avx2=avx2,
               closures=checker.closures,
               wrappers=checker.wrappers).generate()

def _tool(name):
    import shutil, glob
    p=shutil.which(name)
    if p: return p
    for cand in sorted(glob.glob(f"/usr/lib/llvm*/bin/{name}")):
        return cand
    return name  # let subprocess raise a clear FileNotFoundError

def _undefined_calls(asm):
    defined=set(re.findall(r"^([A-Za-z_][\w]*):",asm,re.M))
    called=set(re.findall(r"^\s+(?:call|bl)\s+([A-Za-z_][\w$]*)",asm,re.M))
    return sorted(called-defined)

def build_exe(asm_path,exe_path,target_name,libs=(),extern=False):
    """Assemble+link for the target. Cross-linking Windows/macOS
    from Linux generates import stubs: Windows externs are assumed
    in kernel32.dll (runtime + common) or msvcrt.dll (the rest);
    macOS externs in libSystem. On the real platform, clang/MSVC
    with the real libraries is the canonical route; --link NAME
    adds NAME.lib (Windows, if present) / -lNAME (Linux/macOS
    SDK route) / libNAME.tbd if present in the working directory.
    """
    obj=asm_path+".o"
    asm=open(asm_path,encoding="utf-8",errors="surrogateescape").read()
    if target_name=="riscv64":
        subprocess.run([_tool("clang"),"--target=riscv64",
                        "-march=rv64imfd","-mabi=lp64","-c",asm_path,
                        "-o",obj],check=True)
        ld=asm_path+".ld"
        open(ld,"w").write(LINK_RISCV)
        subprocess.run([_tool("ld.lld"),"-T",ld,obj,"-o",exe_path],
                       check=True)
    elif target_name=="riscv64-linux":
        # lp64d to match the musl cross toolchain / C ABI.
        subprocess.run([_tool("clang"),
                        "--target=riscv64-unknown-linux-musl",
                        "-march=rv64imfd","-mabi=lp64d","-c",asm_path,
                        "-o",obj],check=True)
        if extern or libs:
            # libc owns _start and calls our main. Need a RISC-V
            # Linux C driver: $TOK_RISCV_CC, else the musl cross
            # gcc on PATH or at /opt/riscv64-linux-musl-cross
            # (reference machine). Static by default: the guest/initramfs
            # has no dynamic loader guarantee.
            cc=os.environ.get("TOK_RISCV_CC")
            if not cc:
                for cand in ("riscv64-linux-musl-gcc",
                             "/opt/riscv64-linux-musl-cross/bin/"
                             "riscv64-linux-musl-gcc"):
                    if os.path.exists(cand) or _tool(cand)!=cand:
                        cc=cand; break
            if not cc:
                raise FileNotFoundError(
                    "riscv64-linux extern fn needs a RISC-V Linux "
                    "C compiler (set TOK_RISCV_CC, or install the "
                    "musl cross toolchain at "
                    "/opt/riscv64-linux-musl-cross); assembly is "
                    "written, link it with e.g. "
                    "riscv64-linux-musl-gcc -static prog.s -o prog")
            extra=["-lm"] if set(_undefined_calls(asm)) & (set(LIBM) | set(MATH1)) \
                  else []
            subprocess.run([cc,"-static",obj,"-o",exe_path]+
                           [f"-l{lib}" for lib in libs]+extra,
                           check=True)
        else:
            # own _start + syscalls: static ELF, no libc at all
            subprocess.run([_tool("ld.lld"),"-static","-e","_start",
                            obj,"-o",exe_path],check=True)
    elif target_name=="x86_64-windows":
        subprocess.run([_tool("clang"),
                        "--target=x86_64-pc-windows-msvc","-c",
                        asm_path,"-o",obj],check=True)
        undef=_undefined_calls(asm)
        # dash-form options: lld-link accepts -entry:/-out: on
        # every platform, and no argument starts with '/', so a
        # Git Bash/MSYS2 launcher cannot rewrite "/out:<path>"
        # as a colon-separated POSIX path list
        # (C:\Program Files\Git\out;C:\Users\...\hello.exe)
        link=[_tool("lld-link"),"-entry:tok_entry",
              "-subsystem:console",f"-out:{exe_path}",obj]
        for dll,names in (("kernel32",[n for n in undef
                                       if n in KERNEL32]),
                          ("msvcrt",[n for n in undef
                                     if n not in KERNEL32])):
            if not names: continue
            deff=f"{asm_path}.{dll}.def"
            open(deff,"w").write(f"LIBRARY {dll}.dll\nEXPORTS\n"+
                                 "\n".join(names)+"\n")
            libf=f"{asm_path}.{dll}.lib"
            subprocess.run([_tool("llvm-dlltool"),"-m","i386:x86-64",
                            "-d",deff,"-l",libf],check=True)
            link.append(libf)
        for lib in libs:
            link.append(lib if lib.endswith(".lib") else lib+".lib")
        subprocess.run(link,check=True)
    elif target_name in ("x86_64-macos","arm64-macos"):
        arch="x86_64" if target_name.startswith("x86") else "arm64"
        triple=f"{arch}-apple-darwin"
        subprocess.run([_tool("clang"),f"--target={triple}","-c",
                        asm_path,"-o",obj],check=True)
        undef=_undefined_calls(asm)
        syms=sorted(set(undef+["dyld_stub_binder"]))
        tbd=asm_path+".libSystem.tbd"
        open(tbd,"w").write(
            "--- !tapi-tbd\ntbd-version: 4\n"
            f"targets: [ {arch}-macos ]\n"
            "uuids:\n"
            f"  - target: {arch}-macos\n"
            "    value: 00000000-0000-0000-0000-000000000000\n"
            "install-name: '/usr/lib/libSystem.B.dylib'\n"
            "current-version: 1351\ncompatibility-version: 1\n"
            "exports:\n"
            f"  - targets: [ {arch}-macos ]\n"
            "    symbols: [ "+", ".join(syms)+" ]\n...\n")
        link=[_tool("ld64.lld"),"-arch",arch,"-platform_version",
              "macos","11.0","11.0","-o",exe_path,obj,tbd]
        for lib in libs:
            cand=f"lib{lib}.tbd"
            link.append(cand if os.path.exists(cand) else f"-l{lib}")
        subprocess.run(link,check=True)
    else:  # x86_64 Linux
        subprocess.run([_tool("clang"),"-c",asm_path,"-o",obj],
                       check=True)
        if extern or libs:
            # C runtime + libc (and any --link libraries): the
            # generated main is called by crt, which initialises
            # libc before any extern fn runs.
            extra=["-lm"] if set(_undefined_calls(asm)) & (set(LIBM) | set(MATH1)) \
                  else []
            subprocess.run([_tool("clang"),obj,"-o",exe_path]+
                           [f"-l{lib}" for lib in libs]+extra,
                           check=True)
        else:
            subprocess.run(["ld","-o",exe_path,obj],check=True)

# Compatibility wrapper: build an executable via build_exe.
def build_elf(asm_path,elf_path,target_name,libs=(),extern=False):
    # back-compat name (tests import it); --elf is an alias of --exe
    return build_exe(asm_path,elf_path,target_name,libs=libs,
                     extern=extern)

# CLI entry point: parse flags, compile the input file, optionally link.
def main(argv):
    args=[]; target="riscv64"; exe=False; out=None; opt=True; libs=[]
    lib=False; arena_mib=64; avx2=True; prove=False
    i=1
    while i<len(argv):
        a=argv[i]
        if a=="--version":
            print(f"tokc {VERSION}"); return 0
        if a in ("--help","-h"):
            print(__doc__); return 0
        if a=="--target":
            if i+1>=len(argv):
                print("tokc: --target needs a value",file=sys.stderr)
                return 2
            target=argv[i+1]; i+=2; continue
        if a=="--arena-mib":
            # digits only, 1..4096 — tokc.tok accepts exactly
            # the same values (no sign, no --arena-mib=N form)
            v=argv[i+1] if i+1<len(argv) else ""
            if not v.isascii() or not v.isdigit() or \
               len(v.lstrip("0"))>4 or not 1<=int(v)<=4096:
                print("tokc: --arena-mib needs an integer "
                      "1..4096",file=sys.stderr)
                return 2
            arena_mib=int(v); i+=2; continue
        if a in ("--exe","--elf"): exe=True
        elif a=="--no-opt": opt=False
        elif a=="--no-avx2": avx2=False
        elif a=="--lib": lib=True
        elif a=="--prove": prove=True
        elif a in ("-o","--link"):
            if i+1>=len(argv):
                print(f"tokc: {a} needs a value",file=sys.stderr)
                return 2
            if a=="-o": out=argv[i+1]
            else: libs.append(argv[i+1])
            i+=1
        elif a.startswith("-"):
            print(f"tokc: unknown option {a}",file=sys.stderr); return 2
        else: args.append(a)
        i+=1
    if lib and exe:
        print("tokc: --lib and --exe are mutually exclusive "
              "(--lib emits assembly for a host to link)",
              file=sys.stderr); return 2
    if target in ("wasm","wasm-wasi") and (exe or libs):
        print(f"tokc: --target {target} emits a .wasm module; "
              "--exe/--link do not apply (docs/WASM.md)",
              file=sys.stderr); return 2
    if target not in TARGETS:
        print(f"tokc: unknown target {target}",file=sys.stderr)
        print(__doc__,file=sys.stderr); return 2
    if len(args)!=1 or not args[0]:
        # an empty-string argument is no input file, matching
        # tokc.tok (and -o "" meaning "default" in both)
        print("tokc: no input file" if len(args)<=1 else
              f"tokc: expected one input file, got {len(args)}",
              file=sys.stderr)
        print(__doc__,file=sys.stderr); return 2
    src_path=args[0]
    try:
        src=open(src_path,encoding="utf-8",
                 errors="surrogateescape").read()
    except OSError:
        print(f"tokc: cannot read {src_path}",file=sys.stderr)
        return 1
    try:
        asm=compile_source(src,target,opt=opt,lib=lib,prove=prove,
                           arena_mib=arena_mib,avx2=avx2,
                           base_dir=os.path.dirname(src_path) or ".")
    except Err as ex:
        print(f"tokc: {src_path}: {ex}",file=sys.stderr); return 1
    except RecursionError:
        print(f"tokc: {src_path}: expression nested too deeply",
              file=sys.stderr); return 1
    except Exception as ex:  # never a traceback for user input
        print(f"tokc: {src_path}: internal error: {ex}",
              file=sys.stderr); return 1
    base=out or os.path.splitext(src_path)[0]
    for ext in (".elf",".exe",".s",".wasm"):
        if base.endswith(ext):
            base=base[:-len(ext)]; break
    if target in ("wasm","wasm-wasi"):
        wasm_path=base+".wasm"
        try:
            open(wasm_path,"wb").write(asm)
        except OSError:
            print(f"tokc: cannot write {wasm_path}",
                  file=sys.stderr); return 1
        print(f"wrote {wasm_path} ({len(asm)} bytes, {target})")
        return 0
    asm_path=base+".s"
    try:
        open(asm_path,"w",encoding="utf-8",
             errors="surrogateescape").write(asm)
    except OSError:
        print(f"tokc: cannot write {asm_path}",
              file=sys.stderr); return 1
    print(f"wrote {asm_path} ({len(asm)} bytes, {target})")
    if exe:
        if target=="x86_64-windows": exe_path=base+".exe"
        elif target.endswith("-macos"): exe_path=base
        else: exe_path=base+".elf"
        try:
            build_exe(asm_path,exe_path,target,libs=libs,
                      extern="\n.globl main\n" in asm)
        except (subprocess.CalledProcessError,FileNotFoundError) as ex:
            print(f"tokc: assemble/link failed for {target}: {ex}",
                  file=sys.stderr); return 1
        print(f"wrote {exe_path} ({os.path.getsize(exe_path)} bytes)")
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

# Optimise parsed functions (folding/inlining) before code generation.
def optimise(fns,closures=None,wrappers=None,indirect_ids=None):
    closures=closures or {}; wrappers=wrappers or {}
    indirect_ids=indirect_ids or set()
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
                e[0] in ("closure","icall") or
                (e[0]=="call" and e[2] not in INTS and e[2]!="len"
                 and not (e[2] in MATH1 and e[2] not in by_name)) or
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
        # never inline a u8/i32/f64 parameter or return: a
        # substituted int literal loses that type, so folding
        # f(x:u8)->u8 { ret x + 100 } at f(200) gave 300, not
        # 44, optimised-only (same trap as u8(x) folding above)
        if not has_call(body) and not reads_global(body) and \
           not has_agg(body) and not is_agg(f[4],types) and \
           not contains_fn(f[4]) and \
           f[4] not in ("u8","i32","f64") and \
           not any(is_agg(pt,types) or contains_fn(pt) or
                   pt in ("u8","i32","f64")
                   for _,pt in f[3]):
            inline[f[2]]=f

    def expr(e):
        tag=e[0]
        if tag=="icall":
            return (e[0],e[1],expr(e[2]),[expr(a) for a in e[3]])
        if tag=="call" and e[2] in inline and \
           id(e) not in indirect_ids:
            f=inline[e[2]]; args=[expr(a) for a in e[3]]
            body=f[6][0][2]
            ok=all(_uses(body,p)<=1 or a[0] in ("var","int","char","bool","float")
                   for a,(p,_) in zip(args,f[3]))
            if ok:
                return expr(_subst(body,{p:a for a,(p,_) in zip(args,f[3])}))
        if tag=="call":
            e=(e[0],e[1],e[2],[expr(a) for a in e[3]])
            if e[2]=="len" and e[3][0][0]=="str":
                return ("int",e[1],len(_enc(e[3][0][2])))
            if e[2]=="len" and e[3][0][0]=="array":
                return ("int",e[1],len(e[3][0][2]))
            if e[2]=="i64" and e[3][0][0]=="int":
                return ("int",e[1],_wrap64(e[3][0][2]))
            if e[2] in MATH1 and e[2] not in by_name:
                def _flit(a):
                    if a[0]=="float": return a[2]
                    if a[0]=="int": return float(a[2])
                    if a[0]=="un" and a[2]=="-":
                        v=_flit(a[3])
                        return -v if v is not None else None
                    return None
                vals=[_flit(a) for a in e[3]]
                if all(v is not None for v in vals):
                    return ("float",e[1],_math1_fold(e[2],vals))
            # u8(x)/i32(x) of a literal is NOT folded to a bare
            # int: the literal is untyped, so the declaration /
            # return / element would silently become i64 and
            # narrow wrapping would be lost optimised-only
            return e
        if tag=="array":
            return (e[0],e[1],[expr(x) for x in e[2]],list(e[3]))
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
            if x[0]=="float" and e[2]=="-":
                return ("float",e[1],-x[2])
            if x[0]=="int" and e[2]=="-": return ("int",e[1],_wrap64(-x[2]))
            if x[0]=="int" and e[2]=="~": return ("int",e[1],_wrap64(~x[2]))
            if e[2]=="~" and x[0]=="un" and x[2]=="~": return x[3]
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
            if l[0]=="float" and r[0]=="float":
                a,b=l[2],r[2]
                if op=="+": return ("float",e[1],a+b)
                if op=="-": return ("float",e[1],a-b)
                if op=="*": return ("float",e[1],a*b)
                if op=="/":
                    v=(a/b if b!=0 else
                       float("nan") if a==0 or a!=a else
                       float("inf") if (a>0)==(str(b)[0]!="-")
                       else float("-inf"))
                    return ("float",e[1],v)
                if op in ("==","!=","<","<=",">",">="):
                    v={"==":a==b,"!=":a!=b,"<":a<b,"<=":a<=b,
                       ">":a>b,">=":a>=b}[op]
                    return ("bool",e[1],v)
            # identities that keep evaluation of the other side
            # (int literal 0/1 only: never when the other side is
            # a float literal, where -0.0 + 0 would lose the sign)
            if op=="+" and r==("int",r[1],0) and l[0]!="float":
                return l
            if op=="+" and l[0]=="int" and l[2]==0 and r[0]!="float": return r
            if op=="-" and r[0]=="int" and r[2]==0 and l[0]!="float": return l
            if op=="*" and r[0]=="int" and r[2]==1 and l[0]!="float": return l
            if op=="*" and l[0]=="int" and l[2]==1 and r[0]!="float": return r
            if op=="*" and r[0]=="int" and r[2]==0 and l[0]=="int":
                # not for a narrow variable: a bare int literal
                # would lose the u8/i32 type of the result
                return ("int",e[1],0)
            if op=="/" and r[0]=="int" and r[2]==1 and l[0]!="float": return l
            # bitwise identities keep evaluation of the other side
            if op=="&" and r[0]=="int" and _wrap64(r[2])==-1: return l
            if op=="&" and l[0]=="int" and _wrap64(l[2])==-1: return r
            if op in ("|","^") and r[0]=="int" and r[2]==0: return l
            if op in ("|","^") and l[0]=="int" and l[2]==0: return r
            if op in ("<<",">>") and r[0]=="int" and r[2]&63==0: return l
            if l[0]=="int" and r[0]=="int":
                a,b=l[2],r[2]
                if op=="+": return ("int",e[1],_wrap64(a+b))
                if op=="-": return ("int",e[1],_wrap64(a-b))
                if op=="*": return ("int",e[1],_wrap64(a*b))
                if op=="&": return ("int",e[1],_wrap64(a&b))
                if op=="|": return ("int",e[1],_wrap64(a|b))
                if op=="^": return ("int",e[1],_wrap64(a^b))
                if op=="<<": return ("int",e[1],_wrap64(_wrap64(a)<<(b&63)))
                if op==">>": return ("int",e[1],_wrap64(a)>>(b&63))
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
         (f[0],f[1],f[2],f[3],f[4],f[5],stmts(f[6]),
          len(f)>7 and f[7])+(f[8:] if len(f)>8 else ())
         for f in fns]
    # dead-function elimination: keep only what main and the
    # export wrappers reach (exports are roots: the host calls
    # them, no Tok call site needs to exist)
    reach={f[2] for f in fns if f[0]=="fn" and
           (f[2]=="main" or (len(f)>7 and f[7]))}
    work=list(reach)
    by={f[2]:f for f in fns if f[0]=="fn"}
    def calls_in(x,acc):
        if isinstance(x,tuple):
            if x and x[0]=="call" and x[2] in by: acc.add(x[2])
            if x and x[0]=="closure" and x[2] in closures:
                acc.add(closures[x[2]]["synth"])
            if x and x[0]=="var" and x[2] in wrappers:
                acc.add(wrappers[x[2]])
            if x and x[0]=="call" and x[2] in ("print","eprint"):
                # may be print(f64): keep the prelude if present
                for nm in ("__tok_print_f64","__tok_eprint_f64"):
                    if nm in by: acc.add(nm)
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
            if target_name=="riscv" and i+3<len(lines) and \
               lines[i]=="  addi sp, sp, -16" and \
               re.match(r"  sd (a[01]), 0\(sp\)$",lines[i+1]) and \
               lines[i+3]=="  addi sp, sp, 16":
                m=re.match(r"  ld (\w+), 0\(sp\)$",lines[i+2])
                src=re.match(r"  sd (a[01]), 0\(sp\)$",lines[i+1]).group(1)
                if m:
                    if m.group(1)!=src: out.append(f"  mv {m.group(1)}, {src}")
                    i+=4; changed=True; continue
            if target_name=="x86" and i+1<len(lines):
                m1=re.match(r"  push (\w+)$",lines[i])
                m2=re.match(r"  pop (\w+)$",lines[i+1])
                if m1 and m2:
                    if m1.group(1)!=m2.group(1):
                        out.append(f"  mov {m2.group(1)}, {m1.group(1)}")
                    i+=2; changed=True; continue
            if target_name=="arm64" and i+1<len(lines):
                m1=re.match(r"  str (x\d+), \[sp, #-16\]!$",lines[i])
                m2=re.match(r"  ldr (x\d+), \[sp\], #16$",lines[i+1])
                if m1 and m2:
                    if m1.group(1)!=m2.group(1):
                        out.append(f"  mov {m2.group(1)}, {m1.group(1)}")
                    i+=2; changed=True; continue
            if re.match(r"  (mv|mov) (\w+), \2$",lines[i]):
                i+=1; changed=True; continue
            m=re.match(r"  (?:j|jmp|b) (\.L\w+)$",lines[i])
            if m and i+1<len(lines) and lines[i+1]==m.group(1)+":":
                i+=1; changed=True; continue
            out.append(lines[i]); i+=1
        lines=out
    return lines

if __name__=="__main__":
    # Deep nesting (parens, operator chains, nested blocks)
    # recurses per level in lex/parse/check/emit; the default
    # recursion limit rejected ~80 nested parens that tokc.tok
    # accepts. Run on a big-stack thread with a raised limit;
    # the RecursionError handler in main() still turns truly
    # absurd nesting into a clean error, never a traceback.
    sys.setrecursionlimit(1000000)
    try:
        import threading
        threading.stack_size(256*1024*1024)
        _result=[]
        _t=threading.Thread(
            target=lambda: _result.append(main(sys.argv)))
        _t.start(); _t.join()
        sys.exit(_result[0])
    except (ValueError, RuntimeError, OverflowError):
        sys.exit(main(sys.argv))
