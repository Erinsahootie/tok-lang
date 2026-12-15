# Tok

A small programming language designed for an AI to write: fewest
tokens, one way to do each thing, no undefined behaviour, effects
in the signature, and assembly you can predict and verify. It
compiles the same source to **RISC-V assembly** (runs in
[risky](https://github.com/infektedpc/risky-riscv-emulator)) and
**x86-64 assembly** (runs natively on Linux). Full design in
[SPEC.md](SPEC.md).

**Learn Tok:** [Programming in Tok](book/Programming-in-Tok.md)
is a thorough, friendly book for humans, with exercises and
solutions. [Tok for AI](book/Tok-for-AI.md) is a dense reference
optimised for an AI reader generating Tok code. Shorter wiki
pages live in [`wiki/`](wiki/Home.md) (also published on the
GitHub wiki).

## Install (packages)

One `tok` package installs the whole family: `tokc` compiler,
`tokpack`/`tokindex`/`tokdigest`, the `tok-mcp` MCP server, the
native `tok-ide`, and the web IDE as static files
(`/usr/share/tok/web-ide/index.html`), plus examples, spec and
books. Grab the file for your distro from the
[GitHub Releases](https://github.com/Erinsahootie/tok-lang/releases)
page, verify it against `SHA256SUMS`, then:

```sh
sudo apt install ./tok_0.1.0-1_amd64.deb          # Debian/Ubuntu
sudo dnf install ./tok-0.1.0-1.x86_64.rpm         # Fedora/RHEL
sudo zypper install --allow-unsigned-rpm ./tok-0.1.0-1.x86_64.rpm  # openSUSE/SUSE
sudo pacman -U ./tok-0.1.0-1-x86_64.pkg.tar.zst   # Arch
# any x86-64 Linux:
tar xzf tok-0.1.0-x86_64-linux.tar.gz && cd tok-0.1.0-x86_64-linux && sudo ./install.sh
```

Then `tokc /usr/share/doc/tok/examples/hello.tok --target x86_64 --elf -o hello && ./hello.elf`.
Uninstall with `apt remove tok` / `dnf remove tok` /
`zypper remove tok` / `pacman -R tok`. Packaging sources and
build script: [`packaging/`](packaging/README.md).

## Requirements

- Python 3 (runs `tokc.py`; no other dependencies)
- `clang` + `ld` for x86-64 executables
- `clang` + `ld.lld` for RISC-V executables, plus the
  [risky](https://github.com/infektedpc/risky-riscv-emulator)
  emulator to run them
- Assembly-only mode needs neither clang nor a linker

## Compile and run

RISC-V, in risky:

```sh
python3 tokc.py examples/fib.tok --elf -o build/fib-rv.elf
rv64-emu --system build/fib-rv.elf   # risky's CLI emulator; adjust path
# 0 1 1 2 3 5 8 13 21 34 55
# sum=42
```

x86-64, natively:

```sh
python3 tokc.py examples/fib.tok --target x86_64 --elf -o build/fib-x86.elf
./build/fib-x86.elf
```

Assembly only (source lines as comments — read what you got):

```sh
python3 tokc.py examples/fib.tok                 # RISC-V .s
python3 tokc.py examples/fib.tok --target x86_64 # x86-64 .s (GAS Intel syntax)
python3 tokc.py examples/fib.tok --no-opt        # naive mapping, for comparison
```

The compiler needs `clang` + `ld.lld` for RISC-V ELF output and
`clang` + `ld` for x86-64; assembly-only mode needs neither.

## Contributing and licence

See [CONTRIBUTING.md](CONTRIBUTING.md) — note the compiler
exists twice (`tokc.py` and self-hosted `tokc.tok`), and a
language change must land in both with the bootstrap fixpoint
intact. Tok is released under the [MIT licence](LICENSE).

## The language in one screen

```tok
fn sum(xs:[]i64) -> i64 {
  s := 0
  for x in xs { s += x }
  ret s
}
fn main() !io {
  print(sum([10, 20, 12]))
  print("\n")
}
```

- Types: `i64 i32 u8 bool []T` (slice = pointer + length, always),
  plus structs/enums with exhaustive `match` (C layout, value
  copies — `examples/structs.tok`).
  No implicit conversions — write `u8(x)`.
- One loop: `for i in 0..n`, `for x in xs`, `for cond`. No `++`.
- Overflow wraps (defined); bounds and divide-by-zero trap with a
  message and exit 1.
- `!io` in a signature means it does I/O; callers must declare it.
- `alloc(T, n)` allocates a slice from the arena. No GC, no
  per-object free; `arena_mark()` / `arena_reset(mark)` reclaim
  scratch space in long-running programs (SPEC §7).
- `print(x)` prints integers, bools, and strings; no format string.

Examples in `examples/`: `hello`, `fib` (recursion + slices),
`fizzbuzz`, `primes`, `strings` (arena + mutation), `structs`
(structs/enums/match), `bench`
(the optimisation benchmark). All run identically on both targets.

Globals are top-level `name := expr`, initialised in order before
`main`. Host builtins (all `!io`): `readfile`, `writefile`,
`nargs`, `arg`, `exit`, plus `eprint` and `sub(xs, lo, hi)`.
On bare-metal RISC-V the file/argv builtins return defined
failure (empty slice / `false` / 0).

## Optimiser

On by default, `--no-opt` for the naive mapping. Constant folding,
dead-code/function elimination, small-function inlining, strength
reduction (×8 → shift), provable bounds-check elimination, scalar
locals and loop variables in callee-saved registers, tail calls,
peephole cleanup. Optimised assembly stays source-annotated and
comments say what was removed and why.

`examples/bench.tok`, same source and output: x86-64 native
0.583 s → 0.131 s (4.5×); risky instructions retired
77 915 155 → 20 528 815 (3.8× fewer, 2 000-round variant).

## Self-hosting

`tokc.tok` is the Tok compiler written in Tok: lexer, parser,
checker, optimiser (folding, dead functions/branches, strength
reduction, provable bounds-check removal, tail calls — no
inlining, register allocation or peephole), and codegen for both
targets. It emits assembly only; assemble/link with clang+ld as
above. Bootstrap proof, exact commands:

```sh
python3 tokc.py tokc.tok --target x86_64 --elf -o A.elf  # stage 0
./A.elf tokc.tok --target x86_64 -o B.s                  # stage 1
clang -c B.s -o B.o && ld -o B.elf B.o
./B.elf tokc.tok --target x86_64 -o C.s                  # stage 2
sha256sum B.s C.s   # identical: the fixpoint
```

Measured: A compiles `tokc.tok` in ~0.02 s, B in ~0.02 s.
`tokc.tok` is about 4 000 lines; `tokc.py` about 2 700 — the Tok
version is more lines (one statement per line, runtime emitted
line by line), while also carrying both backends and the checker. The RISC-V
build of the compiler runs in risky but has no filesystem there,
so it prints usage and exits 2; self-hosting runs natively.

## Tests

```sh
python3 tests/run_tests.py      # 234 passed, 0 failed
python3 tests/run_selfhost.py   # 67 passed, 0 failed
python3 tests/run_differential.py  # opt/no-opt agreement + malformed sweep
```

Every run-case executes on both targets, optimised and not;
error cases check that type errors, implicit conversions, missing
`!io`, and friends are rejected with the right message; trap cases
check bounds/div-zero behaviour at runtime.

## Honest limits

The implemented subset is integer/bool/slice/struct/enum, one
file, one global arena (mark/reset reclaim, no per-object free),
at most 8 (RISC-V) / 6 (x86-64) argument registers, no nested
slices. Floats, error values, raw pointers, shifts/bitwise ops,
and named arenas are specified in SPEC.md but not yet
implemented. `extern fn` C interop and structs/enums/`match`
have landed (SPEC §8–9), in both compilers, with the bootstrap
fixpoint intact. The self-hosted compiler is assembly-only (no
`--elf`) and skips inlining/register-allocation/peephole. Next
step: error values.

## IDEs

- [tok-web-ide](https://github.com/Erinsahootie/tok-web-ide) —
  browser IDE, one self-contained HTML file: editor, examples,
  Run in the page, RISC-V/x86-64 assembly view, token counter.
- [tok-native-ide](https://github.com/Erinsahootie/tok-native-ide)
  — native IDE written in Tok itself, reaching Xlib through
  `extern fn`; compiles with `tokc.py` and with the self-hosted
  compiler.
