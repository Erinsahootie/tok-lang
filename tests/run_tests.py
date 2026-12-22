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
 # bare `ret` in void main must exit 0 (Claude corpus find
 # 2026-12-20: the void zeroing sat before the return label, so
 # bare ret skipped it and a stale register became the exit
 # code). R4 leaves a nonzero value in the return register.
 ("ret-void-main-r1", 'fn main() !io { print("ok\\n"); ret }',
  "ok\n", 0),
 ("ret-void-main-r2",
  'fn main() !io { x := 3; if x > 2 { print("early\\n"); ret }'
  ' print("late\\n") }', "early\n", 0),
 ("ret-void-main-r3",
  'fn main() !io { for i in 0..10 {'
  ' if i == 4 { print(i); print("\\n"); ret } }'
  ' print("none\\n") }', "4\n", 0),
 ("ret-void-main-r4",
  "fn f() -> i64 { ret 42 }"
  ' fn main() !io { x := f(); print("ok\\n"); ret }',
  "ok\n", 0),
 ("nested-loop", "fn main() !io { s:=0; for a in [1,2] {"
                 " for b in [10,20] { s += a*b } }"
                 ' print(s); print("\\n") }', "90\n", 0),
 ("strength", "fn main() !io { x := 21; print(x*8); print(\" \");"
              " b := 'd'; print(b/4); print(\" \"); print(b%16);"
              " print(\"\\n\") }", "168 25 4\n", 0),
 ("bounds-trap", "fn main() !io { xs := [1,2]; print(xs[5]) }",
  "trap: index out of bounds\n", 1),
 # BCE invalidation (Gemini corpus batch 3, 149/150/160/161,
 # 2026-12-20): the `for i in 0..len(xs)` bounds-check proof is
 # taken at loop entry, so assigning/shadowing i or xs in the
 # body must keep the check — opt used to read out of bounds
 # where --no-opt trapped. A global slice gets no proof (a
 # call can reassign it); element mutation stays proven.
 ("bce-mutated-loop-var",
  "fn main() !io { xs := [10,20,30]; s := 0;"
  " for i in 0..len(xs) { i += 5; s += xs[i] } print(s) }",
  "trap: index out of bounds\n", 1),
 ("bce-reassigned-slice",
  "fn main() !io { xs := [10,20,30,40]; s := 0;"
  " for i in 0..len(xs) { if i == 2 { xs = [99] }"
  " s += xs[i] } print(s) }",
  "trap: index out of bounds\n", 1),
 ("bce-shadowed-i",
  "fn main() !io { xs := [5,10,15]; s := 0;"
  " for i in 0..len(xs) { if true { i := 99; s += xs[i] } }"
  " print(s) }",
  "trap: index out of bounds\n", 1),
 ("bce-shadowed-slice",
  "fn main() !io { xs := [5,10,15]; s := 0;"
  " for i in 0..len(xs) { if true { xs := [1]; s += xs[i] } }"
  " print(s) }",
  "trap: index out of bounds\n", 1),
 ("bce-global-slice",
  "xs := [10,20,30]\nfn shrink() { xs = [99] }\n"
  "fn main() !io { s := 0;"
  " for i in 0..len(xs) { shrink(); s += xs[i] } print(s) }",
  "trap: index out of bounds\n", 1),
 ("bce-element-mutation-safe",
  "fn main() !io { xs := [10,20,30]; s := 0;"
  " for i in 0..len(xs) { xs[i] += 1; s += xs[i] }"
  ' print(s); print("\\n") }', "63\n", 0),
 # <=8B aggregate by value (Gemini corpus batch 4, 212,
 # 2026-12-20): a <=16B aggregate travels in two registers and
 # the callee spills both words into its param slot, but the
 # slot was sized to the type (8B) — the second-word spill
 # overwrote the slot above it (saved s0 on riscv), zeroing
 # caller locals addressed through it. Slots are 16B minimum
 # now and the absent second word is zeroed, not read.
 ("agg8-param-no-alias",
  "struct Cell { v:i64 }\n"
  "fn mutate_copy(c:Cell) -> i64 { c.v = 999; ret c.v }\n"
  "fn main() !io { a := Cell{v:1}; b := a; b.v = 2;"
  " xs := [Cell{v:3}]; for item in xs { item.v = 888 }"
  " t := mutate_copy(a); if t != 999 { print(\"bad\") }"
  ' print(a.v); print(","); print(b.v); print(",");'
  " print(xs[0].v) }", "1,2,3", 0),
 ("agg4-param-no-alias",
  "struct Cell { v:i32 }\n"
  "fn f(c:Cell) -> i64 { ret i64(c.v) }\n"
  "fn main() !io { a := Cell{v:1}; b := Cell{v:2};"
  ' t := f(a); print(a.v); print(","); print(b.v);'
  ' print(","); print(t) }', "1,2,1", 0),
 ("agg8-return-caller-locals",
  "struct Cell { v:i64 }\n"
  "fn make() -> Cell { ret Cell{v:5} }\n"
  "fn take(c:Cell) -> Cell { c.v += 1; ret c }\n"
  "fn main() !io { a := Cell{v:1}; b := take(make());"
  ' print(a.v); print(","); print(b.v) }', "1,6", 0),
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
 # arena mark/reset: 100k x 4 KiB allocs = 400 MiB of bump
 # allocation; without reset this traps arena-exhausted (the
 # native IDE redraw leak). With reset, mark returns to start.
 ("arena-reset-loop",
  "fn main() !io { m := arena_mark(); s := 0;"
  " for i in 0..100000 { xs := alloc(u8, 4096); xs[0] = 65;"
  " s += i64(xs[0]); arena_reset(m) }"
  ' print(s); print(" "); print(arena_mark() - m);'
  ' print("\\n") }', "6500000 0\n", 0),
 ("arena-bad-mark", "fn main() !io { arena_reset(999999999) }",
  "trap: bad arena mark\n", 1),
 ("arena-neg-mark", "fn main() !io { arena_reset(0 - 1) }",
  "trap: bad arena mark\n", 1),
 # --- quirk regressions (2026-12-13): opt/no-opt must agree
 ("quirk-narrow-u8", "fn main() !io { x := u8(200); x += 100;"
  ' print(x); print("\\n") }', "44\n", 0),
 ("quirk-narrow-i32", "fn main() !io { x := i32(2000000000);"
  ' x += 1000000000; print(x); print("\\n") }', "-1294967296\n", 0),
 ("quirk-narrow-ret", "fn f() -> u8 { ret u8(200) }"
  ' fn main() !io { x := f(); x += 100; print(x); print("\\n") }',
  "44\n", 0),
 ("quirk-narrow-arg", "fn f(x:u8) -> u8 { ret x + 100 }"
  ' fn main() !io { print(f(u8(200))); print("\\n") }', "44\n", 0),
 ("quirk-narrow-slice", "fn main() !io { xs := [u8(200), u8(1)];"
  ' xs[0] += 100; print(xs[0]); print("\\n") }', "44\n", 0),
 ("quirk-narrow-global", "g := u8(200)\n"
  'fn main() !io { g += 100; print(g); print("\\n") }', "44\n", 0),
 ("quirk-narrow-bin", "fn main() !io { x := u8(200) + u8(100);"
  ' x += 1; print(x); print("\\n") }', "45\n", 0),
 ("quirk-shadow-if", "fn main() !io { x := 1;"
  ' if true { x := 2; print(x) } print(x); print("\\n") }',
  "21\n", 0),
 ("quirk-shadow-else", "fn main() !io { x := 1;"
  ' if false { x := 2 } else { x := 3; print(x) }'
  ' print(x); print("\\n") }', "31\n", 0),
 ("quirk-inline-capture", "g := 5\nfn helper() -> i64 { ret g + 1 }\n"
  'fn main() !io { g := 100; print(helper()); print("\\n") }',
  "6\n", 0),
 ("quirk-param-shadows-global", "x := 5\n"
  "fn f(x:i64) -> i64 { ret x }\n"
  'fn main() !io { print(f(9)); print(x); print("\\n") }',
  "95\n", 0),
 ("quirk-div-min", "fn main() !io { x := 0 - 9223372036854775807 - 1;"
  ' y := 0 - 1; print(x / y); print(" "); print(x % y);'
  ' print("\\n") }', "-9223372036854775808 0\n", 0),
 ("quirk-params7-riscv-ok", "fn f(a:i64,b:i64,c:i64,d:i64,e:i64,"
  "f:i64,g:i64) -> i64 { ret a+b+c+d+e+f+g }"
  ' fn main() !io { print(f(1,2,3,4,5,6,7)); print("\\n") }',
  "28\n", 0),
 ("struct-basic", """
struct Point { x:i64, y:i64 }
struct Big { a:i64, b:i64, c:i64 }
enum Shape { Circle(i64), Rect(Point), Empty }
fn sum(p:Point) -> i64 { ret p.x + p.y }
fn make(n:i64) -> Point { ret Point{x:n, y:n+1} }
fn bigsum(b:Big) -> i64 { ret b.a + b.b + b.c }
fn makebig(n:i64) -> Big { ret Big{a:n, b:n+1, c:n+2} }
fn area(s:Shape) -> i64 {
  ret match s { Circle(r) => r*r, Rect(p) => p.x*p.y, Empty => 0 }
}
fn main() !io {
  p := Point{x:3, y:4}; q := p; q.x = 10
  print(sum(p)); print(" "); print(sum(q)); print(" ")
  print(make(5).y); print(" ")
  print(bigsum(makebig(1))); print(" ")
  print(area(Shape.Circle(3))); print(" ")
  print(area(Shape.Rect(p))); print(" ")
  print(area(Shape.Empty)); print("\\n")
}
""", "7 14 6 6 9 12 0\n", 0),
 ("struct-nested-slice", """
struct Inner { v:i64, tag:u8 }
struct Outer { inner:Inner, name:[]u8, n:i32 }
enum Opt { Some(Outer), None }
fn main() !io {
  xs := alloc(Outer, 2)
  xs[0] = Outer{inner:Inner{v:1, tag:u8(7)}, name:"ada", n:i32(3)}
  xs[1] = Outer{inner:Inner{v:2, tag:u8(8)}, name:"grace", n:i32(4)}
  for o in xs { print(o.name); print(o.inner.v); print(" ") }
  xs[1].inner.v += 40
  print(xs[1].inner.v); print(" ")
  ys := sub(xs, 1, 2)
  print(len(ys)); print(ys[0].n); print(" ")
  match Opt.Some(xs[0]) {
    Some(v) => { print(v.name) }
    None => { print("none") }
  }
  print("\\n")
}
""", "ada1 grace2 42 14 ada\n", 0),
 ("struct-match-block-shadow", """
enum E { A(i64), B }
fn main() !io {
  match E.A(5) { A(r) => { r := r + 1; print(r) } B => { print(0) } }
  print("\\n")
}
""", "6\n", 0),
 ("errors-ok-err-match", """
fn div(a:i64, b:i64) -> !i64 {
  if b == 0 { ret err(1) }
  ret ok(a / b)
}
fn main() !io {
  print(match div(20, 2) { Ok(v) => v, Err(e) => 0 - e })
  print(" ")
  print(match div(1, 0) { Ok(v) => v, Err(e) => e })
  print("\\n")
}
""", "10 1\n", 0),
 ("errors-propagate", """
fn div(a:i64, b:i64) -> !i64 {
  if b == 0 { ret err(7) }
  ret ok(a / b)
}
fn calc(b:i64) -> !i64 {
  x := div(20, 2)?
  y := div(x, b)?
  ret ok(y + 100)
}
fn main() !io {
  print(match calc(5) { Ok(v) => v, Err(e) => 0 - e })
  print(" ")
  print(match calc(0) { Ok(v) => v, Err(e) => e })
  print("\\n")
}
""", "102 7\n", 0),
 ("errors-slice-payload", """
fn f(n:i64) -> ![]u8 {
  if n == 0 { ret err(3) }
  ret ok("tok")
}
fn main() !io {
  print(match f(1) { Ok(s) => len(s), Err(e) => e })
  print(" ")
  print(match f(0) { Ok(s) => len(s), Err(e) => e })
  print("\\n")
}
""", "3 3\n", 0),
 ("floats", """
fn area(r:f64) -> f64 { ret 3.141592653589793 * r * r }
fn main() !io {
  print(1.5 + 2.25); print(" ")
  print(area(2)); print(" ")
  print(0.1 + 0.2); print(" ")
  print(10.0 / 3.0); print(" ")
  print(i64(9.99)); print(" ")
  print(f64(7) / 2); print(" ")
  print(1.0 / 0.0); print(" ")
  print(0.0 / 0.0); print(" ")
  print(-0.0); print(" ")
  print(1.5e20); print(" ")
  print(2.5e-7); print("\\n")
}
""", "3.75 12.566371 0.3 3.333333 9 3.5 inf nan -0.0 1.5e20 2.5e-7\n", 0),
 ("math1", """
fn main() !io {
  x := 2.0
  print(sqrt(x)); print(" ")
  print(sqrt(16.0)); print(" ")
  print(fabs(-3.5)); print(" ")
  print(floor(-1.5)); print(" ")
  print(ceil(-1.5)); print(" ")
  print(round(2.5)); print(" ")
  print(round(3.5)); print(" ")
  print(round(-2.5)); print(" ")
  print(trunc(-1.9)); print(" ")
  print(fmin(1.0, 2.0)); print(" ")
  print(fmax(1.0, 2.0)); print(" ")
  print(sqrt(2)); print("\\n")
}
""", "1.414214 4.0 3.5 -2.0 -1.0 2.0 4.0 -2.0 -1.0 1.0 2.0 1.414214\n", 0),
 ("math1-edges", """
fn show(x:f64) !io { print(x); print(" ") }
fn main() !io {
  nan := 0.0 / 0.0
  inf := 1.0 / 0.0
  xs := alloc(f64, 6)
  xs[0] = -0.5; xs[1] = -1.5; xs[2] = 2.5
  xs[3] = 2251799813685248.5; xs[4] = 1e300; xs[5] = -0.0
  for i in 0..6 {
    x := xs[i]
    show(floor(x)); show(ceil(x)); show(round(x)); show(trunc(x))
    show(1.0 / ceil(x)); show(1.0 / round(x)); print("\\n")
  }
  show(sqrt(-1.0)); show(1.0 / sqrt(-0.0)); show(floor(nan))
  show(ceil(inf)); show(round(0.0 - inf)); show(fmin(nan, 1.0))
  show(fmin(1.0, nan)); show(fmax(nan, 1.0))
  show(1.0 / fmin(-0.0, 0.0)); show(1.0 / fmax(-0.0, 0.0))
  show(fabs(-0.0)); print("\\n")
  a := 3.0; b := 4.0
  show(sqrt(a * a + b * b))
  show(fabs(a - b) + fmin(a, b) * fmax(a, b)); print("\\n")
}
""", "-1.0 -0.0 -0.0 -0.0 -inf -inf \n"
     "-2.0 -1.0 -2.0 -1.0 -1.0 -0.5 \n"
     "2.0 3.0 2.0 2.0 0.333333 0.5 \n"
     "2.2518e15 2.2518e15 2.2518e15 2.2518e15 4.440892e-16 4.440892e-16 \n"
     "1.0e300 1.0e300 1.0e300 1.0e300 10.0e-301 10.0e-301 \n"
     "-0.0 -0.0 -0.0 -0.0 -inf -inf \n"
     "nan -inf nan inf -inf nan nan nan -inf inf 0.0 \n"
     "5.0 13.0 \n", 0),
 ("math-shadow", """
fn sqrt(x:f64) -> f64 { ret x + 100.0 }
fn main() !io { print(sqrt(1.0)); print("\\n") }
""", "101.0\n", 0),
 ("floats-compare-slice", """
fn main() !io {
  xs := [1.5, 2.5, 3.0]
  s := 0.0
  for x in xs { s += x }
  print(s); print(" ")
  print(1.5 < 2.5); print(" ")
  print(2.5 <= 2.5); print(" ")
  print(3.5 > 2.5); print(" ")
  print(3.5 >= 3.5); print(" ")
  n := 0.0 / 0.0
  print(n == n); print(" ")
  print(n != n); print("\\n")
}
""", "7.0 true true true true false true\n", 0),
 ("float-regalloc", """
fn clobber(x:f64) -> f64 {
  a := x + 1.5
  b := a * 2.25
  c := b - 0.75
  d := c / 3.0
  e := d + a
  f := e * b
  g := f - c
  h := g + d
  i := h * 1.125
  j := i - e
  ret j + f
}
fn rec(n:i64, acc:f64) -> f64 {
  if n == 0 { ret acc }
  x := acc * 1.000001 + 0.5
  y := rec(n - 1, x)
  ret y + acc * 0.25
}
enum E { V(f64), W }
fn main() !io {
  x := 1.5
  y := 2.25
  z := x * y + clobber(x) - y / x
  x += clobber(y)
  x *= 1.5
  x -= z * 0.5
  print(x); print(" ")
  print(z); print(" ")
  print(rec(50, 1.0)); print(" ")
  xs := [1.0, 2.0, 3.5, 4.25]
  s := 0.0
  for v in xs { s += v * v }
  for i in 0..len(xs) { s += xs[i] }
  print(s); print(" ")
  e := E.V(6.5)
  print(match e { V(v) => v * 2.0, W => 0.0 }); print(" ")
  a1 := 1.0; a2 := 2.0; a3 := 3.0; a4 := 4.0; a5 := 5.0
  a6 := 6.0; a7 := 7.0; a8 := 8.0; a9 := 9.0; a10 := 10.0
  a9 += a1 * a2
  a10 *= a3 + a4
  print(a1+a2+a3+a4+a5+a6+a7+a8+a9+a10); print(" ")
  print(-a1 * -a2 + -(a1 - a2)); print("\\n")
}
""", "121.857666 64.09375 191.628419 46.0625 13.0 117.0 3.0\n", 0),
 ("struct-addr-layout", """
struct Ev { kind:i32, pad:i32, x:i64 }
fn main() !io {
  e := Ev{kind:i32(2), pad:i32(0), x:42}
  print(addr(e) != 0); print(" ")
  print(addr(e.x) - addr(e)); print("\\n")
}
""", "true 8\n", 0),

 ("bitwise", "fn main() !io { x := 0x1234; print(x & 0xff);"
             " print(\" \"); print(x | 0x0f00); print(\" \");"
             " print(x ^ 0xffff); print(\" \"); print(~0);"
             " print(\" \"); print(~x & 0xff); print(\"\\n\") }",
  "52 7988 60875 -1 203\n", 0),
 ("bitwise-precedence",
  "fn main() !io { print(1 | 2 & 3 ^ 4 << 1); print(\" \");"
  " print(6 & 3 == 2); print(\" \"); print(1 << 2 + 1);"
  " print(\" \"); print(8 >> 1 + 1); print(\" \");"
  " print(true && 1 & 1 == 1); print(\"\\n\") }",
  "11 true 8 2 true\n", 0),
 ("shift-mask-arith",
  "fn main() !io { print(1 << 64); print(\" \");"
  " print(1 << 65); print(\" \"); print(-256 >> 4);"
  " print(\" \"); print(-1 >> 63); print(\" \");"
  " n := 0 - 1; print(8 >> n); print(\" \");"
  " print(1 << n); print(\"\\n\") }",
  "1 2 -16 -1 0 -9223372036854775808\n", 0),
 ("bitwise-compound",
  "struct P { x:i64 } fn main() !io { y := 5; y <<= 3; y |= 2;"
  " y &= 0x3c; y ^= 0xff; y >>= 2; print(y); print(\" \");"
  " xs := [16, 32]; xs[0] >>= 2; xs[1] |= 1; print(xs[0] + xs[1]);"
  " print(\" \"); p := P{x: 240}; p.x &= 0x0f; p.x <<= 4;"
  " print(p.x); print(\"\\n\") }",
  "53 37 0\n", 0),
 ("divmod-compound",
  "struct P { x:i64 } fn main() !io { n := 100; n /= 7; print(n);"
  " print(\" \"); n %= 5; print(n); print(\" \");"
  " xs := [50, 60]; xs[0] /= 5; xs[1] %= 7;"
  " print(xs[0]); print(\" \"); print(xs[1]); print(\" \");"
  " p := P{x: 84}; p.x /= 4; print(p.x); print(\" \");"
  " f := 9.0; f /= 2.0; print(f); print(\" \");"
  " u := u8(100); u /= 3; print(u); print(\"\\n\") }",
  "14 4 10 4 21 4.5 33\n", 0),
 ("bitwise-swar-pack",
  "fn pack(r:i64, g:i64, b:i64, a:i64) -> i64 {"
  " ret (r << 24) | (g << 16) | (b << 8) | a }"
  " fn main() !io { px := pack(0x12, 0x34, 0x56, 0x78);"
  " print(px); print(\" \"); print((px >> 16) & 0xff);"
  " print(\"\\n\") }",
  "305419896 52\n", 0),
 ("bitwise-vec-map",
  "fn main() !io { a := alloc(i64, 7); b := alloc(i64, 7);"
  " for i in 0..len(a) { a[i] = i * 37 }"
  " for i in 0..len(b) { b[i] = a[i] & 0x0f }"
  " for i in 0..len(a) { a[i] ^= 0xff }"
  " s := 0; for i in 0..len(b) { s += b[i] + a[i] }"
  " print(s); print(\"\\n\") }",
  "1065\n", 0),

 # ---- closures / fn values (fat pointer code+env, hidden __env)
 ("closure-capture",
  "fn main() !io { k := 10; f := fn(x:i64) -> i64 { ret x + k };"
  ' print(f(5)); print("\\n") }', "15\n", 0),
 ("closure-capture-by-value",
  "fn main() !io { k := 10; f := fn(x:i64) -> i64 { ret x + k };"
  " k = 99; print(f(5)); print(\"\\n\") }", "15\n", 0),
 ("closure-noncapturing",
  "fn main() !io { f := fn(x:i64) -> i64 { ret x * 3 };"
  ' print(f(4)); print("\\n") }', "12\n", 0),
 ("closure-top-fn-value",
  "fn twice(x:i64) -> i64 { ret x * 2 }"
  " fn apply(xs:[]i64, cb: fn(i64) -> i64) -> i64 {"
  "  t := 0; for x in xs { t += cb(x) } ret t }"
  ' fn main() !io { print(apply([1,2,3], twice)); print(" ");'
  ' print(apply([1,2,3], fn(x) { ret x * x })); print("\\n") }',
  "12 14\n", 0),
 ("closure-handler-struct",
  "struct Button { label: []u8, on_click: fn(i64) !io }"
  " fn main() !io { state := alloc(i64, 1); state[0] = 100;"
  "  btn := Button{label: \"go\", on_click: fn(n:i64) !io {"
  "   state[0] += n; print(state[0]); print(\"\\n\") }};"
  "  btn.on_click(5); btn.on_click(2) }", "105\n107\n", 0),
 ("closure-factory-return",
  "fn make_adder(k:i64) -> fn(i64) -> i64 {"
  "  ret fn(x:i64) -> i64 { ret x + k } }"
  ' fn main() !io { add3 := make_adder(3); print(add3(10));'
  ' print(" "); print(make_adder(100)(1)); print("\\n") }',
  "13 101\n", 0),
 ("closure-slice-of-fn",
  "fn make_adder(k:i64) -> fn(i64) -> i64 {"
  "  ret fn(x:i64) -> i64 { ret x + k } }"
  " fn main() !io { hs := [make_adder(3), make_adder(100),"
  "  fn(x:i64) -> i64 { ret x * 10 }];"
  ' print(hs[1](1)); print(" "); print(hs[2](4)); print(" ");'
  " t := 0; for h in hs { t += h(1) } print(t); print(\"\\n\") }",
  "101 40 115\n", 0),
 ("closure-alloc-slice-of-fn",
  "fn main() !io { hs := alloc(fn(i64) -> i64, 2);"
  " hs[0] = fn(x:i64) -> i64 { ret x + 1 };"
  " hs[1] = fn(x) { ret x + 2 };"
  ' print(hs[0](10) + hs[1](10)); print("\\n") }', "23\n", 0),
 ("closure-nested",
  "fn main() !io { nested := fn(a:i64) -> fn(i64) -> i64 {"
  "  ret fn(b:i64) -> i64 { ret a + b } };"
  ' print(nested(20)(22)); print("\\n") }', "42\n", 0),
 ("closure-capture-types",
  "struct P { x:i64, y:i64 } enum Sh { C(i64), S }"
  " fn main() !io { p := P{x:3, y:4}; sc := 2.5; flag := true;"
  "  small := u8(7); mid := i32(9); sh := Sh.C(6); nm := \"tok\";"
  "  base := fn(v:i64) -> i64 { ret v * 2 };"
  "  f := fn() -> i64 { r := match sh { C(v) => v, S => 0 };"
  "   if flag { ret base(p.x) + i64(sc) + i64(small) +"
  "    i64(mid) + r + len(nm) } ret 0 };"
  ' print(f()); print("\\n") }', "33\n", 0),
 ("closure-global",
  "g := fn(x:i64) -> i64 { ret x + 1 }"
  " fn twice(x:i64) -> i64 { ret x * 2 }"
  " cb := twice"
  ' fn main() !io { print(g(1)); print(" "); print(cb(21));'
  ' print("\\n") }', "2 42\n", 0),
 ("closure-enum-result-payload",
  "enum E { F(fn(i64) -> i64), N }"
  " fn get() -> !fn(i64) -> i64 { ret ok(fn(x) { ret x + 5 }) }"
  " fn main() !io { e := E.F(fn(x) { ret x * 2 });"
  "  print(match e { F(f) => f(10), N => 0 }); print(\" \");"
  "  print(match get() { Ok(f) => f(1), Err(c) => c });"
  ' print("\\n") }', "20 6\n", 0),
 ("closure-aggregate-param-ret",
  "struct Big { a:i64, b:i64, c:i64 }"
  " fn call_it(cb: fn(Big) -> Big, v:Big) -> Big { ret cb(v) }"
  " fn main() !io { k := 1;"
  "  r := call_it(fn(v:Big) -> Big {"
  "   ret Big{a: v.a + k, b: v.b + k, c: v.c + k} },"
  "   Big{a:1, b:2, c:3});"
  ' print(r.a + r.b + r.c); print("\\n") }', "9\n", 0),
 ("closure-io-callback",
  "fn each(xs:[]i64, cb: fn(i64) !io) !io {"
  "  for x in xs { cb(x) } }"
  " fn main() !io { each([1,2], fn(x) { print(x);"
  ' print("\\n") }) }', "1\n2\n", 0),
 ("closure-arena-env",
  "fn main() !io { mark := arena_mark(); k := 7;"
  "  f := fn(x:i64) -> i64 { ret x + k }; print(f(1));"
  ' print(" "); arena_reset(mark); print("done\\n") }',
  "8 done\n", 0),
 ("closure-map-filter",
  "fn map(xs:[]i64, cb: fn(i64) -> i64) -> []i64 {"
  "  out := alloc(i64, len(xs));"
  "  for i in 0..len(xs) { out[i] = cb(xs[i]) } ret out }"
  " fn keep(xs:[]i64, pred: fn(i64) -> bool) -> i64 {"
  "  n := 0; for x in xs { if pred(x) { n += 1 } } ret n }"
  " fn main() !io { ys := map([1,2,3,4], fn(x) { ret x * x });"
  ' print(ys[3]); print(" ");'
  " print(keep(ys, fn(x) { ret x > 5 })); print(\"\\n\") }",
  "16 2\n", 0),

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
 ("extern-slice-ret", "extern fn f() -> []u8\n"
  "fn main() !io { print(len(f())) }", "cannot return a slice"),
 ("extern-main", "extern fn main() !io", "main cannot be extern"),
 ("extern-body", "extern fn f() -> i64 { ret 1 }"
  "fn main() !io { print(f()) }", "extern fn has no body"),
 ("extern-io", "extern fn puts(s:[]u8) -> i32 !io\n"
  'fn g() { puts("x\\0") } fn main() !io { g() }', "must declare !io"),
 ("addr-non-slice", "fn main() !io { x := 3; print(addr(x)) }",
  "addr(x) needs a slice, struct/enum, field or element"),
 ("arena-mark-args", "fn main() !io { print(arena_mark(1)) }",
  "arena_mark() takes no arguments"),
 ("arena-reset-args", "fn main() !io { arena_reset() }",
  "arena_reset(mark) takes one argument"),
 ("quirk-nested-array", "fn main() !io { xs := [[1,2],[3]];"
  " print(len(xs)) }", "nested slices"),
 ("quirk-nested-strings", 'fn main() !io { xs := ["ada","grace"];'
  " print(len(xs)) }", "nested slices"),
 ("quirk-neg-literal-u8", "fn f() -> u8 { ret -1 }"
  " fn main() !io { print(f()) }", "does not fit in u8"),
 ("quirk-literal-binop-u8", "fn main() !io { x := u8(10);"
  " print(x + 300) }", "does not fit in u8"),
 ("quirk-params9", "fn f(a:i64,b:i64,c:i64,d:i64,e:i64,f:i64,"
  "g:i64,h:i64,i:i64) -> i64 { ret a }"
  " fn main() !io { print(f(1,2,3,4,5,6,7,8,9)) }",
  "argument registers"),
 ("struct-missing-field", "struct P{x:i64,y:i64} fn main() !io { p:=P{x:1}; print(p.x)}", "missing field"),
 ("struct-unknown-field", "struct P{x:i64} fn main() !io { p:=P{x:1,z:2}; print(p.x)}", "has no field z"),
 ("match-not-exhaustive", "enum E{A,B} fn main() !io { e:=E.A; print(match e { A => 1 })}", "not exhaustive"),
 ("match-duplicate", "enum E{A,B} fn main() !io { e:=E.A; print(match e { A => 1, A => 2, _ => 3 })}", "duplicate match arm"),
 ("match-unknown-variant", "enum E{A,B} fn main() !io { e:=E.A; print(match e { C => 1, _ => 3 })}", "has no variant C"),
 ("variant-needs-payload", "enum E{A(i64),B} fn main() !io { e:=E.A; print(1)}", "needs a payload"),
 ("variant-no-payload", "enum E{A,B} fn main() !io { e:=E.A(1); print(1)}", "has no payload"),
 ("struct-recursive", "struct P{x:P} fn main() !io { print(1)}", "contains itself by value"),
 ("extern-struct-by-value", "struct P{x:i64} extern fn f(p:P) -> i64 fn main() !io { print(1)}", "extern fn cannot"),
 ("export-main", "export fn main() -> i64 { ret 0 }",
  "main cannot be export"),
 ("export-slice-ret", "export fn f() -> []u8 { ret \"x\" }"
  " fn main() !io { print(1) }", "cannot return a slice"),
 ("export-struct-by-value",
  "struct P{x:i64} export fn f(p:P) -> i64 { ret p.x }"
  " fn main() !io { print(1) }", "export fn cannot"),
 ("export-result-ret", "export fn f() -> !i64 { ret ok(1) }"
  " fn main() !io { print(1) }", "cannot take or return !T"),
 ("export-tok-init", "export fn tok_init() -> i64 { ret 0 }"
  " fn main() !io { print(1) }", "tok_init is reserved"),
 ("export-duplicate",
  "export fn f() -> i64 { ret 1 } export fn f() -> i64 { ret 2 }"
  " fn main() !io { print(1) }", "duplicate function f"),
 ("export-extern-same-name",
  "extern fn f() -> i64 export fn f() -> i64 { ret 1 }"
  " fn main() !io { print(1) }", "duplicate function f"),
 ("print-struct", "struct P{x:i64} fn main() !io { p:=P{x:1}; print(p)}", "cannot print P"),
 ("err-try-nonresult", "fn f() -> i64 { ret 1 } fn main() !io { print(f()?) }", "? needs a !T"),
 ("err-try-nonresult-fn", "fn g() -> !i64 { ret ok(1) } fn f() -> i64 { ret g()? } fn main() !io { print(f()) }", "enclosing function"),
 ("err-ok-no-context", "fn main() !io { x := ok(1); print(1) }", "needs a !T context"),
 ("err-double-result", "fn f() -> !!i64 { ret ok(1) } fn main() !io { print(1) }", "one ! is enough"),
 ("err-slice-of-result", "fn f(xs:[]!i64) -> i64 { ret 1 } fn main() !io { print(1) }", "slice of !T"),
 ("bitwise-f64", "fn main() !io { print(1.5 & 1) }", "i64-only"),
 ("bitwise-u8", "fn main() !io { x := u8(3); print(x & 1) }", "i64-only"),
 ("bitwise-bool", "fn main() !io { print(true & false) }", "i64-only"),
 ("bitnot-f64", "fn main() !io { print(~1.5) }", "i64-only"),
 ("shift-f64-count", "fn main() !io { print(1 << 1.5) }", "i64-only"),
 ("bitwise-compound-u8", "fn main() !io { x := u8(3); x &= 1; print(x) }",
  "i64-only"),
 ("math-i64-arg", "fn main() !io { x := 3; print(sqrt(x)) }",
  "expected f64, got i64"),
 ("math-arity", "fn main() !io { print(fmin(1.0)) }",
  "fmin takes 2"),
 ("math-libm-bare", "fn main() !io { print(sin(1.0)) }",
  "target riscv64 has no libm"),
 ("float-mod", "fn main() !io { print(1.5 % 1.0) }", "% needs integers"),
 ("float-int-mix", "fn main() !io { x := 1; print(x + 1.5) }", "differ"),
 ("err-match-not-exhaustive", "fn f() -> !i64 { ret ok(1) } fn main() !io { print(match f() { Ok(v) => v }) }", "not exhaustive"),

 ("closure-effect-pure-where-io",
  "fn handler(x:i64) { }"
  " fn each(cb: fn(i64) !io) !io { cb(1) }"
  " fn main() !io { each(handler) }", "invariant"),
 ("closure-effect-io-where-pure",
  "fn apply(cb: fn(i64) -> i64) -> i64 { ret cb(1) }"
  " fn main() !io { print(apply(fn(x:i64) -> i64 !io {"
  "  print(x); ret x })) }", "invariant"),
 ("closure-call-io-from-pure",
  "fn f(cb: fn(i64) !io) { cb(1) } fn main() !io { print(1) }",
  "must declare !io"),
 ("closure-extern-ban",
  "extern fn reg(cb: fn(i64) -> i64) -> i64"
  " fn main() !io { print(1) }", "extern fn cannot"),
 ("closure-export-ban",
  "export fn get() -> fn(i64) -> i64 {"
  "  ret fn(x:i64) -> i64 { ret x } }"
  " fn main() !io { print(1) }", "export fn cannot"),
 ("closure-equality",
  "fn main() !io { f := fn(x:i64) -> i64 { ret x };"
  " print(f == f) }", "equality is not defined"),
 ("closure-readonly-capture",
  "fn main() !io { k := 1; f := fn() -> i64 { k = 2; ret k };"
  " print(f()) }", "read-only"),
 ("closure-readonly-compound",
  "fn main() !io { k := 1; f := fn() -> i64 { k += 2; ret k };"
  " print(f()) }", "read-only"),
 ("closure-self-recursion",
  "fn main() !io { f := fn(x:i64) -> i64 { ret f(x) };"
  " print(f(1)) }", "cannot refer to itself"),
 ("closure-shorthand-no-context",
  "fn main() !io { f := fn(x) { ret x }; print(f(1)) }",
  "needs a type"),
 ("closure-extern-as-value",
  "extern fn abs(x:i32) -> i32"
  " fn main() !io { f := abs; print(1) }", "extern fn abs cannot"),
 ("closure-builtin-as-value",
  "fn main() !io { f := len; print(1) }", "builtin len cannot"),
 ("closure-print-fn",
  "fn main() !io { f := fn(x:i64) -> i64 { ret x }; print(f) }",
  "cannot print"),
 ("closure-match-fn",
  "fn main() !io { f := fn(x:i64) -> i64 { ret x };"
  " print(match f { _ => 1 }) }", "match needs an enum"),
 ("closure-redeclare-capture",
  "fn main() !io { k := 1;"
  " f := fn() -> i64 { a := k; k := 2; ret a + k };"
  " print(f()) }", "read-only"),
 ("closure-unknown-var",
  "fn main() !io { f := fn() -> i64 { ret nope }; print(f()) }",
  "unknown variable"),
 ("closure-not-callable",
  "fn main() !io { x := 1; print(x(2)) }", "not callable"),
 ("closure-index-fn",
  "fn main() !io { f := fn(x:i64) -> i64 { ret x };"
  " print(f[0]) }", "not a slice"),
 ("closure-len-fn",
  "fn main() !io { f := fn(x:i64) -> i64 { ret x };"
  " print(len(f)) }", "one slice"),

]

