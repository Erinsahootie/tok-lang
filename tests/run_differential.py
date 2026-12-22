#!/usr/bin/env python3
"""Differential sweep: opt vs --no-opt must agree (output + exit),
and malformed programs must fail cleanly (tokc.Err, never a
traceback-class exception).

Corpus: every example, a generated set of small deterministic
programs (arithmetic/wrap/shadowing/branches/loops/slices), and
malformed mutations (truncations + token swaps of valid programs).
x86-64 runs natively; a RISC-V subset runs in risky.
Run: python3 tests/run_differential.py"""
import os, random, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import tokc

RISKY = os.path.expanduser(
    "~/workspace/infektedpc/risky-riscv-emulator/target/release/rv64-emu")
TMP = tempfile.mkdtemp(prefix="tok-diff-")
passed = failed = 0
failures = []

def check(name, cond, detail=""):
    global passed, failed
    if cond: passed += 1
    else:
        failed += 1; failures.append(f"{name}: {detail}")

def run_src(src, target, opt, tag, avx2=True):
    asm = tokc.compile_source(src, target, opt=opt, avx2=avx2)
    base = os.path.join(TMP, tag)
    open(base + ".s", "w").write(asm)
    tokc.build_elf(base + ".s", base + ".elf", target)
    cmd = ([RISKY, "--system", base + ".elf"] if target == "riscv64"
           else [base + ".elf"])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return r.stdout, r.returncode

def generated():
    rng = random.Random(20261213)
    progs = []
    for i in range(60):
        a, b, c = (rng.randint(-50, 300) for _ in range(3))
        op = rng.choice(["+", "-", "*"])
        progs.append(
            f"fn main() !io {{ x := u8({abs(a) % 256});"
            f" y := i32({b * 10000000}); x += {abs(c) % 200};"
            f" print(x); print(\" \"); print(y {op} {abs(b) + 1});"
            f" print(\"\\n\") }}")
    for i in range(40):
        a, b = rng.randint(-20, 20), rng.randint(1, 9)
        progs.append(
            f"fn f(n:i64) -> i64 {{ s := 0;"
            f" for i in 0..n {{ x := i * {b};"
            f" if x > {a} {{ x := x + 100 }} s += x }}"
            f" ret s }} fn main() !io {{ print(f(12));"
            f" print(\"\\n\") }}")
    for i in range(30):
        n = rng.randint(1, 8)
        elems = ",".join(str(rng.randint(-9, 99)) for _ in range(n))
        progs.append(
            f"fn main() !io {{ xs := [{elems}]; s := 0;"
            f" for x in xs {{ s += x }} print(s); print(\" \");"
            f" print(xs[{n - 1}]); print(\"\\n\") }}")
    for i in range(30):
        a = rng.randint(-100000, 100000)
        progs.append(
            f"g := {a}\nfn h(v:i64) -> i64 {{ ret v + g }}"
            f" fn main() !io {{ g := 7; print(h(1)); print(\" \");"
            f" print(g); print(\"\\n\") }}")
    for i in range(30):
        a = rng.randint(-50, 50); b = rng.randint(-50, 50)
        progs.append(
            "struct P { x:i64, y:i64 } enum E { A(i64), B(P), C }"
            " fn v(e:E) -> i64 { ret match e {"
            " A(n) => n, B(p) => p.x + p.y, C => 0 } }"
            f" fn main() !io {{ p := P{{x:{a}, y:{b}}};"
            " xs := alloc(E, 3); xs[0] = E.A(p.x);"
            " xs[1] = E.B(p); xs[2] = E.C; t := 0;"
            " for e in xs { t += v(e) }"
            ' print(t); print("\\n") }')
    return progs

corpus = []
exdir = os.path.join(os.path.dirname(__file__), "..", "examples")
for name in sorted(os.listdir(exdir)):
    if name.endswith(".tok") and name != "bench.tok":
        corpus.append((name, open(os.path.join(exdir, name)).read()))
