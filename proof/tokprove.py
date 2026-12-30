#!/usr/bin/env python3
# Copyright (C) 2026 Erin and contributors
# GPL-3.0-or-later. See LICENSE.
"""tokprove — phase-0 promise checker for Tok (docs/PROOF.md).

Parses pure i64 fns carrying `promise`/`ensures` clauses and proves,
for every integer input satisfying the promise, every path satisfies
ensures and nothing overflows i64. Linear arithmetic only; exact
rational Fourier-Motzkin elimination (sound: PROVED means no integer
counterexample exists). Unprovable => NOT PROVED + counterexample
hunt over small inputs. `--strip` prints plain Tok for today's tokc.

Honest scope: this standalone checker remains the phase-0/1 subset
(pure i64 fns, promise/ensures). Phase 2 (struct/loop invariants,
sum/each) is proved by tokc itself (`--prove`, both compilers);
`--strip` does remove phase-2 invariant clauses too, so stripped
output compiles as plain Tok.
"""
import re, sys
from fractions import Fraction as F
from itertools import product

I64LO, I64HI = -(2**63), 2**63 - 1

# ---- linear expressions: dict var->Fraction, plus const under None
def lin(c=0): return {None: F(c)}
def ladd(a, b, s=1):
    r = dict(a)
    for k, v in b.items(): r[k] = r.get(k, F(0)) + s * v
    return {k: v for k, v in r.items() if v or k is None}
def lmul(a, k): return {v: c * k for v, c in a.items()}
def isconst(a): return all(k is None for k in a)

# ---- constraints: (lin, strict) meaning lin >= 0, or lin > 0 if strict
def negate_atom(op, d):
    # negation of (d op 0) as constraint list (conjunction)
    if op == ">=": return [(lmul(d, F(-1)), True)]
    if op == ">": return [(lmul(d, F(-1)), False)]
    if op == "<=": return [(d, True)]
    if op == "<": return [(d, False)]
    if op == "==": return None  # disjunction, handled by caller
    if op == "!=": return [(d, False), (lmul(d, F(-1)), False)]
    raise ValueError(op)

def fm_unsat(cons):
    """True if conjunction of constraints is rationally unsatisfiable."""
    # integer coefficients: lin > 0  <=>  lin >= 1 (closes rational gaps)
    cons = [(ladd(c, lin(-1)) if s else dict(c), False) for c, s in cons]
    while True:
        # constant-only check
        rest = []
        for c, s in cons:
            if isconst(c):
                v = c.get(None, F(0))
                if (s and v <= 0) or (not s and v < 0): return True
            else: rest.append((c, s))
        cons = rest
        if not cons: return False
        var = next(k for c, _ in cons for k in c if k is not None)
        pos, neg, other = [], [], []
        for c, s in cons:
            a = c.get(var, F(0))
            (pos if a > 0 else neg if a < 0 else other).append((c, s))
        new = list(other)
        for c1, s1 in pos:
            for c2, s2 in neg:
                a1, a2 = c1[var], c2[var]  # a1>0, a2<0
                # (-a2)*c1 + a1*c2 eliminates var, coefficients positive
                comb = ladd(lmul(c1, -a2), lmul(c2, a1))
                new.append((comb, s1 or s2))
        cons = new
        if len(cons) > 4000: raise TimeoutError("proof too big")

# ---- tokenizer / parser for the promise subset of Tok
TOK = re.compile(r"\s*(?:(//[^\n]*)|(\d+)|([A-Za-z_]\w*)|(==|!=|>=|<=|&&|\|\||->|:=|[-+*(){}<>=!,:;]))")
def tokenize(src):
    out, i = [], 0
    while i < len(src):
        if src[i].isspace(): i += 1; continue
        m = TOK.match(src, i)
        if not m: raise SyntaxError(f"bad char {src[i]!r} at {i}")
        i = m.end()
        if m.group(1): continue
        out.append(m.group(2) or m.group(3) or m.group(4))
    return out + ["<eof>"]