for name, src, want_out, want_code in RUN_CASES:
    for target in ("riscv64", "x86_64"):
        if name == "quirk-params7-riscv-ok" and target == "x86_64":
            continue  # 7 registers: legal RISC-V, error x86-64 (below)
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

# extern fn: x86-64 only here (links libc through clang); the
# RISC-V assembly is generated and checked in run_selfhost.py,
# but bare metal has no libc to link against in risky.
EXTERN_CASES = [
 ("extern-abs", "extern fn abs(x:i32) -> i32\n"
  'fn main() !io { print(abs(-42)); print("\\n") }', "42\n", 0),
 ("extern-puts-addr", "extern fn puts(s:[]u8) -> i32 !io\n"
  "extern fn printf(fmt:i64, x:i64) -> i32 !io\n"
  'fn main() !io { fmt := "n=%ld\\n\\0"; printf(addr(fmt), 7) }',
  "n=7\n", 0),
 ("extern-nested-align", "extern fn labs(x:i64) -> i64\n"
  "fn add(a:i64, b:i64) -> i64 { ret a + b }"
  'fn main() !io { print(add(100, labs(0-5) + labs(0-7)));'
  ' print("\\n") }', "112\n", 0),
 ("libm-builtins",
  'fn main() !io { print(sin(1.0)); print(" ");'
  ' print(pow(2.0, 10.0)); print(" "); print(hypot(3.0, 4.0));'
  ' print(" "); print(log2(8.0)); print(" ");'
  ' print(exp(0.0)); print(" "); print(atan2(1.0, 1.0));'
  ' print("\\n") }',
  "0.841471 1024.0 5.0 3.0 1.0 0.785398\n", 0),
 ("extern-void-bool", "extern fn srand(seed:u8) !io\n"
  "fn main() !io { srand(1); xs := [1,2];"
  ' print(addr(xs) != 0); print("\\n") }', "true\n", 0),
]
for name, src, want_out, want_code in EXTERN_CASES:
    for opt in (True, False):
        try:
            asm = tokc.compile_source(src, "x86_64", opt=opt)
            base = os.path.join(TMP, f"ext-{name}-{opt}")
            open(base + ".s", "w").write(asm)
            tokc.build_elf(base + ".s", base + ".elf", "x86_64",
                           extern="\n.globl main\n" in asm)
            r = subprocess.run([base + ".elf"], capture_output=True,
                               text=True, timeout=30)
            check(f"{name}/x86_64/{'opt' if opt else 'noopt'}",
                  r.stdout == want_out and r.returncode == want_code,
                  f"got out={r.stdout!r} code={r.returncode}")
        except Exception as ex:
            check(f"{name}/x86_64/{'opt' if opt else 'noopt'}",
                  False, str(ex)[:200])

