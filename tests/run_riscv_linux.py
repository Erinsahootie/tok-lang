#!/usr/bin/env python3
"""riscv64-linux target tests.

Builds static (no-extern) Tok programs for riscv64-linux with
both compilers and executes them: qemu-riscv64 if available,
else the bundled RV64IMFDC Linux user-mode emulator
(rv64_linux_emu.py). The runner
used is printed; emu proof is weaker than qemu and the docs
say so. Extern-fn programs need a RISC-V Linux libc to link
(musl cross) and are shape-checked here (C entry main, no
privileged csrs, saved sp/ra), not executed.
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.dirname(__file__))
TMP = tempfile.mkdtemp(prefix="tok-rvlinux-")
QEMU = shutil.which("qemu-riscv64") or shutil.which("qemu-riscv64-static")
passed = failed = 0
failures = []

def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        failures.append(f"{name}: {detail}")

def run(cmd, timeout=120, cwd=None):
    return subprocess.run(cmd, capture_output=True, text=True,
                          timeout=timeout, cwd=cwd)

def run_elf(elf, args=(), cwd=None):
    if QEMU:
        r = run([QEMU, elf, *args], cwd=cwd)
        return r.returncode, r.stdout, r.stderr
    from rv64_linux_emu import run_elf as emu_run
    code, out, err, _n = emu_run(elf, [elf, *args], cwd=cwd)
    return code, out.decode(), err.decode()

print(f"runner: {QEMU or 'bundled rv64_linux_emu (no qemu found)'}")

# ---- stage A compiler (tokc.tok via tokc.py) for parity checks
a_elf = os.path.join(TMP, "tokcA.elf")
r = run([sys.executable, os.path.join(ROOT, "tokc.py"),
         os.path.join(ROOT, "tokc.tok"), "--target", "x86_64",
         "--exe", "-o", a_elf[:-4]])
check("stageA-builds", r.returncode == 0, r.stderr)

def build(src_path, name, compiler="py", opt=True, lib=False):
    base = os.path.join(TMP, name)
    if compiler == "py":
        cmd = [sys.executable, os.path.join(ROOT, "tokc.py"),
               src_path, "--target", "riscv64-linux", "-o", base]
        if not lib:
            cmd.append("--exe")
    else:
        cmd = [a_elf, src_path, "--target", "riscv64-linux",
               "-o", base + ".s"]
    if lib:
        cmd.append("--lib")
    if not opt:
        cmd.append("--no-opt")
    r = run(cmd)
    if r.returncode != 0:
        return None, r
    if compiler == "tok" and not lib:
        # assemble+link the self-hosted compiler's output the
        # same way tokc.py --exe does for no-extern programs
        obj = base + ".s.o"
        r = run(["clang", "--target=riscv64-unknown-linux-musl",
                 "-march=rv64imfd", "-mabi=lp64d", "-c",
                 base + ".s", "-o", obj])
        if r.returncode != 0:
            return None, r
        r = run(["ld.lld", "-static", "-e", "_start", obj,
                 "-o", base + ".elf"])
        if r.returncode != 0:
            return None, r
    return base, r

# ---- examples execute, both compilers, opt + no-opt
EXPECTED = {
    "hello": "hello from tok\n",
    "fib": None, "fizzbuzz": None, "primes": None,
    "strings": None, "structs": "home 7 21\n",
    "floats": None, "errors": None,
    "closures": "clicks=1\nclicks=3\n16 6\n115\n",
    "nested-slices": "edsger 3\n15\nhi ell\n",
    "empty-slices": "0 0 true true 0 2\n",
}
for name in EXPECTED:
    src = os.path.join(ROOT, "examples", name + ".tok")
    outs = {}
    for compiler in ("py", "tok"):
        for opt in (True, False):
            tag = f"{name}-{compiler}-{'opt' if opt else 'noopt'}"
            base, r = build(src, tag, compiler, opt)
            check(f"build/{tag}", base is not None, r.stderr)
            if base is None:
                continue
            code, out, err = run_elf(base + ".elf", cwd=TMP)
            outs[tag] = (code, out)
            check(f"run/{tag}", code == 0, f"exit {code} err {err!r}")
            if EXPECTED[name] is not None:
                check(f"out/{tag}", out == EXPECTED[name],
                      f"{out!r}")
    vals = set(outs.values())
    check(f"agree/{name}", len(vals) == 1, str(outs))

# ---- probe: argv, files, eprint, floats, exit code
probe = os.path.join(TMP, "probe.tok")
open(probe, "w").write(
    'fn main() -> i64 !io {\n'
    '  print("nargs="); print(nargs()); print(" arg1=")\n'
    '  print(arg(1)); print("\\n")\n'
    '  print(0 - 9223372036854775807 - 1); print(" ")\n'
    '  print(3.75); print("\\n")\n'
    '  eprint("to-stderr\\n")\n'
    '  print(writefile("probe-out.txt", "file-body-42"))\n'
    '  print("\\n")\n'
    '  data := readfile("probe-out.txt")\n'
    '  print(data); print(" "); print(len(data)); print("\\n")\n'
    '  match tryreadfile("no-such-file-xyz") {\n'
    '    Ok(v) => { print("unexpected\\n") }\n'
    '    Err(e) => { print("err="); print(e); print("\\n") }\n'
    '  }\n'
    '  ret 7\n'
    '}\n')
for compiler in ("py", "tok"):
    base, r = build(probe, f"probe-{compiler}", compiler)
    check(f"build/probe-{compiler}", base is not None, r.stderr)
    if base:
        code, out, err = run_elf(base + ".elf", ["hello-arg"],
                                 cwd=TMP)
        check(f"probe/{compiler}",
              code == 7 and err == "to-stderr\n" and out ==
              "nargs=2 arg1=hello-arg\n"
              "-9223372036854775808 3.75\n"
              "true\nfile-body-42 12\nerr=1\n",
              f"exit {code} out {out!r} err {err!r}")

# ---- `_` float literals (incl. before `.`/`e`) print via
# ---- the prelude and assemble (no verbatim `.double 1_e5`);
# ---- `0x` with no digits is a clean error, both compilers
float_us = os.path.join(TMP, "float-underscore.tok")
open(float_us, "w").write(
    'fn main() !io { print(1_e5); print(" "); print(1_.5);'
    ' print(" "); print(1_000.5); print("\\n") }')
for compiler in ("py", "tok"):
    base, r = build(float_us, f"float-us-{compiler}", compiler)
    check(f"build/float-underscore/{compiler}",
          base is not None, r.stderr)
    if base:
        code, out, err = run_elf(base + ".elf", cwd=TMP)
        check(f"float-underscore/{compiler}",
              code == 0 and out == "100000.0 1.5 1000.5\n",
              f"exit {code} out {out!r} err {err!r}")
hex_bare = os.path.join(TMP, "hex-bare.tok")
open(hex_bare, "w").write("fn main() !io { print(0x__) }")
for compiler in ("py", "tok"):
    base, r = build(hex_bare, f"hex-bare-{compiler}", compiler)
    check(f"err/hex-no-digits/{compiler}",
          base is None and
          "hex literal needs at least one digit" in r.stderr,
          f"base={base} stderr={r.stderr!r}")

# ---- traps exit 1 with message, not ebreak
for name, src, msg in (
        ("bounds", "fn main() !io { xs := alloc(i64, 2); "
                   "print(xs[5]) }",
         "trap: index out of bounds\n"),
        ("div0", "fn main() !io { x := 0; print(1 / x) }",
         "trap: division by zero\n")):
    p = os.path.join(TMP, name + ".tok")
    open(p, "w").write(src)
    base, r = build(p, "trap-" + name)
    check(f"build/trap-{name}", base is not None, r.stderr)
    if base:
        code, out, err = run_elf(base + ".elf", cwd=TMP)
        check(f"trap/{name}", code == 1 and out == msg,
              f"exit {code} out {out!r}")

# ---- bare `ret` in void main exits 0, both compilers,
# ---- opt + no-opt (Claude corpus find 2026-12-20: void
# ---- zeroing sat before the return label, bare ret skipped
# ---- it, stale a0 became the exit code). R4 poisons a0 first.
for name, src, want in (
        ("r1", 'fn main() !io { print("ok\\n"); ret }', "ok\n"),
        ("r2", 'fn main() !io { x := 3;'
               ' if x > 2 { print("early\\n"); ret }'
               ' print("late\\n") }', "early\n"),
        ("r3", 'fn main() !io { for i in 0..10 {'
               ' if i == 4 { print(i); print("\\n"); ret } }'
               ' print("none\\n") }', "4\n"),
        ("r4", "fn f() -> i64 { ret 42 }"
               ' fn main() !io { x := f(); print("ok\\n"); ret }',
         "ok\n")):
    p = os.path.join(TMP, "retvoid-" + name + ".tok")
    open(p, "w").write(src)
    for compiler in ("py", "tok"):
        for opt in (True, False):
            tag = (f"retvoid-{name}-{compiler}-"
                   f"{'opt' if opt else 'noopt'}")
            base, r = build(p, tag, compiler, opt)
            check(f"build/{tag}", base is not None, r.stderr)
            if base:
                code, out, err = run_elf(base + ".elf", cwd=TMP)
                check(f"run/{tag}", code == 0 and out == want,
                      f"exit {code} out {out!r} err {err!r}")

# ---- BCE invalidation, both compilers, opt + no-opt (Gemini
# ---- corpus batch 3, 149/150/160, 2026-12-20: assigning or
# ---- shadowing the loop variable/slice in the body must keep
# ---- the bounds check; opt used to read out of bounds where
# ---- --no-opt trapped)
for name, src in (
        ("mutvar", "fn main() !io { xs := [10,20,30]; s := 0;"
                   " for i in 0..len(xs) { i += 5; s += xs[i] }"
                   " print(s) }"),
        ("reslice", "fn main() !io { xs := [10,20,30,40]; s := 0;"
                    " for i in 0..len(xs) {"
                    " if i == 2 { xs = [99] } s += xs[i] }"
                    " print(s) }"),
        ("shadow", "fn main() !io { xs := [5,10,15]; s := 0;"
                   " for i in 0..len(xs) {"
                   " if true { i := 99; s += xs[i] } }"
                   " print(s) }")):
    p = os.path.join(TMP, "bce-" + name + ".tok")
    open(p, "w").write(src)
    for compiler in ("py", "tok"):
        for opt in (True, False):
            tag = (f"bce-{name}-{compiler}-"
                   f"{'opt' if opt else 'noopt'}")
            base, r = build(p, tag, compiler, opt)
            check(f"build/{tag}", base is not None, r.stderr)
            if base:
                code, out, err = run_elf(base + ".elf", cwd=TMP)
                check(f"run/{tag}",
                      code == 1 and
                      out == "trap: index out of bounds\n",
                      f"exit {code} out {out!r} err {err!r}")

# ---- <=8B aggregate by value, both compilers, opt + no-opt
# ---- (Gemini corpus batch 4, 212, 2026-12-20: the callee
# ---- spilled both register words of a <=16B aggregate into
# ---- an 8B param slot; the second word overwrote saved s0,
# ---- so caller locals read as 0 / len(xs) trapped. Frame
# ---- aggregate slots are 16B minimum now.)
for name, src, want in (
        ("212", "struct Cell { v:i64 }\n"
                "fn mutate_copy(c:Cell) -> i64 {"
                " c.v = 999; ret c.v }\n"
                "fn main() !io { a := Cell{v:1}; b := a;"
                " b.v = 2; xs := [Cell{v:3}];"
                " for item in xs { item.v = 888 }"
                " t := mutate_copy(a);"
                ' if t != 999 { print("bad") }'
                ' print(a.v); print(","); print(b.v);'
                ' print(","); print(xs[0].v) }', "1,2,3"),
        ("agg4", "struct Cell { v:i32 }\n"
                 "fn f(c:Cell) -> i64 { ret i64(c.v) }\n"
                 "fn main() !io { a := Cell{v:1};"
                 " b := Cell{v:2}; t := f(a);"
                 ' print(a.v); print(","); print(b.v);'
                 ' print(","); print(t) }', "1,2,1"),
        ("agg8ret", "struct Cell { v:i64 }\n"
                    "fn make() -> Cell { ret Cell{v:5} }\n"
                    "fn take(c:Cell) -> Cell {"
                    " c.v += 1; ret c }\n"
                    "fn main() !io { a := Cell{v:1};"
                    " b := take(make());"
                    ' print(a.v); print(","); print(b.v) }',
         "1,6")):
    p = os.path.join(TMP, "agg8-" + name + ".tok")
    open(p, "w").write(src)
    for compiler in ("py", "tok"):
        for opt in (True, False):
            tag = (f"agg8-{name}-{compiler}-"
                   f"{'opt' if opt else 'noopt'}")
            base, r = build(p, tag, compiler, opt)
            check(f"build/{tag}", base is not None, r.stderr)
            if base:
                code, out, err = run_elf(base + ".elf", cwd=TMP)
                check(f"run/{tag}",
                      code == 0 and out == want,
                      f"exit {code} out {out!r} err {err!r}")

# ---- asm shape: extern -> C main, no csrs; lib -> no entry;
# ---- bare riscv64 unchanged (csrs + UART + ebreak)
ext = os.path.join(TMP, "ext.tok")
open(ext, "w").write(
    "extern fn getpid() -> i32 !io\n"
    "extern fn cos(x:f64) -> f64 !io\n"
    "fn main() -> i64 !io { print(i64(getpid())); "
    "print(cos(0.0)); ret 0 }\n")
for compiler in ("py", "tok"):
    base, r = build(ext, f"ext-{compiler}", compiler)
    # py --exe without a riscv libc fails at link, asm still written
    asm = open(os.path.join(TMP, f"ext-{compiler}.s")).read()
    check(f"extern-main/{compiler}",
          "\n.globl main\n" in asm and "\nmain:\n" in asm
          and "__ext_saved_sp" in asm and "csrs" not in asm
          and "_start:" not in asm, asm[:200])

lib = os.path.join(TMP, "lib.tok")
open(lib, "w").write(
    "export fn bump(x:i64) -> i64 { ret x + 1 }\n")
for compiler in ("py", "tok"):
    base, r = build(lib, f"lib-{compiler}", compiler, lib=True)
    asm = open(os.path.join(TMP, f"lib-{compiler}.s")).read()
    check(f"lib/{compiler}",
          ".globl tok_init" in asm and ".globl bump" in asm
          and "csrs" not in asm and "_start:" not in asm
          and "\nmain:\n" not in asm, asm[:200])

r = run([sys.executable, os.path.join(ROOT, "tokc.py"),
         os.path.join(ROOT, "examples", "hello.tok"),
         "--target", "riscv64", "-o", os.path.join(TMP, "bare")])
bare = open(os.path.join(TMP, "bare.s")).read()
check("bare-unchanged-shape",
      "csrs mstatus" in bare and "0x10000000" in bare
      and "ebreak" in bare, bare[:200])

# ---- runtime text identical between the two compilers
def runtime_of(path):
    s = open(path).read()
    i = s.index("# runtime:")
    return s[i:s.index(".section .rodata", i)]
for name in ("hello", "ext"):
    py = runtime_of(os.path.join(TMP, f"{name}-py-opt.s")) \
        if name == "hello" else \
        runtime_of(os.path.join(TMP, "ext-py.s"))
    tok = runtime_of(os.path.join(TMP, f"{name}-tok-opt.s")) \
        if name == "hello" else \
        runtime_of(os.path.join(TMP, "ext-tok.s"))
    check(f"runtime-parity/{name}", py == tok,
          "runtime text differs between tokc.py and tokc.tok")

# ---- large frame (>2 KiB: 12-bit load/store offset overflow)
# ---- and far jumps: both were real codegen bugs found by the
# ---- tok-ui runtime build (frame ~2.6 KiB, text >2 MB)
big = os.path.join(TMP, "bigframe.tok")
lines = ["fn main() -> i64 !io {"]
for i in range(400):
    lines.append(f"  v{i} := {i}")
lines.append('  print(v0 + v199 + v399); print("\\n"); ret 0 }')
open(big, "w").write("\n".join(lines))
for compiler in ("py", "tok"):
    base, r = build(big, f"bigframe-{compiler}", compiler)
    check(f"build/bigframe-{compiler}", base is not None, r.stderr)
    if base:
        code, out, err = run_elf(base + ".elf", cwd=TMP)
        check(f"bigframe/{compiler}",
              code == 0 and out == "598\n",
              f"exit {code} out {out!r} err {err!r}")

print(f"riscv64-linux: {passed} passed, {failed} failed")
for f in failures:
    print("FAIL", f)
sys.exit(1 if failed else 0)
