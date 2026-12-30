#!/usr/bin/env python3
"""Self-hosting proof for Tok.

Stage 0: tokc.py compiles tokc.tok        -> compiler A
Stage 1: A compiles tokc.tok              -> assembly -> compiler B
Stage 2: B compiles tokc.tok              -> assembly -> compiler C
Fixpoint: B and C assembly byte-identical (sha256 reported).

Also: B compiles every example for x86-64 (run natively) and
RISC-V (run in risky), optimised and --no-opt, outputs checked;
error cases are rejected by B with the right message; the RISC-V
build of the compiler itself runs in risky (bare metal has no
filesystem/argv, so it prints usage and exits 2 — defined
behaviour, checked here).

Run: python3 tests/run_selfhost.py
"""
import hashlib, os, subprocess, sys, tempfile, time

ROOT = os.path.join(os.path.dirname(__file__), "..")
RISKY = os.path.expanduser(
    "~/workspace/infektedpc/risky-riscv-emulator/target/release/rv64-emu")
TMP = tempfile.mkdtemp(prefix="tok-selfhost-")
passed = failed = 0
failures = []

def check(name, cond, detail=""):
    global passed, failed
    if cond: passed += 1
    else:
        failed += 1; failures.append(f"{name}: {detail}")

def run(cmd, timeout=120):
    return subprocess.run(cmd, capture_output=True, text=True,
                          timeout=timeout)

def assemble_x86(asm, elf):
    obj = asm + ".o"
    r = run(["clang", "-c", asm, "-o", obj])
    assert r.returncode == 0, r.stderr
    r = run(["ld", "-o", elf, obj])
    assert r.returncode == 0, r.stderr

LINK_RISCV = """ENTRY(_start)
SECTIONS { . = 0x80000000;
  .text : { *(.text) } .rodata : { *(.rodata) }
  .data : { *(.data) } .bss : { *(.bss) } }
"""

def assemble_riscv(asm, elf):
    obj = asm + ".o"
    r = run(["clang", "--target=riscv64", "-march=rv64imfd",
             "-mabi=lp64", "-c", asm, "-o", obj])
    assert r.returncode == 0, r.stderr
    ld = asm + ".ld"
    open(ld, "w").write(LINK_RISCV)
    r = run(["ld.lld", "-T", ld, obj, "-o", elf])
    assert r.returncode == 0, r.stderr

def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

tokc_tok = os.path.join(ROOT, "tokc.tok")

# ---- stage 0: Python compiles tokc.tok -> A
a_elf = os.path.join(TMP, "A.elf")
r = run([sys.executable, os.path.join(ROOT, "tokc.py"), tokc_tok,
         "--target", "x86_64", "--elf", "-o", a_elf])
check("stage0-python-compiles-tokc.tok", r.returncode == 0, r.stderr)

# ---- stage 1: A compiles tokc.tok -> B
b_asm = os.path.join(TMP, "B.s")
t0 = time.time()
r = run([a_elf, tokc_tok, "--target", "x86_64", "-o", b_asm])
t_a = time.time() - t0
check("stage1-A-compiles-tokc.tok", r.returncode == 0, r.stderr)
b_elf = os.path.join(TMP, "B.elf")
assemble_x86(b_asm, b_elf)

# ---- stage 2: B compiles tokc.tok -> C ; fixpoint
c_asm = os.path.join(TMP, "C.s")
t0 = time.time()
r = run([b_elf, tokc_tok, "--target", "x86_64", "-o", c_asm])
t_b = time.time() - t0
check("stage2-B-compiles-tokc.tok", r.returncode == 0, r.stderr)
check("fixpoint-B-asm-eq-C-asm", sha(b_asm) == sha(c_asm),
      f"B {sha(b_asm)} C {sha(c_asm)}")
print(f"stage1 A->B assembly sha256 {sha(b_asm)}")
print(f"stage2 B->C assembly sha256 {sha(c_asm)}")
print(f"compile tokc.tok: A {t_a:.3f}s, B {t_b:.3f}s")

# ---- B honours --arena-mib (default 64, 1..4096): same .skip
# as tokc.py for the same input+flag on every target B emits
# (the compilers' assembly otherwise differs in comments/frames;
# the byte-identical guarantee is the B==C fixpoint above, also
# checked under --arena-mib 256 below), usage error otherwise,
# and a >64 MiB alloc runs in a 256 MiB arena on x86-64.
arena_src = os.path.join(TMP, "arena.tok")
open(arena_src, "w").write(
    "fn main() !io { xs := alloc(u8, 104857600);"
    " xs[0] = 65; xs[104857599] = 66;"
    " print(len(xs)); print(\" \");"
    " print(xs[0] + xs[104857599]); print(\"\\n\") }")
for target in ("x86_64", "riscv64", "x86_64-windows",
               "x86_64-macos"):
    for mib, nbytes in ((None, 67108864), (256, 268435456),
                        (1, 1048576)):
        flag = [] if mib is None else ["--arena-mib", str(mib)]
        asm_b = os.path.join(TMP, f"arena-B-{target}-{mib}.s")
        asm_py = os.path.join(TMP, f"arena-py-{target}-{mib}.s")
        r_b = run([b_elf, arena_src, "--target", target]
                  + flag + ["-o", asm_b])
        r_py = run([sys.executable,
                    os.path.join(ROOT, "tokc.py"), arena_src,
                    "--target", target] + flag
                   + ["-o", asm_py[:-2]])
        skip = f"\n__arena: .skip {nbytes}\n"
        check(f"arena/{target}/{mib or 'default'}",
              r_b.returncode == 0 and r_py.returncode == 0
              and skip in open(asm_b).read()
              and skip in open(asm_py).read(),
              f"B code={r_b.returncode} py code={r_py.returncode}")
arena_lib_src = os.path.join(TMP, "arena-lib.tok")
open(arena_lib_src, "w").write(
    "export fn bump() -> i64 { ret 1 }\n")
asm_b = os.path.join(TMP, "arena-B-lib.s")
r = run([b_elf, arena_lib_src, "--target", "x86_64", "--lib",
         "--arena-mib", "256", "-o", asm_b])
check("arena/lib-256", r.returncode == 0
      and "\n__arena: .skip 268435456\n" in open(asm_b).read(),
      r.stderr)
for bad in ("0", "4097", "-1", "abc", "1.5", "+64", ""):
    r = run([b_elf, arena_src, "--arena-mib", bad,
             "-o", os.path.join(TMP, "arena-bad.s")])
    check(f"arena-err/{bad!r}",
          r.returncode == 2 and "--arena-mib" in r.stderr,
          f"code={r.returncode} stderr={r.stderr!r}")
r = run([b_elf, arena_src, "--arena-mib"])
check("arena-err/missing",
      r.returncode == 2 and "--arena-mib" in r.stderr,
      f"code={r.returncode} stderr={r.stderr!r}")
# 100 MiB alloc compiled by B with --arena-mib 256 runs natively
arena_asm = os.path.join(TMP, "arena-run.s")
r = run([b_elf, arena_src, "--target", "x86_64",
         "--arena-mib", "256", "-o", arena_asm])
ok = r.returncode == 0
out = ""
if ok:
    assemble_x86(arena_asm, arena_asm + ".elf")
    rr = run([arena_asm + ".elf"], timeout=30)
    out, ok = rr.stdout, rr.returncode == 0
check("arena-100mib-runs/x86_64", ok and out == "104857600 131\n",
      f"got {out!r}")
# fixpoint under the flag: A and B compiling tokc.tok with
# --arena-mib 256 emit byte-identical assembly
a256_asm = os.path.join(TMP, "A256.s")
b256_asm = os.path.join(TMP, "B256.s")
r_a = run([a_elf, tokc_tok, "--target", "x86_64",
           "--arena-mib", "256", "-o", a256_asm])
r_b = run([b_elf, tokc_tok, "--target", "x86_64",
           "--arena-mib", "256", "-o", b256_asm])
check("fixpoint-arena256-A-asm-eq-B-asm",
      r_a.returncode == 0 and r_b.returncode == 0
      and sha(a256_asm) == sha(b256_asm)
      and "\n__arena: .skip 268435456\n" in open(b256_asm).read(),
      f"A code={r_a.returncode} B code={r_b.returncode}")


