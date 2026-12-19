#!/usr/bin/env python3
"""Tok native x86-64 vs Tok->wasm under Node vs Tok->wasm
under the tok-wasm JIT (tok-js CLI).

Whole-process wall time, median of reps, so process start,
module instantiate and (for tok-js) JIT compilation are
included. Outputs must match across engines.

Run: python3 bench/run_wasm_bench.py
"""
import os, statistics, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = Path(__file__).resolve().parent
TOKJS = Path.home() / "workspace/tok-js/tok-js.elf"
NAMES = ["fib", "loopsum", "sieve", "mandel", "floatloop",
         "strscan"]


def timed(cmd, reps):
    times, out = [], None
    for _ in range(reps):
        t0 = time.perf_counter()
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=600)
        times.append(time.perf_counter() - t0)
        assert r.returncode == 0, (cmd, r.stderr[:300])
        out = r.stdout
    return statistics.median(times), min(times), max(times), out


def main():
    tmp = Path(tempfile.mkdtemp(prefix="tok-wasm-bench-"))
    print(f"{'kernel':<12} {'native x86':>22} "
          f"{'wasm/Node':>22} {'wasm/tok-JIT':>22}")
    for name in NAMES:
        src = BENCH / f"{name}.tok"
        elf = tmp / f"{name}.elf"
        wasm = tmp / f"{name}.wasm"
        subprocess.run([sys.executable, str(ROOT / "tokc.py"),
                        str(src), "--target", "x86_64", "--exe",
                        "-o", str(elf)], check=True,
                       capture_output=True)
        subprocess.run([sys.executable, str(ROOT / "tokc.py"),
                        str(src), "--target", "wasm",
                        "-o", str(wasm)], check=True,
                       capture_output=True)
        host = str(ROOT / "tests/wasm_host.js")
        nat = timed([str(elf)], 5)
        node = timed(["node", host, str(wasm)], 5)
        assert nat[3] == node[3], (name, nat[3], node[3])
        if TOKJS.exists():
            try:
                jit = timed([str(TOKJS), host, str(wasm)], 3)
                assert jit[3] == nat[3], (name, jit[3], nat[3])
                jit_s = (f"{jit[0]:.3f}s "
                         f"[{jit[1]:.3f}-{jit[2]:.3f}]")
            except AssertionError as e:
                # report JIT failures, don't hide them
                jit_s = f"FAIL {e}"[:44]
        else:
            jit_s = "tok-js absent"
        print(f"{name:<12} "
              f"{nat[0]:.3f}s [{nat[1]:.3f}-{nat[2]:.3f}]"
              f"{'':>2} {node[0]:.3f}s "
              f"[{node[1]:.3f}-{node[2]:.3f}]"
              f"{'':>2} {jit_s:>22}  out={nat[3].strip()}")


if __name__ == "__main__":
    main()