corpus += [(f"gen{i}", s) for i, s in enumerate(generated())]
# vectorisation idioms (bench/VECTORISATION.md): opt must agree
# with --no-opt on map/fill/copy/sum, remainders (odd lengths),
# overlapping sub() views (scalar fallback), short src (trap),
# in-place ops, and f64 reduction (never vectorised: order kept).
# Lengths cross the AVX2 dispatch threshold (n>=16) and every
# 4->2->1 remainder class; vec-* cases also run --no-avx2 (SSE2
# path) and must agree with both (see the corpus loop below).
for n in (0, 1, 2, 3, 15, 16, 17, 18, 19, 20, 21, 31, 33):
    corpus.append((f"vec-map{n}",
        f"fn main() !io {{ a := alloc(f64, {n}); b := alloc(f64, {n});"
        f" for i in 0..len(a) {{ a[i] = 1.5 }}"
        f" for i in 0..len(b) {{ b[i] = a[i] * 3.0 }}"
        f" s := 0.0; for i in 0..len(b) {{ s += b[i] }}"
        f" print(s); print(\"\\n\") }}"))
    corpus.append((f"vec-sum{n}",
        f"fn main() !io {{ c := alloc(i64, {n});"
        f" for i in 0..len(c) {{ c[i] = i * 3 - 1 }}"
        f" s := 5; for i in 0..len(c) {{ s += c[i] }}"
        f" print(s); print(\"\\n\") }}"))
for n in (0, 1, 2, 3, 15, 16, 17, 18, 19, 20, 21, 31, 33):
    corpus.append((f"vec-bitand{n}",
        f"fn main() !io {{ a := alloc(i64, {n}); b := alloc(i64, {n});"
        f" for i in 0..len(a) {{ a[i] = i * 37 - 50 }}"
        f" for i in 0..len(b) {{ b[i] = a[i] & 0x3c }}"
        f" for i in 0..len(a) {{ a[i] |= 0x0f }}"
        f" s := 0; for i in 0..len(b) {{ s += b[i] ^ a[i] }}"
        f" print(s); print(\"\\n\") }}"))