# ---- B compiles the examples, both targets, opt and no-opt
EXPECTED = {
    "hello": "hello from tok\n",
    "fib": "0 1 1 2 3 5 8 13 21 34 55 \nsum=42\n",
    "fizzbuzz": "".join(
        ("FizzBuzz" if i % 15 == 0 else "Fizz" if i % 3 == 0 else
         "Buzz" if i % 5 == 0 else str(i)) + "\n" for i in range(1, 16)),
    "primes": "2 3 5 7 11 13 17 19 23 29 31 37 41 43 47 \ncount=15\n",
    "strings": "assembly len=8 vowels=2\nreversed=ylbmessa\n",
    "bench": "838041600000\n",
    "closures": "clicks=1\nclicks=3\n16 6\n115\n",
    "nested-slices": "edsger 3\n15\nhi ell\n",
    "empty-slices": "0 0 true true 0 2\n",
}
for name, want in EXPECTED.items():
    src = os.path.join(ROOT, "examples", name + ".tok")
    for target in ("x86_64", "riscv64"):
        for opt in (True, False):
            if name == "bench" and target == "riscv64":
                continue  # 200k rounds in the interpreter: too slow
            asm = os.path.join(TMP, f"{name}-{target}-{opt}.s")
            elf = asm + ".elf"
            cmd = [b_elf, src, "--target", target, "-o", asm]
            if not opt: cmd.append("--no-opt")
            r = run(cmd)
            ok = r.returncode == 0
            out = ""
            if ok:
                if target == "x86_64":
                    assemble_x86(asm, elf)
                    rr = run([elf], timeout=60)
                else:
                    assemble_riscv(asm, elf)
                    rr = run([RISKY, "--system", elf], timeout=60)
                out, ok = rr.stdout, rr.returncode == 0
            check(f"example/{name}/{target}/{'opt' if opt else 'noopt'}",
                  ok and out == want, f"got {out!r} want {want!r}")

# ---- B rejects bad programs with the right message
ERR_CASES = [
    ("implicit-conv", "fn f(x:u8) -> i64 { ret x }"
                      "fn main() !io { print(f(1)) }",
     "no implicit conversion"),
    ("io-effect", 'fn f() { print("x") } fn main() !io { f() }',
     "needs !io"),
    ("unknown-var", "fn main() !io { print(nope) }", "unknown variable"),
    ("literal-range", "fn f(x:u8) -> u8 { ret x }"
                      "fn main() !io { print(f(300)) }", "does not fit"),
    ("missing-ret", "fn f() -> i64 { x := 1 } fn main() !io { print(f()) }",
     "without ret"),
    ("index-non-slice", "fn main() !io { x := 3; print(x[0]) }",
     "not a slice"),
    ("bool-cond", "fn main() !io { if 1 { print(1) } }", "must be bool"),
    ("dup-global", "x := 1\nx := 2\nfn main() !io { print(x) }",
     "duplicate"),
    ("nested-slice-eq", 'fn main() !io { xs := ["a"];'
     " print(xs == xs) }", "slice equality needs scalar"),
    ("nested-slice-ordering", 'fn main() !io { xs := ["a"];'
     ' print(xs < xs) }', "== and != only"),
    ("slice-of-result", "fn f(xs:[]!i64) -> i64 { ret 1 }"
     "fn main() !io { print(1) }", "slice of !T"),
    ("empty-array-no-context",
     "fn main() !io { x := []; print(len(x)) }",
     "empty array literal has no element type"),
    ("empty-array-non-slice-arg",
     "fn f(x:i64) -> i64 { ret x } fn main() !io { print(f([])) }",
     "empty array literal is not"),
    ("empty-array-eq-both", "fn main() !io { print([] == []) }",
     "empty array literal has no element type"),
    ("trailing-comma-double-call", "fn main() !io { print(1,,) }",
     "unexpected token"),
    ("float-mod-assign",
     "fn main() !io { x := 7.5; x %= 2.0; print(x) }",
     "%= needs integers"),
    ("unicode-ident",
     "fn main() !io { caf\u00e9 := 1; print(1) }",
     "unexpected character"),
    ("unicode-digit", "fn main() !io { print(\u0663) }",
     "unexpected character"),
    ("unicode-char", "fn main() !io { print('\u00e9') }",
     "char literal is one character"),
    ("trailing-comma-double-array",
     "fn main() !io { xs := [1,,]; print(xs[0]) }",
     "unexpected token"),
    ("quirk-neg-literal-u8", "fn f() -> u8 { ret -1 }"
     " fn main() !io { print(f()) }", "does not fit"),
    ("quirk-literal-binop-u8", "fn main() !io { x := u8(10);"
     " print(x + 300) }", "does not fit"),
    # --300 is 300: minus chains range-check the true value
    ("negneg-literal-u8", "fn f() -> u8 { ret --300 }"
     " fn main() !io { print(f()) }", "does not fit"),
    ("negneg-literal-arg-u8", "fn f(x:u8) -> u8 { ret x }"
     " fn main() !io { print(f(--300)) }", "does not fit"),
    ("negneg-literal-binop-u8", "fn main() !io { x := u8(10);"
     " print(x + --300) }", "does not fit"),
    ("negneg-literal-compound-u8", "fn main() !io { x := u8(10);"
     " x += --300; print(x) }", "does not fit"),
    ("negneg-literal-i32", "fn f() -> i32 { ret --2147483648 }"
     " fn main() !io { print(f()) }", "does not fit"),
    ("literal-too-large",
     "fn main() !io { print(99999999999999999999) }",
     "integer literal too large"),
    ("literal-hex-too-large",
     "fn main() !io { print(0x10000000000000000) }",
     "integer literal too large"),
    ("literal-hex-no-digits", "fn main() !io { print(0x) }",
     "hex literal needs at least one digit after 0x"),
    ("literal-hex-underscores-only",
     "fn main() !io { print(0x__) }",
     "hex literal needs at least one digit after 0x"),
    ("literal-hex-neg-min",
     "fn main() !io { print(-0x8000000000000000) }",
     "does not fit in i64"),
    # shared 4096 parser nesting cap: clean error in B too,
    # never stack-into-arena corruption (was: trap/segfault)
    ("nesting-parens-too-deep",
     "fn main() !io { print(" + "(" * 5000 + "1" + ")" * 5000 + ") }",
     "expression nested too deeply"),
    ("nesting-type-too-deep",
     "fn f(x:" + "[]" * 5000 + "i64) -> i64 { ret 0 }"
     " fn main() !io { print(1) }",
     "type nested too deeply"),
    ("nesting-blocks-too-deep",
     "fn main() !io { " + "if true { " * 5000 + "print(1) "
     + " }" * 5000 + " }",
     "nested too deeply"),
    ("literal-hex-u8",
     "fn f(x:u8) -> u8 { ret x }"
     " fn main() !io { print(f(0xffffffffffffffff)) }",
     "does not fit"),
    ("literal-hex-i32",
     "fn f(x:i32) -> i32 { ret x }"
     " fn main() !io { print(f(0xffffffff)) }",
     "does not fit"),
    ("literal-i64-plus-one",
     "fn main() !io { x := 9223372036854775808; print(x) }",
     "does not fit in i64"),
    ("negneg-literal-i64-plus-one",
     "fn main() !io { print(--9223372036854775808) }",
     "does not fit in i64"),
    ("match-not-exhaustive",
     "enum E{A,B} fn main() !io { e:=E.A; print(match e { A => 1 })}",
     "not exhaustive"),
    ("struct-missing-field",
     "struct P{x:i64,y:i64} fn main() !io { p:=P{x:1}; print(p.x)}",
     "missing field"),
    ("export-main", "export fn main() -> i64 { ret 0 }",
     "main cannot be export"),
    ("export-slice-ret", "export fn f() -> []u8 { ret \"x\" }"
     " fn main() !io { print(1) }", "cannot return a slice"),
    ("export-duplicate",
     "export fn f() -> i64 { ret 1 } export fn f() -> i64 { ret 2 }"
     " fn main() !io { print(1) }", "duplicate"),
    ("closure-readonly-capture",
     "fn main() !io { k := 1;"
     " f := fn() -> i64 { k = 2; ret k }; print(f()) }",
     "read-only"),
    ("closure-effect-invariant",
     "fn handler(x:i64) { }"
     " fn each(cb: fn(i64) !io) !io { cb(1) }"
     " fn main() !io { each(handler) }", "invariant"),
    ("closure-extern-ban",
     "extern fn reg(cb: fn(i64) -> i64) -> i64"
     " fn main() !io { print(1) }", "extern fn cannot"),
    ("closure-equality",
     "fn main() !io { f := fn(x:i64) -> i64 { ret x };"
     " print(f == f) }", "no equality"),
    ("closure-self-recursion",
     "fn main() !io { f := fn(x:i64) -> i64 { ret f(x) };"
     " print(f(1)) }", "self-recursive"),
    ("closure-budget-x86",
     "fn f(cb: fn(i64,i64,i64,i64,i64,i64) -> i64) -> i64"
     " { ret cb(1,2,3,4,5,6) } fn main() !io { print(1) }",
     "argument registers"),
    ("quirk-params7-x86",
     "fn f(a:i64,b:i64,c:i64,d:i64,e:i64,f:i64,g:i64) -> i64"
     " { ret a } fn main() !io { print(1) }",
     "argument registers"),
]
for name, src, needle in ERR_CASES:
    path = os.path.join(TMP, name + ".tok")
    open(path, "w").write(src)
    r = run([b_elf, path, "--target", "x86_64", "-o", path + ".s"])
    check(f"err/{name}", r.returncode != 0 and needle in r.stderr,
          f"code={r.returncode} stderr={r.stderr!r}")

