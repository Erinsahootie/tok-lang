#!/usr/bin/env python3
"""Differential suite for --target wasm (docs/WASM.md).

Same Tok programs run four ways and must agree on stdout +
exit code: native x86-64, wasm in Node, wasm in tok-js
(tok-wasm JIT), wasm in tok-js with the interpreter forced
(TOK_WASM_FORCE_FALLBACK=1, small cases only). If
TOK_WASM_TOKC points at a self-hosted tokc binary, every
source is also compiled with it and the .wasm bytes must be
identical to tokc.py's.

Run: python3 tests/run_wasm.py [--quick]
"""
import os, subprocess, sys, tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOKJS = os.path.expanduser("~/workspace/tok-js/tok-js.elf")
TOKC_TOK = os.environ.get("TOK_WASM_TOKC", "")
QUICK = "--quick" in sys.argv
TMP = tempfile.mkdtemp(prefix="tok-wasm-")
passed = failed = 0
failures = []

def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        failures.append(f"{name}: {detail}")

def run(cmd, cwd=ROOT, env=None, timeout=60):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run(cmd, capture_output=True, text=True,
                          cwd=cwd, env=e, timeout=timeout)

CASES = [
    ("arith", 'fn main() !io { print(2+3*4); print(" ");'
              ' print(17%5); print(" "); print(-7/2);'
              ' print(" "); print(-7%2); print("\\n") }'),
    ("wrap", 'fn main() !io { x := 9223372036854775807; x += 1;'
             ' print(x); print(" "); print(x / (0 - 1));'
             ' print(" "); print(x % (0 - 1)); print("\\n") }'),
    ("narrow", "g := 2000000000\n"
               "fn f(x:i32) -> i32 { ret x * 2 }"
               "fn main() !io { b := 'a'; b += 200; print(b);"
               ' print(" "); print(f(i32(g))); print(" ");'
               ' print(u8(300)); print(" "); print(i32(4294967295));'
               ' print("\\n") }'),
    ("bitwise", 'fn main() !io { x := 0x1234; print(x & 0xff);'
                ' print(" "); print(x | 0xf000); print(" ");'
                ' print(x ^ 0xffff); print(" "); print(~0);'
                ' print(" "); print(1 << 62); print(" ");'
                ' print((0 - 256) >> 4); print(" ");'
                ' y := 5; y <<= 3; y >>= 2; y &= 12; y |= 3;'
                ' y ^= 1; print(y); print("\\n") }'),
    ("math1", "fn main() !io { x := 2.0; print(sqrt(x));"
              ' print(" "); print(floor(-1.5)); print(" ");'
              ' print(round(-1.5)); print(" ");'
              ' print(fmin(1.0, 2.0)); print(" ");'
              ' print(1.0 / fmax(-0.0, 0.0)); print(" ");'
              ' print(sqrt(-1.0)); print("\\n") }'),
    # float-prelude parity: bare builtin name as a variable
    # injects nothing; a call split by a comment still does
    ("math-name-var", "fn main() !io { s := 0;"
                      " for round in 0..4 { s += round }"
                      ' print(s); print("\\n") }'),
    ("math-call-comment", "fn main() !io { print(sqrt // root\n"
                          ' (2)); print("\\n") }'),
    # `_` before `.`/`e` still lexes as a float: both
    # compilers must inject the print prelude (byte parity)
    ("float-underscore-literals",
     'fn main() !io { print(1_e5); print(" "); print(1_.5);'
     ' print(" "); print(1_000.5); print("\\n") }'),
    # >100 declared types (tokc.tok type-band re-encode) and
    # deep nesting under the shared 4096 parser cap: wasm
    # bytes must stay identical between compilers
    ("many-types",
     "\n".join(f"struct S{i} {{ x:i64 }}" for i in range(300))
     + " fn main() !io { a := S250{x:7}; xs := alloc(S250,2);"
     + " xs[1] = a; print(xs[1].x); print(\"\\n\") }"),
    ("deep-parens",
     "fn main() !io { print(" + "(" * 500 + "42" + ")" * 500
     + "); print(\"\\n\") }"),
    ("deep-neg-chain",
     "fn main() !io { print(" + "-" * 2000 + "42);"
     " print(\"\\n\") }"),
    ("fib", "fn fib(n:i64) -> i64 { if n < 2 { ret n }"
            " ret fib(n-1) + fib(n-2) }"
            'fn main() !io { print(fib(20)); print("\\n") }'),
    ("loopsum", "fn main() !io { s := 0;"
                " for i in 0..1000000 { s += i }"
                ' print(s); print("\\n") }'),
    ("sieve", "fn main() !io { n := 100000;"
              " xs := alloc(u8, n); count := 0;"
              " for i in 2..n { if xs[i] == 0 { count += 1;"
              "   j := i + i; for j < n { xs[j] = 1; j += i } } }"
              ' print(count); print("\\n") }'),
    # memory.grow past ~1 MiB trapped the tok-wasm JIT
    # before native-backed ArrayBuffers (byte-as-double
    # dv pool ceiling); 1M alloc + 16 MiB sparse touch
    # must agree native / Node / tok-JIT / fallback
    ("alloc-1m", "fn main() !io { xs := alloc(u8, 1000000);"
                 " xs[0] = 65; xs[999999] = 66;"
                 ' print(len(xs)); print(" ");'
                 ' print(xs[0] + xs[999999]); print("\\n") }'),
    ("alloc-16m", "fn main() !io {"
                  " xs := alloc(u8, 16777216);"
                  " xs[0] = 1; xs[8388608] = 2;"
                  " xs[16777215] = 3;"
                  ' print(len(xs)); print(" ");'
                  ' print(xs[0] + xs[8388608] + xs[16777215]);'
                  ' print("\\n") }'),
    ("matmul", "fn main() !io { n := 32;"
               " a := alloc(i64, n*n); b := alloc(i64, n*n);"
               " c := alloc(i64, n*n);"
               " for i in 0..n { for j in 0..n {"
               "   a[i*n+j] = i + j; b[i*n+j] = i - j } }"
               " for i in 0..n { for k in 0..n { for j in 0..n {"
               "   c[i*n+j] += a[i*n+k] * b[k*n+j] } } }"
               " s := 0; for i in 0..n*n { s += c[i] }"
               ' print(s); print("\\n") }'),
    ("mandel", "fn main() !io { total := 0;"
               " for py in 0..40 { for px in 0..80 {"
               "   x0 := f64(px) / 40.0 - 2.0;"
               "   y0 := f64(py) / 20.0 - 1.0;"
               "   x := 0.0; y := 0.0; it := 0;"
               "   for it < 50 && x*x + y*y <= 4.0 {"
               "     t := x*x - y*y + x0; y = 2.0*x*y + y0;"
               "     x = t; it += 1 }"
               "   total += it } }"
               ' print(total); print("\\n") }'),
    ("strings", 'fn rev(s:[]u8) -> []u8 {'
                ' out := alloc(u8, len(s));'
                ' for i in 0..len(s) { out[i] = s[len(s)-1-i] }'
                ' ret out }'
                'fn main() !io { print(rev("assembly"));'
                ' print(" "); print(len("")); print(" ");'
                ' print(sub("hello world", 6, 11)); print("\\n") }'),
    ("arrays", "fn sum(xs:[]i64) -> i64 { s := 0;"
               " for x in xs { s += x } ret s }"
               'fn main() !io { print(sum([10,20,12]));'
               ' print(" "); xs := alloc(f64, 3);'
               ' xs[0] = 1.5; xs[1] = 2.5; xs[2] = 3.0;'
               ' t := 0.0; for x in xs { t += x } print(t);'
               ' print("\\n") }'),
    ("structs", "struct Point { x:i64, y:i64 }"
                "struct Named { name:[]u8, at:Point, tag:i32 }"
                "fn move(p:Point, d:i64) -> Point {"
                " ret Point{x:p.x+d, y:p.y+d} }"
                'fn main() !io { home := Named{name:"home",'
                " at:Point{x:3,y:4}, tag:7}; q := move(home.at, 10);"
                ' print(home.name); print(" ");'
                ' print(q.x + q.y); print(" ");'
                " home.at.x += 100; print(home.at.x);"
                ' print(" "); print(home.tag); print("\\n") }'),
    ("bigagg", "struct Big { a:i64, b:i64, c:i64, d:[]u8 }"
               "fn make(n:i64) -> Big {"
               ' ret Big{a:n, b:n+1, c:n+2, d:"big"} }'
               "fn total(b:Big) -> i64 { ret b.a+b.b+b.c+len(b.d) }"
               'fn main() !io { print(total(make(10)));'
               ' print(" "); xs := alloc(Big, 2);'
               " xs[0] = make(1); xs[1] = make(100);"
               " s := 0; for b in xs { s += total(b) }"
               ' print(s); print("\\n") }'),
    ("enums", "enum Shape { Circle(i64), Rect(i64), Empty }"
              "fn area(s:Shape) -> i64 { ret match s {"
              " Circle(r) => r*r, Rect(w) => w*2, Empty => 0 } }"
              'fn main() !io { print(area(Shape.Circle(3)));'
              ' print(" "); print(area(Shape.Rect(5)));'
              ' print(" "); print(area(Shape.Empty));'
              ' match Shape.Circle(4) {'
              '   Circle(r) => { print(" c"); print(r) },'
              '   _ => { print(" other") } }'
              ' print("\\n") }'),
    ("errors", "fn div(a:i64, b:i64) -> !i64 {"
               " if b == 0 { ret err(7) } ret ok(a / b) }"
               "fn calc() -> !i64 { x := div(20,2)?;"
               " y := div(x,5)?; ret ok(y+100) }"
               'fn main() !io {'
               ' print(match calc() { Ok(v) => v, Err(e) => 0-e });'
               ' print(" ");'
               ' print(match div(1,0) { Ok(v) => v, Err(e) => e });'
               ' print("\\n") }'),
    ("globals", "counter := 41\n"
                "name := \"glob\"\n"
                "fn bump() -> i64 { counter += 1; ret counter }"
                'fn main() !io { print(bump()); print(" ");'
                ' print(bump()); print(" "); print(name);'
                ' print("\\n") }'),
    ("floats", 'fn main() !io { print(1.5 + 2.25); print(" ");'
               ' print(0.1 + 0.2); print(" ");'
               ' print(i64(9.99)); print(" ");'
               ' print(i64(0.0 - 9.99)); print(" ");'
               ' print(f64(7) / 2); print(" ");'
               ' print(1.0 / 0.0); print(" "); print(-0.0);'
               ' print(" "); print(1_000.5); print("\\n") }'),
    ("boolops", 'fn boom() -> bool { ret 1/0 == 0 }'
                'fn main() !io { print(false && boom());'
                ' print(" "); print(true || boom()); print(" ");'
                ' print(1 < 2 && 3 >= 3); print(" ");'
                ' print(!(2 == 2)); print("\\n") }'),
    ("compound", "struct P { x:i64, y:f64 }"
                 'fn main() !io { xs := alloc(i64, 3);'
                 " xs[1] = 10; xs[1] += 5; xs[1] *= 2;"
                 " p := P{x:3, y:1.5}; p.x += 4; p.y *= 2.0;"
                 ' print(xs[1]); print(" "); print(p.x);'
                 ' print(" "); print(p.y); print("\\n") }'),
    ("arena", 'fn main() !io { mark := arena_mark();'
              ' xs := alloc(u8, 1000); xs[999] = 65;'
              ' print(arena_mark() - mark); print(" ");'
              ' arena_reset(mark); print(arena_mark() - mark);'
              ' ys := alloc(u8, 16); print(" "); print(len(ys));'
              ' print("\\n") }'),
    ("addr", "struct P { x:i64, y:i64 }"
             'fn main() !io { xs := alloc(i64, 4);'
             ' print(addr(xs[2]) - addr(xs)); print(" ");'
             ' p := P{x:1, y:2};'
             ' print(addr(p.y) - addr(p)); print("\\n") }'),
    ("exitcode", 'fn main() -> i64 !io { print("bye\\n"); ret 3 }'),
    ("nested", "enum Opt { Some(i64), None }"
               "fn get(o:Opt) -> i64 { ret match o {"
               " Some(v) => match o { Some(w) => v + w,"
               " None => 0 }, None => 0 - 1 } }"
               'fn main() !io { print(get(Opt.Some(21)));'
               ' print(" "); print(get(Opt.None)); print("\\n") }'),
]