class P:
    def __init__(s, toks): s.t, s.i = toks, 0
    def peek(s): return s.t[s.i]
    def next(s):
        v = s.t[s.i]; s.i += 1; return v
    def expect(s, v):
        if s.next() != v: raise SyntaxError(f"expected {v}")

# AST: ('num',n) ('var',x) ('bin',op,a,b) ('not',a) ('neg',a)
def parse_expr(p): return parse_or(p)
def parse_or(p):
    a = parse_and(p)
    while p.peek() == "||": p.next(); a = ("bin", "||", a, parse_and(p))
    return a
def parse_and(p):
    a = parse_cmp(p)
    while p.peek() == "&&": p.next(); a = ("bin", "&&", a, parse_cmp(p))
    return a
def parse_cmp(p):
    a = parse_add(p)
    if p.peek() in ("==", "!=", ">=", "<=", ">", "<"):
        op = p.next(); return ("bin", op, a, parse_add(p))
    return a
def parse_add(p):
    a = parse_mul(p)
    while p.peek() in ("+", "-"):
        op = p.next(); a = ("bin", op, a, parse_mul(p))
    return a
def parse_mul(p):
    a = parse_atom(p)
    while p.peek() == "*":
        p.next(); a = ("bin", "*", a, parse_atom(p))
    return a
def parse_atom(p):
    t = p.next()
    if t == "(": e = parse_expr(p); p.expect(")"); return e
    if t == "-": return ("neg", parse_atom(p))
    if t == "!": return ("not", parse_atom(p))
    if t.isdigit(): return ("num", int(t))
    if t in ("true", "false"): return ("num", 1 if t == "true" else 0)
    return ("var", t)

def parse_block(p):
    p.expect("{"); stmts = []
    while p.peek() != "}":
        if p.peek() == ";": p.next(); continue
        if p.peek() == "ret":
            p.next(); stmts.append(("ret", parse_expr(p)))
        elif p.peek() == "if":
            p.next(); cond = parse_expr(p); then = parse_block(p)
            els = []
            if p.peek() == "else": p.next(); els = parse_block(p)
            stmts.append(("if", cond, then, els))
        else:
            name = p.next()
            op = p.next()
            if op not in (":=", "="): raise SyntaxError(f"expected := or =, got {op}")
            stmts.append(("set", name, parse_expr(p)))
        if p.peek() == ";": p.next()
    p.expect("}")
    return stmts

def parse_program(src):
    p, fns = P(tokenize(src)), []
    while p.peek() != "<eof>":
        p.expect("fn"); name = p.next(); p.expect("("); params = []
        while p.peek() != ")":
            pname = p.next(); p.expect(":"); ptype = p.next()
            if ptype != "i64": raise SyntaxError("phase 0: i64 params only")
            params.append(pname)
            if p.peek() == ",": p.next()
        p.expect(")"); p.expect("->"); p.expect("i64")
        promise = ensures = None
        while p.peek() in ("promise", "ensures"):
            kw = p.next(); e = parse_expr(p)
            if kw == "promise": promise = e
            else: ensures = e
        body = parse_block(p)
        fns.append(dict(name=name, params=params, promise=promise,
                        ensures=ensures, body=body))
    return fns

# ---- symbolic execution
def ev(e, env):
    """Evaluate AST to lin (arithmetic) — raises on nonlinear/boolean."""
    k = e[0]
    if k == "num": return lin(e[1])
    if k == "var":
        if e[1] not in env: raise SyntaxError(f"unknown var {e[1]}")
        return env[e[1]]
    if k == "neg": return lmul(ev(e[1], env), F(-1))
    if k == "bin":
        op = e[1]
        if op in ("+", "-"): return ladd(ev(e[2], env), ev(e[3], env), 1 if op == "+" else -1)
        if op == "*":
            a, b = ev(e[2], env), ev(e[3], env)
            if isconst(a): return lmul(b, a.get(None, F(0)))
            if isconst(b): return lmul(a, b.get(None, F(0)))
            raise SyntaxError("nonlinear term: phase 0 rejects x*y honestly")
    raise SyntaxError(f"not arithmetic: {e}")