corpus += [
    ("bitwise-mixed",
     "fn f(x:i64, n:i64) -> i64 { ret ((x << n) | (x >> (64 - n)))"
     " & 0xffffffff }"
     " fn main() !io { print(f(0x12345678, 8)); print(\" \");"
     " print(f(0 - 1, 63)); print(\" \"); print(~5 ^ 3 | 8 & 12);"
     " print(\"\\n\") }"),
    ("bitwise-identities",
     "fn g(x:i64) -> i64 { ret (x & -1) | 0 ^ 0 }"
     " fn main() !io { y := 41; print(g(y)); print(\" \");"
     " print(~~y); print(\" \"); print(y << 64); print(\"\\n\") }"),
]
corpus += [
    ("math1-fold-vs-runtime",
     "fn main() !io { x := 2.0; print(sqrt(x) + sqrt(2.0) +"
     " floor(-1.5) + round(2.5) + round(-1.5) + fmin(1.0, 2.0) +"
     " fabs(-3.5) + trunc(-1.9)); print(\" \");"
     " print(1.0 / fmin(-0.0, 0.0)); print(\" \");"
     " print(sqrt(-1.0)); print(\"\\n\") }"),
    ("math1-tree",
     "fn main() !io { a := 3.0; b := 4.0;"
     " print(sqrt(a * a + b * b) + fabs(a - b) * fmax(a, b));"
     " print(\"\\n\") }"),
]
corpus += [
    ("vec-overlap-fwd",
     "fn main() !io { c := alloc(i64, 8);"
     " for i in 0..len(c) { c[i] = i }"
     " d := sub(c, 1, 8);"
     " for i in 0..len(d) { d[i] = c[i] + 100 }"
     " for i in 0..len(c) { print(c[i]); print(\" \") }"
     " print(\"\\n\") }"),
    ("vec-overlap-back",
     "fn main() !io { c := alloc(i64, 8);"
     " for i in 0..len(c) { c[i] = i }"
     " d := sub(c, 0, 7); e := sub(c, 1, 8);"
     " for i in 0..len(d) { d[i] = e[i] + 100 }"
     " for i in 0..len(c) { print(c[i]); print(\" \") }"
     " print(\"\\n\") }"),
    ("vec-inplace",
     "fn main() !io { a := alloc(f64, 5);"
     " for i in 0..len(a) { a[i] = 2.0 }"
     " for i in 0..len(a) { a[i] *= a[i] }"
     " for i in 0..len(a) { a[i] = 10.0 - a[i] }"
     " print(a[4]); print(\"\\n\") }"),
    ("vec-two-src",
     "fn main() !io { a := alloc(i64, 9); b := alloc(i64, 9);"
     " d := alloc(i64, 9);"
     " for i in 0..len(a) { a[i] = i }"
     " for i in 0..len(b) { b[i] = i * 10 }"
     " for i in 0..len(d) { d[i] = b[i] - a[i] }"
     " print(d[8]); print(\"\\n\") }"),
    ("vec-short-src-trap",
     "fn main() !io { a := alloc(i64, 8); b := alloc(i64, 3);"
     " for i in 0..len(a) { a[i] = b[i] + 1 }"
     " print(a[0]); print(\"\\n\") }"),
    ("vec-f64-reduction-order",
     "fn main() !io { a := alloc(f64, 4);"
     " a[0] = 1e16; a[1] = 1.0; a[2] = -1e16; a[3] = 1.0;"
     " s := 0.0; for i in 0..len(a) { s += a[i] }"
     " print(s); print(\"\\n\") }"),
    # AVX2-sized (n>=16) versions: shifted overlap must still
    # fall back to scalar, exact overlap/prescale/swap/two-src
    # take the 4-lane path with 4->2->1 remainder (33 = 8*4+1)
    ("vec-overlap-fwd33",
     "fn main() !io { c := alloc(i64, 34);"
     " for i in 0..len(c) { c[i] = i }"
     " d := sub(c, 1, 34);"
     " for i in 0..len(d) { d[i] = c[i] + 100 }"
     " s := 0; for i in 0..len(c) { s += c[i] * (i + 1) }"
     " print(s); print(\"\\n\") }"),
    ("vec-overlap-back33",
     "fn main() !io { c := alloc(i64, 34);"
     " for i in 0..len(c) { c[i] = i }"
     " d := sub(c, 0, 33); e := sub(c, 1, 34);"
     " for i in 0..len(d) { d[i] = e[i] + 100 }"
     " s := 0; for i in 0..len(c) { s += c[i] * (i + 1) }"
     " print(s); print(\"\\n\") }"),
    ("vec-inplace33",
     "fn main() !io { a := alloc(f64, 33);"
     " for i in 0..len(a) { a[i] = 2.0 }"
     " for i in 0..len(a) { a[i] *= a[i] }"
     " for i in 0..len(a) { a[i] = 10.0 - a[i] }"
     " s := 0.0; for i in 0..len(a) { s += a[i] }"
     " print(s); print(\"\\n\") }"),
    ("vec-prescale33",
     "fn main() !io { a := alloc(f64, 33); b := alloc(f64, 33);"
     " for i in 0..len(a) { a[i] = f64(i) * 0.5 }"
     " for i in 0..len(b) { b[i] = 1.25 }"
     " for i in 0..len(a) { a[i] = a[i] * 0.5 + b[i] }"
     " for i in 0..len(a) { a[i] = a[i] * 2.0 - b[i] }"
     " s := 0.0; for i in 0..len(a) { s += a[i] }"
     " print(s); print(\"\\n\") }"),
    ("vec-two-src33",
     "fn main() !io { a := alloc(i64, 33); b := alloc(i64, 33);"
     " d := alloc(i64, 33);"
     " for i in 0..len(a) { a[i] = i }"
     " for i in 0..len(b) { b[i] = i * 10 }"
     " for i in 0..len(d) { d[i] = b[i] - a[i] }"
     " for i in 0..len(d) { d[i] = 1000 - d[i] }"
     " s := 0; for i in 0..len(d) { s += d[i] }"
     " print(s); print(\"\\n\") }"),
    ("vec-bitxor33",
     "fn main() !io { a := alloc(i64, 33); b := alloc(i64, 33);"
     " for i in 0..len(a) { a[i] = i * 37 - 50 }"
     " for i in 0..len(b) { b[i] = a[i] ^ 0x5a }"
     " for i in 0..len(a) { a[i] ^= b[i] }"
     " s := 0; for i in 0..len(a) { s += a[i] }"
     " print(s); print(\"\\n\") }"),
    ("vec-short-src-trap33",
     "fn main() !io { a := alloc(i64, 33); b := alloc(i64, 20);"
     " for i in 0..len(a) { a[i] = b[i] + 1 }"
     " print(a[0]); print(\"\\n\") }"),
]