CASES += [
    ("closure-capture",
     "fn main() !io { k := 10;"
     " f := fn(x:i64) -> i64 { ret x + k };"
     ' print(f(5)); print("\\n") }'),
    ("closure-handler",
     "struct Button { on_click: fn(i64) !io }"
     " fn make_adder(k:i64) -> fn(i64) -> i64 {"
     "  ret fn(x:i64) -> i64 { ret x + k } }"
     " fn main() !io { state := alloc(i64, 1); state[0] = 100;"
     "  btn := Button{on_click: fn(n:i64) !io {"
     "   state[0] += n; print(state[0]); print(\" \") }};"
     "  btn.on_click(5); hs := [make_adder(3), make_adder(100)];"
     '  print(hs[1](1)); print("\\n") }'),
    ("closure-nested-shorthand",
     "fn apply(xs:[]i64, cb: fn(i64) -> i64) -> i64 {"
     "  t := 0; for x in xs { t += cb(x) } ret t }"
     " fn main() !io {"
     "  nested := fn(a:i64) -> fn(i64) -> i64 {"
     "   ret fn(b:i64) -> i64 { ret a + b } };"
     '  print(apply([1,2,3], fn(x) { ret x * x })); print(" ");'
     '  print(nested(20)(22)); print("\\n") }'),
]
CASES += [
    ("nested-slices",
     'names := ["ada", "grace", "edsger"]'
     " fn longest(xs:[][]u8) -> []u8 { best := xs[0];"
     "  for s in xs { if len(s) > len(best) { best = s } }"
     "  ret best }"
     ' fn main() !io { print(longest(names)); print(" ");'
     " m := [[1, 2], [3, 4, 5]]; total := 0;"
     " for row in m { for v in row { total += v } }"
     ' print(total); print(" ");'
     " table := alloc([]u8, 2); table[0] = \"hi\";"
     ' print(table[0]); print("\\n") }'),
    ("slice-eq",
     'fn main() !io { print("hi" == "hi"); print(" ");'
     ' print([1, 2, 3] != [1, 2, 4]); print(" ");'
     ' print([1.5, -0.0] == [1.5, 0.0]); print(" ");'
     ' nan := 0.0 / 0.0; xs := [nan]; print(xs == xs);'
     ' print(" "); print(xs != xs); print("\\n") }'),
    # context-typed empty array literal + trailing commas:
    # byte parity with tokc.tok is checked when TOK_WASM_TOKC
    # is set, observables against native always
    ("empty-array-context",
     "struct P { xs:[]i64, name:[]u8 }\n"
     "enum E { Rows([][]u8), None }\n"
     "fn f(xs:[]i64) -> i64 { ret len(xs) }\n"
     "fn g() -> []u8 { ret [] }\n"
     "fn h() -> ![]i64 { ret ok([]) }\n"
     "fn main() !io { print(f([])); print(\" \");"
     " print(len(g())); print(\" \"); xs := [1, 2]; xs = [];"
     " print(xs == []); print(\" \"); print([] == xs);"
     " print(\" \"); p := P{xs:[], name:[]};"
     " print(len(p.xs) + len(p.name)); print(\" \");"
     " e := E.Rows([[], \"a\"]);"
     " print(match e { Rows(r) => len(r[0]) + len(r[1]),"
     " None => 9 }); print(\" \");"
     " print(match h() { Ok(v) => len(v), Err(c) => c });"
     " print(\" \"); m := [[], [1, 2], []];"
     " print(len(m[0]) + len(m[1]) + len(m[2]));"
     ' print("\\n") }'),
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
     ' print(match e { A(v) => v, B => 0, }); print("\\n") }'),
]
TRAP_CASES = [
    ("trap-bounds", 'fn main() !io { xs := [1,2,3];'
                    ' print(xs[5]); print("\\n") }',
     "trap: index out of bounds"),
    ("trap-div0", 'fn main() !io { x := 0; print(1 / x);'
                  ' print("\\n") }',
     "trap: division by zero"),
    ("trap-arena", 'fn main() !io { xs := alloc(u8, 0 - 1);'
                   ' print(len(xs)); print("\\n") }',
     "trap: arena exhausted"),
]

