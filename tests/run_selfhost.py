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
    ("nested-slice", "fn f(xs:[][]u8) -> i64 { ret len(xs) }"
                     "fn main() !io { print(1) }", "nested slices"),
    ("quirk-nested-array", "fn main() !io { xs := [[1,2],[3]];"
     " print(len(xs)) }", "nested slices"),
    ("quirk-neg-literal-u8", "fn f() -> u8 { ret -1 }"
     " fn main() !io { print(f()) }", "does not fit"),
    ("quirk-literal-binop-u8", "fn main() !io { x := u8(10);"
     " print(x + 300) }", "does not fit"),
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
