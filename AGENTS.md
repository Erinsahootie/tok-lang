# AGENTS.md — Tok, for coding AIs

Tok is a small systems language designed for an AI author: fewest
tokens, one way to do each thing, no undefined behaviour, effects
in signatures, predictable source-annotated assembly. Targets:
RISC-V (bare-metal, risky emulator) and x86-64 (native Linux).
Self-hosting. MIT.

## Before writing Tok

Read `book/Tok-for-AI.md` (or call the `tok_reference` MCP tool
from tok-tools). Generate only the implemented subset. DO NOT
EMIT: floats, `ptr T`, error values,
shifts/bitwise, nested slices, imports/modules, closures, `++`,
ternary, format strings, implicit conversions. Workarounds are in
the book §13 (`*`/`/`/`%` by powers of two for shifts, arena
buffers for strings).

Core facts: types `i64 i32 u8 bool []T` (slice = ptr+len) plus
structs/enums with exhaustive `match` (C layout, value copies,
≤16B in 2 registers, larger hidden pointer/sret, `addr(p)` for C);
`:=` declares; one loop (`for i in 0..n`, `for x in xs`,
`for cond`); `ret`; overflow wraps (defined); bounds and
divide-by-zero trap; `!io` effect must propagate to callers;
`alloc(T, n)` arena allocation, `arena_mark()`/`arena_reset(mark)`
to reclaim scratch in loops/long-running programs; `print(x)` no
format string; globals are top-level `name := expr`;
`extern fn` for C interop (scalar/void return, slices cross as
ptr+len, pointers are `i64` via `addr()`, no aggregate by value).

## Build / test

```sh
python3 tokc.py examples/fib.tok --target x86_64 --elf -o /tmp/fib.elf && /tmp/fib.elf
python3 tokc.py examples/fib.tok            # RISC-V assembly
python3 tests/run_tests.py                  # main suite
python3 tests/run_selfhost.py               # bootstrap fixpoint + self-hosted runs
```

Assembly-only needs no clang; `--elf` needs clang+ld (x86-64) or
clang+ld.lld (RISC-V).

## Changing the language

The compiler exists twice: `tokc.py` and `tokc.tok` (Tok in Tok).
Any language/compiler change MUST land in both, keep the
bootstrap fixpoint byte-identical (stage1 assembly == stage2),
update SPEC.md + both books, and keep both test suites green.
See CONTRIBUTING.md. Design rules: one way to do each thing, no
undefined behaviour ever, effects visible, token economy, humans
must still be able to read it.

## Sibling repos

- `../tok-tools` — tokpack/tokindex/tokdigest + MCP server
  (`mcp/tok_mcp_server.py`): prefer tokpack over reading whole
  repos, tokindex before changing a symbol, tokdigest over raw
  logs. If you have MCP, connect it; config in tok-tools/mcp/README.md.
- `../tok-web-ide`, `../tok-native-ide` — IDEs (native one is
  written in Tok over Xlib).