def compile_case(name, src):
    src_path = os.path.join(TMP, name + ".tok")
    open(src_path, "w").write(src + "\n")
    # native
    r = run([sys.executable, os.path.join(ROOT, "tokc.py"),
             src_path, "--target", "x86_64", "--exe",
             "-o", os.path.join(TMP, name + "-native")])
    if r.returncode != 0:
        check(name + "/native-compile", False, r.stderr)
        return None
    # wasm via tokc.py
    wasm_path = os.path.join(TMP, name + ".wasm")
    r = run([sys.executable, os.path.join(ROOT, "tokc.py"),
             src_path, "--target", "wasm", "-o", wasm_path])
    if r.returncode != 0:
        check(name + "/wasm-compile", False, r.stderr)
        return None
    # byte parity with the self-hosted compiler, if provided
    if TOKC_TOK:
        wasm2 = os.path.join(TMP, name + "-tok.wasm")
        r = run([TOKC_TOK, src_path, "--target", "wasm",
                 "-o", wasm2])
        same = r.returncode == 0 and \
            open(wasm_path, "rb").read() == open(wasm2, "rb").read()
        check(name + "/byte-parity", same,
              f"rc={r.returncode} {r.stderr[:200]}")
    return wasm_path

def run_case(name, src, args=(), cwd=ROOT, fallback=True):
    wasm_path = compile_case(name, src)
    if wasm_path is None:
        return
    native = run([os.path.join(TMP, name + "-native.elf")]
                 + list(args), cwd=cwd)
    want = (native.stdout, native.returncode)
    engines = [("node", ["node", os.path.join(ROOT, "tests",
                                               "wasm_host.js"),
                         wasm_path] + list(args), None)]
    if os.path.exists(TOKJS):
        engines.append(("tok-jit",
                        [TOKJS, os.path.join(ROOT, "tests",
                                             "wasm_host.js"),
                         wasm_path] + list(args), None))
        if fallback and not QUICK:
            engines.append(("tok-fallback",
                            [TOKJS, os.path.join(
                                ROOT, "tests", "wasm_host.js"),
                             wasm_path] + list(args),
                            {"TOK_WASM_FORCE_FALLBACK": "1"}))
    for eng, cmd, env in engines:
        r = run(cmd, cwd=cwd, env=env)
        # host argv[0] is the wasm path; native argv[0] is the
        # elf path: only the args case prints them, normalised
        # there by printing nargs/arg(1..) only.
        check(f"{name}/{eng}",
              (r.stdout, r.returncode) == want,
              f"got {(r.stdout, r.returncode)!r} want {want!r} "
              f"stderr={r.stderr[:200]!r}")

