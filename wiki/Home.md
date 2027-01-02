# Tok

**Tok** is a small systems programming language designed for an AI
to write: every token earns its place, there is one way to do each
thing, nothing is implicit, there is no undefined behaviour, and
the assembly it compiles to is predictable enough to verify by
reading. The same source compiles to assembly for five targets
(see the matrix below): RISC-V bare-metal and x86-64 Linux are
proven by running; x86-64 Windows and x86-64 macOS are proven
on GitHub's Windows/Intel-macOS runners (v0.2.0 release smoke);
arm64 macOS is cross-built and verified but not yet executed on
Apple Silicon. [v0.2.0 is released](https://github.com/Erinsahootie/tok-lang/releases/tag/v0.2.0).

The name is *tok*, as in token — the unit the language is designed
to spend carefully.

## Why Tok — the main selling features

1. **Saving tokens** — fewest tokens, one way to do each thing,
   nothing implicit, no undefined behaviour. Cheaper to write,
   read back, and review.
2. **tok-tools** — 25 token-saving AI tools written in Tok
   (context packing, indexing, digesting, patching, proof
   receipts…) + a 28-tool MCP server, for any codebase.
3. **tok-ui** — token-lean UI framework in Tok: one source to
   HTML+CSS, a native scene, and a draw list every host paints
   the same way.
4. **Promises — math proofing for security (new)** — state a
   `promise`/`ensures` (plus struct/loop `invariant`s), a
   computer proves it before the code runs, compile-time only,
   zero runtime cost. Phases 1-4 landed in both compilers
   (phase 4 is the finishing phase):
   `--prove` proves before codegen (ledger supply conservation
   proved). See [[Promises]].

Current version: **0.8.0** — semantic versioning by stage/round
(patch = fixes, minor = feature stage, major = breaking), one
version across the family in each repo's `VERSION` file;
`tokc --version` reports it. History in `CHANGELOG.md`.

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

## Targets

| Target (`--target`) | Status / proven where | Build + run |
|---|---|---|
| `riscv64` (default) | **Proven** in the risky emulator (bare-metal ELF). Both compilers. | `python3 tokc.py examples/hello.tok --target riscv64 --exe -o hello` then `rv64-emu --system hello.elf` |
| `riscv64-linux` | Both compilers. Linux lp64d ELF: own `_start` + raw syscalls (static, no libc) without `extern fn`; C `main` + lp64d C ABI with `extern fn` (link static musl). **Proven by running under the bundled RV64 Linux user-mode emulator** (`tests/run_riscv_linux.py`, prefers `qemu-riscv64` when present) incl. tokc.tok itself and the tok-ui runtime; **not yet run under QEMU or on RISC-V hardware / in the rustos guest** — that proof is owed. | `python3 tokc.py examples/hello.tok --target riscv64-linux --exe -o hello` then `qemu-riscv64 hello.elf` |
| `x86_64` (alias `x86_64-linux`) | **Proven** natively on Linux, incl. the reference machine (static ELF, no libc unless `extern fn`). Both compilers. | `python3 tokc.py examples/hello.tok --target x86_64 --exe -o hello` then `./hello.elf` |
| `x86_64-windows` | Both compilers; **proven on GitHub's Windows runner** (v0.2.0 release smoke ran tokc + tools natively). Cross-build from Linux: clang + lld-link. PE32+ `.exe`, Win32 I/O, no CRT. | `python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello` → `hello.exe`, run on Windows |
| `x86_64-macos` | Both compilers; **proven on GitHub's Intel macOS runner** (v0.2.0 release smoke: native build + run). Cross-build: clang + ld64.lld + generated `libSystem.tbd` stub. Mach-O, libSystem. | `python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello` then `./hello` on a Mac |
| `arm64-macos` | **both compilers** (`tokc.py` and self-hosted `tokc.tok`); v0.2.0 arm64 tarball **cross-built on an Intel CI runner**, verified (file/lipo, ad-hoc signature, version) but **not executed** — no Apple Silicon proof yet. No variadic `extern fn` on this target. | `python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello` then `./hello` on Apple Silicon |

`--exe` builds an executable too (`--elf` is kept as an alias);
without it you get assembly only. On a real Mac with Xcode clang
the `.s` also assembles with `clang hello.s -o hello`; on Windows
the `.s` needs clang + lld-link (MSVC `ml64` does not accept GAS
Intel syntax), and an unsigned `.exe` may trigger SmartScreen.
macOS: ad-hoc-signed arm64 runs locally; distributing to other
Macs needs Developer ID signing + notarisation, or users
right-click-open / `xattr -dr com.apple.quarantine` it.

## Start here

- [[Getting Started]] — install requirements, compile and run your
  first program on x86-64 Linux and RISC-V, and cross-build for
  Windows/macOS.
- [[Language Tour]] — the whole implemented language on a few pages.
- [[Reference]] — types, builtins, traps, compiler flags.
- [[Self-Hosting]] — Tok's compiler is written in Tok, with a
  byte-identical bootstrap fixpoint.
- [[FAQ]] — why no `++`, why no borrow checker, what is not
  implemented yet, and more.

## The books

Two thorough books live in the repository under `book/`:

- **Programming in Tok** — for humans: a friendly, complete
  tutorial with exercises and solutions.
- **Tok for AI** — a dense reference optimised for an AI reader
  generating Tok code.

## Status, honestly

The implemented subset is integer/bool/f64/slice plus
structs/enums with exhaustive `match`, error values (`!T`,
`ok`/`err`, `?`), multi-file modules (leading `use "file.tok"`),
one global arena with `arena_mark`/`arena_reset` reclaim, and
`extern fn` C interop (including f64 per platform ABI) — all in
both compilers, `arm64-macos` codegen included.
Raw pointers and named arenas are
designed in the specification but **not yet implemented** — see
[[FAQ]]. Twin goals: fewest tokens, fastest compiled code;
`bench/` measures both against C `clang -O2` and clang still
wins the races overall while Tok wins tokens (vectorisation:
AVX2 4-lane behind runtime dispatch, SSE2 2-lane fallback, for
proven map/fill/i64-sum idioms). What is implemented is enough to
write real programs, including a compiler for Tok itself.
