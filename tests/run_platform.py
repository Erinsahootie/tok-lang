#!/usr/bin/env python3
"""Platform cross-compile proof: Windows x86-64, macOS x86-64,
macOS arm64.

Every example is compiled by tokc.py for each new target,
assembled and linked (clang + lld-link / ld64.lld with generated
import stubs), and the result checked for the right executable
format (PE32+ / Mach-O, arm64 ad-hoc code signature present).
Extern-fn and host-builtin programs are cross-linked too, and the
self-hosted compiler (built here) must emit Windows/macOS x86-64
and macOS arm64 assembly that also assembles and links.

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
            "structs", "bench", "closures"]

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

# bitwise/shift codegen cross-assembles on every target
BW = """
fn main() !io {
  x := 0x12345678
  y := ((x << 8) | (x >> 24)) & 0xffffffff
  y ^= ~0x0f0f
  y >>= 3
  print(y & 0xff)
  print("\\n")
}
"""
for target in TARGETS:
    for opt in (True, False):
        tag = f"bitwise-{target}-{'opt' if opt else 'noopt'}"
        try:
            exe = cross_build(BW, target, tag, opt)
            ok = is_pe(exe) if target == "x86_64-windows" else \
                is_macho(exe, arm=target == "arm64-macos")
            if target == "arm64-macos":
                ok = ok and has_codesig(exe)
            check(tag, ok, "wrong executable format")
        except Exception as ex:
            check(tag, False, str(ex)[:300])

# math builtins: stage-1 hardware + stage-2 libm (msvcrt /
# libSystem provide sin/pow) cross-assemble+link per target
MATH = """
fn main() !io {
  x := 2.0
  print(sqrt(x) + floor(x) + round(2.5) + fmin(x, 1.0))
  print(sin(x) + pow(x, 3.0) + hypot(3.0, 4.0))
  print("\\n")
}
"""
for target in TARGETS:
    for opt in (True, False):
        tag = f"math-{target}-{'opt' if opt else 'noopt'}"
        try:
            exe = cross_build(MATH, target, tag, opt)
            ok = is_pe(exe) if target == "x86_64-windows" else \
                is_macho(exe, arm=target == "arm64-macos")
            if target == "arm64-macos":
                ok = ok and has_codesig(exe)
            check(tag, ok, "wrong executable format")
        except Exception as ex:
            check(tag, False, str(ex)[:300])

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

# Regression: first real-Mac segfault. A source-annotation comment
# truncated at 90 chars ended in a backslash ("FAIL glob\"), and
# Mach-O's assembler spliced the next instruction into the comment,
# silently deleting the lea of the "*.o" slice. Asm comments must
# never contain a backslash. Also: x86_64-macos stat/dirent externs
# carry the $INODE64 symbol suffix; arm64-macos uses plain names.
REG = """
extern fn lstat(path:i64, buf:i64) -> i32 !io
extern fn readdir(d:i64) -> i64 !io
fn glob_match(a:[]u8, b:[]u8) -> bool { ret true }
fn main() -> i64 !io {
  fails := 0
  if !glob_match("*.o", "x.o") || glob_match("*.o", "x.rs") { fails += 1; eprint("FAIL glob\\n") }
  buf := alloc(u8, 8)
  fails += i64(lstat(addr(buf), addr(buf)))
  if readdir(0) == 0 { fails += 1 }
  ret fails
}
"""
for target, want, unwanted in (
        ("x86_64-macos", "call _lstat$INODE64", "call _lstat\n"),
        ("arm64-macos", "bl _lstat\n", "$INODE64")):
    try:
        asm = tokc.compile_source(REG, target, opt=False)
        bad = [l for l in asm.splitlines()
               if l.startswith("#") and "\\" in l]
        check(f"regression/comment-backslash/{target}", not bad,
              f"comment lines with backslash: {bad[:2]}")
        check(f"regression/inode64/{target}",
              want in asm and unwanted not in asm,
              f"want {want!r}, unwanted {unwanted!r}")
    except Exception as ex:
        check(f"regression/{target}", False, str(ex)[:300])

# self-hosted compiler emits Windows/macOS x86-64 and macOS
# arm64 assembly that assembles and links (both compilers emit
# arm64-macos; cross-built only, never run here)
a_elf = os.path.join(TMP, "A.elf")
r = run([sys.executable, os.path.join(ROOT, "tokc.py"),
         os.path.join(ROOT, "tokc.tok"), "--target", "x86_64",
         "--exe", "-o", a_elf])
check("selfhost/stage0", r.returncode == 0, r.stderr[-300:])
if r.returncode == 0:
    for target in ("x86_64-windows", "x86_64-macos",
                   "arm64-macos"):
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
                        else is_macho(
                            exe, arm=target == "arm64-macos")
                    if target == "arm64-macos":
                        ok = ok and has_codesig(exe)
                except Exception as ex:
                    ok = False; r = type("R", (), {"stderr": str(ex)})()
            check(f"selfhost/{name}/{target}", ok, r.stderr[-300:])
    # self-hosted compiler: same comment-backslash / $INODE64 rules
    reg_src = os.path.join(TMP, "reg.tok")
    open(reg_src, "w").write(REG)
    reg_asm = os.path.join(TMP, "reg-self.s")
    r = run([a_elf, reg_src, "--target", "x86_64-macos",
             "-o", reg_asm])
    if r.returncode == 0:
        asm = open(reg_asm).read()
        bad = [l for l in asm.splitlines()
               if l.startswith("#") and "\\" in l]
        check("regression/selfhost-comment-backslash", not bad,
              f"comment lines with backslash: {bad[:2]}")
        check("regression/selfhost-inode64",
              "call _lstat$INODE64" in asm and
              "call _readdir$INODE64" in asm)
    else:
        check("regression/selfhost", False, r.stderr[-300:])
    # self-hosted compiler, arm64-macos: plain _lstat (no
    # $INODE64), // comments, no backslash in comment lines
    reg_asm = os.path.join(TMP, "reg-self-arm64.s")
    r = run([a_elf, reg_src, "--target", "arm64-macos",
             "-o", reg_asm])
    if r.returncode == 0:
        asm = open(reg_asm).read()
        bad = [l for l in asm.splitlines()
               if (l.startswith("#") or l.startswith("//"))
               and "\\" in l]
        check("regression/selfhost-arm64-comment-backslash",
              not bad, f"comment lines with backslash: {bad[:2]}")
        check("regression/selfhost-arm64-inode64",
              "bl _lstat\n" in asm and "$INODE64" not in asm)
        exe = reg_asm + ".bin"
        try:
            tokc.build_exe(reg_asm, exe, "arm64-macos")
            check("selfhost/reg/arm64-macos",
                  is_macho(exe, arm=True) and has_codesig(exe))
        except Exception as ex:
            check("selfhost/reg/arm64-macos", False, str(ex)[:300])
    else:
        check("regression/selfhost-arm64", False, r.stderr[-300:])

# Regression: first real-Windows run (release run #4) --
# tokc.exe --version printed usage. __win_init compacts the
# command line in place; when the write pointer caught up with
# the read pointer (plain unquoted argv[0]), writing the token
# NUL overwrote the delimiter, and the end-of-string test that
# followed always fired: argv was truncated to one entry, so
# every Windows tool saw no arguments. The parser is x86-64
# code, so on a Linux host we can execute the real emitted
# Windows runtime with Win32 stubs (GetCommandLineA returns a
# fixed string; WriteFile/ExitProcess map to syscalls) and
# check nargs()/arg() end to end.
ARGTEST = """
fn main() !io {
  print(nargs())
  print("\\n")
  for i in 0..nargs() { print(arg(i)); print("|\\n") }
}
"""
WIN_STUBS = """
.section .text
.globl _start
_start: jmp tok_entry
GetCommandLineA: lea rax, [rip+.Lcmdline]
  ret