# big kernels skip the interpreter fallback: identical
# observables there are proven on the small cases, and a
# 1e6-iteration loop in the interpreter is minutes, not signal
NO_FALLBACK = {"loopsum", "sieve", "matmul", "mandel"}
for name, src in CASES:
    run_case(name, src, fallback=name not in NO_FALLBACK)

# examples, run from the repo root (errors.tok reads a file)
for f in sorted(os.listdir(os.path.join(ROOT, "examples"))):
    if f.endswith(".tok"):
        name = "example-" + f[:-4]
        src = open(os.path.join(ROOT, "examples", f)).read()
        run_case(name, src, fallback=(f != "bench.tok"))

# args + files, in a scratch cwd
file_src = ('fn main() !io { print(nargs()); print(" ");'
            ' print(arg(1)); print(" "); print(arg(2));'
            ' print(" "); print(len(arg(9))); print("\\n");'
            ' okw := writefile("out.txt", "tok-wasm\\n");'
            ' print(okw); print(" ");'
            ' print(readfile("out.txt"));'
            ' print(match tryreadfile("out.txt") {'
            '   Ok(d) => len(d), Err(e) => 0 - e });'
            ' print(" ");'
            ' print(match tryreadfile("nope-xyz.txt") {'
            '   Ok(d) => len(d), Err(e) => e });'
            ' print("\\n") }')