# ---- B on the quirk regressions: opt/no-opt agree, both targets
QUIRK_CASES = [
    ("narrow", "fn main() !io { x := u8(200); x += 100;"
     ' print(x); print("\\n") }', "44\n"),
    # explicit conversion wraps by design; bare literal must fit
    ("explicit-wrap-u8", "fn main() !io { print(u8(300));"
     ' print(" "); print(u8(0 - 1)); print(" ");'
     ' print(i32(2147483648)); print("\\n") }',
     "44 255 -2147483648\n"),
    ("negneg-literal-fits", "fn f() -> u8 { ret --1 }"
     ' fn main() !io { print(f()); print(" ");'
     ' print(-9223372036854775808); print("\\n") }',
     "1 -9223372036854775808\n"),
    ("hex-bit-pattern",
     "fn h(x:f64) -> f64 { ret x } fn main() !io {"
     " print(0xffffffffffffffff); print(\" \");"
     " print(0x8000000000000000); print(\" \");"
     " print(-0xffffffffffffffff); print(\" \");"
     " print(i32(0xffffffff)); print(\" \");"
     " print(h(0xffffffffffffffff)); print(\"\\n\") }",
     "-1 -9223372036854775808 1 -1 -1.0\n"),
    # `_` separators in float literals incl. before `.`/`e`:
    # prelude trigger + `.double` emission (no verbatim `_`)
    ("float-underscore-literals",
     "fn h(x:f64) -> f64 { ret x } fn main() !io {"
     " print(1_e5); print(\" \"); print(1_.5); print(\" \");"
     " print(1_000.5); print(\" \"); print(h(1_000));"
     ' print(" "); print(-1_e2); print("\\n") }',
     "100000.0 1.5 1000.5 1000.0 -100.0\n"),
    ("match-f64-int-arm",
     "enum E{A,B} fn f(e:E) -> f64"
     " { ret match e { A => 1.5, B => 2 } }"
     ' fn main() !io { print(f(E.B)); print("\\n") }', "2.0\n"),
    # inlining must not lose a narrow/f64 param or return type
    ("inline-narrow-param", "fn f(x:u8) -> u8 { ret x + 100 }"
     ' fn main() !io { y := f(200); print(y); print("\\n") }',
     "44\n"),
    ("inline-narrow-ret", "fn f() -> u8 { ret 200 }"
     ' fn main() !io { y := f(); y += 100; print(y);'
     ' print("\\n") }', "44\n"),
    ("inline-narrow-i64-ret",
     "fn f(x:u8) -> i64 { ret i64(x + 100) }"
     ' fn main() !io { print(f(200)); print("\\n") }', "44\n"),
    ("inline-f64-param", "fn f(x:f64) -> f64 { ret x }"
     ' fn main() !io { print(f(2)); print("\\n") }', "2.0\n"),
    ("shadow", "fn main() !io { x := 1;"
     ' if true { x := 2; print(x) } print(x); print("\\n") }',
     "21\n"),
    ("div-min", "fn main() !io { x := 0 - 9223372036854775807 - 1;"
     ' y := 0 - 1; print(x / y); print(" "); print(x % y);'
     ' print("\\n") }', "-9223372036854775808 0\n"),
    ("structs",
     "struct Point { x:i64, y:i64 }\n"
     "struct Big { a:i64, b:i64, c:i64 }\n"
     "enum Shape { Circle(i64), Rect(Point), Empty }\n"
     "fn area(s:Shape) -> i64 { ret match s {"
     " Circle(r) => r*r, Rect(p) => p.x*p.y, Empty => 0 } }\n"
     "fn makebig(n:i64) -> Big { ret Big{a:n, b:n+1, c:n+2} }\n"
     "fn main() !io { p := Point{x:3, y:4}; b := makebig(1);"
     " print(area(Shape.Rect(p))); print(\" \");"
     " print(b.a + b.b + b.c); print(\"\\n\") }",
     "12 6\n"),
    ("param-shadow", "x := 5\nfn f(x:i64) -> i64 { ret x }\n"
     'fn main() !io { print(f(9)); print(x); print("\\n") }',
     "95\n"),
    # alloc stores its element type in the call node's na[] (u8=3);
    # the optimiser must not read that as function index 3 and
    # inline is_digit over the alloc (trapped compiling tokdigest)
    # f64 locals in float registers must survive calls (x86
    # caller-saved xmm spill/reload) and recursion, opt/no-opt
    ("float-regalloc",
     "fn clob(x:f64) -> f64 { a := x + 1.5; b := a * 2.25;"
     " c := b - 0.75; d := c / 3.0; e := d + a; f := e * b;"
     " g := f - c; h := g + d; i := h * 1.125; ret i - e + f }\n"
     "fn rec(n:i64, acc:f64) -> f64 { if n == 0 { ret acc }"
     " x := acc * 1.000001 + 0.5; y := rec(n - 1, x);"
     " ret y + acc * 0.25 }\n"
     "fn main() !io { x := 1.5; y := 2.25;"
     " z := x * y + clob(x) - y / x; x += clob(y); x *= 1.5;"
     " x -= z * 0.5; print(x); print(\" \"); print(z);"
     " print(\" \"); print(rec(50, 1.0)); print(\"\\n\") }",
     "121.857666 64.09375 191.628419\n"),
    ("math1",
     "fn main() !io { x := 2.0; print(sqrt(x)); print(\" \");"
     " print(sqrt(2)); print(\" \"); print(round(-1.5));"
     " print(\" \"); print(fmin(-0.0, 0.0)); print(\" \");"
     " print(1.0 / fmax(-0.0, 0.0)); print(\"\\n\") }",
     "1.414214 1.414214 -2.0 -0.0 inf\n"),
    ("closures",
     "struct Button { on_click: fn(i64) !io }\n"
     "fn make_adder(k:i64) -> fn(i64) -> i64 {"
     " ret fn(x:i64) -> i64 { ret x + k } }\n"
     "fn main() !io { state := alloc(i64, 1); state[0] = 100;"
     " btn := Button{on_click: fn(n:i64) !io {"
     "  state[0] += n; print(state[0]); print(\" \") }};"
     " btn.on_click(5); hs := [make_adder(3),"
     "  fn(x:i64) -> i64 { ret x * 10 }];"
     " print(hs[0](10) + hs[1](4)); print(\"\\n\") }",
     "105 53\n"),
    ("nested-slices",
     'names := ["ada", "grace"]\n'
     "struct T { rows:[][]u8 }\n"
     "fn load() -> ![][]u8 { ret ok(names) }\n"
     "fn main() !io { t := T{rows:names};"
     " m := [[1, 2], [3, 4, 5]]; total := 0;"
     " for row in m { for v in row { total += v } }"
     ' print(t.rows[1]); print(" "); print(total); print(" ");'
     " table := alloc([]u8, 2); table[1] = \"yo\";"
     ' print(table[1]); print(" "); r := load();'
     ' print(match r { Ok(v) => v[0], Err(c) => "err" });'
     ' print("\\n") }',
     "grace 15 yo ada\n"),
    ("empty-array-context",
     "struct P { xs:[]i64, name:[]u8 }\n"
     "enum E { Rows([][]u8), None }\n"
     "fn f(xs:[]i64) -> i64 { ret len(xs) }\n"
     "fn g() -> []u8 { ret [] }\n"
     "fn h() -> ![]i64 { ret ok([]) }\n"
     "fn apply(cb:fn([]i64) -> i64) -> i64 { ret cb([]) }\n"
     "fn main() !io { print(f([])); print(\" \");"
     " print(len(g())); print(\" \"); xs := [1, 2]; xs = [];"
     " print(xs == []); print(\" \"); print([] == xs);"
     " print(\" \"); print(\"\" == []); print(\" \");"
     " p := P{xs:[], name:[]};"
     " print(len(p.xs) + len(p.name)); print(\" \");"
     " e := E.Rows([[], \"a\"]);"
     " print(match e { Rows(r) => len(r[0]) + len(r[1]),"
     " None => 9 }); print(\" \");"
     " print(match h() { Ok(v) => len(v), Err(c) => c });"
     " print(\" \"); m := [[], [1, 2], []];"
     " print(len(m[0]) + len(m[1]) + len(m[2]));"
     " print(\" \"); print(f([[], [1]][0])); print(\" \");"
     " print(apply(fn(ys) { ret len(ys) }));"
     ' print("\\n") }',
     "0 0 true true true 0 1 0 2 0 0\n"),
    ("trailing-commas",
     "struct P { x:i64, y:i64, }\n"
     "enum E { A(i64), B, }\n"
     "fn f(a:i64, b:i64,) -> i64 { ret a + b }\n"
     "fn apply(cb:fn(i64,) -> i64,) -> i64 { ret cb(3,) }\n"
     "fn main() !io { xs := [1, 2, 3,]; p := P{x:1, y:2,};"
     " e := E.A(4,); print(f(xs[0], p.y,)); print(\" \");"
     " print(apply(fn(n:i64,) -> i64 { ret n * 2 }));"
     " print(\" \"); print(apply(fn(n,) { ret n + 1 }));"
     " print(\" \"); ys := alloc(i64, 2,); print(len(ys));"
     " print(\" \");"
     ' print(match e { A(v) => v, B => 0, }); print("\\n") }',
     "3 6 4 2 4\n"),
    ("alloc-not-inlined",
     "g := alloc(u8, 16)\n"
     "fn a(c:u8) -> bool { ret c >= 'a' }\n"
     "fn b(c:u8) -> bool { ret c >= 'b' }\n"
     "fn c(c:u8) -> bool { ret c >= 'c' }\n"
     "fn is_digit(c:u8) -> bool { ret c >= '0' && c <= '9' }\n"
     'fn main() !io { print(len(g)); print(" ");'
     ' print(is_digit(\'5\')); print("\\n") }',
     "16 true\n"),
]
for name, src, want in QUIRK_CASES:
    path = os.path.join(TMP, "quirk-" + name + ".tok")
    open(path, "w").write(src)
    for target in ("x86_64", "riscv64"):
        for opt in (True, False):
            asm = path + f".{target}.{opt}.s"; elf = asm + ".elf"
            cmd = [b_elf, path, "--target", target, "-o", asm]
            if not opt: cmd.append("--no-opt")
            r = run(cmd); ok = r.returncode == 0; out = ""
            if ok:
                if target == "x86_64":
                    assemble_x86(asm, elf); rr = run([elf])
                else:
                    assemble_riscv(asm, elf)
                    rr = run([RISKY, "--system", elf], timeout=60)
                out, ok = rr.stdout, rr.returncode == 0
            check(f"quirk/{name}/{target}/{'opt' if opt else 'noopt'}",
                  ok and out == want, f"got {out!r} want {want!r}")

