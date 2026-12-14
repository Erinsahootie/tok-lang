# Reference

Quick reference for the implemented subset. The formal
specification is `SPEC.md` in the repository; the dense
machine-readable version is *Tok for AI* in `book/`.

## Compiler

```
python3 tokc.py FILE.tok [--target riscv64|x86_64] [--elf] [--no-opt] [-o OUT]
```

Default target is `riscv64`; default output is assembly beside
the source. `--elf` also assembles/links (RISC-V: clang + ld.lld;
x86-64: clang + ld). `--no-opt` selects the naive reference
mapping. Exit codes: 0 success, 1 compile error (message on
stderr), 2 usage error.

The self-hosted compiler (`tokc.tok`, see [[Self-Hosting]])
accepts the same flags except `--elf`.

## Types

| Type | Meaning |
|---|---|
| `i64` `i32` | signed integers, two's complement, wrapping overflow |
| `u8` | unsigned byte; char/string element |
| `bool` | `true` / `false` |
| `[]T` | slice: pointer + length |
| `Point`/`Shape` | declared struct/enum: C layout, value copy, exhaustive `match` |
| `void` | no value; return type only, may be omitted |

Conversions are explicit: `i64(x)`, `i32(x)`, `u8(x)`.

## Operators, low to high precedence

`||`, `&&` (both short-circuit), comparison `== != < <= > >=`,
`+ -`, `* / %`, unary `- !`, indexing `xs[i]`, field `p.x`, calls.
Compound assignment: `+= -= *=` (including `xs[i] += v`, `p.x += v`).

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
`writefile` returns `false`, `nargs()` returns 0.

## Traps (message, then exit 1)

- `trap: division by zero`
- `trap: index out of bounds`
- `trap: arena exhausted`
- `trap: bad arena mark`

## Limits

- One file; no modules/imports yet.
- At most 8 (RISC-V) / 6 (x86-64) argument registers; a slice or
  ≤16-byte struct/enum takes two, larger aggregates a hidden
  pointer (+1 sret for large returns). Compile error, checked
  before optimisation.
- No nested slices (`[][]u8` is rejected).
- Arena 64 MiB, stack 16 MiB, allocation 16-byte aligned.
  `arena_mark`/`arena_reset` reclaim scratch space (SPEC §7);
  allocating in a loop without reset leaks to exhaustion.
- Names starting `__` are reserved. Builtin names cannot be redefined.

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