run_case("args-files", file_src, args=("hello", "world"),
         cwd=TMP)

# extern fn: native links a C host, wasm imports env.host_*
extern_src = ("extern fn host_add(a:i64, b:i64) -> i64\n"
              "extern fn host_scale(x:f64, k:i64) -> f64\n"
              'fn main() !io { print(host_add(40, 2));'
              ' print(" "); print(host_scale(1.5, 4));'
              ' print("\\n") }')
ext_path = os.path.join(TMP, "extern.tok")
open(ext_path, "w").write(extern_src + "\n")
open(os.path.join(TMP, "host.c"), "w").write(
    "long host_add(long a, long b) { return a + b; }\n"
    "double host_scale(double x, long k) { return x * k; }\n")
r = run([sys.executable, os.path.join(ROOT, "tokc.py"), ext_path,
         "--target", "x86_64", "-o",
         os.path.join(TMP, "extern-native")])
ok = r.returncode == 0
if ok:
    r = run(["clang", os.path.join(TMP, "extern-native.s"),
             os.path.join(TMP, "host.c"), "-o",
             os.path.join(TMP, "extern-native.elf")])
    ok = r.returncode == 0
check("extern/native-compile", ok, r.stderr[:300])
ext_wasm = os.path.join(TMP, "extern.wasm")
r = run([sys.executable, os.path.join(ROOT, "tokc.py"), ext_path,
         "--target", "wasm", "-o", ext_wasm])