GetStdHandle: cmp rcx, -12
  je .Lh_err
  mov rax, 1
  ret
.Lh_err: mov rax, 2
  ret
WriteFile: push rbx
  mov rbx, r9
  mov rdi, rcx
  mov rsi, rdx
  mov rdx, r8
  mov rax, 1
  syscall
  mov [rbx], rax
  mov rax, 1
  pop rbx
  ret
ExitProcess: mov rdi, rcx
  mov rax, 60
  syscall
CreateFileA:
GetFileSizeEx:
ReadFile:
CloseHandle: xor rax, rax
  ret
.section .rodata
.Lcmdline: .byte %s
"""
if sys.platform.startswith("linux") and \
        run(["clang", "--version"]).returncode == 0:
    win_asm = tokc.compile_source(ARGTEST, "x86_64-windows")
    win_asm = win_asm.replace(".section .rdata",
                              ".section .rodata")
    cases = [
        (r".\tokc.exe --version",
         "2\n.\\tokc.exe|\n--version|\n"),
        (r".\tokc.exe examples\fib.tok --target x86_64-windows"
         r" -o fib.s",
         "6\n.\\tokc.exe|\nexamples\\fib.tok|\n--target|\n"
         "x86_64-windows|\n-o|\nfib.s|\n"),
        (r'"C:\Program Files\tok\tokc.exe" --version',
         "2\nC:\\Program Files\\tok\\tokc.exe|\n--version|\n"),
        (r'.\tokpack.exe examples --budget 2000 --query'
         r' "hello world"',
         "6\n.\\tokpack.exe|\nexamples|\n--budget|\n2000|\n"
         "--query|\nhello world|\n"),
        (r".\hello.exe", "1\n.\\hello.exe|\n"),
    ]
    for idx, (cmdline, want) in enumerate(cases):
        bs = ",".join(str(b) for b in cmdline.encode() + b"\0")
        src = os.path.join(TMP, f"winargv{idx}.s")
        exe = os.path.join(TMP, f"winargv{idx}")
        open(src, "w").write(win_asm + WIN_STUBS % bs)
        r = run(["clang", "-nostdlib", "-static", src, "-o", exe])
        if r.returncode != 0:
            check(f"regression/win-argv/{idx}", False,
                  r.stderr[-300:])
            continue
        r = run([exe])
        check(f"regression/win-argv/{idx}",
              r.returncode == 0 and r.stdout == want,
              f"cmdline={cmdline!r} got {r.stdout!r} "
              f"want {want!r}")

    # same parser, emitted by the self-hosted compiler
    if os.path.exists(a_elf):
        arg_src = os.path.join(TMP, "argtest.tok")
        arg_asm = os.path.join(TMP, "argtest-self-win.s")
        open(arg_src, "w").write(ARGTEST)
        r = run([a_elf, arg_src, "--target", "x86_64-windows",
                 "-o", arg_asm])
        if r.returncode == 0:
            asm = open(arg_asm).read().replace(
                ".section .rdata", ".section .rodata")
            cmdline = r".\tokc.exe --version"
            bs = ",".join(str(b)
                          for b in cmdline.encode() + b"\0")
            src = os.path.join(TMP, "winargv-self.s")
            exe = os.path.join(TMP, "winargv-self")
            open(src, "w").write(asm + WIN_STUBS % bs)
            r = run(["clang", "-nostdlib", "-static", src,
                     "-o", exe])
            if r.returncode == 0:
                r = run([exe])
                check("regression/win-argv/selfhost",
                      r.returncode == 0 and
                      r.stdout == "2\n.\\tokc.exe|\n--version|\n",
                      f"got {r.stdout!r}")
            else:
                check("regression/win-argv/selfhost", False,
                      r.stderr[-300:])
        else:
            check("regression/win-argv/selfhost", False,
                  r.stderr[-300:])


# export fn + --lib: library objects assemble for every target
# (execution proof is x86-64 Linux in run_tests/run_selfhost;
# these are cross-assembled only, never run here)
LIB_SRC = ("counter := 41\n"
           "export fn bump() -> i64 { counter += 1; ret counter }\n"
           "export fn addf(a:f64, b:i64) -> f64 { ret a + f64(b) }\n"
           "export fn sum_bytes(xs:[]u8) -> i64 {\n"
           "  s := 0; for x in xs { s += i64(x) } ret s }\n")
for target, triple, extra in (
        ("riscv64", "riscv64", ["-march=rv64imfd", "-mabi=lp64"]),
        ("x86_64-windows", "x86_64-pc-windows-msvc", []),
        ("x86_64-macos", "x86_64-apple-darwin", []),
        ("arm64-macos", "arm64-apple-darwin", [])):
    try:
        asm = tokc.compile_source(LIB_SRC, target, lib=True)
        base = os.path.join(TMP, "lib-" + target)
        open(base + ".s", "w").write(asm)
        r = run(["clang", f"--target={triple}"] + extra +
                ["-c", base + ".s", "-o", base + ".o"])
        check(f"lib-assemble/{target}", r.returncode == 0,
              r.stderr[:200])
    except Exception as ex:
        check(f"lib-assemble/{target}", False, str(ex)[:200])

# self-hosted compiler --lib arm64-macos assembles too
if os.path.exists(a_elf):
    lib_src = os.path.join(TMP, "lib-self.tok")
    open(lib_src, "w").write(LIB_SRC)
    lib_asm = os.path.join(TMP, "lib-self-arm64.s")
    r = run([a_elf, lib_src, "--target", "arm64-macos", "--lib",
             "-o", lib_asm])
    ok = r.returncode == 0
    if ok:
        asm = open(lib_asm).read()
        ok = ".globl _tok_init" in asm and ".globl _bump" in asm
        r2 = run(["clang", "--target=arm64-apple-darwin", "-c",
                  lib_asm, "-o", lib_asm + ".o"])
        ok = ok and r2.returncode == 0
        if r2.returncode != 0:
            r = r2
    check("lib-assemble/selfhost-arm64-macos", ok,
          r.stderr[-300:])

print(f"{passed} passed, {failed} failed")
for f in failures: print("FAIL", f)
sys.exit(1 if failed else 0)
