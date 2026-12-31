# Programming in Tok: The Complete Book for Humans

## A language designed for an AI author, taught for a human reader

Tok version 0.8.0. GPL-3.0-or-later.

Tok's main selling features, up front, because they shape every
chapter that follows. First, **saving tokens**: Tok is designed so
that an AI author spends as few tokens as possible writing, reading,
and reviewing code, with one way to do each thing and nothing
implicit. Second, **tok-tools**: twenty-five token-saving AI tools
written in Tok itself, plus a twenty-eight-tool MCP server, for
working on any codebase. Third, **tok-ui**: a token-lean user
interface framework in Tok, one source to HTML and CSS, a native
scene, and a draw list every host paints the same way. Fourth,
**promises**: math proofing for security, where code states a
promise and a computer proves it before the code runs, at compile
time only and with zero runtime cost.

This complete edition is written for humans. That sentence matters.
Tok itself was designed for an AI author, and its terse, uniform
surface reflects that. A human learning Tok deserves the opposite
treatment from the compiler: generous explanation, worked examples
that actually run, traces you can follow with a pencil, pitfalls
named before you fall into them, and exercises whose solutions are
also real programs. Every complete Tok program in this book was
compiled and run on x86-64 Linux with the Tok 0.8.0 compiler before
publication, and the output shown is the output it produced. The
only exceptions are two deliberate trap demonstrations in Part I,
where the program is supposed to stop with a trap message, and
short fragments that are labelled as fragments rather than complete
programs. When this book says an example works, it means the
example was executed, not merely that it looked plausible.

## How to use this book

Read Part I first if Tok is new to you. It is the core language:
values, variables, functions, effects, control flow, slices,
strings, structs, enums, memory, printing, files, errors, modules,
optimisation, self-hosting, patterns, pitfalls, exercises, embedding,
and reference appendices. Parts II to V are worked-unit parts. Each
unit is self-contained enough to read on its own, but together they
form a deliberate progression: foundations in depth, algorithms and
data structures, the full language surface including closures,
floats, the arena, and promises, and finally complete small projects
of the kind you might actually write. A reader in a hurry can treat
Parts II to V as a cookbook and dip into the unit that matches the
problem in front of them. A reader learning systematically should
work through them in order, typing each program, predicting its
output before running it, and only then comparing with the printed
output. Prediction is where learning happens; running the program
is merely how you check.

You will need Python 3 to run the compiler, and clang plus a linker
to produce executables on x86-64 Linux, which is the target every
example in this book was verified on. The exact commands are given
in Part I, Chapter 2. In short, save a program as `prog.tok`, then
compile and run it with two commands, one at a time. The compiler
writes assembly beside the executable, and that assembly is worth
reading: Tok's generated code carries your source line as a comment,
so you can always see what a construct became. Several units invite
you to do exactly that.

A note on honesty, because this book makes claims about a young
language. Tok's targets are not all equally proven. RISC-V
bare-metal and x86-64 Linux are proven by running. Windows and
macOS x86-64 are proven on GitHub's runners. macOS arm64 is
cross-built and verified but has not yet executed on Apple Silicon.
RISC-V Linux is proven under a bundled emulator, with QEMU and
hardware proof still owed. WebAssembly targets are proven in the
sandbox under Node and Tok's own WebAssembly runtime. Where a
feature has limits, the relevant unit says so. Promises prove the
promise you wrote, not key management, governance, or economics.
Float printing has a specific format you should learn rather than
guess. The arena never frees individual allocations, and that is a
design decision with consequences, not an oversight. A book that
hid those things would be shorter and worse.

## Conventions

Tok code appears in fenced blocks labelled `tok`. Program output
appears in blocks labelled `text`, exactly as printed, including
trailing spaces where a program prints them deliberately. When a
unit says a value wraps, it means signed 64-bit integer overflow
wraps in a defined way; Tok has no undefined behaviour. When it
says a program traps, it means the program stops with a clear
message and exit code 1, as with division by zero or an
out-of-bounds index. Effects are written as the language writes
them: `!io` on a function signature means the function may do
input or output, and a function without it cannot. Exercises are
meant to be attempted before reading the solution. Solutions are
complete programs, not sketches, because a sketch can hide exactly
the detail you were stuck on.

Names in examples are descriptive on purpose. Tok's token economy
rewards short names, and production Tok often uses them, but a
teaching book should spend tokens where they buy understanding.
When you write your own Tok, you will find your own balance. The
compiler does not care; the next reader, human or AI, will.

## What this book is not

This is not the specification. `SPEC.md` in the repository is the
authority when book and spec disagree, and the compiler's test
suites are the authority when both disagree with reality. This is
not a book about tok-tools or tok-ui in depth, although both are
introduced; each has its own documentation. This is not a promise
that Tok is finished. It is a complete account of the language as
implemented in version 0.8.0, taught thoroughly, with working
examples, for a human reader who wants to understand it properly
and write real programs in it. That is a large promise. The next
three hundred pages keep it.