check("extern/wasm-compile", r.returncode == 0, r.stderr)
if TOKC_TOK:
    ext2 = os.path.join(TMP, "extern-tok.wasm")
    r = run([TOKC_TOK, ext_path, "--target", "wasm", "-o", ext2])
    check("extern/byte-parity",
          r.returncode == 0
          and open(ext_wasm, "rb").read() == open(ext2, "rb").read(),
          r.stderr[:200])
native = run([os.path.join(TMP, "extern-native.elf")])
for eng, cmd in (("node", ["node", os.path.join(
                    ROOT, "tests", "wasm_host.js"), ext_wasm]),
                 ("tok-jit", [TOKJS, os.path.join(
                    ROOT, "tests", "wasm_host.js"), ext_wasm])):
    if eng == "tok-jit" and not os.path.exists(TOKJS):
        continue
    r = run(cmd)
    check("extern/" + eng,
          (r.stdout, r.returncode)
          == (native.stdout, native.returncode),
          f"got {(r.stdout, r.returncode)!r} "
          f"want {(native.stdout, native.returncode)!r}")

# traps: trap message on stdout (as native) + nonzero exit
for name, src, msg in TRAP_CASES:
    wasm_path = compile_case(name, src)
    if wasm_path is None:
        continue
    native = run([os.path.join(TMP, name + "-native.elf")])
    check(name + "/native-trap",
          msg in native.stdout and native.returncode != 0,
          f"rc={native.returncode} stdout={native.stdout!r}")
    for eng, cmd in (("node", ["node", os.path.join(
                        ROOT, "tests", "wasm_host.js"), wasm_path]),
                     ("tok-jit", [TOKJS, os.path.join(
                        ROOT, "tests", "wasm_host.js"), wasm_path])):
        if eng == "tok-jit" and not os.path.exists(TOKJS):
            continue
        r = run(cmd)
        check(f"{name}/{eng}",
              msg in r.stdout and r.returncode != 0
              and r.stdout == native.stdout,
              f"rc={r.returncode} stdout={r.stdout!r} "
              f"stderr={r.stderr[:200]!r}")

