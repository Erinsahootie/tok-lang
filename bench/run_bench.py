#!/usr/bin/env python3
"""Tok vs C benchmark: same programs, tokens-to-write vs seconds-to-run.

Tok: tokc.py --target x86_64 --exe (optimised), plus --no-opt for
reference. C: clang -O2. Rust: rustc -O if rustc is on PATH
(.rs sources are not shipped; reported as unavailable when absent).
Timings are medians of 5 runs on this machine; outputs must match
(floatloop/dot compared numerically, print formats differ).
"""
import os, re, statistics, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = Path(__file__).resolve().parent
NAMES = ["fib", "loopsum", "sieve", "floatloop", "dot",
         "mandel", "strscan", "vec"]


def tokens(path):
    src = path.read_text()
    src = re.sub(r"//[^\n]*", "", src)
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    src = re.sub(r'"(?:\\.|[^"\\])*"', '""', src)
    src = re.sub(r"'(?:\\.|[^'\\])'", "''", src)
    return len(re.findall(r"[A-Za-z_]\w*|\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|==|!=|<=|>=|&&|\|\||\+=|-=|\*=|:=|->|\.\.|.", src))


def run_timed(exe, reps=5):
    times, out = [], None
    for _ in range(reps):
        t0 = time.perf_counter()
        r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=120)
        times.append(time.perf_counter() - t0)
        out = r.stdout.strip()
        assert r.returncode == 0, (exe, r.returncode, r.stderr)
    return statistics.median(times), out


def main():
    tmp = Path(tempfile.mkdtemp(prefix="tok-bench-"))
    print(f"{'program':<10} {'tok tok':>8} {'C tok':>6} {'Tok s':>8} {'Tok noopt':>10} {'C -O2 s':>8}  output")
    for name in NAMES:
        tok_src, c_src = BENCH / f"{name}.tok", BENCH / f"{name}.c"
        tok_exe, tok_noopt, c_exe = tmp / f"{name}-tok", tmp / f"{name}-noopt", tmp / f"{name}-c"
        subprocess.run([sys.executable, str(ROOT / "tokc.py"), str(tok_src),
                        "--target", "x86_64", "--exe", "-o", str(tok_exe)],
                       check=True, capture_output=True)
        subprocess.run([sys.executable, str(ROOT / "tokc.py"), str(tok_src),
                        "--target", "x86_64", "--exe", "--no-opt", "-o", str(tok_noopt)],
                       check=True, capture_output=True)
        subprocess.run(["clang", "-O2", str(c_src), "-o", str(c_exe)],
                       check=True, capture_output=True)
        t_tok, out_tok = run_timed(Path(str(tok_exe) + ".elf"))
        t_noopt, out_noopt = run_timed(Path(str(tok_noopt) + ".elf"), reps=3)
        t_c, out_c = run_timed(c_exe)
        assert out_tok == out_noopt, (name, out_tok, out_noopt)
        if name in ("floatloop", "dot"):
            assert abs(float(out_tok) - float(out_c)) < 1e-3, (out_tok, out_c)
        else:
            assert out_tok == out_c, (name, out_tok, out_c)
        print(f"{name:<10} {tokens(tok_src):>8} {tokens(c_src):>6} "
              f"{t_tok:>8.3f} {t_noopt:>10.3f} {t_c:>8.3f}  {out_tok}")
    import shutil
    print("rustc:", shutil.which("rustc") or "not available in this sandbox (no Rust timings claimed)")


if __name__ == "__main__":
    main()
