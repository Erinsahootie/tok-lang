#!/usr/bin/env python3
"""Platform cross-compile proof: Windows x86-64, macOS x86-64,
macOS arm64.

Every example is compiled by tokc.py for each new target,
assembled and linked (clang + lld-link / ld64.lld with generated
import stubs), and the result checked for the right executable
format (PE32+ / Mach-O, arm64 ad-hoc code signature present).
Extern-fn and host-builtin programs are cross-linked too, and the
self-hosted compiler (built here) must emit Windows/macOS x86-64
assembly that also assembles and links.

Honest scope: this proves cross-assembly and linking in a Linux
sandbox. Nothing here runs on real Windows or macOS hardware;
that proof is still owed (see README target matrix).

Run: python3 tests/run_platform.py
"""
import os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import tokc

ROOT = os.path.join(os.path.dirname(__file__), "..")
TMP = tempfile.mkdtemp(prefix="tok-platform-")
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

def is_pe(path):
    d = open(path, "rb").read()
    if d[:2] != b"MZ": return False
    off = int.from_bytes(d[0x3c:0x40], "little")
    return d[off:off+4] == b"PE\0\0" and \
        int.from_bytes(d[off+4:off+6], "little") == 0x8664

def is_macho(path, arm=False):
    d = open(path, "rb").read()
    if d[:4] != b"\xcf\xfa\xed\xfe": return False
    cpu = int.from_bytes(d[4:8], "little")
    return cpu == (0x0100000c if arm else 0x01000007)

def has_codesig(path):
    d = open(path, "rb").read()
    ncmds = int.from_bytes(d[16:20], "little")
    off = 32
    for _ in range(ncmds):
        cmd, size = int.from_bytes(d[off:off+4], "little"), \
            int.from_bytes(d[off+4:off+8], "little")
        if cmd == 0x1d: return True  # LC_CODE_SIGNATURE
        off += size
    return False

TARGETS = ["x86_64-windows", "x86_64-macos", "arm64-macos"]
EXAMPLES = ["hello", "fib", "fizzbuzz", "primes", "strings",
            "structs", "bench"]

def cross_build(src_text, target, tag, opt=True):
    asm = tokc.compile_source(src_text, target, opt=opt)
    base = os.path.join(TMP, tag)
    open(base + ".s", "w").write(asm)
    exe = base + (".exe" if target == "x86_64-windows" else "")
    tokc.build_exe(base + ".s", exe, target)
    return exe

for target in TARGETS:
    for name in EXAMPLES:
        src = open(os.path.join(ROOT, "examples", name + ".tok")).read()
        for opt in (True, False):
            tag = f"{name}-{target}-{'opt' if opt else 'noopt'}"
            try:
                exe = cross_build(src, target, tag, opt)
                ok = is_pe(exe) if target == "x86_64-windows" else \
                    is_macho(exe, arm=target == "arm64-macos")
                if target == "arm64-macos":
                    ok = ok and has_codesig(exe)
                check(f"example/{tag}", ok, "wrong executable format")
            except Exception as ex:
                check(f"example/{tag}", False, str(ex)[:300])

# host builtins: args, files, eprint, exit — cross-link per target
HOST = """
fn main() !io {
  print(nargs())
  print(arg(0))
  ok := writefile("out.txt", "data\\n")
  print(ok)
  print(readfile("out.txt"))
  eprint("err\\n")
}
"""
for target in TARGETS:
    try:
        exe = cross_build(HOST, target, f"host-{target}")
        check(f"host-builtins/{target}", os.path.getsize(exe) > 0)
    except Exception as ex:
        check(f"host-builtins/{target}", False, str(ex)[:300])

# extern fn per platform ABI
EXT_SYSV = """
extern fn abs(x:i32) -> i32
extern fn printf(fmt:i64, x:i64) -> i32 !io
fn main() !io {
  fmt := "abs=%ld\\n\\0"
  printf(addr(fmt), i64(abs(-42)))
}
"""
EXT_WIN = """
extern fn abs(x:i32) -> i32
extern fn GetTickCount() -> i32 !io
extern fn wide(a:i64,b:i64,c:i64,d:i64,e:i64,f:i64) -> i64 !io
fn main() !io {
  print(abs(-7))
  print(GetTickCount())
}
"""
EXT_ARM = """
extern fn abs(x:i32) -> i32
fn main() !io { print(abs(-42)); print("\\n") }
"""
for target, src in (("x86_64-macos", EXT_SYSV),
                    ("x86_64-windows", EXT_WIN),
                    ("arm64-macos", EXT_ARM)):
    try:
        exe = cross_build(src, target, f"extern-{target}")
        check(f"extern/{target}", os.path.getsize(exe) > 0)
    except Exception as ex:
        check(f"extern/{target}", False, str(ex)[:300])

# self-hosted compiler emits Windows/macOS x86-64 assembly that
# assembles and links (arm64-macos is tokc.py only, by design)
a_elf = os.path.join(TMP, "A.elf")
r = run([sys.executable, os.path.join(ROOT, "tokc.py"),
         os.path.join(ROOT, "tokc.tok"), "--target", "x86_64",
         "--exe", "-o", a_elf])
check("selfhost/stage0", r.returncode == 0, r.stderr[-300:])
if r.returncode == 0:
    for target in ("x86_64-windows", "x86_64-macos"):
        for name in ("hello", "structs"):
            asm = os.path.join(TMP, f"self-{name}-{target}.s")
            r = run([a_elf, os.path.join(ROOT, "examples",
                                         name + ".tok"),
                     "--target", target, "-o", asm])
            ok = r.returncode == 0
            if ok:
                exe = asm + (".exe" if "windows" in target else ".bin")
                try:
                    tokc.build_exe(asm, exe, target)
                    ok = is_pe(exe) if "windows" in target \
                        else is_macho(exe)
                except Exception as ex:
                    ok = False; r = type("R", (), {"stderr": str(ex)})()
            check(f"selfhost/{name}/{target}", ok, r.stderr[-300:])

print(f"{passed} passed, {failed} failed")
for f in failures: print("FAIL", f)
sys.exit(1 if failed else 0)