# --lib exports: tok_init idempotent, export fns, BigInt words
lib_src = ("counter := 41\n"
           "export fn bump() -> i64 { counter += 1;"
           " ret counter }\n"
           "export fn add(a:i64, b:i64) -> i64 { ret a + b }\n"
           "export fn sum_bytes(xs:[]u8) -> i64 { s := 0;"
           " for x in xs { s += i64(x) } ret s }\n"
           "export fn scale(x:f64, k:i32) -> f64 {"
           " ret x * f64(k) }\n")
lib_path = os.path.join(TMP, "lib.tok")
open(lib_path, "w").write(lib_src)
lib_wasm = os.path.join(TMP, "lib.wasm")
r = run([sys.executable, os.path.join(ROOT, "tokc.py"), lib_path,
         "--target", "wasm", "--lib", "-o", lib_wasm])
check("lib/compile", r.returncode == 0, r.stderr)
if TOKC_TOK:
    lib2 = os.path.join(TMP, "lib-tok.wasm")
    r = run([TOKC_TOK, lib_path, "--target", "wasm", "--lib",
             "-o", lib2])
    check("lib/byte-parity",
          r.returncode == 0
          and open(lib_wasm, "rb").read() == open(lib2, "rb").read(),
          r.stderr[:200])
lib_js = os.path.join(TMP, "lib_check.js")
open(lib_js, "w").write("""
var fs = require("fs");
var host = require(%r).makeHost(["lib"]);
var bytes = new Uint8Array(fs.readFileSync(%r));
var inst = new WebAssembly.Instance(
  new WebAssembly.Module(bytes), { env: host.env });
host.memory = inst.exports.memory;
var ex = inst.exports;
console.log("init", ex.tok_init(), ex.tok_init());
console.log("bump", ex.bump(), ex.bump());
console.log("add", ex.add(40n, 2n));
var mem = new Uint8Array(ex.memory.buffer);
mem.set([104, 105], 8192);
console.log("sum", ex.sum_bytes(8192n, 2n));
console.log("scale", ex.scale(1.5, 4n));
console.log("exports", Object.keys(ex).sort().join(","));
""" % (os.path.join(ROOT, "tests", "wasm_host.js"), lib_wasm))
want_lib = ("init 0n 0n\nbump 42n 43n\nadd 42n\nsum 209n\n"
            "scale 6\n"
            "exports add,bump,memory,scale,sum_bytes,tok_init\n")
for eng, cmd in (("node", ["node", lib_js]),
                 ("tok-jit", [TOKJS, lib_js])):
    if eng == "tok-jit" and not os.path.exists(TOKJS):
        continue
    r = run(cmd)
    check("lib/" + eng, r.stdout == want_lib,
          f"got {r.stdout!r} stderr={r.stderr[:200]!r}")