corpus += [
    ("closure-capture",
     "fn main() !io { k := 10;"
     " f := fn(x:i64) -> i64 { ret x + k }; k = 99;"
     ' print(f(5)); print("\\n") }'),
    ("closure-callbacks",
     "fn twice(x:i64) -> i64 { ret x * 2 }"
     " fn apply(xs:[]i64, cb: fn(i64) -> i64) -> i64 {"
     "  t := 0; for x in xs { t += cb(x) } ret t }"
     ' fn main() !io { print(apply([1,2,3], twice)); print(" ");'
     ' print(apply([1,2,3], fn(x) { ret x * x }));'
     ' print("\\n") }'),
    ("closure-handler-slice",
     "struct Button { on_click: fn(i64) !io }"
     " fn make_adder(k:i64) -> fn(i64) -> i64 {"
     "  ret fn(x:i64) -> i64 { ret x + k } }"
     " fn main() !io { state := alloc(i64, 1);"
     "  btn := Button{on_click: fn(n:i64) !io {"
     "   state[0] += n; print(state[0]); print(\" \") }};"
     "  btn.on_click(5); hs := [make_adder(3), make_adder(100)];"
     '  print(hs[1](1)); print("\\n") }'),
]

for idx, (name, src) in enumerate(corpus):
    try:
        o = run_src(src, "x86_64", True, f"d{idx}o")
        n = run_src(src, "x86_64", False, f"d{idx}n")
        check(f"diff-x86/{name}", o == n, f"opt={o} noopt={n}")
        if name.startswith("vec-"):
            # SSE2-only path must agree with AVX2 dispatch + scalar
            s = run_src(src, "x86_64", True, f"d{idx}s", avx2=False)
            check(f"diff-x86-noavx2/{name}", s == n,
                  f"noavx2={s} noopt={n}")
    except Exception as ex:
        check(f"diff-x86/{name}", False, str(ex)[:200])
    if idx % 4 == 0:  # RISC-V subset (emulator is slower)
        try:
            o = run_src(src, "riscv64", True, f"r{idx}o")
            n = run_src(src, "riscv64", False, f"r{idx}n")
            check(f"diff-riscv/{name}", o == n, f"opt={o} noopt={n}")
        except Exception as ex:
            check(f"diff-riscv/{name}", False, str(ex)[:200])

# malformed sweep: truncations and token swaps must raise
# tokc.Err (or, rarely, still compile) — never anything else
seeds = [s for _, s in corpus[:5]] + [
    'fn main() !io { xs := ["ada","grace"]; print(len(xs)) }',
    "fn f(a:i64,b:i64) -> i64 { ret a / b }"
    " fn main() !io { print(f(1,0)) }",
    "g := u8(200)\nfn main() !io { print(g) }",
    open(os.path.join(exdir, "structs.tok")).read(),
]
malformed = 0
for si, src in enumerate(seeds):
    variants = [src[:k] for k in range(0, len(src), 7)]
    toks = src.split(" ")
    for k in range(0, len(toks) - 1, 3):
        t = toks[:]; t[k], t[k + 1] = t[k + 1], t[k]
        variants.append(" ".join(t))
    variants += [src.replace(x, y) for x, y in
                 [("{", "("), ("}", "]"), (":=", "="), ("fn", "fun"),
                  ("print", "prnt"), ("i64", "i128"), (";", "@")]]
    for vi, bad in enumerate(variants):
        malformed += 1
        for target in ("x86_64", "riscv64"):
            try:
                tokc.compile_source(bad, target, opt=vi % 2 == 0)
            except tokc.Err:
                pass
            except Exception as ex:
                check(f"malformed/{si}/{vi}/{target}", False,
                      f"{type(ex).__name__}: {ex} src={bad[:80]!r}")
check("malformed-sweep-count", malformed > 200, str(malformed))
print(f"corpus {len(corpus)} programs, malformed {malformed} variants")
print(f"{passed} passed, {failed} failed")
for f in failures: print("FAIL", f)
sys.exit(1 if failed else 0)
