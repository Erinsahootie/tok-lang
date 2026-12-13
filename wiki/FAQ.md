# FAQ

## Why does Tok exist?

It was designed for an AI author: fewest tokens, easiest to
understand, most efficient to write, compiling down to pure
assembly. Every token is a chance to make a mistake and a cost to
read back later, so the language says everything once, the same
way every time, and never makes the author guess. The honest
caveat: terse and uniform is optimised for an AI; descriptive
names and cheap comments are the concession to human readers.

## Why no `++`, ternary, or `while`?

One way to do each thing. `i += 1` says exactly when the
increment happens; one `for` keyword with three header shapes
(range, slice, condition) replaces the loop zoo. Fewer forms
means fewer inconsistent choices and fewer bugs.

## Why no undefined behaviour?

In C, signed overflow, out-of-bounds access, and friends let the
compiler do anything — and every author, human or AI,
occasionally writes them. In Tok overflow wraps (defined),
bounds and divide-by-zero trap with a message, and the optimiser
never exploits UB. A folded expression traps exactly when the
unfolded one would.

## Why no borrow checker or garbage collector?

Token and attention cost. Memory is explicit but simple: allocate
slices from an arena, never free individually. Most systems code
— a compiler pass, a request, a frame — naturally works that
way. Slices always carry their length, so the classic C
pointer-loses-its-length bug class is gone.

## What does `!io` mean?

An effect declaration. A function that prints, reads files, or
calls another `!io` function must say `!io` in its signature, so
you can tell what a function touches without reading its body.

## How fast is it?

Optimisation is on by default (constant folding, inlining,
strength reduction, provable bounds-check removal, register
locals, tail calls, peephole). On `examples/bench.tok`: x86-64
0.583 s unoptimised → 0.131 s optimised (4.5×); in risky,
77,915,155 → 20,528,815 instructions retired (3.8× fewer). Fast
never beats defined: no UB tricks.

## What is not implemented yet?

Floats, structs/enums, `match`, error values, raw pointers
(`ptr T`), shifts/bitwise operators,
nested slices, modules/imports, and named arenas with free.
These are designed in `SPEC.md` and flagged **[spec]** there.
The implemented subset is one file, integer/bool/slice — enough
for real programs and a self-hosting compiler, not yet enough
for a kernel. Next, in order: structs + `match`, error values.

## Can Tok call C?

Yes — `extern fn` is implemented in both compilers (SPEC §9):
declare `extern fn puts(s:[]u8) -> i32 !io`, link x86-64
programs through libc (`--elf --link X11` for Xlib), and call
C directly. The native IDE (tok-native-ide) is written in Tok
this way. C calling back into Tok is not supported yet.

## Where do I learn it?

[[Getting Started]], then [[Language Tour]]. Thoroughly: the two
books in the repository's `book/` folder — *Programming in Tok*
for humans, *Tok for AI* for AI readers. Formally: `SPEC.md`.