# compile errors specific to wasm
ERR_CASES = [
    ("arena-too-big", 'fn main() !io { print("x") }',
     ["--arena-mib", "2048"], "wasm32"),
    ("export-memory", "export fn memory() -> i64 { ret 1 }",
     ["--lib"], "clashes"),
    ("extern-clash", "extern fn __tok_write(a:i64) -> i64\n"
                     'fn main() !io { print(__tok_write(1)) }',
     [], "clashes"),
]
for name, src, extra, needle in ERR_CASES:
    p = os.path.join(TMP, name + ".tok")
    open(p, "w").write(src + "\n")
    r = run([sys.executable, os.path.join(ROOT, "tokc.py"), p,
             "--target", "wasm"] + extra
            + ["-o", os.path.join(TMP, name + ".wasm")])
    check("err/" + name,
          r.returncode != 0 and needle in r.stderr,
          f"rc={r.returncode} stderr={r.stderr[:200]!r}")
    if TOKC_TOK:
        r = run([TOKC_TOK, p, "--target", "wasm"] + extra
                + ["-o", os.path.join(TMP, name + "-tok.wasm")])
        check("err-tok/" + name,
              r.returncode != 0 and needle in r.stderr,
              f"rc={r.returncode} stderr={r.stderr[:200]!r}")

# bench sieve kernel (2M flags) + tokc.wasm self-compile
# under the tok-wasm JIT: both were blocked by the ~1 MiB
# memory.grow trap (sieve) / code-too-big deopt into the
# interpreter then the same trap (tokc.wasm, ~39 MiB
# memory). Skipped in --quick (tokc self-compile is ~30 s
# under the JIT, mostly JS-side validate).
if not QUICK and os.path.exists(TOKJS):
    host_js = os.path.join(ROOT, "tests", "wasm_host.js")
    sieve_wasm = os.path.join(TMP, "bench-sieve.wasm")
    r = run([sys.executable, os.path.join(ROOT, "tokc.py"),
             os.path.join(ROOT, "bench", "sieve.tok"),
             "--target", "wasm", "-o", sieve_wasm])
    check("bench-sieve/compile", r.returncode == 0,
          r.stderr[:200])
    for eng, cmd in (("node", ["node", host_js, sieve_wasm]),
                     ("tok-jit", [TOKJS, host_js, sieve_wasm])):
        r = run(cmd, timeout=180)
        check("bench-sieve/" + eng,
              r.stdout == "148933\n" and r.returncode == 0,
              f"got {(r.stdout, r.returncode)!r} "
              f"stderr={r.stderr[:200]!r}")
    tokc_wasm = os.path.join(TMP, "tokc.wasm")
    r = run([sys.executable, os.path.join(ROOT, "tokc.py"),
             os.path.join(ROOT, "tokc.tok"),
             "--target", "wasm", "-o", tokc_wasm],
            timeout=180)
    check("tokc-wasm/compile", r.returncode == 0,
          r.stderr[:200])
    if r.returncode == 0:
        out_wasm = os.path.join(TMP, "tokc-self.wasm")
        r = run([TOKJS, host_js, tokc_wasm, "--target",
                 "wasm", "-o", out_wasm,
                 os.path.join(ROOT, "tokc.tok")],
                timeout=300)
        same = (os.path.exists(out_wasm) and
                open(out_wasm, "rb").read() ==
                open(tokc_wasm, "rb").read())
        check("tokc-wasm/tok-jit-self-compile",
              r.returncode == 0 and same,
              f"rc={r.returncode} identical={same} "
              f"stdout={r.stdout[:200]!r} "
              f"stderr={r.stderr[:200]!r}")

print(f"{passed} passed, {failed} failed")
for f in failures:
    print("FAIL", f)
sys.exit(1 if failed else 0)