# extern stack arguments: more args than registers (the Xlib
# shape: XCreateSimpleWindow takes nine). A C helper proves the
# SysV stack layout, including a slice straddling the boundary.
try:
    helper_c = os.path.join(TMP, "helper.c")
    open(helper_c, "w").write(
        "long add9(long a,long b,long c,long d,long e,long f,"
        "long g,long h,long i)"
        "{return a+2*b+3*c+4*d+5*e+6*f+7*g+8*h+9*i;}\n"
        "long slice6(long a,long b,long c,long d,long e,"
        "const char*s,long n){long t=a+b+c+d+e+n;"
        "for(long i=0;i<n;i++)t+=s[i];return t;}\n")
    subprocess.run(["clang", "-c", helper_c, "-o", helper_c + ".o"],
                   check=True, capture_output=True)
    stack_src = (
        "extern fn add9(a:i64, b:i64, c:i64, d:i64, e:i64, f:i64,"
        " g:i64, h:i64, i:i64) -> i64\n"
        "extern fn slice6(a:i64, b:i64, c:i64, d:i64, e:i64,"
        " s:[]u8) -> i64\n"
        "fn main() !io { print(add9(1,2,3,4,5,6,7,8,9));"
        ' print(" "); print(slice6(1,2,3,4,5,"abc"));'
        ' print(" "); print(100 + add9(9,8,7,6,5,4,3,2,1));'
        ' print("\\n") }')
    for opt in (True, False):
        asm = tokc.compile_source(stack_src, "x86_64", opt=opt)
        base = os.path.join(TMP, f"ext-stack-{opt}")
        open(base + ".s", "w").write(asm)
        subprocess.run(["clang", "-c", base + ".s", "-o", base + ".o"],
                       check=True, capture_output=True)
        subprocess.run(["clang", base + ".o", helper_c + ".o",
                        "-o", base + ".elf"],
                       check=True, capture_output=True)
        r = subprocess.run([base + ".elf"], capture_output=True,
                           text=True, timeout=30)
        check(f"extern-stack-args/x86_64/{'opt' if opt else 'noopt'}",
              r.stdout == "285 312 265\n" and r.returncode == 0,
              f"got out={r.stdout!r} code={r.returncode}")