# ---- the compiler itself, built for RISC-V by B, runs in risky.
# Bare metal has no filesystem/argv: defined behaviour is usage
# on stderr (the UART) and exit 2.
rv_asm = os.path.join(TMP, "tokc-riscv.s")
r = run([b_elf, tokc_tok, "--target", "riscv64", "-o", rv_asm])
check("B-compiles-tokc.tok-for-riscv", r.returncode == 0, r.stderr)
rv_elf = rv_asm + ".elf"
assemble_riscv(rv_asm, rv_elf)
r = run([RISKY, "--system", rv_elf], timeout=60)
check("tokc-riscv-runs-in-risky-usage-exit2",
      r.returncode == 2 and "usage: tokc" in r.stdout,
      f"code={r.returncode} out={r.stdout!r}")

# ---- B compiles an extern fn program (x86-64, link libc) and
# generates RISC-V assembly for it (bare metal: no libc to link,
# so assembly shape is what is checked there)
ext_src = os.path.join(TMP, "extern.tok")
open(ext_src, "w").write(
    "extern fn abs(x:i32) -> i32\n"
    "extern fn printf(fmt:i64, x:i64) -> i32 !io\n"
    "fn main() !io { fmt := \"abs=%ld\\n\\0\"\n"
    "  printf(addr(fmt), i64(abs(-42))) }\n")
for opt in (True, False):
    asm = os.path.join(TMP, f"extern-{opt}.s")
    elf = asm + ".elf"
    cmd = [b_elf, ext_src, "--target", "x86_64", "-o", asm]
    if not opt: cmd.append("--no-opt")
    r = run(cmd)
    ok = r.returncode == 0
    out = ""
    if ok:
        run(["clang", "-c", asm, "-o", asm + ".o"])
        rr = run(["clang", asm + ".o", "-o", elf])
        ok = rr.returncode == 0
        if ok:
            rr = run([elf])
            out, ok = rr.stdout, rr.returncode == 0
    check(f"extern/x86_64/{'opt' if opt else 'noopt'}",
          ok and out == "abs=42\n", f"got {out!r}")
rv_ext = os.path.join(TMP, "extern-rv.s")
r = run([b_elf, ext_src, "--target", "riscv64", "-o", rv_ext])
check("extern/riscv64-asm",
      r.returncode == 0 and "call abs" in open(rv_ext).read()
      and ".globl _start" in open(rv_ext).read(),
      r.stderr)
bad_ext = os.path.join(TMP, "extern-bad.tok")
open(bad_ext, "w").write(
    "extern fn f() -> []u8 fn main() !io { print(len(f())) }")
r = run([b_elf, bad_ext, "--target", "x86_64", "-o", bad_ext + ".s"])
check("err/extern-slice-ret",
      r.returncode != 0 and "cannot return a slice" in r.stderr,
      f"code={r.returncode} stderr={r.stderr!r}")


# ---- B compiles an export fn library (--lib): C host links and
# runs it (x86-64 native); RISC-V/Windows/macOS assembly shape
lib_src = os.path.join(TMP, "lib.tok")
open(lib_src, "w").write(
    "counter := 41\n"
    "export fn bump() -> i64 { counter += 1; ret counter }\n"
    "export fn addf(a:f64, b:i64) -> f64 { ret a + f64(b) }\n"
    "export fn sum_bytes(xs:[]u8) -> i64 {\n"
    "  s := 0; for x in xs { s += i64(x) } ret s }\n")
host_c = os.path.join(TMP, "lib-host.c")
open(host_c, "w").write(
    "#include <stdio.h>\n"
    "long tok_init(void); long bump(void);"
    " double addf(double, long);\n"
    "long sum_bytes(const unsigned char*, long);\n"
    "int main(void) { printf(\"%ld %ld \", bump(), bump());\n"
    "  tok_init(); tok_init();\n"
    "  printf(\"%ld %.1f %ld\\n\", bump(), addf(1.5, 40),\n"
    "         sum_bytes((const unsigned char*)\"abc\", 3));\n"
    "  return 0; }\n")
for opt in (True, False):
    asm = os.path.join(TMP, f"lib-{opt}.s")
    cmd = [b_elf, lib_src, "--target", "x86_64", "--lib", "-o", asm]
    if not opt: cmd.append("--no-opt")
    r = run(cmd)
    ok = r.returncode == 0
    out = ""
    if ok:
        text = open(asm).read()
        ok = (".globl tok_init" in text and ".globl bump" in text
              and "\n_start:" not in text and "\nmain:" not in text)
    if ok:
        run(["clang", "-c", asm, "-o", asm + ".o"])
        rr = run(["clang", host_c, asm + ".o", "-o", asm + ".elf"])
        ok = rr.returncode == 0
        if ok:
            rr = run([asm + ".elf"])
            out, ok = rr.stdout, rr.returncode == 0
    check(f"lib-c-host/x86_64/{'opt' if opt else 'noopt'}",
          ok and out == "42 43 44 41.5 294\n", f"got {out!r}")
for target, sym in (("riscv64", "bump"), ("x86_64-windows", "bump"),
                    ("x86_64-macos", "_bump")):
    asm = os.path.join(TMP, f"lib-{target}.s")
    r = run([b_elf, lib_src, "--target", target, "--lib", "-o", asm])
    text = open(asm).read() if r.returncode == 0 else ""
    check(f"lib-asm/{target}",
          r.returncode == 0 and f".globl {sym}" in text
          and "tok_init" in text and "\n_start:" not in text
          and "\ntok_entry:" not in text and "\n_main:" not in text,
          r.stderr)

# ---- B -o naming mirrors tokc.py (base name, .s/.wasm
# appended) and unwritable output is a clean error
dasho_src = os.path.join(TMP, "dash-o.tok")
open(dasho_src, "w").write('fn main() !io { print(42) }\n')
for name, args, want in (
        ("base", ["-o", os.path.join(TMP, "b-base")], "b-base.s"),
        ("dot-elf", ["-o", os.path.join(TMP, "b-elf.elf")],
         "b-elf.s"),
        ("wasm-base", ["--target", "wasm", "-o",
                       os.path.join(TMP, "b-wasm")], "b-wasm.wasm"),
        ("default", [], "dash-o.s")):
    r = run([b_elf, dasho_src] + args)
    check("dash-o/" + name,
          r.returncode == 0 and os.path.exists(
              os.path.join(TMP, want)),
          f"code={r.returncode} stderr={r.stderr!r}")
r = run([b_elf, dasho_src, "-o",
         os.path.join(TMP, "no-dir-xyz", "out")])
check("cannot-write/asm",
      r.returncode == 1 and "cannot write" in r.stderr
      and r.stderr.rstrip().endswith("out.s"),
      f"code={r.returncode} stderr={r.stderr!r}")

# ---- CLI parity (rounds O+P): --help/-h, specific usage
# errors on stderr exit 2, filename in diagnostics, both
# compilers. Assembly-only B rejects --exe/--link by name;
# B cannot tell a missing file from an empty one (readfile:
# empty is failure), so its message says both.
py_tokc = [sys.executable, os.path.join(ROOT, "tokc.py")]
for name, args, code, stream, want in (
        ("help", ["--help"], 0, "stdout", "usage: tokc"),
        ("h", ["-h"], 0, "stdout", "usage: tokc"),
        ("unknown", ["--bogus"], 2, "stderr",
         "tokc: unknown option --bogus"),
        ("target-missing", ["--target"], 2, "stderr",
         "tokc: --target needs a value"),
        ("target-bad", ["--target", "bogus", dasho_src], 2,
         "stderr", "tokc: unknown target bogus"),
        ("o-missing", [dasho_src, "-o"], 2, "stderr",
         "tokc: -o needs a value"),
        ("arena-bad", [dasho_src, "--arena-mib", "64x"], 2,
         "stderr", "tokc: --arena-mib needs an integer 1..4096"),
        ("no-input", [], 2, "stderr", "tokc: no input file"),
        ("extra-input", [dasho_src, dasho_src], 2, "stderr",
         "tokc: expected one input file, got 2"),
        # rounds Q+R: --target "" is unknown (tokc.tok used to
        # silently default to riscv64); "" input is no input
        ("target-empty", [dasho_src, "--target", ""], 2,
         "stderr", "tokc: unknown target"),
        ("empty-input", [""], 2, "stderr",
         "tokc: no input file")):
    for who, cmd0 in (("py", py_tokc), ("B", [b_elf])):
        if who == "py" and name in ("help", "h"):
            want_who = "tokc — compiler for Tok"
        else:
            want_who = want
        r = run(cmd0 + args)
        got = r.stdout if stream == "stdout" else r.stderr
        other = r.stderr if stream == "stdout" else r.stdout
        check(f"cli/{name}/{who}",
              r.returncode == code and want_who in got
              and want_who not in other,
              f"code={r.returncode} out={r.stdout!r} "
              f"err={r.stderr!r}")
