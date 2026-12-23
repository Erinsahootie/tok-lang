#!/usr/bin/env python3
"""Differential suite for --target wasm-wasi (docs/WASM.md).

Same Tok programs run native x86-64 and as WASI modules
under Node's wasi_snapshot_preview1 (tests/wasm_wasi_host.js);
stdout+stderr+exit must agree. If TOK_WASM_TOKC points at a
self-hosted tokc binary, its wasm-wasi bytes must also be
identical to tokc.py's. File cases run in a fresh preopen dir
per run, so writefile/readfile roundtrips are real.

Run: python3 tests/run_wasi.py
"""
import os, subprocess, sys, tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOKCTOK = os.environ.get("TOK_WASM_TOKC", "")
passed = failed = 0
failures = []

def check(name, cond, detail=""):
    global passed, failed
    if cond: passed += 1
    else:
        failed += 1
        failures.append(f"{name}: {detail}")

def run(cmd, cwd, env=None):
    e = dict(os.environ)
    if env: e.update(env)
    return subprocess.run(cmd, capture_output=True, text=True,
                          cwd=cwd, env=e, timeout=60)

CASES = [
    ("hello", 'fn main() !io { print("hello from tok\\n") }', []),
    ("int-float", 'fn main() !io { print(42); print(" ");'
                  ' print(3.75); print(" "); print(1_000.5);'
                  ' print(" "); print(2.5e3); print(" ");'
                  ' print(0.3); print("\\n") }', []),
    ("args", 'fn main() !io { print(nargs()); print(" ");'
             ' print(arg(1)); print(" "); print(arg(2));'
             ' print(" "); print(len(arg(9))); print("\\n") }',
     ["hello", "world"]),
    ("files", 'fn main() !io {'
              ' ok := writefile("out.txt", "tok-wasi")'
              ' print(ok); print(" "); print(readfile("out.txt"));'
              ' print("\\n");'
              ' match tryreadfile("nope.txt") {'
              '   Ok(s) => print(len(s))'
              '   Err(c) => print(c) }'
              ' print("\\n") }', []),
    ("eprint-exit", 'fn main() -> i64 !io { eprint("oops\\n");'
                    ' print("done\\n"); ret 3 }', []),
    ("trap", 'fn main() !io { xs := alloc(u8, 2);'
             ' print(xs[5]) }', []),
]

tmp = tempfile.mkdtemp(prefix="tok-wasi-")
for name, src, args in CASES:
    tok = os.path.join(tmp, name + ".tok")
    open(tok, "w").write(src + "\n")
    # native
    ndir = os.path.join(tmp, name + "-native"); os.mkdir(ndir)
    exe = os.path.join(tmp, name)
    r = run([sys.executable, os.path.join(ROOT, "tokc.py"), tok,
             "--target", "x86_64", "--exe", "-o", exe], ROOT)
    check(name + "/native-build", r.returncode == 0, r.stderr)
    nat = run([exe + ".elf"] + args, ndir)
    # wasi (tokc.py)
    wdir = os.path.join(tmp, name + "-wasi"); os.mkdir(wdir)
    wasm = os.path.join(tmp, name + ".wasm")
    r = run([sys.executable, os.path.join(ROOT, "tokc.py"), tok,
             "--target", "wasm-wasi", "-o", wasm], ROOT)
    check(name + "/wasi-build", r.returncode == 0, r.stderr)
    was = run(["node", "--no-warnings", os.path.join(ROOT, "tests",
                                    "wasm_wasi_host.js"),
               wasm] + args, wdir,
              {"TOK_WASI_PREOPEN": wdir})
    check(name + "/agree",
          (nat.stdout, nat.stderr, nat.returncode) ==
          (was.stdout, was.stderr, was.returncode),
          f"native={nat.stdout!r},{nat.stderr!r},{nat.returncode} "
          f"wasi={was.stdout!r},{was.stderr!r},{was.returncode}")
    if TOKCTOK:
        wasm2 = os.path.join(tmp, name + "-tok.wasm")
        r = run([TOKCTOK, tok, "--target", "wasm-wasi",
                 "-o", wasm2], ROOT)
        same = r.returncode == 0 and \
            open(wasm, "rb").read() == open(wasm2, "rb").read()
        check(name + "/byte-parity", same, r.stderr)

# chip8 example: emulator in Tok, identical native vs WASI
chip = os.path.join(ROOT, "examples", "chip8.tok")
exe = os.path.join(tmp, "chip8")
run([sys.executable, os.path.join(ROOT, "tokc.py"), chip,
     "--target", "x86_64", "--exe", "-o", exe], ROOT)
nat = run([exe + ".elf"], tmp)
wasm = os.path.join(tmp, "chip8.wasm")
run([sys.executable, os.path.join(ROOT, "tokc.py"), chip,
     "--target", "wasm-wasi", "-o", wasm], ROOT)
was = run(["node", "--no-warnings", os.path.join(ROOT, "tests",
                                "wasm_wasi_host.js"), wasm], tmp)
check("chip8/agree",
      (nat.stdout, nat.returncode) == (was.stdout, was.returncode)
      and "chip8 v0=70" in was.stdout,
      f"native={nat.stdout!r} wasi={was.stdout!r}")
if TOKCTOK:
    wasm2 = os.path.join(tmp, "chip8-tok.wasm")
    r = run([TOKCTOK, chip, "--target", "wasm-wasi",
             "-o", wasm2], ROOT)
    check("chip8/byte-parity",
          r.returncode == 0 and
          open(wasm, "rb").read() == open(wasm2, "rb").read(),
          r.stderr)

print(f"wasi: {passed} passed, {failed} failed")
for f in failures: print("FAIL", f)
sys.exit(1 if failed else 0)