except Exception as ex:
    check("extern-stack-args", False, str(ex)[:200])

for name, src, needle in ERR_CASES:
    try:
        tokc.compile_source(src, "riscv64")
        check(f"err/{name}", False, "compiled but should not")
    except tokc.Err as ex:
        check(f"err/{name}", needle in str(ex), f"error was: {ex}")

# 7-parameter Tok fn: error on x86-64 in BOTH modes (inlining
# must not hide it), fine on RISC-V (run case above)
for opt in (True, False):
    try:
        tokc.compile_source(
            "fn f(a:i64,b:i64,c:i64,d:i64,e:i64,f:i64,g:i64)"
            " -> i64 { ret a+b+c+d+e+f+g }"
            " fn main() !io { print(f(1,2,3,4,5,6,7)) }",
            "x86_64", opt=opt)
        check(f"err/quirk-params7-x86/{opt}", False, "compiled")
    except tokc.Err as ex:
        check(f"err/quirk-params7-x86/{opt}",
              "argument registers" in str(ex), str(ex))
    # dead over-budget function also errors in both modes
    try:
        tokc.compile_source(
            "fn f(a:i64,b:i64,c:i64,d:i64,e:i64,f:i64,g:i64)"
            " -> i64 { ret a } fn main() !io { print(1) }",
            "x86_64", opt=opt)
        check(f"err/quirk-dead-params7-x86/{opt}", False, "compiled")
    except tokc.Err as ex:
        check(f"err/quirk-dead-params7-x86/{opt}",
              "argument registers" in str(ex), str(ex))