for flag in ("--exe", "--elf", "--link"):
    r = run([b_elf, dasho_src, flag])
    check(f"cli/assembly-only/{flag}",
          r.returncode == 2
          and f"tokc: {flag} is not supported" in r.stderr,
          f"code={r.returncode} err={r.stderr!r}")
empty_src = os.path.join(TMP, "empty.tok")
open(empty_src, "w").write("")
r = run([b_elf, empty_src, "-o", os.path.join(TMP, "empty-out")])
check("cli/empty/B",
      r.returncode == 1
      and "cannot read" in r.stderr
      and "(missing or empty)" in r.stderr,
      f"code={r.returncode} err={r.stderr!r}")
r = run(py_tokc + [empty_src, "-o", os.path.join(TMP, "empty-py")])
check("cli/empty/py",
      r.returncode == 1 and "no main function" in r.stderr
      and "empty.tok:" in r.stderr,
      f"code={r.returncode} err={r.stderr!r}")
diag_src = os.path.join(TMP, "diag.tok")
open(diag_src, "w").write("fn main() !io { print(nope) }")
for who, cmd0 in (("py", py_tokc), ("B", [b_elf])):
    r = run(cmd0 + [diag_src, "--target", "x86_64", "-o",
                    os.path.join(TMP, "diag-out")])
    check(f"cli/diag-filename/{who}",
          r.returncode == 1
          and f"tokc: {diag_src}: line 1: unknown variable nope"
          in r.stderr,
          f"code={r.returncode} err={r.stderr!r}")

# ---- use diagnostics (round Q): bad use line carries the
# expanded line number, cycle names the chain, missing use
# file carries the input filename — both compilers
use_dir = os.path.join(TMP, "use-diag")
os.makedirs(use_dir, exist_ok=True)
open(os.path.join(use_dir, "baduse.tok"), "w").write(
    '// c\n\nuse x.tok\nfn main() !io { print(1) }\n')
open(os.path.join(use_dir, "a.tok"), "w").write(
    'use "b.tok"\nfn a() -> i64 { ret 1 }\n')
open(os.path.join(use_dir, "b.tok"), "w").write(
    'use "a.tok"\nfn b() -> i64 { ret 2 }\n')
open(os.path.join(use_dir, "cyc.tok"), "w").write(
    'use "a.tok"\nfn main() !io { print(a()) }\n')
open(os.path.join(use_dir, "miss.tok"), "w").write(
    'use "nope.tok"\nfn main() !io { print(1) }\n')
for name, src_name, want in (
        ("bad-use-line", "baduse.tok", "line 3:"),
        ("use-cycle", "cyc.tok",
         "use cycle: " + os.path.join(use_dir, "a.tok")
         + " -> " + os.path.join(use_dir, "b.tok")
         + " -> " + os.path.join(use_dir, "a.tok")),
        ("use-missing", "miss.tok", "use: cannot read")):
    src = os.path.join(use_dir, src_name)
    for who, cmd0 in (("py", py_tokc), ("B", [b_elf])):
        r = run(cmd0 + [src, "--target", "x86_64", "-o",
                        os.path.join(TMP, "use-diag-out")])
        check(f"use-diag/{name}/{who}",
              r.returncode == 1
              and f"tokc: {src}: " in r.stderr
              and want in r.stderr,
              f"code={r.returncode} err={r.stderr!r}")

# ---- semantics parity (rounds S+T probes: 250 programs
# opt + 204 no-opt + 15 --lib host cases, both compilers,
# x86-64 run + wasm byte parity — no divergence found;
# slice ordering and struct/enum/result equality still
# rejected in both, pending Erin's decision). Pin the
# judgment cases: evaluation order, loop/match/closure
# capture semantics, big-aggregate ABI, name clashes.
ST_RUN = [
    ("arg-order", "g := 0\n"
     "fn f(a:i64, b:i64) -> i64 { ret a * 10 + b }\n"
     "fn h(x:i64) -> i64 { g = g * 10 + x; ret x }\n"
     "fn main() !io { print(f(h(1), h(2))); print(\" \");"
     " print(g); print(\"\\n\") }", "12 12\n"),
    ("struct-lit-field-order", "g := 0\n"
     "struct P { x:i64, y:i64 }\n"
     "fn h(v:i64) -> i64 { g = g * 10 + v; ret v }\n"
     "fn main() !io { p := P{y:h(2), x:h(1)};"
     " print(p.x * 10 + p.y); print(\" \"); print(g);"
     " print(\"\\n\") }", "12 21\n"),
    ("range-loopvar-mutate",
     "fn main() !io { s := 0; for i in 0..10 { s += i;"
     " i += 3 }; print(s); print(\"\\n\") }", "12\n"),
    ("slice-loop-snapshot",
     "fn main() !io { xs := [1, 2, 3]; s := 0;"
     " for x in xs { xs = [9, 9, 9, 9]; s += x };"
     " print(s); print(\"\\n\") }", "6\n"),
    ("match-stmt-break", "enum E { A, B }\n"
     "fn main() !io { s := 0\n"
     "  for i in 0..5 { match E.A {"
     " A => { if i == 2 { break }\n s += 1 }"
     " B => { s += 10 } } }\n"
     "  print(s); print(\"\\n\") }", "2\n"),
    ("closure-loop-capture",
     "fn main() !io { fs := alloc(fn() -> i64, 3);"
     " for i in 0..3 { fs[i] = fn() -> i64 { ret i } };"
     " print(fs[0]()); print(fs[1]()); print(fs[2]());"
     " print(\"\\n\") }", "012\n"),
    ("big-struct-arg-ret",
     "struct P { a:i64, b:i64, c:i64 }\n"
     "fn f(p:P) -> P { p.c = p.a + p.b; ret p }\n"
     "fn main() !io { q := f(P{a:1, b:2, c:0});"
     " print(q.c); print(\"\\n\") }", "3\n"),
    ("result-slice-payload",
     "fn f() -> ![]u8 { ret ok(\"hi\") }\n"
     "fn main() !io { print(match f() {"
     " Ok(s) => s, Err(e) => \"x\" }); print(\"\\n\") }",
     "hi\n"),
    ("global-order", "a := 1\nb := a + 1\n"
     "fn main() !io { print(b); print(\"\\n\") }", "2\n"),
]
for name, src, want in ST_RUN:
    src_path = os.path.join(TMP, f"st-{name}.tok")
    open(src_path, "w").write(src)
    for who, cmd0 in (("py", py_tokc), ("B", [b_elf])):
        for opt in (True, False):
            asm = os.path.join(TMP, f"st-{name}-{who}-{opt}.s")
            cmd = cmd0 + [src_path, "--target", "x86_64",
                          "-o", asm]
            if not opt: cmd.append("--no-opt")
            r = run(cmd)
            out = ""
            if r.returncode == 0:
                assemble_x86(asm, asm + ".elf")
                rr = run([asm + ".elf"])
                out = rr.stdout
            check(f"st/{name}/{who}/{'opt' if opt else 'noopt'}",
                  r.returncode == 0 and out == want,
                  f"code={r.returncode} got {out!r} "
                  f"err={r.stderr!r}")
ST_REJECT = [
    ("break-in-closure",
     "fn main() !io { for i in 0..3 {"
     " f := fn() -> i64 { break; ret 1 }; print(f()) } }"),
    ("match-wildcard-first", "enum E { A, B }\n"
     "fn main() !io { print(match E.A { _ => 9, A => 1 }) }"),
    ("global-forward", "b := a + 1\na := 1\n"
     "fn main() !io { print(b) }"),
    ("builtin-shadow-global", "len := 5\n"
     "fn main() !io { print(len) }"),
    ("closure-capture-assign",
     "fn main() !io { x := 1;"
     " f := fn() -> i64 { x = 2; ret x }; print(f()) }"),
    ("struct-dup-field-lit", "struct P { x:i64, y:i64 }\n"
     "fn main() !io { p := P{x:1, x:2, y:3}; print(p.x) }"),
    ("underscore-redecl",
     "fn main() !io { _ := 1; _ := 2; print(_) }"),
]
for name, src in ST_REJECT:
    src_path = os.path.join(TMP, f"st-rej-{name}.tok")
    open(src_path, "w").write(src)
    for who, cmd0 in (("py", py_tokc), ("B", [b_elf])):
        r = run(cmd0 + [src_path, "--target", "x86_64",
                        "-o", os.path.join(TMP, "st-rej-out")])
        check(f"st-reject/{name}/{who}", r.returncode == 1,
              f"code={r.returncode} err={r.stderr!r}")


