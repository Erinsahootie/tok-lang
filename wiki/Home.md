# Tok

**Tok** is a small systems programming language designed for an AI
to write: every token earns its place, there is one way to do each
thing, nothing is implicit, there is no undefined behaviour, and
the assembly it compiles to is predictable enough to verify by
reading. The same source compiles to **RISC-V assembly** (bare
metal, runs in the [risky](https://github.com/infektedpc/risky-riscv-emulator)
emulator) and **x86-64 assembly** (static Linux binary, no libc).

The name is *tok*, as in token — the unit the language is designed
to spend carefully.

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

## Start here

- [[Getting Started]] — install requirements, compile and run your
  first program on x86-64 and RISC-V.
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

The implemented subset is integer/bool/slice only, one file, one
global arena that never frees. Floats, structs/enums, `match`,
error values, raw pointers, C interop, shifts/bitwise operators,
and named arenas are designed in the specification but **not yet
implemented** — see [[FAQ]]. What is implemented is enough to
write real programs, including a compiler for Tok itself.
