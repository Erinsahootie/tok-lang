#!/usr/bin/env python3
"""Tok test suite: compile+run on BOTH targets (risky RISC-V and
native x86-64), optimised and --no-opt, plus compile-error and
runtime-trap cases. Run: python3 tests/run_tests.py"""
import os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import tokc

RISKY = os.path.expanduser(
    "~/workspace/infektedpc/risky-riscv-emulator/target/release/rv64-emu")
TMP = tempfile.mkdtemp(prefix="tok-tests-")
passed = failed = 0
failures = []

def check(name, cond, detail=""):
    global passed, failed
    if cond: passed += 1
    else:
        failed += 1; failures.append(f"{name}: {detail}")

def run_prog(src, target, opt):
    asm = tokc.compile_source(src, target, opt=opt)
    base = os.path.join(TMP, f"t{abs(hash((src,target,opt)))%99999}")
    open(base + ".s", "w").write(asm)
    tokc.build_elf(base + ".s", base + ".elf", target)
    cmd = ([RISKY, "--system", base + ".elf"] if target == "riscv64"
           else [base + ".elf"])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return r.stdout, r.returncode

# (name, source, expected stdout, expected exit)
RUN_CASES = [
 ("hello", 'fn main() !io { print("hi\\n") }', "hi\n", 0),
 ("arith", 'fn main() !io { print(2+3*4); print(" "); print(17%5);'
           ' print(" "); print(-7/2); print("\\n") }', "14 2 -3\n", 0),
 ("wrap", 'fn main() !io { x := 9223372036854775807; x += 1;'
          ' print(x); print("\\n") }', "-9223372036854775808\n", 0),
 ("u8wrap", "fn main() !io { b := 'a'; b += 200; print(b);"
            ' print("\\n") }', "41\n", 0),  # (97+200) mod 256
 ("convert", 'fn main() !io { x:i64 = 300; print(u8(x));'
             ' print("\\n") }'.replace("x:i64 =","x :="), "44\n", 0),
 ("fib", "fn fib(n:i64) -> i64 { if n<2 { ret n }"
         " ret fib(n-1)+fib(n-2) }"
         'fn main() !io { print(fib(15)); print("\\n") }', "610\n", 0),
 ("tailcall", "fn count(n:i64, acc:i64) -> i64 {"
              " if n==0 { ret acc } ret count(n-1, acc+n) }"
              'fn main() !io { print(count(100000,0)); print("\\n") }',
  "5000050000\n", 0),
 ("slice", "fn main() !io { xs := [5,3,8]; s := 0;"
           " for x in xs { s += x } print(s); print(\" \");"
           " print(len(xs)); print(\"\\n\") }", "16 3\n", 0),
 ("index-store", "fn main() !io { xs := alloc(i64,3); xs[0]=7;"
                 " xs[1]=8; xs[1] += 1; print(xs[0]+xs[1]);"
                 " print(\"\\n\") }", "16\n", 0),
 ("string", 'fn main() !io { s := "tok"; print(s); print(len(s));'
            ' print("\\n") }', "tok3\n", 0),
 ("bool", 'fn main() !io { print(1<2 && 3>=3); print(" ");'
          ' print(false || true); print("\\n") }', "true true\n", 0),
 ("shortcircuit", "fn boom() -> bool { ret 1/0 == 0 }"
                  'fn main() !io { print(false && boom()); print("\\n") }',
  "false\n", 0),
 ("while", "fn main() !io { i := 0; s := 0; for i<5 { s+=i; i+=1 }"
           ' print(s); print("\\n") }', "10\n", 0),
 ("break-cont", "fn main() !io { s := 0; for i in 0..20 {"
                " if i%2==0 { continue } if i>9 { break } s+=i }"
                ' print(s); print("\\n") }', "25\n", 0),
 ("exitcode", "fn main() -> i64 { ret 7 }", "", 7),
 ("nested-loop", "fn main() !io { s:=0; for a in [1,2] {"
                 " for b in [10,20] { s += a*b } }"
                 ' print(s); print("\\n") }', "90\n", 0),
 ("strength", "fn main() !io { x := 21; print(x*8); print(\" \");"
              " b := 'd'; print(b/4); print(\" \"); print(b%16);"
              " print(\"\\n\") }", "168 25 4\n", 0),
 ("bounds-trap", "fn main() !io { xs := [1,2]; print(xs[5]) }",
  "trap: index out of bounds\n", 1),
 ("neg-index-trap", "fn main() !io { xs := [1,2]; i := 0-1;"
                    " print(xs[i]) }", "trap: index out of bounds\n", 1),
 ("div0-trap", "fn main() !io { x := 0; print(1/x) }",
  "trap: division by zero\n", 1),
 ("globals", "count := 40\nname := \"tok\"\n"
             "fn bump() -> i64 { count += 1; ret count }"
             'fn main() !io { print(name); print(bump()+bump());'
             ' print("\\n") }', "tok83\n", 0),
 ("exit", 'fn main() !io { print("x\\n"); exit(3); print("never") }',
  "x\n", 3),
 ("op-strings", 'fn main() !io { print("-"); print("+");'
          ' print("if"); print("\\n") }', "-+if\n", 0),
 ("inline-call-arg", "fn sym(c:u8) -> i64 { ret 100 + i64(c) }"
          'fn main() !io { print(sym(65)); print("\\n") }', "165\n", 0),
 ("many-locals", "fn f(a:i64) -> i64 { x := [a, a+1]; y := a*2;"
          " z := a*3; w := a*4; v := a*5; ret x[0]+x[1]+y+z+w+v }"
          'fn main() !io { print(f(10)); print("\\n") }', "161\n", 0),
 ("sub", 'fn main() !io { s := "hello world"; print(sub(s,6,11));'
          ' print(" "); xs := [10,20,30,40]; ys := sub(xs,1,3);'
          ' print(ys[0]+ys[1]); print("\\n") }', "world 50\n", 0),
 ("eprint", 'fn main() !io { eprint("err\\n"); print("out\\n") }',
  "out\n", 0),
]