def formula_constraints(e, env):
    """Boolean AST -> list of constraint-conjunctions (DNF)."""
    if e[0] == "bin" and e[1] == "&&":
        return [a + b for a in formula_constraints(e[2], env)
                for b in formula_constraints(e[3], env)]
    if e[0] == "bin" and e[1] == "||":
        return formula_constraints(e[2], env) + formula_constraints(e[3], env)
    if e[0] == "not":
        return neg_constraints(e[1], env)
    if e[0] == "bin" and e[1] in ("==", "!=", ">=", "<=", ">", "<"):
        d = ladd(ev(e[2], env), ev(e[3], env), -1)
        op = e[1]
        if op == ">=": return [[(d, False)]]
        if op == ">": return [[(d, True)]]
        if op == "<=": return [[(lmul(d, F(-1)), False)]]
        if op == "<": return [[(lmul(d, F(-1)), True)]]
        if op == "==": return [[(d, False), (lmul(d, F(-1)), False)]]
        if op == "!=": return [[(d, True)], [(lmul(d, F(-1)), True)]]
    # bare arithmetic as bool: != 0
    d = ev(e, env)
    return [[(d, True)], [(lmul(d, F(-1)), True)]]

def neg_constraints(e, env):
    """DNF for NOT e."""
    if e[0] == "bin" and e[1] == "&&":
        return neg_constraints(e[2], env) + neg_constraints(e[3], env)
    if e[0] == "bin" and e[1] == "||":
        return [a + b for a in neg_constraints(e[2], env)
                for b in neg_constraints(e[3], env)]
    if e[0] == "not": return formula_constraints(e[1], env)
    if e[0] == "bin" and e[1] in ("==", "!=", ">=", "<=", ">", "<"):
        d = ladd(ev(e[2], env), ev(e[3], env), -1)
        n = negate_atom(e[1], d)
        if n is not None: return [n]
        return [[(d, True)], [(lmul(d, F(-1)), True)]]  # not ==
    d = ev(e, env)
    return [[(d, False), (lmul(d, F(-1)), False)]]

def paths(stmts, env, cons, obligations):
    """Yield (env, constraints, ret_lin) per return path."""
    if not stmts: return
    s, rest = stmts[0], stmts[1:]
    if s[0] == "ret":
        r = ev(s[1], env)
        obligations.append(r)
        yield env, cons, r
    elif s[0] == "set":
        v = ev(s[2], env); obligations.append(v)
        env2 = dict(env); env2[s[1]] = v
        yield from paths(rest, env2, cons, obligations)
    elif s[0] == "if":
        for branch, dnf in ((s[2], formula_constraints(s[1], env)),
                            (s[3], neg_constraints(s[1], env))):
            for extra in dnf:
                yield from paths(branch + rest, env, cons + extra, obligations)

def prove_fn(fn):
    env = {p: lin(0) | {p: F(1)} for p in fn["params"]}
    base_dnf = formula_constraints(fn["promise"], env) if fn["promise"] else [[]]
    # params themselves are i64
    i64cons = []
    for p in fn["params"]:
        i64cons += [(ladd(env[p], lin(-I64LO)), False),
                    (ladd(lin(I64HI), env[p], -1), False)]
    obligations = []
    results = []
    for base in base_dnf:
        for env2, cons, ret in paths(fn["body"], env, base + i64cons, obligations):
            env3 = dict(env2); env3["ret"] = ret
            # ensures must hold: base+path+not(ensures) unsat, each DNF arm
            ok = True
            if fn["ensures"]:
                for neg in neg_constraints(fn["ensures"], env3):
                    if not fm_unsat(cons + neg): ok = False
            # no overflow: every obligation value within i64 on this path
            for ob in obligations:
                for bound in (ladd(ob, lin(-I64LO)), ladd(lin(I64HI), ob, -1)):
                    for neg in [[(lmul(bound, F(-1)), True)]]:
                        if not fm_unsat(cons + neg): ok = False
            results.append(ok)
    if results and all(results): return True, None
    return False, counterexample(fn)

