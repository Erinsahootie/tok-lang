# Reference

Quick reference for the implemented subset. The formal
specification is `SPEC.md` in the repository; the dense
machine-readable version is *Tok for AI* in `book/`.

## Compiler

```
python3 tokc.py FILE.tok [--target TARGET] [--exe] [--no-opt] [--no-avx2] [--prove] [-o OUT]
```

Default target is `riscv64`; default output is assembly beside
the source. `--exe` also assembles/links an executable (`--elf` is
kept as an alias): RISC-V clang + ld.lld, x86-64 Linux clang + ld,
Windows clang + lld-link, macOS clang + ld64.lld. `--no-opt`
selects the naive reference mapping. `--no-avx2` forces SSE2
2-lane vectorisation on x86-64 (default AVX2 4-lane behind
runtime cpuid/xgetbv dispatch for trips of 16+). Exit codes: 0 success, 1
compile error (message on stderr), 2 usage error.

| Target (`--target`) | Status / proven where | Build + run |
|---|---|---|
| `riscv64` (default) | **Proven** — RISC-V bare-metal ELF, runs in the risky emulator. Both compilers. | `python3 tokc.py examples/hello.tok --target riscv64 --exe -o hello` then `rv64-emu --system hello.elf` |
| `x86_64` (alias `x86_64-linux`) | **Proven** — x86-64 Linux ELF, static/no-libc unless `extern fn`; runs natively, incl. on the reference machine. Both compilers. | `python3 tokc.py examples/hello.tok --target x86_64 --exe -o hello` then `./hello.elf` |
| `x86_64-windows` | Implemented in **both** compilers; **proven on GitHub's Windows runner** (v0.2.0 release smoke ran tokc + tools natively). Cross-build from Linux: clang + lld-link. PE32+ `.exe`, Win32 console/file I/O, no CRT, custom entry. | From Linux: `python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello` → `hello.exe`; run `hello.exe` on Windows |
| `x86_64-macos` | Implemented in **both** compilers; **proven on GitHub's Intel macOS runner** (v0.2.0 release smoke: native build + run). Cross-build: clang + ld64.lld + generated `libSystem.tbd` stub. Mach-O, libSystem, `_main` entry. | `python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello` then `./hello` on a Mac |
| `arm64-macos` | **both compilers** (`tokc.py` and self-hosted `tokc.tok`). The v0.2.0 arm64 tarball was **cross-built on an Intel CI runner** and verified (arm64 Mach-O via file/lipo, ad-hoc signature, version strings) but **not executed** — no Apple Silicon proof yet. Mach-O (Apple Silicon), libSystem. Variadic `extern fn` (e.g. `printf` with extra args) is not supported on this target; non-variadic externs are fine. | `python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello` then `./hello` on Apple Silicon |

`--exe` builds an executable as well as assembly; `--elf` is kept as
an alias for it. Without either flag, only assembly (`.s`) is
written. Honest status: only `riscv64` and `x86_64` (Linux) are
proven by running; the Windows and macOS targets are
proven on GitHub's Windows/Intel-macOS runners (v0.2.0 release
smoke); `arm64-macos` is emitted by both compilers, cross-built and verified
but not executed.

Cross-compiling notes: on a real Mac with Xcode clang, the emitted
`.s` also assembles directly with `clang hello.s -o hello`. On
Windows the `.s` needs clang + lld-link — MSVC's `ml64` does **not**
accept GAS Intel syntax. An unsigned Windows `.exe` may trigger
SmartScreen. On macOS, an ad-hoc-signed arm64 binary runs locally,
but distributing to other Macs needs Developer ID signing +
notarisation, or users must right-click-open / run
`xattr -dr com.apple.quarantine` on it.

Windows `extern fn` uses the Win64 ABI (`rcx, rdx, r8, r9`,
shadow space, stack arguments); cross-link stubs assume externs
live in `kernel32.dll`/`msvcrt.dll`. macOS targets link libSystem
(`write`/`exit`/stdio file I/O) with a `_main` entry; variadic
`extern fn` is not supported on `arm64-macos`.

The self-hosted compiler (`tokc.tok`, see [[Self-Hosting]])
accepts the same target flags except `--exe`/`--elf`,
`arm64-macos` included.

## Types

| Type | Meaning |
|---|---|
| `i64` `i32` | signed integers, two's complement, wrapping overflow |
| `u8` | unsigned byte; char/string element |
| `bool` | `true` / `false` |
| `[]T` | slice: pointer + length |
| `Point`/`Shape` | declared struct/enum: C layout, value copy, exhaustive `match` |
| `void` | no value; return type only, may be omitted |
| `fn(i64) -> i64` | fn value/closure: (code, env) fat pointer; capture by value, read-only captures, invariant effects (SPEC §6.3) |

Conversions are explicit: `i64(x)`, `i32(x)`, `u8(x)`.

## Operators, low to high precedence

`||`, `&&` (both short-circuit), comparison `== != < <= > >=`,
`|`, `^`, `&`, `<< >>`, `+ -`, `* / %`, unary `- ! ~`, indexing
`xs[i]`, field `p.x`, calls. Bitwise/shift are i64-only, `>>`
arithmetic, shift count masked `& 63`.
Compound assignment: `+= -= *= /= %= &= |= ^= <<= >>=` (`%=`
integers only; bitwise forms i64 only; including
`xs[i] += v`, `p.x += v`).