for opt in (True, False):
    try:
        tokc.compile_source(
            "fn f(cb: fn(i64,i64,i64,i64,i64,i64) -> i64)"
            " -> i64 { ret cb(1,2,3,4,5,6) }"
            " fn main() !io { print(1) }",
            "x86_64", opt=opt)
        check(f"err/closure-budget-x86/{opt}", False, "compiled")
    except tokc.Err as ex:
        check(f"err/closure-budget-x86/{opt}",
              "argument registers" in str(ex)
              and "hidden env" in str(ex), str(ex))

# modules: use "file.tok" leading-block inclusion, diamond
# include-once, cycle + missing-file errors (both compilers are
# exercised: tokc.py here, tokc.tok in run_selfhost via tokc.tok
# itself plus the examples/modules build in run_platform)
try:
    mod_src = open(os.path.join(os.path.dirname(__file__), "..",
                                "examples", "modules",
                                "main.tok")).read()
    mod_dir = os.path.join(os.path.dirname(__file__), "..",
                           "examples", "modules")
    for target in ("x86_64", "riscv64"):
        for opt in (True, False):
            asm = tokc.compile_source(mod_src, target, opt=opt,
                                      base_dir=mod_dir)
            base = os.path.join(TMP, f"mod-{target}-{opt}")
            open(base + ".s", "w").write(asm)
            tokc.build_elf(base + ".s", base + ".elf", target)
            cmd = ([RISKY, "--system", base + ".elf"]
                   if target == "riscv64" else [base + ".elf"])
            r = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=30)
            check(f"modules/{target}/{'opt' if opt else 'noopt'}",
                  r.stdout == "square=16 cube=64\n81\n"
                  and r.returncode == 0,
                  f"got {r.stdout!r} code={r.returncode}")
    for name, files, needle in (
            ("cycle", {"a.tok": 'use "b.tok"\nfn main() !io { print(1) }',
                       "b.tok": 'use "a.tok"\nfn f() -> i64 { ret 1 }'},
             "use cycle"),
            ("missing", {"a.tok": 'use "nope.tok"\nfn main() !io { print(1) }'},
             "cannot read")):
        d = os.path.join(TMP, "moderr-" + name)
        os.makedirs(d, exist_ok=True)
        for fn, text in files.items():
            open(os.path.join(d, fn), "w").write(text)
        try:
            tokc.compile_source(files["a.tok"], "x86_64", base_dir=d)
            check(f"modules-err/{name}", False, "compiled")
        except tokc.Err as ex:
            check(f"modules-err/{name}", needle in str(ex), str(ex))