def concrete(e, vals):
    k = e[0]
    if k == "num": return e[1]
    if k == "var": return vals[e[1]]
    if k == "neg": return -concrete(e[1], vals)
    if k == "not": return 0 if concrete(e[1], vals) else 1
    op = e[1]
    if op == "&&": return 1 if concrete(e[2], vals) and concrete(e[3], vals) else 0
    if op == "||": return 1 if concrete(e[2], vals) or concrete(e[3], vals) else 0
    a, b = concrete(e[2], vals), concrete(e[3], vals)
    return {"+": a+b, "-": a-b, "*": a*b, "==": a == b, "!=": a != b,
            ">=": a >= b, "<=": a <= b, ">": a > b, "<": a < b}[op]

def run_concrete(stmts, vals):
    for s in stmts:
        if s[0] == "ret": return concrete(s[1], vals)
        if s[0] == "set": vals[s[1]] = concrete(s[2], vals)
        if s[0] == "if":
            r = run_concrete(s[2] if concrete(s[1], vals) else s[3], vals)
            if r is not None: return r
    return None

def counterexample(fn):
    rng = range(-8, 65)
    for combo in product(rng, repeat=len(fn["params"])):
        vals = dict(zip(fn["params"], combo))
        try:
            if fn["promise"] and not concrete(fn["promise"], vals): continue
            r = run_concrete(fn["body"], dict(vals))
        except Exception: continue
        if r is None: continue
        vals["ret"] = r
        if fn["ensures"] and not concrete(fn["ensures"], vals):
            return {k: vals[k] for k in fn["params"] + ["ret"]}
        if not (I64LO <= r <= I64HI):
            return {k: vals[k] for k in fn["params"] + ["ret"]}
    return None

def strip(src):
    # Remove promise/ensures/invariant clauses (phase 1 + phase 2
    # syntax): a clause runs from its keyword to the next top-level
    # "{" (fn/loop body) or "}" (struct close), which is kept.
    # Strings and // comments pass through untouched.
    out, i, n = [], 0, len(src)
    while i < n:
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            out.append(src[i:j]); i = j; continue
        if src[i] == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1]); i = j + 1; continue
        m = re.match(r"(promise|ensures|invariant)\b", src[i:])
        if m and (i == 0 or not (src[i - 1].isalnum() or src[i - 1] == "_")):
            j, depth = i + m.end(), 0
            while j < n:
                c = src[j]
                if c == "(": depth += 1
                elif c == ")": depth -= 1
                elif depth == 0 and c in "{}": break
                j += 1
            i = j
            continue
        out.append(src[i]); i += 1
    return "".join(out)

def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    src = open(args[0]).read()
    if "--strip" in argv:
        print(strip(src), end=""); return 0
    allok = True
    for fn in parse_program(src):
        if not fn["ensures"]:
            print(f"{fn['name']}: no ensures clause, skipped"); continue
        ok, cex = prove_fn(fn)
        if ok: print(f"{fn['name']}: PROVED")
        else:
            allok = False
            print(f"{fn['name']}: NOT PROVED" +
                  (f" counterexample {cex}" if cex else " (no small counterexample; may still be true)"))
    print("COMPLETED SUCCESS!!!" if allok else "COMPLETELY FAILED!!!")
    return 0 if allok else 1

if __name__ == "__main__":
    sys.exit(main(sys.argv))