# (name, source, substring expected in the compile error)
ERR_CASES = [
 ("implicit-conv", "fn f(x:u8) -> i64 { ret x }"
                   "fn main() !io { print(f(1)) }", "no implicit conversion"),
 ("type-mismatch", 'fn main() !io { x := 1; x = "s" }',
  "no implicit conversion"),
 ("bool-cond", "fn main() !io { if 1 { print(1) } }", "must be bool"),
 ("io-effect", 'fn f() { print("x") } fn main() !io { f() }',
  "needs !io"),
 ("io-caller", 'fn f() !io { print("x") } fn g() { f() }'
               "fn main() !io { g() }", "must declare !io"),
 ("unknown-var", "fn main() !io { print(nope) }", "unknown variable"),
 ("literal-range", "fn f(x:u8) -> u8 { ret x }"
                   "fn main() !io { print(f(300)) }", "does not fit"),
 ("missing-ret", "fn f() -> i64 { x := 1 } fn main() !io { print(f()) }",
  "without ret"),
 ("arg-count", "fn f(a:i64) -> i64 { ret a }"
               "fn main() !io { print(f(1,2)) }", "takes 1 arguments"),
 ("index-non-slice", "fn main() !io { x := 3; print(x[0]) }",
  "not a slice"),
 ("dup-global", "x := 1\nx := 2\nfn main() !io { print(x) }",
  "duplicate global"),
 ("host-io", 'fn f() -> []u8 { ret readfile("x") }'
             "fn main() !io { print(len(f())) }", "needs !io"),
 ("nested-slice", "fn f(xs:[][]u8) -> i64 { ret len(xs) }"
                   "fn main() !io { print(1) }", "nested slices"),
 ("reserved", "fn __x() -> i64 { ret 1 } fn main() !io { print(__x()) }",
  "reserved"),
]

for name, src, want_out, want_code in RUN_CASES:
    for target in ("riscv64", "x86_64"):
        for opt in ((True,) if name == "tailcall" else (True, False)):
            # tailcall at depth 100000 only survives with TCO (opt);
            # unoptimised it correctly exhausts the fixed stack
            want = want_out
            if name == "eprint" and target == "riscv64":
                want = "err\nout\n"  # bare metal: stderr is the UART
            try:
                out, code = run_prog(src, target, opt)
                check(f"{name}/{target}/{'opt' if opt else 'noopt'}",
                      out == want and code == want_code,
                      f"got out={out!r} code={code}, want {want!r}/{want_code}")
            except Exception as ex:
                check(f"{name}/{target}/{'opt' if opt else 'noopt'}",
                      False, str(ex)[:200])

for name, src, needle in ERR_CASES:
    try:
        tokc.compile_source(src, "riscv64")
        check(f"err/{name}", False, "compiled but should not")
    except tokc.Err as ex:
        check(f"err/{name}", needle in str(ex), f"error was: {ex}")

print(f"{passed} passed, {failed} failed")
for f in failures: print("FAIL", f)
sys.exit(1 if failed else 0)