# ---- promises phases 1-4 (--prove parity, both compilers):
# clauses/invariants parsed + shape-validated always, proved
# only with --prove, zero runtime cost (asm identical modulo
# source comments). Same verdicts and counterexample wording.
LEDGER_MAIN = open(os.path.join(ROOT, "proof/examples/ledger.tok")).read() + \
    '\nfn main() !io { print(supply_after(100, 50, 30)) print("\\n") }\n'
PROVE_CASES = [
    ("ledger", LEDGER_MAIN, ["--prove"], 0, ""),
    ("mint-cex",
     "fn mint(bal:i64, amt:i64) -> i64\n"
     "  promise amt >= 0 && bal >= 0 && bal <= 1000 && amt <= 1000\n"
     "  ensures ret == bal\n{ ret bal + amt }\n"
     "fn main() !io { print(mint(1, 2)) }\n",
     ["--prove"], 1,
     "promise not proved for fn mint: counterexample bal=0, amt=1, ret=1"),
    ("overflow-unbounded",
     "fn inc(x:i64) -> i64\n  ensures ret == x + 1\n{ ret x + 1 }\n"
     "fn main() !io { print(inc(1)) }\n",
     ["--prove"], 1, "no small counterexample"),
    ("overflow-bounded",
     "fn inc(x:i64) -> i64\n  promise x < 9223372036854775807\n"
     "  ensures ret == x + 1 && ret > x\n{ ret x + 1 }\n"
     "fn main() !io { print(inc(1)) }\n",
     ["--prove"], 0, ""),
    ("absish",
     "fn absish(x:i64) -> i64\n"
     "  promise x >= -1000000 && x <= 1000000\n"
     "  ensures ret >= 0 && (ret == x || ret == 0 - x)\n"
     "{ if x < 0 { ret 0 - x } else { ret x } }\n"
     "fn main() !io { print(absish(0 - 3)) }\n",
     ["--prove"], 0, ""),
    ("nonlinear-prove",
     "fn sq(x:i64) -> i64\n  ensures ret >= 0\n{ ret x * x }\n"
     "fn main() !io { print(sq(3)) }\n",
     ["--prove"], 1, "no small counterexample"),
    ("nonlinear-noprove",
     "fn sq(x:i64) -> i64\n  ensures ret >= 0\n{ ret x * x }\n"
     "fn main() !io { print(sq(3)) }\n",
     [], 0, ""),
    ("promise-no-ensures",
     "fn f(x:i64) -> i64\n  promise x > 0\n{ ret x }\n"
     "fn main() !io { print(f(1)) }\n",
     [], 1, "promise without ensures"),
    ("ret-in-promise",
     "fn f(x:i64) -> i64\n  promise ret > 0\n  ensures ret == x\n"
     "{ ret x }\nfn main() !io { print(f(1)) }\n",
     [], 1, "unknown variable ret"),
    ("dup-clause",
     "fn f(x:i64) -> i64\n  promise x > 0\n  promise x > 1\n"
     "  ensures ret == x\n{ ret x }\n"
     "fn main() !io { print(f(1)) }\n",
     ["--prove"], 1, "duplicate promise clause"),
    ("extern-clause",
     "extern fn f(x:i64) -> i64\n  ensures ret == x\n"
     "fn main() !io { print(f(1)) }\n",
     ["--prove"], 1, "extern fn cannot carry"),
    ("loop-unsupported",
     "fn f(x:i64) -> i64\n  promise x >= 0 && x <= 10\n"
     "  ensures ret >= 0\n"
     "{ s := 0\n  for i in 0..x { s += i }\n  ret s }\n"
     "fn main() !io { print(f(3)) }\n",
     ["--prove"], 1, "loop without invariant in proved fn"),
    ("io-clause",
     "fn f(x:i64) -> i64 !io\n  ensures ret == x\n{ ret x }\n"
     "fn main() !io { print(f(1)) }\n",
     [], 1, "!io fns cannot carry promises"),
]
PROVE_CASES += [
    ("struct-transfer",
     "struct Ledger { supply:i64, a:i64, b:i64,"
     " invariant supply == a + b && a >= 0 && b >= 0 }\n"
     "fn transfer(p:Ledger, amt:i64) -> Ledger\n"
     "  promise amt >= 0 && amt <= p.a\n"
     "  ensures ret.supply == p.supply && ret.a == p.a - amt &&"
     " ret.b == p.b + amt\n"
     "{ q := p; q.a -= amt; q.b += amt; ret q }\n"
     "fn main() !io { print(1) }\n",
     ["--prove"], 0, ""),
    ("struct-mint",
     "struct Ledger { supply:i64, a:i64, b:i64,"
     " invariant supply == a + b && a >= 0 && b >= 0 }\n"
     "fn transfer(p:Ledger, amt:i64) -> Ledger\n"
     "  promise amt >= 0 && amt <= p.a\n"
     "  ensures ret.supply == p.supply\n"
     "{ q := p; q.a -= amt; q.b += amt + 1; ret q }\n"
     "fn main() !io { print(1) }\n",
     ["--prove"], 1, "promise not proved for fn transfer"),
    ("invariant-return-noclause-mint",
     "struct Ledger { supply:i64, a:i64, b:i64,"
     " invariant supply == a + b }\n"
     "fn skim(p:Ledger) -> Ledger { q := p; q.a += 1; ret q }\n"
     "fn main() !io { print(1) }\n",
     ["--prove"], 1, "promise not proved for fn skim"),
    ("sum-total",
     "fn total(xs:[]i64) -> i64\n"
     "  promise each(xs) >= 0 && sum(xs) <= 1000000\n"
     "  ensures ret == sum(xs) && ret >= 0\n"
     "{ acc := 0\n"
     "  for x in xs invariant acc == seen && acc >= 0"
     " { acc += x }\n"
     "  ret acc }\n"
     "fn main() !io { print(total([1, 2, 3])) }\n",
     ["--prove"], 0, ""),
    ("sum-unbounded-each",
     "fn total(xs:[]i64) -> i64\n"
     "  promise sum(xs) <= 1000000\n"
     "  ensures ret == sum(xs) && ret >= 0\n"
     "{ acc := 0\n"
     "  for x in xs invariant acc == seen && acc >= 0"
     " { acc += x }\n"
     "  ret acc }\n"
     "fn main() !io { print(total([1, 2, 3])) }\n",
     ["--prove"], 1, "loop invariant preservation not proved"),
    ("bank-each-ensures",
     "struct Bank { supply:i64, balances:[]i64,"
     " invariant supply == sum(balances) && each(balances) >= 0 }\n"
     "fn touch(p:Bank) -> Bank\n"
     "  ensures ret.supply == p.supply && each(ret.balances) >= 0\n"
     "{ ret p }\n"
     "fn main() !io { print(1) }\n",
     ["--prove"], 0, ""),
    ("forrange-acc",
     "fn count(n:i64) -> i64\n"
     "  promise n >= 0 && n <= 1000\n  ensures ret == n\n"
     "{ acc := 0\n"
     "  for i in 0..n invariant acc == i { acc += 1 }\n"
     "  ret acc }\n"
     "fn main() !io { print(count(5)) }\n",
     ["--prove"], 0, ""),
    ("forrange-false-invariant",
     "fn count(n:i64) -> i64\n"
     "  promise n >= 0 && n <= 1000\n  ensures ret == n\n"
     "{ acc := 0\n"
     "  for i in 0..n invariant acc == i + 1 { acc += 1 }\n"
     "  ret acc }\n"
     "fn main() !io { print(count(5)) }\n",
     ["--prove"], 1, "loop invariant initiation not proved"),
    ("forcond-acc",
     "fn count(n:i64) -> i64\n"
     "  promise n >= 0 && n <= 1000\n  ensures ret == n\n"
     "{ acc := 0\n"
     "  for acc < n invariant acc <= n { acc += 1 }\n"
     "  ret acc }\n"
     "fn main() !io { print(count(5)) }\n",
     ["--prove"], 0, ""),
    ("sum-ordinary",
     "fn f(xs:[]i64) -> i64 { ret sum(xs) }\n"
     "fn main() !io { print(f([1])) }\n",
     [], 1, "sum is promise-only"),
    ("ordinary-invariant",
     "fn main() !io { acc := 0\n"
     "  for i in 0..5 invariant acc == i { acc += 1 }\n"
     "  print(acc) }\n",
     [], 0, ""),
    ("invariant-bad-var",
     "fn main() !io { for i in 0..3 invariant zz == i"
     " { print(i) } }\n",
     [], 1, "unknown variable zz"),
    ("struct-invariant-bad-field",
     "struct P { x:f64, invariant x >= 0 }\n"
     "fn main() !io { print(1) }\n",
     [], 1, "invariant needs i64/[]i64 fields"),
    ("element-mutation",
     "fn f(xs:[]i64) -> i64\n  promise len(xs) >= 1 &&"
     " each(xs) >= 0 && each(xs) <= 1000\n"
     "  ensures ret >= 1\n{ xs[0] += 1; ret xs[0] }\n"
     "fn main() !io { print(f([1])) }\n",
     ["--prove"], 0, ""),
    ("element-mutation-bounds",
     "fn f(xs:[]i64, i:i64) -> i64\n  promise i >= 0\n"
     "  ensures ret >= 0\n{ xs[i] = 1; ret 0 }\n"
     "fn main() !io { print(f([1], 0)) }\n",
     ["--prove"], 1, "index bounds not proved"),
    ("call-inc2",
     "fn inc(x:i64) -> i64\n  promise x >= 0 && x < 1000\n"
     "  ensures ret == x + 1\n{ ret x + 1 }\n"
     "fn inc2(x:i64) -> i64\n  promise x >= 0 && x < 998\n"
     "  ensures ret == x + 2\n{ y := inc(x); ret inc(y) }\n"
     "fn main() !io { print(inc2(1)) }\n",
     ["--prove"], 0, ""),
    ("call-promise-fail",
     "fn inc(x:i64) -> i64\n  promise x >= 0 && x < 1000\n"
     "  ensures ret == x + 1\n{ ret x + 1 }\n"
     "fn inc2(x:i64) -> i64\n  promise x >= 0 && x < 1000\n"
     "  ensures ret == x + 2\n{ y := inc(x); ret inc(y) }\n"
     "fn main() !io { print(inc2(1)) }\n",
     ["--prove"], 1,
     "promise of inc not proved at call site"),
    ("call-unproved",
     "fn g(x:i64) -> i64 { ret x + 1 }\n"
     "fn f(x:i64) -> i64\n  promise x >= 0 && x < 1000\n"
     "  ensures ret == x + 1\n{ y := g(x); ret y }\n"
     "fn main() !io { print(f(1)) }\n",
     ["--prove"], 1, "call to unproved fn g"),
    ("division-half",
     "fn half(a:i64) -> i64\n  promise a >= 0 && a <= 1000\n"
     "  ensures ret >= 0 && ret * 2 <= a && a - ret * 2 <= 1\n"
     "{ ret a / 2 }\nfn main() !io { print(half(7)) }\n",
     ["--prove"], 0, ""),
    ("division-by-zero",
     "fn f(a:i64, b:i64) -> i64\n"
     "  promise a >= 0 && a <= 1000\n  ensures ret >= 0\n"
     "{ ret a / b }\nfn main() !io { print(f(1, 1)) }\n",
     ["--prove"], 1,
     "division by zero not proved impossible"),
    ("modulo-sign",
     "fn m(a:i64) -> i64\n  promise a <= 0 && a >= -1000\n"
     "  ensures ret <= 0 && ret >= -2\n{ ret a % 3 }\n"
     "fn main() !io { print(m(0 - 7)) }\n",
     ["--prove"], 0, ""),
    ("result-try",
     "fn sdiv(a:i64, b:i64) -> !i64\n"
     "  promise b >= 0 && a >= 0 && a <= 1000\n"
     "  ensures (ok(ret) && ret >= 0) ||"
     " (!ok(ret) && err(ret) == 1)\n"
     "{ if b == 0 { ret err(1) } ret ok(a / b) }\n"
     "fn use(a:i64, b:i64) -> !i64\n"
     "  promise b >= 0 && a >= 0 && a <= 1000\n"
     "  ensures (ok(ret) && ret >= 0) ||"
     " (!ok(ret) && err(ret) == 1)\n"
     "{ x := sdiv(a, b)?; ret ok(x) }\n"
     "fn main() !io { print(1) }\n",
     ["--prove"], 0, ""),
    ("result-match",
     "fn sdiv(a:i64, b:i64) -> !i64\n"
     "  promise b >= 0 && a >= 0 && a <= 1000\n"
     "  ensures (ok(ret) && ret >= 0) ||"
     " (!ok(ret) && err(ret) == 1)\n"
     "{ if b == 0 { ret err(1) } ret ok(a / b) }\n"
     "fn use(a:i64, b:i64) -> i64\n"
     "  promise b >= 0 && a >= 0 && a <= 1000\n"
     "  ensures ret >= 0\n"
     "{ x := match sdiv(a, b) { Ok(v) => v, Err(e) => e };"
     " ret x }\n"
     "fn main() !io { print(1) }\n",
     ["--prove"], 0, ""),
    ("call-recursion",
     "fn down(n:i64) -> i64\n  promise n >= 0 && n <= 1000\n"
     "  ensures ret >= 0\n"
     "{ if n == 0 { ret 0 } m := down(n - 1); ret m }\n"
     "fn main() !io { print(down(3)) }\n",
     ["--prove"], 0, ""),
    ("bound-mutation",
     "fn f(n:i64) -> i64\n  promise n >= 0 && n <= 10\n"
     "  ensures ret >= 0\n"
     "{ acc := 0\n"
     "  for i in 0..n invariant acc >= 0 { n += 1; acc += 1 }\n"
     "  ret acc }\n"
     "fn main() !io { print(f(3)) }\n",
     ["--prove"], 1, "loop bound variable"),
]