except Exception as ex:
    check("modules", False, str(ex)[:200])



# export fn + --lib: C host links the Tok object (x86-64 runs
# natively; other targets are assembly-shape checked here and
# assemble-checked in run_platform.py). Auto-init on first
# export call, tok_init idempotent, globals persist, slice and
# f64 cross the C ABI, nested extern call stays aligned.
LIB_SRC = """
extern fn abs(x:i32) -> i32
counter := 41
export fn bump() -> i64 { counter += 1; ret counter }
export fn addf(a:f64, b:i64) -> f64 { ret a + f64(b) }
export fn sum_bytes(xs:[]u8) -> i64 {
  s := 0; for x in xs { s += i64(x) } ret s
}
export fn via_c(x:i64) -> i64 { ret i64(abs(i32(x))) }
export fn narrow(a:u8, b:i32, c:bool) -> i64 {
  if c { ret i64(a) + i64(b) } ret 0 - 1
}
"""
LIB_HOST = """
#include <stdio.h>
long tok_init(void); long bump(void); double addf(double, long);
long sum_bytes(const unsigned char*, long); long via_c(long);
long narrow(unsigned char, int, _Bool);
int main(void) {
  printf("%ld %ld ", bump(), bump());
  tok_init(); tok_init();
  printf("%ld %.1f %ld %ld %ld\\n", bump(), addf(1.5, 40),
         sum_bytes((const unsigned char*)"abc", 3), via_c(-42),
         narrow(200, -5, 1));
  return 0;
}
"""
try:
    for opt in (True, False):
        asm = tokc.compile_source(LIB_SRC, "x86_64", opt=opt, lib=True)
        base = os.path.join(TMP, f"lib-{'opt' if opt else 'noopt'}")
        open(base + ".s", "w").write(asm)
        open(base + ".c", "w").write(LIB_HOST)
        r = subprocess.run(["clang", "-c", base + ".s", "-o", base + ".o"],
                           capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        r = subprocess.run(["clang", base + ".c", base + ".o",
                            "-o", base + ".elf"],
                           capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        r = subprocess.run([base + ".elf"], capture_output=True,
                           text=True, timeout=30)
        check(f"lib-c-host/{'opt' if opt else 'noopt'}",
              r.stdout == "42 43 44 41.5 294 42 195\n"
              and r.returncode == 0,
              f"got {r.stdout!r} code={r.returncode}")
        check(f"lib-no-entry/{'opt' if opt else 'noopt'}",
              "\n_start:" not in asm and "\nmain:" not in asm
              and ".globl tok_init" in asm and ".globl bump" in asm,
              "entry point or missing export symbol")
    # no main needed in --lib; still required without it
    tokc.compile_source("export fn f() -> i64 { ret 1 }",
                        "x86_64", lib=True)
    check("lib-no-main-ok", True)
    try:
        tokc.compile_source("export fn f() -> i64 { ret 1 }", "x86_64")
        check("lib-no-main-err", False, "compiled without --lib")
    except tokc.Err as ex:
        check("lib-no-main-err", "no main function" in str(ex), str(ex))
    # every target: wrappers + tok_init, no entry, macOS underscore
    for target, sym in (("riscv64", "bump"), ("x86_64-windows", "bump"),
                        ("x86_64-macos", "_bump"),
                        ("arm64-macos", "_bump")):
        asm = tokc.compile_source(LIB_SRC, target, lib=True)
        check(f"lib-asm/{target}",
              f".globl {sym}" in asm and "tok_init" in asm
              and "\n_start:" not in asm and "\ntok_entry:" not in asm
              and "\n_main:" not in asm,
              "missing wrapper or entry leaked")
except Exception as ex:
    check("lib", False, str(ex)[:200])

# --arena-mib N: BSS bump-arena size (default 64 MiB, 1..4096),
# both compilers (tokc.tok side in run_selfhost.py). Embedders
# (tok-js in Pluto, via --lib) raise it; small programs lower it.
try:
    arena_src = 'fn main() !io { print("hi\\n") }'
    for target in ("riscv64", "x86_64", "x86_64-windows",
                   "x86_64-macos", "arm64-macos"):
        asm = tokc.compile_source(arena_src, target)
        check(f"arena-default/{target}",
              "\n__arena: .skip 67108864\n" in asm, "default not 64MiB")
        asm = tokc.compile_source(arena_src, target, arena_mib=256)
        check(f"arena-256/{target}",
              "\n__arena: .skip 268435456\n" in asm, "not 256MiB")
    for mib, nbytes in ((1, 1048576), (4096, 4294967296)):
        asm = tokc.compile_source(arena_src, "x86_64",
                                  arena_mib=mib, lib=True)
        check(f"arena-{mib}/lib",
              f"\n__arena: .skip {nbytes}\n" in asm, "wrong .skip")
    for bad in (0, 4097, -1):
        try:
            tokc.compile_source(arena_src, "x86_64", arena_mib=bad)
            check(f"arena-err/{bad}", False, "compiled")
        except tokc.Err as ex:
            check(f"arena-err/{bad}", "1..4096" in str(ex), str(ex))
    # CLI: accepted, and usage errors (exit 2) for bad values
    arena_prog = os.path.join(TMP, "arena.tok")
    open(arena_prog, "w").write(
        "fn main() !io { xs := alloc(u8, 104857600);"
        " xs[0] = 65; xs[104857599] = 66;"
        " print(len(xs)); print(\" \");"
        " print(xs[0] + xs[104857599]); print(\"\\n\") }")
    tokc_py = os.path.join(os.path.dirname(__file__), "..", "tokc.py")
    base = os.path.join(TMP, "arena-cli")
    r = subprocess.run([sys.executable, tokc_py, arena_prog,
                        "--target", "x86_64", "--arena-mib", "256",
                        "--exe", "-o", base],
                       capture_output=True, text=True, timeout=60)
    check("arena-cli-256-accepted", r.returncode == 0
          and "\n__arena: .skip 268435456\n"
          in open(base + ".s").read(), r.stderr)
    # 100 MiB alloc: runs in a 256 MiB arena, traps in the default
    r = subprocess.run([base + ".elf"], capture_output=True,
                       text=True, timeout=30)
    check("arena-100mib-runs/x86_64",
          r.stdout == "104857600 131\n" and r.returncode == 0,
          f"got {r.stdout!r} code={r.returncode}")
    r = subprocess.run([sys.executable, tokc_py, arena_prog,
                        "--target", "x86_64", "--exe", "-o",
                        base + "-default"],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    r = subprocess.run([base + "-default.elf"],
                       capture_output=True, text=True, timeout=30)
    check("arena-100mib-traps-default/x86_64",
          r.stdout == "trap: arena exhausted\n"
          and r.returncode == 1,
          f"got {r.stdout!r} code={r.returncode}")
    for bad in ("0", "4097", "-1", "abc", "1.5", "+64", ""):
        r = subprocess.run([sys.executable, tokc_py, arena_prog,
                            "--arena-mib", bad, "-o", base + "-bad"],
                           capture_output=True, text=True, timeout=30)
        check(f"arena-cli-err/{bad!r}",
              r.returncode == 2 and "--arena-mib" in r.stderr,
              f"code={r.returncode} stderr={r.stderr!r}")
    r = subprocess.run([sys.executable, tokc_py, arena_prog,
                        "--arena-mib"],
                       capture_output=True, text=True, timeout=30)
    check("arena-cli-err/missing",
          r.returncode == 2 and "--arena-mib" in r.stderr,
          f"code={r.returncode} stderr={r.stderr!r}")
except Exception as ex:
    check("arena", False, str(ex)[:200])

print(f"{passed} passed, {failed} failed")
for f in failures: print("FAIL", f)
sys.exit(1 if failed else 0)