## Builtins

| Builtin | Signature | Needs `!io` |
|---|---|---|
| `print` / `eprint` | `(i64\|i32\|u8\|bool\|[]u8) -> void` | yes |
| `len` | `([]T) -> i64` | no |
| `alloc` | `(T, n:i64) -> []T` | no |
| `arena_mark` | `() -> i64` | no |
| `arena_reset` | `(mark:i64) -> void` | no |
| `sub` | `([]T, lo:i64, hi:i64) -> []T` | no |
| `addr` | `(x) -> i64` | no |
| `readfile` | `([]u8) -> []u8` (empty on failure) | yes |
| `writefile` | `([]u8, []u8) -> bool` | yes |
| `nargs` | `() -> i64` (includes program name) | yes |
| `arg` | `(i64) -> []u8` (empty out of range) | yes |
| `exit` | `(i64) -> never` | yes |

On bare-metal RISC-V, `readfile`/`arg` return an empty slice,
`writefile` returns `false`, `nargs()` returns 0. On Windows the
host builtins use Win32 console/file I/O with simple command-line
parsing for `nargs`/`arg`; on macOS they use libSystem. (Windows/
macOS x86-64 behaviour is proven on GitHub's Windows/Intel-macOS
runners; arm64 macOS is cross-built, not executed — see matrix.)

## Traps (message, then exit 1)

- `trap: division by zero`
- `trap: index out of bounds`
- `trap: arena exhausted`
- `trap: bad arena mark`

## Limits

- Modules: leading `use "file.tok"` lines only, one namespace,
  include-once, cycles are compile errors, paths relative to the
  importing file. Error values `!T` with context-typed
  `ok(v)`/`err(code)`, postfix `?` propagation, exhaustive
  `match Ok/Err`; no `[]!T`. Floats `f64`: literals `1.5`/`1e10`
  (`_` separators allowed, incl. `1_.5`/`1_e5`; `0x` needs a digit),
  integer literals adapt in f64 context, explicit conversions,
  IEEE division by zero, print fixed-6-trimmed/scientific.
- At most 8 (RISC-V) / 6 (x86-64 targets) argument registers for
  Tok functions; a slice or
  ≤16-byte struct/enum takes two, larger aggregates a hidden
  pointer (+1 sret for large returns). Compile error, checked
  before optimisation.
- Nested slices work at any depth (`[][]u8` string table,
  `alloc([]u8, n)`); outer-slice equality/ordering and
  `[]!T` are rejected.
- Empty literal `[]` is context-typed (`f([])`, `ret []`,
  assignment, field/payload/element/match-arm/`==` operand);
  no slice context is a compile error — write `alloc(T, 0)`.
- Trailing commas allowed in every comma-separated list.
- Arena 64 MiB by default (`--arena-mib N`, 1..4096, both
  compilers), stack 16 MiB, allocation 16-byte aligned.
  `arena_mark`/`arena_reset` reclaim scratch space (SPEC §7);
  allocating in a loop without reset leaks to exhaustion.
- Names starting `__` are reserved. Builtin names cannot be redefined.
- Parser nesting (expressions/blocks/types along one path) is
  capped at 4096 in both compilers (`… nested too deeply`);
  the self-hosted compiler also caps tokens/AST nodes at
  131072 and functions/declared types/globals/fn types at
  1024 each — always a clean compile error, never a crash.

## Promises (phases 1-4, `--prove`)

```
python3 tokc.py FILE.tok --prove
```

Both compilers parse `promise`/`ensures`/`decreases`/`invariant` clauses
(math proofing for security; SPEC §6.4, `docs/PROOF.md`):
reserved keywords, fn clauses after the effect/before the
body each at most once, struct invariant after fields, loop
invariant before loop body, `extern` clauses rejected. Always
shape-validated: pure non-`!io`, `i64`/`[]i64`/struct/`!T`
params + return, `ensures` required with `promise`/`decreases`,
`sum(xs)`/`each(xs)` promise-only, `seen`/`count` ghosts in
for-slice invariants. `--prove` proves before codegen (struct
invariant assumed entry/proved exit even without clauses;
loop initiation/preservation/exit; linear Fourier–Motzkin
plus product/division atoms, overflow obligations, and
i64 counterexamples; phase 3 proved-fn calls, element
mutation, division/modulo, and `!T`; phase 4 termination
via `decreases` (total correctness with it, partial
without), break/continue/ret in proved loops, nested i64
proved-fn calls, bounded nonlinear products, and
division/element reads in clauses);
without it no proof runs.
Compile-time only, zero runtime cost, assembly identical modulo
source comments. One of Tok's main selling features, with saving
tokens, tok-tools, and tok-ui. See [[Promises]].

## Optimiser (default on)

Constant folding, dead-code/function elimination, small
pure-function inlining, strength reduction (×2ⁿ → shift),
provable bounds-check elimination, scalar locals and loop
variables in callee-saved registers, tail calls, peephole
cleanup. Defined behaviour is never traded for speed. The
self-hosted compiler omits inlining, register allocation, and
peephole. Benchmark (`examples/bench.tok`): x86-64 0.583 s →
0.131 s optimised (4.5×); risky instructions retired
77,915,155 → 20,528,815 (3.8× fewer).