PROVE_CASES += [
    # phase 4: termination, jumps, nested calls, nonlinear,
    # clause division/index, div facts, counterexamples
    ("decreases-recursion",
     "fn down(n:i64) -> i64\n  promise n >= 0 && n <= 1000\n"
     "  ensures ret >= 0\n  decreases n\n"
     "{ if n == 0 { ret 0 } ret down(n - 1) }\n"
     "fn main() !io { print(down(3)) }\n",
     ["--prove"], 0, ""),
    ("decreases-nondec",
     "fn down(n:i64) -> i64\n  promise n >= 0 && n <= 1000\n"
     "  ensures ret >= 0\n  decreases n\n"
     "{ if n == 0 { ret 0 } ret down(n) }\n"
     "fn main() !io { print(down(3)) }\n",
     ["--prove"], 1,
     "decreases measure not proved to decrease at recursive "
     "call to down"),
    ("decreases-negative",
     "fn down(n:i64) -> i64\n  promise n >= -5 && n <= 1000\n"
     "  ensures ret >= 0\n  decreases n\n"
     "{ if n == 0 { ret 0 } ret down(n - 1) }\n"
     "fn main() !io { print(down(3)) }\n",
     ["--prove"], 1, "decreases measure not proved nonnegative"),
    ("decreases-mutual-missing",
     "fn g(n:i64) -> i64\n  promise n >= 0 && n <= 1000\n"
     "  ensures ret >= 0\n  decreases n\n{ ret f(n - 1) }\n"
     "fn f(n:i64) -> i64\n  promise n >= -1 && n <= 1000\n"
     "  ensures ret >= 0\n"
     "{ if n <= 0 { ret 0 } ret g(n) }\n"
     "fn main() !io { print(g(3)) }\n",
     ["--prove"], 1,
     "termination not proved: recursive call to f has no "
     "decreases clause"),
    ("decreases-no-ensures",
     "fn f(n:i64) -> i64\n  decreases n\n{ ret n }\n"
     "fn main() !io { print(f(3)) }\n",
     [], 1, "decreases without ensures"),
    ("loop-decreases",
     "fn count(n:i64) -> i64\n  promise n >= 0 && n <= 1000\n"
     "  ensures ret == 0\n"
     "{ x := n\n  for x > 0 invariant x >= 0 decreases x"
     " { x -= 1 }\n  ret x }\n"
     "fn main() !io { print(count(3)) }\n",
     ["--prove"], 0, ""),
    ("loop-decreases-bad",
     "fn count(n:i64) -> i64\n  promise n >= 0 && n <= 1000\n"
     "  ensures ret >= 0\n"
     "{ x := n\n  for x > 0 invariant x >= 0 decreases x"
     " { x += 1 }\n  ret x }\n"
     "fn main() !io { print(count(3)) }\n",
     ["--prove"], 1, "decreases measure not proved to decrease"),
    ("loop-decreases-forrange",
     "fn f(n:i64) -> i64\n  promise n >= 0 && n <= 100\n"
     "  ensures ret >= 0\n"
     "{ acc := 0\n  for i in 0..n invariant acc >= 0"
     " decreases n - i { acc += 1 }\n  ret acc }\n"
     "fn main() !io { print(f(3)) }\n",
     ["--prove"], 1, "decreases is only for for-cond loops"),
    ("break-continue-loop",
     "fn f(n:i64) -> i64\n  promise n >= 0 && n <= 100\n"
     "  ensures ret >= 0 && ret <= n\n"
     "{ acc := 0\n  for i in 0..n invariant acc >= 0 &&"
     " acc <= i {\n    if i == 3 { continue }\n"
     "    if i == 50 { break }\n    acc += 1 }\n  ret acc }\n"
     "fn main() !io { print(f(3)) }\n",
     ["--prove"], 0, ""),
    ("ret-in-loop",
     "fn f(n:i64) -> i64\n  promise n >= 0 && n <= 1000\n"
     "  ensures ret >= 0 && ret <= n\n"
     "{ x := 0\n  for x < n invariant x >= 0 && x <= n {\n"
     "    if x == 2 { ret x }\n    x += 1 }\n  ret x }\n"
     "fn main() !io { print(f(3)) }\n",
     ["--prove"], 0, ""),
    ("nested-call",
     "fn inc(x:i64) -> i64\n  promise x >= 0 && x < 1000\n"
     "  ensures ret == x + 1\n{ ret x + 1 }\n"
     "fn f(x:i64) -> i64\n  promise x >= 0 && x < 100\n"
     "  ensures ret == 2 * x + 3\n{ ret inc(x) + inc(x + 1) }\n"
     "fn main() !io { print(f(3)) }\n",
     ["--prove"], 0, ""),
    ("nested-call-disjunctive",
     "fn g(x:i64) -> i64\n  promise x >= 0 && x <= 100\n"
     "  ensures ret == x || ret == x + 1\n{ ret x }\n"
     "fn f(x:i64) -> i64\n  promise x >= 0 && x <= 100\n"
     "  ensures ret >= 0\n{ ret g(x) + 1 }\n"
     "fn main() !io { print(f(3)) }\n",
     ["--prove"], 1, "has disjunctive ensures; bind it first"),
    ("nonlinear-square-bounded",
     "fn sq(x:i64) -> i64\n  promise x >= -100 && x <= 100\n"
     "  ensures ret >= 0 && ret <= 10000\n{ ret x * x }\n"
     "fn main() !io { print(sq(3)) }\n",
     ["--prove"], 0, ""),
    ("nonlinear-unbounded",
     "fn f(x:i64, y:i64) -> i64\n  ensures ret >= 0\n"
     "{ ret x * y }\nfn main() !io { print(f(3, 4)) }\n",
     ["--prove"], 1,
     "nonlinear term rejected: sign/bounds of both factors "
     "not provable"),
    ("clause-division",
     "fn f(a:i64, b:i64) -> i64\n"
     "  promise b != 0 && b >= -10 && b <= 10 && a >= -100 &&"
     " a <= 100 && a / b >= 0\n  ensures ret >= 0\n"
     "{ ret a / b }\nfn main() !io { print(f(3, 2)) }\n",
     ["--prove"], 0, ""),
    ("clause-index",
     "fn f(xs:[]i64) -> i64\n"
     "  promise len(xs) >= 1 && xs[0] >= 0 && xs[0] <= 100\n"
     "  ensures ret >= 0 && ret <= 100\n{ ret xs[0] }\n"
     "fn main() !io { print(f([1])) }\n",
     ["--prove"], 0, ""),
    ("div-facts-neg-neg",
     "fn f(a:i64, b:i64) -> i64\n  promise a == -7 && b == -2\n"
     "  ensures ret <= 0 && ret >= -1\n{ ret a % b }\n"
     "fn main() !io { print(f(3, 2)) }\n",
     ["--prove"], 0, ""),
    ("div-facts-neg-neg-false",
     "fn f(a:i64, b:i64) -> i64\n  promise a == -7 && b == -2\n"
     "  ensures ret > 0\n{ ret a % b }\n"
     "fn main() !io { print(f(3, 2)) }\n",
     ["--prove"], 1, "counterexample a=-7, b=-2, ret=-1"),
    ("cex-division",
     "fn f(a:i64) -> i64\n  promise a >= 0 && a <= 100\n"
     "  ensures ret > 0\n{ ret a / 2 }\n"
     "fn main() !io { print(f(3)) }\n",
     ["--prove"], 1, "counterexample a=0, ret=0"),
    ("cex-mutation",
     "fn f(a:i64) -> i64\n  promise a >= 0 && a <= 100\n"
     "  ensures ret == 2\n"
     "{ xs := [1, 2]\n  xs[0] = a\n  ret xs[0] + 1 }\n"
     "fn main() !io { print(f(3)) }\n",
     ["--prove"], 1, "counterexample a=0, ret=1"),
    ("array-literal-mutation",
     "fn f(a:i64) -> i64\n  promise a >= 0 && a <= 100\n"
     "  ensures ret == a + 2\n"
     "{ xs := [1, 2]\n  xs[0] = a\n  ret xs[0] + 2 }\n"
     "fn main() !io { print(f(3)) }\n",
     ["--prove"], 0, ""),
]

for name, src, flags, code, needle in PROVE_CASES:
    path = os.path.join(TMP, f"prove-{name}.tok")
    open(path, "w").write(src)
    for who, cmd0 in (("py", py_tokc), ("B", [b_elf])):
        r = run(cmd0 + [path, "--target", "x86_64"] + flags +
                ["-o", path + f".{who}"])
        check(f"prove/{name}/{who}",
              r.returncode == code and needle in r.stderr,
              f"code={r.returncode} err={r.stderr!r}")
# zero runtime cost: clauses + --prove asm == clauses-removed asm
# (modulo source-comment lines), per compiler; proved ledger runs
import re as _re
plain = "\n".join(
    l for l in LEDGER_MAIN.splitlines()
    if not _re.match(r"\s*(promise|ensures)\b", l)) + "\n"
plain_path = os.path.join(TMP, "prove-plain.tok")
open(plain_path, "w").write(plain)
led_path = os.path.join(TMP, "prove-ledger.tok")
def _nocomment(path):
    return [l for l in open(path).read().splitlines()
            if not l.strip().startswith("#")]
for who, cmd0 in (("py", py_tokc), ("B", [b_elf])):
    r1 = run(cmd0 + [led_path, "--target", "x86_64", "--prove",
                     "-o", os.path.join(TMP, f"prove-zc-{who}")])
    r2 = run(cmd0 + [plain_path, "--target", "x86_64",
                     "-o", os.path.join(TMP, f"prove-zp-{who}")])
    check(f"prove/zero-cost/{who}",
          r1.returncode == 0 and r2.returncode == 0 and
          _nocomment(os.path.join(TMP, f"prove-zc-{who}.s")) ==
          _nocomment(os.path.join(TMP, f"prove-zp-{who}.s")),
          f"codes={r1.returncode}/{r2.returncode}")
assemble_x86(os.path.join(TMP, "prove-zc-B.s"),
             os.path.join(TMP, "prove-zc-B.elf"))
r = run([os.path.join(TMP, "prove-zc-B.elf")])
check("prove/ledger-runs-150", r.stdout == "150\n",
      f"out={r.stdout!r} err={r.stderr!r}")
# phase 2 zero runtime cost: struct + loop invariants, per compiler
P2_PROVED = (
    "struct Ledger { supply:i64, a:i64, b:i64,\n"
    "  invariant supply == a + b && a >= 0 && b >= 0\n}\n"
    "fn transfer(p:Ledger, amt:i64) -> Ledger\n"
    "  promise amt >= 0 && amt <= p.a\n"
    "  ensures ret.supply == p.supply\n"
    "{ q := p; q.a -= amt; q.b += amt; ret q }\n"
    "fn count(n:i64) -> i64\n"
    "  promise n >= 0 && n <= 1000\n  ensures ret == n\n"
    "{ acc := 0\n"
    "  for i in 0..n invariant acc == i { acc += 1 }\n"
    "  ret acc }\n"
    "fn main() !io { print(count(5)) }\n")
P2_PLAIN = (
    "struct Ledger { supply:i64, a:i64, b:i64 }\n"
    "fn transfer(p:Ledger, amt:i64) -> Ledger\n"
    "{ q := p; q.a -= amt; q.b += amt; ret q }\n"
    "fn count(n:i64) -> i64\n"
    "{ acc := 0\n  for i in 0..n { acc += 1 }\n  ret acc }\n"
    "fn main() !io { print(count(5)) }\n")
p2_path = os.path.join(TMP, "prove-p2.tok")
open(p2_path, "w").write(P2_PROVED)
p2_plain_path = os.path.join(TMP, "prove-p2-plain.tok")
open(p2_plain_path, "w").write(P2_PLAIN)
for who, cmd0 in (("py", py_tokc), ("B", [b_elf])):
    r1 = run(cmd0 + [p2_path, "--target", "x86_64", "--prove",
                     "-o", os.path.join(TMP, f"prove-p2-zc-{who}")])
    r2 = run(cmd0 + [p2_plain_path, "--target", "x86_64",
                     "-o", os.path.join(TMP, f"prove-p2-zp-{who}")])
    check(f"prove/phase2-zero-cost/{who}",
          r1.returncode == 0 and r2.returncode == 0 and
          _nocomment(os.path.join(TMP, f"prove-p2-zc-{who}.s")) ==
          _nocomment(os.path.join(TMP, f"prove-p2-zp-{who}.s")),
          f"codes={r1.returncode}/{r2.returncode} "
          f"err={r1.stderr!r}")

# ---- size comparison (the token-budget proof)
def stats(path):
    text = open(path).read()
    return len(text.splitlines()), len(text.split()), len(text)
print("tokc.tok lines/words/chars:", stats(tokc_tok))
print("tokc.py  lines/words/chars:",
      stats(os.path.join(ROOT, "tokc.py")))

print(f"{passed} passed, {failed} failed")
for f in failures: print("FAIL", f)
sys.exit(1 if failed else 0)
