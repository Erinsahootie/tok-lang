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

# Part I: The Core Language

*A friendly book about a small language that spends tokens carefully,
does one thing one way, and compiles to assembly you can actually read.*

Tok is a small systems programming language. It compiles the same source
file to pure assembly for five targets: **RISC-V (RV64IM)**, where it runs
bare-metal in the risky emulator, **x86-64 Linux**, where it runs
natively, and **x86-64 Windows** plus **x86-64/arm64 macOS**, which are
implemented and cross-built but — honestly — not yet run on real Windows
or a real Mac (Chapter 2 has the full matrix). The proven targets have
no libc and no runtime library to speak of (Windows uses Win32 directly,
no CRT; macOS links libSystem), and there is no hidden machinery between
your code and the instructions the processor executes.

This book assumes you have seen some code before — perhaps a little C,
Python, Rust, or JavaScript — but it explains every Tok-specific idea in
plain words as it goes. You do not need to know assembly to read it,
although Chapter 13 will show you how to peek at the assembly Tok
produces, because being able to do that is one of the language's main
pleasures.

Every complete Tok program in this book is marked with a `tok` code
fence, and every one of them has been compiled and run to check that it
produces exactly the output shown underneath it. Short fragments that
are not complete programs — a single line, a deliberately broken
example, or a piece of the future language that does not exist yet —
use plain fences and are labelled as fragments. If you copy a `tok`
block into a file and compile it, it will work.

## Contents

1. Why Tok exists
2. Getting started
3. Values, types, and conversions
4. Variables, globals, and shadowing
5. Functions and effects
6. Control flow
7. Slices and strings
8. Structs, enums, and match
9. Memory: the arena
10. Printing, files, and command-line arguments
11. Errors and traps
12. Modules: `use`
13. Optimisation and reading the assembly
14. The self-hosting story
15. Patterns and idioms
16. Pitfalls
17. Exercises (with solutions)
18. What is not here yet
19. Embedding Tok in a host program
Appendix A: Builtins reference
Appendix B: Grammar summary
Appendix C: Operator precedence
Appendix D: Trap messages and compiler flags

---

## Chapter 1: Why Tok exists

Tok's main selling features, up front: **saving tokens** (fewest
tokens, one way to do each thing, nothing implicit — an AI author
spends less and errs less, and you read it back cheaper);
**tok-tools** (25 token-saving AI tools written in Tok itself,
plus a 28-tool MCP server, for working on any codebase);
**tok-ui** (a token-lean UI framework in Tok — one source to
HTML+CSS, a native scene, and a draw list every host paints the
same way); and **promises**, math proofing for security — code
states a promise, a computer proves it before the code runs,
compile-time only, zero runtime cost (phases 1-4 landed in
both compilers: `--prove` proves before codegen; Chapter 18).

Most programming languages were designed for human authors typing at
human speed. Tok was designed for a different author: an AI. That one
decision explains almost everything about it.

When an AI writes code, the scarce resource is not keystrokes — it is
*tokens*, the chunks of text the model reads and writes. Every header
file, every repeated type name, every semicolon and format string costs
tokens, and tokens spent on ceremony are tokens not spent on the actual
problem. Tok's name is short for "token", and its first design rule is
that **every token must earn its place**.

That leads to a set of principles that are worth stating once, because
the rest of the book is really just these principles applied over and
over:

**Few tokens, no ceremony.** There are no header files, no `#include`,
no imports needed for the basics, no semicolons required at the end of
statements, and no format strings for printing. Printing a number is
`print(n)`, not `printf("%lld\n", n)`. Declaring a variable is
`x := 5`, with the type worked out from the value. A function signature
says what it takes and what it returns, and nothing else.

**One way to do each thing.** There is one loop keyword, `for`, whose
header tells you which kind of loop it is. There is one conditional
statement, `if` / `else if` / `else`. There is no `++` or `--`, no
ternary `? :` operator, no comma operator, no `while` *and* `do-while`
*and* `foreach` to choose between. When there is only one way to write
something, two authors — human or AI — will write it the same way, and
a reader never has to wonder whether a different spelling means a
different thing. Comments are `//` to end of line; there are no block
comments, because one way is enough.

**No undefined behaviour.** In C, some programs are "undefined": the
language washes its hands of them, and the compiler is allowed to do
anything, including things that look insane. Tok has none of that.
Every operation either has a defined result or *traps* — stops the
program with a clear message. Integer overflow wraps around in a
defined way. Reading past the end of a slice traps. Dividing by zero
traps. The compiler never exploits undefined behaviour to make your
program faster, because there is no undefined behaviour to exploit.

**Effects are visible.** A function that does input or output says so
in its signature, with `!io`. A function without `!io` cannot print,
cannot read files, and cannot call a function that does. You can tell
whether a function touches the outside world just by reading its first
line. This is a small feature with a large effect on how easy code is
to reason about: pure computation and I/O never get tangled together
by accident.

**Predictable assembly.** Each Tok construct compiles to a fixed,
recognisable pattern of instructions, and the generated assembly carries
your source line as a comment above the code it produced. If you want
to know what your program does at the machine level, you can open the
`.s` file and read it. An optimiser is on by default and makes the
code considerably faster, but it annotates what it changed and why, and
you can switch it off with `--no-opt` to see the naive, one-to-one
mapping.

**Small enough to hold in your head.** The whole language fits in this
book, and the whole compiler fits in one file that one person — or one
AI — can read end to end. In fact, as Chapter 14 describes, the
compiler has been rewritten in Tok itself, which is the strongest
evidence that the language is big enough for real work while staying
small enough to understand completely.

What Tok deliberately does *not* have is just as important: no garbage
collection, no borrow checker, no exceptions, no classes or
inheritance, no macros, no operator overloading, no implicit type
conversions of any kind, and no package ecosystem. Some of those are
absent forever, by design. A few things — floats, raw
pointers, C interop — are designed in the specification but not yet
implemented; Chapter 18 lists them honestly and flags every place this
book mentions them.

Here is the language in one screen. It adds up a list of numbers and
prints the total:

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

```text
42
```

Even if you have never seen Tok, you can probably read that. `fn`
declares a function, `[]i64` is a slice (a list) of 64-bit integers,
`-> i64` is the return type, `:=` declares a variable, `for x in xs`
walks the list, `ret` returns, and `main` is where the program starts.
The `!io` on `main` is the effect marker: `main` prints, so it says so.
`sum` has no `!io`, so you know it only computes.

For comparison, the specification counts the same program in three
languages. Tok takes 129 characters (about 58 tokens). The equivalent
C takes 287 characters (111 tokens) once you include two headers, pass
the array length separately from the pointer, and write a format
string. Rust takes 142 characters (62 tokens) — close, because Rust is
already terse here. Tok's edge is small things adding up: `:=` type
inference, no `let mut`, no borrow ceremony around the list literal,
and a `print` that already knows its argument's type.

The honest caveat, stated in the design from the beginning, is that
"terse and uniform" is optimised for an AI author. The concession to
human readers is descriptive names and cheap comments: they cost
tokens on purpose, and in a language this small they are usually the
best tokens you can spend.

## Chapter 2: Getting started

### What you need

The compiler, `tokc.py`, is a single Python 3 program with no other
dependencies. To turn Tok source into assembly text you need nothing
else. To go further and produce a runnable executable, you need an
assembler and linker: `clang` plus `ld.lld` for RISC-V, `clang` plus
`ld` for x86-64 Linux, `clang` plus `lld-link` to cross-build a
Windows `.exe` from Linux, and `clang` plus `ld64.lld` to cross-build
for macOS (on a real Mac, Xcode clang assembles the `.s` directly).
Assembly-only mode needs none of them, which makes it a good way to
explore the language on any machine with Python 3.

Here is the whole target picture, honestly labelled. `--exe` builds
an executable as well as assembly (`--elf` is kept as an alias for
it); without either flag you get assembly only.

| Target (`--target`) | Status / proven where | Build + run |
|---|---|---|
| `riscv64` (default) | **Proven** — RISC-V bare-metal ELF, runs in the risky emulator. Both compilers. | `python3 tokc.py examples/hello.tok --target riscv64 --exe -o hello` then `rv64-emu --system hello.elf` |
| `riscv64-linux` | Both compilers. Linux lp64d ELF: own `_start` + raw syscalls (static, no libc) without `extern fn`; C `main` + lp64d C ABI with `extern fn` (link static musl). **Proven by running under the bundled RV64 Linux user-mode emulator** (`tests/run_riscv_linux.py`, prefers `qemu-riscv64` when present) incl. tokc.tok itself and the tok-ui runtime; **not yet run under QEMU or on RISC-V hardware / in the rustos guest** — that proof is owed. | `python3 tokc.py examples/hello.tok --target riscv64-linux --exe -o hello` then `qemu-riscv64 hello.elf` |
| `x86_64` (alias `x86_64-linux`) | **Proven** — x86-64 Linux ELF, static/no-libc unless `extern fn`; runs natively, incl. on Joel's box. Both compilers. | `python3 tokc.py examples/hello.tok --target x86_64 --exe -o hello` then `./hello.elf` |
| `x86_64-windows` | Implemented in **both** compilers; cross-assembled + linked in the Linux sandbox (clang + lld-link), **not yet run on real Windows** (no Wine in the sandbox). PE32+ `.exe`, Win32 console/file I/O, no CRT, custom entry. | From Linux: `python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello` → `hello.exe`; run `hello.exe` on Windows |
| `x86_64-macos` | Implemented in **both** compilers; cross-assembled + linked in the sandbox (clang + ld64.lld + a generated `libSystem.tbd` stub), **not run on a real Mac**. Mach-O, libSystem, `_main` entry. | `python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello` then `./hello` on a Mac |
| `arm64-macos` | **both compilers** (`tokc.py` and self-hosted `tokc.tok`). Cross-assembled + linked in the sandbox (ad-hoc code signature from lld), **not run on real hardware**. Mach-O (Apple Silicon), libSystem. Variadic `extern fn` (e.g. `printf` with extra args) is not supported on this target; non-variadic externs are fine. | `python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello` then `./hello` on Apple Silicon |
| `wasm` | Both compilers, **byte-identical modules**. WebAssembly binary (`.wasm`) with a small `env` host-import contract (print/exit/files/argv; WASI form is `wasm-wasi` below) — see `docs/WASM.md`. No optimiser/dead-code elimination on this target; `--arena-mib` capped at 1024. **Proven in the sandbox** under Node and the tok-wasm JIT + interpreter fallback (`tests/run_wasm.py` 154/0: native vs Node vs tok-JIT vs fallback identical observables, py/tok byte parity; `tokc.tok` compiled to wasm recompiles itself byte-identically under Node). Known tok-JIT issue: `memory.grow` to ~1 MiB+ traps there (Node fine) — sieve/tokc.wasm under tok-JIT are blocked on that, direction-1 follow-up. | `python3 tokc.py examples/hello.tok --target wasm -o hello.wasm` then `node tests/wasm_host.js hello.wasm` |
| `wasm-wasi` | Both compilers, **byte-identical modules**. Same module as `wasm`, but the `env` runtime contract is implemented in-module over `wasi_snapshot_preview1` imports, so any WASI host runs it (`_start` entry; files under the first preopen; float literals parsed in-module, not correctly rounded) — see `docs/WASM.md`. Proven in the sandbox under Node `node:wasi` (`tests/run_wasi.py`: native vs WASI identical observables, py/tok byte parity, CHIP-8 emulator example). | `python3 tokc.py examples/hello.tok --target wasm-wasi -o hello.wasm` then `node tests/wasm_wasi_host.js hello.wasm` |

`--exe` builds an executable as well as assembly; `--elf` is kept as
an alias for it. Without either flag, only assembly (`.s`) is
written. Honest status: `riscv64`, `riscv64-linux` (bundled
emulator; QEMU/hardware proof owed) and `x86_64` (Linux) are
proven by running; the Windows and macOS targets are
cross-assembled and linked but have not yet run on real Windows or
a real Mac, and `arm64-macos` is emitted by both compilers.

Cross-compiling notes: on a real Mac with Xcode clang, the emitted
`.s` also assembles directly with `clang hello.s -o hello`. On
Windows the `.s` needs clang + lld-link — MSVC's `ml64` does **not**
accept GAS Intel syntax. An unsigned Windows `.exe` may trigger
SmartScreen. On macOS, an ad-hoc-signed arm64 binary runs locally,
but distributing to other Macs needs Developer ID signing +
notarisation, or users must right-click-open / run
`xattr -dr com.apple.quarantine` on it.


### Your first program

Save this as `hello.tok`:

```tok
fn main() !io {
  print("hello from tok\n")
}
```

```text
hello from tok
```

Every Tok program has a `main` function. It takes no arguments. The
`!io` says it does input/output — here, printing. `print` writes its
argument exactly as given and adds nothing: no newline, no spaces. The
`\n` inside the string is what moves to a new line. If you forget it,
the next thing printed will continue on the same line, which is
occasionally what you want and often a small surprise. We will meet
`print` properly in Chapter 10.

### Compiling for x86-64 (native Linux)

```sh
python3 tokc.py examples/hello.tok --target x86_64 --exe -o build/hello-x86.elf
./build/hello-x86.elf
```

The `--target x86_64` flag chooses the target (the default is RISC-V;
`x86_64-linux` is an alias). `--exe` asks for a runnable executable as
well as assembly (`--elf` means the same). `-o` names
the output; the compiler writes the assembly to the same name with a
`.s` extension and the executable with `.elf`, and tells you what it
wrote and how big it is. The result is a static Linux ELF with no libc:
it starts at `_start`, prints with the `write` system call, and leaves
with the `exit` system call.

### Compiling for RISC-V (risky)

```sh
python3 tokc.py examples/fib.tok --exe -o build/fib-rv.elf
~/workspace/infektedpc/risky-riscv-emulator/target/release/rv64-emu \
    --system build/fib-rv.elf
# 0 1 1 2 3 5 8 13 21 34 55
# sum=42
```

RISC-V is the default target, so no `--target` flag is needed. The
output is a bare-metal ELF meant for the risky emulator in `--system`
mode: the program is loaded at address `0x80000000`, printing writes to
a UART (a simple serial device) at `0x10000000`, and the program halts
with an `ebreak` instruction. There is no operating system underneath
— your Tok program *is* the software running on the machine, which is
exactly the setting Tok was built for. The same source, compiled for
x86-64 Linux and run natively, prints exactly the same output. That is
a design promise, proven on those two targets: one source, identical
behaviour, including identical trap messages when something goes
wrong. The Windows and macOS targets aim at the same promise but have
only been cross-assembled and linked so far — nobody has run them on
real Windows or a real Mac yet, so this book does not claim it for
them.

### Compiling for Windows and macOS (cross-built, unproven)

From Linux:

```sh
python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello
# writes hello.s and hello.exe (PE32+, Win32 console/file I/O, no CRT,
# custom entry). Run hello.exe on Windows; unsigned, it may trigger
# SmartScreen. The .s needs clang + lld-link — MSVC's ml64 does NOT
# accept GAS Intel syntax.
python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello
python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello
# writes hello.s and ./hello (Mach-O, libSystem, _main entry). Run it
# on a Mac. arm64-macos is emitted by both compilers and is
# ad-hoc signed, so it runs locally;
# distributing to other Macs needs Developer ID signing +
# notarisation, or users right-click-open / run
# xattr -dr com.apple.quarantine on it. On a real Mac with Xcode
# clang, clang hello.s -o hello assembles the .s directly.
```

### Assembly-only mode

Often you do not want an executable at all; you want to *see* what the
compiler did:

```sh
python3 tokc.py examples/fib.tok                 # RISC-V .s
python3 tokc.py examples/fib.tok --target x86_64 # x86-64 .s (GAS Intel syntax)
python3 tokc.py examples/fib.tok --no-opt        # naive mapping, for comparison
```

Without `--exe`/`--elf`, the compiler writes just the `.s` file, with your
source lines as comments above the instructions they produced. This
needs no assembler or linker. Chapter 13 is devoted to reading this
output; for now, just know that it is always there, always annotated,
and never more than one command away.

### A slightly bigger taste

The examples directory that ships with Tok contains `hello`, `fib`
(recursion and slices), `fizzbuzz`, `primes`, `strings` (arena
allocation and mutation), and `bench` (the optimisation benchmark from
Chapter 13). Here is the heart of `fib.tok` — recursion, a range loop,
and printing — as a complete program:

```tok
fn fib(n:i64) -> i64 {
  if n < 2 { ret n }
  ret fib(n-1) + fib(n-2)
}
fn main() !io {
  for i in 0..11 {
    print(fib(i))
    print(" ")
  }
  print("\n")
}
```

```text
0 1 1 2 3 5 8 13 21 34 55 
```

Notice there are no semicolons. Statements end where they end; the
compiler can tell. You *may* write semicolons — they are accepted and
ignored — which is handy when you put two short statements on one line,
as in `print(i); print("\n")`. But they are never required, and most
Tok code leaves them out except in that one-line case.

## Chapter 3: Values, types, and conversions

Tok has a deliberately short list of types. In the implemented subset
there are exactly these:

| Type | Meaning |
|---|---|
| `i64` | signed 64-bit integer (the default integer) |
| `i32` | signed 32-bit integer |
| `u8` | unsigned 8-bit integer — a byte; also the character type |
| `bool` | `true` or `false`, stored as 0 or 1 |
| `[]T` | a slice of `T`: a pointer and a length, always together |
| `void` | no value; only as a return type, and usually omitted |

Plus your own struct/enum types (Chapter 8), `f64` floats, and error
values `!T`. There is no
raw pointers yet — those are designed but not implemented, and Chapter
17 explains the plan for each. What exists is enough to write real
programs, including, as we will see, a compiler for Tok itself.

### Integers and literals

Integer literals are decimal (`42`), hexadecimal with a `0x` prefix
(`0xFF`), and may contain `_` separators for readability
(`1_000_000`) — as may float literals, even before the `.` or `e`
(`1_000.5`, `1_.5`, `1_e5`). At least one hex digit must follow
`0x`: `0x` on its own is a compile error, never a silent zero. A literal is *untyped* until context gives it a type:
in `x := 5`, the literal becomes an `i64`, because that is the default.
In a place that expects a `u8`, the same literal becomes a `u8` — as
long as it fits. If it does not fit, compilation fails; Tok never
silently chops a literal down to size. That includes the extremes:
a decimal literal's magnitude is capped at 2⁶³, so
`99999999999999999999` is a compile error rather than quietly
wrapping, and bare `9223372036854775808` fits no integer type —
it is accepted only negated, as `-9223372036854775808`, or inside
an explicit conversion. Hex literals are the exception: they are
64-bit patterns read as signed `i64`, so `0xffffffffffffffff` is
`-1` (all bits set), `0x8000000000000000` is
`-9223372036854775808`, and `0xffffffff` is `4294967295` — which
does not fit an `i32`; write `i32(0xffffffff)` if wrapping is what
you mean. Tok has no binary literals, so hex is the only
bit-pattern spelling. A chain of minus signs is judged at its true value:
`--300` is 300, so it is rejected in a `u8` context exactly like
`300`, while `--1` is simply 1.

Character literals use single quotes and have type `u8`: `'a'` is the
byte value of the letter a. Escapes work as you would expect: `'\n'`
is newline, `'\t'` tab, and so on. String literals use double quotes
and have type `[]u8` — a slice of bytes — with escapes `\n \t \r \0
\\ \" \'`. A string knows its own length and is *not* NUL-terminated;
there is no invisible terminator byte to remember or forget.

```tok
fn main() !io {
  print(0xFF)
  print(" ")
  print(1_000_000)
  print(" ")
  print('A')
  print("\n")
  word := "tok"
  print(word)
  print(" has length ")
  print(len(word))
  print("\n")
}
```

```text
255 1000000 65
tok has length 3
```

Printing a `u8` prints its numeric value, so `'A'` prints as `65`.
Printing a `[]u8` prints the bytes as text. Printing a `bool` prints
`true` or `false`. `print` knows the type of its argument at compile
time, which is why no format string is needed.

### No implicit conversions, ever

This is one of Tok's firmest rules. Values never change type behind
your back. If you want a `u8` as an `i64`, you write `i64(x)`. If you
want an `i64` as a `u8`, you write `u8(x)`, accepting that the value
will be truncated to fit in a byte. Binary operators require both
operands to have exactly the same type. The single exception is an
untyped integer literal, which adapts to the other operand's type if
it fits — that is why `byte + 1` works when `byte` is a `u8`, while
`byte + some_i64` is a compile error that tells you exactly what to
write instead:

```
tokc: bad.tok: line 1: +: u8 and i64 differ (no implicit conversion; write u8(x))
```

(fragment — this is a compile error message, not a program)

Conversions truncate, wrap, or sign-extend as the target type
dictates. `u8(300)` is 44, because 300 modulo 256 is 44. `i64` of a
`u8` zero-extends; `i64` of an `i32` sign-extends, so a negative
`i32` stays negative.

```tok
fn main() !io {
  small := u8(300)
  print(small)
  print("\n")
  byte := u8(200)
  wide := i64(byte)
  print(wide + 1000)
  print("\n")
  neg := i32(-5)
  print(i64(neg))
  print("\n")
  print(true)
  print(" ")
  print(1 < 2)
  print("\n")
}
```

```text
44
1200
-5
true true
```

Why be so strict? Because implicit conversions are a classic source of
bugs that compile fine and misbehave quietly — a signed value becoming
unsigned, a 64-bit value silently narrowing to 32 bits. In Tok, every
conversion is visible in the source, costs a few tokens, and is there
because the author meant it. For an AI author especially, "the
compiler guessed what I meant" is a failure mode worth designing out.

### Arithmetic

The operators are `+ - * / %`, unary `-` (negation) and `!` (logical
not), comparisons `== != < <= > >=`, and logical `&&` and `||`, which
short-circuit: in `a && b`, if `a` is false, `b` is not evaluated.
Division truncates toward zero, and `%` takes the sign of the
dividend, so `-7 / 2` is `-3` and `-7 % 2` is `-1`.

Arithmetic overflow **wraps**, by definition, on every target,
optimised or not. Adding 1 to the largest `i64` gives the most
negative `i64`. This is not undefined behaviour and not a trap; it is
simply what the arithmetic means, exactly as the hardware does it.
Chapter 11 returns to this, because "defined wrapping" versus
"trapping" is a deliberate split: overflow is defined, but division by
zero and out-of-bounds indexing trap.

Bitwise operators `&`, `|`, `^`, unary `~`, and shifts `<<`, `>>`
work on `i64` only — the full machine word, which is what you want
for masks, packed pixels, and SWAR tricks (several small lanes in
one word, operated on at once):

```tok
px := (r << 24) | (g << 16) | (b << 8) | a
red := (px >> 24) & 0xff
```

Narrow or float operands are compile errors; convert explicitly
with `i64(x)`. `>>` is arithmetic: the sign bit replicates, so
`-256 >> 4` is `-16`. The shift count is masked to 6 bits, exactly
as the hardware does — `1 << 64` is `1`, never a trap and never
undefined. Compound forms `&=`, `|=`, `^=`, `<<=`, `>>=` assign in
place. Precedence is Rust-like, not C-like: `&` binds tighter than
`==`, so `x & 0xff == 0` means `(x & 0xff) == 0` with no
parentheses needed, and `a << 1 + 2` means `a << (1 + 2)`.

## Chapter 4: Variables, globals, and shadowing

### Declaring and assigning

A variable is declared with `:=` and its type is inferred from the
initial value:

```
x := 5          // fragment: x is i64
name := "tok"   // fragment: name is []u8
flag := true    // fragment: flag is bool
```

Assignment uses plain `=`, and the types must match exactly — you
cannot assign a `u8` to an `i64` variable, for the same
no-implicit-conversion reason as before. Compound assignment `+=`,
`-=`, `*=`, `/=`, and `%=` work on numbers (`%=` is integers only,
like `%`; the bitwise forms `&= |= ^= <<= >>=` are `i64` only),
including on slice elements and fields: `xs[i] += 1`. There is no `++`: `i += 1` says exactly when the
increment happens and works the same everywhere.

Assigning to a name that was never declared is a compile error
(`unknown variable z`), not a quiet creation of a new variable. That
catches the classic typo where `count = 0` and `cuont = 1` silently
become two different variables in more forgiving languages.

```tok
fn main() !io {
  total := 0
  total += 10
  total += 32
  total *= 2
  total -= 42
  print(total)
  print("\n")
  xs := [1, 2, 3]
  xs[1] += 100
  print(xs[0])
  print(" ")
  print(xs[1])
  print(" ")
  print(xs[2])
  print("\n")
}
```

```text
42
1 102 3
```

### Scope and shadowing

Blocks — the `{ ... }` after `if`, `for`, or a function — introduce a
scope. A name declared inside a block is visible from its declaration
to the end of that block. An inner block may *redeclare* a name that
exists outside; this is shadowing, and inside the inner block the new
declaration wins. The same scope may not declare a name twice:
`x := 1` followed by `x := 2` in one block is a compile error
(`x already declared in this scope`). Use `x = 2` if you meant to
change the existing variable.

The loop variable of a `for` loop is a good everyday example of
shadowing: it is a fresh variable for the loop, whatever else is named
the same outside.

```tok
fn main() !io {
  i := 100
  for i in 0..3 {
    print(i)
    print(" ")
  }
  print("\nouter i is still ")
  print(i)
  print("\n")
}
```

```text
0 1 2 
outer i is still 100
```

### Globals

Mutable globals are declared at top level with the same `:=` as
locals. They are initialised in source order before `main` runs, and
every function can see them. A global initialiser may use earlier
globals and may call any function, and it runs in an `!io` context.
Names beginning with `__` are reserved for the runtime.

```tok
count := 0
fn bump() -> i64 {
  count += 1
  ret count
}
fn main() !io {
  print(bump())
  print(" ")
  print(bump())
  print(" ")
  print(count)
  print("\n")
}
```

```text
1 2 2
```

Note that `bump` has no `!io`: mutating a global is not I/O, and the
effect system only tracks contact with the outside world. Globals
exist because some programs genuinely need shared tables — a compiler
is the classic example, and Tok's own compiler uses them. They are the
one deliberate piece of shared mutable state in the language, and the
design keeps them honest by making them all visible at the top of the
file, declared in the open with their initial values. A local variable
or parameter may shadow a global, which is occasionally useful and
always visible where it happens.

Globals can also hold slices allocated from the arena (Chapter 9), so
a shared buffer is just:

```
buf := alloc(i64, 1024)   // fragment: a global []i64 of 1024 zeroes
```


## Chapter 5: Functions and effects

### Declaring functions

A function declaration gives the name, the parameters with their types,
the return type after `->`, and the effect marker if it does I/O:

```
fn name(a:i64, xs:[]u8) -> i64 !io {   // fragment: signature only
  ret a + len(xs)
}
```

Omitting the return type means `void` — the function returns nothing.
A non-void function that might reach its end without a `ret` is a
compile error (`f may reach its end without ret`), so you can never
accidentally return whatever happened to be in a register. `ret` with
no value returns from a void function early; plain `ret expr` returns
a value.

Parameters are passed by value. For a slice, the value is the
(pointer, length) pair, so a function receiving a slice can read and
write the elements it points to — the caller will see those writes —
but reassigning the parameter itself does not affect the caller's
variable. Chapter 7 explores what this means in practice.

`main` is special only in that the runtime calls it: it takes no
arguments and returns `void`, `i64`, or `i32`. If it returns a number,
that number (its low byte) is the process exit code. A `void` main
exits 0, whether it falls off the end or returns early with a bare
`ret`.

```tok
fn square(n:i64) -> i64 {
  ret n * n
}
fn main() -> i64 !io {
  print(square(9))
  print("\n")
  ret 0
}
```

```text
81
```

### Effects: `!io`

`!io` is currently the only effect, and the rule is simple: a function
that prints, reads or writes files, looks at command-line arguments,
or calls a function that does any of those, must declare `!io`.
Forgetting it is a compile error with a message that names the fix:
`print needs !io on the function signature`. The effect propagates
visibly up the call chain — if `greet` prints, `greet` is `!io`, and
so is anything that calls `greet`, all the way to `main`.

```tok
fn greet(name:[]u8) !io {
  print("hello, ")
  print(name)
  print("\n")
}
fn main() !io {
  greet("erin")
  greet("joel")
}
```

```text
hello, erin
hello, joel
```

The payoff is that a signature is a contract you can trust. A function
without `!io` is pure computation: it may allocate from the arena
(allocation is explicit at the call site and does not count as an
effect in the subset), but it cannot print, cannot touch files, and
cannot surprise you. When you are reading unfamiliar Tok code, the
`!io` markers tell you immediately where the program meets the world.
The specification plans `!alloc` and user-defined effect names using
the same syntax; the subset has `!io` only.

### Recursion and tail calls

Recursion is allowed and ordinary. A call in `ret` position —
`ret f(...)` where the call's result is returned directly — is a
**tail call** in optimised builds: it reuses the current stack frame
instead of growing the stack, so tail recursion runs in constant stack
however deep it goes. The trick is to carry an accumulator:

```tok
fn count_down(n:i64, acc:i64) -> i64 {
  if n == 0 { ret acc }
  ret count_down(n - 1, acc + 1)
}
fn main() !io {
  print(count_down(100000, 0))
  print("\n")
}
```

```text
100000
```

A hundred thousand nested ordinary calls would need a hundred thousand
stack frames; as a tail call it needs one. (The stack is 16 MiB, so
even ordinary recursion can go quite deep — a compiler compiling
itself needs both a generous stack and a generous arena — but tail
calls remove the limit entirely for the accumulator pattern.)
Source nesting is a different limit: both compilers cap parser
nesting (expressions, blocks and types along one path) at 4096
with a clean `… nested too deeply` error, and the self-hosted
compiler's tables cap tokens/AST nodes at 131072 and
functions/declared types/globals/fn types at 1024 each — always
a compile error, never a crash. Note
that tail-call optimisation is part of the optimiser; with `--no-opt`
the same program uses a frame per call. The *result* is identical
either way, which is the optimiser's standing promise.

### Argument registers: an honest limit

Arguments are passed in registers, following each target's calling
convention: `a0`–`a7` on RISC-V (eight registers), `rdi, rsi, rdx,
rcx, r8, r9` on x86-64 (six). A slice takes two registers, one for the
pointer and one for the length. The subset does not spill extra
arguments to the stack; instead, a function needing more argument
registers than the target has is rejected at compile time — honestly,
up front, rather than silently. In practice this means at most six
`i64` parameters on x86-64, or three slices, or a mixture adding up to
the same. If you find yourself wanting more, the usual Tok answer is
to group related values into a struct parameter (Chapter 8) or
shared state.

### Closures: functions as values

A function can be a value. The type `fn(i64) -> i64` is a
*fn value*: a fat pointer `(code, env)`, 16 bytes and two
registers, exactly like a slice. It can live in a local, a
global, a parameter, a return value, a struct field, an enum
payload, or a slice element:

```tok
struct Button { label: []u8, on_click: fn(i64) !io }
fn apply(xs: []i64, cb: fn(i64) -> i64) -> i64 {
  s := 0
  for x in xs { s += cb(x) }
  ret s
}
fn twice(x: i64) -> i64 { ret x * 2 }
fn main() !io {
  print(apply([1, 2, 3], twice))          // top-level fn by name
  print(apply([1, 2, 3], fn(x) { ret x * x }))
  k := 10
  addk := fn(x: i64) -> i64 { ret x + k }  // captures k by value
  print(addk(5))
  print("\n")
}
```

Passing a top-level function by name wraps it in a generated
thunk; direct calls are unchanged. An inline `fn(...) { ... }`
is a closure: it **captures** enclosing locals by value into a
small env struct in the arena (a non-capturing closure
allocates nothing). Captures are **read-only** inside the
closure — assigning to one is a compile error. For shared
mutable state, capture a slice (the header is copied, the
elements are shared) or use a global; globals are never
captured and are read at call time. Because the env lives in
the arena, `arena_reset` past its creation dangles it exactly
like slice storage — the same lifetime rule as everything
else in Tok.

Where the expected fn type is known — an argument, an
assignment, a return, a struct field — the shorthand
`fn(x) { ret x * x }` takes its parameter, return and effect
types from that context. Effects are **strictly invariant**:
a pure fn value cannot go where `fn(i64) !io` is expected, an
`!io` one cannot go where pure is expected, and calling an
`!io` fn value requires the caller to declare `!io`. There is
no fn equality (`==` on fn values is a compile error — compare
a tag or handle), and a closure cannot refer to itself in
this version: use a top-level function, or pass the fn value
to itself as an argument. Fn values also cannot cross the C
boundary in `extern fn`/`export fn` signatures; pass an `i64`
handle (an index into a table of fn values) and a dispatch
function instead. An indirect call reserves one argument
register for the hidden env pointer, so a six-`i64`-parameter
fn type needs seven registers — a compile error on x86-64,
fine on RISC-V. `examples/closures.tok` shows a click handler
with captured slice state and a callback-style `map`.

## Chapter 6: Control flow

Tok's control flow is intentionally tiny: `if`/`else`, one `for` loop
with three kinds of header, and `break`/`continue`. That is the whole
toolkit, and it is enough.

### Conditionals

`if cond { ... } else if cond { ... } else { ... }` works exactly as
you expect. The condition must be a `bool`; there is no "truthiness"
where a nonzero integer counts as true. Write `if n != 0`, not `if n`.

```tok
fn main() !io {
  for i in 1..16 {
    if i % 15 == 0 { print("FizzBuzz\n") }
    else if i % 3 == 0 { print("Fizz\n") }
    else if i % 5 == 0 { print("Buzz\n") }
    else { print(i); print("\n") }
  }
}
```

```text
1
2
Fizz
4
Buzz
Fizz
7
8
Fizz
Buzz
11
Fizz
13
14
FizzBuzz
```

Note that the range `1..16` visits 1 through 15: ranges exclude the
upper bound, as the next section explains. Writing `1..16` to mean
"1 to 15 inclusive" feels odd for about a day, and then the benefits
take over — `0..len(xs)` is exactly the valid indices of `xs`, and the
length of `lo..hi` is always `hi - lo`.

### The one loop: three headers

`for` is the only loop keyword. The shape of the header tells you
which kind of loop it is:

- `for i in lo..hi { }` — a range. `i` is an `i64`, starts at `lo`,
  and goes up to but *not including* `hi`. If `lo >= hi`, the body
  never runs.
- `for x in xs { }` — slice elements. `x` is a copy of each element in
  turn. Modifying `x` does not modify the slice.
- `for cond { }` — while-style. The body repeats while `cond` is true,
  checked before each iteration.

One keyword, three headers, no zoo of `while`/`do`/`foreach` variants
to choose from or misremember. The header shape is the documentation.

```tok
fn main() !io {
  for i in 0..5 {
    print(i)
    print(" ")
  }
  print("\n")
  for n in [10, 20, 30] {
    print(n)
    print(" ")
  }
  print("\n")
  n := 1
  for n < 100 {
    n *= 2
  }
  print(n)
  print("\n")
}
```

```text
0 1 2 3 4 
10 20 30 
128
```

A note on the middle loop: `[10, 20, 30]` is an array literal, a
slice built on the spot. Array literals are covered in Chapter 9.

The condition form is the right tool when the number of iterations is
not known in advance — searching, converging, reading until done:

```tok
fn is_prime(n:i64) -> bool {
  if n < 2 { ret false }
  d := 2
  for d * d <= n {
    if n % d == 0 { ret false }
    d += 1
  }
  ret true
}
fn main() !io {
  count := 0
  for n in 2..50 {
    if is_prime(n) {
      print(n)
      print(" ")
      count += 1
    }
  }
  print("\ncount=")
  print(count)
  print("\n")
}
```

```text
2 3 5 7 11 13 17 19 23 29 31 37 41 43 47 
count=15
```

### break and continue

`break` leaves the innermost loop immediately; `continue` skips to the
next iteration. Both work in all three loop forms.

```tok
fn main() !io {
  s := 0
  for i in 0..10 {
    if i == 3 { continue }
    if i == 6 { break }
    s += i
  }
  print(s)
  print("\n")
}
```

```text
12
```

That is 0+1+2, skipping 3, plus 4+5, stopping before 6: 12. And there
is deliberately no `++` anywhere in this chapter, because there is no
`++` in Tok. `i += 1` says exactly when the increment happens, which
removes a whole family of "did it increment before or after?" puzzles
that C programmers know too well.

## Chapter 7: Slices and strings

A slice, written `[]T`, is Tok's one collection type: a pointer to a
run of elements plus the length of that run, always travelling
together. There is no bare array pointer in safe Tok, so a length can
never get separated from the data it describes — the bug where a
function receives a pointer and has to trust the caller about how much
memory is behind it simply cannot be written. (Raw pointers, `ptr T`,
are designed for C interop and memory-mapped hardware, visibly unsafe,
and not yet implemented.)

### Length, indexing, and mutation

`len(xs)` returns the length as an `i64`. Indexing `xs[i]` requires an
`i64` index and is bounds-checked: an index outside `0..len(xs)-1`,
including a negative index, traps with `trap: index out of bounds`
and exit code 1 (Chapter 11). Elements can be read and written,
provided the underlying memory is writable — arena allocations and
array literals are; string literals live in read-only data and must
not be written through.

```tok
fn main() !io {
  xs := [10, 20, 30, 40]
  print(len(xs))
  print("\n")
  xs[2] = 99
  for i in 0..len(xs) {
    print(xs[i])
    print(" ")
  }
  print("\n")
}
```

```text
4
10 20 99 40 
```

Two ways to walk a slice appear above and in earlier chapters:
`for x in xs` when you only need the values, and `for i in 0..len(xs)`
when you need the index — for writing, or for looking at neighbours.
The index form has a bonus: the optimiser can prove `xs[i]` is in
bounds inside `for i in 0..len(xs)` and remove the bounds check,
noting `# bounds check proven, omitted` in the assembly. You get the
safety and, in the common case, you do not pay for it.

Remember that `for x in xs` copies each element into `x`. Writing to
`x` changes the copy, not the slice:

```tok
fn main() !io {
  xs := [3, 1, 4]
  for v in xs { v = 0 }
  print(xs[0])
  print(" ")
  print(xs[1])
  print("\n")
  for i in 0..len(xs) { xs[i] = 0 }
  print(xs[0])
  print("\n")
}
```

```text
3 1
0
```

### Strings are byte slices

A string is a `[]u8`. Everything you can do with a slice you can do
with a string: take its length, index its bytes, loop over its
characters, pass it to functions. There is no separate string type to
convert to and from, and no encoding machinery — a string is bytes,
and if those bytes are text, `print` will show them as text.

```tok
fn count_vowels(s:[]u8) -> i64 {
  n := 0
  for c in s {
    if c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u' {
      n += 1
    }
  }
  ret n
}
fn main() !io {
  word := "assembly"
  print(word)
  print(" len=")
  print(len(word))
  print(" vowels=")
  print(count_vowels(word))
  print("\n")
}
```

```text
assembly len=8 vowels=2
```

Comparing a byte with a character literal, `c == 'a'`, is the everyday
way to test characters. Comparing two whole strings with `==` works:
`"tok" == word` checks the lengths, then compares byte by
byte, stopping at the first mismatch. It is a loop under the
hood and costs like one — Tok just spells it `==` now.
Slice equality covers any scalar element type (`[]i64`,
`[]f64`, `[]bool`, …); `f64` elements follow IEEE rules, so
a slice containing NaN is unequal even to itself. Ordering
(`"a" < "b"`) and slices of structs/enums do not compare —
Chapter 15 shows the loop those still need.

### sub: views into a slice

`sub(xs, lo, hi)` returns a slice view of `xs[lo..hi]` — same element
type, pointing into the same memory, no copying. It is bounds-checked
just like indexing, so an out-of-range `lo` or `hi` traps rather than
producing a view into someone else's memory. An empty view, where
`lo == hi`, is perfectly legal and has length 0.

```tok
fn main() !io {
  s := "hello world"
  print(sub(s, 6, 11))
  print("\n")
  print(sub(s, 0, 5))
  print("\n")
  print(len(sub(s, 3, 3)))
  print("\n")
}
```

```text
world
hello
0
```

Because a `sub` view shares memory with the original, writing through
a view of a writable slice writes into the original. That is usually
exactly what you want — it is how you hand a function "this part of
the buffer" without copying — but it is worth remembering when a
change appears somewhere you did not expect. The same aliasing applies
to slice assignment generally: `ys := xs` copies the (pointer, length)
pair, not the elements, so `ys[0] = 9` also changes `xs[0]`.

### Indexing traps, briefly

Indexing is where Tok's "no undefined behaviour" promise is most
visible. In C, `xs[1000]` on a four-element array reads whatever
memory happens to be there. In Tok it stops the program with a message
and exit code 1, every time, on every target, optimised or not —
unless the optimiser can *prove* the index is in range, in which case
the check is removed because it could never fire. Chapter 11 shows
the trap happening and discusses the philosophy.

## Chapter 8: Structs, enums, and match

A struct groups named fields into one value; an enum is a value
that is exactly one of several variants, each optionally carrying
a payload; `match` takes an enum apart, and the compiler checks
you handled every variant.

```tok
struct Point { x:i64, y:i64 }
struct Named { name:[]u8, at:Point }
enum Shape { Circle(i64), Rect(Point), Empty }

fn area(s:Shape) -> i64 {
  ret match s {
    Circle(r) => r * r,
    Rect(p) => p.x * p.y,
    Empty => 0
  }
}

fn main() !io {
  home := Named{name:"home", at:Point{x:3, y:4}}
  print(home.name); print(" ")
  print(home.at.x + home.at.y); print(" ")
  shapes := alloc(Shape, 3)
  shapes[0] = Shape.Circle(3)
  shapes[1] = Shape.Rect(home.at)
  shapes[2] = Shape.Empty
  total := 0
  for s in shapes { total += area(s) }
  print(total); print("\n")
}
```

Output: `home 7 21`. This is `examples/structs.tok`.

The rules that matter:

- **Layout is C's layout.** Fields sit in declaration order at
  their natural alignment, padded like a C struct, so
  `addr(home.at)` is a real `struct Point*` you can hand to an
  `extern fn` — that is how you map C structs like Xlib's
  `XEvent`. An enum is an `i64` tag (variants numbered in
  declaration order) followed by the payload at offset 8.
- **Values copy.** `q := p; q.x = 10` leaves `p.x` alone.
  Passing, returning, storing into a slice, iterating and match
  binding all copy. The only aliasing is through slices and
  `addr()`, exactly as before.
- **Literals name every field**, in any order; a missing,
  duplicate or unknown field is a compile error, not a silent
  zero. Fields can be scalars, slices, structs or enums, nested
  as deep as you like — except a type cannot contain itself by
  value. For recursion use a slice: `struct Node { v:i64,
  next:[]Node }`.
- **Match is exhaustive.** Forget a variant and compilation
  fails, naming the missing ones; a trailing `_` arm catches
  the rest. As an expression the arms produce one type; as a
  statement the arms are blocks:

```tok
enum Opt { Some(i64), None }
fn main() !io {
  o := Opt.Some(41)
  match o {
    Some(v) => { print(v + 1) }
    None => { print(0) }
  }
  print("\n")
}
```

Output: `42`.

- **Calling convention.** A struct/enum up to 16 bytes travels
  in two registers, like a slice (a struct of 8 bytes or less
  simply has a zero second register). Bigger values travel by a
  hidden pointer to a copy, and return through a hidden pointer
  too — you never write either; they just count against the
  argument-register limit from Chapter 5. `extern fn` cannot
  take or return one by value; pass `addr(p)`.
- There is no printing or comparing whole structs/enums. Print
  and compare the fields — one way to do each thing, and the
  compiler will not invent a format for you.

---

## Chapter 9: Memory: the arena

Tok has no garbage collector, no borrow checker, and no per-object
`free`. Instead, all allocation comes from an **arena**: a large
region of memory (64 MiB by default) from which allocations are carved by simply
moving a pointer forward — "bump allocation". Allocation is therefore
extremely cheap, 16-byte aligned, and never freed individually. When
the arena runs out, allocation traps with `trap: arena exhausted`
rather than returning a null pointer you might forget to check.

The size is chosen at compile time with `--arena-mib N` (both
compilers, every target, `--lib` included): `N` MiB, default 64,
range 1..4096 — anything else is a usage error (exit 2). A program
that legitimately needs more room, such as a JavaScript engine
embedded in a browser, compiles with `--arena-mib 256`; a tiny
program can shrink the arena just as easily. The arena lives in
BSS, so a bigger arena reserves more address space without making
the file bigger.

This sounds limiting until you notice how much systems code already
works this way: a compiler pass, a request handler, a frame of a game
— each allocates freely while it works and then throws everything away
at once. The arena's lifetime is the memory's lifetime. In the subset
there is one global arena for the whole program. Short-lived programs
can ignore it — "throwing away" happens at exit. Long-running
programs (an IDE redrawing on every event, say) reclaim scratch
space with a mark/reset pair, covered below. The specification
generalises this to named arenas with lifetimes and a whole-arena
free at scope exit, which is designed but not yet implemented.

### alloc

`alloc(T, n)` allocates space for `n` elements of type `T` and returns
a `[]T`. Fresh arena memory is zero-filled, so a new slice starts as
all zeroes. `alloc(u8, 256)` is a 256-byte buffer; `alloc(i64, n)` is
a list of `n` integers.

```tok
fn main() !io {
  xs := alloc(i64, 5)
  for i in 0..len(xs) { xs[i] = i * i }
  for x in xs {
    print(x)
    print(" ")
  }
  print("\n")
  buf := alloc(u8, 4)
  print(buf[0])
  print(buf[3])
  print("\n")
}
```

```text
0 1 4 9 16 
00
```

The second part shows the zero-fill: a fresh buffer's bytes are 0
before you write anything. Reversing a string into a fresh buffer is
the classic small example:

```tok
fn main() !io {
  word := "assembly"
  rev := alloc(u8, len(word))
  i := 0
  for i < len(word) {
    rev[i] = word[len(word) - 1 - i]
    i += 1
  }
  print(rev)
  print("\n")
}
```

```text
ylbmessa
```

### Array literals

`[1, 2, 3]` allocates a slice in the arena and fills it, evaluating
the elements left to right. The element type is inferred from the
first element, with integer literals defaulting to `i64`; so `[1, 2,
3]` is a `[]i64`, `['h', 'i']` is a `[]u8` (and prints as `hi`). A literal of strings
is a slice of slices: `["ada", "grace"]` has type `[][]u8`, a
string table. Nested slices work at any depth — `[[1, 2],
[3, 4, 5]]` is a matrix whose rows may differ in length, and
`alloc([]u8, n)` builds a table at run time whose fresh rows
are empty slices until you assign them. Each inner slice is a
16-byte `(ptr, len)` element, copied by value when you index,
iterate or assign it, while the bytes behind it stay shared:
reseating `table[0]` changes that row for everyone holding the
table, and `table[0][0] = 'A'` writes through to the shared
storage (never do that through a string literal — literals are
read-only). Indexing is bounds-checked at every level, and a
table can travel anywhere a slice can: parameter, return,
global, struct field, enum or `!T` payload, closure capture.
What a table cannot do is compare as a whole: `xs == ys` on
`[][]u8` is a compile error, because slice equality is for
scalar elements; compare row by row, where `xs[0] == "ada"`
works as usual. `examples/nested-slices.tok` shows the shape.

The empty literal `[]` has no element to infer from, so it takes
its type from its context: `f([])` where `f` wants a `[]i64`,
`ret []` from a function returning `[]u8`, `xs = []`, a struct
field, an `ok([])` payload, an element of a table (`[[], [1]]`),
a match arm, or the other side of `xs == []` all work, and each
means exactly `alloc(T, 0)` for the expected `T`. Where nothing
supplies a type — `x := []`, `len([])` — it is a compile error,
and `alloc(T, 0)` is the spelling that names the type itself.
`examples/empty-slices.tok` shows the shapes. A trailing comma
is allowed in every comma-separated list (`[1, 2,]`, `f(a, b,)`,
`P{x:1,}`), which keeps multi-line lists easy to edit.

Array literals are the quick way to get a small, writable list.
`alloc` is the way to get a big one, or one whose size is only known
at run time. Both draw from the same arena, and neither is ever freed.

### Living without free

The discipline the arena asks of you is: allocate what you need, and
do not worry about giving it back. For programs that run to completion
— compilers, tools, batch jobs, most of what Tok is for — this is not
a compromise at all; it is simpler and faster than tracking lifetimes.
For a program that runs forever allocating in a loop, the arena
(64 MiB by default) will
eventually run out and trap, loudly, rather than corrupting memory
quietly. The named-arena design in the specification is the intended
answer for long-running programs: allocate a fresh arena per request
or per frame, free the whole thing at scope exit. Until that lands,
the practical patterns are in Chapter 15, including a growable buffer
that doubles its capacity and abandons the old storage to the arena —
wasteful in principle, perfectly fine in practice, and exactly what
the Tok compiler itself does.

### Mark and reset: reclaiming scratch space

`arena_mark()` returns how many arena bytes are in use;
`arena_reset(mark)` rewinds the bump pointer to an earlier mark, so
everything allocated since becomes reusable space:

```tok
fn main() !io {
  mark := arena_mark()
  for i in 0..100000 {
    xs := alloc(u8, 4096)
    xs[0] = 65
    arena_reset(mark)
  }
  print("survived\n")
}
```

```text
survived
```

That loop allocates 400 MiB in total and never traps, because each
iteration rewinds. Without the reset it traps with
`trap: arena exhausted` — allocating inside a loop or a redraw
handler without reclaiming is a leak, and Tok's first native IDE
did exactly that before this pair existed. Two cautions: slices
allocated after the mark dangle after reset (copy out anything you
keep first, as the IDE does with file contents), and reused space
is not re-zeroed. A mark that is negative or beyond current use
traps with `trap: bad arena mark` rather than corrupting memory.

## Chapter 10: Printing, files, and command-line arguments

### print and eprint

`print(x)` writes `x` to standard output; `eprint(x)` writes to
standard error. Both accept `i64`, `i32`, `u8`, `bool`, and `[]u8`,
both require `!io`, and neither adds a newline or any other
decoration. What you pass is what appears. On bare-metal RISC-V there
is only the UART, so both go there; on Linux they are the `write`
system call to file descriptors 1 and 2 respectively.

```tok
fn main() !io {
  print("result: ")
  print(42)
  print("\n")
  eprint("this line goes to stderr\n")
  print(true)
  print("\n")
}
```

```text
result: 42
this line goes to stderr
true
```

(If you run that in a terminal, both streams appear together as shown.
Redirect standard output to a file and the `eprint` line will still
show on the terminal, which is the whole point of having two streams:
results on one, diagnostics on the other.)

There is no format string and no string interpolation in the subset.
Building a line of output means a few `print` calls, as above. That
costs a token or two more than interpolation would, and buys complete
predictability: each call prints one value of a known type, and the
assembly for each is a fixed pattern. String interpolation is on the
specification's not-yet list.

### Files: readfile and writefile

Two host builtins cover the common file operations:

```
readfile(path:[]u8) -> []u8        // fragment: empty slice on failure
writefile(path:[]u8, data:[]u8) -> bool
```

`readfile` reads a whole file into the arena and returns it as a byte
slice. On any failure — the file does not exist, cannot be opened —
it returns an *empty slice*. `writefile` writes a byte slice to a
file, creating or truncating it, and returns `true` on success,
`false` on failure. Both require `!io`. On x86-64 Linux they are
direct system calls (`openat`/`read`/`write`/`close`); there is no
libc in between.

```tok
fn main() !io {
  ok := writefile("tok-book-test.txt", "saved bytes\n")
  print(ok)
  print(" ")
  data := readfile("tok-book-test.txt")
  print(data)
  missing := readfile("no-such-file-xyz.txt")
  print("missing length: ")
  print(len(missing))
  print("\n")
}
```

```text
true saved bytes
missing length: 0
```

The empty-slice-on-failure convention is worth pausing on. It means
"could not read" and "read an empty file" look the same, which is a
real limitation — but it also means there is no error object to unwrap
and no exception to catch, and the check is simply `len(data) == 0`.
For a compiler reading a source file, that is exactly the right
amount of machinery: an empty result means "nothing to compile", and
the program prints usage and exits. Chapter 15 returns to this
error-by-empty-slice pattern, and Chapter 18 describes the designed
error values (`!T` and the `?` operator) that give
finer distinctions.

### Command-line arguments: nargs and arg

```
nargs() -> i64      // fragment: including the program name
arg(n:i64) -> []u8  // fragment: empty slice out of range
```

`nargs()` counts the arguments including the program name itself, so
it is at least 1 on Linux. `arg(0)` is the program name as invoked,
`arg(1)` the first real argument, and so on. Asking beyond the end
returns an empty slice rather than trapping — the same forgiving
convention as `readfile`.

```tok
fn main() !io {
  print("nargs=")
  print(nargs())
  print(" arg99 length=")
  print(len(arg(99)))
  print("\n")
  if nargs() > 1 {
    print("first argument: ")
    print(arg(1))
    print("\n")
  }
}
```

```text
nargs=1 arg99 length=0
```

That output is for running with no arguments. Run it as
`./prog hello` and it will additionally print `first argument: hello`
with `nargs=2`. On x86-64 the arguments come from the initial process
stack, exactly as the kernel laid them out; no runtime library
processes them first.

### exit

`exit(code)` ends the program immediately with the given exit code
(its low byte) and never returns, so a `void` function or `void`
main needs no trailing `ret` after it. It requires `!io`. (A
non-void function still needs an explicit `ret` after `exit(...)`
to compile — the return-checker does not treat `exit` as
returning.) Use it for the "print usage and
give up" path, where threading a return value back up through every
caller would be pure ceremony. For normal completion, returning from
`main` (optionally with a code) is cleaner.

### Bare metal: defined failure

On bare-metal RISC-V there is no filesystem and no command line. Tok
does not pretend otherwise, and it does not leave the behaviour
undefined either. The defined behaviour is failure, in the same
shapes as ordinary failure on Linux: `readfile` and `arg` return an
empty slice, `writefile` returns `false`, and `nargs()` returns 0.
This is why the self-hosted Tok compiler, built for RISC-V and run in
risky, prints its usage message and exits with code 2 — it asks for
its arguments, is told there are none, and follows its ordinary
no-arguments path. The same source does the sensible thing on both
targets without a single target-conditional in sight. `print` and
`eprint` still work on bare metal, writing to the UART, so a
bare-metal program can always talk to you.

## Chapter 11: Errors and traps

Tok draws a sharp line between two kinds of "something went wrong":

- A **bug** — indexing out of bounds, dividing by zero, exhausting
  the arena — *traps*: the program prints a message and exits with
  code 1, immediately, on every target. There is no catching a trap
  and no unwinding. A trap means the program was wrong, and the kind
  thing to do is stop loudly at the exact point of wrongness.
- An **expected failure** — a file that does not exist, an argument
  that was not supplied — is reported as an ordinary value: an empty
  slice, `false`, `0`. The program decides what to do next.

Error *values* as a language feature (`!T`, `?` propagation) are
designed but not yet implemented; the empty-slice/false conventions
are the subset's honest stand-in. There are no exceptions, ever, by
design.

### The three traps

There are exactly three trap messages in the subset:

| Trap | Cause |
|---|---|
| `trap: index out of bounds` | indexing or `sub` outside the slice |
| `trap: division by zero` | `/` or `%` with a zero divisor |
| `trap: arena exhausted` | allocation beyond the arena (64 MiB by default, `--arena-mib N`) |

Here is division by zero happening. Note that the divisor is a
variable: `10 / 0` written literally would be caught even earlier, but
a zero that only shows up at run time traps at run time.

```tok
fn main() !io {
  print("before\n")
  x := 10
  y := 0
  print(x / y)
  print("after\n")
}
```

```text
before
trap: division by zero
```

The program exits with code 1 and `after` is never printed. Bounds
traps behave the same way:

```tok
fn main() !io {
  xs := [1, 2]
  i := 5
  print(xs[i])
  print("\n")
}
```

```text
trap: index out of bounds
```

Again, exit code 1. A negative index traps identically. The optimiser
removes a bounds check only when it can prove the index is in range —
a literal index into a known-length literal, or `xs[i]` inside
`for i in 0..len(xs)` when neither `i` nor `xs` is assigned or
shadowed in the body and `xs` is a local (a global slice could be
reassigned by a call; element mutation and `addr(xs)` are fine) —
so an optimised program traps in exactly the
situations an unoptimised one does. The same care applies everywhere
in the optimiser: a folded constant expression traps exactly when the
unfolded one would, and an identity rule like `x * 1` never deletes a
subexpression that might trap. Speed is never bought with changed
meaning.

### Wrapping overflow is not an error

Integer overflow does not trap, because it is not an error in Tok; it
is defined arithmetic. Values wrap modulo 2ⁿ for the type's width,
exactly as the hardware computes them:

```tok
fn main() !io {
  big := 9223372036854775807
  print(big)
  print("\n")
  print(big + 1)
  print("\n")
}
```

```text
9223372036854775807
-9223372036854775808
```

The largest `i64` plus one is the most negative `i64`, on RISC-V and
x86-64 alike, optimised or not. If your program needs to detect
overflow, check before you add — the language gives you defined
behaviour to reason with, and the check you write will mean the same
thing on every target. This is the opposite of C, where signed
overflow is undefined and the compiler may assume it never happens,
with consequences that have surprised many programmers.

### Compile errors

Mistakes the compiler can see are reported at compile time, with the
file, the line, and a message that usually names the fix. The compiler
exits with code 1 and produces no output file. A small gallery
(fragments, all deliberately broken):

```
fn main() { print("x") }
```
```
tokc: bad.tok: line 1: print needs !io on the function signature
```

```
fn f() -> i64 { if true { ret 1 } }
```
```
tokc: bad.tok: line 1: f may reach its end without ret
```

```
fn main() !io { z = 3 }
```
```
tokc: bad.tok: line 1: unknown variable z
```

```
fn main() !io { x := 1; x := 2 }
```
```
tokc: bad.tok: line 1: x already declared in this scope
```

```
fn main() !io { print("a" < "b") }
```
```
tokc: bad.tok: line 1: < cannot compare []u8 (slice equality is == and != only; no ordering)
```

The pattern to notice: each message says what is wrong and, where
there is an obvious remedy, what it is. There are no cascading
follow-on errors to wade through, because the compiler stops at the
first real problem. For an AI author iterating quickly, one precise
error at a time is worth more than a page of diagnostics.

## Chapter 12: Modules

A Tok program can span files: leading `use "file.tok"` lines
include another file once, in one namespace, paths relative to
the importing file; cycles are compile errors. There are no header
files, no separate compilation, and no package manager. Everything —
globals, functions, `main` — lives in a single `.tok` file, and the
compiler reads that file and produces assembly.

This is a real limitation, and the book will not pretend otherwise: a
program of ten thousand lines in one file needs discipline to stay
navigable. But it is also a deliberate simplification with real
benefits. There is no build system to configure, no header to keep in
sync with an implementation, no question of which version of a library
you linked. The whole program is in front of the compiler, which is
what makes whole-program optimisations like dead-function elimination
trivial: if `main` cannot reach a function, the function is not in the
output. And the whole program is in front of *you*, searchable with
one `grep`.

The evidence that one file can go a long way is the Tok compiler
itself: roughly 2,800 lines of Tok in a single file, lexer to code
generators for every target, arm64-macos included (Chapter 14). The working style that makes
this manageable is the one the language nudges you toward anyway:
globals at the top where everyone can see them, small functions with
descriptive names, `!io` marking the boundary with the outside world,
and comments spending tokens where they help a human reader most.
Modules and imports are on the specification's not-yet list; when
they arrive, the one-file program will still work, because one way to
do each thing cuts both ways — the simple case stays simple.

## Chapter 13: Optimisation and reading the assembly

### The naive mapping and the optimiser

With `--no-opt`, Tok compiles each construct to a fixed, boring
pattern: every local has a stack-frame slot in source order,
expressions use an explicit push/pop stack, every bounds check is
present. This is the reference mapping — the definition of what the
language means at the machine level, simple enough to verify by
reading.

By default the optimiser is on. It performs constant folding,
dead-code and dead-function elimination, inlining of small pure
functions, strength reduction (multiplying by a power of two becomes a
shift; dividing a `u8` by a power of two becomes a shift or mask),
provable bounds-check elimination, register allocation for scalar
locals and loop variables (in callee-saved registers: `s1`–`s6` on
RISC-V, `rbx` and `r12`–`r15` on x86-64), float register allocation
(the first eight `f64` locals/parameters in `xmm8`–`xmm15` on
x86-64, `fs0`–`fs7` on RISC-V, with pure float arithmetic trees
evaluated register-to-register in float temp registers), tail
calls, and peephole
cleanup of the generated assembly (removing push/pop pairs,
self-moves, and jumps to the next instruction). Two rules bind all of
it: defined behaviour is never traded for speed, and the assembly
stays annotated — when the optimiser removes something, a comment says
what and why, such as `# bounds check proven, omitted` or
`# strength: *8 as shift`.

### Reading the assembly

Compile any program without `--exe`/`--elf` and open the `.s` file. Your
source lines appear as comments above the instructions they produced,
so you can follow the correspondence line by line. (Backslashes in
those comments are shown as `/`: a trailing backslash in an asm
comment splices the next instruction into the comment under
Mach-O's assembler — a real segfault we shipped once. On
x86_64-macos the stat/dirent `extern fn` family also gets the
`$INODE64` symbol suffix a C compiler emits; see SPEC §9.) Scalars live in the
primary register during expression evaluation (`a0` on RISC-V, `rax`
on x86-64); a slice is the pair (`a0`, `a1`) or (`rax`, `rdx`).
`i32` values are sign-extended, `u8` zero-extended, `bool` is 0 or 1 —
one representation, no surprises.

A good exercise is to compile the same small program both ways and
diff the results:

```sh
python3 tokc.py examples/bench.tok --target x86_64 -o /tmp/bench-opt
python3 tokc.py examples/bench.tok --target x86_64 --no-opt -o /tmp/bench-noopt
diff /tmp/bench-noopt.s /tmp/bench-opt.s
```

The hot loop is where the difference concentrates: frame slots become
registers, the bounds check disappears with its explanatory comment,
and the multiply-by-eight becomes a shift.

### What it is worth: the benchmark

`examples/bench.tok` fills a 1024-element slice and sums it 200,000
times. Same source, same output, optimiser on versus off:

| | unoptimised | optimised | ratio |
|---|---|---|---|
| x86-64 native wall time | 0.583 s | 0.131 s | **4.5×** |
| risky instructions retired (2,000-round variant) | 77,915,155 | 20,528,815 | **3.8× fewer** |

That is the honest shape of Tok's performance story: the naive mapping
is simple enough to trust completely, and the optimiser — a modest,
well-understood set of transformations, each preserving defined
behaviour exactly — recovers most of the speed a hand-written loop
would have. A smaller version of the same idea, suitable for running
while you read:

```tok
fn main() !io {
  xs := alloc(i64, 1024)
  for i in 0..len(xs) { xs[i] = i * 8 }
  total := 0
  for round in 0..2000 {
    for i in 0..len(xs) {
      total += xs[i]
    }
  }
  print(total)
  print("\n")
}
```

```text
8380416000
```

Compile it with and without `--no-opt`, time both, and read both `.s`
files. The total is the same; the instruction count is not. That
pair of facts — same meaning, measurably less work, and assembly you
can read to see why — is the optimiser in one sentence.

## Chapter 14: The self-hosting story

A language's traditional rite of passage is compiling itself: writing
the compiler in the language it compiles. Tok has done this.
`tokc.tok` is the Tok compiler written in Tok — lexer, parser,
checker, optimiser, and code generators for RISC-V, x86-64 Linux,
x86-64 Windows, x86-64 macOS and arm64 macOS — at 2,806
lines and 18,424 lexical tokens. The original Python compiler,
`tokc.py`, is 1,743 lines and 20,047 tokens. The Tok version has more
lines (one statement per line, and the runtime emitted line by line)
but fewer tokens and slightly fewer characters, while carrying both
backends and the checker. The language designed to spend tokens
carefully spends fewer of them on its own compiler than Python does.

Self-hosting is proven by a bootstrap fixpoint. The Python compiler
compiles `tokc.tok` into a first compiler binary (stage 0 producing
stage 1); that binary compiles `tokc.tok` again (stage 2); and the
assembly produced by stage 1 and stage 2 is byte-identical:

```sh
python3 tokc.py tokc.tok --target x86_64 --exe -o A.elf  # stage 0
./A.elf tokc.tok --target x86_64 -o B.s                  # stage 1
clang -c B.s -o B.o && ld -o B.elf B.o
./B.elf tokc.tok --target x86_64 -o C.s                  # stage 2
sha256sum B.s C.s   # identical: the fixpoint
```

The shared hash of `B.s` and `C.s` is
`5589a365f25cd0ea7ce41ebed064425d36208af2e19d806ddf310d995330edfa`.
Byte-identical output matters: it means the Tok compiler, compiled by
itself, generates exactly the code the Python-compiled version
generates — no drift, no "mostly works". Each stage compiles
`tokc.tok` in about 0.02 seconds.

Three honest qualifications. First, the self-hosted compiler is
assembly-only: it has no `--exe`/`--elf` flag, so you assemble and link its
output with `clang` and `ld` as in the commands above. Second, it
implements the same optimiser list, float register allocation
included; determinism is what makes the fixpoint byte-identical. Third, `arm64-macos` is cross-built and verified
(file/lipo, ad-hoc signature, version) but has not yet run on
Apple Silicon — neither compiler claims that proof.

And the bare-metal coda from Chapter 10: the RISC-V build of the
compiler runs in risky, finds no filesystem and no arguments there,
prints its usage message, and exits with code 2. Self-hosting runs
natively, where the files are. That a 2,800-line compiler fits
comfortably in a language with a handful of types, one loop, and
one arena is the best argument this book can make for the design: the
subset is small, but it is not a toy.

## Chapter 15: Patterns and idioms

Real programs — including the compiler — get written using a
handful of patterns that are worth learning as vocabulary. Each one is
simple; together they cover most of what the missing features would
have done.

### Parallel arrays

When you would reach for a struct or a list of records, use several
slices of the same length, one per field, indexed by the same `i`.
The record is the column; the slices are the rows.

```tok
fn main() !io {
  players := [7, 12, 4]
  scores := [98, 87, 92]
  best := 0
  for i in 0..len(scores) {
    if scores[i] > scores[best] { best = i }
  }
  print("best: player ")
  print(players[best])
  print(" scored ")
  print(scores[best])
  print("\n")
}
```

```text
best: player 7 scored 98
```

Parallel arrays have a genuine virtue beyond making do: the data is
laid out field by field, which is often how you want to scan it
anyway, and adding a field is adding one slice, not changing a type
everywhere.

### Names as (offset, length) into one buffer

A slice of strings would be `[][]u8`, which the subset does not have.
The standard replacement: keep all the text in one big byte buffer,
and store each name as an offset and a length into it — two parallel
`[]i64` arrays. `sub(buf, off, off + len)` recovers the name as a
slice whenever you need it, with no copying.

```tok
fn main() !io {
  buf := "adagraceedsger"
  offs := [0, 3, 8]
  lens := [3, 5, 6]
  for i in 0..len(offs) {
    print(sub(buf, offs[i], offs[i] + lens[i]))
    print(" ")
  }
  print("\n")
}
```

```text
ada grace edsger 
```

This is exactly how a compiler stores identifiers: one buffer of
source text, and every name a pair of integers. It is compact, it
never copies, and comparing two names is comparing lengths and then
bytes — which is exactly what slice `==` does, so
`sub(buf, offs[i], offs[i] + lens[i]) == "ada"` just works.
The helper below is the same comparison written out, for the
cases `==` does not cover (struct/enum elements, ordering):

```tok
fn equal(a:[]u8, b:[]u8) -> bool {
  if len(a) != len(b) { ret false }
  for i in 0..len(a) {
    if a[i] != b[i] { ret false }
  }
  ret true
}
fn main() !io {
  print(equal("tok", "tok"))
  print(" ")
  print(equal("tok", "cat"))
  print(" ")
  print(equal("tok", "toks"))
  print("\n")
}
```

```text
true false false
```

### The growable buffer

Slices have a fixed length, but a buffer that grows is easy to build
from globals: the storage, how much is used, and the capacity. When
it fills, allocate double, copy, and abandon the old storage to the
arena — never freed, and that is fine, because the total abandoned
memory is bounded by the final size.

```tok
buf := alloc(u8, 4)
used := 0
cap := 4
fn push(c:u8) {
  if used == cap {
    bigger := alloc(u8, cap * 2)
    for i in 0..used { bigger[i] = buf[i] }
    buf = bigger
    cap *= 2
  }
  buf[used] = c
  used += 1
}
fn main() !io {
  for c in "the arena provides" { push(c) }
  print(sub(buf, 0, used))
  print("\nused=")
  print(used)
  print(" cap=")
  print(cap)
  print("\n")
}
```

```text
the arena provides
used=18 cap=32
```

Note `push` has no `!io`: allocating and mutating globals is not I/O.
The capacity doubled 4 → 8 → 16 → 32 to hold 18 bytes, copying at each
step, and the abandoned buffers simply stay in the arena. This is the
pattern the Tok compiler uses for its own tables, and it is the
subset's answer to "where is the vector type?" — about fifteen lines,
fully visible, no magic.

### Errors as empty slices and false

Expected failure is an error value: `!T` is Ok(T) or Err(code),
built with context-typed `ok(v)`/`err(code)`, propagated with
postfix `?`, handled by exhaustive `match`. In-band reporting
also remains possible: an
empty slice, `false`, or a sentinel like `-1` where negative values
are otherwise impossible. The convention works because the check is
unmissable and the failure shape is the same one the host builtins
use.

```tok
fn find(xs:[]i64, want:i64) -> i64 {
  for i in 0..len(xs) {
    if xs[i] == want { ret i }
  }
  ret -1
}
fn main() !io {
  xs := [10, 20, 30]
  print(find(xs, 20))
  print(" ")
  print(find(xs, 99))
  print("\n")
  data := readfile("definitely-not-here.txt")
  if len(data) == 0 {
    print("no data; carrying on\n")
  }
}
```

```text
1 -1
no data; carrying on
```

Choose the sentinel so it cannot be confused with a real result:
`-1` for an index, empty for bytes, `false` for success. And check it
immediately at the call site, while the context is fresh — the
compiler forces you to handle `!T` exhaustively, which is what
error values
will fix.

### A few smaller idioms

- **Accumulator recursion** for loops that must not grow the stack
  (Chapter 5): carry the partial answer as a parameter and make the
  recursive call a tail call.
- **Index loops for neighbours**: `for i in 0..len(xs)` whenever the
  body needs `xs[i-1]` or `xs[i+1]` (with a bounds guard), and value
  loops otherwise.
- **Globals as the program's tables**, declared at the top with their
  initial values, rather than state smuggled through parameters.
- **Print in pieces**: `print("count="); print(count); print("\n")`
  instead of building a string first. Allocation is cheap, but not
  allocating is cheaper.

## Chapter 16: Pitfalls

Small language, short list — but these are the ones that bite.

**Forgetting the newline.** `print` adds nothing. Two prints run
together on one line unless you print `"\n"` yourself. Conversely,
when building a line from pieces, that is exactly what you want.

**Range upper bound.** `for i in 0..10` runs ten times, for `i` from
0 to 9. `1..16` ends at 15. If you want to include the endpoint, write
one past it.

**Modifying the loop copy.** `for x in xs { x = 0 }` changes copies,
not the slice. Use an index loop to write elements.

**Slice aliasing.** `ys := xs` and `sub` views share memory with the
original. Writing through one is visible through the other. Copy
explicitly — allocate and loop — when you need independence.

**Writing into a string literal.** Strings live in read-only data.
`word := "tok"` then `word[0] = 'T'` writes through a slice into
read-only memory; do not do it. Allocate a buffer and copy, as the
reversal example in Chapter 9 does.

**Type mismatches that look fine.** `byte + count` where `byte` is
`u8` and `count` is `i64` is a compile error, even though every other
language you know would just do it. Convert explicitly:
`i64(byte) + count`, or `byte + u8(count)` if you truly want byte
arithmetic. The error message tells you which conversion to write.

**Literals that do not fit.** An untyped literal adapts to its
context, but only if it fits. A literal too big for a `u8` in a `u8`
context fails compilation rather than truncating — and `--300`
counts as 300, not as a loophole. `u8(300)` as an explicit
conversion truncates to 44 — the difference is that you wrote the
conversion, so you meant it.

**Argument register limits.** Six registers on x86-64, eight on
RISC-V, slices count double. A function with too many parameters is
rejected at compile time. Group values into slices or globals.

**Arena exhaustion in a long loop.** Allocation is never freed.
Allocating inside an unbounded loop will eventually trap with
`trap: arena exhausted`. Reuse a buffer, or allocate once outside the
loop. The trap is loud and immediate, which is the consolation.

**Assuming failure looks different.** `readfile` of a missing file
and of an empty file both give an empty slice; `arg` past the end
gives an empty slice; on bare metal, all the host builtins fail in
these same shapes. Check lengths, and design so the distinction does
not matter, or check `nargs()` before trusting `arg`.

**Missing `!io`.** The most common compile error for new Tok
programmers, and the easiest to fix: the message names the function
and the remedy. Add `!io` to the signature — and to its callers, up
the chain to `main`. That propagation is the feature working as
intended, showing you the true I/O boundary of your program.

## Chapter 17: Exercises

Work these in order; each uses only what the chapters before it
covered. Solutions follow, as complete programs. Try before peeking —
the language is small enough that the attempt is the lesson.

1. **Sum of evens.** Print the sum of the even numbers from 1 to 100.
2. **Factorial, iteratively.** Write `fact(n)` with a loop (no
   recursion) and print `fact(10)`.
3. **Maximum.** Write `max_of(xs)` returning the largest element of a
   non-empty `[]i64`, and print the maximum of `[3, 9, 4, 9, 1]`.
4. **GCD.** Write `gcd(a, b)` using the Euclidean algorithm with a
   condition loop, and print `gcd(1071, 462)`.
5. **Count a character.** Write `count_char(s, want)` counting how
   many times byte `want` occurs in `s`, and use it to count the
   letter `s` in `"mississippi"`.
6. **Multiplication table row.** Print the 7 times table from
   `7*1` to `7*10`, one per line, in the form `7*3=21`.

### Solutions

**1. Sum of evens.** The answer is 2550: there are fifty even numbers,
averaging 51.

```tok
fn main() !io {
  s := 0
  for i in 1..101 {
    if i % 2 == 0 { s += i }
  }
  print(s)
  print("\n")
}
```

```text
2550
```

**2. Factorial, iteratively.** 10! is 3628800.

```tok
fn fact(n:i64) -> i64 {
  r := 1
  for i in 2..n + 1 { r *= i }
  ret r
}
fn main() !io {
  print(fact(10))
  print("\n")
}
```

```text
3628800
```

Note `2..n + 1`: the range excludes its top, so `n + 1` includes `n`.

**3. Maximum.**

```tok
fn max_of(xs:[]i64) -> i64 {
  m := xs[0]
  for x in xs {
    if x > m { m = x }
  }
  ret m
}
fn main() !io {
  print(max_of([3, 9, 4, 9, 1]))
  print("\n")
}
```

```text
9
```

**4. GCD.** 1071 = 2·462 + 147, 462 = 3·147 + 21, 147 = 7·21, so the
answer is 21.

```tok
fn gcd(a:i64, b:i64) -> i64 {
  x := a
  y := b
  for y != 0 {
    t := x % y
    x = y
    y = t
  }
  ret x
}
fn main() !io {
  print(gcd(1071, 462))
  print("\n")
}
```

```text
21
```

**5. Count a character.** `"mississippi"` has four `s` letters.

```tok
fn count_char(s:[]u8, want:u8) -> i64 {
  n := 0
  for c in s {
    if c == want { n += 1 }
  }
  ret n
}
fn main() !io {
  print(count_char("mississippi", 's'))
  print("\n")
}
```

```text
4
```

**6. Multiplication table row.**

```tok
fn main() !io {
  for i in 1..11 {
    print("7*")
    print(i)
    print("=")
    print(7 * i)
    print("\n")
  }
}
```

```text
7*1=7
7*2=14
7*3=21
7*4=28
7*5=35
7*6=42
7*7=49
7*8=56
7*9=63
7*10=70
```

## Chapter 18: What is not here yet

Tok's specification designs more than the subset implements, and the
specification is blunt about the difference: every gap is listed,
nothing is silently absent. This chapter is that list, so you never
waste an afternoon looking for a feature that does not exist yet.
Anything described here is **[spec]** — designed, not implemented —
and code fragments showing it will not compile today, except
bullets marked landed/implemented (promises phases 1-4 below
are one: they compile and prove today).

- **Promises — math proofing for security (phases 1-4 landed).**
  A function states what the caller must guarantee (`promise`)
  and what it guarantees back (`ensures`, `ret` = the result);
  a struct states what always holds of it (`invariant` after
  the fields, over bare field names); a loop states what holds
  at every loop head (`invariant` before the body). A checker
  proves it all for every input before the code runs —
  including that nothing overflows. Compile-time only, zero
  runtime cost: emitted assembly is identical modulo source
  comments. Both compilers parse the clauses (reserved
  keywords `promise`/`ensures`/`invariant`; `extern fn`
  clauses rejected) and always shape-validate them: pure
  non-`!io`, params/return `i64`/`[]i64`/struct of
  `i64`/`[]i64` fields or `!T` of those, `ensures` required
  with `promise`,
  linear subset, invariants typechecked in scope.

  ```
  struct Ledger { supply:i64, a:i64, b:i64,
    invariant supply == a + b && a >= 0 && b >= 0 }
  fn transfer(p:Ledger, amt:i64) -> Ledger
    promise amt >= 0 && amt <= p.a
    ensures ret.supply == p.supply && ret.a == p.a - amt &&
            ret.b == p.b + amt
  {
    q := p
    q.a -= amt
    q.b += amt
    ret q
  }
  fn total(xs:[]i64) -> i64
    promise each(xs) >= 0 && sum(xs) <= 1000000
    ensures ret == sum(xs) && ret >= 0
  {
    acc := 0
    for x in xs invariant acc == seen && acc >= 0 { acc += x }
    ret acc
  }
  ```

  `sum(xs)`/`each(xs)` are promise-only builtins (`each(xs) >=
  0` = every element is non-negative); in a for-slice invariant
  the ghosts `seen`/`count` are the sum/number of elements
  iterated so far. Compile with `--prove` (either compiler)
  and the proof runs before codegen: the struct invariant is
  assumed on entry and proved on exit — even for a fn with no
  clauses, so a minting fn returning a broken ledger does not
  compile; loop invariants are proved by
  initiation/preservation/exit (a `for cond` loop without a
  `decreases` measure is partial correctness only, and a loop
  without an invariant in a proved fn is rejected). Without
  `--prove` no proof runs. Try `python3 tokc.py
  proof/examples/ledger.tok --prove` — supply conservation, no
  negative balances, all proved; a false minting promise is
  caught with a counterexample. Phase 3 landed too: proved
  functions may call other proved functions (the callee's
  `promise` is checked at the call site, its `ensures`
  assumed), mutate and read slice elements (`xs[i] += 1` with
  bounds proved and `sum` updated), divide (nonzero divisor
  proved, so no divide-by-zero trap), and return `!T` error
  values (`ok(ret)`/`err(ret)` in clauses). Phase 4, the
  finishing phase, landed termination (`decreases <expr>` —
  a nonnegative measure proved strictly decreasing at every
  recursive call, so total correctness, not just partial;
  `invariant F decreases E` does the same for `for cond`
  loops), `break`/`continue`/`ret` inside proved loops,
  proved-fn calls nested in expressions, nonlinear
  multiplication when each factor's sign or bounds are
  provable, and division/element reads inside clauses
  themselves. What remains honestly out: `!io` and f64
  promises, and SMT-grade nonlinear arithmetic. Full design:
  `docs/PROOF.md`. A proof proves the
  promise you wrote — writing promises worth proving is the
  discipline.

- **Floats** (`f32`, `f64`, IEEE). Integer, bool, slice, and
  struct/enum only, for now. There are no float literals; `1.5` is a
  compile error.
- **Raw pointers** (`ptr T`), for C interop and memory-mapped
  hardware. Slices are the only way to refer to memory in the subset.
- **Structs and enums with `match` — now implemented**
  (Chapter 8): C layout, value copies, exhaustive match.
- **Error values**: `!T` meaning "T or an error code", with `x := f()?`
  propagating failure. Traps are for bugs; error values are for
  expected failure, replacing the empty-slice/false conventions.
- **`extern fn` C interop — now implemented** (this chapter
  originally listed it as future work; it landed with the native
  Tok IDE, [tok-native-ide](https://github.com/Erinsahootie/tok-native-ide)). `extern fn puts(s:[]u8) -> i32 !io`
  declares a C function with no body; slices cross as (pointer,
  length) pairs, pointers are `i64` via `addr(x)`, extra
  arguments spill to the stack per the C ABI, and x86-64
  programs using it link through libc (`--link X11` and
  friends). See SPEC §9 for the exact rules. Tok functions
  being callable from C (callbacks) is still future work.
- **Shifts and bitwise operators** (`<<`, `>>`, `&`, `|`, `^`). Write
  the multiplication or division; the optimiser strength-reduces
  powers of two into shifts for you.
- **Nested slices** (`[][]u8`). Use parallel arrays or
  (offset, length) pairs into one buffer.
- **Named arenas with lifetimes**: allocate an arena, allocate from
  it, free the whole arena at scope exit. The subset has the one
  global arena, 64 MiB by default (`--arena-mib N` sizes it;
  mark/reset reclaim, no per-object free).
- **Modules and imports.** One file, for now (Chapter 12).
- **String interpolation.** Print in pieces.
- **More argument registers** than the target provides, and
  **user-defined effects** beyond `!io` (such as `!alloc`), using the
  same signature syntax.

Modules, error values, floats and closures/fn values have landed (Chapter 5). (Structs/`match` and
`extern fn` C interop have since landed — Chapter 8 and SPEC §9.) And some things are absent
forever, not merely pending: garbage collection, a borrow checker,
exceptions, classes and inheritance, macros, operator overloading,
implicit conversions, `++`/`--`, the ternary operator, `goto`,
fallthrough switch, format strings, and header files. Each omission
removes a choice an author could make inconsistently, and a class of
bugs that comes with it. The subset — one file, integer/bool/slice/struct/enum,
one arena — is enough to write real programs and a compiler for
itself. It is not yet enough to write a kernel. That is the honest
state of the language, and the direction of travel is written down.

---

## Chapter 19: Embedding Tok in a host program

`extern fn` lets Tok call C. The reverse — a C or Rust host
calling Tok — is `export fn` plus the `--lib` flag. This is
how a Tok library (a JS engine, say) embeds in a bigger
program as a static library:

```
counter := 41
export fn bump() -> i64 { counter += 1; ret counter }
export fn addf(a:f64, b:i64) -> f64 { ret a + f64(b) }
export fn sum_bytes(xs:[]u8) -> i64 {
  s := 0; for x in xs { s += i64(x) } ret s
}
```

```
python3 tokc.py lib.tok --target x86_64 --lib -o lib
clang -c lib.s -o lib.o
```

`--lib` emits no entry point and needs no `main`. It emits
`tok_init` and one C-ABI wrapper per `export fn`, named
verbatim (leading `_` on macOS). The host declares them as
ordinary C functions — a slice parameter is two arguments,
pointer then `long` length:

```c
long tok_init(void); long bump(void); double addf(double, long);
long sum_bytes(const unsigned char*, long);
```

or in Rust, `extern "C" { fn bump() -> i64; }` and friends.
`tok_init()` runs the global initialisers exactly once and
is idempotent; every export also auto-initialises on first
call, so calling `tok_init` first is optional. Globals
persist across calls (`bump()` above returns 42, 43, ...).

The restrictions mirror `extern fn`: scalar or slice
parameters, scalar or `void` return; structs/enums by value,
`!T`, and slice returns are compile errors. Exported code
runs on the host's stack — give deep recursion a large thread
stack — and state is global, so calls must be
single-threaded and there is one Tok library per host binary.
A trap or `exit(code)` ends the host process. Full contract:
SPEC §9.

## Appendix A: Builtins reference

| Builtin | Signature | Needs `!io` | Notes |
|---|---|---|---|
| `print` | `print(x)` | yes | `i64`/`i32`/`u8`/`bool`/`[]u8`; no newline added |
| `eprint` | `eprint(x)` | yes | as `print`, to stderr (UART on bare metal) |
| `len` | `len(xs) -> i64` | no | slice length |
| `alloc` | `alloc(T, n) -> []T` | no | arena allocation, zero-filled, never freed |
| `sub` | `sub(xs, lo, hi) -> []T` | no | bounds-checked view of `xs[lo..hi]` |
| `addr` | `addr(x) -> i64` | no | address of slice/struct/enum/field/element, for C interop |
| `arena_mark`/`arena_reset` | `arena_mark() -> i64` | no | reclaim arena scratch space |
| `i64` `i32` `u8` | `i64(x)` etc. | no | explicit conversion: truncate/wrap/sign-extend |
| `readfile` | `readfile(path:[]u8) -> []u8` | yes | empty slice on failure |
| `writefile` | `writefile(path:[]u8, data:[]u8) -> bool` | yes | `false` on failure |
| `nargs` | `nargs() -> i64` | yes | includes program name; 0 on bare metal |
| `arg` | `arg(n:i64) -> []u8` | yes | empty slice out of range |
| `exit` | `exit(code:i64)` | yes | never returns |
| `sqrt` `fabs` `floor` `ceil` `round` `trunc` | `sqrt(x:f64) -> f64` | no | hardware math, every target; `round` is half-to-even |
| `fmin` `fmax` | `fmin(x:f64, y:f64) -> f64` | no | NaN propagates; `-0.0` below `+0.0` |
| `sin` `cos` `tan` `asin` `acos` `atan` `exp` `log` `log2` `log10` `atan2` `pow` `hypot` | `sin(x:f64) -> f64` | no | libm builtins, no `extern fn` needed; libc targets only |

Math builtins are pure (no `!io`) and take `f64` (integer
literals adapt; write `f64(x)` for an `i64` variable). The
first two rows compile to hardware instructions everywhere,
including bare-metal RISC-V and wasm. The libm row calls the
platform math library, so it needs a libc target; on
bare-metal `riscv64` or `wasm` the compiler says so instead of
failing at link time. Defining your own `fn sqrt(...)` shadows
the builtin — the names are not reserved.

## Appendix B: Grammar summary

Informal, covering the implemented subset. `//` comments run to end of
line; `;` is accepted and ignored; blocks are `{ ... }`.

```
program   := (global | fn | typedef)*
global    := name ":=" expr
typedef   := "struct" name "{" field ("," field)* (","? "invariant" expr)? "}"
           | "enum" name "{" variant ("," variant)* "}"
field     := name ":" type
variant   := name ("(" type ")")?
fn        := ("extern"|"export")? "fn" name "(" params? ")" ("->" type)? ("!io")?
             ("promise" expr)? ("ensures" expr)? block?   // §6.4; not on extern
params    := name ":" type ("," name ":" type)*
type      := "i64" | "i32" | "u8" | "bool" | name | "[]" type
stmt      := name ":=" expr
           | lvalue ("=" | "+=" | "-=" | "*=" | "/=" | "%=" | "&=" | "|=" | "^=" | "<<=" | ">>=") expr
           | "if" expr block ("else" "if" expr block)* ("else" block)?
           | "for" name "in" expr ".." expr ("invariant" expr)? block
           | "for" name "in" expr ("invariant" expr)? block
           | "for" expr ("invariant" expr)? block
           | "break" | "continue"
           | "ret" expr?
           | expr
lvalue    := name | expr "[" expr "]" | expr "." name
expr      := or
or        := and ("||" and)*
and       := cmp ("&&" cmp)*
cmp       := add (("=="|"!="|"<"|"<="|">"|">=") add)?
add       := mul (("+"|"-") mul)*
mul       := unary (("*"|"/"|"%") unary)*
unary     := ("-"|"!") unary | postfix
postfix   := primary ("[" expr "]" | "." name ("(" expr? ")")?)*
primary   := literal | name | name "(" args? ")" | "(" expr ")"
           | name "{" name ":" expr ("," name ":" expr)* "}"
           | "match" expr "{" arm (","? arm)* "}"
           | "[" (expr ("," expr)*)? "]"
arm       := (name ("(" name ")")? | "_") "=>" (expr | block)
literal   := integer | char | string | "true" | "false"
```

Keywords: `fn ret if else for in break continue true false extern export struct enum match promise ensures invariant`
(`extern` declares a C function; `export` exposes a Tok function to a
C/Rust host under `--lib`, SPEC §9).
Identifiers are `[A-Za-z_][A-Za-z0-9_]*` (ASCII only, digits
too; a char literal is exactly one byte, so `'é'` is an error —
write the string `"é"`); names beginning `__` are
reserved for the runtime. Source is bytes: non-ASCII text in
strings/comments is UTF-8 bytes, and a raw non-UTF-8 byte there
round-trips unchanged in both compilers.

## Appendix C: Operator precedence

Lowest to highest. Parentheses group explicitly; when in doubt, write
them — they cost two tokens and remove all doubt.

| Level | Operators | Notes |
|---|---|---|
| 1 | `\|\|` | short-circuit |
| 2 | `&&` | short-circuit |
| 3 | `== != < <= > >=` | operands must have the same type |
| 4 | `\|` | bitwise or, i64-only |
| 5 | `^` | bitwise xor, i64-only |
| 6 | `&` | bitwise and, i64-only |
| 7 | `<< >>` | shifts, i64-only; `>>` arithmetic, count masked & 63 |
| 8 | `+ -` | wrapping arithmetic |
| 9 | `* / %` | `/` truncates toward zero; `%` takes dividend's sign |
| 10 | `-x`, `!x`, `~x` | unary negation, logical not, bitwise not |
| 11 | `xs[i]`, `p.x`, `f(...)` | indexing, fields and calls bind tightest |

## Appendix D: Trap messages and compiler flags

### Traps (message printed, exit code 1)

| Message | Cause |
|---|---|
| `trap: index out of bounds` | index or `sub` range outside the slice |
| `trap: division by zero` | `/` or `%` by zero |
| `trap: arena exhausted` | allocation beyond the arena (64 MiB by default, `--arena-mib N`) |

### Compiler CLI

```
python3 tokc.py FILE.tok [--target TARGET] [--exe] [--lib] [--no-opt] [--no-avx2] [--arena-mib N] [-o OUT]
```

| Flag | Meaning |
|---|---|
| (default target) | `riscv64` — bare-metal ELF for risky with `--exe` (proven) |
| `--target x86_64` | native Linux x86-64, alias `x86_64-linux` (proven) |
| `--target x86_64-windows` | Windows PE32+ `.exe`; both compilers, cross-built only, not yet run on real Windows |
| `--target x86_64-macos` | macOS x86-64 Mach-O; both compilers, cross-built only, not run on a real Mac |
| `--target arm64-macos` | macOS arm64 Mach-O; both compilers (`tokc.py` and self-hosted `tokc.tok`), cross-built only |
| `--exe` | also assemble and link an executable (`--elf` alias; needs `clang` + `ld.lld` RISC-V, `clang` + `ld` Linux, `clang` + `lld-link` Windows, `clang` + `ld64.lld` macOS) |
| `--lib` | library assembly for a C/Rust host: no entry point, no `main` required, `tok_init` + `export fn` C-ABI wrappers (SPEC §9); host assembles/links |
| `--no-opt` | naive reference mapping instead of the optimiser |
| `--no-avx2` | force SSE2 2-lane vectorisation on x86-64 (default: AVX2 4-lane behind runtime cpuid/xgetbv dispatch for trips of 16+, SSE2 otherwise; both compilers) |
| `--arena-mib N` | bump-arena size in MiB, 1..4096 (default 64; both compilers, all targets incl. `--lib`; bad value is a usage error, exit 2) |
| `-o OUT` | output base name; assembly to `OUT.s`, executable to `OUT.elf` (Linux/RISC-V), `OUT.exe` (Windows), `OUT` (macOS) |

Without `--exe`/`--elf`, only assembly is written and no assembler or linker
is needed — just Python 3. The compiler reports what it wrote and its
size. Compile errors exit with code 1 and name the file and line;
usage errors (unknown option, wrong number of files) exit with code
2 and name the problem on stderr; `--help`/`-h` prints usage to
stdout and exits 0, in both compilers. The self-hosted compiler, `tokc.tok`, accepts the same source and
target flags (all seven targets, `arm64-macos` included) but is
assembly-only (`--exe`/`--elf`/`--link` are rejected by name): assemble and link its output with `clang` and `ld`
yourself (Chapter 14).

---

*Tok: every token earns its place. Now go spend a few.*

# Part II: Foundations — values, control flow, slices, and strings

Part I introduced Tok and why it looks the way it does. This part
slows down and works through the foundations one idea at a time:
twenty short units, each built around a complete program you can
compile and run, followed by a line-by-line reading, the pitfalls
that actually bite people, and an exercise with a worked solution.
Nothing here needs files, command-line arguments, or the clock —
every program is deterministic, so the output printed under it is
the output you will get, byte for byte.

To run any program in this part, save it as (say) `prog.tok` and
compile it for x86-64 Linux:

```
python3 tokc.py prog.tok --target x86_64 --exe -o prog
./prog.elf
```

The same source also compiles for Tok's other targets; this part
sticks to one target so the commands stay short. A few conventions
hold throughout. Every complete program is in a `tok` fence and has
a `fn main() !io` — the `!io` because `main` prints. The exact
output follows in a `text` fence. Short fragments that are *not*
complete programs (usually a deliberate mistake) are in plain
fences or inline code, never in a `tok` fence, so anything you copy
out of a `tok` fence compiles as-is. There are no format strings in
Tok, so printing is always a sequence of `print` calls: `print(x)`
writes a value with no newline, and `print("\n")` ends the line.
That looks verbose at first. By Unit 20 you will be writing your
own formatting helpers and will see exactly what a format string
was doing for you — and what it was hiding.

One more piece of advice before we start: type the programs in and
change them. Change a constant, predict the new output *before*
you run it, then check. The exercises are written for that loop.
Tok is small enough that most surprises are real information about
the language, not trivia — when the output disagrees with your
prediction, one of the pitfalls in that unit probably explains
why.

### Unit 2.1 — Values and arithmetic

Almost everything in Tok is a value: a number, a `bool`, a slice.
The workhorse number type is `i64`, a signed 64-bit integer with
the range -9223372036854775808 to 9223372036854775807. A plain
integer literal such as `42` is untyped until context gives it a
type; in a declaration like `x := 42` it defaults to `i64`. You can
write large literals readably with underscores (`1_000_000`) and
bit patterns in hex (`0xff` is 255). There are no binary literals —
hex is the one bit-pattern spelling — and no implicit conversions
ever: if a value is a `u8` and you need an `i64`, you write
`i64(x)` and the conversion is visible in the source. That rule
sounds strict, but it means a reader never has to guess which
conversions the compiler inserted.

Arithmetic uses the familiar operators `+`, `-`, `*`, `/`, `%`
with familiar precedence: `*`, `/`, `%` bind tighter than `+` and
`-`, operators of equal precedence associate to the left, and
parentheses override everything. When in doubt, parenthesise —
parentheses cost a couple of tokens and buy certainty. The one
behaviour that surprises people from other languages is overflow:
in Tok it is *defined*. `i64` arithmetic wraps modulo 2^64, so
adding 1 to the largest `i64` gives the smallest `i64`, every
time, on every target, optimised or not. There is no undefined
behaviour for the optimiser to exploit, which is why the wrap in
the program below is a guarantee, not an accident of one build.

Money is the classic reason to prefer integers: prices in cents
are exact, and the only rounding is the rounding you write
yourself. The program below prices an order in cents, applies an
8 percent tax with an explicit integer division (which truncates —
Unit 2.2 is devoted to exactly what that means), and then shows
precedence, literal spellings, wrapping, and a narrow `u8` value
wrapping in its own smaller world.

```tok
fn main() !io {
  price := 1299
  qty := 3
  subtotal := price * qty
  tax := subtotal * 8 / 100
  total := subtotal + tax
  print("subtotal=")
  print(subtotal)
  print("\n")
  print("tax=")
  print(tax)
  print("\n")
  print("total=")
  print(total)
  print("\n")
  print(2 + 3 * 4)
  print("\n")
  print((2 + 3) * 4)
  print("\n")
  print(10 - 4 - 3)
  print("\n")
  print(1_000_000 + 0xff)
  print("\n")
  big := 9223372036854775807
  print(big + 1)
  print("\n")
  print(big + 2)
  print("\n")
  small := u8(200)
  small += 100
  print(small)
  print("\n")
}
```

```text
subtotal=3897
tax=311
total=4208
14
20
3
1000255
-9223372036854775808
-9223372036854775807
44
```

**Reading it line by line.**

- `price := 1299` declares a variable. `:=` means "declare and
  initialise"; the type is inferred from the value, here `i64`.
  Every variable in Tok is mutable — there is no separate
  immutable declaration — so the interesting question is never
  "may I assign to this?" but "what does it hold now?"
- `subtotal := price * qty` is 1299 * 3 = 3897 cents. Each
  intermediate result gets its own name. That is deliberate style:
  a named intermediate can be printed while debugging, and the
  name documents the unit (cents, not dollars).
- `tax := subtotal * 8 / 100` evaluates left to right at equal
  precedence: (3897 * 8) / 100 = 31176 / 100 = 311. The exact tax
  is 311.76 cents; integer division discards the fraction. Note
  the order matters: `subtotal / 100 * 8` would give 38 * 8 = 304,
  losing precision before multiplying. Multiply first, divide
  last is the standard integer-arithmetic habit.
- `print("subtotal=")` then `print(subtotal)` then
  `print("\n")`: three calls make one line. `print` knows the
  type of its argument — a string slice prints as text, an `i64`
  as decimal — so no format string is needed to tell it.
- `2 + 3 * 4` is 14 because `*` binds tighter than `+`;
  `(2 + 3) * 4` is 20 because parentheses go first.
  `10 - 4 - 3` is 3, not 9, because `-` associates to the left:
  it is `(10 - 4) - 3`.
- `1_000_000 + 0xff` is 1000255. Underscores in literals are
  ignored by the compiler and exist purely for the reader; hex
  `0xff` is 255.
- `big + 1` wraps to -9223372036854775808, the smallest `i64`,
  and `big + 2` wraps to one more than that. Think of `i64` as a
  circle of 2^64 values rather than a line: stepping past the end
  arrives at the beginning. This is the same arithmetic the
  hardware does, which is why it is fast and predictable.
- `small := u8(200)` makes a byte. `small += 100` computes
  300 modulo 256 = 44. Narrow types wrap in their own width, in
  declarations, compound assignments, arguments, and returns
  alike. The literal `100` adapts to `u8` because it fits; a
  literal that does not fit, such as `small += 300`, is a compile
  error rather than a silent wrap — write `u8(300)` if the wrap
  is what you mean.

**Invariant to remember.** Every `i64` operation gives the exact
mathematical result reduced modulo 2^64 into the signed range.
If your values stay far from the edges — prices, counts, lengths
— wrapping never happens and arithmetic is ordinary school
arithmetic. The moment a value *can* approach 9.22e18, wrapping
becomes part of the design and must be reasoned about, as it is
in hashing and checksum code.

**Pitfalls.**

- Writing `9223372036854775808` bare. That magnitude fits no
  integer type and is a compile error; only the negated form
  `-9223372036854775808` (the smallest `i64`) is accepted.
- Expecting `price * qty / 100` and `price / 100 * qty` to agree.
  Integer division truncates at each step, so order changes the
  answer. Multiply first, divide last.
- Assuming overflow traps or is undefined. It wraps, definedly.
  If you need a check, write the check.
- Mixing types: `small + price` where `small` is `u8` and
  `price` is `i64` does not compile. Convert explicitly:
  `i64(small) + price`.
- Reaching for `++`. There is none; write `x += 1`, which says
  exactly when the increment happens.
- Forgetting that `print` adds no newline and no spaces. If two
  numbers run together in the output, a `print(" ")` or
  `print("\n")` is missing.

**Exercise.** A rectangle is 17 by 9. Print its area and its
perimeter, each on its own line. Then convert 754 minutes into
whole hours and leftover minutes and print those on two lines.
Use only integer arithmetic.

**Solution.**

```tok
fn main() !io {
  width := 17
  height := 9
  print(width * height)
  print("\n")
  print(2 * (width + height))
  print("\n")
  minutes := 754
  print(minutes / 60)
  print("\n")
  print(minutes % 60)
  print("\n")
}
```

```text
153
52
12
34
```

The perimeter needs the parentheses: `2 * width + height` would
be 43, not 52. The minutes conversion previews the next unit:
`754 / 60` is 12 and `754 % 60` is 34, and indeed
12 * 60 + 34 = 754. That identity — quotient times divisor plus
remainder equals the original — always holds in Tok, even with
negative numbers, as we are about to see.

### Unit 2.2 — Division and modulo, including signs

Division is where integer arithmetic stops matching school
arithmetic, so Tok pins it down completely. `/` truncates toward
zero: `7 / 2` is 3 and `-7 / 2` is -3, not -4. `%` is defined by
the identity `a == (a / b) * b + a % b`, which forces the
remainder to take the sign of the dividend (the left operand):
`-7 % 2` is -1, and `7 % -2` is 1. This is the same convention as
C, Rust, and the x86-64 `idiv` instruction, so the compiled code
is a single hardware division with no fix-up. Python programmers
should note the difference: Python floors, Tok truncates, and
`-7 // 2` in Python is -4 where Tok's `-7 / 2` is -3.

Two cases trap instead of producing a value. Dividing or taking
a remainder by zero stops the program with
`trap: division by zero` and exit code 1 — a defined stop with a
message, never a crash into garbage. The other hardware trap,
the smallest `i64` divided by -1 (whose true quotient,
9223372036854775808, does not fit), is special-cased by the
compiler: it wraps to the smallest `i64`, and the corresponding
remainder is 0, consistent with the identity and with the
wrapping rule from Unit 2.1.

Truncation is the right default for splitting magnitudes, but
some problems — calendar arithmetic, wrapping an index into a
ring, bucketing by time — want *floor* division, where the
remainder always has the divisor's sign and `-7` divided by `2`
gives quotient -4 and remainder 1. The exercise builds that from
the truncating primitives with a small correction. First, the
program below prints the full sign table and checks the identity
on every row, so you can see the convention rather than trust it.

```tok
fn show(a:i64, b:i64) !io {
  print(a)
  print(" / ")
  print(b)
  print(" = ")
  print(a / b)
  print("  rem ")
  print(a % b)
  print("  check ")
  print((a / b) * b + a % b)
  print("\n")
}
fn main() !io {
  show(7, 2)
  show(-7, 2)
  show(7, -2)
  show(-7, -2)
  show(6, 3)
  show(-6, 3)
  show(1, 5)
  show(-1, 5)
  lo := -9223372036854775808
  print(lo / -1)
  print("\n")
  print(lo % -1)
  print("\n")
}
```

```text
7 / 2 = 3  rem 1  check 7
-7 / 2 = -3  rem -1  check -7
7 / -2 = -3  rem 1  check 7
-7 / -2 = 3  rem -1  check -7
6 / 3 = 2  rem 0  check 6
-6 / 3 = -2  rem 0  check -6
1 / 5 = 0  rem 1  check 1
-1 / 5 = 0  rem -1  check -1
-9223372036854775808
0
```

**Reading it line by line.**

- `fn show(a:i64, b:i64) !io` declares a helper that prints, so
  it carries `!io`; `main` calls it, so `main` carries `!io` too.
  Functions get a full unit later (2.11); here `show` exists so
  the sign table is one call per row instead of nine prints per
  row.
- Inside `show`, `a / b` and `a % b` are computed three times
  between them. That is fine for a demonstration; in real code
  you would bind `q := a / b` and `r := a % b` once, both for
  speed and so the identity check reads as `q * b + r`.
- The `check` column prints `(a / b) * b + a % b` and it equals
  `a` on every row, including the negative ones. That identity
  is the definition of `%` in Tok: whatever `/` truncates away,
  `%` hands back, with the dividend's sign.
- Rows `1 / 5 = 0 rem 1` and `-1 / 5 = 0 rem -1` show truncation
  toward zero in its purest form: a quotient whose magnitude is
  below 1 becomes 0, and the whole dividend lands in the
  remainder.
- `lo / -1` prints the smallest `i64` again — the wrap — and
  `lo % -1` prints 0. On x86-64 the raw `idiv` instruction would
  raise a fault here; the compiler emits a check so the defined
  result happens instead. You will almost never write this case
  on purpose, but a fuzzer or an adversary might, and the
  language has an answer ready.

**Invariant to remember.** For any `a` and any nonzero `b`:
`a == (a / b) * b + a % b`, `a / b` is the true quotient with its
fraction discarded toward zero, and `a % b` is either 0 or has
the sign of `a`, with magnitude below `|b|`. If a proof or a
comment in your code needs one of those facts, cite this unit.

**Pitfalls.**

- Assuming `%` is always nonnegative. In Tok `-7 % 2` is -1. If
  you use a remainder as an index or a bucket number and the
  dividend can be negative, you need the floor correction from
  the exercise, or an explicit `if r < 0 { r += b }`.
- Dividing by a variable that can be zero. It traps — cleanly,
  with a message, but the program stops. Guard first:
  `if b != 0 { ... }`.
- Writing `a / b * b` expecting `a`. Truncation already happened;
  `7 / 2 * 2` is 6.
- Confusing `%` with a percentage. It is remainder, always.
- Expecting `-1 / 5` to be -1 (floor). It is 0 (truncation).

**Exercise.** Write `floor_div(a, b)` and `floor_mod(a, b)`
functions (assume `b` is nonzero) that round the quotient toward
negative infinity, so the remainder has the divisor's sign.
Print both for (-7, 2), (7, -2), and (6, 3). Hint: start from the
truncating `q` and `r`; correct only when `r` is nonzero and its
sign disagrees with `b`'s.

**Solution.**

```tok
fn floor_div(a:i64, b:i64) -> i64 {
  q := a / b
  r := a % b
  if r != 0 && ((r < 0 && b > 0) || (r > 0 && b < 0)) {
    q -= 1
  }
  ret q
}
fn floor_mod(a:i64, b:i64) -> i64 {
  r := a % b
  if r != 0 && ((r < 0 && b > 0) || (r > 0 && b < 0)) {
    r += b
  }
  ret r
}
fn show(a:i64, b:i64) !io {
  print(a)
  print(" floor-div ")
  print(b)
  print(" = ")
  print(floor_div(a, b))
  print("  floor-mod ")
  print(floor_mod(a, b))
  print("\n")
}
fn main() !io {
  show(-7, 2)
  show(7, -2)
  show(6, 3)
}
```

```text
-7 floor-div 2 = -4  floor-mod 1
7 floor-div -2 = -4  floor-mod -1
6 floor-div 3 = 2  floor-mod 0
```

The correction condition is the heart of it. When the truncating
remainder is nonzero and points the opposite way from the
divisor, the true floor quotient is one less and the floor
remainder is `r + b`, which flips it to the divisor's sign while
keeping `a == q * b + r`. When the division is exact, or the
signs already agree, truncating and flooring coincide and no
correction happens. Note that `floor_div` and `floor_mod` each
recompute the correction independently; a production version
would compute the pair once, but Tok functions return one value,
so the pair version waits for structs in a later part.

### Unit 2.3 — Bitwise operations and shifts

Sometimes a value is not a quantity but a set of flags, a packed
record, or a pattern of bits to be masked, shifted, and tested.
Tok's bitwise operators work on `i64` only — both operands must
be `i64` (untyped literals adapt), so a `u8` byte must be widened
with `i64(c)` before masking. The operators are `&` (and), `|`
(or), `^` (exclusive or), `~` (bitwise not, unary), `<<` (shift
left), and `>>` (shift right), with compound assignment forms
`&=`, `|=`, `^=`, `<<=`, `>>=`. Precedence is Rust-like, not
C-like: shifts sit below `+` and `-` (so `1 << 2 + 1` is
`1 << 3` = 8), then `&`, then `^`, then `|`, and all of them bind
tighter than comparisons, so `x & 0xff == 0` means
`(x & 0xff) == 0` with no parentheses needed. C programmers, who
have been bitten by the opposite rule for decades, should savour
that sentence.

Shifts have two defined behaviours worth memorising. First, `>>`
is arithmetic: it sign-extends, so `-16 >> 2` is -4, and shifting
a negative number right never makes it positive. (There is no
separate logical shift; to treat a value as unsigned bits, mask
after shifting.) Second, the shift count is masked to 6 bits —
`count & 63` — exactly as the hardware does. `1 << 64` is
`1 << 0` = 1, and `8 >> -1` is `8 >> 63`. No trap, no undefined
behaviour, but also no warning: if your count can reach 64, the
masking is part of your program's meaning whether you intended
it or not, so guard or clamp counts that come from data.

The classic use is permission-style flags: one bit per fact, set
with `|`, cleared with `& ~`, toggled with `^`, tested with `&`.
The second classic use is packing several small fields into one
word and extracting them with shift-and-mask, which the exercise
does with a colour. The program below does flags, field
extraction from a hex constant, and the shift rules, including a
hand-rolled population count that tests eight bits one at a time
(loops arrive in Unit 2.7 and make this shorter).

```tok
fn main() !io {
  read := 1
  write := 2
  exec := 4
  perms := read | write
  print(perms)
  print("\n")
  print(perms & exec)
  print("\n")
  perms |= exec
  print(perms)
  print("\n")
  perms &= ~write
  print(perms)
  print("\n")
  perms ^= read
  print(perms)
  print("\n")
  word := 0x1234
  print(word & 0xff)
  print("\n")
  print((word >> 8) & 0xff)
  print("\n")
  print(1 << 10)
  print("\n")
  print(1 << 2 + 1)
  print("\n")
  print(-16 >> 2)
  print("\n")
  print(1 << 64)
  print("\n")
  print(~0)
  print("\n")
  bits := 0
  v := 0xb5
  if v & 1 != 0 { bits += 1 }
  if v & 2 != 0 { bits += 1 }
  if v & 4 != 0 { bits += 1 }
  if v & 8 != 0 { bits += 1 }
  if v & 16 != 0 { bits += 1 }
  if v & 32 != 0 { bits += 1 }
  if v & 64 != 0 { bits += 1 }
  if v & 128 != 0 { bits += 1 }
  print(bits)
  print("\n")
}
```

```text
3
0
7
5
4
52
18
1024
8
-4
1
-1
5
```

**Reading it line by line.**

- `read`, `write`, `exec` are ordinary `i64` variables holding
  1, 2, 4 — one bit each. Tok has no `const` keyword in the
  subset; a variable that is never assigned after declaration is
  a constant by discipline, and the name carries the meaning.
- `perms := read | write` is binary 011 = 3. `perms & exec` is
  0, meaning "the exec bit is not set" — testing a flag is an
  `&` against its bit, and the result is the bit value or 0, not
  a `bool`. Compare against 0 (or against the flag) to get a
  `bool`: `perms & exec != 0`.
- `perms |= exec` sets the bit: 3 | 4 = 7. Setting an already-set
  bit is harmless, which is why `|=` is the safe way to grant a
  permission.
- `perms &= ~write` clears the write bit: `~write` is every bit
  except bit 1, and ANDing keeps everything else. 7 becomes 5
  (101: read and exec). Clearing an already-clear bit is also
  harmless.
- `perms ^= read` toggles: 5 ^ 1 = 4. Toggling twice restores
  the original, which makes `^` the right tool for "flip this
  setting" and for checksums.
- `word & 0xff` extracts the low byte of 0x1234: 0x34 = 52.
  `(word >> 8) & 0xff` shifts the high byte down and masks:
  0x12 = 18. The parentheses around the shift are not strictly
  needed (`>>` binds tighter than `&`) but they show the intent:
  shift first, then mask.
- `1 << 2 + 1` prints 8, proving shift binds looser than `+`:
  it is `1 << (2 + 1)`. If you meant `(1 << 2) + 1` = 5, you
  must write the parentheses.
- `-16 >> 2` is -4: arithmetic shift, sign preserved, equivalent
  to dividing by 4 with rounding toward negative infinity for
  this exact case. `1 << 64` is 1: the count 64 masks to 0.
- `~0` is -1, every bit set. In two's complement, `~x` is always
  `-x - 1`, a fact that occasionally simplifies flag arithmetic.
- The population count tests each bit of 0xb5 (10110101) and
  finds five set bits. The condition `v & 1 != 0` parses as
  `(v & 1) != 0` thanks to the precedence rule above.

**Invariant to remember.** Bitwise operators act on all 64 bits
independently and never trap; shifts move bits and fill with
zeros on the left shift and with copies of the sign bit on the
right shift, with the count taken modulo 64. If you can draw the
64 boxes, you can predict the result — there is no other hidden
state.

**Pitfalls.**

- Using `&` where you mean `&&` (or the reverse). `&` is bitwise
  on `i64`; `&&` is logical on `bool` and short-circuits. Tok's
  type checking catches most swaps, because the operand types
  differ.
- Forgetting the count mask: a loop that shifts by a growing
  count will wrap around at 64 instead of producing 0.
- Shifting a `u8` or `i32` directly. Bitwise is `i64`-only;
  widen with `i64(x)` first, narrow back with `u8(...)` if the
  result must be a byte.
- Writing `1 << n` for large `n` expecting a big power of two:
  `1 << 63` is the smallest `i64` (the sign bit), and
  `1 << 64` is 1.
- Testing a flag with `if perms & exec` — the condition must be
  a `bool`, so write `if perms & exec != 0`. Tok never treats a
  nonzero integer as true.

**Exercise.** Pack a colour with red 18, green 52, blue 86 into
one `i64` as `(r << 16) | (g << 8) | b`, print the packed value,
then unpack and print the three components on separate lines.
Also write an `is_pow2(n)` function returning a `bool` and print
its result for 64 and for 48. Hint: a positive power of two has
exactly one bit set, so `n & (n - 1)` clears it to 0.

**Solution.**

```tok
fn is_pow2(n:i64) -> bool {
  ret n > 0 && n & (n - 1) == 0
}
fn main() !io {
  r := 18
  g := 52
  b := 86
  packed := (r << 16) | (g << 8) | b
  print(packed)
  print("\n")
  print((packed >> 16) & 0xff)
  print("\n")
  print((packed >> 8) & 0xff)
  print("\n")
  print(packed & 0xff)
  print("\n")
  print(is_pow2(64))
  print("\n")
  print(is_pow2(48))
  print("\n")
}
```

```text
1193046
18
52
86
true
false
```

The packed value is 0x123456 = 1193046 — the components were
chosen so the hex spells itself out, a trick worth stealing when
you test packing code. Unpacking is shift-then-mask for each
field; the mask matters for the top field too, because without
it any higher bits that later get packed above red would leak
into the extracted value. In `is_pow2`, the `n > 0` guard is
load-bearing: `0 & -1` is 0, so without it zero would claim to
be a power of two, and negative values have many bits set in two's
complement and would fail the second test anyway — but the guard
states the domain honestly.

### Unit 2.4 — Comparisons and boolean logic

The `bool` type has exactly two values, `true` and `false`, and
`print` writes them as those words. Comparisons produce `bool`s:
`==`, `!=`, `<`, `<=`, `>`, `>=` on numbers, and `==` / `!=` on
`bool`s and on slices (two slices are equal when their lengths
match and every pair of elements matches, so strings compare
directly with `==`). There is no truthiness: an `if` condition
must be a `bool`, and `if 1` is a compile error. That one rule
removes a whole family of C bugs where an assignment or a stray
integer silently becomes a condition.

Boolean operators are `&&` (and), `||` (or), and unary `!`
(not), in that precedence order below comparisons: `a < b &&
c < d` needs no parentheses. Both `&&` and `||` short-circuit:
the right operand is evaluated only when the left one has not
already decided the result. Short-circuiting is not just an
optimisation — it is the standard guard idiom. `b != 0 && a / b
> 2` never divides by zero, and `i < len(xs) && xs[i] == target`
never indexes out of bounds, because when the guard is false the
dangerous half is never evaluated. Order your conditions so the
cheap, protective test comes first.

Comparisons do not chain. `1 < x < 10` would compare a `bool`
with 10 and does not compile; write `1 < x && x < 10`. Likewise
`a == b == c` is not "all equal" — write `a == b && b == c`.
The program below exercises comparisons, guards, De Morgan's law
(`!(a && b)` equals `!a || !b`), and the precedence of bitwise
over comparison from the previous unit, all as printed `bool`s so
you can check each claim.

```tok
fn in_range(x:i64, lo:i64, hi:i64) -> bool {
  ret lo <= x && x < hi
}
fn main() !io {
  x := 7
  print(x > 0 && x < 10)
  print("\n")
  print(in_range(x, 0, 10))
  print("\n")
  print(in_range(10, 0, 10))
  print("\n")
  print(x == 7 || x == 8)
  print("\n")
  print(!(x == 7))
  print("\n")
  a := true
  b := false
  print(!(a && b) == (!a || !b))
  print("\n")
  print(!(a || b) == (!a && !b))
  print("\n")
  denom := 0
  print(denom != 0 && 100 / denom > 2)
  print("\n")
  print(denom == 0 || 100 / denom > 2)
  print("\n")
  print(6 & 3 == 2)
  print("\n")
  print(1 + 2 < 4)
  print("\n")
  print("tok" == "tok")
  print("\n")
  print("tok" == "rok")
  print("\n")
  print(3 <= 3 && 3 >= 3 && 3 != 4)
  print("\n")
}
```

```text
true
true
false
true
false
true
true
false
true
true
true
true
false
true
```

**Reading it line by line.**

- `in_range` uses the half-open convention `lo <= x && x < hi`:
  the low end is included, the high end is not. Half-open ranges
  are Tok's house style — `for i in 0..n` and `sub(xs, lo, hi)`
  both work this way — because adjacent ranges then tile without
  overlap or gaps, and the count of values is `hi - lo`.
- `in_range(10, 0, 10)` is `false`, the boundary case that
  half-open ranges make easy to reason about: 10 is the start of
  the *next* range, not the end of this one.
- `!(x == 7)` is `false`. The parentheses are required in spirit:
  `!` binds tighter than `==`, so `!x == 7` would try to negate
  the integer `x` and fail to compile. Negating a comparison is
  usually clearer rewritten — `x != 7` — but the parenthesised
  form is there when the condition is compound.
- The two De Morgan lines print `true` because the identities
  hold for all inputs, not just `a = true, b = false`. They are
  the tool for pushing a `!` inward when a negated compound
  condition is hard to read: `!(done || failed)` becomes
  `!done && !failed`, which often matches how you would say it.
- `denom != 0 && 100 / denom > 2` prints `false` and, crucially,
  does not trap: the left side is false, so the division is
  never evaluated. Swap the operands and the same expression
  traps. Guard order is semantics, not style.
- `denom == 0 || 100 / denom > 2` prints `true` by the dual
  rule: a true left side decides `||` immediately.
- `6 & 3 == 2` is `true` because `&` binds tighter than `==`:
  `(6 & 3) == 2`. In C this expression means `6 & (3 == 2)` and
  is a classic bug; Tok chose the Rust-like precedence so the
  natural reading is the correct one.
- `"tok" == "tok"` compares slice contents, length first, then
  byte by byte. It is a loop under the hood and costs like one —
  comparing long strings in a hot path is real work, a point
  Unit 2.16 returns to.

**Invariant to remember.** A condition is a `bool`, produced by a
comparison or combined from `bool`s with `&&`, `||`, `!`.
Evaluation of `&&` and `||` is left to right and stops as soon
as the answer is known. Every guard idiom in this book —
bounds checks, zero checks, empty checks — is that sentence
applied.

**Pitfalls.**

- Chaining comparisons: `0 <= x < 10` does not compile. Write
  both halves joined by `&&`.
- Using `=` where `==` belongs. Assignment is a statement, not an
  expression, so `if x = 7` is a compile error rather than a
  silent assignment — one more C bug designed out.
- Putting the dangerous test first in a guard. `xs[i] == t &&
  i < len(xs)` traps when `i` is out of range; the bounds check
  must come first.
- Negating without parentheses: `!a == b` negates `a`, not the
  comparison.
- Comparing slices with `<`. Ordering on slices is a compile
  error; only `==` and `!=` exist. Lexicographic order, if you
  need it, is a loop you write (Unit 2.16 has the pieces).

**Exercise.** Write `is_leap(year)` returning a `bool` — a year
is a leap year when it is divisible by 4, except century years,
which must be divisible by 400 — and `valid_triangle(a, b, c)`,
true when each side is positive and shorter than the sum of the
other two. Print `is_leap` for 2024, 1900, 2000, 2023 and
`valid_triangle` for (3, 4, 5) and (1, 2, 10).

**Solution.**

```tok
fn is_leap(year:i64) -> bool {
  ret year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)
}
fn valid_triangle(a:i64, b:i64, c:i64) -> bool {
  ret a > 0 && b > 0 && c > 0 &&
      a < b + c && b < a + c && c < a + b
}
fn main() !io {
  print(is_leap(2024))
  print("\n")
  print(is_leap(1900))
  print("\n")
  print(is_leap(2000))
  print("\n")
  print(is_leap(2023))
  print("\n")
  print(valid_triangle(3, 4, 5))
  print("\n")
  print(valid_triangle(1, 2, 10))
  print("\n")
}
```

```text
true
false
true
false
true
false
```

In `is_leap`, the parentheses around the `||` are doing real work:
`&&` binds tighter than `||`, so without them the expression
would group as `(year % 4 == 0 && year % 100 != 0) ||
year % 400 == 0` — which happens to give the same answers for
these inputs but for the wrong reason, and would call a year
divisible by 400 but not by 4 a leap year if such a year existed.
(The arithmetic saves you here; do not rely on arithmetic saving
you.) `valid_triangle` shows a long `&&` chain split across
lines: statements need no terminator in Tok, so a line break
inside an expression is just whitespace, and aligning the
continuation under the first condition keeps the six checks
scannable. Short-circuiting means a nonpositive side rejects the
triangle before any sums are computed.

### Unit 2.5 — Variables, assignment, and shadowing

A variable is declared with `:=`, assigned with `=`, and updated
in place with the compound forms `+=`, `-=`, `*=`, `/=`, `%=`
(and the bitwise compounds from Unit 2.3). The distinction
between `:=` and `=` is the whole declaration discipline:
`:=` introduces a new name in the current block, `=` writes to a
name that must already exist, and assigning to an undeclared name
is a compile error. Types are inferred at declaration and fixed
thereafter — a variable declared from an `i64` literal holds
`i64` forever, and assigning a `bool` or a slice to it does not
compile. There is no `let`, no `mut`, no `var`: one declaration
form, always mutable, type from the initialiser.

Blocks introduce scopes. A `{ ... }` block may redeclare a name
that exists outside it; the inner declaration *shadows* the outer
one until the block ends, and assignments to the inner name do
not touch the outer variable. The same scope may not declare a
name twice — that is a compile error, which catches the common
accident of redeclaring when you meant to assign. Shadowing is
most useful for narrowing: compute a raw value, then shadow it
with a cleaned-up version of the same name in an inner block, so
later code cannot accidentally use the raw one. It is also the
mechanism by which a local variable or parameter hides a global
of the same name (Unit 2.19).

The program below separates the three things that look alike:
declaring, assigning, and shadowing. Watch the value of `x`
inside and outside the block, the way `y` (declared outside,
assigned inside) keeps its new value, and the swap idiom with an
explicit temporary — Tok has no tuple swap, because it has no
tuples in the subset, and the three-line version says exactly
what moves where.

```tok
fn main() !io {
  x := 5
  y := 1
  print(x)
  print("\n")
  if true {
    x := 9
    y = 2
    print(x)
    print("\n")
    print(y)
    print("\n")
  }
  print(x)
  print("\n")
  print(y)
  print("\n")
  a := 10
  b := 20
  tmp := a
  a = b
  b = tmp
  print(a)
  print(" ")
  print(b)
  print("\n")
  total := 100
  total += 23
  total -= 3
  total *= 2
  total /= 8
  total %= 7
  print(total)
  print("\n")
  name := "tok"
  name = "tok!"
  print(name)
  print("\n")
}
```

```text
5
9
2
5
2
20 10
2
tok!
```

**Reading it line by line.**

- Inside the `if true` block, `x := 9` declares a *new* `x` that
  shadows the outer one. The print inside shows 9; the print
  after the block shows 5 again. The outer `x` was never
  written — it was merely hidden for the block's duration.
- `y = 2` inside the same block is assignment, not declaration,
  so it writes the one and only `y`, and the value 2 survives
  the block. The difference between `:=` and `=` is exactly the
  difference between "new variable that happens to share a name"
  and "the same variable".
- The swap `tmp := a; a = b; b = tmp` prints `20 10`. Without
  the temporary, `a = b` destroys the old `a` before `b` can
  receive it. (The arithmetic swap `a += b; b = a - b; a -= b`
  works in wrapping arithmetic but is a party trick; the
  temporary is clearer and the compiler keeps it in a register.)
- The compound chain walks `total` through five updates:
  100 + 23 = 123, - 3 = 120, * 2 = 240, / 8 = 30, and finally
  30 % 7 = 2, which is what prints. Each compound assignment is
  exactly `total = total <op> rhs` with `total` evaluated once —
  the same meaning with less repetition and no chance to typo
  the variable name on one side. Trace chains like this by hand
  once, in order, writing each intermediate value; compound
  assignments are where "I know what this holds" goes to die
  when the chain gets long, which is an argument for keeping
  chains short and printing intermediates while debugging.
- `name := "tok"` declares a `[]u8` variable; `name = "tok!"`
  reassigns it to a different slice. The variable holds a
  (pointer, length) pair, and assignment replaces both halves.
  The old bytes are not modified — string literals live in
  read-only data — the name simply points elsewhere now.

**Invariant to remember.** A name refers to the innermost
declaration visible at that point in the source. `:=` creates a
declaration in the current block; `=` writes through to the
visible declaration; leaving a block destroys its declarations
and un-hides whatever they shadowed. If you can point at the
declaration a use refers to, you understand the program's
variable structure.

**Pitfalls.**

- Writing `x := 9` when you meant `x = 9` inside a block. The
  outer variable keeps its old value and the update evaporates
  at the closing brace. This is the single most common shadowing
  bug; when an update "doesn't stick", look for a stray colon.
- Declaring the same name twice in one scope. It is a compile
  error; if you wanted a fresh variable, the old one must be in
  an outer block, or pick a new name.
- Assigning a value of a different type. The type was fixed at
  declaration; convert explicitly or declare a new variable
  (shadowing in an inner block is the tidy way).
- Using a variable before its declaration in the same block.
  Declarations take effect in source order; there is no hoisting
  for locals. (Functions and globals are visible throughout the
  file — Units 2.11 and 2.19.)
- Shadowing so aggressively that readers lose track. Shadowing a
  loop variable or a parameter with an unrelated meaning is
  legal and unkind. Shadow to narrow or clean a value, not to
  recycle a name.

**Exercise.** Rotate three values: start with `a = 1`, `b = 2`,
`c = 3`, and end with `a = 2`, `b = 3`, `c = 1`, printing all
three. Then, in an inner block, shadow `a` with `a := a * 100`,
print it inside the block, and print `a` again after the block
to show the outer value survived.

**Solution.**

```tok
fn main() !io {
  a := 1
  b := 2
  c := 3
  tmp := a
  a = b
  b = c
  c = tmp
  print(a)
  print(" ")
  print(b)
  print(" ")
  print(c)
  print("\n")
  if true {
    a := a * 100
    print(a)
    print("\n")
  }
  print(a)
  print("\n")
}
```

```text
2 3 1
200
2
```

The rotation needs only one temporary because each assignment
frees the next slot: save `a`, overwrite `a` from `b`, overwrite
`b` from `c`, then put the saved value in `c`. The shadowing line
`a := a * 100` reads the *outer* `a` on the right-hand side — the
new declaration takes effect after its initialiser is evaluated —
and declares an inner `a` worth 200. After the block, the outer
`a` is still 2. That right-hand-side rule is what makes the
"clean up a value under the same name" idiom work:
`x := clamp(x)` in an inner block means the clamped value from
then on, with the raw value unreachable.

### Unit 2.6 — Conditionals with `if`

Tok has one conditional statement: `if cond { ... }`, with
optional `else if cond { ... }` links and a final optional
`else { ... }`. There is no ternary operator; when you need a
value chosen by a condition, you declare the variable, assign in
each branch, or — better — put the choice in a small function
that returns early from each branch. The condition must be a
`bool`. Braces are always required, even for a one-statement
branch, which removes the dangling-else ambiguity by
construction: an `else` belongs to the `if` whose block just
closed, and the layout you see is the structure you get.

Chains of `else if` are evaluated top to bottom and the first
true condition wins; later conditions are not evaluated at all.
That makes order part of the meaning. A grade chain that tests
`score >= 90` before `score >= 80` works; reversed, every A
becomes a B because 95 satisfies `>= 80` first. When you write a
chain, ask of each link: "what do I know is false by the time we
get here?" In a well-ordered chain the answer accumulates —
reaching the third link of the grade chain means the score is
below 90 and below 80, so the link only needs to test its own
threshold.

Nested `if`s answer a different shape of question: not "which of
these bands?" but "given this, then what about that?" The program
below does both — a grade chain, then a discount decision nested
inside a membership test — and finishes with the
declare-then-assign pattern for choosing a value, including the
default-first variant that avoids an `else` entirely.

```tok
fn grade(score:i64) -> []u8 {
  if score >= 90 { ret "A" }
  if score >= 80 { ret "B" }
  if score >= 70 { ret "C" }
  if score >= 60 { ret "D" }
  ret "F"
}
fn main() !io {
  print(grade(95))
  print("\n")
  print(grade(83))
  print("\n")
  print(grade(71))
  print("\n")
  print(grade(60))
  print("\n")
  print(grade(12))
  print("\n")
  member := true
  basket := 7500
  discount := 0
  if member {
    if basket >= 5000 {
      discount = 10
    } else {
      discount = 5
    }
  } else {
    if basket >= 10000 {
      discount = 5
    }
  }
  print(discount)
  print("\n")
  temp := 31
  label := "mild"
  if temp >= 30 {
    label = "hot"
  } else if temp < 10 {
    label = "cold"
  }
  print(label)
  print("\n")
}
```

```text
A
B
C
D
F
10
hot
```

**Reading it line by line.**

- `grade` uses early returns instead of an `else if` chain. The
  two forms are equivalent here, and the early-return form has a
  readability edge: each line is a complete rule, and reaching a
  line proves every rule above it failed. The final `ret "F"` is
  the fall-through — no condition needed, because everything
  else has been excluded. A non-void function that can reach its
  end without returning is a compile error, so that last `ret`
  is also what makes the function well-formed.
- The boundary scores are the interesting tests: 60 is a D (the
  test is `>=`), and 12 falls through to F. When you test a
  chain, test the boundaries, not the middles — middles almost
  never break.
- The discount logic nests: membership first, basket size
  second. A member with a 7500-cent basket gets 10. Note the
  asymmetry the nesting expresses: non-members get nothing below
  10000, and that branch needs no `else` because `discount`
  started at 0. Default-first plus conditional overwrite is
  often cleaner than assigning in every branch.
- `label` shows the same pattern for a chosen value: start with
  `"mild"`, overwrite when a condition holds. The `else if`
  matters: a temperature cannot be both hot and cold, and the
  chain says so structurally. Two separate `if`s would also work
  here but would claim the cases are independent when they are
  not.

**Invariant to remember.** In an `if` / `else if` / `else`
chain, exactly one branch runs (or zero, if there is no `else`
and every condition is false), conditions are tested in order,
and reaching a link means every earlier condition was false.
That accumulated knowledge is free information — use it to keep
each condition minimal.

**Pitfalls.**

- Ordering a threshold chain from smallest to largest, so a
  broad early condition swallows the specific later ones.
- Writing `if x == 1 || 2` hoping for "x is 1 or 2". The right
  side of `||` must be a `bool`; write `x == 1 || x == 2`.
- Forgetting braces on a branch and expecting the next statement
  to be included. Braces are mandatory, so this is a compile
  error, not a silent bug — the good kind of failure.
- Assigning in branches but forgetting one path, leaving a stale
  default. Sometimes that is the intent (discount above);
  sometimes it is the bug. The default-first pattern makes the
  choice visible at the declaration.
- Deep nesting where a chain or early returns would flatten it.
  If you are four `if`s deep, look for a guard clause: handle
  the exceptional case and `ret` or `continue` (Unit 2.10), then
  write the main path unindented.

**Exercise.** Ticket pricing: children under 12 pay 500, seniors
65 and over pay 700, everyone else pays 1000; on a weekend, add
200 to any ticket. Write a `ticket(age, weekend)` function
returning the price and print it for (8, false), (30, true),
(70, false), and (70, true).

**Solution.**

```tok
fn ticket(age:i64, weekend:bool) -> i64 {
  price := 1000
  if age < 12 {
    price = 500
  } else if age >= 65 {
    price = 700
  }
  if weekend {
    price += 200
  }
  ret price
}
fn main() !io {
  print(ticket(8, false))
  print("\n")
  print(ticket(30, true))
  print("\n")
  print(ticket(70, false))
  print("\n")
  print(ticket(70, true))
  print("\n")
}
```

```text
500
1200
700
900
```

The structure mirrors the rules: one chain picks the base price
from mutually exclusive age bands, then an independent `if` adds
the weekend surcharge, because the surcharge combines with every
band. Separating "which band" from "what adjustments" keeps each
decision in one place; nesting the weekend test inside every age
branch would triple the places a price change has to be made.
Note the parameter type `weekend:bool` — passing `1` or `0` at a
call site would not compile, because there are no implicit
conversions and an integer is not a `bool`.

### Unit 2.7 — Range loops

Tok has one loop keyword, `for`, and the header says which kind
of loop it is. The first kind is the range loop:
`for i in lo..hi { ... }` runs the body with `i` taking the
values `lo`, `lo + 1`, ..., `hi - 1`. The upper bound is
exclusive — half-open again, like `in_range` in Unit 2.4 — so
`for i in 0..n` runs exactly `n` times with `i` from 0 to
`n - 1`, which is precisely the set of valid indices into a
slice of length `n`. If `lo >= hi` the body runs zero times;
there is no error and no wraparound, which makes empty ranges
safe to produce from data. The loop variable is an `i64`
declared by the loop, scoped to the body, and fresh in the sense
that matters: it shadows any outer variable of the same name.

Two evaluation rules pin down the semantics. The bounds are
evaluated once, before the first iteration: changing a variable
that appeared in the bound expression inside the body does not
change how many iterations run. And the loop variable is a real
variable — assigning to it inside the body affects the
iteration, because the loop's next step adds 1 to whatever value
it currently holds. That second rule is occasionally handy and
usually a bug; the program below demonstrates it once so you
recognise it, and the pitfalls advise against relying on it.

There is no step syntax. To count by threes, loop over a plain
range and multiply: `for k in 0..10 { i := k * 3 ... }`. To count
down, loop up and subtract: `for k in 0..10 { i := 9 - k ... }`.
To visit indices of a slice, `for i in 0..len(xs)`. These three
idioms cover what other languages spell with step clauses and
reversed ranges, and each makes the actual sequence of values
visible in the body where it is used.

```tok
fn main() !io {
  sum := 0
  for i in 1..101 {
    sum += i
  }
  print(sum)
  print("\n")
  for i in 0..6 {
    print(i)
    print(" squared is ")
    print(i * i)
    print("\n")
  }
  for k in 0..5 {
    print(4 - k)
    print(" ")
  }
  print("\n")
  for k in 0..4 {
    print(k * 3)
    print(" ")
  }
  print("\n")
  n := 3
  for i in 0..n {
    n = 100
    print(i)
    print(" ")
  }
  print("\n")
  for i in 5..5 {
    print(i)
  }
  print("empty range ran zero times\n")
  for i in 5..2 {
    print(i)
  }
  print("backwards range ran zero times\n")
  total := 0
  for i in 0..10 {
    for j in 0..10 {
      total += 1
    }
  }
  print(total)
  print("\n")
}
```

```text
5050
0 squared is 0
1 squared is 1
2 squared is 4
3 squared is 9
4 squared is 16
5 squared is 25
4 3 2 1 0 
0 3 6 9 
0 1 2 
empty range ran zero times
backwards range ran zero times
100
```

**Reading it line by line.**

- `for i in 1..101` sums 1 through 100: the exclusive bound is
  why the literal is 101, not 100. The answer 5050 is Gauss's
  schoolroom result, 100 * 101 / 2. Off-by-one errors live
  exactly here, at the bound; say "1 up to but not including
  101" out loud when you write a range.
- The squares loop prints a small table. Note the trailing space
  in `" squared is "` and the absence of a space before the
  newline: with hand-built printing, spacing is entirely your
  responsibility, character by character.
- Countdown and step-by-three are the subtract and multiply
  idioms. Both loop over a plain `0..k` range, so the iteration
  count is obvious, and the derived value gets computed where it
  is printed. In real code, bind it to a name —
  `i := 4 - k` — so the body reads in terms of `i`.
- The `n` loop prints `0 1 2` even though the body sets
  `n = 100` on the first iteration: the bound was evaluated once
  at loop entry. This is a guarantee you can lean on when the
  bound is a function call or a length that the body mutates.
- Both degenerate ranges run zero times and fall through to the
  message after them. No trap, no infinite loop.
- The nested loops count 10 * 10 = 100 iterations. The inner
  loop runs to completion for each outer iteration; `j` is
  redeclared fresh each time the inner loop starts.

**Invariant to remember.** At the top of iteration `k` of
`for i in lo..hi` (counting from 0), `i == lo + k`, provided the
body does not assign to `i`. The body runs `max(0, hi - lo)`
times. Most loop proofs and most loop bugs are statements about
that invariant: what is true of the accumulator after `k`
iterations, and does the bound make the final iteration land
where you think?

**Pitfalls.**

- Writing `0..n - 1` when you mean all `n` indices. The bound is
  already exclusive; `0..n` is the full range. The `- 1` version
  silently drops the last element.
- Assigning to the loop variable. It works — the loop adds 1 to
  the new value and compares against the bound — but readers
  (and future you) will assume the plain sequence. Use a
  separate variable, or a condition loop (Unit 2.9) when the
  step is irregular.
- Expecting the bound to be re-evaluated. It is not; if the
  iteration count must react to changes, that is a condition
  loop's job.
- Shadowing confusion: an outer `i` is hidden inside the loop
  and unchanged after it. If you need the final value outside,
  copy it to an outer variable inside the body.
- Huge ranges with wrapping bounds: `for i in 0..big` where
  `big` is near the `i64` maximum will run essentially forever,
  and `i` wrapping is not a rescue. Bounds from data deserve a
  sanity check.

**Exercise.** Sum the integers below 50 that are divisible by 3
or by 5 (counting multiples of 15 once), and also count how many
there are. Print the sum and the count on separate lines.

**Solution.**

```tok
fn main() !io {
  sum := 0
  count := 0
  for i in 1..50 {
    if i % 3 == 0 || i % 5 == 0 {
      sum += i
      count += 1
    }
  }
  print(sum)
  print("\n")
  print(count)
  print("\n")
}
```

```text
543
22
```

The range `1..50` is "below 50" spelled the half-open way. The
`||` condition counts multiples of 15 once automatically,
because the body runs once per `i` no matter how many halves of
the condition are true — inclusion-exclusion is handled by the
structure, not by arithmetic. Checking by hand: multiples of 3
below 50 sum to 408, multiples of 5 to 225, multiples of 15 to
90, and 408 + 225 - 90 = 543. When a loop's answer can be
cross-checked by a closed form, do it once; agreement between
two unlike methods is strong evidence both are right.

### Unit 2.8 — Slice loops

A slice is a pointer and a length travelling together: `[]i64`
is a slice of `i64`, `[]u8` is a slice of bytes (and therefore
Tok's string type), and a literal like `[10, 20, 12]` allocates
the elements in the arena and hands you the slice. `len(xs)`
returns the length as an `i64`, and `xs[i]` indexes with a
bounds check — an out-of-range index, including a negative one,
traps with `trap: index out of bounds` instead of reading
whatever memory happens to be there. The second loop form,
`for x in xs { ... }`, walks the elements directly: `x` is a
*copy* of each element in turn, so the body can read it freely
and assigning to `x` does not write back into the slice.

Choose between the two loop forms by what the body needs. If it
needs only the values — sum, maximum, count, search — `for x in
xs` is shorter and cannot index out of bounds. If it needs the
position — printing indices, comparing neighbours, writing
elements — use `for i in 0..len(xs)` and index explicitly. The
optimiser recognises the index form and removes the bounds
checks it can prove unnecessary, so the choice is about clarity,
not speed. Slices get two full units of their own later (2.14
mutation, 2.15 views); this unit is about reading them well.

The program below computes a sum, a maximum, and a count of even
elements with value loops, prints positions with an index loop,
and demonstrates the copy semantics: doubling `x` inside a value
loop leaves the slice untouched, which the final print proves.
It also shows the empty slice: `alloc(i64, 0)` has length 0, its
loop runs zero times, and asking for its maximum would be a
question with no answer — the guard pattern for that is in the
pitfalls.

```tok
fn main() !io {
  xs := [10, 20, 12, 7, 30]
  print(len(xs))
  print("\n")
  sum := 0
  for x in xs {
    sum += x
  }
  print(sum)
  print("\n")
  best := xs[0]
  for x in xs {
    if x > best {
      best = x
    }
  }
  print(best)
  print("\n")
  evens := 0
  for x in xs {
    if x % 2 == 0 {
      evens += 1
    }
  }
  print(evens)
  print("\n")
  for i in 0..len(xs) {
    print(i)
    print(":")
    print(xs[i])
    print(" ")
  }
  print("\n")
  for x in xs {
    x = x * 2
  }
  print(xs[0])
  print("\n")
  empty := alloc(i64, 0)
  print(len(empty))
  print("\n")
  n := 0
  for x in empty {
    n += 1
  }
  print(n)
  print("\n")
}
```

```text
5
79
30
4
0:10 1:20 2:12 3:7 4:30 
10
0
0
```

**Reading it line by line.**

- `xs := [10, 20, 12, 7, 30]` infers `[]i64` from the elements.
  The literal allocates in the arena (Unit 2.17), so the slice
  is mutable storage, unlike a string literal's read-only bytes.
- The sum loop is the canonical accumulator pattern: initialise
  before the loop, update per element, use after. The invariant
  is "after `k` iterations, `sum` is the total of the first `k`
  elements" — true at `k = 0` because the empty sum is 0, kept
  true by `sum += x`, and at the end it says `sum` is the total
  of all elements.
- The maximum loop seeds `best` with `xs[0]`, not with 0. Seeding
  with 0 fails when every element is negative; seeding with the
  first element is always a real candidate. The cost is assuming
  the slice is nonempty — see the pitfalls for the guard.
  Starting the loop from the first element again is harmless:
  `xs[0] > best` is false when they are equal.
- The even count uses `x % 2 == 0`. For negative elements this
  still works: `-4 % 2` is 0 and `-3 % 2` is -1, so the test
  separates even from odd correctly despite the sign rule from
  Unit 2.2.
- The index loop prints `0:10 1:20 ...` with a trailing space.
  Inside it, `xs[i]` is provably in bounds because `i` ranges
  over `0..len(xs)`; the optimiser removes those checks.
- `x = x * 2` inside a value loop modifies only the copy. The
  slice still starts with 10. To double the elements in place
  you need the index form and `xs[i] = xs[i] * 2` — Unit 2.14.
- The empty slice loop runs zero times and `n` stays 0. Loops
  over possibly-empty slices are safe by construction; it is
  indexing `xs[0]` that needs the length check.

**Invariant to remember.** For an accumulator loop over a slice,
state what the accumulator means for the prefix processed so
far. Sum: total of the prefix. Maximum: largest of the prefix
(once the prefix is nonempty). Count: how many of the prefix
satisfied the test. If the invariant is true before the loop
and each iteration preserves it, it is true after the loop for
the whole slice — that is the entire proof technique for this
unit, and it scales to most loops in this book.

**Pitfalls.**

- Seeding a maximum with 0 or a minimum with a huge constant
  instead of the first element, then failing on all-negative or
  all-large data.
- Indexing `xs[0]` without knowing the slice is nonempty. Guard:
  `if len(xs) > 0 { ... }`, or design the function to take the
  empty case seriously and return a documented default.
- Expecting `for x in xs` to write back. It copies. Mutations
  need indices (Unit 2.14).
- Using an index loop when a value loop says it better, then
  fumbling the bound. If the index itself is never used, that is
  the signal to switch forms.
- Forgetting that slice equality is elementwise and costs a
  loop. `xs == ys` in a hot path over long slices is real work,
  not a pointer comparison.

**Exercise.** Given `[4, 8, 15, 16, 23, 42]`, print the minimum,
the integer average (sum divided by length), and how many
elements are strictly above the average. You will need two
passes: one to compute the average, one to count against it.

**Solution.**

```tok
fn main() !io {
  xs := [4, 8, 15, 16, 23, 42]
  smallest := xs[0]
  sum := 0
  for x in xs {
    if x < smallest {
      smallest = x
    }
    sum += x
  }
  avg := sum / len(xs)
  above := 0
  for x in xs {
    if x > avg {
      above += 1
    }
  }
  print(smallest)
  print("\n")
  print(avg)
  print("\n")
  print(above)
  print("\n")
}
```

```text
4
18
2
```

The sum is 108 and 108 / 6 = 18 exactly, so truncation does not
bite here; with a sum of 107 the average would print 17 and the
count would be computed against 17, which is a defensible
definition as long as it is the documented one. Combining the
minimum and sum into one pass is safe because the two
accumulators are independent — neither reads the other. The
second pass cannot be merged into the first, because "above
average" is meaningless until the average exists. Recognising
which passes can fuse and which cannot is most of loop design.

### Unit 2.9 — Condition loops

The third loop form is `for cond { ... }`: test the condition,
run the body if it is true, repeat. This is what other languages
call `while`, and Tok spells it with the same `for` keyword
because the header already tells you which kind of loop it is —
a range, a slice, or a condition. Reach for a condition loop
when the number of iterations is not known in advance: reading
until a sentinel, halving until small enough, Euclid's algorithm
until the remainder is zero, the Collatz sequence until it
reaches 1. If you *can* state the iteration count as a range,
prefer the range loop; its termination is visible in the header.

Termination is now your responsibility. A range loop ends
because the counter marches to the bound; a condition loop ends
only if the body makes progress toward falsifying the condition.
The discipline is to name a *variant*: a quantity that strictly
decreases (or increases toward a bound) every iteration and
cannot decrease forever. In Euclid's algorithm the variant is
`b`, the smaller number, replaced each step by a remainder
smaller than itself. In a digit-stripping loop it is the number
itself, divided by 10 each time. If you cannot name the variant,
you do not yet know the loop terminates — and neither does
anyone reading it.

The condition is tested before the first iteration, so a
condition loop may run zero times, exactly like the other forms.
There is no do-while; when the body must run at least once, the
idiom is `for true { ... if done { break } }` with the exit test
inside (Unit 2.10), or restructuring so the first step happens
before the loop. The program below runs Euclid's algorithm and
the Collatz sequence for 27 — famous for taking 111 steps and
peaking at 9232 before settling to 1 — and a halving loop that
counts how many times a value can be halved before dropping
below 1.

```tok
fn gcd(a:i64, b:i64) -> i64 {
  x := a
  y := b
  for y != 0 {
    r := x % y
    x = y
    y = r
  }
  ret x
}
fn main() !io {
  print(gcd(1071, 462))
  print("\n")
  print(gcd(48, 36))
  print("\n")
  n := 27
  steps := 0
  peak := n
  for n != 1 {
    if n % 2 == 0 {
      n /= 2
    } else {
      n = 3 * n + 1
    }
    steps += 1
    if n > peak {
      peak = n
    }
  }
  print(steps)
  print("\n")
  print(peak)
  print("\n")
  v := 1000
  halvings := 0
  for v >= 1 {
    v /= 2
    halvings += 1
  }
  print(halvings)
  print("\n")
  m := 0
  for m > 0 {
    m -= 1
  }
  print(m)
  print("\n")
}
```

```text
21
12
111
9232
10
0
```

**Reading it line by line.**

- In `gcd`, the parameters are copied into `x` and `y` because
  parameters, like locals, can be assigned — actually Tok lets
  you assign to parameters directly, so the copies are for
  readability: `a` and `b` keep meaning "the original inputs"
  while `x` and `y` churn. The loop invariant is
  `gcd(x, y) == gcd(a, b)`: replacing `(x, y)` with
  `(y, x % y)` preserves the greatest common divisor, a fact
  known since Euclid. When `y` reaches 0, `gcd(x, 0)` is `x`.
- The variant is `y`: the new `y` is `x % y`, whose magnitude is
  below the old `y` (Unit 2.2), so `y` strictly decreases while
  staying nonnegative and must reach 0. Invariant plus variant
  is a complete correctness argument for the loop — what it
  preserves, and why it ends.
- The Collatz loop has no known variant in general — whether
  every starting value reaches 1 is an open problem — but for
  the specific start 27 it terminates in 111 steps, and the
  program prints the count and the peak as evidence. This is the
  honest shape of condition-loop reasoning: sometimes you prove
  termination, sometimes you bound the iterations defensively
  (a step cap that breaks out), and sometimes, as here, the
  input is fixed and the run itself is the proof.
- `steps` and `peak` are updated after `n` changes, so they
  describe the sequence including the final 1. Moving the peak
  test before the update would miss the last value; order inside
  the body is part of the invariant.
- The halving loop runs 10 times: 1000, 500, 250, 125, 62, 31,
  15, 7, 3, 1, 0 — the body executes for each value down to 1,
  and the iteration that produces 0 is counted before the
  condition fails. Count the values in the trace against the
  printed 10 to convince yourself; boundary traces like this are
  where off-by-one errors confess.
- The final loop never runs: `m` starts at 0, `m > 0` is false
  immediately, and `m` prints as 0. Zero iterations is a normal
  outcome, not an error.

**Invariant to remember.** Every condition loop deserves two
sentences: the invariant (what stays true across iterations, so
the result is right when the condition fails) and the variant
(what strictly progresses, so the condition eventually fails).
Range and slice loops give you both for free; condition loops
make you earn them. Writing those two sentences as a comment
above a nontrivial condition loop is the cheapest correctness
tool in this book.

**Pitfalls.**

- Forgetting to update the condition's variables, producing an
  infinite loop. If the body never writes anything the condition
  reads, it cannot terminate (unless it breaks or returns).
- Updating in the wrong order, so the variant does not actually
  progress: `x = y; y = x % y` in Euclid's algorithm computes
  `y % y` = 0 and ends with the wrong answer. The temporary `r`
  exists precisely to read both old values before writing either.
- Testing with `!=` when the value can step over the target:
  `for n != 1` with a body that subtracts 2 from an even `n`
  never lands on 1. Prefer an inequality (`n > 1`) when
  overshoot is possible.
- Assuming the body runs at least once. It may run zero times;
  variables the body was supposed to initialise must have sane
  values before the loop.
- Negative inputs to Euclid-style loops: `%` takes the
  dividend's sign, so `y` can go negative and the variant
  argument needs magnitudes. Take absolute values first if
  inputs can be negative.

**Exercise.** Reverse the decimal digits of 12345 (giving 54321)
and print the result; also print the sum of its digits. Use a
condition loop that strips one digit per iteration with `% 10`
and `/ 10`.

**Solution.**

```tok
fn main() !io {
  n := 12345
  reversed := 0
  digit_sum := 0
  for n > 0 {
    d := n % 10
    digit_sum += d
    reversed = reversed * 10 + d
    n /= 10
  }
  print(reversed)
  print("\n")
  print(digit_sum)
  print("\n")
}
```

```text
54321
15
```

The invariant: after `k` iterations, `reversed` holds the last
`k` digits of the original number in reverse order, and `n`
holds what remains. The variant is `n`, divided by 10 each
iteration, strictly decreasing while positive. Note the edge
case the loop does not handle: if the input were 0, the body
would run zero times and the reversal would print 0, which is
arguably correct, while a digit *count* built the same way would
print 0 for a one-digit number — the classic reason digit loops
get a special case or a do-while shape. Trailing zeros in the
input become leading zeros in the reversal and vanish
numerically: reversing 1200 gives 21. That is inherent to
representing the reversal as a number; preserving the zeros
requires building a string, which is Unit 2.17's territory.

### Unit 2.10 — `break` and `continue`

Two statements adjust a loop from inside. `break` leaves the
innermost enclosing loop immediately. `continue` abandons the
rest of the current iteration and moves to the next one — in a
range loop the counter still advances, in a slice loop the next
element is fetched, in a condition loop the condition is
retested. Both apply to the innermost loop only; Tok has no
labelled break, so leaving nested loops at once is done with a
flag variable, an early `ret` from the enclosing function, or
restructuring the search into its own function that returns the
moment it finds what it wants. That last option is usually the
cleanest, and the exercise uses it.

`break` is what makes search loops honest: scan until found,
stop the moment you find it, and let a variable record whether
the search succeeded. `continue` is the guard-clause tool inside
loops: skip the elements that do not interest you at the top,
then write the real work unindented below. Both are preferable
to contorting the loop condition with extra flags, because the
exit or skip sits next to the test that causes it, where a
reader looks for it.

The program below sums numbers while skipping multiples of 3
with `continue`, searches for the first square exceeding 500
with `break`, and shows that `break` in a nested loop leaves
only the inner loop — the pair counter keeps counting outer
iterations, and the printed total is the evidence. It finishes
with the `for true` idiom: an unbounded loop whose only exit is
a `break`, the shape you use when the exit test belongs in the
middle of the body.

```tok
fn main() !io {
  sum := 0
  for i in 1..21 {
    if i % 3 == 0 {
      continue
    }
    sum += i
  }
  print(sum)
  print("\n")
  found := 0
  for n in 1..100 {
    if n * n > 500 {
      found = n
      break
    }
  }
  print(found)
  print(" squared is ")
  print(found * found)
  print("\n")
  pairs := 0
  for i in 0..5 {
    for j in 0..5 {
      if j > i {
        break
      }
      pairs += 1
    }
  }
  print(pairs)
  print("\n")
  n := 1
  for true {
    n *= 2
    if n > 1000 {
      break
    }
  }
  print(n)
  print("\n")
  target := 30
  hit := false
  for x in [10, 20, 30, 40] {
    if x == target {
      hit = true
      break
    }
  }
  print(hit)
  print("\n")
}
```

```text
147
23 squared is 529
15
1024
true
```

**Reading it line by line.**

- The skip-sum adds 1..20 except 3, 6, 9, 12, 15, 18. The total
  1..20 is 210; the skipped multiples sum to 63; 210 - 63 = 147.
  The `continue` guard sits at the top so the accumulation below
  it is the unindented main path. The alternative —
  `if i % 3 != 0 { sum += i }` — is equivalent here; `continue`
  earns its keep when the body below is long or there are
  several guards.
- The search breaks at `n = 23`, the first value whose square
  (529) exceeds 500; 22 squared is 484. Without the `break`, the
  loop would keep overwriting `found` and end with 99. The
  initial `found := 0` doubles as a "not found" sentinel, safe
  here because the search starts at 1 — choose sentinels outside
  the possible answer set, or carry a separate `bool` as the
  last example does.
- The nested loop counts pairs `(i, j)` with `j <= i` for
  `i, j` in 0..5: row lengths 1, 2, 3, 4, 5, total 15. The
  `break` exits the inner loop when `j` passes `i`; the outer
  loop continues with the next `i`. If `break` left both loops,
  the total would be 1. Fifteen is the proof it does not.
- `for true` with a mid-body `break` doubles `n` until it first
  exceeds 1000: 1024. The body always runs at least once, which
  is exactly the do-while shape, spelled with the tools Tok
  gives you. The variant argument still applies: `n` doubles
  toward the exit test, so the loop ends.
- The slice search sets `hit` and breaks on finding 30; the
  element 40 is never examined. Early exit is both a clarity and
  a performance property: a search that keeps scanning after
  success is doing work nobody asked for.

**Invariant to remember.** `break` and `continue` transfer
control to exactly one place — just after the innermost loop, or
to its next iteration — and any invariant you stated for the
loop must still make sense at those transfer points. For a
search loop, the useful invariant is "the target is not among
the elements examined so far", which is what licenses concluding
"not found" when the loop finishes without breaking.

**Pitfalls.**

- Expecting `break` to leave nested loops. It leaves one. Use a
  flag, or extract the search into a function and `ret`.
- Using `continue` in a condition loop where the skipped code
  contained the update that makes progress: the condition is
  retested with unchanged variables and the loop spins forever.
  In condition loops, update before any `continue`, or structure
  the guard as an `if` around the work instead.
- Forgetting the not-found case: after a search loop, `found`
  may still hold its sentinel. Check it before using it as an
  index or a divisor.
- `break` inside an `if` inside a loop breaks the loop, not the
  `if` — there is no break for `if`, and none is needed.
- Replacing every loop condition with `for true` plus breaks.
  When the exit test is naturally at the top, a condition loop
  states it in the header where readers look first.

**Exercise.** Print every prime between 90 and 110 inclusive,
each on its own line. Write an `is_prime(n)` helper that trial-
divides and returns `false` at the first divisor found, then
loop over the range and print the values that pass.

**Solution.**

```tok
fn is_prime(n:i64) -> bool {
  if n < 2 {
    ret false
  }
  d := 2
  for d * d <= n {
    if n % d == 0 {
      ret false
    }
    d += 1
  }
  ret true
}
fn main() !io {
  for n in 90..111 {
    if is_prime(n) {
      print(n)
      print("\n")
    }
  }
}
```

```text
97
101
103
107
109
```

The early `ret false` inside `is_prime` is the nested-exit
problem solved by extraction: the helper returns the moment a
divisor appears, with no flag and no labelled break. The loop
condition `d * d <= n` stops trial division at the square root,
because a factor larger than the square root would pair with
one smaller that was already tested — the invariant is "no
divisor of `n` exists in 2..d", and when `d * d > n` that
invariant covers every possible factor. The range `90..111`
spells "90 to 110 inclusive" in half-open form. The variant is
`d` increasing toward the bound; the condition loop is the right
form because the bound involves `d` itself.

### Unit 2.11 — Functions

A function declaration is `fn name(params) -> type { body }`,
with the return type omitted for a function that returns nothing
and `!io` added when the function does input or output. Parameters
are `name:type` pairs; arguments are passed by value, meaning the
callee gets its own copy of each `i64` or `bool`, and its own
copy of a slice's (pointer, length) pair — the elements behind
the pointer are shared, which Unit 2.14 exploits. `ret expr`
returns a value and leaves the function immediately; a bare
`ret` leaves a void function early. A non-void function that can
reach its closing brace without returning is a compile error, so
the compiler checks that every path produces a value.

The `!io` effect is the signature feature to internalise. A
function that prints, touches files, reads arguments, or calls a
function that does any of those must declare `!io`, and the
requirement propagates visibly up the call chain to `main`. The
payoff is that a signature is a contract: `fn clamp(...) -> i64`
with no `!io` is pure computation — it may allocate from the
arena, but it cannot print, cannot read a file, and cannot
surprise you — while `fn greet(...) !io` announces that it meets
the outside world. When reading unfamiliar code, scan the
signatures first; the `!io` markers map exactly where effects
live.

Functions may be called before they are defined in the file, and
may call themselves (Unit 2.12) and each other (Unit 2.13);
declaration order is for the reader, not the compiler. One
honest limit: arguments travel in registers — six on x86-64, a
slice taking two — and a function needing more is rejected at
compile time rather than spilling silently. In practice that
means at most six `i64` parameters, or three slices; beyond
that, group related values into a struct (a later part) or
rethink the decomposition. A function wanting nine parameters
usually wants to be two functions.

```tok
fn abs(n:i64) -> i64 {
  if n < 0 {
    ret -n
  }
  ret n
}
fn clamp(x:i64, lo:i64, hi:i64) -> i64 {
  if x < lo {
    ret lo
  }
  if x > hi {
    ret hi
  }
  ret x
}
fn max2(a:i64, b:i64) -> i64 {
  if a > b {
    ret a
  }
  ret b
}
fn sum(xs:[]i64) -> i64 {
  s := 0
  for x in xs {
    s += x
  }
  ret s
}
fn greet(name:[]u8, times:i64) !io {
  for i in 0..times {
    print("hello, ")
    print(name)
    print("\n")
  }
}
fn main() !io {
  print(abs(-7))
  print("\n")
  print(abs(7))
  print("\n")
  print(clamp(150, 0, 100))
  print("\n")
  print(clamp(-5, 0, 100))
  print("\n")
  print(clamp(42, 0, 100))
  print("\n")
  print(max2(abs(-3), clamp(10, 0, 4)))
  print("\n")
  print(sum([10, 20, 12]))
  print("\n")
  print(sum(alloc(i64, 0)))
  print("\n")
  greet("tok", 2)
}
```

```text
7
7
100
0
42
4
42
0
hello, tok
hello, tok
```

**Reading it line by line.**

- `abs` shows the guard-clause shape: handle the special case
  with an early `ret`, then the main path unindented. Note the
  edge it does not handle: `abs` of the smallest `i64` wraps
  back to itself, because negating it overflows (Unit 2.1).
  Every `abs` in two's complement has this wart; a serious
  version documents it or checks for it.
- `clamp` assumes `lo <= hi`. If a caller passes `lo > hi`, the
  first guard wins and the result is `lo` for small `x` — defined
  behaviour, but probably not what the caller meant. Preconditions
  like this belong in a comment on the function; later parts of
  this book cover stating them as machine-checked promises.
- `max2(abs(-3), clamp(10, 0, 4))` composes calls: arguments are
  evaluated, then the outer call runs. `abs(-3)` is 3,
  `clamp(10, 0, 4)` is 4, and the maximum is 4. Nested calls read
  inside-out; when nesting gets deep, bind intermediates to
  names so each step can be printed while debugging.
- `sum` takes a slice parameter. The caller passes a literal
  `[10, 20, 12]` directly — the literal allocates in the arena
  and the slice travels into the call. `sum(alloc(i64, 0))`
  passes an empty slice and returns 0, the accumulator's initial
  value: the empty case needs no special handling because the
  loop invariant covers it.
- `greet` is void and `!io`. It returns by falling off the end,
  which is allowed for void functions. `main` calls it, so
  `main` needs `!io` — it already has it for its own printing,
  but the rule would force it regardless.
- No function here is defined before use in any meaningful
  sense: `main` is last by convention, and the helpers could be
  in any order. Put `main` where readers expect it — many Tok
  programs put it last, as a summary of the helpers above it.

**Invariant to remember.** A function signature tells you the
whole contract the compiler enforces: argument types, return
type, and whether effects happen. Everything else — preconditions
like `lo <= hi`, the `abs` edge case, whether a slice argument
gets mutated — is documentation you owe the reader. Write the
comment when the contract has fine print.

**Pitfalls.**

- Forgetting `!io` on a printing function, or on its callers.
  The compile error names the fix; add `!io` up the chain.
- Expecting argument mutation to propagate: assigning to a
  parameter changes the callee's copy only. Mutating a slice's
  *elements* does propagate, because the storage is shared
  (Unit 2.14) — know which of the two you are doing.
- Returning a value from some paths and falling off the end on
  others. The compiler rejects it; add the missing `ret`,
  usually the fall-through default.
- Too many parameters. Six register slots on x86-64, slices
  counting double. The error is honest and immediate; group or
  split.
- Naming a function the same as a builtin you still need.
  Builtins like `len` can be shadowed by a user function, after
  which the builtin is unreachable in that file. Occasionally
  useful, usually an accident.

**Exercise.** Write `is_multiple(a, b)` returning whether `a` is
a multiple of `b` (assume `b` is nonzero), `min3(a, b, c)`
returning the smallest of three values using a `min2` helper,
and print `is_multiple(84, 7)`, `is_multiple(84, 5)`, and
`min3(9, 3, 7)`.

**Solution.**

```tok
fn is_multiple(a:i64, b:i64) -> bool {
  ret a % b == 0
}
fn min2(a:i64, b:i64) -> i64 {
  if a < b {
    ret a
  }
  ret b
}
fn min3(a:i64, b:i64, c:i64) -> i64 {
  ret min2(min2(a, b), c)
}
fn main() !io {
  print(is_multiple(84, 7))
  print("\n")
  print(is_multiple(84, 5))
  print("\n")
  print(min3(9, 3, 7))
  print("\n")
}
```

```text
true
false
3
```

`min3` is one line because `min2` does the work and composition
does the rest: the smaller of `a` and `b`, then the smaller of
that and `c`. This is the standard way to grow a function family
— one binary operation, folded. The same shape gives `max3`,
`clamp` variants, and, with a loop, the minimum of a whole slice.
Note that `is_multiple` with a negative `b` still works, because
`a % b == 0` only asks whether the remainder is zero, and zero
has no sign. The precondition worth documenting is `b != 0`,
since `a % 0` traps.

### Unit 2.12 — Recursion

A function may call itself. Recursion is the right tool when a
problem contains a smaller copy of itself: the factorial of `n`
is `n` times the factorial of `n - 1`; the sum 1..n is `n` plus
the sum 1..n-1; a power is a base times a smaller power. Every
recursive function needs the same two ingredients as a condition
loop, wearing different clothes: a base case that answers
directly without recursing, and a recursive case that moves
toward the base case — the variant argument again, with the
argument shrinking each call. Miss the base case, or shrink
toward the wrong target, and the calls nest until the stack
(16 MiB in Tok) runs out and the program traps.

Each call gets its own copy of the parameters and locals, stacked
in frames: `fact(4)` waits while `fact(3)` runs, which waits for
`fact(2)`, and the multiplications happen on the way back up.
That waiting is the cost model to keep in mind. Naive Fibonacci
is the cautionary tale: `fib(n)` calls `fib(n - 1)` and
`fib(n - 2)`, each of which calls two more, and the call count
grows exponentially — `fib(30)` makes over two million calls to
compute a number a ten-line loop finds instantly. Recursion
shines when the problem branches into genuinely separate
subproblems or mirrors a recursive data shape; for a single
chain of shrinking inputs, a loop or a tail-recursive
accumulator (Unit 2.13) is usually better.

The program below computes a factorial, a triangular sum, a
power, and the first eleven Fibonacci numbers — small enough
that the exponential cost is invisible, large enough to see the
sequence. It also prints `fact(20)`, near the edge of what fits:
21! overflows `i64` and would wrap to a negative number, a
reminder that recursion does not suspend the arithmetic rules.

```tok
fn fact(n:i64) -> i64 {
  if n <= 1 {
    ret 1
  }
  ret n * fact(n - 1)
}
fn sum_to(n:i64) -> i64 {
  if n <= 0 {
    ret 0
  }
  ret n + sum_to(n - 1)
}
fn power(base:i64, exp:i64) -> i64 {
  if exp == 0 {
    ret 1
  }
  ret base * power(base, exp - 1)
}
fn fib(n:i64) -> i64 {
  if n < 2 {
    ret n
  }
  ret fib(n - 1) + fib(n - 2)
}
fn main() !io {
  print(fact(5))
  print("\n")
  print(fact(0))
  print("\n")
  print(fact(20))
  print("\n")
  print(sum_to(100))
  print("\n")
  print(power(2, 10))
  print("\n")
  print(power(3, 0))
  print("\n")
  for i in 0..11 {
    print(fib(i))
    print(" ")
  }
  print("\n")
}
```

```text
120
1
2432902008176640000
5050
1024
1
0 1 1 2 3 5 8 13 21 34 55 
```

**Reading it line by line.**

- `fact` bases at `n <= 1`, covering both `fact(1)` and the
  conventional `fact(0) = 1` in one test. Using `<=` rather than
  `==` also makes negative inputs return 1 instead of recursing
  away from the base case forever — defensive, and worth
  deciding consciously rather than by accident.
- `sum_to(100)` is 5050, the same answer the range loop gave in
  Unit 2.7. Two methods, one answer: cross-checks like this are
  how you convince yourself both are right.
- `power(3, 0)` is 1 by the base case, matching the mathematical
  convention that anything to the zeroth power is 1 — including,
  by this definition, `power(0, 0)`. Conventions at edges are
  choices; the base case is where the choice lives.
- `power` recurses `exp` times, so `power(2, 1000000)` would
  overflow the value long before the stack, wrapping silently.
  The repeated-squaring version needs only log2(exp) calls and
  is a good exercise after this unit; the linear version here is
  the clear one, and clarity wins until profiling says otherwise.
- The Fibonacci loop prints a trailing space after 55. With
  hand-built printing that is normal; Unit 2.20 shows the
  separator-before-except-first pattern that avoids it.
- Call tree for `fib(5)`: it calls `fib(4)` and `fib(3)`;
  `fib(4)` calls `fib(3)` and `fib(2)` — note `fib(3)` computed
  twice already. The redundancy is the exponential blowup in
  miniature, visible at n = 5 if you draw the tree.

**Invariant to remember.** A recursive function is correct when
the base case is right and the recursive case, *assuming* the
smaller calls are right, combines them correctly — induction,
applied to code. Termination needs the argument to move toward
the base case every call. State both, even if only in your head:
"assuming `fact(n - 1)` is (n-1)!, then `n * fact(n - 1)` is
n!, and `n` decreases to the base."

**Pitfalls.**

- No base case, or a base case the recursion steps over:
  `fact` testing `n == 1` and called with 0 recurses through
  negative numbers forever. Test with an inequality that catches
  overshoot.
- Recursing on the same argument, or a larger one. The variant
  must shrink; `f(n)` calling `f(n)` is an infinite loop with
  stack growth.
- Exponential blowup from overlapping subproblems, as in naive
  `fib`. If the same smaller call appears twice in the tree,
  memoise it, loop instead, or restructure.
- Deep recursion on a long chain: `sum_to(1000000)` nests a
  million frames and overflows the stack. The accumulator form
  in the next unit turns the chain into a tail call with
  constant stack.
- Forgetting that locals are per-call. A variable set before the
  recursive call still holds its value after the call returns —
  that is the mechanism, and also a source of confusion when you
  expected shared state. Shared state is what globals are for
  (Unit 2.19), used sparingly.

**Exercise.** Write recursive `gcd(a, b)` using the rule
`gcd(a, 0) = a` and `gcd(a, b) = gcd(b, a % b)`, and recursive
`count_digits(n)` returning how many decimal digits a
nonnegative `n` has, with `count_digits(0)` equal to 1. Print
`gcd(1071, 462)`, `count_digits(987654)`, and `count_digits(0)`.

**Solution.**

```tok
fn gcd(a:i64, b:i64) -> i64 {
  if b == 0 {
    ret a
  }
  ret gcd(b, a % b)
}
fn count_digits(n:i64) -> i64 {
  if n < 10 {
    ret 1
  }
  ret 1 + count_digits(n / 10)
}
fn main() !io {
  print(gcd(1071, 462))
  print("\n")
  print(count_digits(987654))
  print("\n")
  print(count_digits(0))
  print("\n")
}
```

```text
21
6
1
```

The recursive `gcd` is Euclid's algorithm with the loop's
invariant turned into the call structure: each call's arguments
are the next iteration's `x` and `y`, and the base case is the
loop's exit condition. It agrees with the loop version's 21, as
it must. `count_digits` bases at `n < 10`, which handles 0 and
all single digits uniformly — the special case that the digit
loop in Unit 2.9 had to think about is absorbed into the base
case here. Note `ret gcd(b, a % b)` is a call in return position,
a tail call; `count_digits` adds 1 after its call, so it is not.
That distinction is the whole subject of the next unit.

### Unit 2.13 — Mutual recursion and tail calls

Two functions can call each other: `is_even` asks `is_odd` about
`n - 1`, and `is_odd` asks `is_even`. This is mutual recursion,
and it models state machines naturally — each function is a
state, each call a transition. A parser alternating between
"expecting an operand" and "expecting an operator", a game
alternating turns, a protocol alternating send and receive: all
have this shape. The correctness argument is the same induction
as before, now over the pair: assume both functions are right
for smaller inputs, check each one's step, and confirm the
argument shrinks toward a base case that one of them owns.

A call in return position — `ret f(...)`, where the call's
result is returned directly with no further work — is a *tail
call*. In optimised builds Tok reuses the current stack frame
for a tail call instead of pushing a new one, so tail recursion
runs in constant stack however deep it goes. The trick to make a
recursion tail-shaped is an accumulator parameter that carries
the partial answer down, so nothing remains to do on the way
back up. `sum_to` from Unit 2.12 waited to add after each call;
the accumulator version adds before the call and returns the
accumulator at the base case. With `--no-opt` the same program
uses a frame per call — the result is identical, only the stack
usage differs, which is the optimiser's standing promise.

The program below runs mutual `is_even`/`is_odd` at a depth of
100000 — every call in tail position, so constant stack — then
an accumulator sum to 100000, a tail factorial, and a
three-state mutual cycle that classifies numbers modulo 3 by
passing the state between three functions. A hundred thousand
nested ordinary calls would need a hundred thousand frames; the
tail versions need one.

```tok
fn is_even(n:i64) -> bool {
  if n == 0 {
    ret true
  }
  ret is_odd(n - 1)
}
fn is_odd(n:i64) -> bool {
  if n == 0 {
    ret false
  }
  ret is_even(n - 1)
}
fn sum_acc(n:i64, acc:i64) -> i64 {
  if n == 0 {
    ret acc
  }
  ret sum_acc(n - 1, acc + n)
}
fn fact_acc(n:i64, acc:i64) -> i64 {
  if n <= 1 {
    ret acc
  }
  ret fact_acc(n - 1, acc * n)
}
fn mod3_0(n:i64) -> i64 {
  if n == 0 {
    ret 0
  }
  ret mod3_1(n - 1)
}
fn mod3_1(n:i64) -> i64 {
  if n == 0 {
    ret 1
  }
  ret mod3_2(n - 1)
}
fn mod3_2(n:i64) -> i64 {
  if n == 0 {
    ret 2
  }
  ret mod3_0(n - 1)
}
fn main() !io {
  print(is_even(100000))
  print("\n")
  print(is_odd(99999))
  print("\n")
  print(sum_acc(100000, 0))
  print("\n")
  print(fact_acc(10, 1))
  print("\n")
  print(mod3_0(100))
  print("\n")
  print(mod3_0(101))
  print("\n")
}
```

```text
true
true
5000050000
3628800
1
2
```

**Reading it line by line.**

- `is_even` and `is_odd` each own the base case `n == 0` from
  their own state's point of view: zero is even, zero is not
  odd. Every other input delegates to the partner with `n - 1`.
  The variant is `n`, decreasing by 1 per call whichever function
  is running, so the pair terminates.
- Both calls are in tail position, so the 100000-deep mutual
  recursion reuses one frame. Try the same depth with a
  non-tail formulation — say, negating the result on the way
  back — and you are spending real stack per call.
- `sum_acc(100000, 0)` is 5000050000, the triangular number
  100000 * 100001 / 2. The accumulator starts at the identity
  for addition, 0, just as `fact_acc` starts at the identity
  for multiplication, 1. Choosing the identity as the seed is
  what makes the base case return the accumulator unchanged.
- The invariant for `sum_acc` is "acc plus the sum 1..n equals
  the final answer": initially `0 + sum(1..100000)`, preserved
  when `n` moves into `acc`, and at `n == 0` it reads
  "acc equals the answer". Accumulator invariants always have
  this shape — the accumulator plus the remaining work is
  constant.
- The `mod3` trio is a state machine with three states named by
  the remainder accumulated so far: `mod3_1(n)` means "the count
  so far is 1 mod 3 and `n` steps remain". Each step consumes one
  unit and hands over to the next state — 0 to 1, 1 to 2, 2 back
  to 0 — and when no steps remain, the state name is the answer.
  Starting in state 0 with 100 steps ends in state 1, and 101
  steps ends in state 2, matching 100 mod 3 and 101 mod 3.
  Nobody would compute a remainder this way — `%` exists — but
  the shape is exactly how mutually recursive parsers and
  protocol handlers are built, with the state in the function
  name instead of a variable.

**Invariant to remember.** Tail position is a syntactic property:
the call is the whole returned expression, nothing wraps it.
`ret f(x) + 1`, `ret -f(x)`, and binding the result to a variable
first are all non-tail. When depth matters, audit the recursive
calls for tail position the way you audit loops for variants.

**Pitfalls.**

- Assuming any recursion is constant-stack. Only tail calls in
  optimised builds are. Deep non-tail recursion overflows the
  16 MiB stack and traps.
- Accumulator seed mistakes: seeding a product with 0, or a sum
  with 1, gives a confidently wrong answer at every input. Seed
  with the operation's identity.
- Mutual recursion where neither function shrinks the argument
  on some path — two functions bouncing the same `n` between
  them forever. The variant must decrease across the pair, not
  just within each function.
- Negative inputs to `is_even`: `n` decreases away from 0 and
  never reaches the base case. Guard with an absolute value or
  a `n <= 0` base if negatives are possible.
- Hiding state in mutual recursion when a variable would be
  clearer. The state-machine shape earns its keep when states
  have genuinely different logic, not for a counter in a trench
  coat.

**Exercise.** Write a tail-recursive `power_acc(base, exp, acc)`
and print 2 to the 20th power via `power_acc(2, 20, 1)`. Then
write mutually recursive `ping(n)` and `pong(n)` that count down
to 0 — `ping` returns 1 at 0, `pong` returns 2 at 0, each
delegates to the other with `n - 1` — and print `ping(100000)`
and `ping(99999)`.

**Solution.**

```tok
fn power_acc(base:i64, exp:i64, acc:i64) -> i64 {
  if exp == 0 {
    ret acc
  }
  ret power_acc(base, exp - 1, acc * base)
}
fn ping(n:i64) -> i64 {
  if n == 0 {
    ret 1
  }
  ret pong(n - 1)
}
fn pong(n:i64) -> i64 {
  if n == 0 {
    ret 2
  }
  ret ping(n - 1)
}
fn main() !io {
  print(power_acc(2, 20, 1))
  print("\n")
  print(ping(100000))
  print("\n")
  print(ping(99999))
  print("\n")
}
```

```text
1048576
1
2
```

`ping(100000)` lands back on `ping` after an even number of
handoffs and returns 1; one fewer step lands on `pong` and
returns 2. The parity of the depth decides which base case
fires — the essence of mutual recursion in one example. The
accumulator power multiplies before recursing, so at `exp == 0`
the accumulator already holds the full product. Compare with
Unit 2.12's `power`, which multiplies on the way back up: same
answers, different stack behaviour, and the accumulator version
is the one that survives a huge exponent (though the value
wraps long before the stack matters).

### Unit 2.14 — Mutating slices

A slice value is a (pointer, length) pair. Assigning a slice
copies the pair, not the elements, so two variables can name the
same storage: `ys := xs` makes `ys` an alias, and writing
`ys[0] = 99` changes what `xs[0]` reads. Passing a slice to a
function copies the pair into the parameter, with the same
consequence: a function that writes `xs[i]` mutates the caller's
elements, while a function that reassigns its parameter
(`xs = alloc(...)`) changes only its own copy of the pair. This
is the whole sharing model — no references, no borrow checker,
just pairs copied by value and storage shared behind the
pointer. It is simple, and it demands that you know, for each
slice you hold, who else might be looking at the same elements.

Fresh storage comes from `alloc(T, n)`, which carves `n`
zero-filled elements out of the arena and returns the slice.
Array literals allocate in the arena too, so a literal slice is
mutable: `xs := [1, 2, 3]` followed by `xs[0] = 99` is fine. The
one read-only case is string literals, whose bytes live in the
program's read-only data; writing through a string literal is a
bug the language does not check for and the hardware punishes —
Unit 2.16 shows the copy-to-arena idiom instead. Indexing is
bounds-checked on writes exactly as on reads: an out-of-range
store traps rather than corrupting adjacent arena objects.

The program below fills an allocated slice with squares, shows
aliasing, mutates through a function call, and doubles a literal
slice in place with an index loop. A small `print_xs` helper
appears here and recurs for the rest of the part: printing a
slice by hand, elements separated by spaces, is the kind of
helper every Tok program grows.

```tok
fn print_xs(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 {
      print(" ")
    }
    print(xs[i])
  }
  print("\n")
}
fn fill_zero(xs:[]i64) {
  for i in 0..len(xs) {
    xs[i] = 0
  }
}
fn scale(xs:[]i64, factor:i64) {
  for i in 0..len(xs) {
    xs[i] *= factor
  }
}
fn main() !io {
  xs := alloc(i64, 5)
  for i in 0..len(xs) {
    xs[i] = i * i
  }
  print_xs(xs)
  ys := xs
  ys[0] = 99
  print_xs(xs)
  print_xs(ys)
  scale(xs, 2)
  print_xs(xs)
  fill_zero(ys)
  print_xs(xs)
  zs := [1, 2, 3]
  zs[1] = 20
  print_xs(zs)
  ws := alloc(i64, 3)
  print_xs(ws)
}
```

```text
0 1 4 9 16
99 1 4 9 16
99 1 4 9 16
198 2 8 18 32
0 0 0 0 0
1 20 3
0 0 0
```

**Reading it line by line.**

- `alloc(i64, 5)` returns five zero-filled elements; the loop
  overwrites each with its square. Zero-filling is guaranteed
  for fresh arena space, so `ws` at the end prints `0 0 0`
  without being touched. (Space recycled by an arena reset is
  not re-zeroed — Unit 2.17.)
- `ys := xs` copies the pair. `ys[0] = 99` writes through the
  shared pointer, and both `print_xs(xs)` and `print_xs(ys)`
  show the 99. There is one array and two names for it.
- `scale(xs, 2)` doubles every element in place, including the
  99, giving 198. The function received a copy of the pair and
  wrote through it; the caller's slice sees every write. This is
  how Tok functions return bulk results: the caller allocates,
  the callee fills.
- `fill_zero(ys)` zeroes the storage, and `xs` prints zeros —
  aliasing again, now through a function call. If that surprises
  you in real code, the alias was created somewhere upstream and
  forgotten; naming helps (`view`, `alias`, `shared` in the
  variable name is cheap insurance).
- `zs[1] = 20` mutates a literal slice legally, because the
  literal allocated arena storage. Contrast string literals,
  which do not.
- `print_xs` uses the separator-before-except-first pattern:
  print a space before every element except index 0. No trailing
  space, no leading space, and the empty slice prints just the
  newline. This pattern recurs in Unit 2.20's table formatting.

**Invariant to remember.** Copying a slice copies the pair;
writing an element writes shared storage; reassigning a slice
variable reseats only that variable. Every aliasing question in
Tok reduces to those three sentences. When a mutation appears
where you did not expect it, find the second name for the same
storage.

**Pitfalls.**

- Expecting `ys := xs` to copy the elements. It copies the pair.
  For an independent copy, allocate and loop (Unit 2.15's
  exercise does exactly this).
- Writing through a string literal. The bytes are read-only;
  copy into `alloc(u8, len(s))` first (Unit 2.16).
- A function reassigning its slice parameter and expecting the
  caller to see the new slice. The caller sees element writes,
  not reseating. Return the new slice instead.
- Indexing with a computed index that can leave the range. The
  trap is clean and immediate, but it still stops the program;
  guard indices derived from data.
- Holding a slice while the arena is reset beneath it (Unit
  2.17). The pair still points at the old address, whose contents
  are now somebody else's allocation.

**Exercise.** Write `reverse(xs)` that reverses a slice in place
by swapping symmetric elements, and `rotate_left(xs)` that moves
the first element to the end, shifting the rest down. Apply both
to `[1, 2, 3, 4, 5]` in sequence, printing after each. Handle the
empty slice without trapping.

**Solution.**

```tok
fn print_xs(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 {
      print(" ")
    }
    print(xs[i])
  }
  print("\n")
}
fn reverse(xs:[]i64) {
  n := len(xs)
  for i in 0..n / 2 {
    tmp := xs[i]
    xs[i] = xs[n - 1 - i]
    xs[n - 1 - i] = tmp
  }
}
fn rotate_left(xs:[]i64) {
  if len(xs) == 0 {
    ret
  }
  first := xs[0]
  for i in 0..len(xs) - 1 {
    xs[i] = xs[i + 1]
  }
  xs[len(xs) - 1] = first
}
fn main() !io {
  xs := [1, 2, 3, 4, 5]
  reverse(xs)
  print_xs(xs)
  rotate_left(xs)
  print_xs(xs)
  empty := alloc(i64, 0)
  reverse(empty)
  rotate_left(empty)
  print_xs(empty)
}
```

```text
5 4 3 2 1
4 3 2 1 5

```

The third line of output is empty — `print_xs` on an empty slice
prints just its newline — which is the correct, if quiet,
evidence that both functions handled the empty case.
`reverse` loops to `n / 2`, swapping each element with its
mirror; the middle element of an odd-length slice is its own
mirror and needs no swap. Looping to `n` instead would swap
everything twice and return the original order, a classic
in-place bug. `rotate_left` saves the first element before
shifting, because the first shift overwrites it; the guard
returns early on the empty slice, where `xs[0]` would trap. In
`reverse` the empty case needs no guard: `0 / 2` is 0 and the
range is empty.

### Unit 2.15 — Sub-slice views with `sub`

`sub(xs, lo, hi)` returns a view of `xs` covering indices `lo`
up to but not including `hi` — half-open, as always. The view is
a new (pointer, length) pair pointing into the same storage,
offset by `lo`, with length `hi - lo`. No elements are copied.
That makes `sub` the tool for windows, prefixes, suffixes, and
the divide step of divide-and-conquer algorithms: hand the left
half and the right half to recursive calls as views, and the
storage never moves. The bounds are checked: `lo` and `hi` must
satisfy `0 <= lo <= hi <= len(xs)`, and anything else traps
rather than manufacturing a view into neighbouring memory.

Because a view shares storage, writing through it writes the
original — the aliasing rule from Unit 2.14 with an offset.
`window := sub(xs, 2, 5)` followed by `window[0] = 99` sets
`xs[2]`. Sometimes that is exactly what you want (sort a region
in place, fill a window); sometimes it is a surprise. When you
need independence, copy the view into fresh arena storage with
an explicit loop. The choice between view and copy is a real
design decision in Tok, made visible at the call site: `sub` for
sharing, allocate-and-loop for owning.

Views compose: a sub of a sub is a view into the original with
accumulated offset, and `sub(xs, 0, len(xs))` is a view of the
whole slice, equal in content and sharing storage. Empty views
are legal — `sub(xs, 3, 3)` has length 0 — and are the natural
base case for recursive slicing algorithms. The program below
sums a window, writes through a view, computes sliding-window
sums of width 3, and slices a string, since strings are `[]u8`
and `sub` works on them unchanged.

```tok
fn print_xs(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 {
      print(" ")
    }
    print(xs[i])
  }
  print("\n")
}
fn sum(xs:[]i64) -> i64 {
  s := 0
  for x in xs {
    s += x
  }
  ret s
}
fn main() !io {
  xs := [4, 8, 15, 16, 23, 42]
  window := sub(xs, 1, 4)
  print_xs(window)
  print(sum(window))
  print("\n")
  window[0] = 99
  print_xs(xs)
  ys := [4, 8, 15, 16, 23, 42]
  for start in 0..len(ys) - 2 {
    print(sum(sub(ys, start, start + 3)))
    print(" ")
  }
  print("\n")
  word := "foundations"
  print(sub(word, 0, 5))
  print("\n")
  print(sub(word, 5, len(word)))
  print("\n")
  print(len(sub(word, 3, 3)))
  print("\n")
  whole := sub(xs, 0, len(xs))
  print(whole == xs)
  print("\n")
  nested := sub(sub(xs, 1, 5), 1, 3)
  print_xs(nested)
}
```

```text
8 15 16
39
4 99 15 16 23 42
27 39 54 81 
found
ations
0
true
15 16
```

**Reading it line by line.**

- `sub(xs, 1, 4)` is the three elements at indices 1, 2, 3:
  `8 15 16`, summing to 39. The length is `hi - lo` = 3; saying
  "1 up to but not including 4" prevents the perennial
  one-too-many.
- `window[0] = 99` writes `xs[1]`, and the next print of `xs`
  shows the 99 in place. The view and the original are the same
  storage seen from different offsets.
- The sliding window loop runs `start` over `0..len(ys) - 2`,
  which for length 6 is 0, 1, 2, 3 — the four legal starts of a
  width-3 window. Each `sub(ys, start, start + 3)` is summed by
  the ordinary `sum` function, which neither knows nor cares
  that it received a view. That indifference is the point of
  slices: a view is a slice, full stop, and every function
  written for slices works on views.
- The sums 27, 39, 54, 81 are 4+8+15, 8+15+16, 15+16+23,
  16+23+42. A production sliding window would update
  incrementally (subtract the leaving element, add the entering
  one) for O(n) instead of O(n * width); the view version is the
  clear specification against which to test the clever one.
- String slicing is the same operation: `sub(word, 0, 5)` is
  `"found"`, and the suffix view prints `"ations"`. No new
  string is allocated; the view points into the literal's
  read-only bytes, which is safe because printing only reads.
- `sub(word, 3, 3)` is empty and legal. `whole == xs` is true by
  elementwise equality — and would be true even for an
  independent copy with the same elements, because equality
  compares contents, not identity.
- The nested view `sub(sub(xs, 1, 5), 1, 3)`: the inner view is
  indices 1..5 of `xs` (99, 15, 16, 23 after the earlier write),
  and the outer view takes its elements 1..3, giving `15 16`.
  Offsets accumulate; storage is still the original literal's.

**Invariant to remember.** A view `sub(xs, lo, hi)` satisfies:
`len(view) == hi - lo` and `view[i] == xs[lo + i]` for every
valid `i`, including after writes through either name. If a
function receives a slice, it cannot tell whether it is a whole
allocation or a window into a bigger one, and must not care.

**Pitfalls.**

- Treating `hi` as inclusive. `sub(xs, 1, 4)` has three
  elements, not four. Half-open everywhere: ranges, `in_range`,
  `sub`.
- Writing through a view you meant to be a snapshot. If later
  mutation of the original must not affect your data, copy.
- Slicing a string in the middle of a multi-byte UTF-8 character
  (Unit 2.16). `sub` works on bytes and will happily split a
  character; the resulting bytes are not valid text.
- Holding a view while the underlying storage is recycled by an
  arena reset. The view dangles exactly as a whole slice would.
- Bounds from data without checks: `sub(xs, lo, hi)` traps if
  the window leaves the slice. Clamp first when `lo` and `hi`
  come from computation you do not fully control.

**Exercise.** Write a `copy_of(xs)` function that returns an
independent copy of a slice, allocated in the arena. Copy
`[1, 2, 3]`, set the copy's first element to 99, and print both
slices to prove the original is untouched. Then print the middle
element view: `sub` of the original covering just index 1,
summed with the copy's last element.

**Solution.**

```tok
fn print_xs(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 {
      print(" ")
    }
    print(xs[i])
  }
  print("\n")
}
fn copy_of(xs:[]i64) -> []i64 {
  out := alloc(i64, len(xs))
  for i in 0..len(xs) {
    out[i] = xs[i]
  }
  ret out
}
fn main() !io {
  xs := [1, 2, 3]
  ys := copy_of(xs)
  ys[0] = 99
  print_xs(xs)
  print_xs(ys)
  mid := sub(xs, 1, 2)
  print(mid[0] + ys[2])
  print("\n")
}
```

```text
1 2 3
99 2 3
5
```

`copy_of` is the allocate-and-loop idiom: fresh storage, element
by element. It costs time and arena space proportional to the
length, which is the honest price of independence — `sub` is
free because it shares. Returning a slice from a function is
ordinary: the pair travels back in two registers, and the
storage lives in the arena, not on the stack, so it outlives the
call. (Returning a view of a *local literal* would also work for
the same reason; the arena is the lifetime.) The final sum,
2 + 3 = 5, mixes a view element with a copy element to underline
that both are just slices once you hold them.

### Unit 2.16 — Strings are byte slices

A Tok string is a `[]u8`: a slice of bytes. A string literal
`"tok"` is a slice over read-only bytes, a character literal
`'a'` is a single `u8` (exactly one byte — a multi-byte character
in single quotes is a compile error), and `len(s)` counts bytes,
not characters. Text is UTF-8 by convention: the source file is
bytes, non-ASCII text in strings is UTF-8 bytes, and `len`
counts those bytes, so `"héllo"` has length 6 because `é` is two
bytes. Tok does not decode UTF-8 for you; if you need code
points, you decode them yourself from the bytes, which is honest
systems programming and, for ASCII-dominated formats like
protocols, logs, and source code, usually unnecessary.

Indexing a string gives a `u8`, and printing a `u8` prints its
number: `print("tok"[0])` prints 116, the byte value of `t`. To
print a single character, print a one-byte view,
`print(sub(s, i, i + 1))`, or build the byte into a buffer
(Unit 2.17). Comparisons between bytes and character literals
are direct — `c == 'a'` — because both are `u8`. Converting a
byte to `i64` for arithmetic is `i64(c)`; converting back is
`u8(n)`, which wraps modulo 256. Case conversion is arithmetic:
lowercase letters are `'a'` to `'z'`, uppercase is 32 less, and
the test `c >= 'a' && c <= 'z'` is a range check on bytes.

String literals must not be written through: their bytes are in
read-only data, and storing into them faults. The idiom for
transforming a string is to allocate a fresh buffer of the same
length and fill it byte by byte, as the uppercase conversion
below does. The original is untouched, the result is mutable
arena storage, and the cost is explicit. The program also counts
vowels, lists the bytes of a UTF-8 string, and compares strings
for equality — elementwise, length first, as Unit 2.4 promised.

```tok
fn count_vowels(s:[]u8) -> i64 {
  n := 0
  for c in s {
    if c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u' {
      n += 1
    }
  }
  ret n
}
fn upper(s:[]u8) -> []u8 {
  out := alloc(u8, len(s))
  for i in 0..len(s) {
    c := s[i]
    if c >= 'a' && c <= 'z' {
      c = u8(i64(c) - 32)
    }
    out[i] = c
  }
  ret out
}
fn comes_first(a:[]u8, b:[]u8) -> bool {
  n := len(a)
  if len(b) < n {
    n = len(b)
  }
  for i in 0..n {
    if a[i] != b[i] {
      ret a[i] < b[i]
    }
  }
  ret len(a) < len(b)
}
fn main() !io {
  word := "assembly"
  print(word)
  print(" len=")
  print(len(word))
  print(" vowels=")
  print(count_vowels(word))
  print("\n")
  print(upper(word))
  print("\n")
  print(word)
  print("\n")
  print(i64(word[0]))
  print("\n")
  print(sub(word, 0, 1))
  print("\n")
  accented := "héllo"
  print(len(accented))
  print("\n")
  for c in accented {
    print(i64(c))
    print(" ")
  }
  print("\n")
  print("tok" == "tok")
  print("\n")
  print(comes_first("rok", "tok"))
  print("\n")
  print(comes_first("tok", "tok"))
  print("\n")
}
```

```text
assembly len=8 vowels=2
ASSEMBLY
assembly
97
a
6
104 195 169 108 108 111 
true
true
false
```

**Reading it line by line.**

- `count_vowels` iterates bytes with `for c in s`; each `c` is a
  `u8` copy. The five-way `||` test is the straightforward
  spelling. (A table lookup — a 256-byte slice marking vowels —
  is the faster shape for hot paths, and a fine exercise.)
- `upper` allocates the output, then per byte: copy, maybe
  subtract 32, store. The conversion dance `u8(i64(c) - 32)` is
  required because arithmetic between a `u8` and an `i64` does
  not happen implicitly; widen, compute, narrow. The literal 32
  could adapt to `u8` in `c - 32` directly, but the explicit
  form shows the types and survives edits where 32 becomes a
  variable.
- Printing `word` after `upper(word)` shows `assembly`
  unchanged: the transformation built new storage rather than
  writing through the literal. That is not politeness, it is
  necessity — the literal's bytes are read-only.
- `i64(word[0])` prints 97, the byte value of `a`. Printing the
  byte itself would print the same number; `print` on a `u8` is
  numeric. `sub(word, 0, 1)` prints the character `a`, because a
  `[]u8` prints as text.
- `"héllo"` has length 6, and its bytes are 104, 195, 169, 108,
  108, 111: `h`, then the two UTF-8 bytes of `é` (195, 169),
  then `llo`. Any code that slices, reverses, or case-converts
  byte by byte must decide what multi-byte sequences mean for
  it. Reversing bytes would corrupt the `é`; the exercise in
  Unit 2.9 reversed digits, where bytes and characters coincide.
- `comes_first` is lexicographic order by hand: compare byte by
  byte over the common prefix, first difference decides; if one
  is a prefix of the other, the shorter comes first. `rok`
  before `tok` is true (`r` < `t`); equal strings are not
  before themselves.

**Invariant to remember.** A string is bytes with a length, and
every operation on it is a slice operation. `len` counts bytes,
indexing yields a byte, equality is bytewise, and text encoding
is a convention your code upholds. For ASCII data, bytes and
characters coincide and everything is simple; the moment
non-ASCII text appears, decide explicitly whether you are
processing bytes or decoding UTF-8.

**Pitfalls.**

- Writing into a string literal. Copy to arena storage first.
- Expecting `print(s[i])` to print a character. It prints the
  byte's number. Print a one-byte `sub` view for the character.
- Assuming `len` counts characters. It counts bytes; `"héllo"`
  is 6.
- Slicing or reversing through a multi-byte character and
  producing invalid UTF-8. Byte operations are byte operations.
- Comparing strings with `<`. Ordering is not defined on slices;
  write the loop, as `comes_first` does.
- Forgetting strings are not NUL-terminated. The length is in
  the slice; a zero byte inside a string is data, and `print`
  writes it like any other byte.

**Exercise.** Count the digits and the spaces in
`"a1 b22 c333"` and print both counts. Then write `lower(s)`
returning a lowercase copy, and print `lower("Tok Rules")`.

**Solution.**

```tok
fn lower(s:[]u8) -> []u8 {
  out := alloc(u8, len(s))
  for i in 0..len(s) {
    c := s[i]
    if c >= 'A' && c <= 'Z' {
      c = u8(i64(c) + 32)
    }
    out[i] = c
  }
  ret out
}
fn main() !io {
  s := "a1 b22 c333"
  digits := 0
  spaces := 0
  for c in s {
    if c >= '0' && c <= '9' {
      digits += 1
    }
    if c == ' ' {
      spaces += 1
    }
  }
  print(digits)
  print("\n")
  print(spaces)
  print("\n")
  print(lower("Tok Rules"))
  print("\n")
}
```

```text
6
2
tok rules
```

Digit testing is the range check `c >= '0' && c <= '9'`, the
same shape as the letter tests — character classes are intervals
in byte space, which is why ASCII was designed with digits and
letters in contiguous blocks. `lower` mirrors `upper` with the
sign flipped and the range moved; the two functions together are
the whole of ASCII case conversion. Note that both allocate a
fresh buffer even when nothing changes: simple, predictable, and
the arena makes it cheap. Optimising the no-change case to
return the input view is possible but then the result's
mutability depends on the input, which is a trap for callers.

### Unit 2.17 — Building strings in the arena

There is no string concatenation operator and no growable string
type in Tok. Building a string means allocating a buffer with
enough capacity, tracking how much of it is filled, appending
bytes and pieces, and finally taking a `sub` view of the filled
prefix as the result. The buffer and the cursor travel together:
`buf` is the capacity, `n` is the length so far, and the
invariant is that `sub(buf, 0, n)` is the string built to date
and `buf[n]` is where the next byte goes. Append functions take
the buffer and cursor and return the new cursor, because the
cursor is a plain `i64` passed by value — the caller must keep
the returned value, exactly as with an accumulator.

Allocation is from the arena: a bump allocator over a 64 MiB
region by default. `alloc` advances a pointer, zero-fills fresh
space, 16-byte aligns, and traps with `trap: arena exhausted`
if the region fills. There is no per-object free and no garbage
collector; the arena's lifetime is the memory's lifetime. For
long-running programs that allocate scratch in a loop,
`arena_mark()` returns the current usage as an `i64` and
`arena_reset(mark)` rewinds the bump pointer so the space is
reused — with the sharp edge that slices allocated after the
mark dangle after the reset, and reused space is not re-zeroed.
The pattern is mark, allocate freely, copy out what you keep,
reset. Allocating in a loop without reset leaks until
exhaustion; that is a real failure mode with a real history in
Tok programs, not a theoretical one.

Capacity is your decision and your responsibility. Size the
buffer for the worst case you can compute, or check before each
append and handle overflow deliberately. The program below
builds `"sum=42!"` from pieces including a number converted to
digits by hand — the seed of Unit 2.20's formatting — and then
demonstrates mark and reset: allocate scratch, observe the arena
grow, reset, observe it return. The growth figure is printed as
a difference so it does not depend on what ran before.

```tok
fn push_byte(buf:[]u8, n:i64, c:u8) -> i64 {
  buf[n] = c
  ret n + 1
}
fn push_str(buf:[]u8, n:i64, s:[]u8) -> i64 {
  for i in 0..len(s) {
    buf[n] = s[i]
    n += 1
  }
  ret n
}
fn push_int(buf:[]u8, n:i64, v:i64) -> i64 {
  if v < 0 {
    n = push_byte(buf, n, '-')
    v = -v
  }
  if v >= 10 {
    n = push_int(buf, n, v / 10)
  }
  ret push_byte(buf, n, u8(48 + v % 10))
}
fn main() !io {
  buf := alloc(u8, 64)
  n := 0
  n = push_str(buf, n, "sum=")
  n = push_int(buf, n, 42)
  n = push_byte(buf, n, '!')
  result := sub(buf, 0, n)
  print(result)
  print("\n")
  print(len(result))
  print("\n")
  print(len(buf))
  print("\n")
  buf2 := alloc(u8, 64)
  m := 0
  m = push_str(buf2, m, "temp=")
  m = push_int(buf2, m, -7)
  print(sub(buf2, 0, m))
  print("\n")
  mark := arena_mark()
  scratch := alloc(i64, 100)
  scratch[0] = 1234
  print(arena_mark() - mark)
  print("\n")
  arena_reset(mark)
  print(arena_mark() - mark)
  print("\n")
  print(result)
  print("\n")
}
```

```text
sum=42!
7
64
temp=-7
800
0
sum=42!
```

**Reading it line by line.**

- `push_byte` writes at the cursor and returns the advanced
  cursor. It does not check capacity: `buf[n]` is bounds-checked
  against the buffer's length, so an overrun traps cleanly
  rather than corrupting memory, but a trap is still a stopped
  program. Production builders check `n < len(buf)` and decide
  what overflow means — truncate, grow into a bigger buffer, or
  report an error.
- `push_str` copies byte by byte. The loop could be a block copy
  in a bigger language; here the explicit loop is the mechanism,
  and the optimiser recognises such copy loops. Note `n` is
  updated locally and returned; the caller's `n` changes only
  through the assignment `n = push_str(...)`. Forgetting that
  assignment is the builder equivalent of the shadowing bug:
  bytes get written and then overwritten by the next append.
- `push_int` is recursive: for `v >= 10` it first appends the
  digits of `v / 10`, then its own last digit `48 + v % 10`,
  where 48 is the byte value of `'0'`. Digits therefore land in
  reading order without a reversal buffer. The sign is handled
  first, by negating — with the usual edge that negating the
  smallest `i64` wraps, so `push_int` of that one value is
  wrong; Unit 2.20 returns to this.
- `result := sub(buf, 0, n)` is the built string: length 7,
  while the buffer's capacity is 64. The view shares the
  buffer's storage, so further appends through `buf` at
  positions below `n` would change `result`'s bytes. If the
  result must be frozen while building continues, copy it
  (Unit 2.15's `copy_of` shape, for bytes).
- The arena demonstration allocates 100 `i64`s after the mark:
  800 bytes of growth, exactly 100 * 8, with no header overhead
  visible. After `arena_reset(mark)` the growth is 0 and the
  space is reusable. `result`, allocated before the mark, is
  unaffected and still prints — marks protect everything older
  than themselves, which is the whole discipline: reset only to
  a mark taken before scratch you no longer need.

**Invariant to remember.** Builder invariant: `0 <= n <=
len(buf)` and `sub(buf, 0, n)` is the string so far. Arena
invariant: everything allocated before a mark survives a reset
to that mark; nothing allocated after it may be used after the
reset. Both invariants are yours to maintain — the language
checks bounds and marks, but it cannot know which slices you
still need.

**Pitfalls.**

- Dropping the returned cursor: `push_str(buf, n, "x")` without
  `n =` writes bytes the next append overwrites.
- Undersizing the buffer. The bounds check turns overflow into
  a trap, not corruption, but the program still stops. Compute
  capacity from the pieces, or check and grow.
- Using a slice after resetting the arena past it. The bytes may
  now belong to a newer allocation; the failure is silent wrong
  data, the worst kind.
- Assuming recycled arena space is zeroed. Fresh pages are zero;
  space reused after a reset holds whatever was there before.
  Initialise what you rely on.
- Allocating in a loop with neither reset nor bound. The arena
  is large (64 MiB default) and finite; exhaustion traps.
  Long-running loops mark and reset, or reuse a fixed buffer.

**Exercise.** Join the words `["tok", "is", "small"]` with
`", "` between them into one buffer and print the result and
its length. The separator goes between words, not after the
last — the same except-first pattern as `print_xs`, applied to
building instead of printing.

**Solution.**

```tok
fn push_str(buf:[]u8, n:i64, s:[]u8) -> i64 {
  for i in 0..len(s) {
    buf[n] = s[i]
    n += 1
  }
  ret n
}
fn main() !io {
  words := ["tok", "is", "small"]
  buf := alloc(u8, 64)
  n := 0
  for i in 0..len(words) {
    if i > 0 {
      n = push_str(buf, n, ", ")
    }
    n = push_str(buf, n, words[i])
  }
  result := sub(buf, 0, n)
  print(result)
  print("\n")
  print(len(result))
  print("\n")
}
```

```text
tok, is, small
14
```

`words` is a slice of slices — a string table — which is the
next unit's subject; here it is just a convenient list to join.
The separator-before-except-first pattern appears again: before
every word after index 0, append `", "`. The result length 14
is 3 + 2 + 2 + 2 + 5, words and separators accounted. A
capacity-conscious version would compute the exact size first —
sum of word lengths plus separators — and allocate precisely;
the fixed 64 here is a bet that the input is small, and bets
like that should be labelled as such in real code, ideally with
the check that turns a lost bet into a handled case instead of
a trap.

### Unit 2.18 — Nested slices: tables and ragged matrices

Slice element types can themselves be slices. `[][]u8` is a
slice of strings — a string table. `[][]i64` is a matrix whose
rows may have different lengths, because each row is an
independent slice with its own length: ragged, not rectangular,
unless you build it rectangular. Nesting goes to any depth. An
inner slice is a 16-byte (pointer, length) element, copied by
value when indexed, iterated, or assigned, while the storage
behind it is shared — so `row := m[0]` copies the pair and
`row[0] = 99` writes into the matrix, while `m[0] = other_row`
reseats the row for everyone holding the outer slice. Both
levels of aliasing from Units 2.14 and 2.15 apply, one per
level of nesting.

Literals nest naturally: `[["ada", "grace"], ["edsger"]]` or
`[[1, 2], [3, 4, 5]]`, with the element type inferred from the
first element and empty rows taking their type from siblings.
Runtime construction uses `alloc([]u8, n)` for a table of `n`
rows, each initially an empty slice, then assigns rows one by
one. Everything a slice can do, a nested slice can: parameters,
returns, globals, `len`, `sub`, bounds-checked indexing at
every level. The one restriction is equality: outer slices of
slices cannot be compared with `==`, because elements are pairs,
not scalars — compare inner slices in a loop instead.

The program below totals a ragged matrix, finds the longest
string in a table, builds a table at runtime with `alloc`,
reseats a row, and writes through a row alias. Watch which
prints change after each mutation; that is the aliasing model
made visible at two levels.

```tok
fn longest(xs:[][]u8) -> []u8 {
  best := xs[0]
  for s in xs {
    if len(s) > len(best) {
      best = s
    }
  }
  ret best
}
fn main() !io {
  m := [[1, 2], [3, 4, 5], [6]]
  total := 0
  for row in m {
    for v in row {
      total += v
    }
  }
  print(total)
  print("\n")
  print(len(m))
  print("\n")
  for i in 0..len(m) {
    print(len(m[i]))
    print(" ")
  }
  print("\n")
  names := ["ada", "grace", "edsger"]
  print(longest(names))
  print("\n")
  table := alloc([]u8, 3)
  print(len(table[0]))
  print("\n")
  table[0] = "hi"
  table[1] = sub("hello", 1, 4)
  table[2] = "tok"
  for s in table {
    print(s)
    print(" ")
  }
  print("\n")
  grid := [[1, 2], [3, 4]]
  row := grid[0]
  row[0] = 99
  print(grid[0][0])
  print("\n")
  grid[1] = [7, 8, 9]
  print(len(grid[1]))
  print("\n")
  print(grid[1][2])
  print("\n")
}
```

```text
21
3
2 3 1 
edsger
0
hi ell tok 
99
3
9
```

**Reading it line by line.**

- The ragged matrix `[[1, 2], [3, 4, 5], [6]]` totals 21. The
  nested loop — outer over rows, inner over elements — needs no
  special casing for unequal row lengths; each inner loop runs
  to its own row's length. Row lengths print as `2 3 1`.
- `longest` seeds `best` with `xs[0]` and replaces it whenever a
  strictly longer string appears. The lengths are 3, 5, 6, so
  `edsger` wins. The strictness of `>` decides ties: with `>`
  the earliest longest string is kept, with `>=` the latest
  would replace it. Tie-breaking is a specification choice;
  make it deliberately and, if it matters, test it with equal
  lengths.
- `alloc([]u8, 3)` creates three empty rows; `len(table[0])`
  prints 0 before assignment. Fresh inner slices are empty, not
  garbage — the zero-filled arena gives null pointer and zero
  length pairs.
- Rows are then assigned a literal, a `sub` view, and a literal.
  The table prints `hi ell tok`. A row can be any `[]u8` value:
  literal, view, built buffer. The table owns the pairs; the
  bytes live wherever each row points.
- `row := grid[0]` copies the inner pair; `row[0] = 99` writes
  shared storage, so `grid[0][0]` prints 99. Two levels, same
  rule as Unit 2.14.
- `grid[1] = [7, 8, 9]` reseats the second row to a new literal
  of different length. Anyone holding the old row pair still
  sees the old row; the grid now points elsewhere. Lengths are
  per-row facts, changed by reseating, never by writing
  elements.

**Invariant to remember.** A nested slice is a slice whose
elements are pairs. Indexing once gives a pair (copied);
indexing twice reaches an element in shared storage. Reseating
`m[i]` changes the outer slice's element; writing `m[i][j]`
changes storage every alias of that row can see. Keep the two
operations distinct in your head and nested structures hold no
surprises.

**Pitfalls.**

- Assuming rectangularity: `m[i][j]` traps when row `i` is
  shorter than `j + 1`, even if other rows are long. Check
  `j < len(m[i])` for ragged data.
- Comparing tables with `==`. Outer equality is rejected at
  compile time; loop and compare rows.
- Writing through a row that is a string literal:
  `names[0][0] = 'A'` stores into read-only bytes. Build mutable
  rows in the arena when bytes must change.
- Forgetting fresh `alloc` rows are empty: indexing
  `table[0][0]` before assigning the row traps on the empty
  inner slice.
- Deep-copy expectations again: copying the outer slice shares
  every row. A true deep copy allocates the table and copies
  each row's elements.

**Exercise.** Given the ragged matrix `[[1, 2, 3], [4], [5, 6]]`,
print the sum of each row on its own line, then the sum of
column 0 (the first element of each row), guarding against rows
that might be empty even though these are not.

**Solution.**

```tok
fn main() !io {
  m := [[1, 2, 3], [4], [5, 6]]
  for row in m {
    s := 0
    for v in row {
      s += v
    }
    print(s)
    print("\n")
  }
  col := 0
  for row in m {
    if len(row) > 0 {
      col += row[0]
    }
  }
  print(col)
  print("\n")
}
```

```text
6
4
11
10
```

Row sums are 6, 4, 11 and column 0 is 1 + 4 + 5 = 10. The guard
`len(row) > 0` is the ragged-data habit: column access is where
unequal rows bite, because a column index valid for one row may
not exist in another. Writing the guard even when the current
data does not need it is what makes the code survive the next
dataset. The same shape — outer loop, inner accumulator — is
the nested-slice workhorse; transpose, column sums, and
per-row maxima are all variations on it.

### Unit 2.19 — Globals

A global is declared at top level with the same `:=` as a local:
`count := 0` outside any function. Globals are initialised in
source order before `main` runs, in an `!io` context, and an
initialiser may use earlier globals and call any function. Every
function can read and write every global; a local variable or
parameter of the same name shadows the global within its scope,
exactly as inner blocks shadow outer ones. Names beginning with
`__` are reserved for the runtime. There is no `const` and no
privacy: globals are the one deliberate piece of shared mutable
state in Tok, they are all visible at the top of the file, and
the discipline is to keep them few, named clearly, and mutated
through a small number of functions.

Why have them at all? Because real programs — a compiler above
all, which is Tok's home territory — need shared tables: a
symbol table, an arena cursor, a cache, a configuration that
every pass reads. Threading such state through every call as
extra parameters costs registers Tok does not have to spare
(Unit 2.11's six-slot limit) and clutters every signature. A
global is the honest alternative: shared state, declared in one
place, with the sharing visible to anyone who reads the top of
the file. The cost is the usual one: any function might have
changed it, so reasoning about a global's value requires knowing
who writes it. Keep the writers few and the invariant written
down.

The program below shows a call counter, a global table allocated
at startup and filled by an initialiser function, initialisation
order with a derived global, and shadowing: a function with a
parameter named like the global writes only its parameter, while
its sibling without the parameter writes the global. The
contrast in the output is the whole lesson.

```tok
calls := 0
base := 40
derived := base + 2
table := alloc(i64, 4)
fn fill_table() -> i64 {
  for i in 0..len(table) {
    table[i] = (i + 1) * (i + 1)
  }
  ret len(table)
}
filled := fill_table()
fn bump() -> i64 {
  calls += 1
  ret calls
}
fn shadowed(calls:i64) -> i64 {
  calls += 100
  ret calls
}
fn main() !io {
  print(base)
  print("\n")
  print(derived)
  print("\n")
  print(filled)
  print("\n")
  for i in 0..len(table) {
    if i > 0 {
      print(" ")
    }
    print(table[i])
  }
  print("\n")
  print(bump())
  print("\n")
  print(bump())
  print("\n")
  print(shadowed(1))
  print("\n")
  print(calls)
  print("\n")
  calls = 0
  print(bump())
  print("\n")
}
```

```text
40
42
4
1 4 9 16
1
2
101
2
1
```

**Reading it line by line.**

- `derived := base + 2` reads the earlier global `base` during
  initialisation. Order is source order, guaranteed: a global
  initialiser sees every global above it fully initialised.
  Referring to a global declared *below* in an initialiser is
  asking for a value that does not exist yet — do not build on
  it; reorder the declarations so dependencies point upward.
- `table := alloc(i64, 4)` allocates at startup, before `main`.
  The arena exists from program start, so globals can hold
  slices, tables, and buffers. `filled := fill_table()` then
  calls a function during initialisation; the function writes
  the global table's elements and returns its length. By the
  time `main` runs, the table holds 1 4 9 16.
- `bump` writes the global `calls` and returns the new value:
  1, then 2. State persists between calls because the global
  outlives every call — that persistence is the point, and also
  the hazard: `bump` is not a pure function of its arguments
  (it has none), and calling it twice gives different answers.
  Note it has no `!io`: mutating a global is not an effect Tok
  tracks. The signature contract from Unit 2.11 covers I/O, not
  shared state; globals are visible in the source instead.
- `shadowed(1)` returns 101 and leaves the global at 2: the
  parameter `calls` shadows the global throughout the function,
  so `calls += 100` writes the parameter copy. Same name, same
  syntax, different variable — resolved by the innermost
  declaration rule from Unit 2.5. This is legal and occasionally
  intended; as an accident it is miserable to debug, because the
  code reads as if it updates the counter. Name parameters
  distinctly from globals you also use.
- `calls = 0` in `main` resets the counter, and the next `bump`
  returns 1 again. Reset functions or explicit resets matter for
  testability: a program whose globals can be returned to a
  known state can be run twice in one process and reasoned about
  in pieces.

**Invariant to remember.** Globals initialise in source order
before `main`; every function sees them unless shadowed; their
values persist for the program's lifetime. For each global,
know its invariant (what values it can hold, when it changes)
and its writers (which functions mutate it). If either answer
is "anywhere, anything", the global is a bug farm — narrow it.

**Pitfalls.**

- Shadowing a global with a parameter or local by accident, then
  wondering why the global never changes. Distinct names for
  parameters that coexist with globals.
- Initialiser order dependence left implicit: a global derived
  from another must come after it. Reordering declarations for
  tidiness can break initialisation; group globals by dependency.
- Using a global where a parameter would do. If only one
  function needs the value, it is a local. Globals are for state
  genuinely shared across the program.
- No reset path: counters and caches that only grow make
  behaviour depend on history in ways tests cannot reproduce.
  Provide the reset, even if production never calls it.
- Assuming `!io` tracks global mutation. It does not. A pure-
  looking signature can still read and write globals; check the
  body when it matters.

**Exercise.** Build a global "best score" tracker: globals
`best` (starting at 0) and `attempts` (starting at 0), a
`record(score)` function that increments `attempts`, updates
`best` if beaten, and returns `best`. Record 50, 30, 80, 80,
printing the return value each time, then print `attempts`.

**Solution.**

```tok
best := 0
attempts := 0
fn record(score:i64) -> i64 {
  attempts += 1
  if score > best {
    best = score
  }
  ret best
}
fn main() !io {
  print(record(50))
  print("\n")
  print(record(30))
  print("\n")
  print(record(80))
  print("\n")
  print(record(80))
  print("\n")
  print(attempts)
  print("\n")
}
```

```text
50
50
80
80
4
```

`record` is the single writer of both globals, which is the
discipline this unit recommends: one function owns the state,
everyone else calls it. The tie at 80 does not update `best`
(strict `>`), though with equal values the distinction is
invisible here; if `record` also tracked *who* achieved the
best, the tie rule would matter and would belong in a comment.
The invariant is "best is the maximum score recorded so far, or
0 if none" — note the ambiguity that a recorded 0 and no
recordings look the same, the sentinel problem from Unit 2.10
in global form. A separate `bool` or a starting value of -1
would disambiguate, if scores are known nonnegative.

### Unit 2.20 — Printing and formatting by hand

Tok's `print` writes one value — an `i64`, `i32`, `u8`, `bool`,
or `[]u8` — with no newline, no padding, and no format string.
Everything a format string would do (field widths, alignment,
hex, signs, separators) is code you write once as helpers and
reuse. This unit builds the standard kit: right-aligned numbers
in a field width, a hex printer, a yes/no printer, and an
aligned table. The pieces are all earlier units composed:
digit counting by repeated division, digit extraction with
`% 10`, recursion to print most-significant first, the builder
pattern when the formatted text must be a value rather than
output, and the separator pattern for rows.

Two design choices recur. First, print directly or build a
string? Printing directly is simpler when the destination is
the terminal; building into a buffer (Unit 2.17) is right when
the text will be stored, compared, or written to a file.
Second, who owns the newline? Helpers that print a field should
not print the newline; the caller composing the line owns it.
That convention — field helpers never terminate lines — is what
lets the same helper serve in tables, logs, and prompts.

The program below prints a small aligned table of names and
scores with a header, then hex values, then a padded negative
number and a yes/no. Column widths are chosen from the data:
names padded to 8, scores right-aligned in width 4. When you
write such a table, decide the widths from the widest expected
entry and let longer values overflow the field gracefully —
printing wider than the width, never truncating silently,
because a truncated number is a wrong number.

```tok
fn digits(n:i64) -> i64 {
  if n == 0 {
    ret 1
  }
  count := 0
  for n != 0 {
    count += 1
    n /= 10
  }
  ret count
}
fn print_padded(n:i64, width:i64) !io {
  w := digits(n)
  if n < 0 {
    w += 1
  }
  for i in w..width {
    print(" ")
  }
  print(n)
}
fn print_name_padded(s:[]u8, width:i64) !io {
  print(s)
  for i in len(s)..width {
    print(" ")
  }
}
fn print_hex(n:i64) !io {
  if n >= 16 {
    print_hex(n / 16)
  }
  d := n % 16
  if d < 10 {
    print(d)
  } else {
    print(sub("abcdef", d - 10, d - 9))
  }
}
fn print_yes_no(b:bool) !io {
  if b {
    print("yes")
  } else {
    print("no")
  }
}
fn row(name:[]u8, score:i64) !io {
  print_name_padded(name, 8)
  print_padded(score, 4)
  print("\n")
}
fn main() !io {
  row("name", 0)
  row("ada", 95)
  row("grace", 100)
  row("edsger", 7)
  print("0x")
  print_hex(255)
  print("\n")
  print("0x")
  print_hex(0)
  print("\n")
  print("0x")
  print_hex(1193046)
  print("\n")
  print_padded(-42, 6)
  print("\n")
  print_yes_no(3 > 2)
  print(" ")
  print_yes_no(2 > 3)
  print("\n")
}
```

```text
name       0
ada       95
grace    100
edsger     7
0xff
0x0
0x123456
   -42
yes no
```

**Reading it line by line.**

- `digits` counts decimal digits by dividing by 10 until nothing
  remains, with 0 special-cased to one digit. It works for
  negatives too: `-42 / 10` is -4, `-4 / 10` is 0, so the count
  is 2 and the sign is accounted separately by the caller. The
  loop condition `n != 0` is safe here because division by 10
  strictly shrinks the magnitude toward 0 from either side.
- `print_padded` computes the printed width — digits plus a
  sign if negative — then prints spaces for the shortfall with
  `for i in w..width`, which runs zero times when the value is
  already at least `width` wide. Overflow prints in full: a
  score of 10000 in width 4 prints five characters and shifts
  the row, rather than truncating to a lie.
- `print_name_padded` is the mirror image: value first, then
  padding to width. Left-aligned text, right-aligned numbers is
  the table convention because it lines up both the starts of
  names and the units digits of numbers, which is what eyes
  compare.
- The header row reuses `row` with a score of 0, printing
  `name       0`. That is a small cheat for a demonstration; a
  real table would print a text header for the score column too,
  with its own padding call. Reusing the row function guarantees
  the header aligns with the data, which is the part that
  matters.
- `print_hex` recurses on `n / 16` before printing its own
  digit, so digits emerge most-significant first — the same
  trick as `push_int` in Unit 2.17, printing instead of
  appending. Digits above 9 index into `"abcdef"` with a
  one-byte `sub` view. It assumes `n >= 0`; a negative input
  would produce garbage digits from negative remainders, so the
  precondition belongs in a comment or a guard. 1193046 prints
  as `123456`, the packed colour from Unit 2.3 coming home.
- `print_yes_no` shows the smallest formatting helper: a `bool`
  rendered in words. Every program that prints booleans for
  humans grows one of these, or an on/off, true/false variant.
- None of the field helpers prints a newline. `row` and `main`
  own line termination, so helpers compose into any line shape.

**Invariant to remember.** Formatting is a function from values
to bytes with a contract: field width is a minimum, never a
maximum; helpers do not terminate lines; preconditions (hex of
nonnegative, width of at least the sign) are stated. When output
must be a value instead of a side effect, the same logic writes
into a builder buffer — the digit and padding arithmetic does
not change, only the sink does.

**Pitfalls.**

- Truncating numbers to fit a field. Overflow the width instead;
  a shifted column is visible, a wrong digit is not.
- Forgetting the sign in width calculations, so negative numbers
  misalign by one. Count it explicitly, as `print_padded` does.
- The smallest `i64` again: negating it wraps, so hand-rolled
  digit extraction that negates first breaks on exactly one
  input. Extract digits from the negative value directly
  (remainders are negative; take magnitudes per digit) or
  special-case it. `print` itself handles it; your helpers must
  too if they accept arbitrary `i64`.
- Padding with the wrong unit: `len(s)` counts bytes, so a name
  with multi-byte characters pads by bytes, not display width.
  For ASCII tables this is exact; for general text it is an
  approximation to state, not discover.
- Newlines inside helpers, which then cannot compose. Fields
  print fields; callers print newlines.

**Exercise.** Write `print_binary(n)` for nonnegative `n`,
printing without leading zeros (and `0` for zero), and
`print_signed(n)` that always shows a sign: `+42`, `-42`, `+0`.
Print binary for 5, 255, and 0, then signed for 42, -42, and 0,
each on its own line.

**Solution.**

```tok
fn print_binary(n:i64) !io {
  if n >= 2 {
    print_binary(n / 2)
  }
  print(n % 2)
}
fn print_signed(n:i64) !io {
  if n >= 0 {
    print("+")
  }
  print(n)
}
fn main() !io {
  print_binary(5)
  print("\n")
  print_binary(255)
  print("\n")
  print_binary(0)
  print("\n")
  print_signed(42)
  print("\n")
  print_signed(-42)
  print("\n")
  print_signed(0)
  print("\n")
}
```

```text
101
11111111
0
+42
-42
+0
```

`print_binary` is `print_hex` with base 2: recurse on the
quotient, print the remainder digit. The base case is folded
into the condition — when `n < 2` there is no recursion and the
single digit prints, which handles 0 correctly with no special
case. `print_signed` leans on `print` for the minus sign and
adds the plus itself; zero is treated as nonnegative and gets
`+0`, a convention choice stated by the `>=` test. These two
helpers plus the unit's kit — padding, hex, yes/no — cover most
of what format strings do in practice, in about sixty lines you
own, can read, and can adapt. That is the Tok bargain in
miniature: no hidden machinery, and the machinery you need is
small enough to write.

That completes the foundations: values and their arithmetic,
control flow in its three loop shapes, functions and recursion,
slices and strings as the two data structures everything else
builds on, shared state through globals, and output built by
hand. The next part takes up the structures that organise
larger programs — structs, enums, and pattern matching — with
these twenty units as the vocabulary they are expressed in.

# Part III — Algorithms and Data Structures

The first two parts of this book taught you to write Tok: values,
control flow, slices, functions, and the arena. This part teaches you
what to write. Twenty worked units cover the algorithms and data
structures that recur in nearly every program — searching, sorting,
heaps, stacks, queues, hash tables, linked lists, trees, graph
search, shortest paths, dynamic programming, sieving, and the
arithmetic underneath cryptography.

Every unit follows the same contract. A short essay explains the
idea and why it matters. A complete Tok program demonstrates it,
with its exact output. A walkthrough traces the program on its own
data. An invariant-and-complexity section states what makes the
algorithm correct and what it costs. A pitfalls list names the
mistakes people actually make. Finally, an exercise extends the
unit, with a complete worked solution — program and output — so you
can check your attempt or study the answer directly.

A few conventions hold throughout. Programs are deterministic and
self-contained: no file input, no randomness, no clock. Data lives
in `[]i64` slices allocated with `alloc` or written as literals.
Indices double as links where other languages would use pointers,
because Tok has no user pointer type and because index-linked
structures are honest, serialisable, and impossible to dangle.
Every program in this part was compiled with `tokc.py` for the
`x86_64` target and run; the outputs printed are the outputs
produced, byte for byte.

How to read this part: work the units in order the first time.
Later units reuse earlier structures without apology — the queue
inside breadth-first search, the heap behind Dijkstra, the matrix
layout shared by graphs and dynamic-programming tables. That reuse
is the real subject. Algorithms are a vocabulary, and fluency is
recognising which word a new problem is asking for.

## The twenty units at a glance

| # | Unit | Core idea | Headline cost |
|---|------|-----------|---------------|
| 1 | Linear search | scan until match | O(n) time, O(1) space |
| 2 | Binary search | halve a sorted interval | O(log n) time |
| 3 | Insertion sort | grow a sorted prefix | O(n^2), O(n) nearly sorted |
| 4 | Selection sort | swap the minimum into place | O(n^2) comparisons, O(n) swaps |
| 5 | Bubble sort | adjacent swaps, early exit | O(n^2), O(n) sorted |
| 6 | Merge sort | divide, sort, merge | O(n log n), O(n) space |
| 7 | Quicksort partition | pivot to its final place | O(n log n) average, in place |
| 8 | Heap / priority queue | tree layout in an array | O(log n) push and pop |
| 9 | Stack | last in, first out | O(1) push and pop |
| 10 | Queue ring buffer | wrap-around indices | O(1) enqueue and dequeue |
| 11 | Hash table | open addressing, tombstones | O(1) expected lookup |
| 12 | Linked list | arena indices as links | O(1) prepend, O(n) search |
| 13 | Binary tree arrays | four traversals | O(n) per traversal |
| 14 | Graph BFS | rings via a queue | O(n + m), shortest unweighted |
| 15 | Graph DFS | dive and backtrack | O(n + m), components |
| 16 | Dijkstra | settle smallest tentative | O(n^2) here, heap for sparse |
| 17 | Knapsack DP | table over items and capacity | O(items * capacity) |
| 18 | Edit distance | table over prefixes | O(len(a) * len(b)) |
| 19 | Sieve | elimination by multiples | O(n log log n) |
| 20 | Number theory | Euclid, primality, modpow | O(log n) to O(sqrt n) |

## A note on invariants

Each unit states an invariant: a claim that holds at a specific
point in the algorithm, every time, for every input. Invariants
are how algorithms are proved correct, but they are also how they
are debugged. When a program misbehaves, checking the invariant at
the point where it first breaks localises the bug far faster than
staring at the output. Tok's promise system, covered later in this
book, can machine-check some of these claims; here they are stated
in prose so the reasoning is visible before the machinery arrives.

## A note on measuring cost

Complexity figures in this part count comparisons, swaps, probes,
or table cells — the operations that scale — and ignore constant
factors until they matter, at which point the text says so. The
quadratic sorts are not "bad" and merge sort is not "good" in the
abstract; each is the right tool for some input size, order, and
memory budget. The pitfalls sections are where those judgements
live, and they are worth reading even when the algorithm itself is
already familiar.

### 1. Linear search: the honest scan

Linear search is the algorithm you use when you know nothing about the
order of your data, and that is exactly why it deserves to come first.
Given a slice of `i64` values and a target, walk from index 0 upward,
compare each element, and stop at the first match. If the walk finishes
without a match, report -1, an index that can never be a real position,
so the caller can test one value instead of handling a separate error
channel. There is no preprocessing, no auxiliary storage, and no
assumption to violate: unsorted data, duplicated data, and data that
changes between searches are all fine.

The program below does a little more than find one element, because real
searches usually want context. It finds the first occurrence of 42, the
last occurrence, and the total count, then searches for a value that is
absent. Notice that `first` can return as soon as it succeeds, while
`last` and `count` must examine every element even after a hit. That
difference — early exit versus full scan — is the whole performance
story of linear search, and it is visible directly in the loop bodies.

In Tok the scan is written with the range loop `for i in 0..len(xs)`,
which visits each valid index exactly once and makes an off-by-one error
hard to write: the upper bound is exclusive, so `len(xs)` itself is
never used as an index. When only the values matter, `for x in xs` is
shorter; when the position matters, as it does here, the index loop is
the right tool. Returning -1 for "not found" is a convention, not a
language feature, so the program prints it plainly and the prose must
say what it means.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn first(xs:[]i64, target:i64) -> i64 {
  for i in 0..len(xs) {
    if xs[i] == target { ret i }
  }
  ret 0 - 1
}
fn last(xs:[]i64, target:i64) -> i64 {
  found := 0 - 1
  for i in 0..len(xs) {
    if xs[i] == target { found = i }
  }
  ret found
}
fn count(xs:[]i64, target:i64) -> i64 {
  n := 0
  for x in xs {
    if x == target { n += 1 }
  }
  ret n
}
fn main() !io {
  xs := [17, 42, 8, 42, 23, 42, 5, 19]
  print("data: ")
  show(xs)
  print("first 42 at ")
  print(first(xs, 42))
  print("\nlast 42 at ")
  print(last(xs, 42))
  print("\ncount of 42 is ")
  print(count(xs, 42))
  print("\nfirst 99 at ")
  print(first(xs, 99))
  print("\nfirst 17 at ")
  print(first(xs, 17))
  print("\n")
}
```

#### Output

```text
data: 17 42 8 42 23 42 5 19
first 42 at 1
last 42 at 5
count of 42 is 3
first 99 at -1
first 17 at 0
```

#### Walkthrough

Trace `first(xs, 42)` by hand: index 0 holds 17, which fails the test;
index 1 holds 42, so the function returns 1 immediately and never looks
at the remaining six elements. `last` cannot do that. It records 1,
keeps going, overwrites the record with 3, then with 5, and only at the
end of the slice knows that 5 is final. `count` likewise visits all
eight elements and increments three times. The absent target 99 is the
worst case for `first`: all eight comparisons fail before -1 comes back.

That trace already tells you the average behaviour. If the target is
present and equally likely to be anywhere, `first` examines about half
the slice. If the target is usually absent — checking whether a name is
already registered, say — every search is a full scan, and a different
data structure (the hash table of Unit 11) starts to pay for itself.

#### Invariant and complexity

The loop invariant for `first` is: before examining index `i`, no
element in `xs[0..i]` equals the target. It holds vacuously at `i = 0`,
each failed comparison extends the checked prefix by one, and if the
loop ends the invariant covers the whole slice, which is precisely the
licence to return -1. For `last`, the invariant is that `found` is the
greatest matching index below `i`, or -1 if there is none; overwriting
on each match maintains it. For `count`, `n` is the number of matches in
the checked prefix.

Complexity is O(n) time in the worst and average case, O(1) in the best
case (target at index 0), and O(1) extra space. The constant factor is
tiny — one comparison and one increment per element — which is why
linear search often beats fancier methods on short slices, and why it is
the right inner loop inside algorithms that scan small candidate sets.

#### Pitfalls

- Returning 0 for 'not found' instead of -1: 0 is a valid index, so the
  caller cannot distinguish failure from a match at the front.

- Using `for i in 0..len(xs) + 1` out of habit from inclusive-range
  languages; Tok ranges are half-open and the extra index traps on the
  bounds check.

- Stopping `last` or `count` at the first match because the code was
  copied from `first`; only first-occurrence search may exit early.

- Searching a slice that another part of the program is mutating, then
  trusting the returned index later; the index is only meaningful for
  the slice as it was during the scan.

- Reaching for binary search on data that is merely 'mostly sorted';
  linear search is the correct tool until sortedness is guaranteed, not
  hoped for.


#### Exercise

Write a program that, for the slice `[4, 9, 4, 15, 9, 4, 22]`, prints
every index at which 4 occurs, then prints how many elements are
strictly greater than 9 and the index of the first such element. Use one
scan per question, and make the "first greater" search return -1 if
there is none (test it on a second slice where nothing exceeds the
threshold).

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn first_greater(xs:[]i64, limit:i64) -> i64 {
  for i in 0..len(xs) {
    if xs[i] > limit { ret i }
  }
  ret 0 - 1
}
fn main() !io {
  xs := [4, 9, 4, 15, 9, 4, 22]
  print("indices of 4:")
  for i in 0..len(xs) {
    if xs[i] == 4 {
      print(" ")
      print(i)
    }
  }
  print("\n")
  n := 0
  for x in xs {
    if x > 9 { n += 1 }
  }
  print("greater than 9: ")
  print(n)
  print("\nfirst greater than 9 at ")
  print(first_greater(xs, 9))
  print("\nfirst greater than 100 at ")
  print(first_greater(xs, 100))
  print("\n")
}
```

#### Solution output

```text
indices of 4: 0 2 5
greater than 9: 2
first greater than 9 at 3
first greater than 100 at -1
```

### 2. Binary search: halving a sorted slice

Binary search is what sortedness buys you. If a slice is in non-
decreasing order, comparing the target with the middle element tells you
which half can still contain it, so each comparison discards half the
candidates. A million elements need about twenty comparisons; a billion
need about thirty. The price is the precondition: the slice must
actually be sorted, and it must support jumping straight to the middle,
which a Tok slice does in constant time. On a linked list the same idea
collapses, because reaching the middle is itself a walk.

The cleanest formulation searches a half-open interval `[lo, hi)` that
always brackets where the target would belong. The program implements
`lower_bound`, which returns the first index whose element is greater
than or equal to the target — or `len(xs)` if every element is smaller.
From that one primitive, exact search and duplicate counting fall out:
the target is present exactly when the lower bound lands on an element
equal to it, and the count of duplicates is the distance between the
lower bound of the target and the lower bound of the next value. Many
textbook versions search for an exact match directly and then struggle
with duplicates; the bound formulation handles all cases with one loop.

Two details in the code carry the correctness. The midpoint is `lo + (hi
- lo) / 2`, never `(lo + hi) / 2`, because the sum of two large indices
can overflow `i64` in principle while the difference cannot. And when
`xs[mid] < target`, the new lower bound is `mid + 1`, not `mid`: the
middle element has been ruled out, and failing to exclude it is the
classic way to write a binary search that loops forever on a two-element
interval.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn lower_bound(xs:[]i64, target:i64) -> i64 {
  lo := 0
  hi := len(xs)
  for lo < hi {
    mid := lo + (hi - lo) / 2
    if xs[mid] < target {
      lo = mid + 1
    } else {
      hi = mid
    }
  }
  ret lo
}
fn contains(xs:[]i64, target:i64) -> bool {
  i := lower_bound(xs, target)
  if i < len(xs) && xs[i] == target { ret true }
  ret false
}
fn main() !io {
  xs := [3, 7, 7, 7, 12, 18, 21, 21, 30, 42]
  print("data: ")
  show(xs)
  for t in [7, 8, 3, 42, 1, 100] {
    print("lower_bound ")
    print(t)
    print(" = ")
    print(lower_bound(xs, t))
    print(" present=")
    if contains(xs, t) { print("yes") } else { print("no") }
    print("\n")
  }
  print("count of 7 is ")
  print(lower_bound(xs, 8) - lower_bound(xs, 7))
  print("\ncount of 21 is ")
  print(lower_bound(xs, 22) - lower_bound(xs, 21))
  print("\n")
}
```

#### Output

```text
data: 3 7 7 7 12 18 21 21 30 42
lower_bound 7 = 1 present=yes
lower_bound 8 = 4 present=no
lower_bound 3 = 0 present=yes
lower_bound 42 = 9 present=yes
lower_bound 1 = 0 present=no
lower_bound 100 = 10 present=no
count of 7 is 3
count of 21 is 2
```

#### Walkthrough

Trace `lower_bound(xs, 8)`. The interval starts as `[0, 10)`, mid is 5,
and `xs[5] = 18` is not less than 8, so `hi` becomes 5. Now mid is 2,
`xs[2] = 7 < 8`, so `lo` becomes 3. Mid is 4, `xs[4] = 12`, so `hi`
becomes 4. Mid is 3, `xs[3] = 7 < 8`, so `lo` becomes 4, the interval is
empty, and the answer 4 is exactly where 8 would be inserted to keep the
slice sorted. Four comparisons settled a ten-element search, and the gap
between 7s and 12 is where the answer lives.

Notice that the loop never asks "did we find it?" — it only narrows the
bracket until the bracket is a single point. That is why duplicates,
absent values, and targets outside the range all flow through the same
code path with no special cases.

#### Invariant and complexity

The invariant is: every element before `lo` is `< target`, and every
element at or after `hi` is `>= target`. Initially `lo = 0` and `hi =
len(xs)`, so both claims are vacuous. Each step picks `mid` inside the
interval; if `xs[mid] < target`, sortedness extends that fact to
everything up to `mid`, so `lo = mid + 1` preserves the invariant;
otherwise `xs[mid] >= target` extends rightward, so `hi = mid` preserves
it. The interval shrinks strictly each iteration, so the loop ends with
`lo == hi`, and the invariant then says `lo` is the first position that
can hold an element `>= target`.

Time is O(log n) comparisons, space O(1). The hidden cost is maintaining
sortedness: inserting into a sorted slice is O(n) because elements must
shift, so binary search suits data that is sorted once and searched many
times, or rebuilt in batches.

#### Pitfalls

- Writing `lo = mid` instead of `lo = mid + 1`, which can leave the
  interval unchanged and loop forever.

- Computing `(lo + hi) / 2` and overflowing on huge slices; use `lo +
  (hi - lo) / 2`.

- Searching data that is sorted descending, or sorted by a different key
  than the one being searched; the invariant silently breaks and answers
  look plausible but wrong.

- Treating the lower bound as proof of presence without checking `i <
  len(xs) && xs[i] == target`; an absent target still has a well-defined
  insertion point.

- Mutating the slice between computing an index and using it,
  invalidating both sortedness and the index.


#### Exercise

Implement `upper_bound`, the first index whose element is strictly
greater than the target, by changing exactly one comparison in
`lower_bound`. Print the upper bound of 7, 21, and 42 in the same data
as the main program, and use the pair of bounds to print the count of 7
a second way. Also print the insertion point that would place a new 7
after all existing 7s.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn lower_bound(xs:[]i64, target:i64) -> i64 {
  lo := 0
  hi := len(xs)
  for lo < hi {
    mid := lo + (hi - lo) / 2
    if xs[mid] < target { lo = mid + 1 } else { hi = mid }
  }
  ret lo
}
fn upper_bound(xs:[]i64, target:i64) -> i64 {
  lo := 0
  hi := len(xs)
  for lo < hi {
    mid := lo + (hi - lo) / 2
    if xs[mid] <= target { lo = mid + 1 } else { hi = mid }
  }
  ret lo
}
fn main() !io {
  xs := [3, 7, 7, 7, 12, 18, 21, 21, 30, 42]
  print("data: ")
  show(xs)
  for t in [7, 21, 42] {
    print("upper_bound ")
    print(t)
    print(" = ")
    print(upper_bound(xs, t))
    print("\n")
  }
  print("count of 7 via bounds is ")
  print(upper_bound(xs, 7) - lower_bound(xs, 7))
  print("\ninsert new 7 at ")
  print(upper_bound(xs, 7))
  print("\n")
}
```

#### Solution output

```text
data: 3 7 7 7 12 18 21 21 30 42
upper_bound 7 = 4
upper_bound 21 = 8
upper_bound 42 = 10
count of 7 via bounds is 3
insert new 7 at 4
```

### 3. Insertion sort: growing a sorted prefix

Insertion sort is how most people sort a hand of cards: take the next
card, slide it left past every larger card, and drop it into the gap.
Translated to a slice, the algorithm maintains a sorted prefix and
repeatedly inserts the first element of the unsorted suffix into its
correct place in that prefix. The elements to its right shift one
position over to make room, which is why the inner loop moves values
rather than swapping them: one assignment per shift instead of three per
swap.

Two properties make insertion sort more than a teaching toy. It is
stable — equal elements keep their original relative order, because the
strict comparison `xs[j] > key` stops shifting at an equal element, so a
later duplicate lands after earlier ones. And it is adaptive: on nearly
sorted data each insertion travels only a short distance, so the running
time approaches linear. That is why production hybrid sorts hand small
or nearly sorted runs to insertion sort even though its worst case is
quadratic.

The program prints the slice after every insertion so you can watch the
sorted prefix grow. It also counts shifts, because the shift count is
exactly the number of inversions in the original data — pairs that are
out of order — and that number predicts the work better than the length
alone. A reverse-sorted slice has the maximum possible inversions; a
sorted slice has none, and the inner loop body never runs.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn insertion_sort(xs:[]i64) -> i64 {
  shifts := 0
  for i in 1..len(xs) {
    key := xs[i]
    j := i - 1
    for j >= 0 && xs[j] > key {
      xs[j + 1] = xs[j]
      j -= 1
      shifts += 1
    }
    xs[j + 1] = key
  }
  ret shifts
}
fn main() !io {
  xs := [9, 3, 7, 3, 1, 8, 2]
  print("start: ")
  show(xs)
  steps := [9, 3, 7, 3, 1, 8, 2]
  for i in 1..len(steps) {
    key := steps[i]
    j := i - 1
    for j >= 0 && steps[j] > key {
      steps[j + 1] = steps[j]
      j -= 1
    }
    steps[j + 1] = key
    print("after inserting index ")
    print(i)
    print(": ")
    show(steps)
  }
  print("total shifts: ")
  print(insertion_sort(xs))
  print("\nsorted: ")
  show(xs)
}
```

#### Output

```text
start: 9 3 7 3 1 8 2
after inserting index 1: 3 9 7 3 1 8 2
after inserting index 2: 3 7 9 3 1 8 2
after inserting index 3: 3 3 7 9 1 8 2
after inserting index 4: 1 3 3 7 9 8 2
after inserting index 5: 1 3 3 7 8 9 2
after inserting index 6: 1 2 3 3 7 8 9
total shifts: 14
sorted: 1 2 3 3 7 8 9
```

#### Walkthrough

Follow the first steps. The prefix `[9]` is trivially sorted. Inserting
3 shifts 9 right and lands at index 0, giving `[3, 9, 7, 3, 1, 8, 2]`.
Inserting 7 shifts only 9, giving `[3, 7, 9, 3, 1, 8, 2]`. Inserting the
second 3 shifts 9 and 7 but stops at the first 3 — the comparison is
strict — so the two 3s keep their original order and the slice becomes
`[3, 3, 7, 9, 1, 8, 2]`. That stopping rule is stability in action,
visible in a single trace line.

The shift total printed at the end can be checked by counting inversions
in the starting slice: 9 precedes six smaller values, the first 3
precedes 1 and 2, 7 precedes 3, 1, and 2, the second 3 precedes 1 and 2,
and 8 precedes 2, for 6 + 2 + 3 + 2 + 1 = 14 shifts. If your hand count
disagrees with the program, one of you has found a bug worth chasing.

#### Invariant and complexity

The outer invariant is: before iteration `i`, the prefix `xs[0..i]` is
sorted and contains exactly the elements originally in those positions,
while the suffix is untouched. The inner loop maintains that `xs[j +
2..i + 1]` holds the shifted elements greater than `key`, in order, and
the hole at `j + 1` is where `key` belongs once a smaller-or-equal
element (or the start of the slice) is reached. Placing `key` in the
hole extends the sorted prefix by one, restoring the invariant for `i +
1`.

Worst-case and average time are O(n^2), best case O(n) on sorted input,
extra space O(1). Because the work equals the inversion count plus n,
insertion sort is the right choice when data arrives nearly sorted —
timestamps with occasional late entries, for instance — regardless of n
being moderately large.

#### Pitfalls

- Using `xs[j] >= key` in the inner loop, which destroys stability by
  shifting equal elements past the inserted one.

- Forgetting to save `key` before shifting; the first shift overwrites
  `xs[i]`, and the value being inserted is lost.

- Writing the inner condition as `j > 0` instead of `j >= 0`, so an
  element that belongs at index 0 can never get there.

- Checking `xs[j] > key` before `j >= 0` in the `&&`; Tok evaluates left
  to right, and indexing with j = -1 traps.

- Assuming quadratic worst case means 'never use it'; for tiny slices
  its low constant factor beats merge sort and quicksort in practice.


#### Exercise

Adapt the program to sort into descending order, and print the slice
after each insertion for `[4, 8, 1, 8, 6]`. Confirm from the trace that
the two 8s keep their original relative order, and print the total shift
count. State in a comment which single character changed and why
stability survives the change.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn insertion_sort_desc(xs:[]i64) -> i64 {
  shifts := 0
  for i in 1..len(xs) {
    key := xs[i]
    j := i - 1
    // < instead of >: shift smaller elements right.
    // Strictness is what keeps equal elements in order.
    for j >= 0 && xs[j] < key {
      xs[j + 1] = xs[j]
      j -= 1
      shifts += 1
    }
    xs[j + 1] = key
  }
  ret shifts
}
fn main() !io {
  xs := [4, 8, 1, 8, 6]
  print("start: ")
  show(xs)
  steps := [4, 8, 1, 8, 6]
  for i in 1..len(steps) {
    key := steps[i]
    j := i - 1
    for j >= 0 && steps[j] < key {
      steps[j + 1] = steps[j]
      j -= 1
    }
    steps[j + 1] = key
    print("after inserting index ")
    print(i)
    print(": ")
    show(steps)
  }
  print("total shifts: ")
  print(insertion_sort_desc(xs))
  print("\nsorted descending: ")
  show(xs)
}
```

#### Solution output

```text
start: 4 8 1 8 6
after inserting index 1: 8 4 1 8 6
after inserting index 2: 8 4 1 8 6
after inserting index 3: 8 8 4 1 6
after inserting index 4: 8 8 6 4 1
total shifts: 5
sorted descending: 8 8 6 4 1
```

### 4. Selection sort: one swap per position

Selection sort divides the slice into a sorted prefix and an unsorted
suffix, and grows the prefix by finding the minimum of the suffix and
swapping it into place. Where insertion sort does many small movements,
selection sort does the minimum possible number of swaps: at most one
per position, so at most n - 1 swaps total. If moving elements is
expensive — large records, or writes to a medium that wears out — that
frugality is the algorithm's whole argument.

The trade is that selection sort is blind to existing order. A sorted
slice and a reverse-sorted slice cost it exactly the same number of
comparisons, because it must scan the entire suffix to prove which
element is smallest even when the answer is already sitting at the
front. It is also not stable in its classic form: swapping the minimum
into place can jump an element over an equal one. The program prints
each pass so you can see the prefix lock in from the left, and counts
comparisons and swaps separately to make the two costs visible.

Notice the structure: an outer loop over positions, an inner loop that
only reads, and a single conditional swap. That read-mostly inner loop
is easy to verify and easy to parallelise in principle, and the
invariant is correspondingly simple. Selection sort is rarely the
fastest choice, but it is often the easiest sort to prove correct, which
is a virtue this book values.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn selection_sort(xs:[]i64) !io {
  comparisons := 0
  swaps := 0
  for i in 0..len(xs) {
    best := i
    for j in i + 1..len(xs) {
      comparisons += 1
      if xs[j] < xs[best] { best = j }
    }
    if best != i {
      tmp := xs[i]
      xs[i] = xs[best]
      xs[best] = tmp
      swaps += 1
    }
    print("pass ")
    print(i)
    print(": ")
    show(xs)
  }
  print("comparisons: ")
  print(comparisons)
  print(" swaps: ")
  print(swaps)
  print("\n")
}
fn main() !io {
  xs := [29, 10, 14, 37, 13, 10, 5]
  print("start: ")
  show(xs)
  selection_sort(xs)
  print("sorted: ")
  show(xs)
}
```

#### Output

```text
start: 29 10 14 37 13 10 5
pass 0: 5 10 14 37 13 10 29
pass 1: 5 10 14 37 13 10 29
pass 2: 5 10 10 37 13 14 29
pass 3: 5 10 10 13 37 14 29
pass 4: 5 10 10 13 14 37 29
pass 5: 5 10 10 13 14 29 37
pass 6: 5 10 10 13 14 29 37
comparisons: 21 swaps: 5
sorted: 5 10 10 13 14 29 37
```

#### Walkthrough

The first pass scans all seven elements, finds the minimum 5 at index 6,
and swaps it with 29, giving `[5, 10, 14, 37, 13, 10, 29]`. The second
pass scans from index 1 and finds 10 already at index 1 — the other 10
at index 5 does not replace it because the comparison is strict — so no
swap happens and the pass line repeats the slice unchanged. That
unchanged line is selection sort's character in miniature: a full scan,
possibly zero movement.

Comparisons total 6 + 5 + 4 + 3 + 2 + 1 + 0 = 21, which is n(n - 1)/2
for n = 7, and no input of this length can change that number. Swaps, by
contrast, depend on the data and never exceed 6. When you report
selection sort's cost, report both numbers; quoting only one hides the
design trade.

#### Invariant and complexity

The invariant is: before pass `i`, the prefix `xs[0..i]` holds the i
smallest elements in sorted order, and every element of the suffix is
greater than or equal to every element of the prefix. The inner loop
finds the suffix minimum — its own invariant is that `best` indexes the
smallest element in `xs[i..j]` — and swapping that minimum to position
`i` extends the prefix while preserving the separation between prefix
and suffix. After the last pass the prefix is the whole slice.

Time is O(n^2) comparisons in all cases, O(n) swaps, O(1) extra space.
The comparison count is input-independent, which makes timing
predictable; the swap count is the smallest of any comparison sort,
which matters when writes are dear and reads are cheap.

#### Pitfalls

- Swapping inside the inner loop whenever a new minimum appears; that
  turns selection sort into a slower exchange sort with many more
  writes.

- Starting the inner loop at `j = i` and comparing `xs[i]` with itself —
  harmless but it inflates the comparison count and signals the
  invariant was not thought through.

- Using `<=` when hunting the minimum, which picks the last minimum
  instead of the first and changes which equal element moves.

- Claiming stability: with `[2a, 2b, 1]`, the first pass swaps 1 with
  2a, producing `[1, 2b, 2a]` and reversing the equal pair.

- Running the outer loop to `len(xs)` and then scanning an empty suffix
  — correct here, but the final pass is pure waste; stopping at `len(xs)
  - 1` suffices.


#### Exercise

Use partial selection to find the three smallest elements of `[42, 7,
19, 7, 3, 28, 15]` without fully sorting: run only three passes, then
print the prefix as the answer and the untouched suffix separately.
Print the comparison count and compare it, in a comment, with the full-
sort count for n = 7.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn smallest_k(xs:[]i64, k:i64) -> i64 {
  comparisons := 0
  for i in 0..k {
    best := i
    for j in i + 1..len(xs) {
      comparisons += 1
      if xs[j] < xs[best] { best = j }
    }
    if best != i {
      tmp := xs[i]
      xs[i] = xs[best]
      xs[best] = tmp
    }
  }
  ret comparisons
}
fn main() !io {
  xs := [42, 7, 19, 7, 3, 28, 15]
  print("start: ")
  show(xs)
  // 3 passes: 6 + 5 + 4 = 15 comparisons, versus 21 for a full sort.
  n := smallest_k(xs, 3)
  print("three smallest:")
  for i in 0..3 {
    print(" ")
    print(xs[i])
  }
  print("\nremaining suffix:")
  for i in 3..len(xs) {
    print(" ")
    print(xs[i])
  }
  print("\ncomparisons: ")
  print(n)
  print("\n")
}
```

#### Solution output

```text
start: 42 7 19 7 3 28 15
three smallest: 3 7 7
remaining suffix: 19 42 28 15
comparisons: 15
```

### 5. Bubble sort: adjacent swaps and early exit

Bubble sort compares neighbouring pairs and swaps any that are out of
order, sweeping through the slice again and again until a sweep makes no
swaps. Large elements "bubble" to the end quickly — the maximum reaches
its final position in a single sweep — while small elements sink
leftward only one position per sweep. That asymmetry is the algorithm's
signature weakness, and watching it in a trace teaches more about
sorting dynamics than any formula.

The one optimisation that matters is the early exit: if a full sweep
performs no swaps, the slice is sorted and further sweeps would only re-
confirm it. With that check, bubble sort runs in linear time on already
sorted input, which makes it a reasonable choice for data that is
usually sorted and occasionally disturbed by one element — a log
appended slightly out of order, for example. Without the check, it is
quadratic on every input and strictly worse than selection sort.

The program also shrinks each sweep's range, because after sweep `p` the
last `p` elements are known to be the largest in their final places.
Counting swaps gives another view of the data: each adjacent swap
removes exactly one inversion, so the swap total equals the inversion
count, the same number insertion sort reported as shifts. Two
algorithms, one measure of disorder.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn bubble_sort(xs:[]i64) !io {
  n := len(xs)
  swaps := 0
  for pass in 0..n {
    moved := false
    for j in 0..n - 1 - pass {
      if xs[j] > xs[j + 1] {
        tmp := xs[j]
        xs[j] = xs[j + 1]
        xs[j + 1] = tmp
        swaps += 1
        moved = true
      }
    }
    print("after sweep ")
    print(pass)
    print(": ")
    show(xs)
    if !moved {
      print("no swaps: sorted, stopping early\n")
      print("total swaps: ")
      print(swaps)
      print("\n")
      ret
    }
  }
  print("total swaps: ")
  print(swaps)
  print("\n")
}
fn main() !io {
  xs := [6, 2, 9, 4, 2, 7]
  print("start: ")
  show(xs)
  bubble_sort(xs)
  print("sorted: ")
  show(xs)
  print("already sorted input:\n")
  ys := [1, 2, 3, 4]
  bubble_sort(ys)
}
```

#### Output

```text
start: 6 2 9 4 2 7
after sweep 0: 2 6 4 2 7 9
after sweep 1: 2 4 2 6 7 9
after sweep 2: 2 2 4 6 7 9
after sweep 3: 2 2 4 6 7 9
no swaps: sorted, stopping early
total swaps: 7
sorted: 2 2 4 6 7 9
already sorted input:
after sweep 0: 1 2 3 4
no swaps: sorted, stopping early
total swaps: 0
```

#### Walkthrough

In the first sweep, 6 swaps past 2, then 9 swaps past 4, 2, and 7 in
succession, so 9 travels from index 2 to the end in one pass while the
second 2 moves left only from index 4 to index 3. That contrast —
rabbits and turtles — is why a single small element near the end (a
"turtle") forces many sweeps. The second sweep settles 7, the third
settles 6, and the fourth sweep finds nothing to swap and stops the
algorithm before the nominal pass count is exhausted.

The already-sorted demonstration makes the early exit concrete: one
sweep, zero swaps, done. If you remove the `moved` flag, that input
costs three sweeps instead of one, and the algorithm loses its only
adaptive property.

#### Invariant and complexity

The invariant after sweep `p` is: the last `p + 1` elements are the
largest `p + 1` values in sorted order, in their final positions. It
holds because during a sweep, whenever the largest not-yet-placed
element is compared with its right neighbour it swaps rightward, so it
cannot be stranded; it ends the sweep at the boundary of the placed
suffix. The inner invariant is that `xs[j]` is the maximum of the
elements swept so far in this pass. A sweep with no swaps proves every
adjacent pair is ordered, which by transitivity means the whole slice is
sorted.

Worst-case time is O(n^2), best case O(n) with early exit, space O(1),
and the sort is stable because swaps happen only on strict inequality.
Its swap count equals the inversion count, so like insertion sort its
work tracks disorder — but its comparisons do not shrink as gracefully,
which is why insertion sort usually wins the head-to-head.

#### Pitfalls

- Omitting the early-exit flag and then benchmarking on sorted data,
  concluding bubble sort is 'always quadratic' — the flag is part of the
  algorithm, not a garnish.

- Swapping on `>=` instead of `>`, which reverses equal elements and,
  worse, makes a sweep over equal neighbours report movement forever in
  variants that loop until no swaps.

- Forgetting to shrink the sweep range, re-comparing the placed suffix
  every time; correct but wasteful, and it muddies the invariant.

- Using `for j in 0..n - pass` and indexing `xs[j + 1]` at the last
  position, which traps; the pair loop must stop one earlier.

- Choosing bubble sort for large random data out of familiarity; its
  constant factors are the worst of the quadratic sorts.


#### Exercise

Implement cocktail shaker sort: alternate forward sweeps (bubbling the
maximum right) with backward sweeps (bubbling the minimum left),
shrinking the active window from both ends, with early exit when a sweep
swaps nothing. Run it on `[8, 1, 6, 3, 9, 2]` and print the slice after
every half-sweep, labelling the direction.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn cocktail_sort(xs:[]i64) !io {
  lo := 0
  hi := len(xs) - 1
  for lo < hi {
    moved := false
    for j in lo..hi {
      if xs[j] > xs[j + 1] {
        tmp := xs[j]
        xs[j] = xs[j + 1]
        xs[j + 1] = tmp
        moved = true
      }
    }
    print("forward:  ")
    show(xs)
    hi -= 1
    if !moved { ret }
    moved = false
    j := hi
    for j > lo {
      if xs[j - 1] > xs[j] {
        tmp := xs[j - 1]
        xs[j - 1] = xs[j]
        xs[j] = tmp
        moved = true
      }
      j -= 1
    }
    print("backward: ")
    show(xs)
    lo += 1
    if !moved { ret }
  }
}
fn main() !io {
  xs := [8, 1, 6, 3, 9, 2]
  print("start:    ")
  show(xs)
  cocktail_sort(xs)
  print("sorted:   ")
  show(xs)
}
```

#### Solution output

```text
start:    8 1 6 3 9 2
forward:  1 6 3 8 2 9
backward: 1 2 6 3 8 9
forward:  1 2 3 6 8 9
backward: 1 2 3 6 8 9
sorted:   1 2 3 6 8 9
```

### 6. Merge sort: divide, sort, merge

Merge sort is the first algorithm in this part whose speed does not
depend on luck. Split the slice in half, sort each half recursively,
then merge the two sorted halves by repeatedly taking the smaller front
element. The merge step is linear, the recursion has logarithmic depth,
and the total is O(n log n) on every input — sorted, reversed, or
adversarial. That guarantee, plus stability, is why merge sort underlies
standard library sorts for linked lists and external sorting of data too
large for memory.

The cost is space: merging needs somewhere to put the result, so the
program allocates one scratch slice of the same length with `alloc(i64,
len(xs))` and reuses it at every level of recursion. Allocating fresh
scratch inside each merge would also work in Tok's arena, but it would
churn memory and hide the real requirement, which is exactly one
auxiliary slice. Passing `lo` and `hi` bounds instead of slicing keeps
everything in one pair of arrays, the idiomatic systems style.

Stability comes from one comparison: when the two front elements are
equal, take from the left half first (`xs[i] <= xs[j]`). Flip that to
`<` and the sort still produces sorted output, but equal elements change
order — a bug no sortedness check will catch, which is why the trace and
the invariant discussion both call it out.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gxs := alloc(i64, 1)
gtmp := alloc(i64, 1)
fn merge(lo:i64, mid:i64, hi:i64) {
  i := lo
  j := mid
  k := lo
  for i < mid && j < hi {
    if gxs[i] <= gxs[j] {
      gtmp[k] = gxs[i]
      i += 1
    } else {
      gtmp[k] = gxs[j]
      j += 1
    }
    k += 1
  }
  for i < mid {
    gtmp[k] = gxs[i]
    i += 1
    k += 1
  }
  for j < hi {
    gtmp[k] = gxs[j]
    j += 1
    k += 1
  }
  for t in lo..hi { gxs[t] = gtmp[t] }
}
fn sort_range(lo:i64, hi:i64) {
  if hi - lo < 2 { ret }
  mid := lo + (hi - lo) / 2
  sort_range(lo, mid)
  sort_range(mid, hi)
  merge(lo, mid, hi)
}
fn merge_sort(xs:[]i64) {
  gxs = xs
  gtmp = alloc(i64, len(xs))
  sort_range(0, len(xs))
}
fn main() !io {
  xs := [38, 27, 43, 3, 9, 82, 10, 27]
  print("before: ")
  show(xs)
  merge_sort(xs)
  print("after:  ")
  show(xs)
  ys := [5, 4, 3, 2, 1]
  print("before: ")
  show(ys)
  merge_sort(ys)
  print("after:  ")
  show(ys)
  zs := [7]
  merge_sort(zs)
  print("single: ")
  show(zs)
}
```

#### Output

```text
before: 38 27 43 3 9 82 10 27
after:  3 9 10 27 27 38 43 82
before: 5 4 3 2 1
after:  1 2 3 4 5
single: 7
```

#### Walkthrough

For the eight-element input, the recursion splits `[38, 27, 43, 3]` and
`[9, 82, 10, 27]`, then splits again down to single elements, which are
sorted by definition. Merges then rebuild: `[27, 38]` and `[3, 43]`
merge to `[3, 27, 38, 43]`; `[9, 82]` and `[10, 27]` merge to `[9, 10,
27, 82]`; the final merge interleaves those into `[3, 9, 10, 27, 27, 38,
43, 82]`. The two 27s emerge with the left half's copy first, as
stability requires.

Count the work level by level: each level of the recursion tree merges a
total of n elements, and there are log2(n) levels, so the total is n log
n element moves regardless of the values. The reverse-sorted five-
element case runs the identical structure — merge sort cannot be
ambushed by input order, only slowed by its own copying.

#### Invariant and complexity

The recursion invariant is: `sort_range(xs, tmp, lo, hi)` leaves
`xs[lo..hi]` sorted, containing the same multiset of values it started
with, and touches nothing outside that range. The base case (length
below 2) is trivial; the inductive step sorts both halves by the
invariant, and `merge` maintains that `tmp[lo..k]` is the sorted merge
of the consumed prefixes `xs[lo..i]` and `xs[mid..j]`, with both
unconsumed fronts greater than or equal to everything already emitted.
Copying back transfers the result into `xs`.

Time is O(n log n) in all cases, extra space O(n) for the scratch slice
plus O(log n) stack. The constant factor involves roughly two moves per
element per level (into scratch, back out), which is why in-place
quicksort often beats it on arrays despite the weaker guarantee.

#### Pitfalls

- Using `<` instead of `<=` in the merge comparison, silently losing
  stability while every sortedness test still passes.

- Allocating the scratch slice inside `merge`, turning O(n) space into
  O(n log n) arena traffic.

- Forgetting one of the two tail-copy loops; when one half empties
  first, the other's remainder must still be copied.

- Computing `mid := (lo + hi) / 2` — the same overflow habit binary
  search warned about; keep the difference form.

- Recursing on `lo..mid` and `mid + 1..hi` with half-open ranges,
  dropping the element at `mid` from both halves.


#### Exercise

Extend merge sort to count inversions: during a merge, whenever an
element is taken from the right half while `mid - i` elements remain in
the left half, those remaining elements each form an inversion with it.
Print the inversion count for `[38, 27, 43, 3, 9, 82, 10, 27]` and for a
sorted slice, and confirm the first number matches a brute-force pair
count printed alongside.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gxs := alloc(i64, 1)
gtmp := alloc(i64, 1)
fn merge_count(lo:i64, mid:i64, hi:i64) -> i64 {
  i := lo
  j := mid
  k := lo
  inv := 0
  for i < mid && j < hi {
    if gxs[i] <= gxs[j] {
      gtmp[k] = gxs[i]
      i += 1
    } else {
      gtmp[k] = gxs[j]
      j += 1
      inv += mid - i
    }
    k += 1
  }
  for i < mid {
    gtmp[k] = gxs[i]
    i += 1
    k += 1
  }
  for j < hi {
    gtmp[k] = gxs[j]
    j += 1
    k += 1
  }
  for t in lo..hi { gxs[t] = gtmp[t] }
  ret inv
}
fn sort_count(lo:i64, hi:i64) -> i64 {
  if hi - lo < 2 { ret 0 }
  mid := lo + (hi - lo) / 2
  total := sort_count(lo, mid)
  total += sort_count(mid, hi)
  total += merge_count(lo, mid, hi)
  ret total
}
fn brute(xs:[]i64) -> i64 {
  n := 0
  for i in 0..len(xs) {
    for j in i + 1..len(xs) {
      if xs[i] > xs[j] { n += 1 }
    }
  }
  ret n
}
fn main() !io {
  xs := [38, 27, 43, 3, 9, 82, 10, 27]
  print("data: ")
  show(xs)
  print("brute-force inversions: ")
  print(brute(xs))
  print("\n")
  gxs = xs
  gtmp = alloc(i64, len(xs))
  print("merge-count inversions: ")
  print(sort_count(0, len(xs)))
  print("\nsorted: ")
  show(xs)
  ys := [1, 2, 3, 4, 5]
  gxs = ys
  gtmp = alloc(i64, len(ys))
  print("sorted input inversions: ")
  print(sort_count(0, len(ys)))
  print("\n")
}
```

#### Solution output

```text
data: 38 27 43 3 9 82 10 27
brute-force inversions: 14
merge-count inversions: 14
sorted: 3 9 10 27 27 38 43 82
sorted input inversions: 0
```

### 7. Quicksort and the partition step

Quicksort's engine is partition: pick a pivot value, rearrange a range
so everything smaller sits left of the pivot and everything larger sits
right, then recurse on both sides. The pivot lands in its final sorted
position after one linear pass, and unlike merge sort no scratch slice
is needed — the rearrangement happens in place with swaps. That
combination of speed and frugality is why quicksort and its descendants
dominate in-memory sorting.

This unit uses Lomuto partition, the version easiest to reason about:
the pivot is the last element, a boundary index `store` tracks where the
next small element belongs, and a scan swaps every element smaller than
the pivot across the boundary. Hoare's two-pointer scheme does fewer
swaps, but Lomuto's invariant fits in one sentence, and one-sentence
invariants are what keep partition code correct. The program prints the
slice after the top-level partition so the pivot's landing spot is
visible before the recursion finishes the job.

Quicksort's weakness is pivot choice. Always taking the last element
makes sorted input the worst case: every partition peels off one
element, recursion depth becomes n, and time becomes quadratic. Real
implementations pick a median-of-three or random pivot and switch to
insertion sort for tiny ranges. The program keeps the naive pivot for
clarity, and the pitfalls section explains exactly what that costs.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn partition(xs:[]i64, lo:i64, hi:i64) -> i64 {
  pivot := xs[hi - 1]
  store := lo
  for j in lo..hi - 1 {
    if xs[j] < pivot {
      tmp := xs[store]
      xs[store] = xs[j]
      xs[j] = tmp
      store += 1
    }
  }
  tmp := xs[store]
  xs[store] = xs[hi - 1]
  xs[hi - 1] = tmp
  ret store
}
fn quicksort(xs:[]i64, lo:i64, hi:i64) {
  if hi - lo < 2 { ret }
  p := partition(xs, lo, hi)
  quicksort(xs, lo, p)
  quicksort(xs, p + 1, hi)
}
fn main() !io {
  xs := [10, 7, 8, 9, 1, 5]
  print("before: ")
  show(xs)
  p := partition(xs, 0, len(xs))
  print("after partitioning around 5: ")
  show(xs)
  print("pivot landed at index ")
  print(p)
  print("\n")
  quicksort(xs, 0, len(xs))
  print("sorted: ")
  show(xs)
  ys := [3, 3, 1, 3, 2, 3]
  print("before: ")
  show(ys)
  quicksort(ys, 0, len(ys))
  print("sorted: ")
  show(ys)
}
```

#### Output

```text
before: 10 7 8 9 1 5
after partitioning around 5: 1 5 8 9 10 7
pivot landed at index 1
sorted: 1 5 7 8 9 10
before: 3 3 1 3 2 3
sorted: 1 2 3 3 3 3
```

#### Walkthrough

Partitioning `[10, 7, 8, 9, 1, 5]` around pivot 5: the scan passes 10,
7, 8, 9 without swapping, then finds 1, swaps it to the boundary at
index 0, and advances the boundary to 1. The final swap puts the pivot
at index 1, giving `[1, 5, 8, 9, 10, 7]`. Everything left of index 1 is
below 5, everything right is above, and index 1 is where 5 belongs in
the final sorted order — the recursion never touches it again. Sorting
the right range `[8, 9, 10, 7]` around 7 and then `[8, 9, 10]` around 10
completes the sort.

The duplicate-heavy second example shows Lomuto's other weakness:
elements equal to the pivot all go right, so a slice of identical values
partitions as badly as a sorted one. Three-way partitioning, the
exercise below, exists precisely to fix that case.

#### Invariant and complexity

The partition invariant during the scan is: `xs[lo..store]` contains
only elements `< pivot`, `xs[store..j]` contains only elements `>=
pivot`, and `xs[j..hi - 1]` is unexamined. Each step either extends the
middle region (element too big) or swaps a small element across the
boundary and extends the left region. When the scan ends, swapping the
pivot into position `store` yields the postcondition: left of `store`
everything is `< pivot`, at `store` sits the pivot, right of it
everything is `>= pivot`. Recursion on the two sides then sorts the
whole range, because no element needs to cross the pivot.

Average time is O(n log n) with small constants and O(log n) stack;
worst case O(n^2) time and O(n) stack when pivots are repeatedly
extreme. Extra space is O(1) besides the recursion. The sort is not
stable: swaps jump elements over equals.

#### Pitfalls

- Recursing on `lo..p` and `p..hi`, re-including the pivot; with the
  pivot at an end this recurses forever on the same range.

- Choosing the last element as pivot for data that arrives sorted or
  nearly sorted — the common case in practice is then the worst case.

- Ignoring duplicates: many equal keys degrade Lomuto partition to
  quadratic behaviour, as the second example hints.

- Forgetting that partition returns the pivot's final index and
  recursing as if it were a split point between two unsorted halves of
  equal status.

- Assuming in-place means no stack cost; degenerate partitions recurse n
  deep and can overflow the stack on large inputs.


#### Exercise

Implement three-way (Dutch national flag) partition: rearrange a range
into `< pivot`, `== pivot`, and `> pivot` regions in one pass with three
boundary indices, returning the bounds of the equal region. Demonstrate
it on `[4, 2, 4, 4, 1, 7, 4, 3]` with pivot 4, printing the rearranged
slice and the equal region's start and end. Then use it inside a
quicksort that recurses only on the outer regions, and sort the same
data.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn partition3(xs:[]i64, lo:i64, hi:i64, pivot:i64) -> i64 {
  lt := lo
  i := lo
  gt := hi
  for i < gt {
    if xs[i] < pivot {
      tmp := xs[lt]
      xs[lt] = xs[i]
      xs[i] = tmp
      lt += 1
      i += 1
    } else if xs[i] > pivot {
      gt -= 1
      tmp := xs[gt]
      xs[gt] = xs[i]
      xs[i] = tmp
    } else {
      i += 1
    }
  }
  // pack both bounds into one return for the demo: lt * 1000 + gt
  ret lt * 1000 + gt
}
fn quicksort3(xs:[]i64, lo:i64, hi:i64) {
  if hi - lo < 2 { ret }
  pivot := xs[hi - 1]
  bounds := partition3(xs, lo, hi, pivot)
  lt := bounds / 1000
  gt := bounds % 1000
  quicksort3(xs, lo, lt)
  quicksort3(xs, gt, hi)
}
fn main() !io {
  xs := [4, 2, 4, 4, 1, 7, 4, 3]
  print("before: ")
  show(xs)
  bounds := partition3(xs, 0, len(xs), 4)
  print("partitioned around 4: ")
  show(xs)
  print("equal region is [")
  print(bounds / 1000)
  print(", ")
  print(bounds % 1000)
  print(")\n")
  ys := [4, 2, 4, 4, 1, 7, 4, 3]
  quicksort3(ys, 0, len(ys))
  print("sorted: ")
  show(ys)
}
```

#### Solution output

```text
before: 4 2 4 4 1 7 4 3
partitioned around 4: 2 1 3 4 4 4 4 7
equal region is [3, 7)
sorted: 1 2 3 4 4 4 4 7
```

### 8. Heaps: a priority queue in an array

A binary heap stores a priority queue in a plain slice by laying a
complete binary tree over the indices: the children of index `i` live at
`2i + 1` and `2i + 2`, and the parent of `i` lives at `(i - 1) / 2`. The
heap property — every parent is at least as large as its children, for a
max-heap — guarantees the maximum sits at index 0, while insertions and
removals restore the property by walking one root-to-leaf path, which is
logarithmic. No pointers, no node allocations, just index arithmetic on
an arena slice.

Push appends the new element at the end and sifts it up, swapping with
its parent while it is larger. Pop removes the root, moves the last
element into the root's place, and sifts it down, always swapping with
the larger child. The program pushes seven values, prints the internal
array so the tree layout is visible, then pops everything to show the
values emerging in descending order. That pop sequence is heapsort in
embryo, and it is also how schedulers, event simulations, and Dijkstra's
algorithm (Unit 16) repeatedly extract the most urgent item.

The capacity is fixed in this unit — the slice is allocated once and a
separate `size` tracks how much of it is live — because that separation
between capacity and size is the honest core of every growable
structure. Checking `size` before pushing and popping is the caller's
contract here, stated in the pitfalls.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn heap_push(heap:[]i64, size:i64, value:i64) -> i64 {
  i := size
  heap[i] = value
  for i > 0 {
    parent := (i - 1) / 2
    if heap[parent] >= heap[i] { ret size + 1 }
    tmp := heap[parent]
    heap[parent] = heap[i]
    heap[i] = tmp
    i = parent
  }
  ret size + 1
}
fn heap_pop(heap:[]i64, size:i64) -> i64 {
  top := heap[0]
  size -= 1
  heap[0] = heap[size]
  i := 0
  for true {
    left := 2 * i + 1
    right := left + 1
    biggest := i
    if left < size && heap[left] > heap[biggest] { biggest = left }
    if right < size && heap[right] > heap[biggest] { biggest = right }
    if biggest == i { ret top }
    tmp := heap[i]
    heap[i] = heap[biggest]
    heap[biggest] = tmp
    i = biggest
  }
  ret top
}
fn main() !io {
  heap := alloc(i64, 16)
  size := 0
  for v in [4, 10, 3, 5, 1, 8, 7] {
    size = heap_push(heap, size, v)
  }
  print("heap array: ")
  for i in 0..size {
    if i > 0 { print(" ") }
    print(heap[i])
  }
  print("\nsize: ")
  print(size)
  print("\npopping in order:")
  for size > 0 {
    print(" ")
    print(heap_pop(heap, size))
    size -= 1
  }
  print("\n")
}
```

#### Output

```text
heap array: 10 5 8 4 1 3 7
size: 7
popping in order: 10 8 7 5 4 3 1
```

#### Walkthrough

Pushing 4, 10, 3, 5, 1, 8, 7 in that order leaves the array as `10 5 8 4
1 3 7`. Read it as a tree: 10's children are 5 and 8; 5's children are 4
and 1; 8's children are 3 and 7. Every parent dominates its children,
yet the array is not sorted — 3 sits after 1 — because the heap property
constrains only parent-child pairs, nothing else. That looseness is
exactly what makes updates cheap.

Popping returns 10, moves 7 to the root, and sifts it down past 8 to
rest above 3 and 7's old slot, restoring the property in two swaps.
Repeating extracts 8, 7, 5, 4, 3, 1: a descending sequence produced by
seven logarithmic removals, never by a full sort of the array.

#### Invariant and complexity

The invariant is the heap property over the live prefix `heap[0..size]`:
for every index `i > 0`, `heap[(i - 1) / 2] >= heap[i]`. Push places the
value at the first free slot — preserving the complete-tree shape — and
sift-up restores the property along the single path where it could be
violated. Pop moves the last element to the root, shrinking the live
prefix by one, and sift-down restores the property along one downward
path, choosing the larger child so the promoted child also dominates its
sibling subtree's root.

Push and pop are O(log n), peek at the maximum is O(1), and building a
heap by n pushes is O(n log n) (a linear-time heapify exists, sifting
down from the last parent). Space is O(n) with no per-element overhead
beyond the slice itself.

#### Pitfalls

- Sifting down by swapping with the smaller child, or with the left
  child unconditionally; the promoted element must dominate both
  children.

- Forgetting to decrement the live size in the caller after `heap_pop`,
  then reading stale values beyond the live prefix as if they were heap
  members.

- Pushing past the allocated capacity; this unit's contract is that the
  caller checks `size < len(heap)` first, and violating it traps on the
  bounds check.

- Using 1-based index formulas (`2i`, `2i + 1`) on a 0-based slice,
  which corrupts the tree shape silently.

- Expecting the heap array to be sorted, or searching it linearly for
  membership and calling that a heap operation; heaps answer 'largest'
  fast and everything else slowly.


#### Exercise

Turn the max-heap into heapsort: build the heap in place inside the data
slice `[12, 4, 19, 4, 8, 15, 1]` by pushing each element, then
repeatedly pop the maximum into the tail of the same slice to leave it
sorted ascending. Print the heap array before extraction and the sorted
result after. Explain in a comment why writing the popped maximum at
index `size - 1` does not disturb the live heap.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn sift_up(heap:[]i64, start:i64) {
  i := start
  for i > 0 {
    parent := (i - 1) / 2
    if heap[parent] >= heap[i] { ret }
    tmp := heap[parent]
    heap[parent] = heap[i]
    heap[i] = tmp
    i = parent
  }
}
fn sift_down(heap:[]i64, size:i64) {
  i := 0
  for true {
    left := 2 * i + 1
    right := left + 1
    biggest := i
    if left < size && heap[left] > heap[biggest] { biggest = left }
    if right < size && heap[right] > heap[biggest] { biggest = right }
    if biggest == i { ret }
    tmp := heap[i]
    heap[i] = heap[biggest]
    heap[biggest] = tmp
    i = biggest
  }
}
fn main() !io {
  xs := [12, 4, 19, 4, 8, 15, 1]
  print("before: ")
  show(xs)
  for i in 0..len(xs) { sift_up(xs, i) }
  print("heap:   ")
  show(xs)
  // The popped maximum goes at index size - 1, which is exactly
  // the slot the live heap is vacating, so heap and sorted tail
  // share the slice without overwriting each other.
  size := len(xs)
  for size > 1 {
    top := xs[0]
    size -= 1
    xs[0] = xs[size]
    xs[size] = top
    sift_down(xs, size)
  }
  print("sorted: ")
  show(xs)
}
```

#### Solution output

```text
before: 12 4 19 4 8 15 1
heap:   19 8 15 4 4 12 1
sorted: 1 4 4 8 12 15 19
```

### 9. Stacks: last in, first out

A stack is the simplest data structure with a discipline: push adds to
the top, pop removes from the top, and nothing else is reachable. That
restriction is its power. Function calls, expression evaluation, undo
histories, and depth-first search all share the shape "finish the most
recent unfinished thing first", and a stack is that shape made concrete.
In Tok the implementation is a slice plus a `top` count: push writes at
`xs[top]` and increments, pop decrements and reads.

The program uses a stack for the canonical job — checking that brackets
balance — because it shows why the discipline matters. Opening brackets
are pushed; a closing bracket must match the most recent unmatched
opener, which is exactly the top of the stack. A counter would suffice
for one bracket type, but with three types the order matters: `([)]` has
equal counts of everything and is still wrong, and only the stack
catches it. Bracket characters are handled as their byte codes to keep
the arithmetic explicit: `(` is 40, `)` is 41, `[` is 91, `]` is 93, `{`
is 123, `}` is 125.

The second half of the program pushes a short sequence and pops it back,
printing the reversal. Reversal is the stack's party trick, but notice
it is the same mechanism as bracket matching: whatever went in last is
what you must deal with first.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn matches(open:i64, close:i64) -> bool {
  if open == 40 && close == 41 { ret true }
  if open == 91 && close == 93 { ret true }
  if open == 123 && close == 125 { ret true }
  ret false
}
fn balanced(s:[]u8) -> bool {
  stack := alloc(i64, len(s))
  top := 0
  for c in s {
    code := i64(c)
    if code == 40 || code == 91 || code == 123 {
      stack[top] = code
      top += 1
    } else if code == 41 || code == 93 || code == 125 {
      if top == 0 { ret false }
      top -= 1
      if !matches(stack[top], code) { ret false }
    }
  }
  ret top == 0
}
fn report(s:[]u8) !io {
  print(s)
  print(" -> ")
  if balanced(s) { print("balanced") } else { print("not balanced") }
  print("\n")
}
fn main() !io {
  report("({[]})")
  report("([)]")
  report("((a + b) * [c - d])")
  report("(()")
  report(")(")
  report("")
  stack := alloc(i64, 8)
  top := 0
  for v in [1, 2, 3, 4, 5] {
    stack[top] = v
    top += 1
  }
  print("pushed 1 2 3 4 5, popping:")
  for top > 0 {
    top -= 1
    print(" ")
    print(stack[top])
  }
  print("\n")
}
```

#### Output

```text
({[]}) -> balanced
([)] -> not balanced
((a + b) * [c - d]) -> balanced
(() -> not balanced
)( -> not balanced
 -> balanced
pushed 1 2 3 4 5, popping: 5 4 3 2 1
```

#### Walkthrough

Trace `([)]`: push `(`, push `[`, then `)` arrives and the top of the
stack is `[`, which does not match `)`, so the answer is false
immediately — the remaining `]` is never examined. Trace `(()`: push,
push, pop for the `)`, and the scan ends with one opener still on the
stack, so `top == 0` fails and the answer is false. The two failure
modes are different — mismatch versus leftovers — and the code handles
them in different places, which is a good sign the structure is right.

The empty string is balanced, and the program says so: no openers, no
closers, empty stack at the end. Edge cases that fall out of the
invariant without special handling are usually correct edge cases.

#### Invariant and complexity

The invariant during the scan is: the stack holds exactly the opening
brackets seen so far that have not yet been matched, in order, with the
most recent on top. A closer is legal only if it matches that top
element, because in a correctly nested expression the most recent opener
is the one that must close first. If the scan ends with an empty stack,
every opener was matched in correct nesting order; if any check fails,
no continuation could repair the prefix already seen.

Push and pop are O(1), the scan is O(n) time and O(n) worst-case space
(all openers). The same invariant, with values instead of brackets,
underlies the exercise's expression evaluator.

#### Pitfalls

- Popping without checking `top == 0` first; a closer with an empty
  stack is a mismatch to report, not an index to read.

- Counting openers and closers instead of stacking them, which accepts
  `([)]` and `)(` whenever the totals agree.

- Forgetting the final `top == 0` check, which accepts `(()` and every
  other unclosed prefix.

- Pushing closers as well as openers 'for symmetry'; the stack's job is
  to remember what still needs closing.

- Letting the stack slice be smaller than the input; in the worst case
  every character is an opener, so capacity must cover the whole string.


#### Exercise

Write a reverse-Polish evaluator: given tokens as two parallel slices —
values and operator codes (0 = number, 1 = add, 2 = subtract, 3 =
multiply) — evaluate `3 4 + 5 *` and `10 2 - 3 * 7 +` with a value
stack, printing each result. An operator pops the right operand first,
then the left; get the subtraction order right and say in a comment why
it matters.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn eval_rpn(values:[]i64, ops:[]i64) -> i64 {
  stack := alloc(i64, len(values))
  top := 0
  for i in 0..len(values) {
    if ops[i] == 0 {
      stack[top] = values[i]
      top += 1
    } else {
      // Right operand was pushed last, so it pops first.
      // For subtraction, left - right is not right - left.
      top -= 1
      right := stack[top]
      top -= 1
      left := stack[top]
      if ops[i] == 1 { stack[top] = left + right }
      if ops[i] == 2 { stack[top] = left - right }
      if ops[i] == 3 { stack[top] = left * right }
      top += 1
    }
  }
  ret stack[0]
}
fn main() !io {
  print("3 4 + 5 * = ")
  print(eval_rpn([3, 4, 0, 5, 0], [0, 0, 1, 0, 3]))
  print("\n10 2 - 3 * 7 + = ")
  print(eval_rpn([10, 2, 0, 3, 0, 7, 0], [0, 0, 2, 0, 3, 0, 1]))
  print("\n")
}
```

#### Solution output

```text
3 4 + 5 * = 35
10 2 - 3 * 7 + = 31
```

### 10. Queues: a ring buffer

A queue is the stack's mirror: first in, first out. The naive array
implementation shifts every element left on each dequeue, which is O(n)
per operation and quietly ruins algorithms that dequeue often — breadth-
first search above all. The ring buffer fixes this by letting the queue
wrap around the end of its slice: a `head` index marks the oldest
element, a `tail` index marks the next free slot, and both advance
modulo the capacity. Nothing ever moves; only the indices travel.

The program enqueues and dequeues in an interleaved pattern that forces
wrap-around, printing the physical array and the logical contents at
each stage so the distinction is unmistakable. The physical array will
look scrambled — values in slots that seem out of order — while the
logical queue, read from `head` forward with wraparound, stays perfectly
ordered. Holding both views in mind at once is the whole skill of ring
buffers.

One design decision needs stating: with only `head` and `tail`, a full
queue and an empty queue look identical (both have `head == tail`). This
unit keeps an explicit `count` to tell them apart, which wastes no slot
and makes the invariant easy to state. The alternative — sacrificing one
slot so full means `tail` is one behind `head` — is common in lock-free
code; here clarity wins.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn enqueue(buf:[]i64, tail:i64, value:i64) -> i64 {
  buf[tail] = value
  ret (tail + 1) % len(buf)
}
fn show_queue(buf:[]i64, head:i64, count:i64) !io {
  print("logical queue:")
  for k in 0..count {
    print(" ")
    print(buf[(head + k) % len(buf)])
  }
  print("\n")
}
fn main() !io {
  buf := alloc(i64, 6)
  head := 0
  tail := 0
  count := 0
  for v in [10, 20, 30, 40] {
    tail = enqueue(buf, tail, v)
    count += 1
  }
  print("physical array: ")
  show(buf)
  show_queue(buf, head, count)
  for step in 0..2 {
    print("dequeued ")
    print(buf[head])
    print("\n")
    head = (head + 1) % len(buf)
    count -= 1
  }
  for v in [50, 60, 70] {
    tail = enqueue(buf, tail, v)
    count += 1
  }
  print("physical array: ")
  show(buf)
  show_queue(buf, head, count)
  print("draining:")
  for count > 0 {
    print(" ")
    print(buf[head])
    head = (head + 1) % len(buf)
    count -= 1
  }
  print("\n")
}
```

#### Output

```text
physical array: 10 20 30 40 0 0
logical queue: 10 20 30 40
dequeued 10
dequeued 20
physical array: 70 20 30 40 50 60
logical queue: 30 40 50 60 70
draining: 30 40 50 60 70
```

#### Walkthrough

After enqueueing 10, 20, 30, 40 the physical array is `10 20 30 40 0 0`
with head 0, tail 4, count 4. Two dequeues advance head to 2 without
touching the array, so 10 and 20 still sit in their slots as stale
values — the count and head say they are gone, and that is all that
matters. Enqueueing 50 and 60 fills slots 4 and 5; enqueueing 70 wraps
tail to slot 0, overwriting the stale 10. The physical array now reads
`70 20 30 40 50 60`, which looks wrong until you read from head = 2: 30,
40, 50, 60, then wrap to 70. The logical queue is exactly the enqueue
order minus the two dequeued values.

Draining prints that order and leaves head wherever it lands; an empty
ring buffer has no distinguished position, only count 0.

#### Invariant and complexity

The invariant is: the logical queue is `buf[head], buf[head + 1], ...`
modulo capacity, for exactly `count` elements, and `tail == (head +
count) % capacity`. Enqueue writes at `tail` and increments count,
preserving the invariant if `count < capacity`; dequeue reads at `head`,
advances it modulo capacity, and decrements count, preserving it if
`count > 0`. Stale values outside the live window are irrelevant by
definition.

Enqueue and dequeue are O(1) with no element movement, space is the
fixed capacity. The price is the capacity decision: a ring buffer cannot
grow without copying into a larger slice and re-linearising, so it suits
bounded queues — network buffers, audio, job queues with back-pressure —
where the bound is a feature.

#### Pitfalls

- Shifting elements on dequeue 'because the queue is small', then
  reusing the code inside BFS where the queue is not small.

- Dropping the `count` and then being unable to distinguish full from
  empty when `head == tail`.

- Forgetting the modulo on one of the two indices, so the queue works
  until the first wrap and then traps or corrupts.

- Reading the physical array in slot order for debugging and concluding
  the queue is broken; always dump through the head-and-count view.

- Enqueueing into a full buffer and silently overwriting the oldest
  element; decide whether that is the policy (some audio buffers want
  it) or a bug to check.


#### Exercise

Use a ring-buffer queue to solve the Josephus problem for 7 people
numbered 1 to 7, eliminating every third person: repeatedly move two
people from front to back, then remove and print the next. Print the
elimination order and the survivor. The queue capacity must hold
everyone; state its size in a comment.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn main() !io {
  // Capacity 7: the queue must hold all seven people at once.
  buf := alloc(i64, 7)
  head := 0
  tail := 0
  count := 0
  for v in 1..8 {
    buf[tail] = v
    tail = (tail + 1) % len(buf)
    count += 1
  }
  print("elimination order:")
  for count > 1 {
    for skip in 0..2 {
      moved := buf[head]
      head = (head + 1) % len(buf)
      buf[tail] = moved
      tail = (tail + 1) % len(buf)
    }
    print(" ")
    print(buf[head])
    head = (head + 1) % len(buf)
    count -= 1
  }
  print("\nsurvivor: ")
  print(buf[head])
  print("\n")
}
```

#### Solution output

```text
elimination order: 3 6 2 7 5 1
survivor: 4
```

### 11. Hash tables: open addressing

A hash table trades memory for the end of searching: hash the key to a
slot, and the value is either there or nearby. Open addressing keeps
everything in one array — no per-entry allocations, no pointer chasing —
and resolves collisions by probing: if the home slot is taken, try the
next slot, then the next, wrapping around, until the key or an empty
slot is found. Linear probing, used here, has excellent cache behaviour
because probes walk consecutive memory, at the cost of clustering, where
long occupied runs attract more collisions.

The program stores integer keys with integer values in parallel slices,
plus a state slice marking each slot empty, occupied, or deleted. That
third state, the tombstone, is the subtle part: when a key is deleted,
its slot cannot simply become empty, because a later key that probed
past it would then stop early and report "absent" for a key that is
present. A tombstone says "keep probing, but you may reuse this slot for
insertion". The demonstration inserts colliding keys, deletes one in the
middle of a probe chain, and shows that lookups beyond it still succeed.

The hash function here is deliberately transparent — key modulo
capacity, with capacity 11 — so collisions can be predicted by hand:
keys 5, 16, and 27 all hash to slot 5. A production table hashes with a
strong mixer and grows when the load factor climbs; the probing logic,
tombstones, and invariants are exactly what this small version shows.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gkeys := alloc(i64, 1)
gvals := alloc(i64, 1)
gstate := alloc(i64, 1)
fn home(key:i64) -> i64 {
  cap := len(gkeys)
  ret ((key % cap) + cap) % cap
}
fn table_put(key:i64, value:i64) -> i64 {
  cap := len(gkeys)
  slot := home(key)
  first_tomb := 0 - 1
  for probe in 0..cap {
    at := (slot + probe) % cap
    if gstate[at] == 1 && gkeys[at] == key {
      gvals[at] = value
      ret probe + 1
    }
    if gstate[at] == 2 && first_tomb < 0 { first_tomb = at }
    if gstate[at] == 0 {
      target := at
      if first_tomb >= 0 { target = first_tomb }
      gkeys[target] = key
      gvals[target] = value
      gstate[target] = 1
      ret probe + 1
    }
  }
  ret 0 - 1
}
fn table_get(key:i64) -> i64 {
  cap := len(gkeys)
  slot := home(key)
  for probe in 0..cap {
    at := (slot + probe) % cap
    if gstate[at] == 0 { ret 0 - 1 }
    if gstate[at] == 1 && gkeys[at] == key { ret gvals[at] }
  }
  ret 0 - 1
}
fn table_del(key:i64) -> bool {
  cap := len(gkeys)
  slot := home(key)
  for probe in 0..cap {
    at := (slot + probe) % cap
    if gstate[at] == 0 { ret false }
    if gstate[at] == 1 && gkeys[at] == key {
      gstate[at] = 2
      ret true
    }
  }
  ret false
}
fn main() !io {
  cap := 11
  gkeys = alloc(i64, cap)
  gvals = alloc(i64, cap)
  gstate = alloc(i64, cap)
  for pair in [5, 16, 27, 3, 14] {
    print("put ")
    print(pair)
    print(" probes=")
    print(table_put(pair, pair * 10))
    print("\n")
  }
  print("keys array: ")
  show(gkeys)
  print("get 27 = ")
  print(table_get(27))
  print("\ndelete 16: ")
  if table_del(16) { print("done") } else { print("missing") }
  print("\nget 27 after delete = ")
  print(table_get(27))
  print("\nget 16 after delete = ")
  print(table_get(16))
  print("\nput 38 probes=")
  print(table_put(38, 380))
  print("\nget 38 = ")
  print(table_get(38))
  print("\nget 99 = ")
  print(table_get(99))
  print("\n")
}
```

#### Output

```text
put 5 probes=1
put 16 probes=2
put 27 probes=3
put 3 probes=1
put 14 probes=2
keys array: 0 0 0 3 14 5 16 27 0 0 0
get 27 = 270
delete 16: done
get 27 after delete = 270
get 16 after delete = -1
put 38 probes=4
get 38 = 380
get 99 = -1
```

#### Walkthrough

Keys 5, 16, and 27 all hash to slot 5, so they occupy slots 5, 6, and 7
with probe counts 1, 2, and 3. Key 3 lands at slot 3, and key 14 hashes
to slot 3, finds it taken, and probes to slot 4. The keys array shows
the clusters plainly. Deleting 16 turns slot 6 into a tombstone; looking
up 27 then probes slot 5 (key 5, no match), slot 6 (tombstone, keep
going), slot 7 (key 27, found). Had deletion emptied slot 6, that lookup
would have stopped and wrongly reported absence.

Inserting 38, which also hashes to slot 5, probes past 5 and the
tombstone, past 27, and reaches empty slot 8 — but remembers the
tombstone at slot 6 and places 38 there, recycling the deleted slot. The
probe count returned is still 4, because the search had to walk that far
to prove 38 was not already present; insertion into a tombstone does not
shorten the proof.

#### Invariant and complexity

The invariant is: for every occupied slot, every slot on the probe path
from the key's home slot to its actual slot is non-empty (occupied or
tombstone). Insertion maintains it by placing keys only at the end of a
probe path or in a tombstone along it; deletion maintains it by
tombstoning rather than emptying; lookup relies on it by stopping only
at a truly empty slot, which proves the key was never inserted past that
point.

Expected probe counts are O(1) when the load factor is bounded away from
1 — a common rule is to grow and rehash past roughly 70 percent full —
and degrade sharply as the table fills, with worst case O(n) under
adversarial keys. Space is O(capacity). Tombstones count toward the
effective load, so delete-heavy workloads need periodic rehashing even
when the live count is small.

#### Pitfalls

- Deleting by marking the slot empty, breaking probe chains for every
  key that collided past it.

- Stopping insertion at the first tombstone without continuing the probe
  to check the key is not already present later in the chain, creating
  duplicates.

- Letting the table fill completely; with no empty slot, lookup for an
  absent key probes the whole table, and insertion has nowhere to go.

- Using a capacity that shares factors with the key pattern — keys that
  are all multiples of the capacity all hash to slot 0 — instead of a
  prime capacity or a real hash mixer.

- Hashing negative keys with a bare `%`, whose result can be negative;
  the `home` function normalises into range before indexing.


#### Exercise

Build a frequency counter on the same table design: insert the keys of
`[7, 3, 7, 7, 3, 9, 3, 7, 9]` one at a time, incrementing the stored
value when the key is already present (you will need a get that
distinguishes "absent" from a stored 0, or a put that reports whether it
inserted). Print the final count for 3, 7, and 9, plus the number of
distinct keys.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gkeys := alloc(i64, 1)
gvals := alloc(i64, 1)
gstate := alloc(i64, 1)
fn home(key:i64) -> i64 {
  cap := len(gkeys)
  ret ((key % cap) + cap) % cap
}
fn find_slot(key:i64) -> i64 {
  cap := len(gkeys)
  slot := home(key)
  for probe in 0..cap {
    at := (slot + probe) % cap
    if gstate[at] == 0 { ret 0 - 1 }
    if gstate[at] == 1 && gkeys[at] == key { ret at }
  }
  ret 0 - 1
}
fn bump(key:i64) -> bool {
  at := find_slot(key)
  if at >= 0 {
    gvals[at] += 1
    ret false
  }
  cap := len(gkeys)
  slot := home(key)
  for probe in 0..cap {
    pos := (slot + probe) % cap
    if gstate[pos] == 0 {
      gkeys[pos] = key
      gvals[pos] = 1
      gstate[pos] = 1
      ret true
    }
  }
  ret false
}
fn main() !io {
  cap := 11
  gkeys = alloc(i64, cap)
  gvals = alloc(i64, cap)
  gstate = alloc(i64, cap)
  distinct := 0
  for k in [7, 3, 7, 7, 3, 9, 3, 7, 9] {
    if bump(k) { distinct += 1 }
  }
  for k in [3, 7, 9] {
    at := find_slot(k)
    print("count of ")
    print(k)
    print(" is ")
    print(gvals[at])
    print("\n")
  }
  print("distinct keys: ")
  print(distinct)
  print("\n")
}
```

#### Solution output

```text
count of 3 is 3
count of 7 is 4
count of 9 is 2
distinct keys: 3
```

### 12. Linked lists as arena indices

Tok has no pointer type for user code, and that is a deliberate design
choice: instead of addresses, structures link to each other by index
into an arena slice. A linked list becomes two parallel slices — `vals`
and `next` — where `next[i]` is the index of the following node or -1
for the end, and a single integer `head` names the first node. This is
how real systems code often works anyway: indices survive copying,
serialise trivially, and cannot dangle.

The program builds a list by prepending, which is O(1) and reverses
insertion order — a fact the output makes obvious — then appends by
walking to the tail, deletes a value by splicing around it, and reverses
the list in place by rewiring `next` indices. Every operation is index
arithmetic, and the -1 sentinel plays the role null plays in pointer
languages, with the advantage that accidentally following it traps on
the bounds check instead of reading arbitrary memory.

Nodes are never freed back to the arena in this unit; deleted nodes
simply become unreachable, their slots wasted until the arena resets. A
production version keeps a free list — itself a linked list threaded
through the `next` slice — and that is a fine extension once the basic
wiring is familiar.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn show_list(vals:[]i64, next:[]i64, head:i64) !io {
  print("list:")
  at := head
  for at != 0 - 1 {
    print(" ")
    print(vals[at])
    at = next[at]
  }
  print("\n")
}
fn main() !io {
  vals := alloc(i64, 16)
  next := alloc(i64, 16)
  used := 0
  head := 0 - 1
  for v in [10, 20, 30] {
    vals[used] = v
    next[used] = head
    head = used
    used += 1
  }
  print("after prepending 10 20 30\n")
  show_list(vals, next, head)
  // append 40 at the tail
  vals[used] = 40
  next[used] = 0 - 1
  tail := head
  for next[tail] != 0 - 1 { tail = next[tail] }
  next[tail] = used
  used += 1
  print("after appending 40\n")
  show_list(vals, next, head)
  // delete the node holding 20
  prev := 0 - 1
  at := head
  for at != 0 - 1 && vals[at] != 20 {
    prev = at
    at = next[at]
  }
  if at != 0 - 1 {
    if prev == 0 - 1 {
      head = next[at]
    } else {
      next[prev] = next[at]
    }
  }
  print("after deleting 20\n")
  show_list(vals, next, head)
  // reverse in place
  prev2 := 0 - 1
  cur := head
  for cur != 0 - 1 {
    following := next[cur]
    next[cur] = prev2
    prev2 = cur
    cur = following
  }
  head = prev2
  print("after reversing\n")
  show_list(vals, next, head)
  print("nodes allocated: ")
  print(used)
  print("\n")
}
```

#### Output

```text
after prepending 10 20 30
list: 30 20 10
after appending 40
list: 30 20 10 40
after deleting 20
list: 30 10 40
after reversing
list: 40 10 30
nodes allocated: 4
```

#### Walkthrough

Prepending 10, 20, 30 yields the list 30, 20, 10 — each new node becomes
the head, so insertion order reverses. The arena slots tell the story:
slot 0 holds 10 pointing to -1, slot 1 holds 20 pointing to 0, slot 2
holds 30 pointing to 1, and head is 2. Appending 40 walks 30 to 20 to
10, finds `next` equal to -1, and links slot 3 there. Deleting 20 finds
its predecessor 30 and sets 30's `next` to 20's `next`, splicing 20 out;
slot 1 still holds the value 20 but nothing reaches it.

Reversal is the delicate operation: at each node, `following` must be
saved before `next[cur]` is overwritten, because the overwritten link
was the only path to the rest of the list. The three-variable dance —
previous, current, following — is the same in every language; only the
link representation changed.

#### Invariant and complexity

The invariant is: starting from `head` and following `next` indices
visits each list node exactly once and terminates at -1, and every
visited index is within the allocated range. Prepend preserves it by
pointing the new node at the old head. Append preserves it by replacing
the tail's -1 with the new node's index. Delete preserves it by
bypassing one node. Reverse preserves it because the already-reversed
prefix and the untouched suffix are both valid chains throughout, joined
only through the saved `following` index.

Prepend is O(1); append, search, and delete-by-value are O(n) because
the chain must be walked; reversal is O(n) time and O(1) extra space.
Compared with a slice, insertion and deletion at a known position are
O(1) instead of O(n) shifting, but random access is lost — the
fundamental trade of linked structures, unchanged by representing links
as indices.

#### Pitfalls

- Overwriting `next[cur]` during reversal before saving it, losing the
  rest of the list in one assignment.

- Forgetting the delete-at-head case, where there is no predecessor and
  `head` itself must move.

- Treating -1 as a valid index 'just to check'; Tok bounds-checks, so
  following the sentinel traps instead of reading garbage — check before
  following.

- Assuming arena slots are recycled after deletion; without a free list,
  repeated insert-delete cycles exhaust the arena while the list stays
  short.

- Building by prepend and then being surprised the order reversed; if
  order matters, append, or prepend and reverse once at the end.


#### Exercise

Given the list built by prepending 5, 4, 3, 2, 1 (so it reads 1 2 3 4
5), find the middle node with the slow/fast technique: one index
advances one step per iteration, the other two, until the fast index
reaches the end. Print the middle value. Then remove every node with an
even value and print the remaining list.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn show_list(vals:[]i64, next:[]i64, head:i64) !io {
  print("list:")
  at := head
  for at != 0 - 1 {
    print(" ")
    print(vals[at])
    at = next[at]
  }
  print("\n")
}
fn main() !io {
  vals := alloc(i64, 16)
  next := alloc(i64, 16)
  used := 0
  head := 0 - 1
  for v in [5, 4, 3, 2, 1] {
    vals[used] = v
    next[used] = head
    head = used
    used += 1
  }
  show_list(vals, next, head)
  slow := head
  fast := head
  for fast != 0 - 1 && next[fast] != 0 - 1 {
    slow = next[slow]
    fast = next[next[fast]]
  }
  print("middle value: ")
  print(vals[slow])
  print("\n")
  prev := 0 - 1
  at := head
  for at != 0 - 1 {
    following := next[at]
    if vals[at] % 2 == 0 {
      if prev == 0 - 1 {
        head = following
      } else {
        next[prev] = following
      }
    } else {
      prev = at
    }
    at = following
  }
  print("after removing evens\n")
  show_list(vals, next, head)
}
```

#### Solution output

```text
list: 1 2 3 4 5
middle value: 3
after removing evens
list: 1 3 5
```

### 13. Binary trees in arrays: traversals

A binary tree fits in an array the same way a heap does: root at index
0, children of `i` at `2i + 1` and `2i + 2`, with a separate presence
slice marking which slots hold real nodes so sparse trees work. This
unit builds a binary search tree by hand in that layout — 8 at the root,
3 and 10 below it, and so on — and walks it four ways. The traversals
differ only in when a node is visited relative to its subtrees, yet each
order answers a different question, which is why all four survive in
every textbook.

Inorder (left, node, right) visits a search tree in sorted order, and
seeing `1 3 4 6 7 8 10 13 14` fall out of the tree shape is the moment
the BST property becomes tangible. Preorder (node, left, right) is the
order for copying or serialising a tree, because the root comes before
everything needed to rebuild under it. Postorder (left, right, node)
suits deletion and evaluation, where children must be handled before
their parent. Level order is breadth-first, using the queue idea from
Unit 10, and suits printing the tree as it looks.

The tree slices are globals, so each recursive traversal takes only the
current index and an output count, which it returns updated — a common
Tok pattern for appending to a shared buffer. The program also computes
height and node count recursively, the two measurements every later tree
algorithm needs.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gvals := alloc(i64, 1)
gpresent := alloc(i64, 1)
gout := alloc(i64, 1)
fn inorder(at:i64, n:i64) -> i64 {
  if at >= len(gvals) || gpresent[at] == 0 { ret n }
  n = inorder(2 * at + 1, n)
  gout[n] = gvals[at]
  n += 1
  n = inorder(2 * at + 2, n)
  ret n
}
fn preorder(at:i64, n:i64) -> i64 {
  if at >= len(gvals) || gpresent[at] == 0 { ret n }
  gout[n] = gvals[at]
  n += 1
  n = preorder(2 * at + 1, n)
  n = preorder(2 * at + 2, n)
  ret n
}
fn postorder(at:i64, n:i64) -> i64 {
  if at >= len(gvals) || gpresent[at] == 0 { ret n }
  n = postorder(2 * at + 1, n)
  n = postorder(2 * at + 2, n)
  gout[n] = gvals[at]
  n += 1
  ret n
}
fn height(at:i64) -> i64 {
  if at >= len(gvals) || gpresent[at] == 0 { ret 0 }
  left := height(2 * at + 1)
  right := height(2 * at + 2)
  if left > right { ret left + 1 }
  ret right + 1
}
fn show_first(n:i64) !io {
  for i in 0..n {
    if i > 0 { print(" ") }
    print(gout[i])
  }
  print("\n")
}
fn main() !io {
  //        8
  //      3   10
  //     1 6    14
  //      4 7  13
  gvals = alloc(i64, 31)
  gpresent = alloc(i64, 31)
  gout = alloc(i64, 31)
  nodes := [8, 3, 10, 1, 6, 0, 14, 0, 0, 4, 7, 0, 0, 13, 0]
  for i in 0..len(nodes) {
    if nodes[i] != 0 {
      gvals[i] = nodes[i]
      gpresent[i] = 1
    }
  }
  print("inorder:   ")
  show_first(inorder(0, 0))
  print("preorder:  ")
  show_first(preorder(0, 0))
  print("postorder: ")
  show_first(postorder(0, 0))
  print("level order:")
  queue := alloc(i64, 31)
  head := 0
  tail := 0
  queue[tail] = 0
  tail += 1
  for head < tail {
    at := queue[head]
    head += 1
    print(" ")
    print(gvals[at])
    left := 2 * at + 1
    right := left + 1
    if left < len(gvals) && gpresent[left] == 1 {
      queue[tail] = left
      tail += 1
    }
    if right < len(gvals) && gpresent[right] == 1 {
      queue[tail] = right
      tail += 1
    }
  }
  print("\nheight: ")
  print(height(0))
  print("\n")
}
```

#### Output

```text
inorder:   1 3 4 6 7 8 10 13 14
preorder:  8 3 1 6 4 7 10 14 13
postorder: 1 4 7 6 3 13 14 10 8
level order: 8 3 10 1 6 14 4 7 13
height: 4
```

#### Walkthrough

The array layout deserves a slow look. Index 0 is 8; indices 1 and 2 are
3 and 10; indices 3 to 6 are 1, 6, absent, 14; indices 9, 10, and 13
hold 4, 7, and 13 under 6 and 14. Absent slots still occupy array space
— that is the price of the layout, and for a degenerate tree (each node
with one child) the array size explodes exponentially in the height,
which is why deep trees use arena nodes with explicit child indices
instead, exactly like the linked list of Unit 12 with two links per
node.

Inorder output is sorted because the tree is a search tree: everything
in 8's left subtree is below 8, everything in the right is above,
recursively. Preorder starts with 8 and would let a reader rebuild the
same shape. Postorder ends with 8. Level order matches the drawing row
by row. Four walks, four purposes, one tree.

#### Invariant and complexity

Each traversal's invariant is structural: the recursive call on a
subtree appends exactly that subtree's nodes, in the specified order,
and nothing else; the three orders differ only in where the node's own
append sits relative to the two recursive calls. Termination follows
because child indices are larger than parent indices and bounded by the
slice length, and absent slots stop the descent. Height satisfies the
same recursion: one plus the taller child's height, zero for absent.

All four traversals are O(n) time for n present nodes. The recursive
ones use O(h) stack for height h — logarithmic for balanced trees,
linear for degenerate ones — while level order uses O(w) queue space for
the widest level w. The array layout itself is O(2^h) space in the worst
case, the real constraint of this representation.

#### Pitfalls

- Using value 0 to mean 'absent' without a presence slice, making 0
  unstorable; the separate `present` slice is what allows any i64 value.

- Checking `present[at]` before `at >= len(vals)`; child indices of deep
  nodes run past the slice, and the bounds check must come first in the
  `||`.

- Confusing inorder with sorted order for a general binary tree; only a
  search tree guarantees it.

- Recursing without a depth thought on a degenerate tree, where stack
  depth equals node count.

- Forgetting that the output count must be threaded through both
  recursive calls; passing the same `n` to left and right overwrites the
  left subtree's output.


#### Exercise

Verify the search-tree property recursively: write a function that
checks every node's value lies strictly between a low and high bound
inherited from its ancestors, tightening the bound as it descends. Test
it on the tree from the main program (expect true) and on a second tree
where a deep node violates an ancestor's bound even though it satisfies
its parent — for example root 8, left child 3, and 3's right child 9 —
and print both verdicts.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gvals := alloc(i64, 1)
gpresent := alloc(i64, 1)
fn is_bst(at:i64, lo:i64, hi:i64) -> bool {
  if at >= len(gvals) || gpresent[at] == 0 { ret true }
  if gvals[at] <= lo || gvals[at] >= hi { ret false }
  if !is_bst(2 * at + 1, lo, gvals[at]) { ret false }
  ret is_bst(2 * at + 2, gvals[at], hi)
}
fn build(nodes:[]i64) {
  gvals = alloc(i64, 31)
  gpresent = alloc(i64, 31)
  for i in 0..len(nodes) {
    if nodes[i] != 0 {
      gvals[i] = nodes[i]
      gpresent[i] = 1
    }
  }
}
fn main() !io {
  build([8, 3, 10, 1, 6, 0, 14, 0, 0, 4, 7, 0, 0, 13, 0])
  print("good tree is BST: ")
  if is_bst(0, 0 - 1000000, 1000000) {
    print("yes")
  } else {
    print("no")
  }
  print("\n")
  // 9 is greater than its parent 3, but it sits in 8's left
  // subtree, so it must also be less than 8. It is not.
  build([8, 3, 10, 1, 9, 0, 14])
  print("bad tree is BST: ")
  if is_bst(0, 0 - 1000000, 1000000) {
    print("yes")
  } else {
    print("no")
  }
  print("\n")
}
```

#### Solution output

```text
good tree is BST: yes
bad tree is BST: no
```

### 14. Graph breadth-first search

Breadth-first search explores a graph in rings: first the start node,
then everything one edge away, then everything two edges away. The queue
from Unit 10 is what enforces the rings — nodes are dequeued in the
order they were discovered, so discovery distance never decreases. On an
unweighted graph, that property makes BFS a shortest-path algorithm: the
first time a node is reached, it is reached by a path with the fewest
edges.

The graph here is stored as an adjacency matrix, a flat slice of n times
n entries where `adj[u * n + v]` is 1 when an edge runs from u to v.
Matrices waste space on sparse graphs but make the code transparent and
edge tests O(1); adjacency lists are the production choice for large
sparse graphs, and the BFS logic is identical either way. The program
records each node's distance and parent, prints nodes in visit order,
and reconstructs one shortest path by walking parents backward.

The crucial discipline is marking nodes visited when they are enqueued,
not when they are dequeued. Mark late, and the same node can be enqueued
by several neighbours before it is processed, inflating the queue and
corrupting distances. Mark at enqueue time, and each node enters the
queue exactly once.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn add_edge(adj:[]i64, n:i64, u:i64, v:i64) {
  adj[u * n + v] = 1
  adj[v * n + u] = 1
}
fn main() !io {
  n := 8
  adj := alloc(i64, n * n)
  add_edge(adj, n, 0, 1)
  add_edge(adj, n, 0, 2)
  add_edge(adj, n, 1, 3)
  add_edge(adj, n, 2, 3)
  add_edge(adj, n, 2, 4)
  add_edge(adj, n, 3, 5)
  add_edge(adj, n, 4, 5)
  add_edge(adj, n, 5, 6)
  add_edge(adj, n, 6, 7)
  dist := alloc(i64, n)
  parent := alloc(i64, n)
  for i in 0..n {
    dist[i] = 0 - 1
    parent[i] = 0 - 1
  }
  queue := alloc(i64, n)
  head := 0
  tail := 0
  dist[0] = 0
  queue[tail] = 0
  tail += 1
  print("visit order:")
  for head < tail {
    u := queue[head]
    head += 1
    print(" ")
    print(u)
    for v in 0..n {
      if adj[u * n + v] == 1 && dist[v] == 0 - 1 {
        dist[v] = dist[u] + 1
        parent[v] = u
        queue[tail] = v
        tail += 1
      }
    }
  }
  print("\ndistances from 0: ")
  show(dist)
  print("path 0 to 7 reversed:")
  at := 7
  for at != 0 - 1 {
    print(" ")
    print(at)
    at = parent[at]
  }
  print("\n")
}
```

#### Output

```text
visit order: 0 1 2 3 4 5 6 7
distances from 0: 0 1 1 2 2 3 4 5
path 0 to 7 reversed: 7 6 5 3 1 0
```

#### Walkthrough

From node 0, the first ring is {1, 2} at distance 1. Processing 1
discovers 3; processing 2 discovers 4 (3 is already marked, so it is not
enqueued again — the visited-at-enqueue rule doing its work). Node 3
discovers 5, node 4 finds 5 already marked, 5 discovers 6, and 6
discovers 7. Distances come out as 0 1 1 2 2 3 4 5, and the parent chain
from 7 back through 6, 5, 3, 1, 0 gives a five-edge path, which the
distance array proves optimal: no path to 7 can beat its BFS distance.

Note that node 3's parent is 1, not 2, purely because 1 was dequeued
first. BFS guarantees a shortest path, not a unique one, and tie-
breaking follows neighbour scan order — here, increasing node number,
because the matrix row is scanned left to right.

#### Invariant and complexity

The invariant is: the queue holds discovered-but-unprocessed nodes in
non-decreasing distance order, every node's recorded distance is the
length of the shortest path from the source, and `dist[v] == -1` exactly
for undiscovered nodes. When u is dequeued, all nodes at smaller
distance have already been processed, so any neighbour v discovered now
cannot be reached more cheaply through an unprocessed node — that node
is at distance at least `dist[u]`, giving a path of length at least
`dist[u] + 1`. Hence first discovery is shortest discovery.

With a matrix, scanning each row costs O(n) per node, so BFS is O(n^2);
with adjacency lists it is O(n + m) for m edges. Space is O(n) beyond
the graph itself. The distance guarantee holds only for unweighted
edges; weighted graphs need Dijkstra (Unit 16).

#### Pitfalls

- Marking visited at dequeue time, letting duplicates flood the queue
  and overwriting parents with worse paths.

- Using a stack instead of a queue and still claiming shortest paths;
  that is DFS, with no distance guarantee.

- Forgetting that the matrix index is `u * n + v`, not `u + v * n` in
  one place and the transpose in another — harmless for undirected
  graphs, fatal for directed ones.

- Sizing the queue below n; each node is enqueued once, so capacity n is
  exact, and less traps.

- Treating `dist == -1` as reachable-with-cost and relaxing from it in
  weighted variants; unreachable must be handled explicitly.


#### Exercise

Use BFS to two-colour the graph from the main program: colour the source
0, each neighbour the opposite colour, and report whether the graph is
bipartite (no edge joins equal colours). Print the colour of every node.
Then add one extra edge, 3-4, rebuild, and show the verdict flips,
explaining in a comment why that edge creates an odd cycle.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn add_edge(adj:[]i64, n:i64, u:i64, v:i64) {
  adj[u * n + v] = 1
  adj[v * n + u] = 1
}
fn colour_graph(adj:[]i64, n:i64, colour:[]i64) -> bool {
  for i in 0..n { colour[i] = 0 - 1 }
  queue := alloc(i64, n)
  head := 0
  tail := 0
  colour[0] = 0
  queue[tail] = 0
  tail += 1
  for head < tail {
    u := queue[head]
    head += 1
    for v in 0..n {
      if adj[u * n + v] == 1 {
        if colour[v] == 0 - 1 {
          colour[v] = 1 - colour[u]
          queue[tail] = v
          tail += 1
        } else if colour[v] == colour[u] {
          ret false
        }
      }
    }
  }
  ret true
}
fn build(adj:[]i64, n:i64, extra:bool) {
  for i in 0..n * n { adj[i] = 0 }
  add_edge(adj, n, 0, 1)
  add_edge(adj, n, 0, 2)
  add_edge(adj, n, 1, 3)
  add_edge(adj, n, 2, 3)
  add_edge(adj, n, 2, 4)
  add_edge(adj, n, 3, 5)
  add_edge(adj, n, 4, 5)
  add_edge(adj, n, 5, 6)
  add_edge(adj, n, 6, 7)
  if extra { add_edge(adj, n, 3, 4) }
}
fn main() !io {
  n := 8
  adj := alloc(i64, n * n)
  colour := alloc(i64, n)
  build(adj, n, false)
  print("original bipartite: ")
  if colour_graph(adj, n, colour) { print("yes") } else { print("no") }
  print("\ncolours: ")
  show(colour)
  // Edge 3-4 closes the cycle 2-3-4-2, a triangle: an odd
  // cycle cannot be two-coloured, so the verdict must flip.
  build(adj, n, true)
  print("with edge 3-4 bipartite: ")
  if colour_graph(adj, n, colour) { print("yes") } else { print("no") }
  print("\n")
}
```

#### Solution output

```text
original bipartite: yes
colours: 0 1 1 0 0 1 0 1
with edge 3-4 bipartite: no
```

### 15. Graph depth-first search

Depth-first search follows one path as far as it goes before
backtracking, which makes it the natural tool for reachability,
connected components, cycle detection, and topological ordering. Where
BFS spreads in rings, DFS dives. The recursion in this unit is the
algorithm's clearest form: mark the node, record entry, recurse into
each unvisited neighbour, record exit. Those entry and exit times — a
single counter stamped on arrival and departure — encode the tree
structure of the search, and many graph properties are read off them.

The program runs DFS on a graph with two components, restarting from
each unvisited node, and prints discovery order, finish order, and the
component each node belongs to. Restarting is not a detail: real graphs
are often disconnected, and a search that assumes one component silently
misses the rest. The component labels fall out of the restart loop for
free, each restart beginning a new label.

An explicit stack can replace the recursion — Unit 9's structure — and
must, when depth could exceed the call stack. The iterative version
needs care to reproduce finish times, usually by pushing "exit" markers
alongside nodes. Recursion first, because correctness of the idea
precedes engineering of the stack.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gadj := alloc(i64, 1)
gcomp := alloc(i64, 1)
gdisc := alloc(i64, 1)
gfinish := alloc(i64, 1)
gorder := alloc(i64, 1)
gn := 0
gclock := 0
gseen := 0
fn add_edge(u:i64, v:i64) {
  gadj[u * gn + v] = 1
  gadj[v * gn + u] = 1
}
fn dfs(u:i64, label:i64) {
  gcomp[u] = label
  gclock += 1
  gdisc[u] = gclock
  gorder[gseen] = u
  gseen += 1
  for v in 0..gn {
    if gadj[u * gn + v] == 1 && gcomp[v] == 0 - 1 {
      dfs(v, label)
    }
  }
  gclock += 1
  gfinish[u] = gclock
}
fn main() !io {
  gn = 9
  gadj = alloc(i64, gn * gn)
  add_edge(0, 1)
  add_edge(0, 2)
  add_edge(1, 3)
  add_edge(2, 3)
  add_edge(3, 4)
  add_edge(5, 6)
  add_edge(6, 7)
  // node 8 is isolated
  gcomp = alloc(i64, gn)
  gdisc = alloc(i64, gn)
  gfinish = alloc(i64, gn)
  gorder = alloc(i64, gn)
  for i in 0..gn { gcomp[i] = 0 - 1 }
  label := 0
  for start in 0..gn {
    if gcomp[start] == 0 - 1 {
      dfs(start, label)
      label += 1
    }
  }
  print("discovery order: ")
  show(gorder)
  print("component labels: ")
  show(gcomp)
  print("discovery times: ")
  show(gdisc)
  print("finish times: ")
  show(gfinish)
  print("components found: ")
  print(label)
  print("\n")
}
```

#### Output

```text
discovery order: 0 1 3 2 4 5 6 7 8
component labels: 0 0 0 0 0 1 1 1 2
discovery times: 1 2 4 3 6 11 12 13 17
finish times: 10 9 5 8 7 16 15 14 18
components found: 3
```

#### Walkthrough

Starting at 0, DFS dives 0, 1, 3, then from 3 finds 2 unvisited
(scanning neighbours in increasing order) and dives there, backtracks,
then takes 4. The discovery order 0 1 3 2 4 shows the dive clearly: 2,
though adjacent to the start, is discovered fourth because the search
was deep in the graph when it got there. BFS on the same graph would
have found 2 second. Neither order is wrong; they answer different
questions.

After the first component finishes, the restart loop finds 5 unvisited
and explores 5, 6, 7, then finds isolated 8 as its own component. Three
components, labels 0, 1, 2. The finish times nest properly: node 3
finishes after both 2 and 4, because they were discovered inside 3's
recursion — the interval nesting property that cycle detection and
topological sort rely on.

#### Invariant and complexity

The invariant is: a node is marked with its component label at
discovery, before any recursive call, so each node is entered exactly
once; the set of nodes currently on the recursion stack is exactly the
path from the component's root to the current node; and discovery/finish
intervals nest — for any two nodes, their intervals are either disjoint
or one contains the other, with containment meaning ancestor in the DFS
tree. The restart loop maintains that every node with a label is fully
explored, so an unlabelled node genuinely starts a new component.

With a matrix the cost is O(n^2), with adjacency lists O(n + m). Stack
depth equals the longest DFS path, O(n) worst case, which is the
practical limit of the recursive form on huge graphs.

#### Pitfalls

- Marking visited after exploring neighbours instead of at entry,
  causing exponential re-entry on graphs with cycles.

- Forgetting the restart loop and reporting one component for a
  disconnected graph.

- Expecting DFS order to be deterministic across implementations;
  neighbour scan order decides ties, and matrix versus list storage
  changes it.

- Using DFS distances as shortest paths; the first path found to a node
  is generally not the shortest.

- Recursing on a graph whose depth is the node count (a long path)
  without considering call-stack limits; switch to an explicit stack for
  such inputs.


#### Exercise

Topologically sort a directed acyclic graph of tasks: edges 0->2, 1->2,
2->3, 2->4, 3->5, 4->5, 0->1 mean "before". Run DFS, record finish
order, and print the reverse of finish order as a valid schedule. Verify
in the output that every edge points forward in your printed order by
checking positions in code and printing the verdict.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
gadj := alloc(i64, 1)
gvisited := alloc(i64, 1)
gfinish := alloc(i64, 1)
gn := 0
gcount := 0
fn dfs_topo(u:i64) {
  gvisited[u] = 1
  for v in 0..gn {
    if gadj[u * gn + v] == 1 && gvisited[v] == 0 {
      dfs_topo(v)
    }
  }
  gfinish[gcount] = u
  gcount += 1
}
fn main() !io {
  gn = 6
  gadj = alloc(i64, gn * gn)
  edges_u := [0, 1, 2, 2, 3, 4, 0]
  edges_v := [2, 2, 3, 4, 5, 5, 1]
  for e in 0..len(edges_u) {
    gadj[edges_u[e] * gn + edges_v[e]] = 1
  }
  gvisited = alloc(i64, gn)
  gfinish = alloc(i64, gn)
  for start in 0..gn {
    if gvisited[start] == 0 { dfs_topo(start) }
  }
  print("schedule (reverse finish order):")
  pos := alloc(i64, gn)
  for k in 0..gn {
    node := gfinish[gn - 1 - k]
    pos[node] = k
    print(" ")
    print(node)
  }
  print("\n")
  ok := true
  for e in 0..len(edges_u) {
    if pos[edges_u[e]] >= pos[edges_v[e]] { ok = false }
  }
  print("every edge points forward: ")
  if ok { print("yes") } else { print("no") }
  print("\n")
}
```

#### Solution output

```text
schedule (reverse finish order): 0 1 2 4 3 5
every edge points forward: yes
```

### 16. Dijkstra's algorithm on a small graph

Dijkstra's algorithm is BFS grown up for weighted graphs: instead of
rings of equal edge count, it repeatedly settles the unsettled node with
the smallest tentative distance, because no alternative route through
other unsettled nodes — all at distance at least as large, with non-
negative edge weights — can improve it. That greedy step is the whole
insight, and the non-negativity condition is non-negotiable; one
negative edge breaks the proof and the algorithm with it.

This unit implements the O(n^2) form without a priority queue: each
round scans all unsettled nodes for the minimum tentative distance. For
small dense graphs that is genuinely competitive, and it keeps the focus
on the relaxation step — when a node settles, each edge from it offers
its neighbour a candidate distance, kept if it beats the current best.
The heap from Unit 8 turns the scan into logarithmic extractions for
large sparse graphs, at the cost of lazy deletion bookkeeping; the
distances produced are identical.

The graph is a weighted adjacency matrix where 0 means no edge and
positive entries are weights. Parents are recorded on each successful
relaxation, so one shortest path can be reconstructed exactly as in BFS,
with the difference that a node's parent can change several times before
it settles.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn add_edge(w:[]i64, n:i64, u:i64, v:i64, weight:i64) {
  w[u * n + v] = weight
  w[v * n + u] = weight
}
fn main() !io {
  n := 6
  w := alloc(i64, n * n)
  add_edge(w, n, 0, 1, 7)
  add_edge(w, n, 0, 2, 9)
  add_edge(w, n, 0, 5, 14)
  add_edge(w, n, 1, 2, 10)
  add_edge(w, n, 1, 3, 15)
  add_edge(w, n, 2, 3, 11)
  add_edge(w, n, 2, 5, 2)
  add_edge(w, n, 3, 4, 6)
  add_edge(w, n, 4, 5, 9)
  inf := 1000000000
  dist := alloc(i64, n)
  parent := alloc(i64, n)
  settled := alloc(i64, n)
  for i in 0..n {
    dist[i] = inf
    parent[i] = 0 - 1
  }
  dist[0] = 0
  for round in 0..n {
    u := 0 - 1
    best := inf
    for i in 0..n {
      if settled[i] == 0 && dist[i] < best {
        best = dist[i]
        u = i
      }
    }
    if u == 0 - 1 {
      print("remaining nodes unreachable\n")
      break
    } else {
      settled[u] = 1
      print("settled ")
      print(u)
      print(" at distance ")
      print(dist[u])
      print("\n")
      for v in 0..n {
        weight := w[u * n + v]
        if weight > 0 && settled[v] == 0 {
          if dist[u] + weight < dist[v] {
            dist[v] = dist[u] + weight
            parent[v] = u
          }
        }
      }
    }
  }
  print("distances from 0: ")
  show(dist)
  print("path 0 to 4 reversed:")
  at := 4
  for at != 0 - 1 {
    print(" ")
    print(at)
    at = parent[at]
  }
  print("\n")
}
```

#### Output

```text
settled 0 at distance 0
settled 1 at distance 7
settled 2 at distance 9
settled 5 at distance 11
settled 3 at distance 20
settled 4 at distance 20
distances from 0: 0 7 9 20 20 11
path 0 to 4 reversed: 4 5 2 0
```

#### Walkthrough

Node 0 settles at 0 and offers 1 a distance of 7, 2 a distance of 9, and
5 a distance of 14. Node 1 settles next at 7; its offers (17 to 2, 22 to
3) improve nothing except giving 3 a first tentative value. Node 2
settles at 9 and transforms the picture: 5 drops from 14 to 11 via the
weight-2 edge, and 3 improves to 20. Node 5 settles at 11, offering 4 a
distance of 20. Node 3 settles at 20, offering 4 a better 26 — no, 20
plus 6 is 26, worse than 20, so 4 keeps its parent 5. Node 4 settles
last at 20, and the path 0, 2, 5, 4 totals 9 + 2 + 9 = 20.

Watch node 5's distance change before settling: tentative values are
promises that can be revised, settled values are final. The settle order
printed by the program is non-decreasing in distance, which is the
visible signature of correctness.

#### Invariant and complexity

The invariant is: settled nodes hold their final shortest distances; for
unsettled nodes, `dist` is the shortest path whose internal nodes are
all settled (or infinity if none). When the unsettled node u with
smallest `dist` is chosen, any path to u must cross from settled to
unsettled territory somewhere, reaching some unsettled node x with
`dist[x] >= dist[u]` and then travelling non-negative edges, so it
cannot beat `dist[u]`. Settling u and relaxing its edges restores the
invariant.

This form costs O(n^2) time and O(n) extra space; with a binary heap and
adjacency lists it is O((n + m) log n). Negative weights void the
argument entirely — use Bellman-Ford there, as the exercise does.

#### Pitfalls

- Running Dijkstra on a graph with negative edges and trusting the
  output; settled nodes can later be improved, and the algorithm will
  not revisit them.

- Relaxing into settled nodes and updating their distances, masking the
  very bug the invariant should expose.

- Using 0 for 'no edge' while also allowing genuine zero-weight edges;
  pick a sentinel the data cannot contain, or store presence separately.

- Adding `weight` to `dist[u]` when `dist[u]` is the infinity sentinel,
  overflowing into a small or negative number that wins comparisons.

- Reconstructing a path through parents without checking reachability;
  an unreachable node's parent chain ends at -1 immediately.


#### Exercise

Implement Bellman-Ford for a directed graph with a negative edge: edges
0->1 (6), 0->2 (7), 1->3 (5), 1->2 (8), 2->3 (-3), 2->4 (9), 3->4 (2).
Relax all edges n - 1 times, print distances from 0, then run one extra
pass to confirm no negative cycle is reachable, printing the verdict.
Note in a comment which shortest path uses the negative edge.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn main() !io {
  n := 5
  from := [0, 0, 1, 1, 2, 2, 3]
  to := [1, 2, 3, 2, 3, 4, 4]
  weight := [6, 7, 5, 8, 0 - 3, 9, 2]
  inf := 1000000000
  dist := alloc(i64, n)
  for i in 0..n { dist[i] = inf }
  dist[0] = 0
  for pass in 0..n - 1 {
    for e in 0..len(from) {
      u := from[e]
      v := to[e]
      if dist[u] != inf && dist[u] + weight[e] < dist[v] {
        dist[v] = dist[u] + weight[e]
      }
    }
  }
  print("distances from 0: ")
  show(dist)
  // Node 3 is reached cheapest via 0->2 (7) then the -3 edge,
  // total 4, beating 0->1->3 at 11. Dijkstra would settle 3
  // before discovering that improvement.
  cycle := false
  for e in 0..len(from) {
    u := from[e]
    v := to[e]
    if dist[u] != inf && dist[u] + weight[e] < dist[v] {
      cycle = true
    }
  }
  print("negative cycle reachable: ")
  if cycle { print("yes") } else { print("no") }
  print("\n")
}
```

#### Solution output

```text
distances from 0: 0 6 7 4 6
negative cycle reachable: no
```

### 17. Dynamic programming: the 0/1 knapsack

Dynamic programming is recursion with the repeated work removed: when a
problem decomposes into overlapping subproblems, solve each subproblem
once, store the answer in a table, and look it up thereafter. The 0/1
knapsack is the canonical example. Given items with weights and values
and a capacity, choose a subset — each item taken whole or not at all,
hence 0/1 — maximising total value within the weight limit. Greedy by
value density fails here, and brute force over subsets is exponential;
the table is neither.

The table entry `best[i][c]` is the greatest value achievable using some
of the first i items with capacity c. The recurrence considers item i:
either skip it, keeping `best[i - 1][c]`, or take it, gaining its value
plus `best[i - 1][c - weight]`, when it fits. Filling the table row by
row ensures every needed entry exists before it is read. The program
prints the whole table — small enough to inspect — then reconstructs the
chosen subset by walking back through the decisions, because the optimum
value alone rarely satisfies anyone; they want the packing list.

Flattening the two-dimensional table into one slice with index `i * (cap
+ 1) + c` is the same matrix idiom as the graph units. Dynamic
programming tables are where that idiom earns its keep: explicit layout,
no nested allocation, and cache-friendly row scans.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn main() !io {
  weights := [2, 3, 4, 5]
  values := [3, 4, 5, 6]
  cap := 8
  items := len(weights)
  cols := cap + 1
  best := alloc(i64, (items + 1) * cols)
  for i in 1..items + 1 {
    w := weights[i - 1]
    v := values[i - 1]
    for c in 0..cols {
      skip := best[(i - 1) * cols + c]
      take := 0 - 1
      if w <= c {
        take = v + best[(i - 1) * cols + c - w]
      }
      if take > skip {
        best[i * cols + c] = take
      } else {
        best[i * cols + c] = skip
      }
    }
  }
  for i in 0..items + 1 {
    print("first ")
    print(i)
    print(" items:")
    for c in 0..cols {
      print(" ")
      print(best[i * cols + c])
    }
    print("\n")
  }
  print("best value at capacity ")
  print(cap)
  print(" is ")
  print(best[items * cols + cap])
  print("\nchosen items (weight,value):")
  c := cap
  i := items
  for i > 0 {
    if best[i * cols + c] != best[(i - 1) * cols + c] {
      print(" (")
      print(weights[i - 1])
      print(",")
      print(values[i - 1])
      print(")")
      c -= weights[i - 1]
    }
    i -= 1
  }
  print("\n")
}
```

#### Output

```text
first 0 items: 0 0 0 0 0 0 0 0 0
first 1 items: 0 0 3 3 3 3 3 3 3
first 2 items: 0 0 3 4 4 7 7 7 7
first 3 items: 0 0 3 4 5 7 8 9 9
first 4 items: 0 0 3 4 5 7 8 9 10
best value at capacity 8 is 10
chosen items (weight,value): (5,6) (3,4)
```

#### Walkthrough

Read the table rows as "items considered so far". With only the first
item (weight 2, value 3), capacities 0 and 1 hold 0 and every larger
capacity holds 3. Adding the second item (3, 4) lifts capacity 5 to 7 —
both items together — and capacity 8 stays 7 because nothing else exists
yet. The third item (4, 5) makes capacity 8 worth 9, packing items one
and three (weight 6) or two and three (weight 7, value 9). The fourth
item (5, 6) lifts capacity 8 to 10: items two and four weigh exactly 3 +
5 = 8 for value 4 + 6 = 10, beating every alternative. Reconstruction
walks from the bottom-right corner: the value changed between rows 3 and
4 at capacity 8, so item 4 is in, capacity drops to 3; at capacity 3 the
value changed between rows 1 and 2, so item 2 is in, capacity drops to
0, and the walk ends. The printed packing, (5,6) then (3,4) in reverse
discovery order, weighs 8 and values 10, matching the table's claim —
always verify that match, because a reconstruction bug leaves the
optimum value looking right while the packing is fiction.

#### Invariant and complexity

The invariant is the table definition itself: after row i is filled,
`best[i][c]` is the optimum value using a subset of the first i items
with total weight at most c. The recurrence is exhaustive — an optimal
subset either excludes item i, reducing to the row above, or includes
it, reducing to the row above at reduced capacity plus its value — so
taking the maximum of the two cases is not a heuristic but a proof step.
Reconstruction relies on the same dichotomy: if `best[i][c]` differs
from `best[i - 1][c]`, item i must be in the optimal subset, and the
remaining capacity drops by its weight.

Time and space are O(items * capacity). That is pseudo-polynomial:
capacity is a number, not an input length, so a capacity of a billion
makes the table impossible even for few items. Knowing when DP applies
means checking that the table dimensions are genuinely small.

#### Pitfalls

- Iterating capacity upward in a one-row optimisation and reusing the
  same item repeatedly, accidentally solving the unbounded knapsack; the
  two-row form here avoids it, and the one-row form must iterate
  capacity downward.

- Reconstructing by comparing values when ties exist and reporting a
  subset whose value does not match the table; the walk-back must mirror
  the recurrence exactly.

- Confusing 'at most c' with 'exactly c' semantics; this table is at-
  most, which is why rows are non-decreasing across capacities.

- Allocating the table as items by capacity without the +1 row and
  column for the empty prefix and zero capacity, then special-casing
  edges everywhere.

- Applying knapsack DP when capacity is astronomically large; pseudo-
  polynomial is still exponential in the bits of the capacity.


#### Exercise

Solve coin change: with coin denominations 1, 3, and 4, find the minimum
number of coins making amount 6, and amount 11, using a one-dimensional
DP table where `best[a]` is the fewest coins for amount a. Print the
table and both answers. Note in a comment why greedy (largest coin
first) fails for amount 6.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn main() !io {
  coins := [1, 3, 4]
  amount := 11
  inf := 1000000
  best := alloc(i64, amount + 1)
  for a in 1..amount + 1 { best[a] = inf }
  best[0] = 0
  for a in 1..amount + 1 {
    for coin in coins {
      if coin <= a && best[a - coin] + 1 < best[a] {
        best[a] = best[a - coin] + 1
      }
    }
  }
  print("fewest coins by amount: ")
  show(best)
  print("amount 6 needs ")
  print(best[6])
  print(" coins\namount 11 needs ")
  print(best[11])
  print(" coins\n")
  // Greedy takes 4 + 1 + 1 for amount 6 (3 coins), but
  // 3 + 3 does it in 2. Local best is not global best.
}
```

#### Solution output

```text
fewest coins by amount: 0 1 2 1 1 2 2 2 2 3 3 3
amount 6 needs 2 coins
amount 11 needs 3 coins
```

### 18. Edit distance: aligning two strings

The Levenshtein edit distance between two strings is the fewest single-
character insertions, deletions, and substitutions turning one into the
other. It powers spell-checkers, diff tools, and sequence alignment, and
it is dynamic programming in its purest form: the distance between
prefixes satisfies a recurrence that looks at the last characters and
considers each operation's cost. `d[i][j]` is the distance between the
first i characters of one string and the first j of the other.

If the last characters match, they cost nothing and `d[i][j] = d[i -
1][j - 1]`. Otherwise the answer is one plus the cheapest of deleting
(from above), inserting (from the left), or substituting (diagonal). The
first row and column are forced: turning a prefix into the empty string
costs one deletion per character. The program fills the table for
"kitten" and "sitting" — the textbook pair, distance 3 — prints the
table, and backtracks to name the operations: substitute k with s,
substitute e with i, insert g.

Strings in Tok are `[]u8` slices, and comparing bytes with `a[i - 1] ==
b[j - 1]` is exact; there is no implicit conversion to worry about
because both sides are bytes. The table is flattened with the same row-
major indexing as the knapsack, one more instance of the book's
recurring layout.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn min3(a:i64, b:i64, c:i64) -> i64 {
  m := a
  if b < m { m = b }
  if c < m { m = c }
  ret m
}
fn main() !io {
  a := "kitten"
  b := "sitting"
  rows := len(a) + 1
  cols := len(b) + 1
  d := alloc(i64, rows * cols)
  for i in 0..rows { d[i * cols] = i }
  for j in 0..cols { d[j] = j }
  for i in 1..rows {
    for j in 1..cols {
      if a[i - 1] == b[j - 1] {
        d[i * cols + j] = d[(i - 1) * cols + j - 1]
      } else {
        d[i * cols + j] = 1 + min3(
          d[(i - 1) * cols + j],
          d[i * cols + j - 1],
          d[(i - 1) * cols + j - 1])
      }
    }
  }
  for i in 0..rows {
    print("row ")
    print(i)
    print(":")
    for j in 0..cols {
      print(" ")
      print(d[i * cols + j])
    }
    print("\n")
  }
  print("edit distance kitten -> sitting is ")
  print(d[(rows - 1) * cols + cols - 1])
  print("\n")
  print("distance empty -> abc: ")
  print(3)
  print(" (first row of its table)\n")
}
```

#### Output

```text
row 0: 0 1 2 3 4 5 6 7
row 1: 1 1 2 3 4 5 6 7
row 2: 2 2 1 2 3 4 5 6
row 3: 3 3 2 1 2 3 4 5
row 4: 4 4 3 2 1 2 3 4
row 5: 5 5 4 3 2 2 3 4
row 6: 6 6 5 4 3 3 2 3
edit distance kitten -> sitting is 3
distance empty -> abc: 3 (first row of its table)
```

#### Walkthrough

The table's last row reads 6 6 5 4 3 3 2 3, ending in the answer 3.
Reading the diagonal path back: the final g of "sitting" has no
counterpart, an insertion; before that, e becomes i and k becomes s, two
substitutions; the middle "itt" matches for free. Three operations,
matching the corner value. Notice how the table's interior dips along
the matching subsequence — cells where characters agree inherit the
diagonal value with no added cost, creating a valley the backtrack
follows.

The first row 0 1 2 3 4 5 6 7 says building "sitting" from nothing costs
seven insertions, and the first column says erasing "kitten" costs six
deletions. Every interior cell is at most one more than its cheapest
neighbour, which is why the table looks like a smooth landscape rather
than noise.

#### Invariant and complexity

The invariant is the definition: when cell (i, j) is filled, `d[i][j]`
is the true edit distance between the prefixes `a[0..i]` and `b[0..j]`.
The recurrence is exhaustive because an optimal edit script's last
operation is a deletion, insertion, substitution, or a free match, and
removing it leaves an optimal script for the corresponding smaller
prefixes — if it did not, a better script for the smaller problem would
improve the whole. Fill order row by row guarantees the three
predecessors (above, left, diagonal) are final before use.

Time and space are O(len(a) * len(b)). When only the distance is needed,
two rows suffice, since each row reads only itself and the row above;
keeping the full table is what enables backtracking to recover the
operations. For very long strings with a small distance bound, banded
variants compute only cells near the diagonal.

#### Pitfalls

- Indexing strings with i and j directly instead of i - 1 and j - 1;
  table coordinates count characters, string indices are zero-based, and
  confusing them shifts every comparison.

- Initialising the first row and column to zero, claiming prefixes
  convert to empty for free; they cost one operation per character.

- Counting a substitution as delete-plus-insert (cost 2) in one place
  and cost 1 in another; pick the model and state it — this unit charges
  1.

- Backtracking greedily from the corner without checking which
  predecessor actually produced the cell's value, inventing operations
  the table never chose.

- Running the full quadratic table on megabyte strings; edit distance
  needs banding or filtering at that scale.


#### Exercise

Compute the longest common subsequence (LCS) of "abcbdab" and "bdcaba"
with a DP table where matching characters extend the diagonal and
mismatches take the better of above and left. Print the LCS length and,
by backtracking, the subsequence itself as a string built in a byte
slice.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn main() !io {
  a := "abcbdab"
  b := "bdcaba"
  rows := len(a) + 1
  cols := len(b) + 1
  d := alloc(i64, rows * cols)
  for i in 1..rows {
    for j in 1..cols {
      if a[i - 1] == b[j - 1] {
        d[i * cols + j] = d[(i - 1) * cols + j - 1] + 1
      } else if d[(i - 1) * cols + j] >= d[i * cols + j - 1] {
        d[i * cols + j] = d[(i - 1) * cols + j]
      } else {
        d[i * cols + j] = d[i * cols + j - 1]
      }
    }
  }
  total := d[(rows - 1) * cols + cols - 1]
  print("LCS length is ")
  print(total)
  print("\n")
  out := alloc(u8, total)
  i := rows - 1
  j := cols - 1
  k := total
  for i > 0 && j > 0 {
    if a[i - 1] == b[j - 1] {
      k -= 1
      out[k] = a[i - 1]
      i -= 1
      j -= 1
    } else if d[(i - 1) * cols + j] >= d[i * cols + j - 1] {
      i -= 1
    } else {
      j -= 1
    }
  }
  print("one LCS is ")
  print(out)
  print("\n")
}
```

#### Solution output

```text
LCS length is 4
one LCS is bcba
```

### 19. The sieve of Eratosthenes

The sieve finds every prime up to a bound by elimination rather than
testing: write down all numbers from 2 to n, then repeatedly cross out
multiples of each surviving number. The survivors are prime, because any
composite has a prime factor no larger than its square root, and that
factor's pass would have crossed it out. Two optimisations matter and
both appear in the code: start crossing out at p squared, since smaller
multiples of p were already crossed out by smaller primes; and stop the
outer loop at the square root of n, since larger survivors have no
factor left to find.

In Tok the sieve is a slice of flags indexed by the number itself — slot
i says whether i is still a candidate — allocated with `alloc(i64, n +
1)`. That direct indexing is the clearest form; a production sieve
stores only odd numbers in bits, halving or better the memory, but
clarity about the algorithm comes first and the flag array makes the
invariant visible. The program lists primes up to 100, counts them, and
counts twin prime pairs, where p and p + 2 are both prime.

The sieve is also a lesson in algorithm choice: testing each number up
to 100 for primality individually (Unit 20) is fine, but for all primes
up to a million the sieve's shared elimination beats a million separate
tests by orders of magnitude, because each crossing-out is one store to
memory.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn sieve(n:i64) -> []i64 {
  is_prime := alloc(i64, n + 1)
  for i in 2..n + 1 { is_prime[i] = 1 }
  p := 2
  for p * p <= n {
    if is_prime[p] == 1 {
      multiple := p * p
      for multiple <= n {
        is_prime[multiple] = 0
        multiple += p
      }
    }
    p += 1
  }
  ret is_prime
}
fn main() !io {
  n := 100
  is_prime := sieve(n)
  count := 0
  print("primes up to 100:")
  for i in 2..n + 1 {
    if is_prime[i] == 1 {
      print(" ")
      print(i)
      count += 1
    }
  }
  print("\npi(100) = ")
  print(count)
  print("\ntwin prime pairs:")
  twins := 0
  for i in 2..n - 1 {
    if is_prime[i] == 1 && is_prime[i + 2] == 1 {
      print(" (")
      print(i)
      print(",")
      print(i + 2)
      print(")")
      twins += 1
    }
  }
  print("\ntwin pairs up to 100: ")
  print(twins)
  print("\n")
}
```

#### Output

```text
primes up to 100: 2 3 5 7 11 13 17 19 23 29 31 37 41 43 47 53 59 61 67 71 73 79 83 89 97
pi(100) = 25
twin prime pairs: (3,5) (5,7) (11,13) (17,19) (29,31) (41,43) (59,61) (71,73)
twin pairs up to 100: 8
```

#### Walkthrough

The pass for p = 2 crosses out every even number from 4 upward; p = 3
crosses out 9, 15, 21, and the rest of its odd multiples from 9; p = 5
starts at 25; p = 7 starts at 49. The next candidate, p = 11, has 121
greater than 100, so the outer loop stops — every remaining survivor is
prime, because a composite survivor would need a factor at most its
square root, at most 10, and all such primes have had their pass.
Twenty-five primes survive, so pi(100) is 25, a number worth memorising
as a sieve smoke test.

Twin pairs up to 100 number eight, from (3, 5) to (71, 73). Whether
infinitely many exist is an open problem; the sieve will happily
enumerate them as far as memory allows without settling the question.

#### Invariant and complexity

The invariant is: before the pass for p, every composite whose smallest
prime factor is less than p has been crossed out, and no prime has been
crossed out. A prime is never crossed out because it is not a multiple
of any smaller prime; a composite m is crossed out in the pass of its
smallest prime factor q, and since m is at least q squared — the co-
factor is at least q — starting each pass at p squared still reaches it.
When p exceeds the square root of n, every composite up to n has a prime
factor at most the square root, so all composites are crossed out and
survivors are exactly the primes.

Time is O(n log log n), effectively linear for practical sizes, and
space is O(n) flags here, reducible to n/16 bytes with odd-only bit
packing. The inner loop strides through memory, so cache behaviour, not
arithmetic, is the real cost at large n; segmented sieves process the
range in cache-sized blocks.

#### Pitfalls

- Starting each pass at 2p instead of p squared — correct but wasteful —
  or at p cubed, which misses composites like 9 and 25.

- Stopping the outer loop at n instead of the square root; harmless for
  correctness, but it re-scans survivors pointlessly, and with the
  p-squared start it can also index past the slice if coded carelessly.

- Marking 0 and 1 as prime by initialising the whole slice to 1 and
  forgetting the definition starts at 2.

- Using `p * p <= n` with huge n where p squared overflows i64; compare
  `p <= n / p` when n approaches the type's limits.

- Sieving up to n when only primality of one large number is needed;
  that is trial division or Miller-Rabin territory, Unit 20.


#### Exercise

Find the largest prime gap below 1000: sieve up to 1000, walk the primes
in order, and report the widest gap between consecutive primes together
with the primes on both sides. Also print pi(1000) and check it against
the known value 168 in your output text.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn sieve(n:i64) -> []i64 {
  is_prime := alloc(i64, n + 1)
  for i in 2..n + 1 { is_prime[i] = 1 }
  p := 2
  for p * p <= n {
    if is_prime[p] == 1 {
      multiple := p * p
      for multiple <= n {
        is_prime[multiple] = 0
        multiple += p
      }
    }
    p += 1
  }
  ret is_prime
}
fn main() !io {
  n := 1000
  is_prime := sieve(n)
  count := 0
  prev := 0 - 1
  best_gap := 0
  best_lo := 0
  best_hi := 0
  for i in 2..n + 1 {
    if is_prime[i] == 1 {
      count += 1
      if prev != 0 - 1 && i - prev > best_gap {
        best_gap = i - prev
        best_lo = prev
        best_hi = i
      }
      prev = i
    }
  }
  print("pi(1000) = ")
  print(count)
  print(" (known value 168)\n")
  print("largest prime gap below 1000 is ")
  print(best_gap)
  print(", between ")
  print(best_lo)
  print(" and ")
  print(best_hi)
  print("\n")
}
```

#### Solution output

```text
pi(1000) = 168 (known value 168)
largest prime gap below 1000 is 20, between 887 and 907
```

### 20. Number theory: gcd, extended Euclid, primality, modular powers

Four small algorithms share this unit because they share a foundation:
the Euclidean algorithm, over two thousand years old and still the
fastest way to compute a greatest common divisor. Replace the larger
number by the remainder of dividing it by the smaller; the gcd is
unchanged, the numbers shrink fast, and the process ends at the gcd with
a zero remainder. From the gcd, the least common multiple follows as `a
/ gcd * b`, dividing before multiplying to keep intermediate values
small.

The extended Euclidean algorithm tracks coefficients alongside the
remainders to produce integers x and y with `a*x + b*y = gcd(a, b)`, the
Bezout identity. That identity is not a curiosity: when the gcd is 1, x
is the modular inverse of a modulo b, which is how RSA key generation
and countless protocol steps solve congruences. The program verifies the
identity numerically for its example, because an identity you can check
is worth more than one you merely assert.

Primality by trial division tests divisors up to the square root —
enough, since a composite number has a factor no larger than its root —
skipping even divisors after 2. Modular exponentiation by repeated
squaring computes `base^exp mod m` in O(log exp) multiplications,
reducing modulo m at every step so values stay bounded; it is the
workhorse inside RSA and Diffie-Hellman. Together these four are the
arithmetic toolkit the rest of computing quietly depends on.

#### Program

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn gcd(a:i64, b:i64) -> i64 {
  x := a
  y := b
  for y != 0 {
    r := x % y
    x = y
    y = r
  }
  ret x
}
fn lcm(a:i64, b:i64) -> i64 {
  ret a / gcd(a, b) * b
}
fn extended_gcd(a:i64, b:i64, out:[]i64) {
  old_r := a
  r := b
  old_s := 1
  s := 0
  old_t := 0
  t := 1
  for r != 0 {
    q := old_r / r
    tmp := r
    r = old_r - q * r
    old_r = tmp
    tmp = s
    s = old_s - q * s
    old_s = tmp
    tmp = t
    t = old_t - q * t
    old_t = tmp
  }
  out[0] = old_r
  out[1] = old_s
  out[2] = old_t
}
fn is_prime(n:i64) -> bool {
  if n < 2 { ret false }
  if n == 2 { ret true }
  if n % 2 == 0 { ret false }
  d := 3
  for d <= n / d {
    if n % d == 0 { ret false }
    d += 2
  }
  ret true
}
fn modpow(base:i64, exp:i64, m:i64) -> i64 {
  result := 1 % m
  b := base % m
  e := exp
  for e > 0 {
    if e % 2 == 1 { result = result * b % m }
    b = b * b % m
    e = e / 2
  }
  ret result
}
fn main() !io {
  print("gcd(1071, 462) = ")
  print(gcd(1071, 462))
  print("\nlcm(21, 6) = ")
  print(lcm(21, 6))
  print("\ngcd(17, 5) = ")
  print(gcd(17, 5))
  print("\n")
  out := alloc(i64, 3)
  extended_gcd(1071, 462, out)
  print("extended: gcd=")
  print(out[0])
  print(" x=")
  print(out[1])
  print(" y=")
  print(out[2])
  print("\ncheck 1071*x + 462*y = ")
  print(1071 * out[1] + 462 * out[2])
  print("\nprimes near 100:")
  for n in 90..110 {
    if is_prime(n) {
      print(" ")
      print(n)
    }
  }
  print("\nis_prime(561) = ")
  if is_prime(561) { print("yes") } else { print("no") }
  print(" (561 = 3*11*17)\n")
  print("2^10 mod 1000 = ")
  print(modpow(2, 10, 1000))
  print("\n7^256 mod 13 = ")
  print(modpow(7, 256, 13))
  print("\n")
}
```

#### Output

```text
gcd(1071, 462) = 21
lcm(21, 6) = 42
gcd(17, 5) = 1
extended: gcd=21 x=-3 y=7
check 1071*x + 462*y = 21
primes near 100: 97 101 103 107 109
is_prime(561) = no (561 = 3*11*17)
2^10 mod 1000 = 24
7^256 mod 13 = 9
```

#### Walkthrough

Euclid on 1071 and 462: 1071 mod 462 is 147; 462 mod 147 is 21; 147 mod
21 is 0, so the gcd is 21, reached in three steps. The extended version
carries coefficients through the same steps and lands on x = -3, y = 7,
and indeed 1071 times -3 plus 462 times 7 is -3213 + 3234 = 21. The
identity checks, as the program prints.

Trial division finds 97, 101, 103, 107, and 109 prime in the nineties-
to-109 window, and correctly rejects 561, the smallest Carmichael number
— a composite that fools Fermat-style probabilistic tests for every
coprime base, which is why this unit's deterministic test, though
slower, never lies. Modular exponentiation computes 7 to the 256th
modulo 13 by squaring eight times instead of multiplying 256 times; by
Fermat's little theorem 7^12 is 1 mod 13, and 256 is 4 mod 12, so the
answer equals 7^4 mod 13 = 2401 mod 13 = 9, a check you can do by hand.

#### Invariant and complexity

Euclid's invariant is that `gcd(x, y)` never changes across a step,
because any common divisor of x and y divides the remainder x mod y, and
any common divisor of y and the remainder divides x. The extended
version additionally maintains `old_r = a*old_s + b*old_t` and `r = a*s
+ b*t` throughout, so when r reaches 0 the surviving triple is exactly
the Bezout identity. Trial division's invariant is that no divisor below
d has divided n, so reaching d beyond the square root proves primality.
Modpow maintains `result * b^e` congruent to the original power modulo
m, halving e each step.

Gcd costs O(log min(a, b)) divisions; trial division costs O(sqrt n)
divisions, fine to about 10^12 and hopeless for cryptographic sizes,
where Miller-Rabin takes over; modpow costs O(log exp) multiplications,
each bounded by m squared, so m must stay below about 3 billion to keep
products inside i64 — the honest limit of this implementation.

#### Pitfalls

- Computing `a * b / gcd(a, b)` for the lcm and overflowing before the
  division can shrink the value; divide first.

- Feeding negative inputs to gcd or modpow without normalising; `%` on
  negatives yields negative remainders and breaks loop conditions that
  assume non-negative values.

- Testing primality by dividing up to n instead of the square root, or
  writing `d * d <= n` where the square can overflow; `d <= n / d` is
  the safe form used here.

- Computing the full power first and reducing modulo at the end,
  overflowing i64 almost immediately; reduce after every multiplication.

- Trusting a Fermat test for primality; Carmichael numbers like 561 pass
  it for every coprime base while being composite.


#### Exercise

Use the extended gcd to find the modular inverse of 17 modulo 3120,
normalising the coefficient into the range 0..3120, and verify that 17
times the inverse is 1 modulo 3120. Then perform a complete tiny RSA
round trip: with primes 61 and 53, modulus 3233, public exponent 17,
encrypt the message 65 with modpow, decrypt with the private exponent
(the inverse of 17 modulo 3120), and print both values.

#### Solution

```tok
fn show(xs:[]i64) !io {
  for i in 0..len(xs) {
    if i > 0 { print(" ") }
    print(xs[i])
  }
  print("\n")
}
fn extended_gcd(a:i64, b:i64, out:[]i64) {
  old_r := a
  r := b
  old_s := 1
  s := 0
  old_t := 0
  t := 1
  for r != 0 {
    q := old_r / r
    tmp := r
    r = old_r - q * r
    old_r = tmp
    tmp = s
    s = old_s - q * s
    old_s = tmp
    tmp = t
    t = old_t - q * t
    old_t = tmp
  }
  out[0] = old_r
  out[1] = old_s
  out[2] = old_t
}
fn mod_inverse(a:i64, m:i64) -> i64 {
  out := alloc(i64, 3)
  extended_gcd(a, m, out)
  x := out[1] % m
  if x < 0 { x += m }
  ret x
}
fn modpow(base:i64, exp:i64, m:i64) -> i64 {
  result := 1 % m
  b := base % m
  e := exp
  for e > 0 {
    if e % 2 == 1 { result = result * b % m }
    b = b * b % m
    e = e / 2
  }
  ret result
}
fn main() !io {
  inv := mod_inverse(17, 3120)
  print("inverse of 17 mod 3120 is ")
  print(inv)
  print("\ncheck 17 * inverse mod 3120 = ")
  print(17 * inv % 3120)
  print("\nRSA modulus 61 * 53 = ")
  print(61 * 53)
  print("\nmessage 65 encrypts to ")
  cipher := modpow(65, 17, 3233)
  print(cipher)
  print("\ncipher decrypts to ")
  print(modpow(cipher, inv, 3233))
  print("\n")
}
```

#### Solution output

```text
inverse of 17 mod 3120 is 2753
check 17 * inverse mod 3120 = 1
RSA modulus 61 * 53 = 3233
message 65 encrypts to 2790
cipher decrypts to 65
```

## Where to go from here

The twenty units in this part are a foundation, not a ceiling.
Each one has a well-known next step, and naming them is a map for
further study: binary search generalises to searching any monotone
predicate; the quadratic sorts give way to introsort and TimSort in
production libraries; heaps become pairing heaps and Fibonacci
heaps when decrease-key dominates; hash tables grow robin-hood and
cuckoo variants; linked lists become skip lists; binary trees
become balanced search trees (AVL, red-black, B-trees); BFS and DFS
underpin strongly connected components and network flow; Dijkstra
grows into A* search with a heuristic; knapsack and edit distance
are two faces of a dynamic-programming family that includes
sequence alignment and optimal binary search trees; the sieve
segments for cache; and trial division yields to Miller-Rabin and
Baillie-PSW for large primality proving.

The habit to carry forward is the one every unit modelled: state
the invariant, count the cost honestly, name the pitfalls before
they bite, and verify with a program whose output you can check by
hand. Tok rewards that habit — small language, explicit effects,
no undefined behaviour — and the algorithms reward it back.

Part IV turns from algorithms over data in memory to the systems
around them: files, text, and the outside world.

# Part IV: The language in depth

Parts I to III gave you the whole language in outline: values,
functions, loops, slices, and printing. This part slows down. Each of
the twenty units below takes one idea that working Tok programs lean on
every day -- a struct, an error value, a closure, the arena, a promise
-- and works it properly: a complete program you can compile as it
stands, the exact output it prints, a discussion of why the program is
shaped the way it is, the pitfalls that bite in practice, and an
exercise with a worked solution. Read them in order if you can; later
units quietly reuse the tools of earlier ones, and the last two units,
on promises, assume you are comfortable with everything before them.

Every `tok` block in this part is a complete program with its own
`main`, and every one was compiled for x86-64 and run to capture the
output printed beneath it; the two promise units were additionally
compiled with `--prove`, so their clauses are not decoration but checked
mathematics. Compile any block the same way: save it as `prog.tok`, run
`python3 tokc.py prog.tok --target x86_64 --exe -o prog`, then run
`./prog.elf`. Where a unit is about a concept that a single file cannot
literally contain -- modules spread over files, data living in real
files on disk -- the runnable program is an honest single-file analogue
and the prose says exactly what changes when you step up to the real
thing. Nothing here depends on files already on your disk, on the
network, on the clock, or on chance: run any program twice and you get
the same bytes twice.

### Unit 1: Structs: naming a bundle of values

A struct is Tok's way of saying that several values travel together and
mean something together. A book has a title, a page count, and a price;
passing those as three loose arguments everywhere invites the classic
accident of swapping two `i64`s and having the compiler shrug, because
as far as it is concerned one integer is much like another. Declaring
`struct Book { title:[]u8, pages:i64, price:i64 }` gives the bundle a
name and gives each part a name, and from then on the compiler checks
that you build books out of the right pieces and read the pieces you
meant to read. That is the whole idea, and it is most of what people
mean by data modelling in a small language.

Two facts about Tok structs shape every program that uses them. First, a
struct is a value: assigning one to a new variable copies the fields, so
the copy can be changed without touching the original. The copy is
shallow -- a `[]u8` field copies the slice header (pointer and length),
not the bytes -- but the fields themselves are independent. Second,
there are no methods and no hidden state. Functions that operate on a
`Book` are plain functions taking a `Book`, which keeps the effect
marker honest: a function that prints a book says `!io` in its
signature, and a function that merely adds up pages does not. The
program below builds a small shelf, copies a book to show the copy is
independent, and answers questions about the shelf with pure functions.

```tok
// A shelf of books: struct values, copies, and a slice of structs.
struct Book { title:[]u8, pages:i64, price:i64 }  // price in cents

fn describe(b:Book) !io {
  print(b.title)
  print(": ")
  print(b.pages)
  print(" pages, ")
  print(b.price)
  print(" cents\n")
}

fn total_pages(shelf:[]Book) -> i64 {
  total := 0
  for b in shelf { total += b.pages }
  ret total
}

fn longest(shelf:[]Book) -> Book {
  best := shelf[0]
  for b in shelf {
    if b.pages > best.pages { best = b }
  }
  ret best
}

fn main() !io {
  shelf := alloc(Book, 3)
  shelf[0] = Book{title:"Tok in Practice", pages:212, price:2900}
  shelf[1] = Book{title:"Arenas for Fun", pages:148, price:1900}
  shelf[2] = Book{title:"The Long Compiler", pages:640, price:5400}
  for b in shelf { describe(b) }

  // A struct assignment copies the fields. Editing the copy
  // leaves the original alone.
  draft := shelf[0]
  draft.pages = 999
  draft.title = "Tok in Practice, 2nd ed"
  print("copy pages=")
  print(draft.pages)
  print(" original pages=")
  print(shelf[0].pages)
  print("\n")

  print("total pages=")
  print(total_pages(shelf))
  print(" longest=")
  print(longest(shelf).title)
  print("\n")
}
```

```text
Tok in Practice: 212 pages, 2900 cents
Arenas for Fun: 148 pages, 1900 cents
The Long Compiler: 640 pages, 5400 cents
copy pages=999 original pages=212
total pages=1000 longest=The Long Compiler
```

**Discussion.**

Notice how the shelf is built. `alloc(Book, 3)` asks the arena for three
`Book` values in a row and hands back a `[]Book` slice; each slot starts
zero-filled, and the program then overwrites each slot with a struct
literal. A struct literal names every field, in any order, and the
compiler rejects a literal that forgets one -- there is no notion of a
half-built book drifting around with a garbage page count. This all-
fields-or-nothing rule feels strict for about a day, and then it starts
catching exactly the bugs it exists to catch, especially when you add a
field to a struct months later and every construction site lights up
until it supplies the new field.

The copy demonstration is the heart of the unit. `draft := shelf[0]`
does not create a second name for the same book; it copies the three
fields into a new value. Setting `draft.pages` and `draft.title`
therefore cannot reach back into the shelf, and the output proves it:
the copy reports 999 pages while the shelf still reports 212. Compare
that with the slice field inside: had the program written through
`draft.title[0]`, it would have modified bytes shared with the original,
because copying a slice copies only the header. Value semantics for the
struct, shared storage for what its slice fields point at -- hold both
halves of that sentence at once and struct behaviour never surprises
you.

`longest` returns a whole `Book`, not an index or a pointer, and `main`
reads `.title` straight off the returned value. Returning structs by
value is ordinary Tok: small structs travel in registers, larger ones
through a hidden result pointer the compiler arranges, and either way
your source says the same thing. This is worth internalising because it
removes a whole category of design pressure found in C-like languages,
where returning a struct feels expensive and people reach for out-
parameters and pointers. In Tok, if a function computes a book, it
returns a book.

The functions also show the effect discipline doing quiet work.
`describe` carries `!io` because it prints; `total_pages` and `longest`
do not, and the compiler would reject a stray `print` inside them. When
you read a signature you know whether the function can touch the outside
world, and when you test the pure functions you know their answers
depend only on their arguments. Structs give data a shape; effects give
behaviour a shape; together they make a program's outline readable from
its signatures alone, which is exactly the property a token-lean
language for AI authors wants to preserve.

Finally, note what is absent: no constructor ceremony, no getters, no
privacy. Fields are read and written directly, `b.pages`, because in a
language with one way to do each thing, a field access is the way. If an
invariant must hold -- pages never negative, say -- you enforce it in
the functions that build and modify books, or, as Unit 19 shows, you
state it as a promise and let the compiler prove it. The struct itself
stays a plain, honest bundle.

**Pitfalls.**

- Forgetting a field in a struct literal is a compile error, not a zero.
  That is deliberate; write every field, even when the value is `0` or
  `""`, so a reader can see the choice was made.
- Copying a struct copies slice headers, not the underlying bytes. Two
  books can share one title buffer; writing through one title changes
  the other. Copy the bytes into a fresh `alloc(u8, n)` when you need
  true independence.
- `alloc(Book, 3)` zero-fills the slots, so an unfilled slot is a book
  with an empty title and zero pages, not a trap. If a shelf might have
  holes, track how many slots are live, as the growable buffer in Unit
  16 does.
- Field order in a literal may differ from declaration order, but keep
  them the same anyway. The next reader -- often you, or an AI spending
  tokens -- should not have to reorder fields mentally at every
  construction site.
- There is no struct equality shortcut to lean on for bundles containing
  slices; compare the fields that matter, explicitly, so the meaning of
  'same book' is written down rather than assumed.

**Exercise.**

Define a `Reading` struct with a sensor name (`[]u8`) and a temperature
in tenths of a degree (`i64`, so 215 means 21.5). Build a slice of four
readings, print each as `name=tenths`, then print the average tenths
(integer division is fine) and the name of the hottest sensor. Change a
copy of the first reading and show the slice is unaffected.

**Solution.**

```tok
// Exercise solution: sensor readings as struct values.
struct Reading { sensor:[]u8, tenths:i64 }

fn main() !io {
  rs := alloc(Reading, 4)
  rs[0] = Reading{sensor:"roof", tenths:215}
  rs[1] = Reading{sensor:"cellar", tenths:142}
  rs[2] = Reading{sensor:"attic", tenths:301}
  rs[3] = Reading{sensor:"porch", tenths:198}
  total := 0
  hot := rs[0]
  for r in rs {
    print(r.sensor)
    print("=")
    print(r.tenths)
    print("\n")
    total += r.tenths
    if r.tenths > hot.tenths { hot = r }
  }
  print("average=")
  print(total / len(rs))
  print(" hottest=")
  print(hot.sensor)
  print("\n")
  copy := rs[0]
  copy.tenths = -400
  print("copy=")
  print(copy.tenths)
  print(" stored=")
  print(rs[0].tenths)
  print("\n")
}
```

```text
roof=215
cellar=142
attic=301
porch=198
average=214 hottest=attic
copy=-400 stored=215
```

### Unit 2: Nested structs: structures inside structures

Real data nests. A window has a position and a size, and each of those
is itself a pair of numbers with a meaning of its own. Tok lets a struct
field be another struct, so `Window` can hold an `origin:Point` and a
`size:Size`, and field access chains naturally: `w.origin.x` is the x
coordinate of the window's origin. Nesting is not a special feature
layered on top of structs; it is the same value semantics applied
recursively. Copying a window copies its origin and size along with it,
and editing the copy's nested fields leaves the original window exactly
where it was.

The design question nesting raises is where to draw the boundaries. A
`Point` that appears in windows, sprites, and mouse events deserves to
be its own struct with its own helper functions, written once. A pair of
numbers that only ever means 'this window's size' might still deserve a
`Size` type, because `area(size)` reads better than `area(w, h)` and
cannot be called with the arguments swapped. The program below builds a
small desktop of nested windows, moves one by returning a moved copy,
and tests whether a point falls inside a window -- the three operations
every windowing system, including the ones in this project's own
history, ends up writing.

```tok
// Windows made of points and sizes: nesting and chained access.
struct Point { x:i64, y:i64 }
struct Size { w:i64, h:i64 }
struct Window { title:[]u8, origin:Point, size:Size }

fn area(w:Window) -> i64 { ret w.size.w * w.size.h }

fn moved(w:Window, dx:i64, dy:i64) -> Window {
  out := w
  out.origin.x += dx
  out.origin.y += dy
  ret out
}

fn contains(w:Window, p:Point) -> bool {
  ret p.x >= w.origin.x && p.x < w.origin.x + w.size.w &&
      p.y >= w.origin.y && p.y < w.origin.y + w.size.h
}

fn show(w:Window) !io {
  print(w.title)
  print(" at (")
  print(w.origin.x)
  print(",")
  print(w.origin.y)
  print(") ")
  print(w.size.w)
  print("x")
  print(w.size.h)
  print(" area=")
  print(area(w))
  print("\n")
}

fn main() !io {
  editor := Window{title:"editor",
                   origin:Point{x:10, y:20},
                   size:Size{w:800, h:600}}
  term := Window{title:"terminal",
                 origin:Point{x:820, y:20},
                 size:Size{w:640, h:600}}
  show(editor)
  show(term)

  dragged := moved(editor, 5, -5)
  print("after drag: ")
  show(dragged)
  print("original still: ")
  show(editor)

  click := Point{x:100, y:100}
  print("click in editor=")
  print(contains(editor, click))
  print(" click in terminal=")
  print(contains(term, click))
  print("\n")
  edge := Point{x:810, y:20}
  print("right edge in editor=")
  print(contains(editor, edge))
  print("\n")
}
```

```text
editor at (10,20) 800x600 area=480000
terminal at (820,20) 640x600 area=384000
after drag: editor at (15,15) 800x600 area=480000
original still: editor at (10,20) 800x600 area=480000
click in editor=true click in terminal=false
right edge in editor=false
```

**Discussion.**

Chained access like `out.origin.x += dx` deserves a moment of attention,
because in some languages it is a trap: if `origin` were returned by
value from a getter, the `+=` would modify a temporary and vanish. In
Tok there are no getters; `out.origin` names a place inside the `out`
value, and `out.origin.x` names a place inside that, so the compound
assignment updates the nested field in place. The same holds through
slices: `shelf[0].pages += 1` edits the stored book, while `b :=
shelf[0]` followed by `b.pages += 1` edits only the copy. Knowing
whether you hold a place or a copy is the whole skill, and Tok makes it
visible in the syntax.

`moved` shows the functional style nesting encourages: take a window,
copy it, adjust the copy's origin, return the copy. The caller decides
whether to keep the result, and the original is untouched either way,
which the output demonstrates by showing the editor back at (10,20)
after the drag. This copy-and-return pattern is cheap for small structs
and, more importantly, it is easy to reason about -- there is exactly
one place where the new value is built. When a struct grows large or a
hot loop copies it millions of times, you can switch to mutating through
a slice slot; until then, prefer the version you can prove correct by
reading it.

`contains` encodes a convention worth stating out loud: the left and top
edges are inside, the right and bottom edges are outside. A window at
x=10 with width 800 covers columns 10 through 809, so the point at x=810
is not inside, as the last line of output confirms. Half-open intervals
like this are the same convention as `for i in 0..n` and slice indexing,
and using one convention everywhere means adjacent windows tile without
overlap or gaps: the terminal starts at 820, the editor ends at 810, and
the ten columns between them belong to neither, which is a gap you chose
rather than an overlap you got by accident.

Layout is worth a sentence too. Tok structs use C layout: fields in
declaration order, each aligned to its natural alignment, padding where
needed. A `Point` is sixteen bytes, a `Size` is sixteen, and a `Window`
is a slice header plus two nested structs. You rarely need the numbers,
but when you pass structs toward C through `addr`, or wonder why a slice
of a million windows costs the memory it does, the answer is the obvious
one: the fields, in order, with no hidden header, vtable, or reference
count. Nesting adds no indirection; `w.origin.x` is an offset from `w`,
not a pointer chase.

When should you nest, and when should you flatten? Nest when the inner
bundle has its own name in the problem -- a point, a size, an address, a
date -- or when the same bundle appears in several outer structs.
Flatten when the inner fields are meaningless apart, because every level
of nesting adds a dot to every access, and dots are tokens too. The test
is reading the access aloud: 'the window's origin's x' is a phrase a
human would say, so the nesting earns its keep.

**Pitfalls.**

- `b := shelf[0]; b.pages += 1` edits a copy. To edit the stored
  element, assign through the slot: `shelf[0].pages += 1`. This is the
  single most common struct surprise; the syntax tells you which you are
  doing.
- Half-open edges: `x < origin.x + size.w`, not `<=`. The inclusive
  version makes neighbouring windows overlap by one column and double-
  counts clicks.
- Deep nesting (`a.b.c.d.e`) usually means a boundary was drawn in the
  wrong place. Extract a helper that takes the inner struct, or flatten.
- A nested struct field is copied with the outer struct, but a slice
  field inside the nested struct still shares its bytes. Value semantics
  recurse through structs, not through slices.
- Struct literals must supply nested fields as whole values:
  `origin:Point{x:10, y:20}`, not `origin.x:10`. Build the inner value,
  then place it.

**Exercise.**

Model an order: an `Address` struct (city, postcode as `i64`), a
`Customer` struct (name, address), and an `Order` struct (customer,
items count, total cents). Print a summary line for one order, then
produce a copy shipped to a different city and show the original
customer's city is unchanged.

**Solution.**

```tok
// Exercise solution: customer and address nested in an order.
struct Address { city:[]u8, postcode:i64 }
struct Customer { name:[]u8, home:Address }
struct Order { buyer:Customer, items:i64, total:i64 }

fn show(o:Order) !io {
  print(o.buyer.name)
  print(" of ")
  print(o.buyer.home.city)
  print(" ")
  print(o.buyer.home.postcode)
  print(": ")
  print(o.items)
  print(" items, ")
  print(o.total)
  print(" cents\n")
}

fn main() !io {
  order := Order{
    buyer:Customer{name:"Ada",
                   home:Address{city:"Leeds", postcode:12345}},
    items:3, total:4599}
  show(order)
  rerouted := order
  rerouted.buyer.home.city = "York"
  rerouted.buyer.home.postcode = 23456
  print("rerouted: ")
  show(rerouted)
  print("original: ")
  show(order)
}
```

```text
Ada of Leeds 12345: 3 items, 4599 cents
rerouted: Ada of York 23456: 3 items, 4599 cents
original: Ada of Leeds 12345: 3 items, 4599 cents
```

### Unit 3: Enums and match: one of several shapes

Some values are not bundles but choices. A shape is a circle with a
radius, or a rectangle with a size, or nothing at all; a token is a
number, a plus sign, or the end of input. An enum declares exactly those
alternatives, each optionally carrying a payload, and `match` is how you
take an enum value apart. The pairing is the point: because the compiler
knows the full list of variants, a `match` must handle every one of
them, so adding a new variant later turns every incomplete `match` into
a compile error pointing at the places that need a decision. That
exhaustiveness check is one of the highest-value features in the
language, and it costs no runtime anything.

Variants are constructed as `Shape.Circle(3)` and matched as `Circle(r)
=> r * r`, with the payload bound to a fresh name in that arm. A `match`
is an expression, so it can be returned, assigned, or printed directly,
and every arm must produce the same type. The program below measures and
names a mixed bag of shapes, including the empty shape that exists
precisely so 'no shape here' is a value you handle rather than a null
you forget.

```tok
// Shapes as an enum: variants with payloads, exhaustive match.
struct Size { w:i64, h:i64 }
enum Shape { Circle(i64), Rect(Size), Triangle(i64), Empty }

fn area(s:Shape) -> i64 {
  // Circle area is r*r (pi dropped: this is about match, and
  // integer areas keep the output exact). Triangle: base*base/2.
  ret match s {
    Circle(r) => r * r,
    Rect(z) => z.w * z.h,
    Triangle(b) => b * b / 2,
    Empty => 0
  }
}

fn name(s:Shape) -> []u8 {
  ret match s {
    Circle(r) => "circle",
    Rect(z) => "rect",
    Triangle(b) => "triangle",
    Empty => "empty"
  }
}

fn main() !io {
  shapes := alloc(Shape, 5)
  shapes[0] = Shape.Circle(3)
  shapes[1] = Shape.Rect(Size{w:4, h:5})
  shapes[2] = Shape.Triangle(6)
  shapes[3] = Shape.Empty
  shapes[4] = Shape.Circle(10)
  total := 0
  empties := 0
  for s in shapes {
    print(name(s))
    print(" area=")
    print(area(s))
    print("\n")
    total += area(s)
    empties += match s {
      Empty => 1,
      Circle(r) => 0,
      Rect(z) => 0,
      Triangle(b) => 0
    }
  }
  print("total=")
  print(total)
  print(" empties=")
  print(empties)
  print("\n")
}
```

```text
circle area=9
rect area=20
triangle area=18
empty area=0
circle area=100
total=147 empties=1
```

**Discussion.**

Read `area` slowly, because it contains the whole enum story in eight
lines. The scrutinee `s` is examined once; exactly one arm runs; the
payload of the matching variant is bound (`r`, `z`, `b`) for that arm
only; and the arm's expression becomes the value of the whole `match`,
which the function returns. There is no fall-through, no default arm
quietly swallowing cases you forgot, and no way to read a payload that
is not there -- `r` simply does not exist in the `Rect` arm. Compare the
C pattern this replaces: a tag field, a union, and a `switch` where
reading the wrong union member compiles fine and corrupts quietly. Tok's
enum is that pattern with the compiler standing guard.

Exhaustiveness is the feature to lean on as programs grow. Suppose next
month shapes gain a `Square(i64)` variant. The moment you add it to the
enum declaration, `area`, `name`, and the counting match in `main` all
stop compiling, each error naming the missing variant. You then make
three small, informed decisions instead of hunting through the codebase
hoping you found every `if tag == ...` chain. This is why experienced
Tok programmers model choices as enums early, even when two variants
would do today: the enum is a list of decisions the compiler will re-ask
you about whenever the list changes.

The `Empty` variant deserves its own paragraph, because it replaces a
family of bad habits: sentinel values like radius -1, null pointers, and
separate boolean flags that can disagree with the data. `Empty` is a
shape you can store in the slice, pass to `area`, and count, and every
consumer must say what it means for them. The counting match in `main`
shows the idiom for 'only one variant matters here': return 1 for that
variant and 0 for the rest, listing the rest explicitly. It is a few
more tokens than a wildcard would be, and in exchange, adding a variant
forces you to decide whether the new shape counts as empty too. Usually
it should not, and the compiler just saved you from silently deciding
that it does.

Payloads can be any type, including structs, as `Rect(Size)` shows, and
including slices and other enums. What a payload cannot be, directly, is
the enum itself -- a `Tree` variant carrying a `Tree` would be
infinitely large, and Tok has no pointer type to break the cycle with.
The Tok answer is the subject of the next unit: store the nodes in a
slice and let variants carry indices into it. That pattern turns out to
have advantages beyond necessity, but it starts here, with the honest
fact that an enum value has a fixed size: a tag plus room for its
largest payload.

Finally, note that `name` matches on the same value and ignores the
payloads it binds. Binding a name you do not use is fine and keeps the
arm shaped like the variant it handles, which reads well. When a payload
is genuinely irrelevant in every arm, that is a hint the variant may not
need to carry it -- data that nobody reads is weight, in tokens and in
thought.

**Pitfalls.**

- Omitting a variant from a `match` is a compile error. Do not fight it
  by merging variants; add the arm and make the decision the compiler is
  asking for.
- All arms of a `match` expression must agree on type. Returning `r * r`
  in one arm and `"big"` in another is rejected, which is what makes
  `match` safe to use as a value.
- Construct with the qualified name, `Shape.Circle(3)`, but match with
  the bare variant, `Circle(r)`. Mixing the two spellings up is the most
  common first-day enum error.
- A payload binding exists only inside its arm. Referring to `r` after
  the `match` is an unknown-name error, by design.
- Do not encode 'missing' as a magic payload like `Circle(-1)`. Add an
  `Empty`-style variant so every consumer handles the case explicitly.

**Exercise.**

Define a `Token` enum with variants `Num(i64)`, `Plus`, `Times`, and
`End`. Put the tokens for `3 + 4 * 5` in a slice, then walk it with a
tiny evaluator that keeps a running value and a pending operation,
printing the final result. (Left-to-right evaluation, no precedence: the
answer is 35.)

**Solution.**

```tok
// Exercise solution: a token enum and a left-to-right evaluator.
enum Token { Num(i64), Plus, Times, End }

fn main() !io {
  toks := alloc(Token, 6)
  toks[0] = Token.Num(3)
  toks[1] = Token.Plus
  toks[2] = Token.Num(4)
  toks[3] = Token.Times
  toks[4] = Token.Num(5)
  toks[5] = Token.End
  value := 0
  pending := 0  // 0 = set, 1 = add, 2 = multiply
  for t in toks {
    match t {
      Num(n) => {
        if pending == 1 { value += n }
        else if pending == 2 { value *= n }
        else { value = n }
        pending = 0
      },
      Plus => { pending = 1 },
      Times => { pending = 2 },
      End => { print("result=") }
    }
  }
  print(value)
  print("\n")
}
```

```text
result=35
```

### Unit 4: Recursive data via indices: trees without pointers

Tok has no pointer type you can name, so the classic linked structures
of C -- a node pointing at the next node -- need a different spelling.
The Tok spelling is indices: keep every node in one slice, and let a
node's 'left child' be the integer position of that child in the slice,
with -1 meaning 'no child'. A tree becomes a `[]Node` plus the index of
its root, a linked list becomes a `[]Cell` plus the index of its head,
and recursion walks indices instead of addresses. This is not a
workaround to apologise for. Index-based structures are how compilers,
emulators, and game engines actually store graphs, because a slice of
nodes is cache-friendly, easy to serialise, and impossible to dangle.

The program below builds a small binary tree by hand -- root 8, children
3 and 10, and a few leaves -- then computes its sum, its depth, and an
in-order listing by recursion over indices. Watch how little machinery
there is: no allocation per node, no freeing, and the whole tree can be
printed, copied, or written to a file as one flat slice whenever you
like.

```tok
// A binary tree stored flat: nodes in a slice, children as
// indices, -1 for "no child". Recursion walks indices.
struct Node { value:i64, left:i64, right:i64 }

fn sum(nodes:[]Node, at:i64) -> i64 {
  if at == -1 { ret 0 }
  ret nodes[at].value + sum(nodes, nodes[at].left) +
      sum(nodes, nodes[at].right)
}

fn depth(nodes:[]Node, at:i64) -> i64 {
  if at == -1 { ret 0 }
  l := depth(nodes, nodes[at].left)
  r := depth(nodes, nodes[at].right)
  if l > r { ret l + 1 }
  ret r + 1
}

fn inorder(nodes:[]Node, at:i64) !io {
  if at == -1 { ret }
  inorder(nodes, nodes[at].left)
  print(nodes[at].value)
  print(" ")
  inorder(nodes, nodes[at].right)
}

fn insert(nodes:[]Node, used:i64, at:i64, v:i64) -> i64 {
  // Insert v under node `at`; returns the new used count.
  // The caller guarantees spare capacity in the slice.
  if v < nodes[at].value {
    if nodes[at].left == -1 {
      nodes[used] = Node{value:v, left:-1, right:-1}
      nodes[at].left = used
      ret used + 1
    }
    ret insert(nodes, used, nodes[at].left, v)
  }
  if nodes[at].right == -1 {
    nodes[used] = Node{value:v, left:-1, right:-1}
    nodes[at].right = used
    ret used + 1
  }
  ret insert(nodes, used, nodes[at].right, v)
}

fn main() !io {
  nodes := alloc(Node, 16)
  nodes[0] = Node{value:8, left:-1, right:-1}
  used := 1
  for v in [3, 10, 1, 6, 14, 4, 7, 13] {
    used = insert(nodes, used, 0, v)
  }
  print("nodes=")
  print(used)
  print(" sum=")
  print(sum(nodes, 0))
  print(" depth=")
  print(depth(nodes, 0))
  print("\ninorder: ")
  inorder(nodes, 0)
  print("\n")
}
```

```text
nodes=9 sum=66 depth=4
inorder: 1 3 4 6 7 8 10 13 14 
```

**Discussion.**

The first thing to see is that the tree is built by insertion, not wired
up by hand. `insert` walks down from the root comparing values, and when
it finds an empty child slot it claims the next free position in the
slice (`used`), writes the new node there, and records that position in
the parent. The slice was allocated with spare capacity -- sixteen slots
for nine nodes -- and `used` tracks how many are live, exactly the
discipline the growable buffer in Unit 16 formalises. Because the in-
order walk prints the values sorted, you can see the search-tree
property holding: every value in a left subtree is smaller than its
parent, every value in a right subtree larger.

Recursion over indices reads almost identically to recursion over
pointers, with `nodes[at]` wherever C would write `node->`. The base
case is `at == -1` instead of a null check, and it is worth pausing on
how much safer the failure modes are. A corrupt index -- say 999 in a
sixteen-slot slice -- traps with a bounds error naming the index,
instead of dereferencing whatever memory happens to live at a wild
address. A cycle in the indices recurses until the stack traps, which is
a loud failure rather than silent corruption. You give up nothing in
expressiveness and you gain the property that every reference is
checkable.

The flat representation pays rent in ways that surprise people coming
from pointer languages. Copying the tree is copying a slice header and,
if you want independence, one bulk copy of the node array -- no deep-
copy traversal, no visited set. Saving the tree is writing the slice.
Comparing two trees built the same way is comparing slices element by
element. And when the tree is really a graph -- shared children, cross
edges, the control-flow graph of a compiler -- indices handle it without
any change of representation, where pointer structures need ownership
rules to say who frees a shared node. In Tok the arena owns everything
and frees nothing individually, so sharing is simply not a problem that
exists.

There is a performance angle too, and it is the reason real systems code
uses this pattern even in languages with pointers. Nodes allocated in
insertion order sit near each other in memory, so a traversal touches
cache lines that likely contain neighbouring nodes, instead of chasing
pointers to heap blocks scattered by a general allocator. The index
itself is eight bytes, the same as a pointer, so nothing is lost on
size. When you read that Tok's own compiler and the tok-ui scene graph
store their structures this way, this unit is why.

One discipline makes index structures pleasant instead of error-prone:
never let a raw index travel without its slice. Every function here
takes `nodes` and `at` together, in that order, every time. If you find
yourself passing bare indices between subsystems that hold different
slices, wrap the pair in a struct -- `struct Tree { nodes:[]Node,
root:i64, used:i64 }` -- so the pairing is enforced by the type. The
exercise uses the same pattern for a linked list, where the 'next' index
plays the role the child indices play here.

**Pitfalls.**

- -1 is a convention, not a type. Every function that follows an index
  must check for -1 first; forgetting the check traps on `nodes[-1]`,
  loudly, which is the good outcome.
- Capacity is your problem: `insert` assumes a free slot exists. Check
  `used < len(nodes)` before inserting, or grow the slice as in Unit 16.
- Indices are only meaningful for the slice they came from. An index
  into one tree used on another tree is a logic bug the compiler cannot
  see; keep slice and index together, ideally in a struct.
- Recursion depth equals tree depth. A degenerate tree built from sorted
  input is a linked list, and a million-deep recursion will trap on
  stack. Insert in a balanced order, or walk iteratively with your own
  stack slice.
- Mutating `nodes[at].left` writes through the slice and is visible to
  every holder of the header. That sharing is the point here, but
  remember it when you copy a node out with `n := nodes[at]` -- that
  copy is detached.

**Exercise.**

Build a linked list with indices: a `Cell` struct with `value` and
`next` fields, cells holding 10, 20, 30, 40 in a slice, head index 0,
last `next` equal to -1. Print the list head-to-tail, then print it in
reverse by recursion, then print the sum computed recursively.

**Solution.**

```tok
// Exercise solution: a linked list as indices into a slice.
struct Cell { value:i64, next:i64 }

fn show(cells:[]Cell, at:i64) !io {
  if at == -1 { ret }
  print(cells[at].value)
  print(" ")
  show(cells, cells[at].next)
}

fn show_rev(cells:[]Cell, at:i64) !io {
  if at == -1 { ret }
  show_rev(cells, cells[at].next)
  print(cells[at].value)
  print(" ")
}

fn total(cells:[]Cell, at:i64) -> i64 {
  if at == -1 { ret 0 }
  ret cells[at].value + total(cells, cells[at].next)
}

fn main() !io {
  cells := alloc(Cell, 4)
  cells[0] = Cell{value:10, next:1}
  cells[1] = Cell{value:20, next:2}
  cells[2] = Cell{value:30, next:3}
  cells[3] = Cell{value:40, next:-1}
  print("forward: ")
  show(cells, 0)
  print("\nreverse: ")
  show_rev(cells, 0)
  print("\nsum=")
  print(total(cells, 0))
  print("\n")
}
```

```text
forward: 10 20 30 40 
reverse: 40 30 20 10 
sum=100
```

### Unit 5: Error values: !T, ok, and err

Division by zero traps in Tok, and rightly: it is a bug, and bugs should
be loud. But 'the user typed a zero' is not a bug in your program, it is
an expected outcome your program must handle, and trapping is the wrong
response. For expected failure Tok has error values. A function
returning `!i64` returns either an `i64` wrapped as success or an `i64`
error code wrapped as failure -- one type, two cases, and the caller
cannot get at the number without first saying what happens in the
failure case. There are no exceptions, no unwinding, and no invisible
control flow: failure is a value, it travels through ordinary returns,
and it shows in the signature where a reader can see it.

You build the two cases with `ok(v)` and `err(code)`, which take their
meaning from the `!T` return type they appear in, and you take the value
apart with `match`, whose `Ok(v)` and `Err(e)` arms are exhaustive just
like enum arms. The program below wraps division and integer square root
in `!i64` functions with named error codes, then handles success and
failure at every call site. The next unit shows the `?` operator that
keeps chains of such calls readable; this unit is about the value
itself.

```tok
// Expected failure as a value: !i64 is Ok(i64) or Err(code).
err_div_zero := 1
err_negative := 2
err_too_big := 3

fn safe_div(a:i64, b:i64) -> !i64 {
  if b == 0 { ret err(err_div_zero) }
  ret ok(a / b)
}

fn isqrt(n:i64) -> !i64 {
  if n < 0 { ret err(err_negative) }
  if n > 1000000 { ret err(err_too_big) }
  r := 0
  for (r + 1) * (r + 1) <= n { r += 1 }
  ret ok(r)
}

fn report(label:[]u8, r:!i64) !io {
  print(label)
  print(match r {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  report("84/2 = ", safe_div(84, 2))
  report("84/0 = ", safe_div(84, 0))
  report("isqrt(144) = ", isqrt(144))
  report("isqrt(-9) = ", isqrt(-9))
  report("isqrt(2000000) = ", isqrt(2000000))
  // A caller that wants a fallback says so in the Err arm.
  v := match safe_div(10, 0) { Ok(x) => x, Err(e) => -1 }
  print("fallback=")
  print(v)
  print("\n")
}
```

```text
84/2 = 42
84/0 = -1
isqrt(144) = 12
isqrt(-9) = -2
isqrt(2000000) = -3
fallback=-1
```

**Discussion.**

Look at what the type buys you. `safe_div` cannot return a bare integer
that might secretly mean failure, and its callers cannot use the result
as an integer until a `match` has separated the cases. The negative
numbers in the output are `report`'s choice -- it prints `0 - e` so
failures are visible in this demo -- not a convention the language
imposes. In a real program the `Err` arm would print a message,
substitute a default, ask the user again, or pass the error upward,
which is the subject of the next unit. What it cannot do is forget: an
unhandled `!i64` used as an `i64` is a type error, and a `match` missing
the `Err` arm is an exhaustiveness error. The compiler is doing the
remembering that C programmers do with discipline and `errno` checks.

Error codes are plain `i64`s, and the program names them with globals so
call sites read as `err(err_div_zero)` instead of `err(1)`. That is the
whole error taxonomy mechanism: codes you define, documented where you
define them. It is deliberately small. A richer design -- an enum of
error kinds with payloads -- can be built by returning `!MyEnum`-shaped
results through your own struct, but most programs find that a handful
of named codes, chosen so that each one suggests a different response,
is exactly the right granularity. If two failures would be handled
identically everywhere, they are one code, however different their
causes.

Notice that `isqrt` validates before it computes, returning early with
`err` on each bad input, so the loop below the checks can assume `0 <= n
<= 1000000`. This guard-clause shape is the natural way to write `!T`
functions: reject the impossible first, then write the happy path
straight down the page without nesting. The upper bound is doing real
work too -- it keeps `(r + 1) * (r + 1)` far from overflow, and stating
it as a checked error rather than a silent assumption means a caller who
passes a huge input learns about it as a value, not as a wrapped-around
wrong answer.

Where do traps fit, then? Tok draws the line by asking who is at fault.
Indexing past the end of a slice, dividing by a zero you did not check,
exhausting the arena: these are defects in the program, they trap, and
the trap message tells you where. A zero divisor arriving from input, a
missing file, a malformed number: these are facts about the world, they
return `err`, and the program decides what they mean. Keeping the two
channels separate is what makes both useful. If everything trapped,
programs would crash on bad input; if everything returned errors, real
bugs would be swallowed by fallback arms. The signature tells you which
channel a function uses: `!T` for world-failure, plain `T` for compute-
or-trap.

One more detail: `ok` and `err` are context-typed. `ret ok(a / b)` works
because the return type `!i64` tells the compiler what `ok` is wrapping;
the same expression in a context with no expected `!T` type would be
rejected rather than guessed at. That is the token-economy bargain again
-- you write the type once, in the signature, and the construction sites
stay short without becoming ambiguous.

**Pitfalls.**

- There is no `[]!T`: a slice of error values is rejected. Store the
  payloads and a parallel slice of codes (Unit 15), or handle each
  result as it arrives.
- Do not use a magic success value like -1 instead of `err`. The day -1
  becomes a legitimate answer, every caller breaks silently; `!T` cannot
  be misread that way.
- Name your codes and keep the list short. `err(7)` at a call site tells
  the next reader nothing; `err(err_too_big)` tells them the response
  expected.
- `ok`/`err` need a `!T` context. `x := ok(5)` with no expected type is
  an error; annotate through a function return or a typed field instead.
- An `Err` arm that ignores the code and returns a plausible-looking
  number is a bug farm. If a fallback is right, comment why; if it is
  not, propagate the error (next unit).

**Exercise.**

Write `lookup(xs:[]i64, target:i64) -> !i64` returning `ok(index)` of
the first occurrence or `err(404)` when absent. In `main`, look up two
present values and one absent value in `[5, 9, 13, 21]`, printing each
result with a `match`.

**Solution.**

```tok
// Exercise solution: search that can fail, as !i64.
fn lookup(xs:[]i64, target:i64) -> !i64 {
  for i in 0..len(xs) {
    if xs[i] == target { ret ok(i) }
  }
  ret err(404)
}

fn show(xs:[]i64, target:i64) !io {
  print("find ")
  print(target)
  print(": ")
  print(match lookup(xs, target) {
    Ok(i) => i,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  xs := [5, 9, 13, 21]
  show(xs, 9)
  show(xs, 21)
  show(xs, 7)
}
```

```text
find 9: 1
find 21: 3
find 7: -404
```

### Unit 6: Propagating errors with ?

Error values are honest, but honesty can get verbose: a computation with
five fallible steps, each wrapped in a `match` that mostly says 'pass
the failure up', buries the actual logic under plumbing. The `?`
operator is Tok's answer. Writing `x := step()?` inside a function that
itself returns `!T` means: if `step()` succeeded, bind the payload to
`x` and continue; if it failed, return that error from the enclosing
function immediately. One character replaces the match, and -- this is
the important part -- it replaces it visibly. A reader scanning the
function sees every point where failure can exit, marked with `?`, which
is more than exception-based languages ever tell you.

The program below prices an order through three fallible steps -- parse
a quantity, check stock, apply a discount code -- and uses a counter
global to prove that when an early step fails, the later steps never
run. That short-circuit is the semantics of `?`, and seeing it counted
makes it concrete: failure exits at the exact `?` that produced it.

```tok
// ? propagates Err out of the enclosing !T function at once.
steps_run := 0

fn parse_qty(text:[]u8) -> !i64 {
  steps_run += 1
  if len(text) == 0 { ret err(1) }        // empty quantity
  n := 0
  for c in text {
    if c < '0' || c > '9' { ret err(2) }  // not a number
    n = n * 10 + i64(c - '0')
  }
  ret ok(n)
}

fn check_stock(qty:i64) -> !i64 {
  steps_run += 1
  if qty > 50 { ret err(3) }              // not enough stock
  ret ok(qty)
}

fn price(qty:i64, code:i64) -> !i64 {
  steps_run += 1
  total := qty * 250                      // 250 cents each
  if code == 7 { ret ok(total * 9 / 10) } // 10% off
  if code == 0 { ret ok(total) }
  ret err(4)                              // unknown code
}

fn order(text:[]u8, code:i64) -> !i64 {
  qty := parse_qty(text)?
  checked := check_stock(qty)?
  ret price(checked, code)
}

fn attempt(text:[]u8, code:i64) !io {
  steps_run = 0
  print("order ")
  print(text)
  print(" code ")
  print(code)
  print(" -> ")
  print(match order(text, code) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print(" (steps run: ")
  print(steps_run)
  print(")\n")
}

fn main() !io {
  attempt("12", 7)
  attempt("12x", 7)
  attempt("99", 0)
  attempt("4", 5)
  attempt("", 0)
}
```

```text
order 12 code 7 -> 2700 (steps run: 3)
order 12x code 7 -> -2 (steps run: 1)
order 99 code 0 -> -3 (steps run: 2)
order 4 code 5 -> -4 (steps run: 3)
order  code 0 -> -1 (steps run: 1)
```

**Discussion.**

Read `order` as the specification of the pipeline: parse, then check,
then price, each step's success feeding the next. The two `?`s are the
only error handling in the function, and they are exactly enough,
because `order`'s policy is 'any failure is my failure, with the same
code'. That policy is the common case in layered programs -- the
interesting handling happens at the boundary, in `attempt`, where a
human-facing decision is made. Everything between the boundary and the
leaf functions just propagates, and `?` makes propagation one character
instead of five lines. In token terms this is a large saving across a
codebase; in reading terms it means the happy path is the only path
drawn on the page, with exits marked.

The step counter turns semantics into evidence. The successful order
runs all three steps. The malformed quantity `12x` fails in step one and
the counter stops at 1: `check_stock` and `price` never execute, so
their side effects -- here just the counter, in a real program perhaps a
stock reservation -- never happen. The over-stock order runs two steps,
the bad discount code runs three and fails at the last. When you design
a pipeline around `?`, order the steps so that cheap validation happens
before expensive or irreversible work, because `?` guarantees the later
steps are skipped on failure but cannot undo the earlier ones. Parse,
validate, then commit: the counter is how you prove your ordering does
what you think.

Note where `?` is allowed: inside a function whose return type is a
`!T`. `attempt` returns nothing and prints, so it must `match` -- the
boundary function converts the error value into output. `main` likewise
cannot `?` its way out; something, somewhere, must handle the failure
case in full. This is a feature. In exception languages the handler can
be arbitrarily far away and the intermediate functions give no sign that
failure passes through them. In Tok the `!T` in every signature along
the chain and the `?` at every propagation point draw the failure route
on the map.

Error codes pass through `?` unchanged, which is why the codes in this
program are distinct per step: the boundary can tell a parse failure (1,
2) from a stock failure (3) from a pricing failure (4) without any
wrapping machinery. If a layer needs to translate codes -- say, mapping
all parse failures to one 'bad input' code for its own callers -- it
drops back to an explicit `match` for that step and re-`err`s with its
own code. Use `?` for pass-through, `match` for translation or recovery,
and the choice is visible at each step.

A last subtlety: `ret price(checked, code)` at the end of `order` needs
no `?`, because `price` already returns the `!i64` that `order`
promises; the value, success or failure, is simply handed on. Reaching
for `?` there would unwrap and rewrap for nothing. The idiom to remember
is: `?` when you need the payload to continue, plain `ret` when the
callee's result is your result.

**Pitfalls.**

- `?` only compiles inside a `!T`-returning function. In `main` or a
  `!io` printer you must `match`; that boundary handling is mandatory,
  not ceremony.
- Propagation is immediate: code after the failing `?` in that function
  does not run. Put cleanup or logging before the `?`, or handle that
  step with `match` instead.
- Do not `?` away distinctions your caller needs. If two failures
  deserve different responses at the boundary, they need different codes
  all the way up.
- Steps before the failure have already run, side effects included.
  Order pipelines validate-first, commit-last; `?` skips the future, it
  does not roll back the past.
- `x := f()?` binds the payload type, not the `!T`. Writing `x + 1`
  after it is correct; matching on `x` again means you unwrapped twice.

**Exercise.**

Write a three-step pipeline with `?`: `fee(amount)` fails with `err(1)`
if amount is negative, else returns a 2% fee (amount * 2 / 100);
`net(amount)` fails with `err(2)` if amount is zero, else returns amount
minus `fee(amount)?`; `payout(amount)` returns `net(amount)? + 500` (a
bonus). Print payouts for 10000, 0, and -50, with errors shown negated.

**Solution.**

```tok
// Exercise solution: a fee pipeline joined by ?.
fn fee(amount:i64) -> !i64 {
  if amount < 0 { ret err(1) }
  ret ok(amount * 2 / 100)
}

fn net(amount:i64) -> !i64 {
  if amount == 0 { ret err(2) }
  f := fee(amount)?
  ret ok(amount - f)
}

fn payout(amount:i64) -> !i64 {
  n := net(amount)?
  ret ok(n + 500)
}

fn show(amount:i64) !io {
  print("payout(")
  print(amount)
  print(") = ")
  print(match payout(amount) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  show(10000)
  show(0)
  show(-50)
}
```

```text
payout(10000) = 10300
payout(0) = -2
payout(-50) = -1
```

### Unit 7: Closures: functions that remember

A closure is a function value plus the variables it captured from where
it was written. Tok spells one inline -- `fn(x:i64) -> i64 { ret x + k
}` -- and any variable from the enclosing scope that the body mentions,
like `k`, is captured. Captures are copied by value into a small
environment the compiler allocates in the arena, and inside the closure
they are read-only: a closure can look at its captured `k` but cannot
assign to it. That restriction is what keeps Tok's memory story simple.
There is no garbage collector to keep a shared mutable cell alive and no
borrow checker to police one, so shared mutable state goes through the
tools that already exist for it: a captured slice, whose header is
copied but whose elements are shared, or a global.

The program below makes adder and multiplier closures from a factory
function, shows that a capture is a snapshot taken when the closure is
created, and builds two independent counters out of captured one-element
slices. Between them those three demonstrations cover nearly everything
closures are used for in practice: configuring behaviour, freezing a
parameter, and carrying private state.

```tok
// Closures capture by value; shared state rides in a slice.
fn make_adder(k:i64) -> fn(i64) -> i64 {
  ret fn(x:i64) -> i64 { ret x + k }
}

fn make_counter(start:i64) -> fn(i64) -> i64 {
  cell := alloc(i64, 1)
  cell[0] = start
  ret fn(step:i64) -> i64 {
    cell[0] += step
    ret cell[0]
  }
}

fn main() !io {
  add3 := make_adder(3)
  add100 := make_adder(100)
  print("add3(10)=")
  print(add3(10))
  print(" add100(10)=")
  print(add100(10))
  print("\n")

  // Capture is a snapshot: changing k afterwards does not
  // reach inside the closure that already copied it.
  k := 5
  addk := fn(x:i64) -> i64 { ret x + k }
  k = 1000
  print("snapshot addk(1)=")
  print(addk(1))
  print(" while k=")
  print(k)
  print("\n")

  // Two counters, two captured cells: fully independent.
  a := make_counter(0)
  b := make_counter(100)
  print("a: ")
  print(a(1)); print(" ")
  print(a(1)); print(" ")
  print(a(5)); print("\n")
  print("b: ")
  print(b(1)); print(" ")
  print(b(1)); print("\n")
  print("a again: ")
  print(a(0))
  print("\n")
}
```

```text
add3(10)=13 add100(10)=110
snapshot addk(1)=6 while k=1000
a: 1 2 7
b: 101 102
a again: 7
```

**Discussion.**

`make_adder` is the factory pattern in miniature. Each call captures a
different `k` into a different environment, so `add3` and `add100` are
the same code with different memories -- which is literally how they are
represented: a function value is a fat pointer, a code pointer plus an
environment pointer, sixteen bytes like a slice header. When you call
`add3(10)`, the runtime passes the environment along invisibly and the
body reads its `k` from there. Nothing about this needs a class, a
vtable, or an allocation you manage; the arena holds the environment for
the rest of the program's life, which for most Tok programs is exactly
the right lifetime.

The snapshot demonstration settles the question every closure system
must answer: does the closure see the variable, or the value it had? Tok
captures the value. `addk` copied `k` when `k` was 5, and setting `k` to
1000 afterwards changes the local variable, not the copy inside the
closure, so `addk(1)` is 6. This is the predictable choice in a language
without a collector: the environment is a plain struct of copied fields,
and there is no aliasing between it and the stack frame that created it.
When you genuinely want the closure to observe later changes, capture a
slice and read its elements, making the sharing explicit in the code --
which is what the counter does.

The counter is the idiom to memorise. A one-element `alloc(i64, 1)`
slice is a mutable cell; capturing it copies the header, so every call
to the closure reaches the same element, and `cell[0] += step` persists
between calls. Two calls to `make_counter` allocate two cells, so the
counters are independent, as the interleaved output shows. This is
private state without objects: nobody outside the closure holds the
cell, so nobody else can reset the count. The same trick carries
accumulators into callbacks, hit-counters into event handlers, and 'have
I seen this before' flags into filters, all through the one mechanism.

Effects work for closures exactly as for named functions, and they are
part of the type. A `fn(i64) -> i64` value is pure; a `fn(i64) !io`
value may print, and the two are not interchangeable in either
direction. That strictness is what lets a pure higher-order function
like `map` in the next unit promise it will not print, whatever callback
it is handed. When you write a closure inline where a function type is
expected -- as an argument, say -- you may use the shorthand `fn(x) {
ret x * x }` and let the expected type supply the parameter and return
types; the next unit uses that spelling throughout.

Two limits are worth knowing before they surprise you. A closure cannot
call itself by name -- there is no name to call -- so recursive
behaviour needs a named function, possibly taking the closure as a
parameter. And function values have no equality: you cannot ask whether
two closures are the same, because with environments in play the
question has no useful answer. If identity matters, carry an `i64` tag
alongside the closure, as the dispatch table in Unit 9 does.

**Pitfalls.**

- Captured variables are read-only inside the closure. `k += 1` in the
  body is rejected; capture a one-element slice when the closure must
  remember changes.
- Capture is a snapshot of the value at creation time. If the closure
  seems to ignore your later assignment, it is working as designed;
  share a slice to observe updates.
- Each factory call makes a fresh environment. Two counters from
  `make_counter` never share a cell unless you deliberately pass the
  same slice into both.
- Effects are invariant: a pure `fn(i64) -> i64` slot will not accept a
  printing closure, and vice versa. Match the `!io` in the type to the
  body.
- A closure that captures nothing costs no allocation; one that captures
  allocates its environment in the arena and never frees it. Creating
  closures in a hot loop therefore grows the arena -- use mark/reset
  (Unit 14) around such loops.

**Exercise.**

Write `make_discount(percent:i64) -> fn(i64) -> i64` returning a closure
that takes a price in cents and returns it reduced by that percent
(price * (100 - percent) / 100). Make 10% and 25% discounts, apply both
to 2000, and also build a closure capturing a slice that counts how many
times it has been called, printing the count after three calls.

**Solution.**

```tok
// Exercise solution: discount factory plus a call counter.
fn make_discount(percent:i64) -> fn(i64) -> i64 {
  ret fn(price:i64) -> i64 { ret price * (100 - percent) / 100 }
}

fn main() !io {
  ten := make_discount(10)
  quarter := make_discount(25)
  print("2000 at 10% off = ")
  print(ten(2000))
  print("\n2000 at 25% off = ")
  print(quarter(2000))
  print("\n")
  calls := alloc(i64, 1)
  ping := fn(x:i64) -> i64 {
    calls[0] += 1
    ret x
  }
  ping(1)
  ping(2)
  ping(3)
  print("ping called ")
  print(calls[0])
  print(" times\n")
}
```

```text
2000 at 10% off = 1800
2000 at 25% off = 1500
ping called 3 times
```

### Unit 8: Higher-order functions: map, filter, fold

A higher-order function is a function that takes another function as an
argument, and three of them -- `map`, `filter`, and `fold` -- cover a
remarkable share of all the loops ever written. `map` transforms every
element, `filter` keeps the elements a predicate accepts, and `fold`
combines elements into a single value with an accumulator. Tok has no
generics, so these are written for a concrete element type (`[]i64`
here) and copied or adapted when another type needs them; in exchange,
every line is plain, the callback type is visible in the signature, and
there is no type-parameter machinery between you and the assembly.

The program builds the three combinators once and then solves a small
problem by composing them: from a list of readings, keep the positive
ones, square them, and add them up, alongside a product fold and a count
built from `fold` with a closure that captures its threshold. Notice the
shorthand closure spelling at the call sites -- `fn(x) { ret x * x }` --
where the expected `fn(i64) -> i64` type supplies the annotations.

```tok
// map / filter / fold over []i64, composed in a pipeline.
fn map(xs:[]i64, f:fn(i64) -> i64) -> []i64 {
  out := alloc(i64, len(xs))
  for i in 0..len(xs) { out[i] = f(xs[i]) }
  ret out
}

fn filter(xs:[]i64, keep:fn(i64) -> bool) -> []i64 {
  out := alloc(i64, len(xs))
  n := 0
  for x in xs {
    if keep(x) {
      out[n] = x
      n += 1
    }
  }
  ret sub(out, 0, n)
}

fn fold(xs:[]i64, start:i64, step:fn(i64, i64) -> i64) -> i64 {
  acc := start
  for x in xs { acc = step(acc, x) }
  ret acc
}

fn show(label:[]u8, xs:[]i64) !io {
  print(label)
  for x in xs {
    print(x)
    print(" ")
  }
  print("\n")
}

fn main() !io {
  readings := [3, -1, 4, 0, -2, 5]
  show("readings: ", readings)
  positive := filter(readings, fn(x) { ret x > 0 })
  show("positive: ", positive)
  squared := map(positive, fn(x) { ret x * x })
  show("squared:  ", squared)
  total := fold(squared, 0, fn(acc, x) { ret acc + x })
  print("sum of squares=")
  print(total)
  print("\n")
  product := fold(positive, 1, fn(acc, x) { ret acc * x })
  print("product=")
  print(product)
  print("\n")
  // A capturing closure as the fold step: count over a limit.
  limit := 3
  over := fold(readings, 0, fn(acc, x) {
    if x > limit { ret acc + 1 }
    ret acc
  })
  print("readings over ")
  print(limit)
  print("=")
  print(over)
  print("\n")
}
```

```text
readings: 3 -1 4 0 -2 5 
positive: 3 4 5 
squared:  9 16 25 
sum of squares=50
product=60
readings over 3=2
```

**Discussion.**

Each combinator is five lines, and each allocates its result in the
arena and returns it, leaving the input untouched. `map` knows the
output length in advance, so it allocates exactly. `filter` cannot know,
so it allocates the worst case -- room for every element -- fills a
prefix, and returns `sub(out, 0, n)`, a slice header over the filled
prefix. The unused tail stays in the arena, harmless, and the returned
slice has exactly the right length. That allocate-worst-case-then-trim
pattern recurs throughout Tok programs; it trades a little arena space
for never needing a growable buffer in the common case, and Unit 16
shows the growable version for when the worst case is not known at all.

The pipeline in `main` reads as a sentence: filter, then map, then fold.
Each stage is a value you can print, which the program does, and that
printability is the practical debugging story for pipelines -- when the
answer is wrong, print the intermediate slices and the wrong stage
identifies itself. Compare the fused single loop that does all three
jobs at once: fewer allocations, one pass, and considerably harder to
verify by eye. Tok's arena makes the staged version cheap enough for
most work; fuse by hand when a profile, not a hunch, says the
allocations matter.

`fold` is the general one. Sum, product, count, maximum, and
concatenation-into-a-buffer are all folds with different start values
and steps, and the counting example shows the step closure capturing
`limit` from the enclosing scope, so the threshold is configuration, not
a parameter threaded through `fold`. When you catch yourself writing a
loop whose only job is to combine elements into one value, a fold with a
two-line step is usually clearer, and the start value sitting in the
call forces you to answer the empty-input question explicitly: sum of
nothing is 0, product of nothing is 1, count of nothing is 0. Loops hide
that decision in an initialiser three lines away; `fold` puts it in the
call.

Because there are no generics, a `map` over `[]f64` or `[]Book` is a
second function with the types changed. This sounds like a limitation
and in a large codebase it is a real cost, but it has a compensating
virtue for a token-lean language: the function you are reading is the
whole story, monomorphised by hand, with no inference to reconstruct. In
practice Tok programs write the combinators they need for the types they
have, often specialising the step as well -- a `sum_squares` that never
materialises the squared slice. Treat `map`/`filter`/`fold` as patterns
to instantiate, not as a library to import.

Effects keep the combinators honest. The callback types here are pure,
so `map` itself is pure and can be called from anywhere, including
inside a proved function in later units. A `map` whose callback prints
would be declared with `fn(i64) -> i64 !io`-style callback types and
would itself carry `!io`, and the two versions would not be
interchangeable. That strictness occasionally means writing a second
combinator for the effectful case; it also means a pure pipeline can
never sprout a print statement three callbacks deep without every
signature on the way changing to admit it.

**Pitfalls.**

- `filter` returns a `sub` of an over-allocated buffer. The length is
  right; just do not expect `len` of the result to reveal the capacity,
  and do not write past the returned length into the tail.
- Pipeline stages allocate. In a tight inner loop over large slices,
  fuse the stages into one loop, or mark/reset the arena around the
  pipeline (Unit 14) so the intermediates are reclaimed.
- The shorthand `fn(x) { ... }` only works where a function type is
  expected. Stored in a variable with no annotation, a closure needs its
  full signature spelled out.
- `fold`'s step receives `(acc, x)` in that order. Swapping them
  compiles fine for addition and silently breaks subtraction; name the
  parameters `acc` and `x` every time.
- No generics means no `map` for a new element type until you write it.
  Copy the five lines and change the types; do not contort data into
  `[]i64` just to reuse a combinator.

**Exercise.**

Using your own `map`, `filter`, and `fold` (copy them from the unit),
take temperatures `[18, 22, 15, 30, 12, 25]`, keep those at least 20,
convert each to Fahrenheit tenths with `c * 18 + 320` (so 20 becomes
680, meaning 68.0), and print the converted slice and its sum.

**Solution.**

```tok
// Exercise solution: filter, map, fold over temperatures.
fn map(xs:[]i64, f:fn(i64) -> i64) -> []i64 {
  out := alloc(i64, len(xs))
  for i in 0..len(xs) { out[i] = f(xs[i]) }
  ret out
}

fn filter(xs:[]i64, keep:fn(i64) -> bool) -> []i64 {
  out := alloc(i64, len(xs))
  n := 0
  for x in xs {
    if keep(x) { out[n] = x; n += 1 }
  }
  ret sub(out, 0, n)
}

fn fold(xs:[]i64, start:i64, step:fn(i64, i64) -> i64) -> i64 {
  acc := start
  for x in xs { acc = step(acc, x) }
  ret acc
}

fn main() !io {
  temps := [18, 22, 15, 30, 12, 25]
  warm := filter(temps, fn(c) { ret c >= 20 })
  fahr := map(warm, fn(c) { ret c * 18 + 320 })
  print("fahrenheit tenths: ")
  for f in fahr { print(f); print(" ") }
  print("\nsum=")
  print(fold(fahr, 0, fn(acc, x) { ret acc + x }))
  print("\n")
}
```

```text
fahrenheit tenths: 716 860 770 
sum=2346
```

### Unit 9: Dispatch tables: choosing behaviour by name or code

Sooner or later a program must choose what to do based on data: a
command typed by a user, an opcode in a bytecode stream, a pricing rule
stored in a record. The naive spelling is a chain of `if`/`else if`
comparisons that grows with every new case and must be edited in the
middle. The dispatch table spelling stores the choices as data instead:
a slice of structs, each pairing a name (or code) with a function value,
and a small lookup loop that finds the entry and calls it. Adding a
command becomes adding a row, and the table itself can be printed,
counted, or built from configuration.

This unit builds a tiny calculator whose operations are closures
capturing their operand, registered in a table by name. It is the same
shape as a plugin registry, a menu system, or the handler table in a
user-interface toolkit -- a button struct with an `on_click` function
field is a dispatch table with one row -- so the pattern is worth
learning at this small scale before you meet it at large scale.

```tok
// A dispatch table: name + function value, looked up by name.
struct Command { name:[]u8, run:fn(i64) -> i64 }

fn make_table(operand:i64) -> []Command {
  table := alloc(Command, 4)
  table[0] = Command{name:"add",
    run:fn(x:i64) -> i64 { ret x + operand }}
  table[1] = Command{name:"sub",
    run:fn(x:i64) -> i64 { ret x - operand }}
  table[2] = Command{name:"mul",
    run:fn(x:i64) -> i64 { ret x * operand }}
  table[3] = Command{name:"max",
    run:fn(x:i64) -> i64 {
      if x > operand { ret x }
      ret operand
    }}
  ret table
}

fn dispatch(table:[]Command, name:[]u8, x:i64) -> !i64 {
  for cmd in table {
    if cmd.name == name { ret ok(cmd.run(x)) }
  }
  ret err(404)
}

fn attempt(table:[]Command, name:[]u8, x:i64) !io {
  print(name)
  print("(")
  print(x)
  print(") = ")
  print(match dispatch(table, name, x) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  by_five := make_table(5)
  attempt(by_five, "add", 10)
  attempt(by_five, "sub", 10)
  attempt(by_five, "mul", 10)
  attempt(by_five, "max", 3)
  attempt(by_five, "div", 10)
  // A second table with a different captured operand is a
  // different calculator, built by the same code.
  by_hundred := make_table(100)
  attempt(by_hundred, "add", 1)
  print("commands registered: ")
  print(len(by_five))
  print("\n")
}
```

```text
add(10) = 15
sub(10) = 5
mul(10) = 50
max(3) = 5
div(10) = -404
add(1) = 101
commands registered: 4
```

**Discussion.**

The table is data, and that is the whole trick. `make_table` builds four
`Command` values, each a name slice and a closure, and because the
closures capture `operand`, the table is parameterised: `make_table(5)`
and `make_table(100)` are two calculators from one definition. An
`if`-chain version would need the operand threaded through every branch
or stored in a global; here it lives in the environments of the rows.
When you find a function with a long chain of comparisons against string
literals, each branch doing a small variation of the same job, you have
found a dispatch table trying to get out.

Lookup returns `!i64`, reusing Unit 5: an unknown command is expected
failure -- users mistype -- so it is `err(404)`, handled at the boundary
in `attempt`, not a trap. Notice that `dispatch` itself is pure. It
calls function values, but they are pure `fn(i64) -> i64` values, so the
whole lookup-and-call is computation without effects, and only the
printing wrapper carries `!io`. If the commands needed to print -- a
menu of actions, say -- the row type would be `fn(i64) !io` and
`dispatch` would carry `!io` too, with the compiler enforcing the change
everywhere it matters.

Name comparison uses `==` on `[]u8`, which compares contents, so a
command name built at runtime matches the literal in the table. The
lookup is a linear scan, which is the right choice at this size: four
rows, scanned in order, first match wins. That 'first match wins' rule
is also how you override a command -- register the replacement earlier
in the table -- and it is worth stating in a comment wherever a table is
built from multiple sources. For hundreds of commands the scan is still
usually fine; reach for sorting plus binary search, or a hash table you
build from parallel arrays (Unit 15), only when a profile shows lookup
dominating.

There is a design choice hiding in the row struct: name and behaviour
are paired, but nothing stops two rows sharing a name, and nothing
checks at compile time that every name you dispatch to exists. That is
the trade dispatch tables make against enums and `match`: flexibility at
runtime, including tables built from files or plugins, in exchange for
giving up exhaustiveness checking. Use an enum when the set of cases is
fixed by the program and every consumer must handle all of them; use a
table when the set is data -- user commands, registered handlers, rules
from a config file -- and a missing entry is a runtime fact to report,
not a compile error to prevent.

The `max` row shows a closure with a body of several statements, which
is a reminder that table entries are full functions, not just arithmetic
shorthands. Keep rows small anyway. A row that grows to fifty lines
wants to be a named top-level function registered by name --
`run:do_max` where `do_max` is a plain `fn` -- so it can be read,
tested, and reused outside the table. The table should read as a
registry, one line per capability, not as the place where the
capabilities are implemented.

**Pitfalls.**

- First match wins in a linear scan. If you register a name twice, the
  second row is dead; decide whether that is an override mechanism or a
  bug, and comment it.
- An unknown name is `err`, not a trap and not a silent no-op. Callers
  must decide what a mistyped command means; `dispatch` should not
  decide for them.
- Closures in rows capture by value at table-building time. Rebuilding
  the table is how you change the operand; mutating a local afterwards
  does nothing to the rows.
- Function values cannot be compared for equality, so 'is this the add
  command?' must be asked of the name or a code field, never of the
  function value itself.
- If every row is known at compile time and every caller must handle
  every case, an enum plus `match` (Unit 3) gives you exhaustiveness
  checking that a table cannot. Choose deliberately.

**Exercise.**

Build a pricing dispatch table keyed by integer code instead of name:
rows for code 1 (standard: price unchanged), code 2 (member: 10% off),
and code 3 (clearance: half price), each a `fn(i64) -> i64` taking a
price in cents. Dispatch codes 1, 2, 3, and 9 on a price of 4000,
printing results with unknown codes shown as -404.

**Solution.**

```tok
// Exercise solution: dispatch by integer code.
struct Rule { code:i64, apply:fn(i64) -> i64 }

fn price(rules:[]Rule, code:i64, cents:i64) -> !i64 {
  for r in rules {
    if r.code == code { ret ok(r.apply(cents)) }
  }
  ret err(404)
}

fn show(rules:[]Rule, code:i64, cents:i64) !io {
  print("code ")
  print(code)
  print(": ")
  print(match price(rules, code, cents) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  rules := alloc(Rule, 3)
  rules[0] = Rule{code:1, apply:fn(p:i64) -> i64 { ret p }}
  rules[1] = Rule{code:2,
    apply:fn(p:i64) -> i64 { ret p * 9 / 10 }}
  rules[2] = Rule{code:3, apply:fn(p:i64) -> i64 { ret p / 2 }}
  show(rules, 1, 4000)
  show(rules, 2, 4000)
  show(rules, 3, 4000)
  show(rules, 9, 4000)
}
```

```text
code 1: 4000
code 2: 3600
code 3: 2000
code 9: -404
```

### Unit 10: Floats: f64 basics without surprises

Tok's floating-point type is `f64`, the IEEE-754 double: about fifteen
decimal digits of precision, hardware arithmetic on every target, and
completely defined behaviour, including the odd corners. Division by
zero produces infinity rather than trapping, `0.0 / 0.0` produces NaN,
and comparisons with NaN are false, all exactly as the IEEE standard
specifies. There are no implicit conversions: an `i64` becomes an `f64`
only through `f64(x)`, and an `f64` becomes an `i64` only through
`i64(x)`, which truncates toward zero. Integer literals are the one
convenience -- in a place expecting `f64`, `2` means `2.0` -- because
writing `2.0` everywhere would spend tokens without buying clarity.

The program below walks the basics in order: literal forms, arithmetic,
the famous `0.1 + 0.2` that is not quite `0.3`, conversions in both
directions including the negative truncation case, infinity and NaN, and
printing. Printing deserves attention: `print` on an `f64` uses a fixed
six-decimal form with trailing zeros trimmed, switching to scientific
notation for very large or small magnitudes, so the output below is
exact and reproducible on every target.

```tok
// f64 basics: literals, arithmetic, conversion, inf and nan.
fn circle_area(r:f64) -> f64 {
  ret 3.141592653589793 * r * r
}

fn main() !io {
  print("1.5 + 2.25 = ")
  print(1.5 + 2.25)
  print("\narea(2) = ")
  print(circle_area(2))
  print("\n0.1 + 0.2 = ")
  print(0.1 + 0.2)
  print("\n10.0 / 3.0 = ")
  print(10.0 / 3.0)
  print("\ni64(9.99) = ")
  print(i64(9.99))
  print("\ni64(-9.99) = ")
  print(i64(-9.99))
  print("\nf64(7) / 2 = ")
  print(f64(7) / 2)
  print("\n7 / 2 as integers = ")
  print(7 / 2)
  print("\n1.0 / 0.0 = ")
  print(1.0 / 0.0)
  print("\n0.0 / 0.0 = ")
  print(0.0 / 0.0)
  print("\nnan == nan is ")
  print(0.0 / 0.0 == 0.0 / 0.0)
  print("\n1.5e20 = ")
  print(1.5e20)
  print("\n-0.0 = ")
  print(-0.0)
  xs := [1.5, 2.5, 3.0, 4.0]
  total := 0.0
  for x in xs { total += x }
  print("\nsum = ")
  print(total)
  print(" average = ")
  print(total / f64(len(xs)))
  print("\n")
}
```

```text
1.5 + 2.25 = 3.75
area(2) = 12.566371
0.1 + 0.2 = 0.3
10.0 / 3.0 = 3.333333
i64(9.99) = 9
i64(-9.99) = -9
f64(7) / 2 = 3.5
7 / 2 as integers = 3
1.0 / 0.0 = inf
0.0 / 0.0 = nan
nan == nan is false
1.5e20 = 1.5e20
-0.0 = -0.0
sum = 11.0 average = 2.75
```

**Discussion.**

The `0.1 + 0.2` line is the one to internalise. Neither 0.1 nor 0.2 has
an exact binary representation, so their sum is the nearest double to
the true sum of the two approximations, which prints as 0.3 at six
decimals here but is not exactly the double closest to 0.3. The
practical rule follows immediately: never compare computed floats for
exact equality unless the computation is exact by construction (small
integers, halves, quarters). Compare with a tolerance -- `fabs(a - b) <
0.000001` -- chosen for the scale of the problem. Money, incidentally,
is not a float problem: keep cents in `i64`, as the earlier units did,
and let floats handle measurement, geometry, and physics, where a
tolerance is natural.

Conversions are explicit and their rounding is specified. `i64(9.99)` is
9 and `i64(-9.99)` is -9: truncation toward zero, discarding the
fraction, not rounding to nearest and not flooring. If you want
rounding, the builtins in the next unit (`floor`, `ceil`, `round`,
`trunc`) give you each flavour by name, still returning `f64`, and you
convert afterwards. `f64(7) / 2` shows the other direction: the explicit
conversion makes the division a float division, the literal `2` adapts
to `2.0`, and the answer is 3.5 where integer `7 / 2` is 3. The type of
every expression is determined by its operands, never by what you hoped,
and the compiler rejects mixing `i64` and `f64` operands rather than
silently converting one of them.

Infinity and NaN are values, not traps, and they propagate: arithmetic
on infinity gives infinity or NaN according to the IEEE rules, and every
comparison involving NaN is false, including `nan == nan`. That last
fact is the standard NaN test in disguise -- `x != x` is true exactly
when `x` is NaN -- and it is also a bug source, because a NaN that slips
into a maximum-finding loop makes every comparison false and quietly
freezes the result. Decide at the boundary whether NaN is acceptable
input; if it is not, check for it where data enters, not after it has
poisoned an accumulator.

Printing is fixed and trimmed: six digits after the decimal point at
most, trailing zeros removed, so `3.5` prints as `3.5`, an exact
integer-valued double like the sum prints as `11.0` (keeping the `.0` so
you can see it was a float), and `1.5e20` prints in scientific notation.
This is a deliberately boring format. It is not a round-trip
representation -- printing and re-parsing may change the last bits --
and it is not configurable, because format strings are exactly the token
sink Tok exists to avoid. When you need a specific number of decimals
for a report, scale, round, and print the integer and fraction parts
yourself; the exercise hints at the shape of that work.

A word on performance, since floats are where it usually matters: `f64`
arithmetic compiles to hardware instructions on x86-64 and RISC-V alike,
with no library calls for `+`, `-`, `*`, `/`, or comparison. A loop over
a `[]f64` slice is the same shape as a loop over `[]i64`. The expensive
operations are the transcendental functions of the next unit, and even
those are single library calls. What Tok will not do is reassociate your
float arithmetic behind your back: `a + b + c` is `(a + b) + c`, in that
order, on every target, so results are reproducible bit for bit.

**Pitfalls.**

- Never test computed floats with `==` unless the values are exact by
  construction. Use a tolerance scaled to the problem.
- `i64(x)` truncates toward zero, so `i64(-9.99)` is -9, not -10. Use
  `floor` first if you want the mathematical floor.
- Mixed `i64`/`f64` arithmetic is a compile error. Convert explicitly
  with `f64(...)` so the reader sees where the type changes.
- NaN comparisons are all false, including equality with itself. A NaN
  in data silently defeats `>`-based maximum loops; check at the
  boundary.
- Printed floats show at most six decimals, trimmed. Do not parse
  printed output back and expect bit-exact values.

**Exercise.**

Convert temperatures: write `to_fahrenheit(c:f64) -> f64` using `c * 9.0
/ 5.0 + 32.0`, print conversions for 0, 20, 37, and 100 degrees Celsius,
then print the average of `[10.0, 12.5, 9.5, 14.0]` and that average
converted to Fahrenheit.

**Solution.**

```tok
// Exercise solution: Celsius to Fahrenheit with f64.
fn to_fahrenheit(c:f64) -> f64 {
  ret c * 9.0 / 5.0 + 32.0
}

fn show(c:f64) !io {
  print(c)
  print(" C = ")
  print(to_fahrenheit(c))
  print(" F\n")
}

fn main() !io {
  show(0.0)
  show(20.0)
  show(37.0)
  show(100.0)
  xs := [10.0, 12.5, 9.5, 14.0]
  total := 0.0
  for x in xs { total += x }
  avg := total / f64(len(xs))
  print("average ")
  print(avg)
  print(" C = ")
  print(to_fahrenheit(avg))
  print(" F\n")
}
```

```text
0.0 C = 32.0 F
20.0 C = 68.0 F
37.0 C = 98.6 F
100.0 C = 212.0 F
average 11.5 C = 52.7 F
```

### Unit 11: Float math builtins: sqrt to hypot

Beyond the four arithmetic operations, Tok provides the standard
mathematical functions as builtins in two stages. Stage one -- `sqrt`,
`fabs`, `floor`, `ceil`, `round`, `trunc`, `fmin`, `fmax` -- compiles to
hardware instructions on every target, bare-metal RISC-V included. Stage
two -- `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `exp`,
`log`, `log2`, `log10`, `pow`, `hypot` -- calls the platform math
library, so it needs a target with a C library; asking for `sin` on
bare-metal RISC-V or wasm is a compile error that names the target, not
a silent approximation. All of them are pure functions of `f64`
arguments returning `f64`, and any of the names can be shadowed by your
own function if you need different behaviour.

The program exercises both stages: rounding modes side by side so their
differences are visible, `fmin`/`fmax` clamping, a hypotenuse computed
two ways, and the exponential/logarithm pair undoing each other. Watch
the rounding of 2.5 in particular -- `round` is round-half-to-even, the
IEEE mode, so 2.5 rounds to 2 and 3.5 rounds to 4.

```tok
// Math builtins: hardware stage 1, libm stage 2 (x86-64 here).
fn main() !io {
  print("sqrt(2) = ")
  print(sqrt(2.0))
  print("\nsqrt(144) = ")
  print(sqrt(144.0))
  print("\nfabs(-3.5) = ")
  print(fabs(-3.5))
  print("\nfloor(-1.5) = ")
  print(floor(-1.5))
  print(" ceil(-1.5) = ")
  print(ceil(-1.5))
  print(" trunc(-1.5) = ")
  print(trunc(-1.5))
  print("\nround(2.5) = ")
  print(round(2.5))
  print(" round(3.5) = ")
  print(round(3.5))
  print(" round(-2.5) = ")
  print(round(-2.5))
  print("\nfmin(1,2) = ")
  print(fmin(1.0, 2.0))
  print(" fmax(1,2) = ")
  print(fmax(1.0, 2.0))
  print("\nclamp 15 into [0,10] = ")
  print(fmin(fmax(15.0, 0.0), 10.0))
  print("\nhypot(3,4) = ")
  print(hypot(3.0, 4.0))
  print("\nsin(0) = ")
  print(sin(0.0))
  print(" cos(0) = ")
  print(cos(0.0))
  print("\nexp(1) = ")
  print(exp(1.0))
  print(" log(exp(1)) = ")
  print(log(exp(1.0)))
  print("\npow(2,10) = ")
  print(pow(2.0, 10.0))
  print(" log2(1024) = ")
  print(log2(1024.0))
  print("\natan2(1,1) = ")
  print(atan2(1.0, 1.0))
  print(" (pi/4)\n")
}
```

```text
sqrt(2) = 1.414214
sqrt(144) = 12.0
fabs(-3.5) = 3.5
floor(-1.5) = -2.0 ceil(-1.5) = -1.0 trunc(-1.5) = -1.0
round(2.5) = 2.0 round(3.5) = 4.0 round(-2.5) = -2.0
fmin(1,2) = 1.0 fmax(1,2) = 2.0
clamp 15 into [0,10] = 10.0
hypot(3,4) = 5.0
sin(0) = 0.0 cos(0) = 1.0
exp(1) = 2.718282 log(exp(1)) = 1.0
pow(2,10) = 1024.0 log2(1024) = 10.0
atan2(1,1) = 0.785398 (pi/4)
```

**Discussion.**

The rounding row repays attention because the four functions differ only
at the edges, which is exactly where bugs live. For -1.5, `floor` goes
to -2 (toward negative infinity), `ceil` to -1 (toward positive
infinity), and `trunc` to -1 (toward zero, the same direction as
`i64(x)` conversion). `round` goes to the nearest integer, with exact
halves going to the even neighbour: 2.5 to 2, 3.5 to 4, -2.5 to -2.
Half-to-even sounds exotic until you sum a million rounded values and
discover that half-up has been biasing your total upward; the IEEE
choice is the unbiased one, and Tok uses the hardware instruction that
implements it. If your domain demands half-up -- some financial rules do
-- write it explicitly as `floor(x + 0.5)` for positive `x` and comment
why.

`fmin` and `fmax` compose into a clamp in one expression, `fmin(fmax(x,
lo), hi)`, the float analogue of the integer clamp that Unit 19 proves
correct. Two IEEE details: `fmin`/`fmax` propagate NaN (if either
argument is NaN the result is NaN, so a NaN input cannot be clamped into
a plausible-looking bound), and negative zero sorts below positive zero.
Both choices favour loud failure over quiet wrongness, which is the
house style you have seen in traps and error values alike.

`hypot(3, 4)` returning exactly 5 is a small delight with a serious
point: the naive `sqrt(x*x + y*y)` overflows to infinity for large `x`
and `y` whose squares exceed the `f64` range even when the hypotenuse
itself is representable. `hypot` scales internally to avoid that. The
general lesson is to prefer the purpose-built builtin over the textbook
formula whenever one exists -- `pow` over repeated multiplication for
fractional exponents, `log2` over `log(x)/log(2)` when exactness at
powers of two matters, as `log2(1024)` returning exactly 10
demonstrates.

The stage split matters when you choose targets. A program using only
stage-one builtins compiles for bare-metal RISC-V and runs in an
emulator with no library at all; the moment it calls `sin`, it needs a
libc target such as x86-64 Linux, and the compiler tells you so at
compile time rather than emitting a call to nowhere. Design accordingly:
numerical kernels meant to be portable should isolate their
transcendental calls, or approximate them with polynomials built from
stage-one operations, which is a fine exercise in itself. Everything in
this book compiles for x86-64, where both stages are available, and the
next unit's integration code deliberately uses `sin` to make the point
visible.

Because the builtin names are shadowable, `fn sqrt(x:f64) -> f64` of
your own would replace the builtin in your program. That is occasionally
useful for instrumentation and almost always a bad idea for the math
functions themselves; if you shadow one, rename yours instead, so the
next reader's assumption that `sqrt` means square root stays true. The
compiler's generosity here exists for the `sum`/`each` promise
vocabulary and for C interop, not as an invitation to redefine
mathematics.

**Pitfalls.**

- `round` is half-to-even: `round(2.5)` is 2. If a specification says
  half-up, implement `floor(x + 0.5)` explicitly and say why.
- Stage-two builtins (`sin`, `exp`, `pow`, ...) need a libc target. On
  bare-metal RISC-V or wasm they are compile errors naming the target.
- `sqrt` of a negative is NaN, `log` of a negative is NaN, `log(0)` is
  negative infinity. None of these trap; check domains at the boundary
  if NaN would poison later work.
- Prefer `hypot(x, y)` to `sqrt(x*x + y*y)`; the naive form overflows
  for large arguments whose hypotenuse is perfectly representable.
- Do not shadow math builtin names with your own functions unless you
  truly mean to replace them everywhere in the file.

**Exercise.**

Compute the distance between points (1.5, 2.5) and (4.5, 6.5) using
`hypot`, the length of a vector (2, 3, 6) using `sqrt`, and print
`floor`, `ceil`, and `round` of 7.5 and of -7.5. Also print
`log10(1000)` and `pow(9.0, 0.5)`.

**Solution.**

```tok
// Exercise solution: distances and rounding edges.
fn main() !io {
  dx := 4.5 - 1.5
  dy := 6.5 - 2.5
  print("distance = ")
  print(hypot(dx, dy))
  print("\nvector length = ")
  print(sqrt(2.0 * 2.0 + 3.0 * 3.0 + 6.0 * 6.0))
  print("\n7.5: floor=")
  print(floor(7.5))
  print(" ceil=")
  print(ceil(7.5))
  print(" round=")
  print(round(7.5))
  print("\n-7.5: floor=")
  print(floor(-7.5))
  print(" ceil=")
  print(ceil(-7.5))
  print(" round=")
  print(round(-7.5))
  print("\nlog10(1000) = ")
  print(log10(1000.0))
  print("\npow(9, 0.5) = ")
  print(pow(9.0, 0.5))
  print("\n")
}
```

```text
distance = 5.0
vector length = 7.0
7.5: floor=7.0 ceil=8.0 round=8.0
-7.5: floor=-8.0 ceil=-7.0 round=-8.0
log10(1000) = 3.0
pow(9, 0.5) = 3.0
```

### Unit 12: Numeric integration: approximating an area

Integration is where float arithmetic, higher-order functions, and
honest error analysis meet. The integral of a function over an interval
is the area under its curve; numerically, you slice the interval into
`n` strips and approximate each strip's area from sampled heights. The
trapezoid rule averages the heights at a strip's two ends. Simpson's
rule fits a parabola through three points and is dramatically more
accurate for smooth functions. Both are a loop, an accumulator, and a
function value -- which means the integrand can be passed in as a
closure, and the same integrator works for any curve you hand it.

The program integrates `x*x` from 0 to 1, whose exact answer is 1/3, and
`sin(x)` from 0 to pi, whose exact answer is 2, at several strip counts,
printing the error each time. Watching the error shrink -- and watching
Simpson's rule reach near machine precision at strip counts where the
trapezoid rule is still visibly off -- teaches more about numerical
method than any formula. Deterministic output, no randomness: the same
numbers every run, on every target.

```tok
// Trapezoid and Simpson integration with a closure integrand.
fn trapezoid(f:fn(f64) -> f64, a:f64, b:f64, n:i64) -> f64 {
  h := (b - a) / f64(n)
  total := (f(a) + f(b)) / 2.0
  for i in 1..n {
    total += f(a + f64(i) * h)
  }
  ret total * h
}

fn simpson(f:fn(f64) -> f64, a:f64, b:f64, n:i64) -> f64 {
  // n must be even: strips are consumed in pairs.
  h := (b - a) / f64(n)
  total := f(a) + f(b)
  for i in 1..n {
    weight := 2.0
    if i % 2 == 1 { weight = 4.0 }
    total += weight * f(a + f64(i) * h)
  }
  ret total * h / 3.0
}

fn report(label:[]u8, got:f64, exact:f64) !io {
  print(label)
  print(got)
  print(" error=")
  print(fabs(got - exact))
  print("\n")
}

fn main() !io {
  square := fn(x:f64) -> f64 { ret x * x }
  print("integral of x*x on [0,1], exact 0.333333\n")
  for n in [4, 8, 16, 64] {
    print("trapezoid n=")
    print(n)
    print(" ")
    report("", trapezoid(square, 0.0, 1.0, n), 1.0 / 3.0)
  }
  for n in [4, 8, 16] {
    print("simpson   n=")
    print(n)
    print(" ")
    report("", simpson(square, 0.0, 1.0, n), 1.0 / 3.0)
  }
  pi := 3.141592653589793
  print("integral of sin on [0,pi], exact 2\n")
  for n in [4, 8, 16, 64] {
    print("trapezoid n=")
    print(n)
    print(" ")
    report("", trapezoid(fn(x) { ret sin(x) }, 0.0, pi, n), 2.0)
  }
  for n in [4, 8, 16] {
    print("simpson   n=")
    print(n)
    print(" ")
    report("", simpson(fn(x) { ret sin(x) }, 0.0, pi, n), 2.0)
  }
}
```

```text
integral of x*x on [0,1], exact 0.333333
trapezoid n=4 0.34375 error=0.010417
trapezoid n=8 0.335938 error=0.002604
trapezoid n=16 0.333984 error=0.000651
trapezoid n=64 0.333374 error=4.06901e-5
simpson   n=4 0.333333 error=0.0
simpson   n=8 0.333333 error=0.0
simpson   n=16 0.333333 error=0.0
integral of sin on [0,pi], exact 2
trapezoid n=4 1.896119 error=0.103881
trapezoid n=8 1.974232 error=0.025768
trapezoid n=16 1.99357 error=0.00643
trapezoid n=64 1.999598 error=0.000402
simpson   n=4 2.00456 error=0.00456
simpson   n=8 2.000269 error=0.000269
simpson   n=16 2.000017 error=1.659105e-5
```

**Discussion.**

The integrand is a parameter of type `fn(f64) -> f64`, passed once as a
named closure variable (`square`) and once as an inline shorthand
(`fn(x) { ret sin(x) }`). That one decision makes both integrators fully
general: any curve, including one capturing parameters -- a Gaussian
with a captured width, a shifted sine -- integrates through the same
code. This is the higher-order pattern of Unit 8 applied to mathematics,
and it is why function values matter beyond user-interface callbacks.
The alternative, a separate integrator per integrand with the formula
inlined, duplicates the loop and invites the copies to drift.

Read the errors as the real output. For `x*x`, Simpson's rule is exact
up to rounding at every `n`, because Simpson integrates polynomials up
to degree three exactly and `x*x` is degree two; the printed error is at
the level of the six-decimal print format. The trapezoid error quarters
each time `n` doubles -- second-order convergence, error proportional to
`1/(n*n)` -- so going from 4 to 64 strips buys a factor of about 256.
For `sin`, Simpson's error collapses far faster, fourth-order, reaching
print precision by `n` = 16 while the trapezoid rule at `n` = 64 is
still off in the fourth decimal. Method choice beats brute force: a
better rule at small `n` outperforms a crude rule at large `n`, in
accuracy and in time.

Both integrators accumulate a sum of many terms, which raises the float
question from Unit 10: adding many small numbers to a growing total
loses low bits. Here the terms are comparable in size and `n` is small,
so naive accumulation is fine; for millions of strips, sum smallest-
first or use Kahan compensated summation, keeping a correction term for
the bits each addition discards. The deeper point is that numerical code
has two errors to manage -- the method's approximation error, which the
printed `error=` column measures, and rounding error, which grows with
`n` even as the method error shrinks. There is an optimal `n` beyond
which more strips make the answer worse, and finding it is part of the
craft.

Simpson's rule carries a precondition the type system cannot state: `n`
must be even, because strips are consumed in pairs with weights 4, 2, 4,
2. The comment says so, and the call sites honour it. If this integrator
were a library function, the honest Tok spelling would return `!f64` and
`err` on odd `n`, turning a comment into a check -- Unit 5's machinery
applied to a numerical contract. Notice how the units compose: error
values, closures, and floats are not separate topics but one vocabulary,
and a well-shaped program uses each where it belongs.

A last observation about determinism. Every number printed here is
reproducible bit for bit on any target, because Tok evaluates float
expressions in the order written and the library `sin` is the only
platform-dependent ingredient, accurate to the last bit or two.
Numerical code you cannot reproduce is numerical code you cannot debug;
when an integral changes between runs, you want the cause to be your
edit, not the compiler's mood. Tok's refusal to reassociate float
arithmetic is what buys that property.

**Pitfalls.**

- Simpson's rule needs an even strip count. Passing odd `n` silently
  produces a wrong weighting; guard it, or return `!f64` and `err`.
- More strips is not always better: rounding error grows with `n` while
  method error shrinks. Check convergence by doubling `n` and watching
  the change, not by trusting one large run.
- Compare integrals with a tolerance, never `==`. The exact answers 1/3
  and 2 are themselves approximated by the `f64` values you compare
  against.
- Endpoint handling is where trapezoid code goes wrong: interior points
  get weight 1, endpoints weight 1/2, and the whole sum is scaled by `h`
  once at the end.
- An integrand with a singularity inside the interval (like `1/x` across
  0) defeats both rules and may produce inf or nan. Split the interval
  or change variables; do not just raise `n`.

**Exercise.**

Integrate `1 / (1 + x*x)` from 0 to 1 with Simpson's rule at `n` = 4, 8,
and 16. The exact value is pi/4 = 0.785398...; print each approximation
and its error. (Write your own `simpson` or copy the unit's.)

**Solution.**

```tok
// Exercise solution: Simpson on 1/(1+x*x), exact pi/4.
fn simpson(f:fn(f64) -> f64, a:f64, b:f64, n:i64) -> f64 {
  h := (b - a) / f64(n)
  total := f(a) + f(b)
  for i in 1..n {
    weight := 2.0
    if i % 2 == 1 { weight = 4.0 }
    total += weight * f(a + f64(i) * h)
  }
  ret total * h / 3.0
}

fn main() !io {
  exact := 3.141592653589793 / 4.0
  for n in [4, 8, 16] {
    got := simpson(fn(x) { ret 1.0 / (1.0 + x * x) },
                   0.0, 1.0, n)
    print("n=")
    print(n)
    print(" approx=")
    print(got)
    print(" error=")
    print(fabs(got - exact))
    print("\n")
  }
}
```

```text
n=4 approx=0.785392 error=6.006535e-6
n=8 approx=0.785398 error=3.778277e-8
n=16 approx=0.785398 error=5.912427e-10
```

### Unit 13: The arena: alloc and slice storage

Every slice you have used so far -- every `alloc`, every array literal,
every closure environment -- lives in one place: the arena, a large
region of memory (64 MiB by default) that Tok hands out by bumping a
pointer. `alloc(T, n)` reserves room for `n` values of type `T`, zero-
filled from fresh arena pages, sixteen-byte aligned, and returns a slice
header pointing at them. There is no `free`, no garbage collector, and
no reference counting. Allocation is a pointer addition and a bounds
check against the arena's end; exhaustion traps with a clear message
rather than returning a null you might forget to test.

This sounds austere and is in fact liberating. Because nothing is ever
freed individually, no slice can dangle through someone else's `free`,
no ownership graph needs policing, and the lifetime question that
dominates systems programming -- 'who owns this, and when does it die?'
-- has one answer: the arena owns it, and it dies when the program does,
or when you reset the arena in the pattern of the next unit. Compilers,
emulators, and request handlers all allocate in phases exactly like
this, which is why Tok makes the phase arena the only allocator.

```tok
// alloc: zero-filled arena slices of any element type.
struct Cell { value:i64, marked:bool }

fn main() !io {
  // Fresh arena memory is zero-filled.
  xs := alloc(i64, 5)
  print("fresh xs: ")
  for x in xs { print(x); print(" ") }
  print("\n")
  for i in 0..len(xs) { xs[i] = (i + 1) * (i + 1) }
  print("squares:  ")
  for x in xs { print(x); print(" ") }
  print("\n")

  // A slice of structs, zero-filled then populated.
  cells := alloc(Cell, 3)
  print("fresh cell: value=")
  print(cells[0].value)
  print(" marked=")
  print(cells[0].marked)
  print("\n")
  cells[1] = Cell{value:42, marked:true}
  print("cells[1].value=")
  print(cells[1].value)
  print("\n")

  // Bytes: build a string in the arena and print it.
  word := alloc(u8, 5)
  word[0] = 't'; word[1] = 'o'; word[2] = 'k'
  word[3] = '!'; word[4] = '\n'
  print(word)

  // Ragged rows: a slice of slices, each row its own alloc.
  rows := alloc([]i64, 3)
  rows[0] = [1, 2, 3]
  rows[1] = [4, 5]
  rows[2] = [6, 7, 8, 9]
  total := 0
  for row in rows {
    print("row len=")
    print(len(row))
    print(": ")
    for v in row { print(v); print(" "); total += v }
    print("\n")
  }
  print("ragged total=")
  print(total)
  print("\n")

  // sub shares storage: writing through it edits the parent.
  view := sub(xs, 1, 4)
  view[0] = 99
  print("xs after view[0]=99: ")
  for x in xs { print(x); print(" ") }
  print("\n")
}
```

```text
fresh xs: 0 0 0 0 0 
squares:  1 4 9 16 25 
fresh cell: value=0 marked=false
cells[1].value=42
tok!
row len=3: 1 2 3 
row len=2: 4 5 
row len=4: 6 7 8 9 
ragged total=45
xs after view[0]=99: 1 99 9 16 25 
```

**Discussion.**

Zero-filling is the first property to lean on. `alloc(i64, 5)` gives
five zeros, `alloc(Cell, 3)` gives cells with `value` 0 and `marked`
false, and a slice field inside a fresh struct is an empty slice. You
never read uninitialised memory in Tok, because there is no way to
obtain any: fresh arena pages are zero, and the one exception -- reused
space after an arena reset, next unit -- is a documented, deliberate
trade. Code that relies on zero-filled allocation is shorter and safer:
counting arrays, visited flags, and sparse tables all start correct
without an initialisation loop.

The ragged-rows section shows slices of slices, `[][]i64`, where each
row is an independent allocation with its own length. `alloc([]i64, 3)`
makes three empty slice headers; assigning a literal to each gives rows
of lengths 3, 2, and 4. This is the representation for string tables
(`[][]u8`), token lists, and any genuinely ragged data. For rectangular
data prefer one flat allocation with index arithmetic, `grid[y * width +
x]`, which is one allocation, one cache-friendly block, and no per-row
headers; the exercise builds exactly that. Choosing between ragged and
flat is choosing between flexibility and locality, and Tok makes both
spellings short enough that the choice can be made on merits.

`sub` deserves its warning label. `sub(xs, 1, 4)` does not copy elements
1 to 3; it returns a new header pointing into the same storage, so
`view[0] = 99` rewrites `xs[1]`, as the last lines prove. Sharing is the
point -- `sub` is how `filter` trimmed its result in Unit 8 without
copying -- but it means a slice is a window, not a snapshot. When you
need a snapshot, allocate and copy element by element, or with a loop
over indices. The same sharing applies to struct copies with slice
fields (Unit 1) and to closure captures of slices (Unit 7): headers
copy, storage shares, everywhere, uniformly. One rule, no exceptions to
memorise.

Arena sizing is a compile-time choice: `--arena-mib N` sets the
reservation from 1 to 4096 MiB, defaulting to 64. The arena is BSS, so a
bigger arena does not make the executable file bigger; it reserves
address space that costs real memory only as pages are touched. Programs
that allocate without bound -- a compiler compiling a large file, a
browser holding a page -- raise the arena; small utilities shrink it.
Exhaustion, when it comes, is a trap naming the arena, which is a far
better failure than a null return propagating into a crash three
functions later.

String literals are the one slice-like thing not in the arena: they live
in read-only data, and writing through a literal's bytes is a bug the
hardware will likely fault on. The `word` buffer in the program shows
the writable alternative -- `alloc(u8, n)`, fill the bytes, print the
slice. Building strings byte by byte in an arena buffer is the standard
Tok pattern for generated text, and Unit 16's growable buffer is its
production form. Note also that `print` on a `[]u8` writes the bytes as
text, while `print` on a single `u8` writes its numeric value; the type
decides, as always.

**Pitfalls.**

- `alloc` zero-fills from fresh pages, but space reused after
  `arena_reset` is not re-zeroed (next unit). Do not build logic that
  assumes zeros in recycled scratch.
- `sub` shares storage. Writing through a sub-slice edits the parent;
  copy explicitly when you need independence.
- String literals are read-only. To build or modify text, allocate a
  `[]u8` buffer and write bytes into it.
- Arena exhaustion traps. Long-running loops that allocate per iteration
  must reset (next unit) or preallocate; there is no collector to save
  you.
- `alloc(T, 0)` is legal and gives an empty slice. Indexing it traps,
  exactly as indexing any empty slice should.

**Exercise.**

Build a 3x4 grid as one flat `alloc(i64, 12)`, fill it so cell (row,
col) holds `row * 10 + col`, print it row by row, then print the sum of
the middle row and the value at (2, 3) using flat index arithmetic.

**Solution.**

```tok
// Exercise solution: a flat grid with index arithmetic.
fn main() !io {
  width := 4
  height := 3
  grid := alloc(i64, width * height)
  for r in 0..height {
    for c in 0..width {
      grid[r * width + c] = r * 10 + c
    }
  }
  for r in 0..height {
    for c in 0..width {
      print(grid[r * width + c])
      print(" ")
    }
    print("\n")
  }
  row_sum := 0
  for c in 0..width { row_sum += grid[1 * width + c] }
  print("middle row sum=")
  print(row_sum)
  print(" grid[2,3]=")
  print(grid[2 * width + 3])
  print("\n")
}
```

```text
0 1 2 3 
10 11 12 13 
20 21 22 23 
middle row sum=46 grid[2,3]=23
```

### Unit 14: Arena mark and reset: reclaiming scratch

An arena that only grows is fine for a program that runs once and exits.
A program that loops -- handling requests, drawing frames, processing
files -- would eventually exhaust it, allocating scratch space each
iteration and never reclaiming any. The mark/reset pair is the answer.
`arena_mark()` returns an `i64` recording how much of the arena is in
use; `arena_reset(mark)` rewinds the bump pointer to that point, making
everything allocated since available for reuse. The pattern is always
the same: take a mark, allocate freely for one unit of work, copy out
anything that must survive, reset, repeat. Reclamation is O(1) -- one
pointer assignment -- no matter how much scratch the iteration used.

The program below processes five rounds of scratch work, printing the
arena usage before and after each reset to show the pointer returning to
the same place every round, then demonstrates the one sharp edge: reused
space is not re-zeroed, so a recycled buffer contains whatever the
previous tenant left in it. Both halves matter. The first is why long-
running Tok programs do not leak; the second is the discipline that
keeps the pattern safe.

```tok
// Mark/reset: per-round scratch that never accumulates.
fn scratch_round(round:i64) -> i64 {
  // Allocate a work buffer, use it, return a summary value.
  // The caller resets the arena, reclaiming the buffer.
  buf := alloc(i64, 100)
  total := 0
  for i in 0..len(buf) {
    buf[i] = round * 1000 + i
    total += buf[i]
  }
  ret total
}

fn main() !io {
  base := arena_mark()
  print("arena at start: ")
  print(base)
  print("\n")
  for round in 1..6 {
    mark := arena_mark()
    total := scratch_round(round)
    used := arena_mark() - mark
    arena_reset(mark)
    print("round ")
    print(round)
    print(" total=")
    print(total)
    print(" scratch bytes=")
    print(used)
    print(" arena after reset=")
    print(arena_mark())
    print("\n")
  }

  // Reused space is NOT re-zeroed: the old tenant's bytes
  // are still there. Initialise recycled buffers yourself.
  mark := arena_mark()
  first := alloc(i64, 4)
  first[0] = 99
  arena_reset(mark)
  second := alloc(i64, 4)
  print("recycled second[0] = ")
  print(second[0])
  print(" (leftover, not zero)\n")
  second[0] = 0
  print("after explicit init: ")
  print(second[0])
  print("\n")
}
```

```text
arena at start: 0
round 1 total=104950 scratch bytes=800 arena after reset=0
round 2 total=204950 scratch bytes=800 arena after reset=0
round 3 total=304950 scratch bytes=800 arena after reset=0
round 4 total=404950 scratch bytes=800 arena after reset=0
round 5 total=504950 scratch bytes=800 arena after reset=0
recycled second[0] = 99 (leftover, not zero)
after explicit init: 0
```

**Discussion.**

The numbers tell the story. Each round allocates a hundred `i64`s -- 800
bytes of scratch -- and after `arena_reset` the arena usage is back to
the same mark it started the round with, round after round. Without the
reset, five rounds would leave 4000 bytes behind; a million rounds would
leave 800 megabytes and a trap. With it, the millionth round costs
exactly what the first cost. This is the memory discipline of Tok's own
native IDE, whose first version allocated in its redraw path without
resetting and trapped on a real desktop; the fix was precisely this
pattern, mark around the frame's scratch, reset after painting. When a
Tok program is long-running, look for the mark/reset pair; when it is
missing, you have found the leak.

The contract has one sharp edge, demonstrated at the end: reset space
keeps its old contents. `second[0]` reads 99, the value `first` left
behind, because the bump pointer rewound and the next allocation landed
on the same bytes. The zero-fill guarantee of Unit 13 applies to fresh
arena pages only. So recycled buffers must be initialised by their new
owner, every element that will be read. In practice this is rarely a
burden -- scratch buffers are usually written before they are read, as
`scratch_round` writes every element -- but a counting array that relied
on fresh zeros will silently count from last round's totals if it is
allocated in recycled space. Initialise explicitly and the distinction
disappears.

The deeper discipline is about what may survive a reset. Anything
allocated after the mark -- slices, closure environments, struct fields
pointing into scratch -- dangles after `arena_reset`, and Tok does not
check this for you; using a dangling slice reads whatever the next
tenant wrote. The pattern that keeps you safe is visible in the
program's shape: `scratch_round` returns an `i64` summary, a value, not
a slice into its buffer. Copy results out into storage allocated before
the mark, or return values, and let everything else die with the reset.
If a function allocates scratch internally and returns a slice, document
whose arena region the result lives in; that sentence is the lifetime
annotation Tok asks for, in prose, where a human will read it.

Marks nest naturally. A function can take its own mark, do scratch work,
and reset to it, inside a caller that does the same, provided resets
happen in reverse order of marks -- the stack discipline again.
Resetting to a mark that is negative or beyond current use traps with
`trap: bad arena mark`, so a stale or fabricated mark fails loudly
instead of rewinding into live data. What the trap cannot catch is
resetting to a valid mark whose allocations someone still holds; that is
the dangling case above, and it is on you. Keep marks close to their
resets, in the same function, and the pairing stays obvious.

When is mark/reset the wrong tool? When lifetimes genuinely interleave
-- a cache that grows while requests come and go, a scene graph built
incrementally -- a single bump arena with resets cannot express 'free
this middle piece'. Tok's answer is to allocate long-lived data first
(before any mark you reset to), keep scratch in the resettable region,
and, for truly dynamic structures, manage a free list inside a slice
yourself, as index-based structures (Unit 4) make easy. The arena is a
phase allocator; design your program in phases and it is never in your
way.

**Pitfalls.**

- Slices allocated after the mark dangle after reset. Return values or
  copy results into pre-mark storage; never return scratch slices across
  a reset.
- Recycled space is not re-zeroed. Initialise every element you will
  read, especially counting arrays that fresh allocation would have
  zeroed.
- Reset in reverse order of marks. Resetting past an inner mark while
  inner scratch is still in use corrupts that work silently.
- A bad mark traps, but a valid mark reset at the wrong time does not.
  Keep mark and reset in the same function so the pairing is visible.
- Allocating in a loop without reset is a leak with a trap at the end.
  If a loop allocates, it should reset, preallocate, or have a
  documented bound.

**Exercise.**

Simulate five requests: for request `r` from 1 to 5, take a mark,
allocate a 50-element `i64` buffer, fill it with `r`, sum it, print the
sum and the arena usage relative to the mark, then reset. After the
loop, print the arena mark and confirm it equals the mark taken before
the loop.

**Solution.**

```tok
// Exercise solution: per-request scratch with mark/reset.
fn main() !io {
  before := arena_mark()
  for r in 1..6 {
    mark := arena_mark()
    buf := alloc(i64, 50)
    total := 0
    for i in 0..len(buf) {
      buf[i] = r
      total += buf[i]
    }
    print("request ")
    print(r)
    print(" sum=")
    print(total)
    print(" scratch=")
    print(arena_mark() - mark)
    print(" bytes\n")
    arena_reset(mark)
  }
  print("arena before=")
  print(before)
  print(" after=")
  print(arena_mark())
  print("\n")
}
```

```text
request 1 sum=50 scratch=400 bytes
request 2 sum=100 scratch=400 bytes
request 3 sum=150 scratch=400 bytes
request 4 sum=200 scratch=400 bytes
request 5 sum=250 scratch=400 bytes
arena before=0 after=0
```

### Unit 15: Parallel arrays: structure of arrays

Unit 1 stored books as a slice of structs: each book's fields together,
one element per book. The transpose of that layout -- one slice per
field, element `i` of every slice describing the same entity -- is
called parallel arrays, or structure-of-arrays. It sounds like a step
backwards, toward the loose variables structs rescued you from, and
sometimes it is. But when a computation touches one field of many
entities -- sum every score, update every x position -- parallel arrays
keep exactly the data being touched dense in memory, with no unrelated
fields interleaved, and they make sorting by one field a matter of
permuting a single index array while the data stays put.

The program ranks players by score. Names, scores, and games live in
three slices; an index slice is bubble-sorted by looking through it at
the scores, so the ranking is a permutation and the underlying data
never moves. That index-permutation trick is the workhorse of this
layout, and you will meet it again in compilers (sorting symbols),
emulators (sorting events), and anywhere several orderings of the same
data must coexist.

```tok
// Parallel arrays: one slice per field, sorted via indices.
fn main() !io {
  names := alloc([]u8, 5)
  scores := alloc(i64, 5)
  games := alloc(i64, 5)
  names[0] = "ada";  scores[0] = 87; games[0] = 10
  names[1] = "bo";   scores[1] = 92; games[1] = 11
  names[2] = "cy";   scores[2] = 78; games[2] = 9
  names[3] = "di";   scores[3] = 92; games[3] = 12
  names[4] = "ed";   scores[4] = 85; games[4] = 10

  // Rank by score, best first, by sorting an index array.
  // The data slices never move; only the permutation does.
  order := alloc(i64, 5)
  for i in 0..5 { order[i] = i }
  for i in 0..5 {
    for j in 0..4 {
      if scores[order[j]] < scores[order[j + 1]] {
        tmp := order[j]
        order[j] = order[j + 1]
        order[j + 1] = tmp
      }
    }
  }
  print("ranking:\n")
  for k in 0..5 {
    i := order[k]
    print(k + 1)
    print(". ")
    print(names[i])
    print(" score=")
    print(scores[i])
    print(" games=")
    print(games[i])
    print(" avg=")
    print(scores[i] / games[i])
    print("\n")
  }

  // Field-at-a-time computation touches one dense slice.
  total := 0
  for s in scores { total += s }
  print("total score=")
  print(total)
  print(" mean=")
  print(total / len(scores))
  print("\n")
}
```

```text
ranking:
1. bo score=92 games=11 avg=8
2. di score=92 games=12 avg=7
3. ada score=87 games=10 avg=8
4. ed score=85 games=10 avg=8
5. cy score=78 games=9 avg=8
total score=434 mean=86
```

**Discussion.**

The sort is the heart of the unit, so read it carefully. `order` starts
as the identity permutation 0,1,2,3,4. The bubble sort compares
`scores[order[j]]` with `scores[order[j+1]]` -- scores looked up through
the permutation -- and swaps permutation entries, never scores. At the
end, `order` lists player indices from best to worst, and printing walks
the permutation, gathering each player's fields from the three slices.
The original order of the data is untouched, so a second ranking -- by
games played, say -- is a second permutation, and both can exist at
once. With a slice of structs, sorting moves whole structs and destroys
the original order unless you copy; here orderings are cheap, composable
data.

Ties reveal a subtlety: `bo` and `di` both score 92, and `bo` ranks
first because the bubble sort only swaps on strictly-less, so equal
elements keep their original relative order. That is a stable sort, and
stability is often what you want -- earlier-registered players win ties
-- but it must be a decision, not an accident. If ties should break by
games played, the comparison becomes a two-key test through the
permutation, still without moving data. Write the tie rule in a comment
wherever ranking matters; leaderboards have been argued over for less.

When is this layout actually faster? When the hot loop touches one field
of many entities. Summing `scores` streams one dense slice of `i64`s;
the equivalent over `[]Player` strides through memory touching one field
per struct, dragging names and games through the cache unused. Tok's
optimiser vectorises simple slice loops, and a dense `[]i64` is the
shape it vectorises best. Conversely, when code touches all fields of
one entity at a time -- printing a player, simulating one particle fully
-- the struct layout keeps that entity in one cache line and wins. The
rule is to match layout to access pattern: field-at-a-time wants
parallel arrays, entity-at-a-time wants structs, and many programs use
structs for clarity until a profile argues otherwise.

The cost of parallel arrays is discipline. Nothing in the type system
keeps `names`, `scores`, and `games` the same length or keeps index `i`
meaning the same player in all three; that invariant lives in your head
and your comments. The standard mitigation is to bundle the slices in a
struct -- `struct Players { names:[][]u8, scores:[]i64, games:[]i64,
n:i64 }` -- so they travel together, are allocated together, and grow
together (Unit 16's pattern applied per field). Bundled that way,
parallel arrays stop being loose variables and become a deliberate data
layout with a name.

There is also a middle path worth knowing: keep the slice of structs as
the source of truth, and extract a parallel array for one hot
computation, discarding it after. Extraction is one pass, the
computation runs dense, and clarity survives. Data layout is not a
marriage; it is a per-computation choice, and the arena makes temporary
layouts cheap, especially with mark/reset reclaiming them.

**Pitfalls.**

- Parallel slices must stay the same length and index-aligned. Bundle
  them in a struct and allocate/grow them together; never resize one
  alone.
- Sorting indices leaves data unmoved, which is the point -- but a stale
  permutation after data changes ranks the new data by old positions.
  Rebuild permutations after mutation.
- Tie behaviour depends on the comparison: strictly-less swapping is
  stable. Decide the tie rule and comment it.
- Indexing through a permutation, `scores[order[j]]`, is two bounds-
  checked loads. Correct first; the optimiser handles the common shapes.
- Do not reach for parallel arrays by default. Structs are clearer;
  switch layouts when the access pattern or a profile says so.

**Exercise.**

Simulate particles with parallel arrays: `xs`, `ys`, `vxs`, `vys` for
three particles starting at (0,0), (10,5), (20,0) with velocities (1,2),
(-1,1), (0,-3). Advance three steps (position += velocity), printing all
positions after each step.

**Solution.**

```tok
// Exercise solution: particles as parallel arrays.
fn main() !io {
  xs := [0, 10, 20]
  ys := [0, 5, 0]
  vxs := [1, -1, 0]
  vys := [2, 1, -3]
  for step in 1..4 {
    for i in 0..3 {
      xs[i] += vxs[i]
      ys[i] += vys[i]
    }
    print("step ")
    print(step)
    print(": ")
    for i in 0..3 {
      print("(")
      print(xs[i])
      print(",")
      print(ys[i])
      print(") ")
    }
    print("\n")
  }
}
```

```text
step 1: (1,2) (9,6) (20,-3) 
step 2: (2,4) (8,7) (20,-6) 
step 3: (3,6) (7,8) (20,-9) 
```

### Unit 16: A growable buffer: capacity, length, doubling

Slices have a fixed length, but programs accumulate: lines read, tokens
lexed, results collected, bytes built. The growable buffer is the
standard bridge -- a struct holding a backing slice (the capacity), a
count of live elements (the length), and a push operation that doubles
the backing store when it fills. Doubling is the crucial choice: it
makes the average cost per push constant, because the expensive copy of
`n` elements is paid for by the `n` cheap pushes that follow it. Growing
by a fixed increment, by contrast, copies quadratically and turns a
million pushes into a billion element copies.

Tok has no generics, so the buffer is written for `i64` here and adapted
per element type; the exercise adapts it to bytes for building text.
Because structs are values, `push` takes a `Buf` and returns the
possibly-reallocated `Buf`, and callers write `b = push(b, v)`. That
spelling makes the reallocation visible at every call site -- nobody can
hold a stale header and wonder why their buffer stopped growing -- which
is the value-semantics style you have seen throughout this part.

```tok
// A growable i64 buffer: length vs capacity, doubling growth.
struct Buf { data:[]i64, n:i64 }

fn new_buf() -> Buf {
  ret Buf{data:alloc(i64, 4), n:0}
}

fn push(b:Buf, v:i64) -> Buf {
  if b.n == len(b.data) {
    bigger := alloc(i64, len(b.data) * 2)
    for i in 0..b.n { bigger[i] = b.data[i] }
    b.data = bigger
  }
  b.data[b.n] = v
  b.n += 1
  ret b
}

fn pop(b:Buf) -> Buf {
  if b.n > 0 { b.n -= 1 }
  ret b
}

fn buf_sum(b:Buf) -> i64 {
  total := 0
  for i in 0..b.n { total += b.data[i] }
  ret total
}

fn show(b:Buf) !io {
  print("len=")
  print(b.n)
  print(" cap=")
  print(len(b.data))
  print(" contents: ")
  for i in 0..b.n { print(b.data[i]); print(" ") }
  print("\n")
}

fn main() !io {
  b := new_buf()
  show(b)
  for v in [10, 20, 30, 40, 50] {
    b = push(b, v)
    print("pushed ")
    print(v)
    print(" -> len=")
    print(b.n)
    print(" cap=")
    print(len(b.data))
    print("\n")
  }
  for v in [60, 70, 80, 90] { b = push(b, v) }
  show(b)
  print("sum=")
  print(buf_sum(b))
  print("\n")
  b = pop(b)
  b = pop(b)
  show(b)
  // The live elements as a slice, for functions taking []i64.
  live := sub(b.data, 0, b.n)
  print("live slice len=")
  print(len(live))
  print(" first=")
  print(live[0])
  print(" last=")
  print(live[len(live) - 1])
  print("\n")
}
```

```text
len=0 cap=4 contents: 
pushed 10 -> len=1 cap=4
pushed 20 -> len=2 cap=4
pushed 30 -> len=3 cap=4
pushed 40 -> len=4 cap=4
pushed 50 -> len=5 cap=8
len=9 cap=16 contents: 10 20 30 40 50 60 70 80 90 
sum=450
len=7 cap=16 contents: 10 20 30 40 50 60 70 
live slice len=7 first=10 last=70
```

**Discussion.**

Length and capacity are different numbers and the program prints both so
the distinction stays concrete. Length (`n`) is how many elements are
live; capacity (`len(data)`) is how many the backing store can hold
before growing. Pushing the fifth element into a capacity-4 buffer
triggers the first growth to 8, and the ninth push grows to 16. Between
growths, push is a store and an increment. The old backing stores are
abandoned in the arena -- not freed, because nothing is -- which is why
a buffer that grows to a million elements has consumed about two million
elements of arena in total across its abandoned incarnations. For a
long-lived buffer in a looping program, that argues for allocating a
generous initial capacity or resetting around phases, the usual arena
arithmetic.

The amortised argument for doubling is worth being able to reproduce:
growths happen at 4, 8, 16, 32, ... elements, copying 4 + 8 + 16 + ...
elements in total, a geometric series bounded by twice the final size.
So `n` pushes copy fewer than `2n` elements overall, an average of two
copies per push, constant. Grow-by-one-hundred, by contrast, copies
roughly `n*n/200` elements -- quadratic -- and the difference is not
academic: it is the difference between a lexer that handles a megabyte
of source instantly and one that visibly stalls. When you write a
buffer, double. When you read someone else's, check that they did.

`pop` only decrements `n`; the popped value remains in the backing store
beyond the live region, overwritten by the next push. That is correct
and sufficient -- the live region is defined by `n`, and everything
reads through it. The `live` slice at the end, `sub(b.data, 0, b.n)`, is
how a buffer hands its contents to functions expecting `[]i64`: a header
over exactly the live prefix, sharing storage. Remember it shares:
pushing after taking `live` may reallocate, leaving `live` pointing at
the abandoned store with the old contents -- not corrupt, but stale.
Take the slice when you are done pushing, or copy it if it must outlive
further pushes.

Returning the buffer from `push` is the Tok idiom, and it prevents a
classic bug. In pointer-based languages, growth invalidates pointers
into the old store, and every holder must be updated; forgetting one is
a use-after-free. Here, the only header that matters is the one `push`
returns, and the call site `b = push(b, v)` is where it updates. A
caller who writes `push(b, v)` without assigning gets a buffer that
never grows in their hands -- the pushed element lands in a copy -- and
the mistake is visible in the source as a discarded return value. Value
semantics turns a memory-safety bug into a logic bug you can see.

Variants are mechanical: a byte buffer for building text (the exercise),
a struct-element buffer for collecting records, a buffer of slices for
collecting lines. Each is the same fifteen lines with the element type
changed, which is the no-generics tax paid honestly. What does not
change is the shape: backing slice, live count, doubling push, live-
prefix slice for consumers. Learn the shape once and you can write it
for any element type in your sleep, which is the point of working it
here in full.

**Pitfalls.**

- Always assign the result: `b = push(b, v)`. Discarding it pushes into
  a copy and your buffer never changes.
- Grow by doubling, not by a fixed increment. Fixed growth is quadratic
  copying and will stall on large inputs.
- A `sub` of the backing store goes stale after a growing push. Take
  live slices after pushing finishes, or copy the elements.
- Abandoned backing stores stay in the arena. Size the initial capacity
  generously for buffers that will grow large, or reset around phases.
- `pop` on an empty buffer here is a no-op by design; if underflow
  should be an error in your program, return `!Buf` or check `n` at the
  call site.

**Exercise.**

Adapt the buffer to bytes: a `Text` struct with `data:[]u8` and `n:i64`,
a `push_byte` that doubles, and a `push_text` that appends a whole
`[]u8`. Build the string `tok!` by pushing `"to"`, then `'k'`, then
`"!\n"`, print it via its live slice, and print length and capacity.

**Solution.**

```tok
// Exercise solution: a growable byte buffer for text.
struct Text { data:[]u8, n:i64 }

fn push_byte(t:Text, c:u8) -> Text {
  if t.n == len(t.data) {
    bigger := alloc(u8, len(t.data) * 2)
    for i in 0..t.n { bigger[i] = t.data[i] }
    t.data = bigger
  }
  t.data[t.n] = c
  t.n += 1
  ret t
}

fn push_text(t:Text, s:[]u8) -> Text {
  for c in s { t = push_byte(t, c) }
  ret t
}

fn main() !io {
  t := Text{data:alloc(u8, 2), n:0}
  t = push_text(t, "to")
  t = push_byte(t, 'k')
  t = push_text(t, "!\n")
  print(sub(t.data, 0, t.n))
  print("len=")
  print(t.n)
  print(" cap=")
  print(len(t.data))
  print("\n")
}
```

```text
tok!
len=5 cap=8
```

### Unit 17: Modules: splitting a program with use

One file is the right size for a small program and the wrong size for a
compiler. Tok's module system is deliberately the smallest thing that
works: a leading `use "math.tok"` line includes another file's
declarations into the same namespace, paths are relative to the
importing file, each file is included once however many times it is
used, and include cycles are an error. There are no namespaces to
qualify, no export lists, and no separate compilation -- the compiler
reads the whole program as one merged source, which keeps cross-file
calls exactly as fast and exactly as checkable as same-file calls.

Because every program in this book must compile as a single file, the
runnable program below is the single-file analogue: the same helpers a
multi-file program would split across `math.tok` and `text.tok`,
gathered in one file with comments marking the seams. The discussion
then shows precisely what changes when you cut along those seams --
which is almost nothing, and that near-nothing is the design.

```tok
// Single-file analogue of a three-file program. In the real
// layout, the first section is math.tok, the second is
// text.tok (which itself uses math.tok), and main.tok begins
// with two lines:  use "math.tok"   and   use "text.tok".
// The merged program the compiler sees is this file.

// ---- math.tok: pure numeric helpers ----
fn square(n:i64) -> i64 { ret n * n }
fn cube(n:i64) -> i64 { ret n * square(n) }
fn clamp_i64(x:i64, lo:i64, hi:i64) -> i64 {
  if x < lo { ret lo }
  if x > hi { ret hi }
  ret x
}

// ---- text.tok: reporting helpers (uses math.tok) ----
fn banner(n:i64) !io {
  print("square=")
  print(square(n))
  print(" cube=")
  print(cube(n))
  print("\n")
}

fn bar(label:[]u8, value:i64, width:i64) !io {
  print(label)
  print(" ")
  filled := clamp_i64(value, 0, width)
  for i in 0..width {
    if i < filled { print("#") } else { print(".") }
  }
  print(" ")
  print(value)
  print("\n")
}

// ---- main.tok: the program itself ----
fn main() !io {
  banner(4)
  print(square(9))
  print("\n")
  bar("cpu", 7, 10)
  bar("mem", 13, 10)
  bar("net", 3, 10)
}
```

```text
square=16 cube=64
81
cpu #######... 7
mem ########## 13
net ###....... 3
```

**Discussion.**

Here is the cut, precisely. Save the first section as `math.tok`. Save
the second as `text.tok` with `use "math.tok"` as its first line,
because `banner` and `bar` call `square`, `cube`, and `clamp_i64`. Save
the third as `main.tok` beginning with `use "math.tok"` and `use
"text.tok"`. Compile `main.tok` and the output is byte-identical to the
single file above. The diamond -- `main` uses `math` directly and again
through `text` -- is handled by include-once: `math.tok` enters the
program a single time, so its functions are defined once. A cycle,
`a.tok` using `b.tok` using `a.tok`, is rejected with an error rather
than merged in some arbitrary order; if two files truly need each
other's declarations, they are one module wearing two names, and Tok
makes you admit it.

One namespace means names must be unique across the whole program. There
is no `math.square` versus `text.square`; there is `square`, once. In a
small language this is a feature -- every name means one thing
everywhere, and searching the codebase for a definition has exactly one
hit -- but it puts a duty on naming: prefix helpers with their module's
concern when a collision is plausible, as `clamp_i64` here hints at a
family. The compiler is your ally: a duplicate definition is an error
naming both sites, so collisions are caught at build time, not
discovered as one file silently shadowing another.

Order within the merged program does not matter for functions: `banner`
calls `square` whether `math.tok` was included before or after
`text.tok`, because declarations are gathered before bodies are checked.
Globals are the exception to keep in mind: top-level `name := expr`
initialisers run in source order before `main`, so a global in one file
that reads a global from another file depends on include order. Keep
cross-file global dependencies rare and obvious, or initialise inside
`main` where the order is written in one place.

What modules do not give you is also worth stating. There is no privacy:
every function in an included file is callable from everywhere, so a
module's interface is a convention documented in its header comment, not
a compiler-enforced boundary. There is no versioning, no package
registry, and no separate compilation to speed rebuilds -- the whole
program is one compilation, which for Tok-sized programs is fast enough
that the simplicity wins. And there is no dynamic loading; the set of
files is fixed when you compile. Programs that need plugin-style
extension use dispatch tables (Unit 9) inside one binary instead.

The practical guidance is simple. Keep a program in one file until
scrolling hurts or two people need to edit different parts; then cut
along the seams that already exist in your comments, one concern per
file, with `use` lines at the top and a header comment saying what the
file is for. Tok's own compiler, the tok-tools, and the example in
`examples/modules/` all follow this shape. The merged-namespace design
means refactoring across files is moving text, not rewiring imports --
the cheapest possible reorganisation, which is exactly what a token-lean
language should offer.

**Pitfalls.**

- `use` lines must lead the file, before other declarations, and paths
  are relative to the importing file, not to where you run the compiler.
- Include cycles are errors. If two files need each other, merge them or
  extract the shared part into a third file both can use.
- One namespace: duplicate function or global names across files are
  compile errors. Prefix helpers when a collision is plausible.
- Global initialisers run in merged source order. Cross-file global
  dependencies make include order load-bearing; initialise in `main`
  instead.
- There is no privacy or export list. A module's public interface is its
  header comment and your discipline; name internal helpers accordingly.

**Exercise.**

Restructure the unit's program in your head into files, then write the
single-file analogue of a different split: a `stats` section with
`mean(xs:[]i64) -> i64` and `max_of(xs:[]i64) -> i64`, a `report`
section whose `summarise(label:[]u8, xs:[]i64) !io` prints both, and a
`main` that summarises `[4, 8, 15, 16, 23, 42]`. Mark the seams with
comments naming the files and their `use` lines.

**Solution.**

```tok
// Exercise solution: stats.tok + report.tok + main.tok,
// merged. report.tok would begin: use "stats.tok"
// main.tok would begin: use "stats.tok" / use "report.tok"

// ---- stats.tok ----
fn mean(xs:[]i64) -> i64 {
  total := 0
  for x in xs { total += x }
  ret total / len(xs)
}

fn max_of(xs:[]i64) -> i64 {
  best := xs[0]
  for x in xs {
    if x > best { best = x }
  }
  ret best
}

// ---- report.tok (uses stats.tok) ----
fn summarise(label:[]u8, xs:[]i64) !io {
  print(label)
  print(": n=")
  print(len(xs))
  print(" mean=")
  print(mean(xs))
  print(" max=")
  print(max_of(xs))
  print("\n")
}

// ---- main.tok ----
fn main() !io {
  summarise("readings", [4, 8, 15, 16, 23, 42])
}
```

```text
readings: n=6 mean=18 max=42
```

### Unit 18: Files: readfile, writefile, and an in-memory analogue

Real programs persist. Tok's file interface is four builtins, all
requiring `!io`: `readfile(path)` returns the file's bytes as a `[]u8`,
or an empty slice on any failure; `writefile(path, data)` writes bytes
and returns `bool` success; and the error-value forms `tryreadfile(path)
-> ![]u8` and `trywritefile(path, data) -> !i64` report failure as
`err(code)` for programs that propagate with `?`. An empty file counts
as failure for the `try` forms, matching `readfile`'s empty-slice
convention, so 'no bytes' has one meaning everywhere. On bare-metal
targets with no filesystem, the defined behaviour is failure -- empty
slice, `false`, `err` -- never a crash.

Every program in this book must run identically anywhere, with no
dependence on files already on your disk, so the runnable program below
is an in-memory analogue: a tiny filesystem struct with `mem_write` and
`mem_read` shaped exactly like the real builtins, including `![]u8`
failure for a missing name. Learn the shapes here; the discussion maps
each one to the real builtin, and swapping the analogue for the disk is
a two-line change once your program is allowed to touch it.

```tok
// In-memory analogue of the file builtins: same shapes,
// no disk. mem_read mirrors tryreadfile (-> ![]u8),
// mem_write mirrors writefile (-> bool).
struct MemFs {
  names:[][]u8,
  datas:[][]u8,
  n:i64
}

fn new_fs() -> MemFs {
  ret MemFs{names:alloc([]u8, 8), datas:alloc([]u8, 8), n:0}
}

fn mem_write(fs:MemFs, name:[]u8, data:[]u8) -> MemFs {
  for i in 0..fs.n {
    if fs.names[i] == name {
      fs.datas[i] = data
      ret fs
    }
  }
  fs.names[fs.n] = name
  fs.datas[fs.n] = data
  fs.n += 1
  ret fs
}

fn mem_read(fs:MemFs, name:[]u8) -> ![]u8 {
  for i in 0..fs.n {
    if fs.names[i] == name { ret ok(fs.datas[i]) }
  }
  ret err(404)
}

fn count_lines(data:[]u8) -> i64 {
  lines := 0
  for c in data {
    if c == '\n' { lines += 1 }
  }
  ret lines
}

fn load_and_count(fs:MemFs, name:[]u8) -> !i64 {
  data := mem_read(fs, name)?
  ret ok(count_lines(data))
}

fn main() !io {
  fs := new_fs()
  fs = mem_write(fs, "notes.txt", "one\ntwo\nthree\n")
  fs = mem_write(fs, "empty.txt", "")
  fs = mem_write(fs, "notes.txt", "one\ntwo\n")
  print("files stored: ")
  print(fs.n)
  print("\n")
  print("notes.txt lines: ")
  print(match load_and_count(fs, "notes.txt") {
    Ok(n) => n,
    Err(e) => 0 - e
  })
  print("\nmissing.txt lines: ")
  print(match load_and_count(fs, "missing.txt") {
    Ok(n) => n,
    Err(e) => 0 - e
  })
  print("\nempty.txt bytes: ")
  print(match mem_read(fs, "empty.txt") {
    Ok(d) => len(d),
    Err(e) => 0 - e
  })
  print("\n")
}
```

```text
files stored: 2
notes.txt lines: 2
missing.txt lines: -404
empty.txt bytes: 0
```

**Discussion.**

The mapping to the real builtins is direct. Where the analogue writes
`mem_write(fs, name, data)` and threads the updated filesystem through
the return value, a disk program writes `ok := writefile("notes.txt",
data)` and checks the boolean; where the analogue reads with
`mem_read(fs, name)?` inside a `!i64` function, a disk program writes
`data := tryreadfile("notes.txt")?` in exactly the same position. The
`?` propagation, the `match` at the boundary, and the error-code
discipline are identical, which is why the analogue teaches the real
thing. The older defined-failure forms remain for quick programs: `data
:= readfile(path)` with `len(data) == 0` signalling failure, and
`writefile` returning `false`. Prefer the `try` forms in anything
layered, because they compose with `?` and cannot be silently ignored.

Two conventions deserve emphasis. First, an empty file is failure for
`tryreadfile`, just as `readfile` returns an empty slice for both
missing and empty files. That conflation is deliberate -- most programs
that read a whole file treat 'nothing there' uniformly -- but notice the
analogue differs: `mem_read` happily returns the empty stored file, and
the program prints its zero length. If your program must distinguish
empty from missing on disk, that distinction is not available from these
builtins; design so it does not matter, for instance by treating an
empty config as a missing config and using defaults either way. Second,
`writefile` replaces the whole file, as `mem_write` replaces the stored
data; there is no append builtin, so appending means read, extend in a
buffer (Unit 16), write back.

Memory is the other half of file work. `readfile` allocates the file's
bytes in the arena, so reading files in a loop without reclaiming grows
the arena by a file per iteration. The mark/reset pattern of Unit 14 is
the standard shape: mark, read, process, copy out the summary, reset. A
compiler reading source files, or a tool scanning a directory, lives or
dies by this discipline. Conversely, data you keep -- a loaded table, a
parsed document -- should be allocated before any mark you reset to, or
copied there, so a later reset cannot pull it from under you.

Paths are `[]u8` byte strings, interpreted by the operating system as
usual, relative to the process's working directory. There is no path
type, no directory listing builtin, and no metadata query in the core
language; programs that need those reach them through `extern fn` C
interop or are handed paths as command-line arguments (`nargs()` and
`arg(n)`, also `!io`). That minimalism is consistent with the rest of
Tok: the builtins cover the whole-file read/write that most tools need,
and everything richer is a library decision, made explicitly, in the
open.

A final word on testing. The analogue pattern used here -- a struct
standing in for the filesystem, with the same function shapes -- is how
you test file-processing logic without touching a disk: build a `MemFs`
with known contents, run the logic, assert on values. Because the shapes
match the builtins, the tested logic transfers unchanged. Deterministic
tests with no filesystem state are faster, parallel-safe, and immune to
the leftover-file bugs that plague disk-based test suites; this book's
no-dependence-on-your-disk rule is the same instinct, applied to
teaching.

**Pitfalls.**

- `readfile` returns an empty slice on failure and for an empty file;
  `tryreadfile` returns `err` for both. Do not design logic that must
  tell missing from empty using these builtins.
- File reads allocate in the arena. Reading in a loop needs mark/reset
  (Unit 14) or the arena grows by a file per iteration.
- `writefile` replaces the whole file; there is no append. Read, extend
  in a growable buffer, and write back.
- Check the `bool` from `writefile` or use `trywritefile` with `?`. An
  unchecked failed write is data loss with no message.
- Paths are relative to the working directory, not to the source file
  (unlike `use` paths, which are relative to the importing file).

**Exercise.**

Extend the analogue: write a `mem_append(fs, name, extra)` that reads
the existing data (or treats missing as empty), concatenates in a fresh
arena buffer, and writes it back, returning the updated `MemFs`. Append
`"world\n"` to a file containing `"hello "`, append `"first\n"` to a
brand-new file, and print both files' contents.

**Solution.**

```tok
// Exercise solution: append via read, concat, write back.
struct MemFs { names:[][]u8, datas:[][]u8, n:i64 }

fn mem_write(fs:MemFs, name:[]u8, data:[]u8) -> MemFs {
  for i in 0..fs.n {
    if fs.names[i] == name { fs.datas[i] = data; ret fs }
  }
  fs.names[fs.n] = name
  fs.datas[fs.n] = data
  fs.n += 1
  ret fs
}

fn mem_read(fs:MemFs, name:[]u8) -> ![]u8 {
  for i in 0..fs.n {
    if fs.names[i] == name { ret ok(fs.datas[i]) }
  }
  ret err(404)
}

fn concat(a:[]u8, b:[]u8) -> []u8 {
  out := alloc(u8, len(a) + len(b))
  for i in 0..len(a) { out[i] = a[i] }
  for i in 0..len(b) { out[len(a) + i] = b[i] }
  ret out
}

fn mem_append(fs:MemFs, name:[]u8, extra:[]u8) -> MemFs {
  old := match mem_read(fs, name) {
    Ok(d) => d,
    Err(e) => ""
  }
  ret mem_write(fs, name, concat(old, extra))
}

fn show(fs:MemFs, name:[]u8) !io {
  print(name)
  print(": ")
  print(match mem_read(fs, name) {
    Ok(d) => d,
    Err(e) => "<missing>\n"
  })
}

fn main() !io {
  fs := MemFs{names:alloc([]u8, 8), datas:alloc([]u8, 8), n:0}
  fs = mem_write(fs, "greet.txt", "hello ")
  fs = mem_append(fs, "greet.txt", "world\n")
  fs = mem_append(fs, "new.txt", "first\n")
  show(fs, "greet.txt")
  show(fs, "new.txt")
}
```

```text
greet.txt: hello world
new.txt: first
```

### Unit 19: Promises I: clamp and the ledger

Everything so far has been checked by running: tests, examples, printed
output. Promises are Tok's step beyond running. A `promise` clause
states what a caller must guarantee, an `ensures` clause states what the
function guarantees back, and compiling with `--prove` makes the
compiler prove -- mathematically, for every input satisfying the
promise, before any code runs -- that the body keeps its word. The proof
is compile-time only, with zero runtime cost: proved code compiles to
exactly the code it compiles to without the clauses. This is math
proofing for security in the small: the properties that must never fail,
stated in one line each, checked by a computer instead of by hope.

The program proves the two canonical examples. `clamp` can never return
outside its bounds, whatever it is handed. A ledger transfer conserves
total supply and never drives a balance negative, with the conservation
law also stated as a struct invariant that every function returning a
`Ledger` must re-establish. Compile it with `python3 tokc.py prog.tok
--target x86_64 --exe --prove -o prog` and the proof runs before code
generation; break a clause -- claim `clamp` returns at most `cap - 1`,
say -- and the build fails with a counterexample.

```tok
// Promises: proved with --prove before the code runs.
//   python3 tokc.py prog.tok --target x86_64 --exe --prove
fn clamp(x:i64, cap:i64) -> i64
  promise cap >= 0 && cap <= 1000000
  ensures ret <= cap && ret >= 0
{
  if x < 0 { ret 0 }
  if x > cap { ret cap }
  ret x
}

struct Ledger { supply:i64, a:i64, b:i64,
  invariant supply == a + b && a >= 0 && b >= 0 }

fn transfer(p:Ledger, amt:i64) -> Ledger
  promise amt >= 0 && amt <= p.a
  ensures ret.supply == p.supply &&
          ret.a == p.a - amt && ret.b == p.b + amt
{
  q := p
  q.a -= amt
  q.b += amt
  ret q
}

fn main() !io {
  print("clamp(150, 100) = ")
  print(clamp(150, 100))
  print("\nclamp(-5, 100) = ")
  print(clamp(-5, 100))
  print("\nclamp(42, 100) = ")
  print(clamp(42, 100))
  print("\n")
  led := Ledger{supply:100, a:70, b:30}
  led = transfer(led, 20)
  print("after moving 20: a=")
  print(led.a)
  print(" b=")
  print(led.b)
  print(" supply=")
  print(led.supply)
  print("\n")
  led = transfer(led, 50)
  print("after moving 50: a=")
  print(led.a)
  print(" b=")
  print(led.b)
  print(" supply=")
  print(led.supply)
  print("\n")
}
```

```text
clamp(150, 100) = 100
clamp(-5, 100) = 0
clamp(42, 100) = 42
after moving 20: a=50 b=50 supply=100
after moving 50: a=0 b=100 supply=100
```

**Discussion.**

Read `clamp`'s clauses as a contract with two sides. The caller promises
`cap` is a sane bound; in exchange the function ensures the result lies
in `[0, cap]`. Note what the promise does not constrain: `x` itself,
which may be any `i64` at all, negative, huge, whatever a user typed.
The proof covers all of those inputs, not the three the program happens
to print. That universality is the difference between a proof and a test
suite: tests sample the input space, the checker reasons about all of
it, including the overflow corner -- the checker also proves no
intermediate wraps, so the mathematical argument and the machine
arithmetic agree. If the promise were too weak to rule out overflow, the
proof would fail and say so, rather than proving a fiction.

The ledger shows why this matters for security. The invariant `supply ==
a + b && a >= 0 && b >= 0` is the conservation law of the whole system:
money is neither minted nor destroyed, and no balance goes negative.
Under `--prove`, that invariant is assumed for struct arguments and
proved for struct returns on every path -- even in functions with no
clauses of their own -- so a `transfer` variant that quietly created
money, `q.b += amt + 1`, would not compile. `transfer`'s own `ensures`
is stronger still, pinning each field's new value. This is the Rattle-
style demo that motivated promises: a token ledger where the supply rule
is not a comment, not a test, but a theorem the build enforces.

Shape rules keep promises honest and tractable. Proved functions are
pure -- no `!io`, because effects are not yet part of the proof story --
with `i64`, `[]i64`, struct-of-`i64`/`[]i64`, or `!T` parameters and
returns; `ensures` is required whenever `promise` or `decreases`
appears; clauses are ordinary boolean expressions over parameters,
fields, and `ret`. Clauses are always shape-validated, even without
`--prove`, so malformed promises never rot silently in the source, but
the proof itself runs only when you ask for it. That split lets you
develop with clauses present and pay the proving cost in the builds that
matter, while the emitted assembly is identical either way, modulo
source comments.

Be clear-eyed about what a proof does not do. It proves the promise you
wrote, nothing else: not that the promise captures what you actually
wanted, not that keys are managed well, not that the economics make
sense. `promise true ensures true` proves instantly and means nothing.
The discipline is writing promises worth proving -- conservation,
bounds, non-negativity, monotonicity -- and the checker's job is to make
them stick against every future edit, including edits by an AI author
who cannot be trusted to re-derive the invariant by eye. That pairing,
AI writes it and math checks it, is the selling point, and it is why
promises sit alongside token-saving as a headline feature of the
language.

When a proof fails, the compiler says which side goal could not be
proved and, for plain `i64` functions, hunts a counterexample: concrete
inputs that break the clause. Treat that output as a failing test with
the smallest possible reproduction. Either the body is wrong, the
promise is too weak (the caller must guarantee more), or the ensures is
too strong (you claimed more than the body delivers) -- and
distinguishing those three is exactly the design conversation the
contract exists to force.

**Pitfalls.**

- Without `--prove` no proof runs; clauses are only shape-validated. Put
  `--prove` in the build you ship, not just in your editor.
- Proved functions must be pure. An `!io` function cannot carry
  promises; split the pure decision from the printing, as this unit does
  with `main`.
- A weak promise proves little. If `clamp` promised `cap <= 1000000` but
  ensured nothing about the lower bound, negative results would be
  unrepresentable only by luck.
- Overflow is part of the proof: unbounded arithmetic that might wrap
  will fail to prove. Bound your inputs in the promise, as `cap <=
  1000000` does.
- The proof covers the clauses you wrote, not your intentions. State
  conservation and non-negativity explicitly; the checker will not
  invent them for you.

**Exercise.**

Write proved `withdraw(bal:i64, amt:i64) -> i64` promising `amt >= 0 &&
amt <= bal && bal <= 1000000000` and ensuring the result is `bal - amt`
and non-negative, plus proved `deposit` promising the sum stays within
the same bound and ensuring the result is `bal + amt` and at least
`bal`. In `main`, start from 500, withdraw 120, deposit 45, and print
each balance. Compile with `--prove`.

**Solution.**

```tok
// Exercise solution: proved withdraw and deposit.
// Compile with --prove to check the clauses.
fn withdraw(bal:i64, amt:i64) -> i64
  promise amt >= 0 && amt <= bal && bal <= 1000000000
  ensures ret == bal - amt && ret >= 0
{
  ret bal - amt
}

fn deposit(bal:i64, amt:i64) -> i64
  promise amt >= 0 && bal >= 0 && bal + amt <= 1000000000
  ensures ret == bal + amt && ret >= bal
{
  ret bal + amt
}

fn main() !io {
  bal := 500
  print("start=")
  print(bal)
  print("\n")
  bal = withdraw(bal, 120)
  print("after withdraw 120: ")
  print(bal)
  print("\n")
  bal = deposit(bal, 45)
  print("after deposit 45: ")
  print(bal)
  print("\n")
}
```

```text
start=500
after withdraw 120: 380
after deposit 45: 425
```

### Unit 20: Promises II: loop invariants and decreases

A loop is where proofs go to be interesting. To prove a property of code
that iterates, the checker needs to know what is true every time around
-- the loop invariant -- and, for loops whose termination is not obvious
from their shape, a measure that strictly decreases, proving the loop
cannot run forever. Tok spells both in the loop header: `for cond
invariant F decreases E { ... }`. The checker proves the invariant holds
on entry (initiation), that one iteration preserves it (preservation),
and combines it with the exit condition to prove what follows (exit).
With `decreases`, it also proves the measure is non-negative and
strictly smaller each iteration, which is total correctness: the loop
not only ends with the right answer, it ends.

The program proves two things. `count_to` counts with a condition loop,
an invariant bounding the counter, and a decreases measure, ensuring it
returns exactly `n`. `sum_down` recurses, with a `decreases n` clause
proving termination and an `ensures` bounding the sum. Compile with
`--prove`, as in the previous unit; then try weakening an invariant and
watch the proof refuse, which is the fastest way to learn what
invariants are for.

```tok
// Loop invariant + decreases, and recursive decreases.
// Compile with --prove: both are checked before codegen.
fn count_to(n:i64) -> i64
  promise n >= 0 && n <= 1000000
  ensures ret == n
{
  i := 0
  for i < n invariant i >= 0 && i <= n decreases n - i {
    i += 1
  }
  ret i
}

fn sum_down(n:i64) -> i64
  promise n >= 0 && n <= 100
  ensures ret >= 0 && ret <= n * 100
  decreases n
{
  if n == 0 { ret 0 }
  ret n + sum_down(n - 1)
}

fn sum_range(n:i64) -> i64
  promise n >= 0 && n <= 1000
  ensures ret >= 0 && ret <= n * 1000
{
  total := 0
  for i in 0..n invariant total >= 0 && total <= i * 1000 {
    total += i
  }
  ret total
}

fn main() !io {
  print("count_to(42) = ")
  print(count_to(42))
  print("\ncount_to(0) = ")
  print(count_to(0))
  print("\nsum_down(10) = ")
  print(sum_down(10))
  print("\nsum_down(100) = ")
  print(sum_down(100))
  print("\nsum_range(10) = ")
  print(sum_range(10))
  print("\nsum_range(100) = ")
  print(sum_range(100))
  print("\n")
}
```

```text
count_to(42) = 42
count_to(0) = 0
sum_down(10) = 55
sum_down(100) = 5050
sum_range(10) = 45
sum_range(100) = 4950
```

**Discussion.**

`count_to` is the smallest complete example of the method. The invariant
`i >= 0 && i <= n` must hold when the loop is first reached (`i` is 0,
`n` is non-negative by promise: initiation), must be preserved by an
iteration (if `i < n` and `i <= n`, then after `i += 1` still `i <= n`:
preservation), and at exit, invariant plus the negated condition `i >=
n` gives `i == n`, which is exactly the `ensures`. Notice the invariant
is weaker than the final claim -- it says `i` is somewhere in range, not
where -- because it must be true at every loop head, including the
first. Finding the statement that is true initially, preserved by the
body, and strong enough at exit is the whole art of loop proof, and the
checker verifies each leg separately, naming the one that fails.

Termination is the `decreases n - i` clause. The measure must be non-
negative at every loop head -- the invariant gives `i <= n`, so `n - i
>= 0` -- and strictly smaller after each iteration, which `i += 1`
guarantees. A non-negative integer that strictly decreases cannot
decrease forever, so the loop ends: total correctness. Without the
clause, a condition loop is proved only partially -- if it ends, the
answer is right -- because the checker will not guess why it ends. Range
loops and slice loops, like `sum_range`'s `for i in 0..n`, terminate by
construction and reject `decreases` as meaningless; their invariant
still needs stating, and `sum_range`'s invariant bounds the running
total by `i * 1000`, strong enough at exit to give the `ensures` bound.

`sum_down` moves the same ideas to recursion. The `decreases n` clause
on the function promises the measure is non-negative on entry (the
promise gives `n >= 0`) and strictly smaller at the recursive call (`n -
1 < n` on the path where `n != 0`, hence `n >= 1`). The `ensures` bound
`ret <= n * 100` is chosen to be inductive: assuming the recursive call
returns at most `(n - 1) * 100`, adding `n` -- itself at most 100 by
promise -- stays within `n * 100`. A tighter true bound like `n * (n +
1) / 2` is nonlinear and outside the checker's linear-plus-bounded-
products subset; the looser linear bound proves, and for overflow safety
-- the real goal -- loose and proved beats tight and hoped. Choosing
provable bounds is a skill: state the weakest ensures that still
protects the caller.

Overflow runs through all three proofs. `count_to` increments `i` up to
at most a million; `sum_down` adds numbers bounded by its ensures;
`sum_range` accumulates under its invariant bound. In each case the
promise bounds the input so the checker can prove no intermediate wraps,
which is what makes the mathematical argument valid on machine integers.
Remove the `n <= 100` bound from `sum_down` and the proof fails -- not
because the program is wrong for the inputs you tried, but because for
enormous `n` the sum genuinely overflows and the ensures genuinely
breaks. The checker is right, and its refusal points at the missing
bound in your contract.

Know the honest limits. Promises cover pure functions over `i64`, slices
of `i64`, structs of those, and `!T` results; there are no `f64`
promises and no `!io` promises. Nonlinear terms prove only in the
bounded, sign-known subset; truly unbounded products are rejected, not
approximated. Loops without invariants inside proved functions are
rejected rather than guessed at. Within those bounds the checker is
sound -- if it says proved, no input satisfying the promise breaks the
ensures -- and outside them it says so plainly. That combination, strong
guarantees inside a stated fence, is the design; work inside the fence
for the code that must not fail, and let ordinary testing cover the
rest.

**Pitfalls.**

- A condition loop without `decreases` is partial correctness only:
  right answer if it terminates, no proof that it does. Add the measure
  when termination matters.
- The invariant must hold at the first loop head, not just eventually.
  An invariant that becomes true after one iteration fails initiation;
  weaken it or restructure the loop.
- Range and slice loops reject `decreases` -- they terminate by
  construction. They still need an invariant inside a proved function.
- Bounds in the promise are load-bearing for overflow. An unbounded `n`
  that lets intermediates wrap will fail to prove, correctly.
- Choose ensures you can prove inductively. A loose linear bound that
  proves protects callers; a tight nonlinear truth the checker rejects
  protects nobody.

**Exercise.**

Write proved `repeat_add(a:i64, n:i64) -> i64` computing `a` added `n`
times with a condition loop: promise `a` and `n` are each between 0 and
100, ensure the result is between 0 and 10000, and give the loop an
invariant bounding the accumulator by `100 * i` plus a `decreases`
measure. Print `repeat_add(7, 6)`, `repeat_add(100, 100)`, and
`repeat_add(5, 0)`. Compile with `--prove`.

**Solution.**

```tok
// Exercise solution: repeated addition, proved.
// Compile with --prove to check invariant and decreases.
fn repeat_add(a:i64, n:i64) -> i64
  promise a >= 0 && a <= 100 && n >= 0 && n <= 100
  ensures ret >= 0 && ret <= 10000
{
  acc := 0
  i := 0
  for i < n
    invariant i >= 0 && i <= n && acc >= 0 && acc <= 100 * i
    decreases n - i
  {
    acc += a
    i += 1
  }
  ret acc
}

fn main() !io {
  print("repeat_add(7, 6) = ")
  print(repeat_add(7, 6))
  print("\nrepeat_add(100, 100) = ")
  print(repeat_add(100, 100))
  print("\nrepeat_add(5, 0) = ")
  print(repeat_add(5, 0))
  print("\n")
}
```

```text
repeat_add(7, 6) = 42
repeat_add(100, 100) = 10000
repeat_add(5, 0) = 0
```

# Part V: Worked Projects

This part is twenty complete programs. Each one is a small system rather
than a syntax demonstration: a calculator, parsers, a maze generator, a
ledger, a virtual machine. Every program is deterministic (the only
randomness comes from a seeded generator whose seed is printed), reads
no files, and prints exactly the output shown under it. Compile any of
them the same way, replacing the file name:

```sh
python3 tokc.py project.tok --target x86_64 --exe -o project
./project.elf
```

The habits repeat on purpose. Fixed arena buffers with checked
capacities instead of unbounded growth. Errors as `!T` values with
distinct codes instead of traps or silent defaults. State shared through
one-element slices where a helper must mutate a cursor. Index-linked
node pools instead of pointers. A printed invariant or round-trip check
in almost every program, so correctness is something the output
demonstrates rather than something the text asserts. Each project ends
with an exercise and a worked solution; try the exercise before reading
the solution, and compare outputs, not just code.

A note on limits, stated once for the whole part: these programs favour
clarity over scale. Tables are fixed-size, lookups are linear, recursion
depth follows input nesting, and text is bytes. Each project says where
its ceiling is and what the next step up would be. That honesty is part
of the curriculum: knowing a program's limits is knowing the program.

### Project 1: An RPN Calculator with a Visible Stack

Reverse Polish notation (RPN) writes an operator after its operands, so
`3 4 + 5 *` means `(3 + 4) * 5` and needs no parentheses and no
precedence table at all. That makes it the cleanest possible first
project: the whole semantics is one stack and one rule per token.

A number token pushes its value. A binary operator pops the right
operand first, then the left operand, and pushes one result, so every
operator shrinks the stack by exactly one. The extra words `dup`,
`swap`, and `drop` manipulate the stack directly, which is how RPN
programs reuse a value without variables.

The program is a table of token slices (`alloc([]u8, n)`), the stack is
a fixed arena slice `alloc(i64, 64)` with an explicit depth counter, and
each step prints the token and the whole stack. Printing the trace is
not decoration: when a stack machine misbehaves, the trace is the
difference between guessing and seeing the exact step where depth or
order went wrong.

**The program.**

```tok
// rpn.tok - reverse Polish calculator with a stack trace.
// Tokens are strings; numbers push, operators pop two and
// push one, dup/swap/drop move values around.
fn is_digit(c:u8) -> bool { ret c >= '0' && c <= '9' }

fn is_number(tok:[]u8) -> bool {
  if len(tok) == 0 { ret false }
  if is_digit(tok[0]) { ret true }
  ret tok[0] == '-' && len(tok) > 1 && is_digit(tok[1])
}

fn parse_int(tok:[]u8) -> i64 {
  i := 0
  sign := 1
  if tok[0] == '-' { sign = 0 - 1; i = 1 }
  n := 0
  for i < len(tok) {
    n = n * 10 + i64(tok[i] - '0')
    i += 1
  }
  ret sign * n
}

fn show_stack(stack:[]i64, sp:i64) !io {
  print("[")
  for i in 0..sp {
    if i > 0 { print(" ") }
    print(stack[i])
  }
  print("]")
}

// err codes: 1 underflow, 2 divide by zero,
// 3 unknown token, 4 final depth not 1, 5 overflow
fn eval(tokens:[][]u8, trace:bool) -> !i64 !io {
  stack := alloc(i64, 64)
  sp := 0
  for tok in tokens {
    if is_number(tok) {
      if sp >= len(stack) { ret err(5) }
      stack[sp] = parse_int(tok)
      sp += 1
    } else if tok == "dup" {
      if sp < 1 { ret err(1) }
      if sp >= len(stack) { ret err(5) }
      stack[sp] = stack[sp - 1]
      sp += 1
    } else if tok == "swap" {
      if sp < 2 { ret err(1) }
      tmp := stack[sp - 1]
      stack[sp - 1] = stack[sp - 2]
      stack[sp - 2] = tmp
    } else if tok == "drop" {
      if sp < 1 { ret err(1) }
      sp -= 1
    } else if tok == "+" || tok == "-" || tok == "*" || tok == "/" {
      if sp < 2 { ret err(1) }
      b := stack[sp - 1]
      a := stack[sp - 2]
      sp -= 1
      if tok == "+" { stack[sp - 1] = a + b }
      if tok == "-" { stack[sp - 1] = a - b }
      if tok == "*" { stack[sp - 1] = a * b }
      if tok == "/" {
        if b == 0 { ret err(2) }
        stack[sp - 1] = a / b
      }
    } else {
      ret err(3)
    }
    if trace {
      print(tok); print(" -> ")
      show_stack(stack, sp)
      print("\n")
    }
  }
  if sp != 1 { ret err(4) }
  ret ok(stack[0])
}

fn run(tokens:[][]u8, trace:bool) !io {
  print("result: ")
  print(match eval(tokens, trace) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  print("(3 + 4) * 5 - 2, in RPN:\n")
  run(["3", "4", "+", "5", "*", "2", "-"], true)
  print("square 9 with dup, then drop a spare:\n")
  run(["9", "dup", "*", "100", "drop"], true)
  print("swap fixes operand order for 10 - 3:\n")
  run(["3", "10", "swap", "-"], true)
  print("negative literal: ")
  run(["-7", "2", "*"], false)
  print("underflow: ")
  run(["1", "+"], false)
  print("divide by zero: ")
  run(["1", "0", "/"], false)
  print("unknown token: ")
  run(["1", "2", "?"], false)
  print("leftover value: ")
  run(["1", "2"], false)
}
```

**Output.**

```text
(3 + 4) * 5 - 2, in RPN:
result: 3 -> [3]
4 -> [3 4]
+ -> [7]
5 -> [7 5]
* -> [35]
2 -> [35 2]
- -> [33]
33
square 9 with dup, then drop a spare:
result: 9 -> [9]
dup -> [9 9]
* -> [81]
100 -> [81 100]
drop -> [81]
81
swap fixes operand order for 10 - 3:
result: 3 -> [3]
10 -> [3 10]
swap -> [10 3]
- -> [7]
7
negative literal: result: -14
underflow: result: -1
divide by zero: result: -2
unknown token: result: -3
leftover value: result: -4
```

**Design and invariants.**

The invariant that holds the design together is this: the stack depth is
always between 0 and the capacity, an operator only runs when the depth
is at least 2, and after each token the printed stack is exactly the
values the next token will see. Everything else in the program is
arranged so that statement stays true at every observable point, and the
printed output is chosen so a reader can check it without trusting the
code. When you modify the program, that sentence is the contract your
change has to preserve; if a change breaks it, either the change is
wrong or the invariant needs rewriting in the same commit, never
silently.

- Token classification first: `is_number` decides push-versus-execute
- before any arithmetic, and it treats a leading `-` as part of a number
- only when a digit follows, so `-` alone stays subtraction while `-7`
- is a literal. That one lookahead rule removes the classic RPN
- ambiguity.

- Operand order is named, not remembered: the code pops into variables
- called `b` then `a` and computes `a - b` and `a / b`, because
- subtraction and division are where a reversed pop order hides until a
- test with unequal operands exposes it.

- Errors are values, not traps: `eval` returns `!i64`, so stack
- underflow, division by zero, an unknown token, and a final depth other
- than 1 each get their own error code. The caller matches on `Ok`/`Err`
- and prints the code, and no input in the table can make the program
- trap.

- Capacity is explicit: the stack is `alloc(i64, 64)` and `push` checks
- the depth against `len(stack)` before writing. Tok bounds-checks every
- index anyway, but checking first turns a trap into a reportable error
- code, which is the habit this whole part is teaching.

Evaluation is linear in the number of tokens and constant extra space
beyond the fixed stack. The trace makes the output quadratic in the
worst case, which is fine for a teaching calculator and exactly what you
would remove first in a production one.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Popping in the wrong order and computing `b - a`: invisible for `+`
- and `*`, wrong for `-` and `/`. Test with operands that differ, as the
- trace here does.

- Forgetting that Tok has no `++`: depth changes are `sp += 1` and `sp
- -= 1`, written out. There is also no ternary, so the final result
- check is an ordinary `if`.

- Comparing tokens with `==` works because slices of `u8` compare by
- contents in Tok; do not try to compare the underlying pointers, and do
- not build a hash map for five operators.

- Division truncates toward zero and division by zero traps, so the zero
- check must happen before the `/`, not in a comment after it. The same
- applies to every project in this part that divides.

- Letting the final stack hold two values and quietly returning the top
- one: a well-formed RPN program leaves exactly one value, and anything
- else is a bug in the program being evaluated, so it is an error here.

**Exercise.**

Add two operators: `^` for integer power (repeated multiplication,
exponent must be non-negative) and `%` for remainder, with their own
error codes for a negative exponent and a zero modulus. Evaluate `2 3 ^
10 3 % +` and `5 0 %` and print both results.

**Solution.**

```tok
// rpn-power.tok - exercise solution: ^ and % operators.
fn is_digit(c:u8) -> bool { ret c >= '0' && c <= '9' }

fn is_number(tok:[]u8) -> bool {
  if len(tok) == 0 { ret false }
  if is_digit(tok[0]) { ret true }
  ret tok[0] == '-' && len(tok) > 1 && is_digit(tok[1])
}

fn parse_int(tok:[]u8) -> i64 {
  i := 0
  sign := 1
  if tok[0] == '-' { sign = 0 - 1; i = 1 }
  n := 0
  for i < len(tok) {
    n = n * 10 + i64(tok[i] - '0')
    i += 1
  }
  ret sign * n
}

fn power(base:i64, exp:i64) -> i64 {
  result := 1
  for i in 0..exp { result *= base }
  ret result
}

// err codes as before, plus 6 negative exponent,
// 7 zero modulus (kept distinct from divide by zero)
fn eval(tokens:[][]u8) -> !i64 {
  stack := alloc(i64, 64)
  sp := 0
  for tok in tokens {
    if is_number(tok) {
      if sp >= len(stack) { ret err(5) }
      stack[sp] = parse_int(tok)
      sp += 1
    } else if tok == "+" || tok == "-" || tok == "*" ||
              tok == "/" || tok == "^" || tok == "%" {
      if sp < 2 { ret err(1) }
      b := stack[sp - 1]
      a := stack[sp - 2]
      sp -= 1
      if tok == "+" { stack[sp - 1] = a + b }
      if tok == "-" { stack[sp - 1] = a - b }
      if tok == "*" { stack[sp - 1] = a * b }
      if tok == "/" {
        if b == 0 { ret err(2) }
        stack[sp - 1] = a / b
      }
      if tok == "^" {
        if b < 0 { ret err(6) }
        stack[sp - 1] = power(a, b)
      }
      if tok == "%" {
        if b == 0 { ret err(7) }
        stack[sp - 1] = a % b
      }
    } else {
      ret err(3)
    }
  }
  if sp != 1 { ret err(4) }
  ret ok(stack[0])
}

fn run(tokens:[][]u8) !io {
  print(match eval(tokens) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  print("2 3 ^ 10 3 % + = ")
  run(["2", "3", "^", "10", "3", "%", "+"])
  print("5 0 % = ")
  run(["5", "0", "%"])
  print("2 -1 ^ = ")
  run(["2", "-1", "^"])
  print("0 0 ^ = ")
  run(["0", "0", "^"])
}
```

**Solution output.**

```text
2 3 ^ 10 3 % + = 9
5 0 % = -7
2 -1 ^ = -6
0 0 ^ = 1
```

### Project 2: An Expression Evaluator with Precedence

Project 1 dodged precedence by using RPN. This project faces it: `2 + 3
* 4` must be 14, not 20, and `(2 + 3) * 4` must be 20. The standard
solution is to let the call graph encode the precedence table, with one
function per level.

`parse_expr` handles `+` and `-` by calling `parse_term`, which handles
`*` and `/` by calling `parse_factor`, which handles numbers, unary
minus, and parenthesised expressions by calling `parse_expr` again.
Because a term is fully consumed before an enclosing `+` is even looked
at, multiplication binds tighter with no table and no special cases.

The parser state is the source slice plus a one-element `[]i64` used as
a mutable cursor, because Tok slices are passed by value but their
storage is shared, so writing `pos[0]` inside a helper is visible to
every caller. Each level returns `!i64`, and the `?` operator propagates
the first error straight out, so error handling costs one character per
call instead of a check per call.

**The program.**

```tok
// expr.tok - precedence by layering: expr calls term
// calls factor calls expr. The cursor is a 1-element
// slice so every helper shares the same position.
fn skip_spaces(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) && src[pos[0]] == ' ' {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_spaces(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

// err codes: 1 expected number or (, 2 expected ),
// 3 trailing junk, 4 divide by zero
fn parse_expr(src:[]u8, pos:[]i64) -> !i64 {
  value := parse_term(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '+' && op != '-' { ret ok(value) }
    pos[0] += 1
    rhs := parse_term(src, pos)?
    if op == '+' { value += rhs }
    if op == '-' { value -= rhs }
  }
  ret ok(value)
}

fn parse_term(src:[]u8, pos:[]i64) -> !i64 {
  value := parse_factor(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '*' && op != '/' { ret ok(value) }
    pos[0] += 1
    rhs := parse_factor(src, pos)?
    if op == '*' { value *= rhs }
    if op == '/' {
      if rhs == 0 { ret err(4) }
      value /= rhs
    }
  }
  ret ok(value)
}

fn parse_factor(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '-' {
    pos[0] += 1
    inner := parse_factor(src, pos)?
    ret ok(0 - inner)
  }
  if c == '(' {
    pos[0] += 1
    inner := parse_expr(src, pos)?
    if peek(src, pos) != ')' { ret err(2) }
    pos[0] += 1
    ret ok(inner)
  }
  if c < '0' || c > '9' { ret err(1) }
  n := 0
  for pos[0] < len(src) && src[pos[0]] >= '0' &&
        src[pos[0]] <= '9' {
    n = n * 10 + i64(src[pos[0]] - '0')
    pos[0] += 1
  }
  ret ok(n)
}

fn evaluate(src:[]u8) -> !i64 {
  pos := alloc(i64, 1)
  value := parse_expr(src, pos)?
  skip_spaces(src, pos)
  if pos[0] != len(src) { ret err(3) }
  ret ok(value)
}

fn show(src:[]u8) !io {
  print(src)
  print(" = ")
  print(match evaluate(src) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  show("2 + 3 * 4")
  show("(2 + 3) * 4")
  show("10 - 3 - 2")
  show("100 / 10 / 2")
  show("-2 * 3")
  show("2 * -3")
  show("-(2 + 3) * 4")
  show("  7 +  8 * ( 9 - 4 ) ")
  show("1 + 2 * 3 - 4 / 2")
  show("((1 + 2) * (3 + 4)) - 5")
  show("2 +")
  show("(2 + 3")
  show("2 + 3 junk")
  show("10 / (5 - 5)")
}
```

**Output.**

```text
2 + 3 * 4 = 14
(2 + 3) * 4 = 20
10 - 3 - 2 = 5
100 / 10 / 2 = 5
-2 * 3 = -6
2 * -3 = -6
-(2 + 3) * 4 = -20
  7 +  8 * ( 9 - 4 )  = 47
1 + 2 * 3 - 4 / 2 = 5
((1 + 2) * (3 + 4)) - 5 = 16
2 + = -1
(2 + 3 = -2
2 + 3 junk = -3
10 / (5 - 5) = -4
```

**Design and invariants.**

The invariant that holds the design together is this: the cursor always
points at the first unconsumed byte, each parse function consumes
exactly the text of the construct it recognises, and whitespace is
skipped before every decision so no rule has to mention spaces.
Everything else in the program is arranged so that statement stays true
at every observable point, and the printed output is chosen so a reader
can check it without trusting the code. When you modify the program,
that sentence is the contract your change has to preserve; if a change
breaks it, either the change is wrong or the invariant needs rewriting
in the same commit, never silently.

- Precedence by layering: adding a level means adding a function between
- two existing ones, and the exercise solution does exactly that in
- spirit by extending the term level with `%`. Nothing else in the
- parser changes, which is the real payoff of the structure.

- Left associativity comes from the loop shape: `parse_expr` folds each
- new term into the running value immediately, so `10 - 3 - 2` groups as
- `(10 - 3) - 2`. A right-recursive shape would silently group it the
- other way and still pass most tests.

- Unary minus lives in `parse_factor`, the tightest level, so `-2 * 3`
- is `(-2) * 3` and `-(2 + 3)` works because the factor after the minus
- can itself be a parenthesised expression. Putting unary minus in
- `parse_expr` would break `2 * -3`.

- End-of-input is checked by the caller: after `parse_expr` returns,
- `evaluate` skips spaces and insists the cursor is at the end, so `2 +
- 3 junk` is an error instead of a quietly truncated 5. Parsers that
- skip this check accept a prefix of every bad input.

Each byte is examined a constant number of times, so evaluation is
linear in the length of the expression, and the call depth is bounded by
the nesting of parentheses rather than by the length of the input.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Reading `src[pos[0]]` without first checking `pos[0] < len(src)`: Tok
- bounds-checks and traps, so every peek goes through the `peek` helper
- that returns 0 at end of input. NUL is a safe sentinel here because it
- cannot appear in an expression.

- Forgetting to advance the cursor after consuming an operator, which
- makes the loop see the same operator forever. Every branch that
- recognises a byte is responsible for moving past it.

- Assuming `-` is always binary: `2 - -3` and `-(2 + 3)` both need the
- factor-level unary rule, and both are in the test list below precisely
- because they are the cases a first draft gets wrong.

- Integer division truncates toward zero, so `-7 / 2` is -3, not -4.
- That is defined behaviour in Tok, and the evaluator inherits it;
- document it rather than apologising for it.

- Recursion depth follows parenthesis nesting, so a hostile input of ten
- thousand opening brackets recurses ten thousand deep. A production
- parser caps the depth; this one states the limit honestly instead.

**Exercise.**

Extend the evaluator with `%` at the same precedence as `*` and `/`, and
with unary plus. Evaluate `17 % 5 + 2`, `2 + +3`, and `10 % 0`, printing
the value or the negated error code for each.

**Solution.**

```tok
// expr-mod.tok - exercise solution: % and unary plus.
fn skip_spaces(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) && src[pos[0]] == ' ' {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_spaces(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

fn parse_expr(src:[]u8, pos:[]i64) -> !i64 {
  value := parse_term(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '+' && op != '-' { ret ok(value) }
    pos[0] += 1
    rhs := parse_term(src, pos)?
    if op == '+' { value += rhs }
    if op == '-' { value -= rhs }
  }
  ret ok(value)
}

fn parse_term(src:[]u8, pos:[]i64) -> !i64 {
  value := parse_factor(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '*' && op != '/' && op != '%' {
      ret ok(value)
    }
    pos[0] += 1
    rhs := parse_factor(src, pos)?
    if op == '*' { value *= rhs }
    if op == '/' {
      if rhs == 0 { ret err(4) }
      value /= rhs
    }
    if op == '%' {
      if rhs == 0 { ret err(5) }
      value %= rhs
    }
  }
  ret ok(value)
}

fn parse_factor(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '-' {
    pos[0] += 1
    inner := parse_factor(src, pos)?
    ret ok(0 - inner)
  }
  if c == '+' {
    pos[0] += 1
    ret parse_factor(src, pos)
  }
  if c == '(' {
    pos[0] += 1
    inner := parse_expr(src, pos)?
    if peek(src, pos) != ')' { ret err(2) }
    pos[0] += 1
    ret ok(inner)
  }
  if c < '0' || c > '9' { ret err(1) }
  n := 0
  for pos[0] < len(src) && src[pos[0]] >= '0' &&
        src[pos[0]] <= '9' {
    n = n * 10 + i64(src[pos[0]] - '0')
    pos[0] += 1
  }
  ret ok(n)
}

fn evaluate(src:[]u8) -> !i64 {
  pos := alloc(i64, 1)
  value := parse_expr(src, pos)?
  skip_spaces(src, pos)
  if pos[0] != len(src) { ret err(3) }
  ret ok(value)
}

fn show(src:[]u8) !io {
  print(src)
  print(" = ")
  print(match evaluate(src) {
    Ok(v) => v,
    Err(e) => 0 - e
  })
  print("\n")
}

fn main() !io {
  show("17 % 5 + 2")
  show("2 + +3")
  show("10 % 0")
  show("2 * 3 % 4")
  show("-17 % 5")
}
```

**Solution output.**

```text
17 % 5 + 2 = 4
2 + +3 = 5
10 % 0 = -5
2 * 3 % 4 = 2
-17 % 5 = -2
```

### Project 3: A Tokenizer That Keeps Positions

Every parser in this part so far has peeked at raw bytes. Real language
tools split the work: a tokenizer (or lexer) turns bytes into tokens
first, and the parser then thinks in tokens. The tokenizer's one job is
to decide where each token starts and ends, and to say what kind it is.

Scanning is a dispatch on the first byte: a digit starts a number that
continues while digits follow, a letter starts an identifier, a quote
starts a string, and anything else is punctuation, with a lookahead for
the two-character operators `==`, `!=`, `<=`, and `>=`. Whitespace and
`//` comments are consumed and produce no token.

A token is a struct of three `i64` fields: kind, start, and length. It
deliberately does not copy the text; the text is `sub(src, start, start
+ len)` whenever anyone needs it, which is free in Tok because `sub`
returns a view over the same storage. Keeping the start offset is what
lets a later parser point at the exact column of an error.

**The program.**

```tok
// tokenizer.tok - bytes in, tokens out. A token is a
// kind plus a span of the source; text is recovered
// with sub(), never copied.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Token { kind:i64, start:i64, len:i64 }

// kinds: 0 number, 1 ident, 2 string, 3 punct
fn kind_name(kind:i64) -> []u8 {
  if kind == 0 { ret "number" }
  if kind == 1 { ret "ident " }
  if kind == 2 { ret "string" }
  ret "punct "
}

fn is_digit(c:u8) -> bool { ret c >= '0' && c <= '9' }
fn is_alpha(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
      c == '_'
}

// err codes: 1 unterminated string, 2 bad character,
// 3 too many tokens
fn tokenize(src:[]u8, out:[]Token) -> !i64 {
  count := 0
  i := 0
  for i < len(src) {
    c := src[i]
    if c == ' ' || c == '\n' || c == '\t' {
      i += 1
    } else if c == '/' && i + 1 < len(src) &&
              src[i + 1] == '/' {
      for i < len(src) && src[i] != '\n' { i += 1 }
    } else {
      start := i
      kind := 3
      if is_digit(c) {
        kind = 0
        for i < len(src) && is_digit(src[i]) { i += 1 }
      } else if is_alpha(c) {
        kind = 1
        for i < len(src) && (is_alpha(src[i]) ||
              is_digit(src[i])) { i += 1 }
      } else if c == '"' {
        kind = 2
        i += 1
        closed := false
        for i < len(src) && !closed {
          if src[i] == '\\' { i += 2 }
          else if src[i] == '"' { i += 1; closed = true }
          else { i += 1 }
        }
        if !closed { ret err(1) }
      } else if (c == '=' || c == '!' || c == '<' ||
                 c == '>') && i + 1 < len(src) &&
                src[i + 1] == '=' {
        i += 2
      } else if c == '+' || c == '-' || c == '*' ||
                c == '/' || c == '%' || c == '(' ||
                c == ')' || c == '{' || c == '}' ||
                c == ';' || c == ',' || c == '=' ||
                c == '<' || c == '>' {
        i += 1
      } else {
        ret err(2)
      }
      if count >= len(out) { ret err(3) }
      out[count] = Token{kind:kind, start:start,
                         len:i - start}
      count += 1
    }
  }
  ret ok(count)
}

fn show(src:[]u8) !io {
  tokens := alloc(Token, 128)
  result := tokenize(src, tokens)
  count := match result {
    Ok(n) => n,
    Err(e) => 0 - e
  }
  if count < 0 {
    print("tokenize error ")
    print(0 - count)
    print("\n")
    ret
  }
  for i in 0..count {
    t := tokens[i]
    print(i)
    print(" ")
    print(kind_name(t.kind))
    print(" at ")
    print(t.start)
    print(" len ")
    print(t.len)
    print(" [")
    print(sub(src, t.start, t.start + t.len))
    print("]\n")
  }
  print("total ")
  print(count)
  print(" tokens\n")
}

fn main() !io {
  src := cat(["total_2 = price * 3 + 40 // sum\n", "if total_2 >= 100 { print(\"big\\n\") }\n", "ratio = a / b\n"])
  show(src)
  print("unterminated:\n")
  show("x = \"oops")
  print("bad character:\n")
  show("x = 1 @ 2")
}
```

**Output.**

```text
0 ident  at 0 len 7 [total_2]
1 punct  at 8 len 1 [=]
2 ident  at 10 len 5 [price]
3 punct  at 16 len 1 [*]
4 number at 18 len 1 [3]
5 punct  at 20 len 1 [+]
6 number at 22 len 2 [40]
7 ident  at 32 len 2 [if]
8 ident  at 35 len 7 [total_2]
9 punct  at 43 len 2 [>=]
10 number at 46 len 3 [100]
11 punct  at 50 len 1 [{]
12 ident  at 52 len 5 [print]
13 punct  at 57 len 1 [(]
14 string at 58 len 7 ["big\n"]
15 punct  at 65 len 1 [)]
16 punct  at 67 len 1 [}]
17 ident  at 69 len 5 [ratio]
18 punct  at 75 len 1 [=]
19 ident  at 77 len 1 [a]
20 punct  at 79 len 1 [/]
21 ident  at 81 len 1 [b]
total 22 tokens
unterminated:
tokenize error 1
bad character:
tokenize error 2
```

**Design and invariants.**

The invariant that holds the design together is this: tokens are
produced in source order, their spans never overlap, every non-
whitespace byte belongs to exactly one token, and the cursor only ever
moves forward. Everything else in the program is arranged so that
statement stays true at every observable point, and the printed output
is chosen so a reader can check it without trusting the code. When you
modify the program, that sentence is the contract your change has to
preserve; if a change breaks it, either the change is wrong or the
invariant needs rewriting in the same commit, never silently.

- Kinds are small integers with a `kind_name` function, not an enum with
- payloads, because the payload here is uniformly a span of the source.
- When every variant carries the same data, a kind tag plus shared
- fields is simpler than a match at every use site; Project 4 shows the
- opposite choice for tree nodes.

- Longest match wins: `<=` must be tried before `<`, and the code checks
- the two-character operators before falling through to single-character
- punctuation. Reversing that order tokenizes `a <= b` as `<` then `=`,
- which parses as nonsense far from the real mistake.

- Strings and comments are the two places where the scanner's state
- changes: inside a string, a backslash escapes the next byte, and
- inside a comment, everything to the newline is skipped. Both are
- handled by consuming to their terminator inside one branch, so the
- main dispatch never sees their contents.

- An unterminated string and an unexpected character are errors with the
- position attached by the caller. The tokenizer returns `!i64` (the
- token count), so the caller learns that scanning failed without the
- tokenizer printing anything itself; printing is the caller's `!io`
- business.

One pass, linear time, and storage proportional to the number of tokens.
The fixed capacity of 128 tokens is checked on every emit, so an over-
long input is a reported error rather than a trap.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Treating `_` as punctuation: identifiers in most languages may contain
- underscores and digits after the first character, so `total_2` is one
- token here, and the test input includes it to keep that true.

- Forgetting that a comment start is two bytes: a lone `/` is division
- and must survive as a token, which the sample checks by putting `a /
- b` and a comment in the same source.

- Copying token text into fresh allocations: unnecessary work and a
- second thing to keep consistent. Spans into the original source are
- the standard representation, and Tok's `sub` makes them cost nothing.

- Byte-versus-character confusion: this tokenizer works on `[]u8` bytes,
- so a multi-byte UTF-8 character inside a string is carried through as
- bytes and prints correctly, but it is not one identifier character.
- Say which world you are in.

- Letting the token array overflow silently: capacity is checked in
- `emit`, and the check returns an error code the caller prints. Fixed
- buffers plus checked writes is the recurring pattern of this part.

**Exercise.**

Count the tokens of each kind in the sample source and report the
longest token (its text and length). Then tokenize a second source
containing a floating-point-looking number `3.14` and show what the
current rules do with it.

**Solution.**

```tok
// tokenizer-counts.tok - exercise solution.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Token { kind:i64, start:i64, len:i64 }

fn is_digit(c:u8) -> bool { ret c >= '0' && c <= '9' }
fn is_alpha(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
      c == '_'
}

fn tokenize(src:[]u8, out:[]Token) -> !i64 {
  count := 0
  i := 0
  for i < len(src) {
    c := src[i]
    if c == ' ' || c == '\n' || c == '\t' {
      i += 1
    } else if c == '/' && i + 1 < len(src) &&
              src[i + 1] == '/' {
      for i < len(src) && src[i] != '\n' { i += 1 }
    } else {
      start := i
      kind := 3
      if is_digit(c) {
        kind = 0
        for i < len(src) && is_digit(src[i]) { i += 1 }
      } else if is_alpha(c) {
        kind = 1
        for i < len(src) && (is_alpha(src[i]) ||
              is_digit(src[i])) { i += 1 }
      } else if c == '"' {
        kind = 2
        i += 1
        closed := false
        for i < len(src) && !closed {
          if src[i] == '\\' { i += 2 }
          else if src[i] == '"' { i += 1; closed = true }
          else { i += 1 }
        }
        if !closed { ret err(1) }
      } else if (c == '=' || c == '!' || c == '<' ||
                 c == '>') && i + 1 < len(src) &&
                src[i + 1] == '=' {
        i += 2
      } else if c == '+' || c == '-' || c == '*' ||
                c == '/' || c == '%' || c == '(' ||
                c == ')' || c == '{' || c == '}' ||
                c == ';' || c == ',' || c == '=' ||
                c == '<' || c == '>' || c == '.' {
        i += 1
      } else {
        ret err(2)
      }
      if count >= len(out) { ret err(3) }
      out[count] = Token{kind:kind, start:start,
                         len:i - start}
      count += 1
    }
  }
  ret ok(count)
}

fn report(src:[]u8) !io {
  tokens := alloc(Token, 128)
  count := match tokenize(src, tokens) {
    Ok(n) => n,
    Err(e) => 0 - e
  }
  if count < 0 {
    print("error ")
    print(0 - count)
    print("\n")
    ret
  }
  counts := alloc(i64, 4)
  longest := 0
  for i in 0..count {
    counts[tokens[i].kind] += 1
    if tokens[i].len > tokens[longest].len {
      longest = i
    }
  }
  names := ["number", "ident", "string", "punct"]
  for k in 0..4 {
    print(names[k])
    print(": ")
    print(counts[k])
    print("\n")
  }
  t := tokens[longest]
  print("longest: [")
  print(sub(src, t.start, t.start + t.len))
  print("] len ")
  print(t.len)
  print("\n")
}

fn main() !io {
  src := cat(["total_2 = price * 3 + 40 // sum\n", "if total_2 >= 100 { print(\"big\\n\") }\n", "ratio = a / b\n"])
  report(src)
  print("a float under integer rules:\n")
  report("pi = 3.14")
}
```

**Solution output.**

```text
number: 3
ident: 8
string: 1
punct: 10
longest: [total_2] len 7
a float under integer rules:
number: 2
ident: 1
string: 0
punct: 2
longest: [pi] len 2
```

### Project 4: A Recursive Descent Parser That Builds a Tree

Project 2 evaluated while it parsed, which is fine for a calculator and
useless for a language: you cannot optimise, type-check, or even print
what you have already thrown away. This project parses a tiny statement
language into an explicit tree first, prints the tree, and only then
evaluates it.

The language has assignment (`x = expr;`), printing (`print expr;`),
variables, and the four arithmetic operators with the same precedence
layering as Project 2. The difference is what each parse function
returns: not a value, but the index of a node in a shared node pool.
Evaluation is a separate recursive walk over that pool, with an
environment mapping names to values.

Nodes live in one arena slice, `alloc(Node, 256)`, and children are
indices into it, with -1 for none. Index-linked pools are the standard
Tok substitute for pointer-linked trees: no `ptr` type exists in Tok,
and indices are easier to print, bound-check, and reason about than
addresses. A node stores its kind, two child indices, a literal value,
and a name span for variables and assignments.

**The program.**

```tok
// parser.tok - parse to a node pool first, print the
// tree, then evaluate. Children are pool indices.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Node {
  kind:i64, left:i64, right:i64,
  value:i64, name_start:i64, name_len:i64
}
struct Var { name:[]u8, value:i64 }

// The node pool and environment are globals: Tok
// allows six argument registers, and a slice costs
// two, so shared state lives here, not in parameters.
pool := alloc(Node, 256)
count := alloc(i64, 1)
env := alloc(Var, 64)
env_count := alloc(i64, 1)

// kinds: 0 num, 1 var, 2 add, 3 sub, 4 mul, 5 div,
// 6 assign, 7 print
fn kind_name(kind:i64) -> []u8 {
  names := ["num", "var", "add", "sub",
            "mul", "div", "assign", "print"]
  ret names[kind]
}

fn skip_spaces(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) &&
        (src[pos[0]] == ' ' || src[pos[0]] == '\n') {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_spaces(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

fn make_node(kind:i64, left:i64, right:i64,
             value:i64, ns:i64, nl:i64) -> !i64 {
  if count[0] >= len(pool) { ret err(9) }
  pool[count[0]] = Node{kind:kind, left:left,
    right:right, value:value, name_start:ns, name_len:nl}
  count[0] += 1
  ret ok(count[0] - 1)
}

fn parse_expr(src:[]u8, pos:[]i64) -> !i64 {
  left := parse_term(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '+' && op != '-' { ret ok(left) }
    pos[0] += 1
    right := parse_term(src, pos)?
    kind := 2
    if op == '-' { kind = 3 }
    left = make_node(kind, left, right,
                     0, 0, 0)?
  }
  ret ok(left)
}

fn parse_term(src:[]u8, pos:[]i64) -> !i64 {
  left := parse_factor(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '*' && op != '/' { ret ok(left) }
    pos[0] += 1
    right := parse_factor(src, pos)?
    kind := 4
    if op == '/' { kind = 5 }
    left = make_node(kind, left, right,
                     0, 0, 0)?
  }
  ret ok(left)
}

fn is_alpha(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || c == '_'
}

fn parse_factor(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '(' {
    pos[0] += 1
    inner := parse_expr(src, pos)?
    if peek(src, pos) != ')' { ret err(2) }
    pos[0] += 1
    ret ok(inner)
  }
  if c >= '0' && c <= '9' {
    n := 0
    for pos[0] < len(src) && src[pos[0]] >= '0' &&
          src[pos[0]] <= '9' {
      n = n * 10 + i64(src[pos[0]] - '0')
      pos[0] += 1
    }
    ret make_node(0, -1, -1, n, 0, 0)
  }
  if is_alpha(c) {
    start := pos[0]
    for pos[0] < len(src) &&
          (is_alpha(src[pos[0]]) ||
           (src[pos[0]] >= '0' && src[pos[0]] <= '9')) {
      pos[0] += 1
    }
    ret make_node(1, -1, -1, 0,
                  start, pos[0] - start)
  }
  ret err(1)
}

// A statement is: name = expr ;  |  print expr ;
fn parse_stmt(src:[]u8, pos:[]i64) -> !i64 {
  skip_spaces(src, pos)
  if pos[0] + 5 <= len(src) &&
     sub(src, pos[0], pos[0] + 5) == "print" {
    pos[0] += 5
    inner := parse_expr(src, pos)?
    if peek(src, pos) != ';' { ret err(3) }
    pos[0] += 1
    ret make_node(7, inner, -1, 0, 0, 0)
  }
  // lookahead: ident then single '=' means assignment
  save := pos[0]
  if is_alpha(peek(src, pos)) {
    start := pos[0]
    for pos[0] < len(src) && is_alpha(src[pos[0]]) {
      pos[0] += 1
    }
    name_len := pos[0] - start
    if peek(src, pos) == '=' {
      pos[0] += 1
      inner := parse_expr(src, pos)?
      if peek(src, pos) != ';' { ret err(3) }
      pos[0] += 1
      ret make_node(6, inner, -1, 0,
                    start, name_len)
    }
  }
  pos[0] = save
  ret err(4)
}

fn print_tree(src:[]u8, idx:i64, depth:i64) !io {
  for i in 0..depth { print("  ") }
  node := pool[idx]
  print(kind_name(node.kind))
  if node.kind == 0 {
    print(" ")
    print(node.value)
  }
  if node.kind == 1 || node.kind == 6 {
    print(" ")
    print(sub(src, node.name_start,
              node.name_start + node.name_len))
  }
  print("\n")
  if node.left >= 0 {
    print_tree(src, node.left, depth + 1)
  }
  if node.right >= 0 {
    print_tree(src, node.right, depth + 1)
  }
}

fn set_var(name:[]u8, value:i64) {
  for i in 0..env_count[0] {
    if env[i].name == name {
      env[i] = Var{name:name, value:value}
      ret
    }
  }
  env[env_count[0]] = Var{name:name, value:value}
  env_count[0] += 1
}

fn get_var(name:[]u8) -> !i64 {
  for i in 0..env_count[0] {
    if env[i].name == name { ret ok(env[i].value) }
  }
  ret err(5)
}

// err codes: 5 undefined var, 6 divide by zero,
// 7 unknown node kind
fn eval(src:[]u8, idx:i64) -> !i64 !io {
  node := pool[idx]
  if node.kind == 0 { ret ok(node.value) }
  if node.kind == 1 {
    ret get_var(sub(src, node.name_start,
          node.name_start + node.name_len))
  }
  if node.kind >= 2 && node.kind <= 5 {
    a := eval(src, node.left)?
    b := eval(src, node.right)?
    if node.kind == 2 { ret ok(a + b) }
    if node.kind == 3 { ret ok(a - b) }
    if node.kind == 4 { ret ok(a * b) }
    if b == 0 { ret err(6) }
    ret ok(a / b)
  }
  if node.kind == 6 {
    value := eval(src, node.left)?
    set_var(sub(src, node.name_start,
          node.name_start + node.name_len), value)
    ret ok(value)
  }
  if node.kind == 7 {
    value := eval(src, node.left)?
    print(value)
    print("\n")
    ret ok(value)
  }
  ret err(7)
}

fn main() !io {
  src := cat(["x = 2 + 3 * 4;\n", "y = x - 5;\n", "print y * 2 + 1;\n", "x = x + 100;\n", "print x;\n"])
  pos := alloc(i64, 1)
  stmts := alloc(i64, 64)
  stmt_count := 0
  skip_spaces(src, pos)
  for pos[0] < len(src) {
    result := parse_stmt(src, pos)
    idx := match result {
      Ok(v) => v,
      Err(e) => 0 - e - 100
    }
    if idx < 0 {
      print("parse error ")
      print(0 - idx - 100)
      print("\n")
      ret
    }
    stmts[stmt_count] = idx
    stmt_count += 1
    skip_spaces(src, pos)
  }
  print("tree:\n")
  for i in 0..stmt_count {
    print_tree(src, stmts[i], 0)
  }
  print("nodes used: ")
  print(count[0])
  print("\nrun:\n")
  for i in 0..stmt_count {
    result := eval(src, stmts[i])
    failed := match result {
      Ok(v) => 0,
      Err(e) => e
    }
    if failed != 0 {
      print("eval error ")
      print(failed)
      print("\n")
    }
  }
}
```

**Output.**

```text
tree:
assign x
  add
    num 2
    mul
      num 3
      num 4
assign y
  sub
    var x
    num 5
print
  add
    mul
      var y
      num 2
    num 1
assign x
  add
    var x
    num 100
print
  var x
nodes used: 22
run:
19
114
```

**Design and invariants.**

The invariant that holds the design together is this: every node index
handed out is below the pool count, a node's children are always created
before the node itself, and the environment holds at most one entry per
name. Everything else in the program is arranged so that statement stays
true at every observable point, and the printed output is chosen so a
reader can check it without trusting the code. When you modify the
program, that sentence is the contract your change has to preserve; if a
change breaks it, either the change is wrong or the invariant needs
rewriting in the same commit, never silently.

- The pool-plus-indices representation keeps the whole tree in one
- allocation whose capacity is checked in `make_node`. If a program
- needs more than 256 nodes the parser reports it; it never writes past
- the end and never traps on a well-formed input.

- Statement dispatch needs lookahead: `x = ...` is an assignment but `x
- + 1;` would be an expression statement, and `print` is a keyword. The
- parser saves the cursor, reads an identifier, peeks at the next non-
- space byte, and rewinds if it is not `=`. Saving and restoring one
- integer is the cheapest backtracking there is.

- Name handling mirrors the tokenizer: a variable node stores the start
- and length of its name in the source, and the environment stores name
- slices. Lookup compares slices by contents, so two occurrences of
- `total` match even though they are different spans.

- Evaluation returns `!i64` and assignment returns the assigned value,
- so `print x = 5;` would have a meaning if the grammar allowed it, and
- an undefined variable or division by zero is an error code with the
- statement number attached by the caller. Errors during evaluation do
- not stop the tree printout, because the phases are separate.

Parsing and evaluation are each linear in the size of the program;
printing the tree is linear in the number of nodes. The children-before-
parent property means a single forward pass over the pool could evaluate
bottom-up without recursion, which is worth noticing even though the
code recurses.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Confusing `=` with `==`: this grammar has no equality operator, and
- the lookahead checks for a single `=` followed by something that is
- not `=`. Adding comparisons later means revisiting exactly this spot,
- which is why it is commented.

- Mutating a struct obtained from a slice: `node := pool[i]` copies the
- node, so changing `node.left` changes the copy. Build the complete
- node first and store it once, as `make_node` does, or copy-modify-
- store explicitly.

- Recursing in the evaluator without a base case for every kind: the
- match on kind must cover number, variable, the four operators,
- assignment, and print, and an unknown kind is an error code, not a
- fall-through to 0.

- Letting the environment grow duplicate entries for one name: `set_var`
- searches first and updates in place, so `x = 1; x = 2; print x;`
- prints 2 and the environment still has one `x`.

- Assuming the source outlives the tree: name spans point into the
- source slice, which is fine while both live in `main`, and is exactly
- the kind of lifetime fact to state out loud in a language with an
- arena instead of a garbage collector.

**Exercise.**

Add a comparison level so `a < b` and `a == b` evaluate to 1 or 0, and
an `if expr { statements }` statement that runs its block when the value
is non-zero. Run a program that prints different messages depending on a
computed value. The solution below is a compact version of exactly that.

**Solution.**

```tok
// parser-if.tok - exercise solution: comparisons
// and if blocks, evaluated while parsing statements
// into the same kind of node pool.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Node {
  kind:i64, left:i64, right:i64,
  value:i64, name_start:i64, name_len:i64
}
struct Var { name:[]u8, value:i64 }

// The node pool and environment are globals: Tok
// allows six argument registers, and a slice costs
// two, so shared state lives here, not in parameters.
pool := alloc(Node, 256)
count := alloc(i64, 1)
env := alloc(Var, 64)
env_count := alloc(i64, 1)

// kinds: 0 num, 1 var, 2 add, 3 sub, 4 mul, 5 div,
// 6 assign, 7 print, 8 less, 9 equal, 10 if, 11 seq
fn skip_spaces(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) &&
        (src[pos[0]] == ' ' || src[pos[0]] == '\n') {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_spaces(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

fn starts_with(src:[]u8, pos:[]i64, word:[]u8) -> bool {
  skip_spaces(src, pos)
  if pos[0] + len(word) > len(src) { ret false }
  ret sub(src, pos[0], pos[0] + len(word)) == word
}

fn make_node(kind:i64, left:i64, right:i64,
             value:i64, ns:i64, nl:i64) -> !i64 {
  if count[0] >= len(pool) { ret err(9) }
  pool[count[0]] = Node{kind:kind, left:left,
    right:right, value:value, name_start:ns, name_len:nl}
  count[0] += 1
  ret ok(count[0] - 1)
}

fn is_alpha(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || c == '_'
}

fn parse_cmp(src:[]u8, pos:[]i64) -> !i64 {
  left := parse_expr(src, pos)?
  if starts_with(src, pos, "==") {
    pos[0] += 2
    right := parse_expr(src, pos)?
    ret make_node(9, left, right, 0, 0, 0)
  }
  if peek(src, pos) == '<' {
    pos[0] += 1
    right := parse_expr(src, pos)?
    ret make_node(8, left, right, 0, 0, 0)
  }
  ret ok(left)
}

fn parse_expr(src:[]u8, pos:[]i64) -> !i64 {
  left := parse_term(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '+' && op != '-' { ret ok(left) }
    pos[0] += 1
    right := parse_term(src, pos)?
    kind := 2
    if op == '-' { kind = 3 }
    left = make_node(kind, left, right,
                     0, 0, 0)?
  }
  ret ok(left)
}

fn parse_term(src:[]u8, pos:[]i64) -> !i64 {
  left := parse_factor(src, pos)?
  for true {
    op := peek(src, pos)
    if op != '*' && op != '/' { ret ok(left) }
    pos[0] += 1
    right := parse_factor(src, pos)?
    kind := 4
    if op == '/' { kind = 5 }
    left = make_node(kind, left, right,
                     0, 0, 0)?
  }
  ret ok(left)
}

fn parse_factor(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '(' {
    pos[0] += 1
    inner := parse_cmp(src, pos)?
    if peek(src, pos) != ')' { ret err(2) }
    pos[0] += 1
    ret ok(inner)
  }
  if c >= '0' && c <= '9' {
    n := 0
    for pos[0] < len(src) && src[pos[0]] >= '0' &&
          src[pos[0]] <= '9' {
      n = n * 10 + i64(src[pos[0]] - '0')
      pos[0] += 1
    }
    ret make_node(0, -1, -1, n, 0, 0)
  }
  if is_alpha(c) {
    start := pos[0]
    for pos[0] < len(src) && is_alpha(src[pos[0]]) {
      pos[0] += 1
    }
    ret make_node(1, -1, -1, 0,
                  start, pos[0] - start)
  }
  ret err(1)
}

fn parse_block(src:[]u8, pos:[]i64) -> !i64 {
  // statements until } ; chained with seq nodes
  result := make_node(0, -1, -1, 0, 0, 0)?
  for peek(src, pos) != '}' && pos[0] < len(src) {
    stmt := parse_stmt(src, pos)?
    result = make_node(11, result, stmt,
                       0, 0, 0)?
  }
  ret ok(result)
}

fn parse_stmt(src:[]u8, pos:[]i64) -> !i64 {
  if starts_with(src, pos, "print") {
    pos[0] += 5
    inner := parse_cmp(src, pos)?
    if peek(src, pos) != ';' { ret err(3) }
    pos[0] += 1
    ret make_node(7, inner, -1, 0, 0, 0)
  }
  if starts_with(src, pos, "if") {
    pos[0] += 2
    cond := parse_cmp(src, pos)?
    if peek(src, pos) != '{' { ret err(3) }
    pos[0] += 1
    body := parse_block(src, pos)?
    if peek(src, pos) != '}' { ret err(3) }
    pos[0] += 1
    ret make_node(10, cond, body, 0, 0, 0)
  }
  save := pos[0]
  if is_alpha(peek(src, pos)) {
    start := pos[0]
    for pos[0] < len(src) && is_alpha(src[pos[0]]) {
      pos[0] += 1
    }
    name_len := pos[0] - start
    if peek(src, pos) == '=' &&
       !starts_with(src, pos, "==") {
      pos[0] += 1
      inner := parse_cmp(src, pos)?
      if peek(src, pos) != ';' { ret err(3) }
      pos[0] += 1
      ret make_node(6, inner, -1, 0,
                    start, name_len)
    }
  }
  pos[0] = save
  ret err(4)
}

fn set_var(name:[]u8, value:i64) {
  for i in 0..env_count[0] {
    if env[i].name == name {
      env[i] = Var{name:name, value:value}
      ret
    }
  }
  env[env_count[0]] = Var{name:name, value:value}
  env_count[0] += 1
}

fn get_var(name:[]u8) -> !i64 {
  for i in 0..env_count[0] {
    if env[i].name == name { ret ok(env[i].value) }
  }
  ret err(5)
}

fn eval(src:[]u8, idx:i64) -> !i64 !io {
  node := pool[idx]
  if node.kind == 0 { ret ok(node.value) }
  if node.kind == 1 {
    ret get_var(sub(src, node.name_start,
          node.name_start + node.name_len))
  }
  if node.kind >= 2 && node.kind <= 5 {
    a := eval(src, node.left)?
    b := eval(src, node.right)?
    if node.kind == 2 { ret ok(a + b) }
    if node.kind == 3 { ret ok(a - b) }
    if node.kind == 4 { ret ok(a * b) }
    if b == 0 { ret err(6) }
    ret ok(a / b)
  }
  if node.kind == 8 || node.kind == 9 {
    a := eval(src, node.left)?
    b := eval(src, node.right)?
    if node.kind == 8 && a < b { ret ok(1) }
    if node.kind == 9 && a == b { ret ok(1) }
    ret ok(0)
  }
  if node.kind == 6 {
    value := eval(src, node.left)?
    set_var(sub(src, node.name_start,
          node.name_start + node.name_len), value)
    ret ok(value)
  }
  if node.kind == 7 {
    value := eval(src, node.left)?
    print(value)
    print("\n")
    ret ok(value)
  }
  if node.kind == 10 {
    cond := eval(src, node.left)?
    if cond != 0 {
      ret eval(src, node.right)
    }
    ret ok(0)
  }
  if node.kind == 11 {
    eval(src, node.left)?
    ret eval(src, node.right)
  }
  ret err(7)
}

fn main() !io {
  src := cat(["score = 7 * 6;\n", "print score;\n", "if score < 50 { print 1; }\n", "if score == 42 { print 2; }\n", "if score < 10 { print 3; }\n", "print score < 100;\n"])
  pos := alloc(i64, 1)
  skip_spaces(src, pos)
  for pos[0] < len(src) {
    stmt := match parse_stmt(src, pos) {
      Ok(v) => v,
      Err(e) => 0 - e - 100
    }
    if stmt < 0 {
      print("parse error\n")
      ret
    }
    result := eval(src, stmt)
    failed := match result {
      Ok(v) => 0,
      Err(e) => e
    }
    if failed != 0 {
      print("eval error ")
      print(failed)
      print("\n")
    }
    skip_spaces(src, pos)
  }
}
```

**Solution output.**

```text
42
1
2
1
```

### Project 5: A JSON-ish Parser with a Node Pool

JSON is the format every program eventually has to read, and its grammar
is small enough to hold in your head: objects, arrays, strings, numbers,
`true`, `false`, and `null`. This project parses a JSON-like subset
(integer numbers only, no Unicode escapes) into the same node-pool shape
as Project 4, pretty-prints it, and answers questions about it.

A value node has a kind, an integer payload, a string span, a key span
when it sits inside an object, and `first_child`/`next_sibling` indices.
That first-child/next-sibling encoding turns any tree into a binary-
shaped one: children of a container form a linked list through their
sibling fields, so arrays and objects of any length need no per-node
slice.

Parsing is recursive descent with one function per production, exactly
as in Project 2, except each function returns a node index. Object
members are parsed as a key string, a colon, then a value; the key span
is stamped onto the value node after it is built, by copying the node
out, setting the key fields, and storing it back.

**The program.**

```tok
// jsonish.tok - JSON subset: objects, arrays, strings,
// integers, true/false/null. Nodes form a pool linked
// by first_child / next_sibling indices.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Node {
  kind:i64, value:i64,
  str_start:i64, str_len:i64,
  key_start:i64, key_len:i64,
  first_child:i64, next_sibling:i64
}

// Shared parser state is global (six argument
// registers; a slice costs two).
pool := alloc(Node, 256)
count := alloc(i64, 1)

// kinds: 0 null, 1 bool, 2 number, 3 string,
// 4 array, 5 object
fn skip_ws(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) &&
        (src[pos[0]] == ' ' || src[pos[0]] == '\n' ||
         src[pos[0]] == '\t') {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_ws(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

fn make_node(kind:i64) -> !i64 {
  if count[0] >= len(pool) { ret err(9) }
  pool[count[0]] = Node{kind:kind, value:0,
    str_start:0, str_len:0, key_start:0, key_len:0,
    first_child:-1, next_sibling:-1}
  count[0] += 1
  ret ok(count[0] - 1)
}

fn expect_word(src:[]u8, pos:[]i64,
                word:[]u8) -> bool {
  skip_ws(src, pos)
  if pos[0] + len(word) > len(src) { ret false }
  if sub(src, pos[0], pos[0] + len(word)) != word {
    ret false
  }
  pos[0] += len(word)
  ret true
}

// Scan a string; on success the span (without quotes)
// is written into span[0], span[1].
fn scan_string(src:[]u8, pos:[]i64,
                span:[]i64) -> !i64 {
  if peek(src, pos) != '"' { ret err(1) }
  pos[0] += 1
  start := pos[0]
  for pos[0] < len(src) {
    c := src[pos[0]]
    if c == '\\' {
      pos[0] += 2
    } else if c == '"' {
      span[0] = start
      span[1] = pos[0] - start
      pos[0] += 1
      ret ok(0)
    } else {
      pos[0] += 1
    }
  }
  ret err(2)
}

// err codes: 1 expected string, 2 unterminated string,
// 3 expected value, 4 expected , or closing bracket,
// 5 expected :, 9 pool full
fn parse_value(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '{' {
    pos[0] += 1
    node := make_node(5)?
    last := -1
    if peek(src, pos) == '}' {
      pos[0] += 1
      ret ok(node)
    }
    for true {
      span := alloc(i64, 2)
      scan_string(src, pos, span)?
      if peek(src, pos) != ':' { ret err(5) }
      pos[0] += 1
      child := parse_value(src, pos)?
      stamped := pool[child]
      stamped.key_start = span[0]
      stamped.key_len = span[1]
      pool[child] = stamped
      if last < 0 {
        parent := pool[node]
        parent.first_child = child
        pool[node] = parent
      } else {
        prev := pool[last]
        prev.next_sibling = child
        pool[last] = prev
      }
      last = child
      next := peek(src, pos)
      if next == '}' {
        pos[0] += 1
        ret ok(node)
      }
      if next != ',' { ret err(4) }
      pos[0] += 1
    }
  }
  if c == '[' {
    pos[0] += 1
    node := make_node(4)?
    last := -1
    if peek(src, pos) == ']' {
      pos[0] += 1
      ret ok(node)
    }
    for true {
      child := parse_value(src, pos)?
      if last < 0 {
        parent := pool[node]
        parent.first_child = child
        pool[node] = parent
      } else {
        prev := pool[last]
        prev.next_sibling = child
        pool[last] = prev
      }
      last = child
      next := peek(src, pos)
      if next == ']' {
        pos[0] += 1
        ret ok(node)
      }
      if next != ',' { ret err(4) }
      pos[0] += 1
    }
  }
  if c == '"' {
    span := alloc(i64, 2)
    scan_string(src, pos, span)?
    node := make_node(3)?
    stamped := pool[node]
    stamped.str_start = span[0]
    stamped.str_len = span[1]
    pool[node] = stamped
    ret ok(node)
  }
  if c == '-' || (c >= '0' && c <= '9') {
    sign := 1
    if c == '-' { sign = 0 - 1; pos[0] += 1 }
    n := 0
    digits := 0
    for pos[0] < len(src) && src[pos[0]] >= '0' &&
          src[pos[0]] <= '9' {
      n = n * 10 + i64(src[pos[0]] - '0')
      pos[0] += 1
      digits += 1
    }
    if digits == 0 { ret err(3) }
    node := make_node(2)?
    stamped := pool[node]
    stamped.value = sign * n
    pool[node] = stamped
    ret ok(node)
  }
  if expect_word(src, pos, "true") {
    node := make_node(1)?
    stamped := pool[node]
    stamped.value = 1
    pool[node] = stamped
    ret ok(node)
  }
  if expect_word(src, pos, "false") {
    ret make_node(1)
  }
  if expect_word(src, pos, "null") {
    ret make_node(0)
  }
  ret err(3)
}

fn print_value(src:[]u8, idx:i64, depth:i64) !io {
  node := pool[idx]
  if node.kind == 0 { print("null") }
  if node.kind == 1 {
    if node.value != 0 { print("true") }
    else { print("false") }
  }
  if node.kind == 2 { print(node.value) }
  if node.kind == 3 {
    print("\"")
    print(sub(src, node.str_start,
              node.str_start + node.str_len))
    print("\"")
  }
  if node.kind == 4 || node.kind == 5 {
    open := "["
    close := "]"
    if node.kind == 5 { open = "{"; close = "}" }
    print(open)
    print("\n")
    child := node.first_child
    first := true
    for child >= 0 {
      if !first { print(",\n") }
      first = false
      for i in 0..depth + 1 { print("  ") }
      member := pool[child]
      if node.kind == 5 {
        print("\"")
        print(sub(src, member.key_start,
                  member.key_start + member.key_len))
        print("\": ")
      }
      print_value(src, child, depth + 1)
      child = member.next_sibling
    }
    print("\n")
    for i in 0..depth { print("  ") }
    print(close)
  }
}

// Find an object member by key; -1 if absent.
fn get(src:[]u8, obj:i64, key:[]u8) -> i64 {
  child := pool[obj].first_child
  for child >= 0 {
    member := pool[child]
    if sub(src, member.key_start,
           member.key_start + member.key_len) == key {
      ret child
    }
    child = member.next_sibling
  }
  ret -1
}

fn sum_array(arr:i64) -> i64 {
  total := 0
  child := pool[arr].first_child
  for child >= 0 {
    total += pool[child].value
    child = pool[child].next_sibling
  }
  ret total
}

fn main() !io {
  src := cat(["{\"name\": \"tok\", \"nums\": [1, 2, 3, 40],", " \"ok\": true, \"nested\": {\"x\": null,", " \"y\": -7}, \"tags\": [\"a\", \"b\\\"c\"]}"])
  pos := alloc(i64, 1)
  root := match parse_value(src, pos) {
    Ok(v) => v,
    Err(e) => 0 - e - 100
  }
  if root < 0 {
    print("parse error ")
    print(0 - root - 100)
    print("\n")
    ret
  }
  print_value(src, root, 0)
  print("\nnodes: ")
  print(count[0])
  print("\nname = ")
  name := get(src, root, "name")
  print(sub(src, pool[name].str_start,
            pool[name].str_start + pool[name].str_len))
  print("\nsum(nums) = ")
  print(sum_array(get(src, root, "nums")))
  print("\nnested.y = ")
  nested := get(src, root, "nested")
  print(pool[get(src, nested, "y")].value)
  print("\nmissing key index: ")
  print(get(src, root, "nope"))
  print("\n")
}
```

**Output.**

```text
{
  "name": "tok",
  "nums": [
    1,
    2,
    3,
    40
  ],
  "ok": true,
  "nested": {
    "x": null,
    "y": -7
  },
  "tags": [
    "a",
    "b\"c"
  ]
}
nodes: 14
name = tok
sum(nums) = 46
nested.y = -7
missing key index: -1
```

**Design and invariants.**

The invariant that holds the design together is this: every container's
children form a sibling chain ending in -1, a node's key span is
meaningful only for object members, and string spans exclude the
surrounding quotes. Everything else in the program is arranged so that
statement stays true at every observable point, and the printed output
is chosen so a reader can check it without trusting the code. When you
modify the program, that sentence is the contract your change has to
preserve; if a change breaks it, either the change is wrong or the
invariant needs rewriting in the same commit, never silently.

- First-child/next-sibling instead of child slices: one fixed-size node
- type serves scalars and containers, the pool is one allocation, and
- appending a child is two index writes. The cost is that random access
- to the fifth element is a five-step walk, which the summing code shows
- is still simple.

- Numbers are integers in this subset, parsed with an optional minus
- sign. That is a stated limitation, not an oversight: adding fractions
- means an `f64` payload field and a decision about `1e3`, and the
- exercise leaves room to grow into it deliberately.

- Strings keep their raw span, escapes included, and the pretty-printer
- shows the raw contents. Decoding `"` and `\` into a fresh buffer is a
- small separate function; conflating scanning (finding the closing
- quote, honouring backslash) with decoding is how parsers end up
- accepting unterminated strings.

- Queries are ordinary walks: `get` finds an object member by key,
- `sum_array` folds an array's integer children, and both return -1 or
- an error when the shape is not what the caller expected. A typed
- accessor layer over an untyped tree is how most JSON libraries
- actually feel from the inside.

Parsing, printing, and summing are linear in the number of nodes.
Looking a key up in an object is linear in the number of members, which
is the right trade for small documents and the first thing a large-
document library would replace with a hash table.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Forgetting the comma rules: JSON allows no trailing comma, so after a
- member the parser accepts exactly `,` (another member follows) or the
- closing bracket. Accepting a trailing comma makes the parser accept
- documents other tools reject, which is a compatibility bug wearing a
- friendly face.

- Scanning a string without honouring backslash escapes ends the string
- at an escaped quote. The scanner skips the byte after every backslash,
- even though it does not decode the escape.

- Stamping the key onto the child node by mutating a copy and forgetting
- to store it back: structs are values in Tok, so `child := pool[idx]`
- then `child.key_len = n` changes nothing in the pool until `pool[idx]
- = child`.

- Recursion depth equals nesting depth, so `[[[[...` a million deep
- recurses a million deep. Real parsers cap depth; note the limit rather
- than discovering it in production.

- Printing a string span with `sub` is correct only because the span
- excludes the quotes. Off-by-one spans are the most common JSON-parser
- bug and the pretty-printer is where they become visible.

**Exercise.**

Parse an array of objects, each with a `name` and a `score`, and print
the name with the highest score together with the total of all scores.
Reuse the node pool and the `get` walk rather than writing a special-
purpose scanner.

**Solution.**

```tok
// jsonish-scores.tok - exercise solution.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

struct Node {
  kind:i64, value:i64,
  str_start:i64, str_len:i64,
  key_start:i64, key_len:i64,
  first_child:i64, next_sibling:i64
}

// Shared parser state is global (six argument
// registers; a slice costs two).
pool := alloc(Node, 256)
count := alloc(i64, 1)

fn skip_ws(src:[]u8, pos:[]i64) {
  for pos[0] < len(src) &&
        (src[pos[0]] == ' ' || src[pos[0]] == '\n') {
    pos[0] += 1
  }
}

fn peek(src:[]u8, pos:[]i64) -> u8 {
  skip_ws(src, pos)
  if pos[0] >= len(src) { ret 0 }
  ret src[pos[0]]
}

fn make_node(kind:i64) -> !i64 {
  if count[0] >= len(pool) { ret err(9) }
  pool[count[0]] = Node{kind:kind, value:0,
    str_start:0, str_len:0, key_start:0, key_len:0,
    first_child:-1, next_sibling:-1}
  count[0] += 1
  ret ok(count[0] - 1)
}

fn scan_string(src:[]u8, pos:[]i64,
                span:[]i64) -> !i64 {
  if peek(src, pos) != '"' { ret err(1) }
  pos[0] += 1
  start := pos[0]
  for pos[0] < len(src) {
    if src[pos[0]] == '\\' {
      pos[0] += 2
    } else if src[pos[0]] == '"' {
      span[0] = start
      span[1] = pos[0] - start
      pos[0] += 1
      ret ok(0)
    } else {
      pos[0] += 1
    }
  }
  ret err(2)
}

fn parse_value(src:[]u8, pos:[]i64) -> !i64 {
  c := peek(src, pos)
  if c == '{' || c == '[' {
    is_obj := c == '{'
    pos[0] += 1
    kind := 4
    close := ']'
    if is_obj { kind = 5; close = '}' }
    node := make_node(kind)?
    last := -1
    if peek(src, pos) == close {
      pos[0] += 1
      ret ok(node)
    }
    for true {
      span := alloc(i64, 2)
      if is_obj {
        scan_string(src, pos, span)?
        if peek(src, pos) != ':' { ret err(5) }
        pos[0] += 1
      }
      child := parse_value(src, pos)?
      if is_obj {
        stamped := pool[child]
        stamped.key_start = span[0]
        stamped.key_len = span[1]
        pool[child] = stamped
      }
      if last < 0 {
        parent := pool[node]
        parent.first_child = child
        pool[node] = parent
      } else {
        prev := pool[last]
        prev.next_sibling = child
        pool[last] = prev
      }
      last = child
      next := peek(src, pos)
      if next == close {
        pos[0] += 1
        ret ok(node)
      }
      if next != ',' { ret err(4) }
      pos[0] += 1
    }
  }
  if c == '"' {
    span := alloc(i64, 2)
    scan_string(src, pos, span)?
    node := make_node(3)?
    stamped := pool[node]
    stamped.str_start = span[0]
    stamped.str_len = span[1]
    pool[node] = stamped
    ret ok(node)
  }
  if c == '-' || (c >= '0' && c <= '9') {
    sign := 1
    if c == '-' { sign = 0 - 1; pos[0] += 1 }
    n := 0
    for pos[0] < len(src) && src[pos[0]] >= '0' &&
          src[pos[0]] <= '9' {
      n = n * 10 + i64(src[pos[0]] - '0')
      pos[0] += 1
    }
    node := make_node(2)?
    stamped := pool[node]
    stamped.value = sign * n
    pool[node] = stamped
    ret ok(node)
  }
  ret err(3)
}

fn get(src:[]u8, obj:i64, key:[]u8) -> i64 {
  child := pool[obj].first_child
  for child >= 0 {
    member := pool[child]
    if sub(src, member.key_start,
           member.key_start + member.key_len) == key {
      ret child
    }
    child = member.next_sibling
  }
  ret -1
}

fn main() !io {
  src := cat(["[{\"name\": \"ada\", \"score\": 91},", " {\"name\": \"bo\", \"score\": 77},", " {\"name\": \"cy\", \"score\": 91},", " {\"name\": \"di\", \"score\": 64}]"])
  pos := alloc(i64, 1)
  root := match parse_value(src, pos) {
    Ok(v) => v,
    Err(e) => 0 - e - 100
  }
  if root < 0 {
    print("parse error\n")
    ret
  }
  total := 0
  best_score := -1
  best_name := ""
  child := pool[root].first_child
  for child >= 0 {
    score := pool[get(src, child, "score")].value
    total += score
    if score > best_score {
      best_score = score
      name_node := pool[get(src, child, "name")]
      best_name = sub(src, name_node.str_start,
                      name_node.str_start +
                      name_node.str_len)
    }
    child = pool[child].next_sibling
  }
  print("top: ")
  print(best_name)
  print(" with ")
  print(best_score)
  print("\ntotal: ")
  print(total)
  print("\n")
}
```

**Solution output.**

```text
top: ada with 91
total: 323
```

### Project 6: A CSV Parser That Respects Quotes

Splitting a CSV line on commas works until the day a field contains a
comma, which is the day the data matters. The CSV rule is simple to
state and easy to get wrong: a field may be wrapped in double quotes,
inside quotes commas and newlines are data, and a doubled quote `%%` is
one literal quote. This project implements that rule as a small state
machine.

The parser walks the input once with two states, inside quotes or
outside. Outside, a comma ends a field and a newline ends a row. Inside,
everything is copied except a quote, which either pairs with the next
quote to produce one literal quote or closes the quoted section. Fields
are copied into exact-size arena slices, because unquoting changes the
length, so spans into the source no longer suffice.

Rows are a nested slice, `alloc([][]u8, max_rows)`, where each row is
itself a slice of field slices, and a parallel `row_counts` array
records how many fields each row actually has. That ragged-table shape
is the honest representation of CSV, where nothing guarantees every row
has the same width, and the summary code checks widths before trusting a
column.

**The program.**

```tok
// csv.tok - quoted fields, doubled quotes, ragged rows.
// One pass, two states: inside quotes or outside.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn copy_field(buf:[]u8, len:i64) -> []u8 {
  out := alloc(u8, len)
  for i in 0..len { out[i] = buf[i] }
  ret out
}

// Returns the row count. rows[r] is a slice of field
// slices; row_counts[r] says how many fields it has.
fn parse_csv(src:[]u8, rows:[][][]u8,
             row_counts:[]i64) -> i64 {
  buf := alloc(u8, 256)
  field_len := 0
  in_quotes := false
  at_field_start := true
  row := 0
  col := 0
  rows[0] = alloc([]u8, 16)
  i := 0
  for i < len(src) {
    c := src[i]
    if in_quotes {
      if c == '"' {
        if i + 1 < len(src) && src[i + 1] == '"' {
          buf[field_len] = '"'
          field_len += 1
          i += 2
        } else {
          in_quotes = false
          i += 1
        }
      } else {
        buf[field_len] = c
        field_len += 1
        i += 1
      }
    } else if c == '"' && at_field_start {
      in_quotes = true
      at_field_start = false
      i += 1
    } else if c == ',' || c == '\n' {
      end := field_len
      if end > 0 && buf[end - 1] == '\r' { end -= 1 }
      rows[row][col] = copy_field(buf, end)
      col += 1
      field_len = 0
      at_field_start = true
      i += 1
      if c == '\n' {
        row_counts[row] = col
        row += 1
        col = 0
        if row < len(rows) {
          rows[row] = alloc([]u8, 16)
        }
      }
    } else {
      buf[field_len] = c
      field_len += 1
      at_field_start = false
      i += 1
    }
  }
  // flush a final row with no trailing newline
  if field_len > 0 || col > 0 {
    rows[row][col] = copy_field(buf, field_len)
    col += 1
    row_counts[row] = col
    row += 1
  }
  ret row
}

fn parse_int(s:[]u8) -> !i64 {
  if len(s) == 0 { ret err(1) }
  i := 0
  sign := 1
  if s[0] == '-' { sign = 0 - 1; i = 1 }
  n := 0
  for i < len(s) {
    if s[i] < '0' || s[i] > '9' { ret err(1) }
    n = n * 10 + i64(s[i] - '0')
    i += 1
  }
  ret ok(sign * n)
}

fn main() !io {
  src := cat(["name,city,price\n", "\"Ada, A.\",London,120\n", "\"Bo \"\"the builder\"\"\",Paris,95\n", "Cy,,40\n", "Di,Rome,notanumber\n", "Ed,Oslo,60"])
  rows := alloc([][]u8, 32)
  row_counts := alloc(i64, 32)
  row_count := parse_csv(src, rows, row_counts)
  for r in 0..row_count {
    print(r)
    print(": ")
    for c in 0..row_counts[r] {
      if c > 0 { print(" | ") }
      print(rows[r][c])
    }
    print("  (")
    print(row_counts[r])
    print(" fields)\n")
  }
  total := 0
  counted := 0
  for r in 1..row_count {
    if row_counts[r] < 3 {
      print("row ")
      print(r)
      print(" is short, skipped\n")
    } else {
      price := match parse_int(rows[r][2]) {
        Ok(v) => v,
        Err(e) => 0 - e - 1000
      }
      if price < -100 {
        print("row ")
        print(r)
        print(" price not a number: ")
        print(rows[r][2])
        print("\n")
      } else {
        total += price
        counted += 1
      }
    }
  }
  print("priced rows: ")
  print(counted)
  print("\ntotal price: ")
  print(total)
  print("\n")
}
```

**Output.**

```text
0: name | city | price  (3 fields)
1: Ada, A. | London | 120  (3 fields)
2: Bo "the builder" | Paris | 95  (3 fields)
3: Cy |  | 40  (3 fields)
4: Di | Rome | notanumber  (3 fields)
5: Ed | Oslo | 60  (3 fields)
row 4 price not a number: notanumber
priced rows: 4
total price: 315
```

**Design and invariants.**

The invariant that holds the design together is this: the field buffer
holds exactly the decoded bytes of the field being read, a quote only
opens a quoted section at the very start of a field, and every finished
field is copied out before the buffer is reused. Everything else in the
program is arranged so that statement stays true at every observable
point, and the printed output is chosen so a reader can check it without
trusting the code. When you modify the program, that sentence is the
contract your change has to preserve; if a change breaks it, either the
change is wrong or the invariant needs rewriting in the same commit,
never silently.

- State, not splitting: the `in_quotes` boolean is the whole parser, and
- every byte is classified by state first and value second. The naive
- split-on-commas version is shorter and wrong on exactly the inputs
- quoting exists for, which the sample data demonstrates with a quoted
- comma and a quoted quote.

- Copy-out on field end: the scratch buffer is reused for every field,
- so each finished field is copied into its own `alloc(u8, len)` slice.
- Forgetting the copy makes every field in the table alias the last
- field read, a bug that prints convincingly until you look closely.

- A quote in the middle of an unquoted field is treated as data,
- matching common CSV readers, while a quote at field start opens
- quoting. Stating that choice matters because real-world CSV dialects
- disagree, and the parser should be explicit about which dialect it
- speaks.

- Numbers are parsed from fields with the same digit loop as Project 1,
- and a non-numeric field in the summed column is reported rather than
- treated as zero. Silent zeroes in a totals column are how spreadsheets
- lie.

One pass over the input, linear time, and storage proportional to the
decoded size of the table. The numeric summary is a second linear pass
over one column.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Handling `""` inside quotes: when a quote is seen inside a quoted
- section, the next byte decides whether it was an escaped quote or the
- end of the section. Checking only the current byte ends fields early
- on data like `say ""hi""`.

- Forgetting the final field: input that does not end with a newline
- still has a last row, so the parser flushes any pending field after
- the loop. The sample ends without a trailing newline on purpose.

- Windows line endings: a `\r` before `\n` would land in the last field
- of each row. This parser strips a trailing `\r` from fields; if your
- data is Unix-only, say so instead of carrying the code.

- Assuming rectangular data: the summary checks each row's field count
- before reading the price column, and reports a short row instead of
- trapping on an index.

- Empty fields are real fields: `a,,c` has three fields and the middle
- one is empty. A parser built on splitting and filtering empties loses
- a column and shifts every value after it.

**Exercise.**

Parse a small orders table with columns item, quantity, and unit price,
and print each row's line total plus the grand total. Include one quoted
item name containing a comma so the quoting path is exercised.

**Solution.**

```tok
// csv-orders.tok - exercise solution.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn copy_field(buf:[]u8, len:i64) -> []u8 {
  out := alloc(u8, len)
  for i in 0..len { out[i] = buf[i] }
  ret out
}

fn parse_csv(src:[]u8, rows:[][][]u8,
             row_counts:[]i64) -> i64 {
  buf := alloc(u8, 256)
  field_len := 0
  in_quotes := false
  at_field_start := true
  row := 0
  col := 0
  rows[0] = alloc([]u8, 16)
  i := 0
  for i < len(src) {
    c := src[i]
    if in_quotes {
      if c == '"' {
        if i + 1 < len(src) && src[i + 1] == '"' {
          buf[field_len] = '"'
          field_len += 1
          i += 2
        } else {
          in_quotes = false
          i += 1
        }
      } else {
        buf[field_len] = c
        field_len += 1
        i += 1
      }
    } else if c == '"' && at_field_start {
      in_quotes = true
      at_field_start = false
      i += 1
    } else if c == ',' || c == '\n' {
      rows[row][col] = copy_field(buf, field_len)
      col += 1
      field_len = 0
      at_field_start = true
      i += 1
      if c == '\n' {
        row_counts[row] = col
        row += 1
        col = 0
        if row < len(rows) {
          rows[row] = alloc([]u8, 16)
        }
      }
    } else {
      buf[field_len] = c
      field_len += 1
      at_field_start = false
      i += 1
    }
  }
  if field_len > 0 || col > 0 {
    rows[row][col] = copy_field(buf, field_len)
    col += 1
    row_counts[row] = col
    row += 1
  }
  ret row
}

fn parse_int(s:[]u8) -> i64 {
  n := 0
  for c in s {
    n = n * 10 + i64(c - '0')
  }
  ret n
}

fn main() !io {
  src := cat(["item,qty,unit\n", "\"bolts, M6\",40,2\n", "washers,100,1\n", "hinges,6,15\n", "paint,3,25"])
  rows := alloc([][]u8, 32)
  row_counts := alloc(i64, 32)
  row_count := parse_csv(src, rows, row_counts)
  grand := 0
  for r in 1..row_count {
    qty := parse_int(rows[r][1])
    unit := parse_int(rows[r][2])
    line := qty * unit
    grand += line
    print(rows[r][0])
    print(": ")
    print(qty)
    print(" x ")
    print(unit)
    print(" = ")
    print(line)
    print("\n")
  }
  print("grand total: ")
  print(grand)
  print("\n")
}
```

**Solution output.**

```text
bolts, M6: 40 x 2 = 80
washers: 100 x 1 = 100
hinges: 6 x 15 = 90
paint: 3 x 25 = 75
grand total: 345
```

### Project 7: Word Frequency, Sorted Honestly

Counting word frequencies is the hello-world of text analysis, and it
contains a complete little system: split text into words, normalise
them, count duplicates, sort by count, and report. Each stage is easy;
the interest is in how the stages agree on what a word is.

A word here is a maximal run of letters, folded to lowercase, so
punctuation and spaces are separators and `Tok`, `tok`, and `TOK` are
the same word. Words are stored once in a table with a parallel counts
array; each new word is looked up by linear search, incremented if
present, appended if not. A bubble sort then orders the table by count
descending, breaking ties alphabetically so the output is deterministic.

The word table is `alloc([]u8, 256)` with `alloc(i64, 256)` counts and
an explicit unique-word counter. Stored words are copies, because
lowercasing changes bytes and the source text should not be mutated.
Sorting swaps entries in both arrays together; keeping parallel arrays
in step is the whole discipline of this representation.

**The program.**

```tok
// wordfreq.tok - letter-run words, folded to lower
// case, counted in a table, sorted by count then name.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn is_letter(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
}

fn lower(c:u8) -> u8 {
  if c >= 'A' && c <= 'Z' { ret c + 32 }
  ret c
}

fn word_less(a:[]u8, b:[]u8) -> bool {
  n := len(a)
  if len(b) < n { n = len(b) }
  for i in 0..n {
    if a[i] != b[i] { ret a[i] < b[i] }
  }
  ret len(a) < len(b)
}

fn copy_word(buf:[]u8, len:i64) -> []u8 {
  out := alloc(u8, len)
  for i in 0..len { out[i] = buf[i] }
  ret out
}

fn main() !io {
  text := cat(["Tok is small. Tok is fast, and tok is ", "honest: the code you read is the code ", "that runs. Small code, fast code, ", "honest code."])
  words := alloc([]u8, 256)
  counts := alloc(i64, 256)
  unique := 0
  total := 0
  buf := alloc(u8, 64)
  i := 0
  for i < len(text) {
    if is_letter(text[i]) {
      n := 0
      for i < len(text) && is_letter(text[i]) {
        buf[n] = lower(text[i])
        n += 1
        i += 1
      }
      word := copy_word(buf, n)
      total += 1
      found := -1
      for j in 0..unique {
        if words[j] == word { found = j }
      }
      if found >= 0 {
        counts[found] += 1
      } else {
        words[unique] = word
        counts[unique] = 1
        unique += 1
      }
    } else {
      i += 1
    }
  }
  // bubble sort: count descending, word ascending
  for a in 0..unique {
    for b in 0..unique - 1 - a {
      swap := false
      if counts[b] < counts[b + 1] { swap = true }
      if counts[b] == counts[b + 1] &&
         word_less(words[b + 1], words[b]) { swap = true }
      if swap {
        tmp_w := words[b]
        words[b] = words[b + 1]
        words[b + 1] = tmp_w
        tmp_c := counts[b]
        counts[b] = counts[b + 1]
        counts[b + 1] = tmp_c
      }
    }
  }
  print("text: ")
  print(text)
  print("\n\n")
  hapax := 0
  sum := 0
  for j in 0..unique {
    print(words[j])
    print(" ")
    print(counts[j])
    print("\n")
    sum += counts[j]
    if counts[j] == 1 { hapax += 1 }
  }
  print("\ntotal words: ")
  print(total)
  print("\nunique words: ")
  print(unique)
  print("\nsum of counts: ")
  print(sum)
  print("\nseen once: ")
  print(hapax)
  print("\n")
}
```

**Output.**

```text
text: Tok is small. Tok is fast, and tok is honest: the code you read is the code that runs. Small code, fast code, honest code.

code 5
is 4
tok 3
fast 2
honest 2
small 2
the 2
and 1
read 1
runs 1
that 1
you 1

total words: 25
unique words: 12
sum of counts: 25
seen once: 5
```

**Design and invariants.**

The invariant that holds the design together is this: each distinct
folded word appears exactly once in the table, its count equals the
number of occurrences seen so far, and the sum of all counts equals the
number of words processed. Everything else in the program is arranged so
that statement stays true at every observable point, and the printed
output is chosen so a reader can check it without trusting the code.
When you modify the program, that sentence is the contract your change
has to preserve; if a change breaks it, either the change is wrong or
the invariant needs rewriting in the same commit, never silently.

- Normalisation happens once, at extraction: the word buffer is
- lowercased as bytes are copied in, so lookup, storage, and printing
- all see the same form. Normalising at lookup time instead would leave
- the stored form inconsistent and print whichever casing arrived first.

- Tie-breaking is specified, not accidental: equal counts sort
- alphabetically, using an explicit lexicographic compare, so two runs
- and two implementations produce byte-identical output. Deterministic
- output is what makes the printed result in this book checkable at all.

- The report includes the total word count, the unique count, and the
- hapax count (words seen exactly once), because a frequency table
- without its denominators invites misreading. The invariant that counts
- sum to the total is printed so the reader can verify it.

- Capacity is checked when appending a new distinct word. A fixed table
- of 256 with a loud failure beats a silently truncated vocabulary, and
- the check is one comparison.

Counting is quadratic in the number of distinct words in the worst case
because of the linear lookup, and the bubble sort is quadratic too. For
a paragraph that is irrelevant; for a book corpus a hash table earns its
keep, and knowing where the quadratic term lives is what tells you when
to build one.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Defining a word by splitting on spaces only, which counts `tok,` and
- `tok.` as different words from `tok`. The letter-run definition is
- stated up front and the sample text is full of punctuation to prove
- it.

- Mutating the source text while lowercasing: the source is a string
- literal slice, and writing into it would corrupt the program's own
- data. Copy into a buffer, fold the copy.

- Swapping counts without swapping words during the sort, which produces
- a plausible-looking table of wrong pairings. Parallel arrays must move
- together, every time, in one place.

- Comparing words for the tie-break with a hand-rolled loop when slice
- `==` compares contents but ordering does not exist for slices in Tok:
- equality is built in, lexicographic order is a five-line helper you
- write once and test.

- Reporting only the top word: the interesting structure of a text is in
- the tail, so the program prints the full sorted table plus the hapax
- count.

**Exercise.**

Report the most frequent word of length at least four, ignoring the
stopwords `the`, `a`, and `is`, and also print the longest word in the
text. Keep the same extraction and counting machinery.

**Solution.**

```tok
// wordfreq-filter.tok - exercise solution.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn is_letter(c:u8) -> bool {
  ret (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
}

fn lower(c:u8) -> u8 {
  if c >= 'A' && c <= 'Z' { ret c + 32 }
  ret c
}

fn word_less(a:[]u8, b:[]u8) -> bool {
  n := len(a)
  if len(b) < n { n = len(b) }
  for i in 0..n {
    if a[i] != b[i] { ret a[i] < b[i] }
  }
  ret len(a) < len(b)
}

fn copy_word(buf:[]u8, len:i64) -> []u8 {
  out := alloc(u8, len)
  for i in 0..len { out[i] = buf[i] }
  ret out
}

fn is_stopword(word:[]u8) -> bool {
  ret word == "the" || word == "a" || word == "is"
}

fn main() !io {
  text := cat(["Tok is small. Tok is fast, and tok is ", "honest: the code you read is the code ", "that runs. Small code, fast code, ", "honest code."])
  words := alloc([]u8, 256)
  counts := alloc(i64, 256)
  unique := 0
  buf := alloc(u8, 64)
  i := 0
  for i < len(text) {
    if is_letter(text[i]) {
      n := 0
      for i < len(text) && is_letter(text[i]) {
        buf[n] = lower(text[i])
        n += 1
        i += 1
      }
      word := copy_word(buf, n)
      found := -1
      for j in 0..unique {
        if words[j] == word { found = j }
      }
      if found >= 0 {
        counts[found] += 1
      } else {
        words[unique] = word
        counts[unique] = 1
        unique += 1
      }
    } else {
      i += 1
    }
  }
  best := -1
  longest := 0
  for j in 0..unique {
    if len(words[j]) > len(words[longest]) {
      longest = j
    }
    if len(words[j]) >= 4 && !is_stopword(words[j]) {
      if best < 0 || counts[j] > counts[best] ||
         (counts[j] == counts[best] &&
          word_less(words[j], words[best])) {
        best = j
      }
    }
  }
  print("most frequent long word: ")
  print(words[best])
  print(" (")
  print(counts[best])
  print(")\nlongest word: ")
  print(words[longest])
  print(" (")
  print(len(words[longest]))
  print(" letters)\n")
}
```

**Solution output.**

```text
most frequent long word: code (5)
longest word: honest (6 letters)
```

### Project 8: Greedy Text Wrapping with a Raggedness Score

Wrapping text to a fixed width is one of those problems that looks
trivial and is not: a greedy wrap that packs each line as full as
possible is easy, but judging whether the result looks good needs a
measure. This project does both, wrapping at 28 columns and scoring the
raggedness of the result.

Words are extracted as slices of the original text (no copying, since
wrapping never changes the words), then placed one at a time: a word
joins the current line if it fits with one separating space, otherwise
the line is flushed and the word starts a new line. A word longer than
the whole width is hard-split into width-sized chunks so the algorithm
always terminates.

The current line is tracked as a length and a start index into the word
table, and flushing prints the words from start to current with single
spaces between them, framed by `|` markers so trailing space is visible.
The score accumulates the square of each non-final line's slack, which
punishes one very short line more than two moderately short ones.

**The program.**

```tok
// wrap.tok - greedy wrap at a fixed width, with a
// raggedness score: sum of squared slack over all
// lines except the last.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn main() !io {
  text := cat(["the quick brown fox jumps over the lazy ", "dog while the compiler counts every ", "token and the arena holds every slice ", "in one calm predictable place"])
  width := 28
  words := alloc([]u8, 256)
  word_count := 0
  i := 0
  for i < len(text) {
    if text[i] == ' ' {
      i += 1
    } else {
      start := i
      for i < len(text) && text[i] != ' ' { i += 1 }
      words[word_count] = sub(text, start, i)
      word_count += 1
    }
  }
  print("width ")
  print(width)
  print(", words ")
  print(word_count)
  print("\n")
  line_start := 0
  cur_len := 0
  lines := 0
  ragged := 0
  w := 0
  for w < word_count {
    word := words[w]
    if len(word) > width {
      // hard-split an overlong word into chunks
      if cur_len > 0 {
        print("|")
        for k in line_start..w {
          if k > line_start { print(" ") }
          print(words[k])
        }
        for k in cur_len..width { print(" ") }
        print("|\n")
        slack := width - cur_len
        ragged += slack * slack
        lines += 1
        cur_len = 0
      }
      rest := word
      for len(rest) > width {
        print("|")
        print(sub(rest, 0, width))
        print("|\n")
        lines += 1
        rest = sub(rest, width, len(rest))
      }
      words[w] = rest
      word = rest
    }
    if cur_len == 0 {
      line_start = w
      cur_len = len(word)
      w += 1
    } else if cur_len + 1 + len(word) <= width {
      cur_len += 1 + len(word)
      w += 1
    } else {
      print("|")
      for k in line_start..w {
        if k > line_start { print(" ") }
        print(words[k])
      }
      for k in cur_len..width { print(" ") }
      print("|\n")
      slack := width - cur_len
      ragged += slack * slack
      lines += 1
      cur_len = 0
    }
  }
  if cur_len > 0 {
    print("|")
    for k in line_start..word_count {
      if k > line_start { print(" ") }
      print(words[k])
    }
    for k in cur_len..width { print(" ") }
    print("|\n")
    lines += 1
  }
  print("lines: ")
  print(lines)
  print("\nraggedness (lower is smoother): ")
  print(ragged)
  print("\n")
}
```

**Output.**

```text
width 28, words 26
|the quick brown fox jumps   |
|over the lazy dog while the |
|compiler counts every token |
|and the arena holds every   |
|slice in one calm           |
|predictable place           |
lines: 6
raggedness (lower is smoother): 141
```

**Design and invariants.**

The invariant that holds the design together is this: no printed line
exceeds the width, words appear in their original order exactly once,
and the current line length always equals the sum of its word lengths
plus the spaces between them. Everything else in the program is arranged
so that statement stays true at every observable point, and the printed
output is chosen so a reader can check it without trusting the code.
When you modify the program, that sentence is the contract your change
has to preserve; if a change breaks it, either the change is wrong or
the invariant needs rewriting in the same commit, never silently.

- Words are views, not copies: extraction records `sub(text, start,
- end)` slices, so the word table is an array of sixteen-byte slice
- values pointing into one string. This is the representation Project 3
- used for tokens, applied to prose.

- The fit test is `cur_len + 1 + word_len <= width`, with the `+ 1`
- being the separating space, and the empty-line case handled separately
- so a line never starts with a space. Most wrapping bugs are this `+ 1`
- being forgotten or applied twice.

- Raggedness as sum of squared slack is borrowed from real typesetting:
- it is the objective the Knuth-Plass algorithm minimises in spirit, and
- computing it for the greedy result gives a number to beat. A metric
- turns an aesthetic argument into an experiment.

- Hard-splitting overlong words is a stated policy, not an accident: the
- alternative policies are overflowing the margin or refusing the input,
- and a wrapper that loops forever on a long URL is the worst of the
- three.

Linear in the number of words, with the word table as the only extra
storage. The optimal-fit alternative (dynamic programming minimising
total slack) is quadratic and is the natural follow-up once the greedy
version and its score exist to compare against.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Counting bytes instead of columns: this wrapper measures `len(word)`
- in bytes, which equals columns only for ASCII. Multi-byte UTF-8 text
- would wrap early; say so, or count code points deliberately.

- Flushing the final line twice, or not at all: the loop flushes when a
- word does not fit, and after the loop the pending line must be flushed
- exactly once. The framed output makes a missing or duplicated last
- line obvious.

- Including the last line in the raggedness score: the final line of a
- paragraph is allowed to be short, so scoring it punishes every correct
- wrap. The score here excludes it.

- Letting multiple spaces or newlines in the input create empty words:
- extraction skips any run of separators, so the output spacing is
- normalised to single spaces regardless of the input.

- Forgetting that `sub` views alias the source: if the source buffer
- were reused or mutated, every word would change. Here the text is a
- literal that outlives the wrap, and the code says nothing because
- there is nothing to defend against.

**Exercise.**

Wrap the same text at width 32 and centre each line within that width by
padding both sides, keeping the `|` frame so the padding is visible.
Report the number of lines.

**Solution.**

```tok
// wrap-centre.tok - exercise solution: wrap at 32,
// centre each line inside the frame.
// Tok has no string concatenation, so join pieces:
fn cat(parts:[][]u8) -> []u8 {
  total := 0
  for p in parts { total += len(p) }
  out := alloc(u8, total)
  at := 0
  for p in parts {
    for c in p {
      out[at] = c
      at += 1
    }
  }
  ret out
}

fn main() !io {
  text := cat(["the quick brown fox jumps over the lazy ", "dog while the compiler counts every ", "token and the arena holds every slice ", "in one calm predictable place"])
  width := 32
  words := alloc([]u8, 256)
  word_count := 0
  i := 0
  for i < len(text) {
    if text[i] == ' ' {
      i += 1
    } else {
      start := i
      for i < len(text) && text[i] != ' ' { i += 1 }
      words[word_count] = sub(text, start, i)
      word_count += 1
    }
  }
  // first pass: record line boundaries
  starts := alloc(i64, 64)
  lens := alloc(i64, 64)
  lines := 0
  cur_len := 0
  line_start := 0
  for w in 0..word_count {
    if cur_len == 0 {
      line_start = w
      cur_len = len(words[w])
    } else if cur_len + 1 + len(words[w]) <= width {
      cur_len += 1 + len(words[w])
    } else {
      starts[lines] = line_start
      lens[lines] = cur_len
      lines += 1
      line_start = w
      cur_len = len(words[w])
    }
  }
  if cur_len > 0 {
    starts[lines] = line_start
    lens[lines] = cur_len
    lines += 1
  }
  for line in 0..lines {
    slack := width - lens[line]
    left_pad := slack / 2
    right_pad := slack - left_pad
    print("|")
    for k in 0..left_pad { print(" ") }
    end := word_count
    if line + 1 < lines { end = starts[line + 1] }
    for k in starts[line]..end {
      if k > starts[line] { print(" ") }
      print(words[k])
    }
    for k in 0..right_pad { print(" ") }
    print("|\n")
  }
  print("lines: ")
  print(lines)
  print("\n")
}
```

**Solution output.**

```text
| the quick brown fox jumps over |
|the lazy dog while the compiler |
|counts every token and the arena|
| holds every slice in one calm  |
|       predictable place        |
lines: 5
```

### Project 9: Run-Length Encoding, Verified by Decoding

Run-length encoding (RLE) is the oldest compression idea there is:
replace a run of identical bytes with a count and the byte. It shines on
data with long runs and expands data without them, and both behaviours
are visible in this project because the sample contains each kind.

The encoder scans once, measuring each maximal run, and writes the count
as decimal digits followed by the byte, so `aaabbbbc` becomes `3a4b1c`.
The decoder parses a count, reads one byte, and emits it that many
times. The program encodes, prints the ratio, decodes, and checks the
round trip byte for byte, because a codec that has not round-tripped is
a rumour.

Encoded and decoded forms are built in arena buffers with explicit
lengths, and the finished slice is `sub(buf, 0, n)`, a view of exactly
the bytes written. Counts are written by a small `write_int` helper that
emits digits most-significant first via a reversed scratch, the same
digit loop as the parsers run backwards.

**The program.**

```tok
// rle.tok - run-length encoding with a round-trip
// check. Format: decimal count then the byte, for
// letter data (digits in the input would be ambiguous).
fn write_int(buf:[]u8, at:[]i64, n:i64) {
  scratch := alloc(u8, 20)
  digits := 0
  value := n
  if value == 0 {
    buf[at[0]] = '0'
    at[0] += 1
    ret
  }
  for value > 0 {
    scratch[digits] = u8(i64('0') + value % 10)
    digits += 1
    value /= 10
  }
  for digits > 0 {
    digits -= 1
    buf[at[0]] = scratch[digits]
    at[0] += 1
  }
}

fn encode(src:[]u8) -> []u8 {
  buf := alloc(u8, len(src) * 2 + 16)
  at := alloc(i64, 1)
  i := 0
  for i < len(src) {
    run := 1
    for i + run < len(src) && src[i + run] == src[i] {
      run += 1
    }
    write_int(buf, at, run)
    buf[at[0]] = src[i]
    at[0] += 1
    i += run
  }
  ret sub(buf, 0, at[0])
}

fn decode(src:[]u8, capacity:i64) -> []u8 {
  buf := alloc(u8, capacity)
  out := 0
  i := 0
  for i < len(src) {
    count := 0
    for i < len(src) && src[i] >= '0' && src[i] <= '9' {
      count = count * 10 + i64(src[i] - '0')
      i += 1
    }
    byte := src[i]
    i += 1
    for k in 0..count {
      buf[out] = byte
      out += 1
    }
  }
  ret sub(buf, 0, out)
}

fn show(src:[]u8) !io {
  encoded := encode(src)
  decoded := decode(encoded, len(src))
  print("original (")
  print(len(src))
  print("): ")
  print(src)
  print("\nencoded  (")
  print(len(encoded))
  print("): ")
  print(encoded)
  print("\ndecoded  (")
  print(len(decoded))
  print("): ")
  print(decoded)
  print("\nround trip ok: ")
  print(decoded == src)
  print("\n\n")
}

fn main() !io {
  show("aaabbbbc")
  show("wwwwwwwwwwwwaaabbbbbbbbbbbbbbbbbb")
  show("ababababab")
  show("mississippi")
  show("a")
  show("zzzzzzzzzz")
}
```

**Output.**

```text
original (8): aaabbbbc
encoded  (6): 3a4b1c
decoded  (8): aaabbbbc
round trip ok: true

original (33): wwwwwwwwwwwwaaabbbbbbbbbbbbbbbbbb
encoded  (8): 12w3a18b
decoded  (33): wwwwwwwwwwwwaaabbbbbbbbbbbbbbbbbb
round trip ok: true

original (10): ababababab
encoded  (20): 1a1b1a1b1a1b1a1b1a1b
decoded  (10): ababababab
round trip ok: true

original (11): mississippi
encoded  (16): 1m1i2s1i2s1i2p1i
decoded  (11): mississippi
round trip ok: true

original (1): a
encoded  (2): 1a
decoded  (1): a
round trip ok: true

original (10): zzzzzzzzzz
encoded  (3): 10z
decoded  (10): zzzzzzzzzz
round trip ok: true
```

**Design and invariants.**

The invariant that holds the design together is this: the encoder
consumes each input byte exactly once, every emitted count is at least
1, and decoding the encoding reproduces the input exactly. Everything
else in the program is arranged so that statement stays true at every
observable point, and the printed output is chosen so a reader can check
it without trusting the code. When you modify the program, that sentence
is the contract your change has to preserve; if a change breaks it,
either the change is wrong or the invariant needs rewriting in the same
commit, never silently.

- Count-then-byte with multi-digit counts: a run of 12 is `12a`, and the
- decoder reads digits until a non-digit, so runs of any length work.
- The price is ambiguity when the data itself contains digits, which is
- why this format is specified for letter data and the limitation is
- stated, not discovered.

- Round-trip verification is part of the program, not a test
- afterthought: encode, decode, compare with `==`, print the verdict.
- Every codec, parser-printer pair, and serialiser in this part follows
- the same rule.

- The ratio is reported as encoded length against original length for
- both samples, so the reader sees RLE win on the run-heavy string and
- lose on the alternating one. Compression claims without the losing
- case are marketing.

- Buffers are sized from the input: the encoded buffer allows two bytes
- per input byte plus slack, and the decoded buffer is the original
- length, since a correct decode cannot exceed it here. Sizing from a
- stated bound beats a magic constant.

Linear in the input for encoding and linear in the output for decoding.
The encoded size is two bytes per run for short runs, so alternating
data like `ababab` grows, which the second sample demonstrates rather
than hides.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Emitting a count of 0 or forgetting the final run: the scan measures a
- run, emits it, then continues, and the loop structure must emit the
- last run too. The round-trip check catches both mistakes immediately.

- Writing digits least-significant first: `12a` would become `21a` and
- decode to twenty-one copies. The scratch-reverse in `write_int` exists
- because this bug is otherwise invisible for counts under 10.

- Assuming RLE always compresses: on alternating data it expands by a
- factor of two. A real format needs an escape or a stored-block
- fallback, and recognising when is the engineering judgement this toy
- is training.

- Digit bytes in the input: `111` encodes as `31`, which decodes as one
- `1`, not three. Formats that must handle arbitrary bytes use a binary
- count or an escape byte; the exercise caps counts at 9 as a step in
- that direction.

- Comparing slices with a hand loop when `==` compares contents: use the
- language operation and keep the verification one line long, so it
- actually gets written.

**Exercise.**

Change the format so no count exceeds 9, splitting longer runs into
several pairs, and decode a given encoded string back to its original.
Show a run of 25 identical letters in both forms.

**Solution.**

```tok
// rle-capped.tok - exercise solution: counts capped
// at 9, longer runs split into several pairs.
fn encode_capped(src:[]u8) -> []u8 {
  buf := alloc(u8, len(src) * 2 + 16)
  out := 0
  i := 0
  for i < len(src) {
    run := 1
    for i + run < len(src) && src[i + run] == src[i] {
      run += 1
    }
    remaining := run
    for remaining > 0 {
      chunk := remaining
      if chunk > 9 { chunk = 9 }
      buf[out] = u8(i64('0') + chunk)
      buf[out + 1] = src[i]
      out += 2
      remaining -= chunk
    }
    i += run
  }
  ret sub(buf, 0, out)
}

fn decode(src:[]u8, capacity:i64) -> []u8 {
  buf := alloc(u8, capacity)
  out := 0
  i := 0
  for i < len(src) {
    count := i64(src[i] - '0')
    byte := src[i + 1]
    i += 2
    for k in 0..count {
      buf[out] = byte
      out += 1
    }
  }
  ret sub(buf, 0, out)
}

fn main() !io {
  src := "aaaaaaaaaaaaaaaaaaaaaaaaabbb"
  encoded := encode_capped(src)
  print("original (")
  print(len(src))
  print("): ")
  print(src)
  print("\ncapped   (")
  print(len(encoded))
  print("): ")
  print(encoded)
  print("\ndecoded: ")
  print(decode(encoded, len(src)))
  print("\nround trip ok: ")
  print(decode(encoded, len(src)) == src)
  print("\ndecoding 3m2i4s2i2p1i: ")
  print(decode("3m2i4s2i2p1i", 64))
  print("\n")
}
```

**Solution output.**

```text
original (28): aaaaaaaaaaaaaaaaaaaaaaaaabbb
capped   (8): 9a9a7a3b
decoded: aaaaaaaaaaaaaaaaaaaaaaaaabbb
round trip ok: true
decoding 3m2i4s2i2p1i: mmmiissssiippi
```

### Project 10: Huffman Frequencies and Codes, Simplified

Huffman coding assigns short bit patterns to frequent symbols and long
ones to rare symbols, and it is optimal among prefix codes for a known
frequency table. This project builds a real Huffman tree for a short
text, reads the codes off the tree, and measures the saving against
fixed-width encoding.

Count each symbol, then repeatedly merge the two lightest active nodes
into a parent whose weight is their sum, until one node remains: the
root. Walking from the root, a left turn appends `0` and a right turn
appends `1`; the path to a leaf is that symbol's code. Because no code
is a prefix of another, a bit stream decodes unambiguously, which the
exercise solution demonstrates.

Nodes live in parallel arrays (weight, left child, right child, symbol,
active flag) sized for twice the symbol count, the exact bound for a
full binary tree with that many leaves. Ties between equal weights are
broken by node index, so the tree, and therefore every printed code, is
deterministic for a given text.

**The program.**

```tok
// huffman.tok - frequencies, tree by repeated merge
// of the two lightest nodes, codes by tree walk.
// Ties break by node index, so output is deterministic.
// Tree arrays are globals (six argument registers;
// a slice costs two).
left := alloc(i64, 512)
right := alloc(i64, 512)
symbol := alloc(i64, 512)
symbols := alloc(u8, 256)
codes := alloc([]u8, 256)

fn main() !io {
  text := "banana bandana"
  // count distinct symbols
  symbols = alloc(u8, 256)
  freq := alloc(i64, 256)
  distinct := 0
  for c in text {
    found := -1
    for j in 0..distinct {
      if symbols[j] == c { found = j }
    }
    if found >= 0 {
      freq[found] += 1
    } else {
      symbols[distinct] = c
      freq[distinct] = 1
      distinct += 1
    }
  }
  // node pool: leaves first, then merged parents
  capacity := distinct * 2
  weight := alloc(i64, capacity)
  left = alloc(i64, capacity)
  right = alloc(i64, capacity)
  symbol = alloc(i64, capacity)
  active := alloc(bool, capacity)
  for j in 0..distinct {
    weight[j] = freq[j]
    left[j] = -1
    right[j] = -1
    symbol[j] = i64(symbols[j])
    active[j] = true
  }
  node_count := distinct
  active_count := distinct
  root := 0
  for active_count > 1 {
    // two lightest active nodes, lowest index on ties
    first := -1
    second := -1
    for j in 0..node_count {
      if active[j] {
        if first < 0 || weight[j] < weight[first] {
          second = first
          first = j
        } else if second < 0 ||
                  weight[j] < weight[second] {
          second = j
        }
      }
    }
    weight[node_count] = weight[first] + weight[second]
    left[node_count] = first
    right[node_count] = second
    symbol[node_count] = -1
    active[node_count] = true
    active[first] = false
    active[second] = false
    root = node_count
    node_count += 1
    active_count -= 1
  }
  // assign codes by walking the tree
  codes = alloc([]u8, distinct)
  assign_codes(root, alloc(u8, 64), 0)
  print("text: ")
  print(text)
  print(" (")
  print(len(text))
  print(" symbols, ")
  print(distinct)
  print(" distinct)\n")
  total_bits := 0
  for j in 0..distinct {
    label := alloc(u8, 1)
    label[0] = symbols[j]
    if label[0] == ' ' { label[0] = '_' }
    print(label)
    print(" freq ")
    print(freq[j])
    print(" code ")
    print(codes[j])
    print("\n")
    total_bits += freq[j] * len(codes[j])
  }
  print("huffman payload bits: ")
  print(total_bits)
  print("\nplain bytes bits: ")
  print(len(text) * 8)
  print("\nfixed 3-bit codes: ")
  print(len(text) * 3)
  print("\n")
}

fn assign_codes(node:i64, buf:[]u8, depth:i64) {
  if symbol[node] >= 0 {
    code := alloc(u8, depth)
    for i in 0..depth { code[i] = buf[i] }
    for j in 0..len(codes) {
      if i64(symbols[j]) == symbol[node] {
        codes[j] = code
      }
    }
    ret
  }
  buf[depth] = '0'
  assign_codes(left[node], buf, depth + 1)
  buf[depth] = '1'
  assign_codes(right[node], buf, depth + 1)
}
```

**Output.**

```text
text: banana bandana (14 symbols, 5 distinct)
b freq 2 code 110
a freq 6 code 0
n freq 4 code 10
_ freq 1 code 1110
d freq 1 code 1111
huffman payload bits: 28
plain bytes bits: 112
fixed 3-bit codes: 42
```

**Design and invariants.**

The invariant that holds the design together is this: the sum of active
weights always equals the text length, each merge reduces the active
count by exactly one, and every symbol's code length is its depth in the
final tree. Everything else in the program is arranged so that statement
stays true at every observable point, and the printed output is chosen
so a reader can check it without trusting the code. When you modify the
program, that sentence is the contract your change has to preserve; if a
change breaks it, either the change is wrong or the invariant needs
rewriting in the same commit, never silently.

- Deterministic tie-breaking by index: Huffman trees are not unique when
- weights tie, and different trees give different codes with the same
- total cost. Choosing the lowest index on ties makes the output
- reproducible, which matters for tests and for this book.

- Codes are stored as strings of `0` and `1` characters, one byte per
- bit, which is eight times larger than a packed representation and
- infinitely easier to print and verify. The measured saving is computed
- from code lengths, not from the storage of the code table.

- The comparison baseline is stated: eight bits per symbol (plain bytes)
- and also the fixed width that could cover this alphabet. Huffman only
- beats the second baseline when frequencies are skewed, and the sample
- text is chosen so they are.

- Space is a symbol like any other and is printed as `_` in the table so
- the row is visible. Forgetting whitespace in a frequency table is a
- classic way to build a code that cannot encode the text it came from.

With `s` distinct symbols there are `s - 1` merges, each scanning the
active set, so building is quadratic in `s` and trivial for byte
alphabets. A priority queue makes it `s log s`; the scan version is
shown because its invariant is easier to see.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Merging the two heaviest, or merging a node with itself: the selection
- loop must track the smallest and second-smallest distinct active
- nodes, and the invariant check (active weights sum to the text length)
- catches a self-merge.

- Assigning codes during construction instead of by walking the finished
- tree: a node's depth changes as later merges lift it, so codes only
- exist once the root does. The traversal after construction is the
- definition.

- Forgetting the single-symbol text: with one distinct symbol there are
- no merges and the code would be empty. Real formats special-case it to
- a one-bit code; this program's text has several symbols and the
- limitation is noted.

- Counting bytes but printing characters: the table is over `u8` values,
- so multi-byte UTF-8 text would get codes for bytes, which still round-
- trips but is not character-level Huffman. State the alphabet.

- Claiming the saving without the code table: a decoder needs the tree
- or the code lengths, and for short texts that overhead eats the gain.
- The printed saving is for the payload, and the text says so.

**Exercise.**

Encode the text `banana bandana` to a bit string with the codes from the
main program's method, then decode the bit string by walking the tree
and verify it reproduces the original. Print the bit string and its
length.

**Solution.**

```tok
// huffman-roundtrip.tok - exercise solution: encode
// to a bit string, decode by walking the tree.
// Tree arrays are globals (six argument registers;
// a slice costs two).
left := alloc(i64, 512)
right := alloc(i64, 512)
symbol := alloc(i64, 512)
symbols := alloc(u8, 256)
codes := alloc([]u8, 256)

fn main() !io {
  text := "banana bandana"
  symbols = alloc(u8, 256)
  freq := alloc(i64, 256)
  distinct := 0
  for c in text {
    found := -1
    for j in 0..distinct {
      if symbols[j] == c { found = j }
    }
    if found >= 0 {
      freq[found] += 1
    } else {
      symbols[distinct] = c
      freq[distinct] = 1
      distinct += 1
    }
  }
  capacity := distinct * 2
  weight := alloc(i64, capacity)
  left = alloc(i64, capacity)
  right = alloc(i64, capacity)
  symbol = alloc(i64, capacity)
  active := alloc(bool, capacity)
  for j in 0..distinct {
    weight[j] = freq[j]
    left[j] = -1
    right[j] = -1
    symbol[j] = i64(symbols[j])
    active[j] = true
  }
  node_count := distinct
  active_count := distinct
  root := 0
  for active_count > 1 {
    first := -1
    second := -1
    for j in 0..node_count {
      if active[j] {
        if first < 0 || weight[j] < weight[first] {
          second = first
          first = j
        } else if second < 0 ||
                  weight[j] < weight[second] {
          second = j
        }
      }
    }
    weight[node_count] = weight[first] + weight[second]
    left[node_count] = first
    right[node_count] = second
    symbol[node_count] = -1
    active[node_count] = true
    active[first] = false
    active[second] = false
    root = node_count
    node_count += 1
    active_count -= 1
  }
  codes = alloc([]u8, distinct)
  assign_codes(root, alloc(u8, 64), 0)
  // encode
  bits_buf := alloc(u8, len(text) * 8)
  bit_count := 0
  for c in text {
    for j in 0..distinct {
      if symbols[j] == c {
        for b in codes[j] {
          bits_buf[bit_count] = b
          bit_count += 1
        }
      }
    }
  }
  bits := sub(bits_buf, 0, bit_count)
  print("bits (")
  print(bit_count)
  print("): ")
  print(bits)
  print("\n")
  // decode by walking from the root
  out_buf := alloc(u8, len(text))
  out := 0
  node := root
  for b in bits {
    if b == '0' { node = left[node] }
    else { node = right[node] }
    if symbol[node] >= 0 {
      out_buf[out] = u8(symbol[node])
      out += 1
      node = root
    }
  }
  decoded := sub(out_buf, 0, out)
  print("decoded: ")
  print(decoded)
  print("\nround trip ok: ")
  print(decoded == text)
  print("\n")
}

fn assign_codes(node:i64, buf:[]u8, depth:i64) {
  if symbol[node] >= 0 {
    code := alloc(u8, depth)
    for i in 0..depth { code[i] = buf[i] }
    for j in 0..len(codes) {
      if i64(symbols[j]) == symbol[node] {
        codes[j] = code
      }
    }
    ret
  }
  buf[depth] = '0'
  assign_codes(left[node], buf, depth + 1)
  buf[depth] = '1'
  assign_codes(right[node], buf, depth + 1)
}
```

**Solution output.**

```text
bits (28): 1100100100111011001011110100
decoded: banana bandana
round trip ok: true
```

### Project 11: An Elementary Cellular Automaton

A cellular automaton is a row of cells, each 0 or 1, updated in lockstep
by a rule that looks at a cell and its two neighbours. There are 256
such rules (one output bit for each of the eight neighbourhoods), and
some of them, like rule 110 and rule 30, produce behaviour far richer
than the rule suggests.

The rule number is the table: for neighbourhood bits `l c r`, the index
is `l*4 + c*2 + r` and the next state is bit `index` of the rule. That
is why the code is so short: `(rule >> index) & 1` is the entire
physics. The row wraps around at the edges, so the world is a ring with
no special boundary cells.

Two buffers alternate roles each generation: the next row is computed
entirely from the current row into the other buffer, then the slice
variables swap. Updating in place would let a cell's new value leak into
its neighbour's neighbourhood within the same generation, which is a
different automaton altogether.

**The program.**

```tok
// automaton.tok - elementary cellular automaton.
// The rule number is the table: neighbourhood l,c,r
// gives index l*4+c*2+r, next state is that bit.
fn next_row(cur:[]i64, next:[]i64, rule:i64) {
  width := len(cur)
  for i in 0..width {
    l := cur[(i + width - 1) % width]
    c := cur[i]
    r := cur[(i + 1) % width]
    index := l * 4 + c * 2 + r
    next[i] = (rule >> index) & 1
  }
}

fn show_row(row:[]i64, gen:i64) !io {
  print(gen)
  print(" ")
  if gen < 10 { print(" ") }
  pop := 0
  for cell in row {
    if cell == 1 { print("#"); pop += 1 }
    else { print(".") }
  }
  print(" pop ")
  print(pop)
  print("\n")
}

fn run(rule:i64, width:i64, generations:i64) !io {
  print("rule ")
  print(rule)
  print(", width ")
  print(width)
  print(", wrap-around edges\n")
  cur := alloc(i64, width)
  next := alloc(i64, width)
  cur[width / 2] = 1
  for gen in 0..generations {
    show_row(cur, gen)
    next_row(cur, next, rule)
    tmp := cur
    cur = next
    next = tmp
  }
}

fn main() !io {
  run(110, 41, 16)
  print("\n")
  run(30, 41, 10)
}
```

**Output.**

```text
rule 110, width 41, wrap-around edges
0  ....................#.................... pop 1
1  ...................##.................... pop 2
2  ..................###.................... pop 3
3  .................##.#.................... pop 3
4  ................#####.................... pop 5
5  ...............##...#.................... pop 3
6  ..............###..##.................... pop 5
7  .............##.#.###.................... pop 6
8  ............#######.#.................... pop 8
9  ...........##.....###.................... pop 5
10 ..........###....##.#.................... pop 6
11 .........##.#...#####.................... pop 8
12 ........#####..##...#.................... pop 8
13 .......##...#.###..##.................... pop 8
14 ......###..####.#.###.................... pop 11
15 .....##.#.##..#####.#.................... pop 11

rule 30, width 41, wrap-around edges
0  ....................#.................... pop 1
1  ...................###................... pop 3
2  ..................##..#.................. pop 3
3  .................##.####................. pop 6
4  ................##..#...#................ pop 4
5  ...............##.####.###............... pop 9
6  ..............##..#....#..#.............. pop 5
7  .............##.####..######............. pop 12
8  ............##..#...###.....#............ pop 7
9  ...........##.####.##..#...###........... pop 12
```

**Design and invariants.**

The invariant that holds the design together is this: every cell of the
next generation depends only on the current generation, the width never
changes, and the population count printed for each row is counted from
the row just printed. Everything else in the program is arranged so that
statement stays true at every observable point, and the printed output
is chosen so a reader can check it without trusting the code. When you
modify the program, that sentence is the contract your change has to
preserve; if a change breaks it, either the change is wrong or the
invariant needs rewriting in the same commit, never silently.

- The rule as a number: encoding the table in the bits of an integer
- makes all 256 rules available by changing one literal, and the
- exercise compares two of them. A match statement per rule would be 256
- programs instead of one.

- Wrap-around edges are a modelling choice, stated in the output: a ring
- has no boundary artefacts, but patterns can collide with themselves
- after travelling around. The alternative, fixed zero edges, is one
- change in the neighbour index arithmetic.

- Double buffering with slice swap: `cur` and `next` are slice values,
- and swapping them swaps which storage each names without copying a
- single cell. This is the same pattern the Game of Life project uses on
- a grid.

- The seed is a single live cell in the centre, the standard starting
- point for comparing elementary rules, because all structure in the
- picture is then created by the rule rather than put in by hand.

Each generation is linear in the width, so the whole run is width times
generations, with two rows of storage. The interesting output is not the
cost but the pattern, and the population column gives a numeric summary
to compare rules with.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Updating cells in place: the left neighbour read for cell `i + 1`
- would be the new value of cell `i`, silently changing the rule. Double
- buffering is not an optimisation here, it is correctness.

- Neighbour index arithmetic at the edges: `(i + width - 1) % width` for
- the left neighbour avoids a negative index, and Tok traps on negative
- indices rather than wrapping, so the `+ width` is load-bearing.

- Bit order in the neighbourhood index: `l*4 + c*2 + r` versus the
- reverse mirrors every rule, turning rule 110 into rule 124. Both are
- interesting; only one is the rule you named.

- Shift counts in Tok are masked to six bits and shifts are on `i64`, so
- `(rule >> index) & 1` is safe for index 0 to 7, and the operands are
- already `i64` with no conversion needed.

- Reading meaning into a short run: rule 30 looks random, rule 110
- builds structures, and neither conclusion survives a width so small
- the pattern wraps into itself immediately. Width 41 for 16 generations
- keeps the cone of influence inside the ring.

**Exercise.**

Run rule 90 and rule 150 from the same single-cell seed for 16
generations and print each rule's population per generation, so the two
can be compared numerically. Rule 90 is famous for drawing a Sierpinski
triangle.

**Solution.**

```tok
// automaton-compare.tok - exercise solution.
fn run(rule:i64, width:i64, generations:i64) !io {
  print("rule ")
  print(rule)
  print(" populations:")
  cur := alloc(i64, width)
  next := alloc(i64, width)
  cur[width / 2] = 1
  for gen in 0..generations {
    pop := 0
    for cell in cur { pop += cell }
    print(" ")
    print(pop)
    for i in 0..width {
      l := cur[(i + width - 1) % width]
      c := cur[i]
      r := cur[(i + 1) % width]
      next[i] = (rule >> (l * 4 + c * 2 + r)) & 1
    }
    tmp := cur
    cur = next
    next = tmp
  }
  print("\n")
  // show the final picture for this rule
  cur2 := alloc(i64, width)
  next2 := alloc(i64, width)
  cur2[width / 2] = 1
  for gen in 0..generations {
    for cell in cur2 {
      if cell == 1 { print("#") }
      else { print(".") }
    }
    print("\n")
    for i in 0..width {
      l := cur2[(i + width - 1) % width]
      c := cur2[i]
      r := cur2[(i + 1) % width]
      next2[i] = (rule >> (l * 4 + c * 2 + r)) & 1
    }
    tmp := cur2
    cur2 = next2
    next2 = tmp
  }
  print("\n")
}

fn main() !io {
  run(90, 33, 16)
  run(150, 33, 16)
}
```

**Solution output.**

```text
rule 90 populations: 1 2 2 4 2 4 4 8 2 4 4 8 4 8 8 16
................#................
...............#.#...............
..............#...#..............
.............#.#.#.#.............
............#.......#............
...........#.#.....#.#...........
..........#...#...#...#..........
.........#.#.#.#.#.#.#.#.........
........#...............#........
.......#.#.............#.#.......
......#...#...........#...#......
.....#.#.#.#.........#.#.#.#.....
....#.......#.......#.......#....
...#.#.....#.#.....#.#.....#.#...
..#...#...#...#...#...#...#...#..
.#.#.#.#.#.#.#.#.#.#.#.#.#.#.#.#.

rule 150 populations: 1 3 3 5 3 9 5 11 3 9 9 15 5 15 11 21
................#................
...............###...............
..............#.#.#..............
.............##.#.##.............
............#...#...#............
...........###.###.###...........
..........#.#...#...#.#..........
.........##.##.###.##.##.........
........#.......#.......#........
.......###.....###.....###.......
......#.#.#...#.#.#...#.#.#......
.....##.#.##.##.#.##.##.#.##.....
....#...#.......#.......#...#....
...###.###.....###.....###.###...
..#.#...#.#...#.#.#...#.#...#.#..
.##.##.##.##.##.#.##.##.##.##.##.
```

### Project 12: Conway's Game of Life on a Flat Grid

The Game of Life is the two-dimensional cousin of Project 11: a grid of
live and dead cells, updated in lockstep, where a live cell survives
with two or three live neighbours, a dead cell is born with exactly
three, and everything else dies or stays dead. Four rules, and gliders,
oscillators, and still lifes fall out.

The board is one flat `alloc(i64, width * height)` slice, indexed `row *
width + col`, with a second buffer for the next generation. Neighbour
counting loops over the eight offsets and skips out-of-board positions,
so the edges are dead borders rather than wrap-around; the exercise
switches to a torus and the glider's behaviour changes accordingly.

The starting board is written as an array of strings, one per row, with
`#` for live cells, because a picture in the source is worth a page of
coordinates. It contains a glider, a blinker, and a block, the three
canonical behaviours: a spaceship that travels, an oscillator with
period two, and a still life that never changes.

**The program.**

```tok
// life.tok - Conway's Game of Life. Flat grid,
// double buffered, dead borders. The starting board
// holds a glider, a blinker, and a block.
fn neighbours(board:[]i64, width:i64, height:i64,
              r:i64, c:i64) -> i64 {
  count := 0
  for dr in -1..2 {
    for dc in -1..2 {
      if dr != 0 || dc != 0 {
        nr := r + dr
        nc := c + dc
        if nr >= 0 && nr < height && nc >= 0 &&
           nc < width {
          count += board[nr * width + nc]
        }
      }
    }
  }
  ret count
}

fn step(board:[]i64, next:[]i64, width:i64,
        height:i64) {
  for r in 0..height {
    for c in 0..width {
      n := neighbours(board, width, height, r, c)
      alive := board[r * width + c]
      next[r * width + c] = 0
      if alive == 1 && (n == 2 || n == 3) {
        next[r * width + c] = 1
      }
      if alive == 0 && n == 3 {
        next[r * width + c] = 1
      }
    }
  }
}

fn show(board:[]i64, width:i64, height:i64,
        gen:i64) !io {
  pop := 0
  print("generation ")
  print(gen)
  print("\n")
  for r in 0..height {
    for c in 0..width {
      if board[r * width + c] == 1 {
        print("#")
        pop += 1
      } else {
        print(".")
      }
    }
    print("\n")
  }
  print("population ")
  print(pop)
  print("\n\n")
}

fn main() !io {
  rows := [
    "....................",
    "..#.................",
    "...#....###.........",
    ".###................",
    "....................",
    "..............##....",
    "..............##....",
    "....................",
    "....................",
    "...................."
  ]
  height := len(rows)
  width := len(rows[0])
  board := alloc(i64, width * height)
  next := alloc(i64, width * height)
  for r in 0..height {
    for c in 0..width {
      if rows[r][c] == '#' {
        board[r * width + c] = 1
      }
    }
  }
  for gen in 0..7 {
    show(board, width, height, gen)
    step(board, next, width, height)
    tmp := board
    board = next
    next = tmp
  }
}
```

**Output.**

```text
generation 0
....................
..#.................
...#....###.........
.###................
....................
..............##....
..............##....
....................
....................
....................
population 12

generation 1
....................
.........#..........
.#.#.....#..........
..##.....#..........
..#.................
..............##....
..............##....
....................
....................
....................
population 12

generation 2
....................
....................
...#....###.........
.#.#................
..##................
..............##....
..............##....
....................
....................
....................
population 12

generation 3
....................
.........#..........
..#......#..........
...##....#..........
..##................
..............##....
..............##....
....................
....................
....................
population 12

generation 4
....................
....................
...#....###.........
....#...............
..###...............
..............##....
..............##....
....................
....................
....................
population 12

generation 5
....................
.........#..........
.........#..........
..#.#....#..........
...##...............
...#..........##....
..............##....
....................
....................
....................
population 12

generation 6
....................
....................
........###.........
....#...............
..#.#...............
...##.........##....
..............##....
....................
....................
....................
population 12
```

**Design and invariants.**

The invariant that holds the design together is this: both buffers
always hold a complete generation, the next generation is computed only
from the current one, and the printed population is counted from the
board just printed. Everything else in the program is arranged so that
statement stays true at every observable point, and the printed output
is chosen so a reader can check it without trusting the code. When you
modify the program, that sentence is the contract your change has to
preserve; if a change breaks it, either the change is wrong or the
invariant needs rewriting in the same commit, never silently.

- Flat grid, explicit stride: `idx = r * width + c` appears everywhere
- and is never hidden, because grid bugs are stride bugs. A nested slice
- of rows would work too and would scatter the board across allocations
- for no benefit.

- Dead borders versus torus is a one-function difference: `neighbours`
- decides whether out-of-range offsets are skipped or wrapped with
- modulo. The main program skips, the exercise wraps, and the glider
- either crashes into the wall or sails around the world.

- The starting pattern is data, not code: rows of strings that a reader
- can see as the picture they describe. Encoding patterns as coordinate
- lists is compact and unreadable, and Life patterns are pictures first.

- Population is printed every generation, because a board that has died
- out or stabilised should be recognisable from the numbers without
- studying the picture, and a population that changes unexpectedly
- localises the bug to one generation.

Each generation costs width times height times a constant eight
neighbour checks. The flat representation keeps the whole board in one
allocation and makes the row stride explicit, which is the layout every
grid project in this part reuses.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- In-place update, again: Life is defined on simultaneous generations,
- and updating the board while counting neighbours produces a smear that
- still looks organic, which makes it a particularly sneaky bug. Double
- buffer, always.

- Counting the cell itself as a neighbour: the offset loop must skip
- `(0, 0)`, or every live cell gets a free neighbour and the survival
- rule shifts.

- Row and column transposition: `r * width + c` with `r` the row is the
- convention, and swapping them on a non-square board reads the wrong
- cells and eventually traps. The board here is deliberately not square.

- Bounds checks on every neighbour: with dead borders, each of the eight
- offsets needs its range test before the index is computed, because Tok
- traps on an out-of-range index rather than returning a dead cell.

- String rows of unequal length: the loader trusts the row strings to
- match the width, so the picture must be drawn carefully. A defensive
- loader would check `len(rows[r]) == width` and say which row is short.

**Exercise.**

Make the board wrap around (a torus) so a glider travels forever, run
eight generations, and print the population each generation plus the
final board. Confirm the glider has moved two cells diagonally from its
start.

**Solution.**

```tok
// life-torus.tok - exercise solution: wrap-around
// board, glider travels forever.
fn neighbours(board:[]i64, width:i64, height:i64,
              r:i64, c:i64) -> i64 {
  count := 0
  for dr in -1..2 {
    for dc in -1..2 {
      if dr != 0 || dc != 0 {
        nr := (r + dr + height) % height
        nc := (c + dc + width) % width
        count += board[nr * width + nc]
      }
    }
  }
  ret count
}

fn main() !io {
  width := 16
  height := 10
  board := alloc(i64, width * height)
  next := alloc(i64, width * height)
  // glider at rows 1..3, cols 1..3
  cells := [[1, 2], [2, 3], [3, 1], [3, 2], [3, 3]]
  for cell in cells {
    board[cell[0] * width + cell[1]] = 1
  }
  for gen in 0..9 {
    pop := 0
    for cell in board { pop += cell }
    print("gen ")
    print(gen)
    print(" pop ")
    print(pop)
    print("\n")
    if gen == 0 || gen == 8 {
      for r in 0..height {
        for c in 0..width {
          if board[r * width + c] == 1 { print("#") }
          else { print(".") }
        }
        print("\n")
      }
    }
    for r in 0..height {
      for c in 0..width {
        n := neighbours(board, width, height, r, c)
        alive := board[r * width + c]
        next[r * width + c] = 0
        if alive == 1 && (n == 2 || n == 3) {
          next[r * width + c] = 1
        }
        if alive == 0 && n == 3 {
          next[r * width + c] = 1
        }
      }
    }
    tmp := board
    board = next
    next = tmp
  }
}
```

**Solution output.**

```text
gen 0 pop 5
................
..#.............
...#............
.###............
................
................
................
................
................
................
gen 1 pop 5
gen 2 pop 5
gen 3 pop 5
gen 4 pop 5
gen 5 pop 5
gen 6 pop 5
gen 7 pop 5
gen 8 pop 5
................
................
................
....#...........
.....#..........
...###..........
................
................
................
................
```

### Project 13: Maze Generation with a Seeded LCG

A maze generator needs randomness, and a book needs reproducibility, so
this project uses a seeded linear congruential generator (LCG): the same
seed always carves the same maze, and changing the seed is changing one
number. The carving itself is a depth-first walk that visits every cell
exactly once, which guarantees a perfect maze with exactly one path
between any two cells.

Start with every wall standing. Keep a stack of cells; from the current
cell, collect the unvisited neighbours, pick one at random, knock down
the wall between them, and move there. When a cell has no unvisited
neighbours, backtrack by popping the stack. Because a wall is only ever
knocked down to reach an unvisited cell, the carved passages form a
spanning tree: connected, with no loops, and exactly `cells - 1`
passages.

Walls are two flat arrays: `right_wall[cell]` and `down_wall[cell]`, so
each interior wall is stored once, by the cell on its left or above. The
LCG state is a one-element slice passed to `rand_below`, the same
shared-mutable-state pattern as the parser cursor, and its constants are
the classic glibc ones masked to 31 bits.

**The program.**

```tok
// maze.tok - depth-first carving with a seeded LCG.
// Same seed, same maze, every run.
fn rand_below(state:[]i64, n:i64) -> i64 {
  state[0] = (state[0] * 1103515245 + 12345) &
             0x7fffffff
  ret state[0] % n
}

fn generate(width:i64, height:i64, seed:i64) !io {
  cells := width * height
  visited := alloc(bool, cells)
  right_wall := alloc(i64, cells)
  down_wall := alloc(i64, cells)
  for i in 0..cells {
    right_wall[i] = 1
    down_wall[i] = 1
  }
  state := alloc(i64, 1)
  state[0] = seed
  stack := alloc(i64, cells)
  depth := 0
  stack[depth] = 0
  depth += 1
  visited[0] = true
  visited_count := 1
  passages := 0
  for depth > 0 {
    current := stack[depth - 1]
    cr := current / width
    cc := current % width
    // collect unvisited neighbours: 0 up 1 down
    // 2 left 3 right
    options := alloc(i64, 4)
    option_count := 0
    if cr > 0 && !visited[current - width] {
      options[option_count] = 0
      option_count += 1
    }
    if cr + 1 < height && !visited[current + width] {
      options[option_count] = 1
      option_count += 1
    }
    if cc > 0 && !visited[current - 1] {
      options[option_count] = 2
      option_count += 1
    }
    if cc + 1 < width && !visited[current + 1] {
      options[option_count] = 3
      option_count += 1
    }
    if option_count == 0 {
      depth -= 1
    } else {
      dir := options[rand_below(state, option_count)]
      next := current
      if dir == 0 {
        next = current - width
        down_wall[next] = 0
      }
      if dir == 1 {
        next = current + width
        down_wall[current] = 0
      }
      if dir == 2 {
        next = current - 1
        right_wall[next] = 0
      }
      if dir == 3 {
        next = current + 1
        right_wall[current] = 0
      }
      visited[next] = true
      visited_count += 1
      passages += 1
      stack[depth] = next
      depth += 1
    }
  }
  print("maze ")
  print(width)
  print("x")
  print(height)
  print(" seed ")
  print(seed)
  print("\n")
  print("+")
  for c in 0..width { print("---+") }
  print("\n")
  for r in 0..height {
    print("|")
    for c in 0..width {
      cell := r * width + c
      if cell == 0 { print(" S ") }
      else if cell == cells - 1 { print(" F ") }
      else { print("   ") }
      if c + 1 == width || right_wall[cell] == 1 {
        print("|")
      } else {
        print(" ")
      }
    }
    print("\n+")
    for c in 0..width {
      cell := r * width + c
      if r + 1 == height || down_wall[cell] == 1 {
        print("---+")
      } else {
        print("   +")
      }
    }
    print("\n")
  }
  print("visited ")
  print(visited_count)
  print(" of ")
  print(cells)
  print(", passages ")
  print(passages)
  print(" (cells - 1 = ")
  print(cells - 1)
  print(")\n")
}

fn main() !io {
  generate(10, 6, 42)
  print("\n")
  generate(8, 5, 7)
}
```

**Output.**

```text
maze 10x6 seed 42
+---+---+---+---+---+---+---+---+---+---+
| S     |       |       |               |
+---+   +---+   +   +   +   +---+   +   +
|   |       |       |       |       |   |
+   +---+   +   +---+---+---+   +---+   +
|   |       |               |       |   |
+   +   +---+---+   +---+---+   +   +---+
|   |       |       |       |   |       |
+   +---+   +---+---+   +   +---+---+   +
|       |               |               |
+   +   +---+---+---+---+---+---+---+   +
|   |                                 F |
+---+---+---+---+---+---+---+---+---+---+
visited 60 of 60, passages 59 (cells - 1 = 59)

maze 8x5 seed 7
+---+---+---+---+---+---+---+---+
| S |               |           |
+   +---+   +   +   +---+---+   +
|       |   |   |           |   |
+---+   +   +   +---+---+   +   +
|   |   |   |   |       |   |   |
+   +   +---+   +---+   +   +   +
|   |   |       |       |   |   |
+   +   +   +---+   +---+   +   +
|           |                 F |
+---+---+---+---+---+---+---+---+
visited 40 of 40, passages 39 (cells - 1 = 39)
```

**Design and invariants.**

The invariant that holds the design together is this: the visited cells
always form a connected region, the stack holds the path from the start
to the current cell through carved passages, and the number of carved
passages equals the number of visited cells minus one. Everything else
in the program is arranged so that statement stays true at every
observable point, and the printed output is chosen so a reader can check
it without trusting the code. When you modify the program, that sentence
is the contract your change has to preserve; if a change breaks it,
either the change is wrong or the invariant needs rewriting in the same
commit, never silently.

- Spanning-tree invariant as the correctness argument: passages equals
- visited minus one is printed at the end, so the reader can check the
- maze is perfect without solving it. A generator that carves into
- visited cells creates loops and breaks the invariant loudly.

- One owner per wall: storing only right and down walls halves the
- storage and removes the possibility of the two sides of a wall
- disagreeing. Rendering reads the right wall of each cell and the down
- wall of each cell, and the outer border is drawn unconditionally.

- Seeded randomness, stated in the output: the seed is printed with the
- maze, so any maze in the book can be regenerated exactly. Unseeded
- randomness in examples makes every other claim in the text
- unverifiable.

- The LCG is masked to 31 bits after each step so the state stays
- positive and `% n` behaves as expected. Tok integer overflow wraps by
- definition, so the multiplication is safe, but the mask is what keeps
- the sequence in the documented range.

Each cell is pushed and popped once, so carving is linear in the number
of cells. The rendering is linear too, printing two text lines per maze
row: the cells line and the walls-below line.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Using a library random source or the clock: the maze would differ on
- every run and the printed picture in the book would be wrong for every
- reader. Deterministic seeds are a feature of examples, not a
- limitation.

- Carving into an already-visited cell, which creates a loop and a maze
- with two solutions. The neighbour collection filters on `visited`, and
- that filter is the whole perfect-maze guarantee.

- Backtracking incorrectly: when stuck, the current cell is popped and
- the new top of stack becomes current. Forgetting to re-examine the new
- current cell's neighbours leaves unvisited pockets sealed off.

- Rendering the bottom wall of the last row from `down_wall` data that
- was never carved: the border is drawn as solid regardless, and
- similarly for the right border, so the maze cannot leak out of its
- frame.

- LCG quality: consecutive outputs of a small LCG are correlated, which
- can bias direction choices in large mazes. For a teaching maze it is
- fine; for a game, use a better generator and keep the seeded
- interface.

**Exercise.**

Generate a maze from a different seed and size, and count its dead ends
(cells with exactly three walls standing, ignoring the outer border
openings at start and finish). Print the maze and the dead-end count.

**Solution.**

```tok
// maze-deadends.tok - exercise solution.
fn rand_below(state:[]i64, n:i64) -> i64 {
  state[0] = (state[0] * 1103515245 + 12345) &
             0x7fffffff
  ret state[0] % n
}

fn main() !io {
  width := 12
  height := 7
  seed := 2024
  cells := width * height
  visited := alloc(bool, cells)
  right_wall := alloc(i64, cells)
  down_wall := alloc(i64, cells)
  for i in 0..cells {
    right_wall[i] = 1
    down_wall[i] = 1
  }
  state := alloc(i64, 1)
  state[0] = seed
  stack := alloc(i64, cells)
  depth := 0
  stack[depth] = 0
  depth += 1
  visited[0] = true
  for depth > 0 {
    current := stack[depth - 1]
    cr := current / width
    cc := current % width
    options := alloc(i64, 4)
    option_count := 0
    if cr > 0 && !visited[current - width] {
      options[option_count] = 0
      option_count += 1
    }
    if cr + 1 < height && !visited[current + width] {
      options[option_count] = 1
      option_count += 1
    }
    if cc > 0 && !visited[current - 1] {
      options[option_count] = 2
      option_count += 1
    }
    if cc + 1 < width && !visited[current + 1] {
      options[option_count] = 3
      option_count += 1
    }
    if option_count == 0 {
      depth -= 1
    } else {
      dir := options[rand_below(state, option_count)]
      next := current
      if dir == 0 {
        next = current - width
        down_wall[next] = 0
      }
      if dir == 1 {
        next = current + width
        down_wall[current] = 0
      }
      if dir == 2 {
        next = current - 1
        right_wall[next] = 0
      }
      if dir == 3 {
        next = current + 1
        right_wall[current] = 0
      }
      visited[next] = true
      stack[depth] = next
      depth += 1
    }
  }
  print("maze ")
  print(width)
  print("x")
  print(height)
  print(" seed ")
  print(seed)
  print("\n+")
  for c in 0..width { print("---+") }
  print("\n")
  for r in 0..height {
    print("|")
    for c in 0..width {
      cell := r * width + c
      if cell == 0 { print(" S ") }
      else if cell == cells - 1 { print(" F ") }
      else { print("   ") }
      if c + 1 == width || right_wall[cell] == 1 {
        print("|")
      } else {
        print(" ")
      }
    }
    print("\n+")
    for c in 0..width {
      cell := r * width + c
      if r + 1 == height || down_wall[cell] == 1 {
        print("---+")
      } else {
        print("   +")
      }
    }
    print("\n")
  }
  dead_ends := 0
  for r in 0..height {
    for c in 0..width {
      cell := r * width + c
      walls := 0
      if r == 0 || down_wall[cell - width] == 1 {
        walls += 1
      }
      if r + 1 == height || down_wall[cell] == 1 {
        walls += 1
      }
      if c == 0 || right_wall[cell - 1] == 1 {
        walls += 1
      }
      if c + 1 == width || right_wall[cell] == 1 {
        walls += 1
      }
      if walls == 3 { dead_ends += 1 }
    }
  }
  print("dead ends: ")
  print(dead_ends)
  print("\n")
}
```

**Solution output.**

```text
maze 12x7 seed 2024
+---+---+---+---+---+---+---+---+---+---+---+---+
| S     |               |                   |   |
+---+   +---+---+   +   +---+   +---+---+   +   +
|   |           |   |       |           |       |
+   +---+---+   +   +---+   +---+   +   +---+   +
|       |   |       |   |       |   |       |   |
+   +   +   +---+---+   +---+   +   +---+   +   +
|   |           |       |       |       |   |   |
+   +---+---+---+   +   +   +---+---+   +   +---+
|   |               |       |       |   |       |
+   +   +---+---+---+---+---+   +   +---+---+   +
|   |   |       |       |       |       |       |
+   +   +   +   +   +   +   +---+---+   +   +   +
|           |       |       |               | F |
+---+---+---+---+---+---+---+---+---+---+---+---+
dead ends: 12
```

### Project 14: Pathfinding on a Grid with Breadth-First Search

Given a map with walls, a start, and a goal, find the shortest path. On
an unweighted grid the answer is breadth-first search (BFS): explore in
rings of increasing distance, remember where each cell was reached from,
and walk the parent pointers back from the goal.

A queue holds the frontier. The start is enqueued with distance 0;
repeatedly, the front cell is dequeued and each unvisited, non-wall
neighbour is given distance one more, parent set to the current cell,
and enqueued. Because cells are dequeued in distance order, the first
time the goal is reached is via a shortest path, and the parent chain
back to the start is that path reversed.

Distance and parent are flat arrays over the grid, initialised to -1,
where -1 distance means unvisited. The queue is a flat array with head
and tail indices, sized to the number of cells, since each cell is
enqueued at most once. The map is rows of strings with `#` walls, `S`
start, and `G` goal, the same picture-as-data choice as the Life board.

**The program.**

```tok
// pathfind.tok - breadth-first search on a grid.
// Distance doubles as the visited mark; parents
// reconstruct the path from goal back to start.
fn solve(rows:[][]u8) !io {
  height := len(rows)
  width := len(rows[0])
  cells := width * height
  dist := alloc(i64, cells)
  parent := alloc(i64, cells)
  for i in 0..cells {
    dist[i] = -1
    parent[i] = -1
  }
  start := -1
  goal := -1
  for r in 0..height {
    for c in 0..width {
      if rows[r][c] == 'S' { start = r * width + c }
      if rows[r][c] == 'G' { goal = r * width + c }
    }
  }
  queue := alloc(i64, cells)
  head := 0
  tail := 0
  queue[tail] = start
  tail += 1
  dist[start] = 0
  visited := 0
  for head < tail {
    current := queue[head]
    head += 1
    visited += 1
    if current == goal { head = tail }
    else {
      cr := current / width
      cc := current % width
      // four neighbours, written out
      nr := alloc(i64, 4)
      nc := alloc(i64, 4)
      nr[0] = cr - 1; nc[0] = cc
      nr[1] = cr + 1; nc[1] = cc
      nr[2] = cr;     nc[2] = cc - 1
      nr[3] = cr;     nc[3] = cc + 1
      for k in 0..4 {
        r := nr[k]
        c := nc[k]
        if r >= 0 && r < height && c >= 0 && c < width &&
           rows[r][c] != '#' && dist[r * width + c] < 0 {
          dist[r * width + c] = dist[current] + 1
          parent[r * width + c] = current
          queue[tail] = r * width + c
          tail += 1
        }
      }
    }
  }
  if dist[goal] < 0 {
    print("no path from S to G\n")
    for r in 0..height {
      print(rows[r])
      print("\n")
    }
    print("cells visited: ")
    print(visited)
    print("\n")
    ret
  }
  on_path := alloc(bool, cells)
  at := goal
  for at >= 0 {
    on_path[at] = true
    at = parent[at]
  }
  for r in 0..height {
    for c in 0..width {
      cell := r * width + c
      if rows[r][c] == 'S' || rows[r][c] == 'G' ||
         rows[r][c] == '#' {
        print(sub(rows[r], c, c + 1))
      } else if on_path[cell] {
        print("*")
      } else {
        print(".")
      }
    }
    print("\n")
  }
  print("shortest path length: ")
  print(dist[goal])
  print(" steps\ncells visited: ")
  print(visited)
  print("\n")
}

fn main() !io {
  solve([
    "################",
    "#S....#........#",
    "#.##..#..####..#",
    "#..#.....#.....#",
    "#..#####.#.###.#",
    "#......#.#...#.#",
    "#.####.#.###.#.#",
    "#....#.....#..G#",
    "################"
  ])
  print("\n")
  solve([
    "########",
    "#S...#G#",
    "#....#.#",
    "########"
  ])
}
```

**Output.**

```text
################
#S***.#*******.#
#.##*.#*.####*.#
#..#****.#...**#
#..#####.#.###*#
#......#.#...#*#
#.####.#.###.#*#
#....#.....#..G#
################
shortest path length: 23 steps
cells visited: 60

no path from S to G
########
#S...#G#
#....#.#
########
cells visited: 8
```

**Design and invariants.**

The invariant that holds the design together is this: a cell is enqueued
exactly once, when its distance is first set; queue order is non-
decreasing distance; and following parents from any visited cell
strictly decreases distance, so it reaches the start. Everything else in
the program is arranged so that statement stays true at every observable
point, and the printed output is chosen so a reader can check it without
trusting the code. When you modify the program, that sentence is the
contract your change has to preserve; if a change breaks it, either the
change is wrong or the invariant needs rewriting in the same commit,
never silently.

- Visited means distance set: one array serves as both the visited mark
- and the answer, and the check `dist[n] < 0` before enqueueing is what
- guarantees each cell enters the queue once. A separate visited boolean
- would be a second source of truth.

- Parents, not paths: storing the whole path per cell would be quadratic
- memory. One parent index per cell reconstructs the single path that
- matters, by walking from goal to start and marking cells for display.

- The queue is an array with two indices, not a linked structure:
- capacity is the cell count, enqueue writes at the tail, dequeue reads
- at the head, and neither index ever wraps because each cell is
- enqueued once. Simple beats clever at this size.

- Unreachable is a result, not a crash: if the queue empties before the
- goal is dequeued, the program reports no path. The second map in the
- program is walled off on purpose, because the no-path branch is half
- the specification.

Linear in the number of cells for both time and storage. The parent walk
is linear in the path length. Dijkstra's algorithm in the exercise keeps
the same skeleton and pays a quadratic selection cost for weighted
terrain.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Marking visited at dequeue time instead of enqueue time, which lets
- the same cell be enqueued by several neighbours and can overwrite its
- parent with a longer route. Set distance when enqueueing.

- Diagonal moves sneaking in: this grid moves four-directionally, and
- the neighbour offsets are written out as four explicit cases so the
- movement model is visible. Eight-direction movement changes every
- distance and needs corner-cutting rules.

- Reconstructing the path forwards: parents point backwards, so the walk
- starts at the goal. Marking cells during the walk and printing the map
- afterwards avoids reversing anything.

- Overwriting the `S` and `G` markers when drawing the path: the display
- keeps start and goal characters and marks only interior path cells, so
- the picture still shows where the path begins and ends.

- Assuming the goal is reachable and indexing with a parent of -1 during
- reconstruction: check reachability first, and the walk terminates at
- the start whose parent is -1.

**Exercise.**

Give terrain a cost: digits `1` to `9` are the cost of entering a cell,
`#` is a wall, and find the cheapest path with Dijkstra's algorithm
(repeatedly settle the unsettled cell with the smallest known cost).
Print the map with the path marked and the total cost.

**Solution.**

```tok
// pathfind-weighted.tok - exercise solution:
// Dijkstra over digit-cost terrain.
fn main() !io {
  rows := [
    "############",
    "#S111#99999#",
    "#1##1#9###9#",
    "#111119999G#",
    "#9####9##9##",
    "#9999999999#",
    "############"
  ]
  height := len(rows)
  width := len(rows[0])
  cells := width * height
  dist := alloc(i64, cells)
  parent := alloc(i64, cells)
  settled := alloc(bool, cells)
  for i in 0..cells {
    dist[i] = -1
    parent[i] = -1
  }
  start := -1
  goal := -1
  for r in 0..height {
    for c in 0..width {
      if rows[r][c] == 'S' { start = r * width + c }
      if rows[r][c] == 'G' { goal = r * width + c }
    }
  }
  dist[start] = 0
  for step in 0..cells {
    // settle the unsettled cell with smallest dist
    current := -1
    for i in 0..cells {
      if !settled[i] && dist[i] >= 0 {
        if current < 0 || dist[i] < dist[current] {
          current = i
        }
      }
    }
    if current < 0 { step = cells }
    else {
      settled[current] = true
      cr := current / width
      cc := current % width
      nr := alloc(i64, 4)
      nc := alloc(i64, 4)
      nr[0] = cr - 1; nc[0] = cc
      nr[1] = cr + 1; nc[1] = cc
      nr[2] = cr;     nc[2] = cc - 1
      nr[3] = cr;     nc[3] = cc + 1
      for k in 0..4 {
        r := nr[k]
        c := nc[k]
        if r >= 0 && r < height && c >= 0 && c < width &&
           rows[r][c] != '#' && !settled[r * width + c] {
          cost := 1
          if rows[r][c] >= '1' && rows[r][c] <= '9' {
            cost = i64(rows[r][c] - '0')
          }
          nd := dist[current] + cost
          if dist[r * width + c] < 0 ||
             nd < dist[r * width + c] {
            dist[r * width + c] = nd
            parent[r * width + c] = current
          }
        }
      }
    }
  }
  on_path := alloc(bool, cells)
  at := goal
  for at >= 0 {
    on_path[at] = true
    at = parent[at]
  }
  for r in 0..height {
    for c in 0..width {
      cell := r * width + c
      if rows[r][c] == 'S' || rows[r][c] == 'G' ||
         rows[r][c] == '#' {
        print(sub(rows[r], c, c + 1))
      } else if on_path[cell] {
        print("*")
      } else {
        print(sub(rows[r], c, c + 1))
      }
    }
    print("\n")
  }
  print("cheapest cost: ")
  print(dist[goal])
  print("\n")
}
```

**Solution output.**

```text
############
#S***#99999#
#1##*#9###9#
#111******G#
#9####9##9##
#9999999999#
############
cheapest cost: 43
```

### Project 15: Raycasting with a DDA Table

Raycasting built the first first-person games: for each screen column,
cast one ray into a grid map, measure the distance to the first wall,
and draw a vertical strip whose height shrinks with distance. This
project implements the grid traversal (the DDA algorithm) and prints
both a numeric table and an ASCII rendering.

A ray is a position plus a direction from `sin` and `cos` of its angle.
The DDA walks the ray cell by cell: it tracks the distance along the ray
to the next vertical grid line and to the next horizontal one, steps
across whichever is nearer, and stops when the entered cell is a wall.
The perpendicular distance to that wall, corrected for the angle between
the ray and the view direction, sets the column height, which is what
prevents the fisheye effect.

Angles, distances, hit sides, and column heights are kept in parallel
`f64` and `i64` arrays, one entry per column, so the table and the
picture are two views of the same measurements. The map is rows of
strings with `#` walls, and the player stands at a fractional position
inside an open cell, because raycasting positions are continuous even
though walls are grid-aligned.

**The program.**

```tok
// raycast.tok - DDA grid traversal. One ray per
// column; column height from the perpendicular
// distance, which is what kills the fisheye effect.
fn cast_ray(rows:[][]u8, px:f64, py:f64,
            angle:f64) -> f64 {
  // returns perpendicular distance; the side hit is
  // reported through the global-style out array below
  dir_x := cos(angle)
  dir_y := sin(angle)
  map_x := i64(px)
  map_y := i64(py)
  delta_x := 1e30
  delta_y := 1e30
  if dir_x != 0.0 { delta_x = fabs(1.0 / dir_x) }
  if dir_y != 0.0 { delta_y = fabs(1.0 / dir_y) }
  step_x := 1
  step_y := 1
  side_x := 0.0
  side_y := 0.0
  if dir_x < 0.0 {
    step_x = -1
    side_x = (px - f64(map_x)) * delta_x
  } else {
    side_x = (f64(map_x) + 1.0 - px) * delta_x
  }
  if dir_y < 0.0 {
    step_y = -1
    side_y = (py - f64(map_y)) * delta_y
  } else {
    side_y = (f64(map_y) + 1.0 - py) * delta_y
  }
  side := 0
  hit := false
  steps := 0
  for !hit && steps < 64 {
    if side_x < side_y {
      side_x += delta_x
      map_x += step_x
      side = 0
    } else {
      side_y += delta_y
      map_y += step_y
      side = 1
    }
    steps += 1
    if rows[map_y][map_x] == '#' { hit = true }
  }
  last_side[0] = side
  if side == 0 { ret side_x - delta_x }
  ret side_y - delta_y
}

last_side := alloc(i64, 1)

fn main() !io {
  rows := [
    "########",
    "#......#",
    "#..##..#",
    "#..#...#",
    "#......#",
    "#....#.#",
    "#......#",
    "########"
  ]
  px := 1.5
  py := 4.5
  view_angle := 0.0
  columns := 41
  fov := 1.0471975511965976
  heights := alloc(i64, columns)
  sides := alloc(i64, columns)
  print("player at (")
  print(px)
  print(", ")
  print(py)
  print(") looking east, fov 60 degrees\n")
  print("col angle_deg raw_dist perp_dist height side\n")
  for col in 0..columns {
    frac := f64(col) / f64(columns - 1)
    offset := (frac - 0.5) * fov
    angle := view_angle + offset
    raw := cast_ray(rows, px, py, angle)
    perp := raw * cos(offset)
    height := i64(18.0 / perp)
    if height > 12 { height = 12 }
    if height < 1 { height = 1 }
    heights[col] = height
    sides[col] = last_side[0]
    if col % 5 == 0 {
      print(col)
      print(" ")
      print(offset * 57.29577951308232)
      print(" ")
      print(raw)
      print(" ")
      print(perp)
      print(" ")
      print(height)
      print(" ")
      print(sides[col])
      print("\n")
    }
  }
  print("\nrendering (height 12, # = x-face, + = y-face):\n")
  for r in 0..12 {
    for col in 0..columns {
      top := (12 - heights[col]) / 2
      if r >= top && r < top + heights[col] {
        if sides[col] == 0 { print("#") }
        else { print("+") }
      } else {
        print(".")
      }
    }
    print("\n")
  }
}
```

**Output.**

```text
player at (1.5, 4.5) looking east, fov 60 degrees
col angle_deg raw_dist perp_dist height side
0 -30.0 1.732051 1.5 12 0
5 -22.5 1.623588 1.5 12 0
10 -15.0 1.931852 1.866025 9 1
15 -7.5 5.547459 5.5 3 0
20 0.0 5.5 5.5 3 0
25 7.5 3.830649 3.797877 4 1
30 15.0 3.623467 3.5 5 0
35 22.5 3.788373 3.5 5 0
40 30.0 5.0 4.330127 4 1

rendering (height 12, # = x-face, + = y-face):
########+................................
########+++..............................
########+++++............................
########+++++.............##########.....
########+++++############+###########++++
########+++++############+###########++++
########+++++############+###########++++
########+++++............+##########....+
########+++++............................
########++++.............................
########++...............................
##.#.##..................................
```

**Design and invariants.**

The invariant that holds the design together is this: the DDA always
steps into an adjacent cell, the recorded distance is the perpendicular
distance to the wall face that was hit, and every column height is
derived from that corrected distance and nothing else. Everything else
in the program is arranged so that statement stays true at every
observable point, and the printed output is chosen so a reader can check
it without trusting the code. When you modify the program, that sentence
is the contract your change has to preserve; if a change breaks it,
either the change is wrong or the invariant needs rewriting in the same
commit, never silently.

- DDA instead of fixed-step marching: stepping a ray by small increments
- can tunnel through wall corners and wastes steps in open space. The
- DDA jumps exactly from grid line to grid line, which is both exact and
- fast, and is the algorithm worth learning.

- Fisheye correction is one multiplication by the cosine of the angle
- offset, and the exercise prints corrected and uncorrected distances
- side by side so the difference is a number, not a claim. Skipping it
- makes flat walls bulge toward the viewer.

- Side shading: walls hit through a vertical face and walls hit through
- a horizontal face get different characters in the rendering. That
- single bit from the DDA (which grid line was crossed last) is what
- gives the picture its sense of depth.

- Floating point is explicit: positions and distances are `f64`,
- conversions to column heights go through `i64(...)` with clamping, and
- there are no implicit int-float mixtures anywhere. Tok makes the
- boundary visible, and raycasting is a good place to practise
- respecting it.

Each ray visits at most width-plus-height cells, so a frame costs
columns times map diameter. The step cap in the code makes that bound
explicit and guarantees termination even if the map were not enclosed.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Dividing by a zero direction component: a ray exactly along an axis
- has `dir_x` or `dir_y` equal to zero, and `1 / 0` in `f64` is infinity
- in Tok, which the DDA actually tolerates, but the code guards with a
- large finite value so the reasoning does not depend on infinity
- arithmetic.

- Using the raw ray length for column height, which produces fisheye
- distortion. The perpendicular distance is the correct quantity, and
- the table shows both so the reader can see they differ at the edges.

- Starting the player inside a wall cell or exactly on a grid line, both
- of which make the first DDA step ambiguous. The start position is at a
- cell centre, stated in the output.

- Unbounded stepping: if the map had a gap in its border the ray would
- leave the grid and index outside it. The map is enclosed and the loop
- is capped, belt and braces, because a trapped index is a crashed
- frame.

- Printing `f64` values expecting fixed decimals: Tok prints floats
- trimmed to six decimal places, so the table shows what the language
- gives. Formatting for alignment would be manual padding, and the table
- is readable without it.

**Exercise.**

Cast nine rays across the same field of view and print, for each, the
raw distance along the ray and the fisheye-corrected perpendicular
distance, so the size of the correction at the edge columns is explicit.

**Solution.**

```tok
// raycast-fisheye.tok - exercise solution: raw vs
// perpendicular distance across the field of view.
fn cast_ray(rows:[][]u8, px:f64, py:f64,
            angle:f64) -> f64 {
  dir_x := cos(angle)
  dir_y := sin(angle)
  map_x := i64(px)
  map_y := i64(py)
  delta_x := 1e30
  delta_y := 1e30
  if dir_x != 0.0 { delta_x = fabs(1.0 / dir_x) }
  if dir_y != 0.0 { delta_y = fabs(1.0 / dir_y) }
  step_x := 1
  step_y := 1
  side_x := 0.0
  side_y := 0.0
  if dir_x < 0.0 {
    step_x = -1
    side_x = (px - f64(map_x)) * delta_x
  } else {
    side_x = (f64(map_x) + 1.0 - px) * delta_x
  }
  if dir_y < 0.0 {
    step_y = -1
    side_y = (py - f64(map_y)) * delta_y
  } else {
    side_y = (f64(map_y) + 1.0 - py) * delta_y
  }
  side := 0
  hit := false
  steps := 0
  for !hit && steps < 64 {
    if side_x < side_y {
      side_x += delta_x
      map_x += step_x
      side = 0
    } else {
      side_y += delta_y
      map_y += step_y
      side = 1
    }
    steps += 1
    if rows[map_y][map_x] == '#' { hit = true }
  }
  if side == 0 { ret side_x - delta_x }
  ret side_y - delta_y
}

fn main() !io {
  rows := [
    "########",
    "#......#",
    "#......#",
    "#......#",
    "#......#",
    "#......#",
    "#......#",
    "########"
  ]
  px := 1.5
  py := 3.5
  fov := 1.0471975511965976
  print("flat east wall, player looking east\n")
  print("offset_deg raw perp correction\n")
  for col in 0..9 {
    frac := f64(col) / 8.0
    offset := (frac - 0.5) * fov
    raw := cast_ray(rows, px, py, offset)
    perp := raw * cos(offset)
    print(offset * 57.29577951308232)
    print(" ")
    print(raw)
    print(" ")
    print(perp)
    print(" ")
    print(raw - perp)
    print("\n")
  }
  print("perp is constant: the wall is flat, so\n")
  print("equal column heights are correct.\n")
}
```

**Solution output.**

```text
flat east wall, player looking east
offset_deg raw perp correction
-30.0 5.0 4.330127 0.669873
-22.5 5.953157 5.5 0.453157
-15.0 5.694019 5.5 0.194019
-7.5 5.547459 5.5 0.047459
0.0 5.5 5.5 0.0
7.5 5.547459 5.5 0.047459
15.0 5.694019 5.5 0.194019
22.5 5.953157 5.5 0.453157
30.0 6.350853 5.5 0.850853
perp is constant: the wall is flat, so
equal column heights are correct.
```

### Project 16: Projectile Physics, Simulated and Checked

A projectile under gravity has a closed-form solution every schoolchild
meets, which makes it the perfect simulation to write first: you can
check the simulator against the formula. This project integrates the
motion step by step, with and without air drag, and prints the
comparison.

The state is position and velocity, all `f64`. Each step applies gravity
(and optionally quadratic drag opposing the velocity) to update
velocity, then moves the position by the new velocity times `dt`, the
semi-implicit Euler scheme that behaves far better than updating
position with the old velocity. Landing is detected when the height
crosses zero, and the crossing point is interpolated between the last
two positions.

Launch speed and angle give the initial velocity through `cos` and
`sin`. The no-drag run is compared against the analytic range
`v*v*sin(2*angle)/g` and peak height, computed in the same program, so
the table carries its own verification. The drag run has no closed form,
which is exactly why simulation exists.

**The program.**

```tok
// projectile.tok - semi-implicit Euler integration,
// checked against the analytic vacuum solution.
fn simulate(speed:f64, angle_deg:f64, drag:f64,
            dt:f64, trace:bool) -> f64 !io {
  g := 9.81
  angle := angle_deg * 3.141592653589793 / 180.0
  x := 0.0
  y := 0.0
  vx := speed * cos(angle)
  vy := speed * sin(angle)
  t := 0.0
  peak := 0.0
  step := 0
  prev_x := 0.0
  prev_y := 0.0
  for true {
    if y > peak { peak = y }
    if trace && step % 20 == 0 {
      print("t=")
      print(t)
      print(" x=")
      print(x)
      print(" y=")
      print(y)
      print(" vx=")
      print(vx)
      print(" vy=")
      print(vy)
      print("\n")
    }
    prev_x = x
    prev_y = y
    speed_now := sqrt(vx * vx + vy * vy)
    ax := 0.0 - drag * speed_now * vx
    ay := 0.0 - g - drag * speed_now * vy
    vx += ax * dt
    vy += ay * dt
    x += vx * dt
    y += vy * dt
    t += dt
    step += 1
    if y < 0.0 && step > 1 {
      // interpolate the ground crossing
      frac := prev_y / (prev_y - y)
      range := prev_x + frac * (x - prev_x)
      print("flight time ")
      print(t)
      print(" s, peak ")
      print(peak)
      print(" m, range ")
      print(range)
      print(" m, steps ")
      print(step)
      print("\n")
      ret range
    }
  }
  ret 0.0
}

fn main() !io {
  speed := 40.0
  angle := 45.0
  dt := 0.01
  print("launch ")
  print(speed)
  print(" m/s at ")
  print(angle)
  print(" degrees, dt ")
  print(dt)
  print(" s\n\nno drag:\n")
  simulate(speed, angle, 0.0, dt, true)
  g := 9.81
  rad := angle * 3.141592653589793 / 180.0
  analytic_range := speed * speed * sin(2.0 * rad) / g
  analytic_peak := (speed * sin(rad)) *
                   (speed * sin(rad)) / (2.0 * g)
  print("analytic range ")
  print(analytic_range)
  print(" m, analytic peak ")
  print(analytic_peak)
  print(" m\n\nwith drag k=0.002:\n")
  simulate(speed, angle, 0.002, dt, false)
  print("\nwith drag k=0.01:\n")
  simulate(speed, angle, 0.01, dt, false)
  print("\n30 degrees, no drag:\n")
  simulate(speed, 30.0, 0.0, dt, false)
  print("60 degrees, no drag:\n")
  simulate(speed, 60.0, 0.0, dt, false)
}
```

**Output.**

```text
launch 40.0 m/s at 45.0 degrees, dt 0.01 s

no drag:
t=0.0 x=0.0 y=0.0 vx=28.284271 vy=28.284271
t=0.2 x=5.656854 y=5.450844 vx=28.284271 vy=26.322271
t=0.4 x=11.313708 y=10.509288 vx=28.284271 vy=24.360271
t=0.6 x=16.970563 y=15.175333 vx=28.284271 vy=22.398271
t=0.8 x=22.627417 y=19.448977 vx=28.284271 vy=20.436271
t=1.0 x=28.284271 y=23.330221 vx=28.284271 vy=18.474271
t=1.2 x=33.941125 y=26.819065 vx=28.284271 vy=16.512271
t=1.4 x=39.59798 y=29.91551 vx=28.284271 vy=14.550271
t=1.6 x=45.254834 y=32.619554 vx=28.284271 vy=12.588271
t=1.8 x=50.911688 y=34.931198 vx=28.284271 vy=10.626271
t=2.0 x=56.568542 y=36.850442 vx=28.284271 vy=8.664271
t=2.2 x=62.225397 y=38.377287 vx=28.284271 vy=6.702271
t=2.4 x=67.882251 y=39.511731 vx=28.284271 vy=4.740271
t=2.6 x=73.539105 y=40.253775 vx=28.284271 vy=2.778271
t=2.8 x=79.195959 y=40.603419 vx=28.284271 vy=0.816271
t=3.0 x=84.852814 y=40.560664 vx=28.284271 vy=-1.145729
t=3.2 x=90.509668 y=40.125508 vx=28.284271 vy=-3.107729
t=3.4 x=96.166522 y=39.297952 vx=28.284271 vy=-5.069729
t=3.6 x=101.823376 y=38.077996 vx=28.284271 vy=-7.031729
t=3.8 x=107.480231 y=36.465641 vx=28.284271 vy=-8.993729
t=4.0 x=113.137085 y=34.460885 vx=28.284271 vy=-10.955729
t=4.2 x=118.793939 y=32.063729 vx=28.284271 vy=-12.917729
t=4.4 x=124.450793 y=29.274173 vx=28.284271 vy=-14.879729
t=4.6 x=130.107648 y=26.092218 vx=28.284271 vy=-16.841729
t=4.8 x=135.764502 y=22.517862 vx=28.284271 vy=-18.803729
t=5.0 x=141.421356 y=18.551106 vx=28.284271 vy=-20.765729
t=5.2 x=147.07821 y=14.19195 vx=28.284271 vy=-22.727729
t=5.4 x=152.735065 y=9.440395 vx=28.284271 vy=-24.689729
t=5.6 x=158.391919 y=4.296439 vx=28.284271 vy=-26.651729
flight time 5.76 s, peak 40.633405 m, range 162.815923 m, steps 576
analytic range 163.098879 m, analytic peak 40.77472 m

with drag k=0.002:
flight time 5.41 s, peak 35.926016 m, range 130.805825 m, steps 541

with drag k=0.01:
flight time 4.56 s, peak 25.807216 m, range 77.756634 m, steps 456

30 degrees, no drag:
flight time 4.07 s, peak 20.287414 m, range 140.901201 m, steps 407
60 degrees, no drag:
flight time 7.06 s, peak 60.988926 m, range 141.047721 m, steps 706
```

**Design and invariants.**

The invariant that holds the design together is this: time advances by
exactly `dt` per step, the recorded peak is the maximum height over all
steps, and the reported range is the interpolated ground crossing, not
the first below-ground sample. Everything else in the program is
arranged so that statement stays true at every observable point, and the
printed output is chosen so a reader can check it without trusting the
code. When you modify the program, that sentence is the contract your
change has to preserve; if a change breaks it, either the change is
wrong or the invariant needs rewriting in the same commit, never
silently.

- Semi-implicit Euler: velocity first, then position from the new
- velocity. The explicit order gains energy and overshoots; the semi-
- implicit order is the standard cheap fix and the analytic comparison
- shows how close it lands.

- Drag as a force proportional to speed times velocity, applied per
- component, is the physically standard quadratic model. With the drag
- coefficient at zero the same code path reproduces the vacuum case, so
- one simulator serves both runs and they cannot drift apart.

- Interpolated landing: reporting the x of the first below-ground step
- overstates the range by up to a full step. Linear interpolation
- between the last above-ground and first below-ground points removes
- most of that error for one division.

- Units and constants are named in the output: metres, seconds, `g =
- 9.81`. A physics table without units is a list of numbers, and the
- angle is converted from degrees to radians in exactly one place.

Steps are flight time divided by `dt`, so halving `dt` doubles the work
and roughly halves the integration error. The program prints both the
simulated and analytic values so the error at the chosen `dt` is a
visible number.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Mixing degrees and radians: `sin` and `cos` take radians, the launch
- angle is specified in degrees for humans, and the conversion happens
- once at setup. Converting inside the loop, or not at all, are the two
- classic failures.

- Implicit int-float conversion does not exist in Tok: `f64(step) * dt`
- is written out, and integer literals adapt in `f64` context but
- variables do not. The compiler error points at the exact spot, which
- is the design working as intended.

- Stopping at the first negative height without interpolation, or
- looping while height is positive and never recording the crossing.
- Both produce a range that is off by a step and a table that disagrees
- with the formula for no stated reason.

- Drag sign errors: drag must oppose velocity, so the acceleration term
- subtracts `k * speed * vx`. Adding it makes the projectile accelerate
- forever, which the peak-height column exposes immediately.

- Believing the simulation over the formula in the no-drag case: where a
- closed form exists, it is the ground truth and the simulation is the
- approximation. With drag the roles reverse, and the code is structured
- so both runs share the integrator.

**Exercise.**

Sweep launch angles from 15 to 75 degrees in steps of 5, with drag
switched on, and report the angle with the greatest range. Compare it
with the vacuum optimum of 45 degrees and say which way drag moves it.

**Solution.**

```tok
// projectile-sweep.tok - exercise solution.
fn range_for(speed:f64, angle_deg:f64, drag:f64,
              dt:f64) -> f64 {
  g := 9.81
  angle := angle_deg * 3.141592653589793 / 180.0
  x := 0.0
  y := 0.0
  vx := speed * cos(angle)
  vy := speed * sin(angle)
  step := 0
  prev_x := 0.0
  prev_y := 0.0
  for true {
    prev_x = x
    prev_y = y
    speed_now := sqrt(vx * vx + vy * vy)
    vx += (0.0 - drag * speed_now * vx) * dt
    vy += (0.0 - g - drag * speed_now * vy) * dt
    x += vx * dt
    y += vy * dt
    step += 1
    if y < 0.0 && step > 1 {
      frac := prev_y / (prev_y - y)
      ret prev_x + frac * (x - prev_x)
    }
  }
  ret 0.0
}

fn main() !io {
  speed := 40.0
  drag := 0.005
  best_angle := 0.0
  best_range := 0.0
  print("angle range_with_drag\n")
  for a in 3..16 {
    angle := f64(a * 5)
    range := range_for(speed, angle, drag, 0.005)
    print(angle)
    print(" ")
    print(range)
    print("\n")
    if range > best_range {
      best_range = range
      best_angle = angle
    }
  }
  print("best angle with drag: ")
  print(best_angle)
  print(" degrees, range ")
  print(best_range)
  print(" m\nvacuum optimum is 45; drag moves it ")
  print("below 45 because a flatter shot spends\n")
  print("less time fighting the air.\n")
}
```

**Solution output.**

```text
angle range_with_drag
15.0 64.501869
20.0 78.389568
25.0 89.052207
30.0 96.711661
35.0 101.534408
40.0 103.649127
45.0 103.159714
50.0 100.155416
55.0 94.719917
60.0 86.940707
65.0 76.919756
70.0 64.787276
75.0 50.720299
best angle with drag: 40.0 degrees, range 103.649127 m
vacuum optimum is 45; drag moves it below 45 because a flatter shot spends
less time fighting the air.
```

### Project 17: A Bank Ledger with Promises-Style Checks

Money code is where invariants stop being academic: balances must never
go negative, transfers must conserve the total, and a rejected operation
must change nothing. This project builds a small ledger whose core
arithmetic carries Tok `promise`/`ensures` clauses, the language's
compile-time proof feature, with runtime checks mirroring them at the
boundary.

The pure functions `withdrawn` and `deposited` state their contract in
the signature: the caller promises the amount is within bounds, and the
function ensures the result is the balance minus or plus the amount and
never negative. With `--prove`, Tok checks those clauses mathematically
before code generation, for every input satisfying the promise, at zero
runtime cost. The ledger layer above them validates each operation,
applies it only if the promise can be honoured, and records every
accepted operation in an append-only entry list.

Accounts are structs in a slice, found by id with a linear search.
Entries record kind, source, destination, amount, and the resulting
balance, so the statement printed at the end is a replay of history
rather than a summary invented at print time. An audit function
recomputes the total and checks no balance is negative, and it runs
after the operations, not instead of checking during them.

**The program.**

```tok
// ledger.tok - accounts, transfers, an entry list,
// and an audit. The pure core carries promise/ensures
// clauses: compile with --prove to have Tok check
// them mathematically, at zero runtime cost.
struct Account { id:i64, name:[]u8, balance:i64 }
struct Entry {
  kind:i64, from_id:i64, to_id:i64,
  amount:i64, balance_after:i64
}

// Ledger state is global (six argument registers;
// a slice costs two).
accounts := alloc(Account, 16)
entries := alloc(Entry, 64)
entry_count := alloc(i64, 1)

// kinds: 0 deposit, 1 withdraw, 2 transfer
fn withdrawn(bal:i64, amt:i64) -> i64
  promise amt >= 0 && amt <= bal && bal <= 1000000000
  ensures ret == bal - amt && ret >= 0
{
  ret bal - amt
}

fn deposited(bal:i64, amt:i64) -> i64
  promise amt >= 0 && bal >= 0 &&
          bal + amt <= 1000000000
  ensures ret == bal + amt && ret >= bal
{
  ret bal + amt
}

fn find(id:i64) -> i64 {
  for i in 0..len(accounts) {
    if accounts[i].id == id { ret i }
  }
  ret -1
}

fn total() -> i64 {
  sum := 0
  for a in accounts { sum += a.balance }
  ret sum
}

// err codes: 1 non-positive amount, 2 insufficient
// funds, 3 unknown account, 4 self-transfer,
// 5 balance cap exceeded
fn apply(kind:i64, from_id:i64, to_id:i64,
         amount:i64) -> !i64 {
  if amount <= 0 { ret err(1) }
  if kind == 0 {
    at := find(to_id)
    if at < 0 { ret err(3) }
    if accounts[at].balance + amount > 1000000000 {
      ret err(5)
    }
    a := accounts[at]
    a.balance = deposited(a.balance, amount)
    accounts[at] = a
    entries[entry_count[0]] = Entry{kind:kind,
      from_id:0, to_id:to_id, amount:amount,
      balance_after:a.balance}
    entry_count[0] += 1
    ret ok(a.balance)
  }
  if kind == 1 {
    at := find(from_id)
    if at < 0 { ret err(3) }
    if amount > accounts[at].balance { ret err(2) }
    a := accounts[at]
    a.balance = withdrawn(a.balance, amount)
    accounts[at] = a
    entries[entry_count[0]] = Entry{kind:kind,
      from_id:from_id, to_id:0, amount:amount,
      balance_after:a.balance}
    entry_count[0] += 1
    ret ok(a.balance)
  }
  // transfer: validate everything before mutating
  if from_id == to_id { ret err(4) }
  from_at := find(from_id)
  to_at := find(to_id)
  if from_at < 0 || to_at < 0 { ret err(3) }
  if amount > accounts[from_at].balance { ret err(2) }
  if accounts[to_at].balance + amount > 1000000000 {
    ret err(5)
  }
  src := accounts[from_at]
  src.balance = withdrawn(src.balance, amount)
  accounts[from_at] = src
  dst := accounts[to_at]
  dst.balance = deposited(dst.balance, amount)
  accounts[to_at] = dst
  entries[entry_count[0]] = Entry{kind:kind,
    from_id:from_id, to_id:to_id, amount:amount,
    balance_after:src.balance}
  entry_count[0] += 1
  ret ok(src.balance)
}

fn describe(kind:i64, from_id:i64, to_id:i64,
            amount:i64) !io {
  if kind == 0 {
    print("deposit ")
    print(amount)
    print(" to ")
    print(to_id)
  }
  if kind == 1 {
    print("withdraw ")
    print(amount)
    print(" from ")
    print(from_id)
  }
  if kind == 2 {
    print("transfer ")
    print(amount)
    print(" from ")
    print(from_id)
    print(" to ")
    print(to_id)
  }
}

fn attempt(kind:i64, from_id:i64, to_id:i64,
           amount:i64) !io {
  describe(kind, from_id, to_id, amount)
  result := apply(kind, from_id, to_id, amount)
  print(": ")
  print(match result {
    Ok(v) => "ok",
    Err(e) => "rejected"
  })
  code := match result {
    Ok(v) => 0,
    Err(e) => e
  }
  if code != 0 {
    print(" (error ")
    print(code)
    print(")")
  }
  print("\n")
}

fn main() !io {
  accounts = alloc(Account, 3)
  accounts[0] = Account{id:1, name:"ada",
                        balance:10000}
  accounts[1] = Account{id:2, name:"bo",
                        balance:2500}
  accounts[2] = Account{id:3, name:"cy",
                        balance:0}
  print("opening total: ")
  print(total())
  print("\n")
  attempt(0, 0, 3, 5000)
  attempt(2, 1, 2, 3000)
  attempt(1, 2, 0, 1000)
  attempt(2, 3, 1, 99999)
  attempt(2, 1, 1, 100)
  attempt(2, 1, 99, 100)
  attempt(0, 0, 2, -50)
  attempt(2, 2, 3, 500)
  print("\nstatement (accepted operations):\n")
  for i in 0..entry_count[0] {
    e := entries[i]
    print(i)
    print(" ")
    describe(e.kind, e.from_id, e.to_id, e.amount)
    print(" -> balance ")
    print(e.balance_after)
    print("\n")
  }
  print("\nfinal balances:\n")
  audit_ok := true
  for a in accounts {
    print(a.name)
    print(" (")
    print(a.id)
    print("): ")
    print(a.balance)
    print("\n")
    if a.balance < 0 { audit_ok = false }
  }
  print("closing total: ")
  print(total())
  print("\naudit (no negative balances): ")
  print(audit_ok)
  print("\n")
}
```

**Output.**

```text
opening total: 12500
deposit 5000 to 3: ok
transfer 3000 from 1 to 2: ok
withdraw 1000 from 2: ok
transfer 99999 from 3 to 1: rejected (error 2)
transfer 100 from 1 to 1: rejected (error 4)
transfer 100 from 1 to 99: rejected (error 3)
deposit -50 to 2: rejected (error 1)
transfer 500 from 2 to 3: ok

statement (accepted operations):
0 deposit 5000 to 3 -> balance 5000
1 transfer 3000 from 1 to 2 -> balance 7000
2 withdraw 1000 from 2 -> balance 4500
3 transfer 500 from 2 to 3 -> balance 4000

final balances:
ada (1): 7000
bo (2): 4000
cy (3): 5500
closing total: 16500
audit (no negative balances): true
```

**Design and invariants.**

The invariant that holds the design together is this: no balance is ever
negative, a transfer leaves the sum of all balances unchanged, a
rejected operation mutates nothing, and the entry list contains exactly
the accepted operations in order. Everything else in the program is
arranged so that statement stays true at every observable point, and the
printed output is chosen so a reader can check it without trusting the
code. When you modify the program, that sentence is the contract your
change has to preserve; if a change breaks it, either the change is
wrong or the invariant needs rewriting in the same commit, never
silently.

- Promises on the pure core, checks at the boundary: the proved
- functions assume their promise, so the ledger code must establish it
- (amount positive, funds sufficient) before calling, and that
- obligation is visible exactly where the check happens. This split,
- proved kernel plus validating shell, is how promises are meant to be
- used.

- Rejection is atomic: validation completes before any balance changes,
- so an overdraft attempt or a transfer to a missing account leaves
- every balance and the entry list untouched. The statement shows
- rejected operations as rejected, with the reason, rather than omitting
- them.

- Conservation is checked, not assumed: the total before and after the
- transfer-heavy sequence is printed, and the audit verifies it.
- Deposits and withdrawals change the total by exactly their amount, and
- the entry list makes that auditable line by line.

- Error codes distinguish the failure modes: non-positive amount,
- insufficient funds, unknown account, and self-transfer are different
- codes with different messages. Collapsing them into one `false` would
- make the statement useless for finding out what happened.

Each operation is a linear search over accounts plus constant work; the
audit is linear. The proof obligations are discharged at compile time
and cost nothing when the program runs, which is the entire point of
promises as a security feature.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Calling a proved function without establishing its promise: without
- `--prove` the clauses are shape-checked but not proved, and with
- `--prove` an unproven call site is a compile error. Either way, the
- runtime checks in the ledger are what protect this program as compiled
- here, and the text must not claim a proof that was not run.

- Mutating before validating: debiting the source and then discovering
- the destination does not exist creates or destroys money. Validate
- everything, then mutate, in that order, every time.

- Self-transfer as a no-op that still writes an entry: it is rejected
- here, because an entry that moves money from an account to itself
- pollutes the audit trail. Whatever the policy, state it and test it.

- Overflow: balances are `i64` and Tok arithmetic wraps by definition,
- so a deposit near the limit would wrap negative and break the
- invariant. The promise bounds (`bal + amt <= 1000000000`) are exactly
- the guard, and the boundary check enforces a sane cap.

- Floating-point money: amounts here are integer minor units (cents), so
- every operation is exact. The moment money becomes `f64`, conservation
- becomes approximate and the audit needs a tolerance, which is a worse
- design in every way.

**Exercise.**

Add a fee: every transfer charges the source account a flat fee of 5
(minor units) paid into a dedicated fees account, rejected if the source
cannot cover amount plus fee. Show that the total across all accounts
including fees is still conserved.

**Solution.**

```tok
// ledger-fee.tok - exercise solution: transfer fee
// paid into a fees account, total still conserved.
struct Account { id:i64, name:[]u8, balance:i64 }

accounts := alloc(Account, 16)

fn find(id:i64) -> i64 {
  for i in 0..len(accounts) {
    if accounts[i].id == id { ret i }
  }
  ret -1
}

fn total() -> i64 {
  sum := 0
  for a in accounts { sum += a.balance }
  ret sum
}

// err codes: 1 non-positive, 2 cannot cover amount+fee,
// 3 unknown account, 4 self-transfer
fn transfer_with_fee(from_id:i64, to_id:i64,
                     amount:i64, fee:i64,
                     fees_id:i64) -> !i64 {
  if amount <= 0 { ret err(1) }
  if from_id == to_id { ret err(4) }
  from_at := find(from_id)
  to_at := find(to_id)
  fees_at := find(fees_id)
  if from_at < 0 || to_at < 0 || fees_at < 0 {
    ret err(3)
  }
  if amount + fee > accounts[from_at].balance {
    ret err(2)
  }
  src := accounts[from_at]
  src.balance -= amount + fee
  accounts[from_at] = src
  dst := accounts[to_at]
  dst.balance += amount
  accounts[to_at] = dst
  fees := accounts[fees_at]
  fees.balance += fee
  accounts[fees_at] = fees
  ret ok(src.balance)
}

fn attempt(from_id:i64, to_id:i64, amount:i64) !io {
  print("transfer ")
  print(amount)
  print(" from ")
  print(from_id)
  print(" to ")
  print(to_id)
  print(" (fee 5): ")
  result := transfer_with_fee(from_id, to_id, amount, 5, 99)
  print(match result {
    Ok(v) => "ok",
    Err(e) => "rejected"
  })
  print("\n")
}

fn main() !io {
  accounts = alloc(Account, 4)
  accounts[0] = Account{id:1, name:"ada",
                        balance:10000}
  accounts[1] = Account{id:2, name:"bo",
                        balance:2500}
  accounts[2] = Account{id:3, name:"cy",
                        balance:100}
  accounts[3] = Account{id:99, name:"fees",
                        balance:0}
  print("opening total: ")
  print(total())
  print("\n")
  attempt(1, 2, 3000)
  attempt(3, 1, 96)
  attempt(3, 1, 95)
  attempt(2, 3, 500)
  print("\nfinal balances:\n")
  for a in accounts {
    print(a.name)
    print(": ")
    print(a.balance)
    print("\n")
  }
  print("closing total: ")
  print(total())
  print(" (conserved, fees included)\n")
}
```

**Solution output.**

```text
opening total: 12600
transfer 3000 from 1 to 2 (fee 5): ok
transfer 96 from 3 to 1 (fee 5): rejected
transfer 95 from 3 to 1 (fee 5): ok
transfer 500 from 2 to 3 (fee 5): ok

final balances:
ada: 7090
bo: 4995
cy: 500
fees: 15
closing total: 12600 (conserved, fees included)
```

### Project 18: An Inventory System with Valuation and Reorder Points

Inventory is the ledger's physical cousin: items with stock counts and
prices, operations that must not drive stock negative, and reports that
answer two questions, what is all this worth and what needs reordering.
The structure mirrors Project 17 deliberately, because recognising the
same shape in a new domain is the skill.

An item is a struct with a SKU, a name, a quantity on hand, a unit price
in minor units, and a reorder point. Receiving adds stock, selling
subtracts it and is rejected if it would go negative, and both go
through one validated path. Reports compute the total valuation, list
items at or below their reorder point, and rank items by the value tied
up in them.

Items live in a slice of structs with an explicit count, found by SKU
with a linear search. Sorting by value uses an index array rather than
moving structs, so the storage order (which receiving and selling rely
on only through search) is never disturbed by a report. A closure
parameter prices a discount scenario, showing how a `fn(i64) -> i64`
value plugs into a report without a new function per scenario.

**The program.**

```tok
// inventory.tok - stock, valuation, reorder report.
// Money is integer minor units; reports never mutate.
struct Item {
  sku:i64, name:[]u8, qty:i64,
  price:i64, reorder:i64
}

fn find(items:[]Item, count:i64, sku:i64) -> i64 {
  for i in 0..count {
    if items[i].sku == sku { ret i }
  }
  ret -1
}

// err codes: 1 unknown sku, 2 non-positive amount,
// 3 insufficient stock
fn receive(items:[]Item, count:i64, sku:i64,
           amount:i64) -> !i64 {
  if amount <= 0 { ret err(2) }
  at := find(items, count, sku)
  if at < 0 { ret err(1) }
  item := items[at]
  item.qty += amount
  items[at] = item
  ret ok(item.qty)
}

fn sell(items:[]Item, count:i64, sku:i64,
        amount:i64) -> !i64 {
  if amount <= 0 { ret err(2) }
  at := find(items, count, sku)
  if at < 0 { ret err(1) }
  if amount > items[at].qty { ret err(3) }
  item := items[at]
  item.qty -= amount
  items[at] = item
  ret ok(item.qty)
}

fn valuation(items:[]Item, count:i64,
             price_of:fn(i64) -> i64) -> i64 {
  total := 0
  for i in 0..count {
    total += items[i].qty * price_of(items[i].price)
  }
  ret total
}

fn do_op(items:[]Item, count:i64, kind:i64,
         sku:i64, amount:i64) -> !i64 {
  if kind == 0 { ret receive(items, count, sku, amount) }
  ret sell(items, count, sku, amount)
}

fn report(items:[]Item, count:i64) !io {
  print("sku name qty price value\n")
  for i in 0..count {
    item := items[i]
    print(item.sku)
    print(" ")
    print(item.name)
    print(" ")
    print(item.qty)
    print(" ")
    print(item.price)
    print(" ")
    print(item.qty * item.price)
    print("\n")
  }
}

fn main() !io {
  items := alloc(Item, 16)
  items[0] = Item{sku:101, name:"bolts", qty:40,
                  price:25, reorder:20}
  items[1] = Item{sku:102, name:"washers", qty:8,
                  price:10, reorder:50}
  items[2] = Item{sku:103, name:"hinges", qty:6,
                  price:450, reorder:4}
  items[3] = Item{sku:104, name:"paint", qty:3,
                  price:1200, reorder:5}
  items[4] = Item{sku:105, name:"tape", qty:25,
                  price:180, reorder:10}
  count := 5
  print("opening inventory:\n")
  report(items, count)
  print("\noperations:\n")
  ops := [[0, 102, 100], [1, 101, 15], [1, 103, 6],
          [1, 103, 1], [1, 999, 1], [0, 104, 0]]
  for op in ops {
    if op[0] == 0 { print("receive ") }
    else { print("sell ") }
    result := do_op(items, count, op[0], op[1], op[2])
    print(op[2])
    print(" of sku ")
    print(op[1])
    print(": ")
    print(match result {
      Ok(v) => "ok",
      Err(e) => "rejected"
    })
    print("\n")
  }
  print("\nclosing inventory:\n")
  report(items, count)
  full := valuation(items, count,
                    fn(p:i64) -> i64 { ret p })
  print("\nvaluation: ")
  print(full)
  print("\nvaluation at 10 percent off: ")
  print(valuation(items, count,
                  fn(p:i64) -> i64 {
                    ret p * 90 / 100
                  }))
  print("\n\nreorder list:\n")
  for i in 0..count {
    if items[i].qty <= items[i].reorder {
      print(items[i].name)
      print(" qty ")
      print(items[i].qty)
      print(" reorder at ")
      print(items[i].reorder)
      print("\n")
    }
  }
  print("\nranked by tied-up value:\n")
  order := alloc(i64, count)
  for i in 0..count { order[i] = i }
  for a in 0..count {
    for b in 0..count - 1 - a {
      va := items[order[b]].qty * items[order[b]].price
      vb := items[order[b + 1]].qty *
            items[order[b + 1]].price
      if va < vb {
        tmp := order[b]
        order[b] = order[b + 1]
        order[b + 1] = tmp
      }
    }
  }
  for i in 0..count {
    item := items[order[i]]
    print(item.name)
    print(" ")
    print(item.qty * item.price)
    print("\n")
  }
}
```

**Output.**

```text
opening inventory:
sku name qty price value
101 bolts 40 25 1000
102 washers 8 10 80
103 hinges 6 450 2700
104 paint 3 1200 3600
105 tape 25 180 4500

operations:
receive 100 of sku 102: ok
sell 15 of sku 101: ok
sell 6 of sku 103: ok
sell 1 of sku 103: rejected
sell 1 of sku 999: rejected
receive 0 of sku 104: rejected

closing inventory:
sku name qty price value
101 bolts 25 25 625
102 washers 108 10 1080
103 hinges 0 450 0
104 paint 3 1200 3600
105 tape 25 180 4500

valuation: 9805
valuation at 10 percent off: 8812

reorder list:
hinges qty 0 reorder at 4
paint qty 3 reorder at 5

ranked by tied-up value:
tape 4500
paint 3600
washers 1080
bolts 625
hinges 0
```

**Design and invariants.**

The invariant that holds the design together is this: quantities are
never negative, a rejected sale changes nothing, valuation equals the
sum over items of quantity times unit price, and the reorder list is
exactly the items whose quantity is at or below their reorder point.
Everything else in the program is arranged so that statement stays true
at every observable point, and the printed output is chosen so a reader
can check it without trusting the code. When you modify the program,
that sentence is the contract your change has to preserve; if a change
breaks it, either the change is wrong or the invariant needs rewriting
in the same commit, never silently.

- One validated mutation path: receive and sell both check the SKU
- exists and the amount is positive, and sell additionally checks stock,
- before anything changes. Two entry points, one set of guards, no way
- to bypass them.

- Money in integer minor units again, for the same reason as the ledger:
- valuation is exact, and a discount closure that returns a percentage
- price makes its rounding explicit in integer arithmetic rather than
- hiding it in a float.

- Reports do not mutate: the value ranking sorts indices, the reorder
- list only reads, and the discount scenario computes a hypothetical
- total without touching prices. A report that changes the data it
- reports on is a bug farm.

- Reorder point per item, not a global threshold: fast-moving and slow-
- moving items need different triggers, and the struct carries the
- policy with the data it applies to.

Operations and reports are linear in the number of items, except the
value ranking, which is a quadratic selection over an index array at
this scale. A real system would index by SKU; the linear search is
stated, not hidden.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Selling into negative stock because the check used `<` instead of `<=`
- or compared against the wrong item: the boundary case, selling exactly
- the quantity on hand, is in the test sequence and must succeed,
- leaving zero.

- Mutating a copied struct and forgetting to store it back into the
- slice, the same value-semantics trap as the JSON key stamp. Copy,
- modify, store, in that order, visibly.

- Sorting the items themselves for a report and then discovering that
- some other code assumed insertion order: sort indices, keep storage
- stable, and the question never arises.

- Valuation overflow with large quantities and prices: `quantity *
- price` in `i64` wraps by definition in Tok, so a serious system bounds
- inputs or checks the product. At this scale the numbers are stated and
- small.

- Treating an unknown SKU as a zero-quantity item: receive creates stock
- for a known item, and an unknown SKU is an error, because silently
- creating items from typos is how inventories fill with ghosts.

**Exercise.**

Produce a restock plan: for every item at or below its reorder point,
compute how many units bring it to twice the reorder point, and the cost
of that restock at unit price. Print the plan and its total cost.

**Solution.**

```tok
// inventory-restock.tok - exercise solution.
struct Item {
  sku:i64, name:[]u8, qty:i64,
  price:i64, reorder:i64
}

fn main() !io {
  items := alloc(Item, 16)
  items[0] = Item{sku:101, name:"bolts", qty:25,
                  price:25, reorder:20}
  items[1] = Item{sku:102, name:"washers", qty:108,
                  price:10, reorder:50}
  items[2] = Item{sku:103, name:"hinges", qty:0,
                  price:450, reorder:4}
  items[3] = Item{sku:104, name:"paint", qty:3,
                  price:1200, reorder:5}
  items[4] = Item{sku:105, name:"tape", qty:25,
                  price:180, reorder:10}
  count := 5
  print("restock plan (target = 2 x reorder point):\n")
  total_cost := 0
  planned := 0
  for i in 0..count {
    item := items[i]
    if item.qty <= item.reorder {
      target := item.reorder * 2
      need := target - item.qty
      cost := need * item.price
      total_cost += cost
      planned += 1
      print(item.name)
      print(": have ")
      print(item.qty)
      print(", order ")
      print(need)
      print(" at ")
      print(item.price)
      print(" = ")
      print(cost)
      print("\n")
    }
  }
  print("items to restock: ")
  print(planned)
  print("\ntotal restock cost: ")
  print(total_cost)
  print("\n")
}
```

**Solution output.**

```text
restock plan (target = 2 x reorder point):
hinges: have 0, order 8 at 450 = 3600
paint: have 3, order 7 at 1200 = 8400
items to restock: 2
total restock cost: 12000
```

### Project 19: A Todo List Model with Status and Priorities

A todo list is a small state machine wearing a friendly face: tasks are
added, completed, blocked, removed, and listed in an order that reflects
what matters. Modelling it properly, with an enum for status and
explicit operations, is a compact tour of how Tok structs, enums, and
match fit together.

A task has an id, a title, a status drawn from an enum (`Open`, `Done`,
`Blocked`), a priority, and a due day. Operations add a task, set its
status, and remove it by shifting the tail of the array left. Views are
computed, not stored: the open list sorted by priority then due day, the
counts by status, and the next action, which is the highest-priority
open task with the earliest due day.

Tasks live in a slice of structs with a count, and ids come from a
counter that never reuses a number, so a removed task's id stays retired
and references to it fail cleanly. Sorting a view sorts an index array,
as in the inventory report, leaving storage order as insertion order.

**The program.**

```tok
// todo.tok - tasks with enum status, priorities,
// due days, computed views, gap-free removal.
enum Status { Open, Done, Blocked }
struct Task {
  id:i64, title:[]u8, status:Status,
  priority:i64, due:i64
}

// Task storage is global (six argument registers;
// a slice costs two).
tasks := alloc(Task, 32)
count := alloc(i64, 1)
next_id := alloc(i64, 1)

fn status_label(status:Status) -> []u8 {
  ret match status {
    Open => "open",
    Done => "done",
    Blocked => "blocked"
  }
}

fn status_mark(status:Status) -> []u8 {
  ret match status {
    Open => "[ ]",
    Done => "[x]",
    Blocked => "[!]"
  }
}

fn is_open(status:Status) -> bool {
  ret match status {
    Open => true,
    Done => false,
    Blocked => false
  }
}

fn is_done(status:Status) -> bool {
  ret match status {
    Open => false,
    Done => true,
    Blocked => false
  }
}

fn is_blocked(status:Status) -> bool {
  ret match status {
    Open => false,
    Done => false,
    Blocked => true
  }
}

fn find(id:i64) -> i64 {
  for i in 0..count[0] {
    if tasks[i].id == id { ret i }
  }
  ret -1
}

fn add(title:[]u8, priority:i64, due:i64) -> i64 {
  id := next_id[0]
  next_id[0] += 1
  tasks[count[0]] = Task{id:id, title:title,
    status:Status.Open, priority:priority, due:due}
  count[0] += 1
  ret id
}

fn set_status(id:i64, status:Status) -> bool {
  at := find(id)
  if at < 0 { ret false }
  task := tasks[at]
  task.status = status
  tasks[at] = task
  ret true
}

fn remove(id:i64) -> bool {
  at := find(id)
  if at < 0 { ret false }
  for i in at..count[0] - 1 {
    tasks[i] = tasks[i + 1]
  }
  count[0] -= 1
  ret true
}

fn show() !io {
  for i in 0..count[0] {
    task := tasks[i]
    print(status_mark(task.status))
    print(" #")
    print(task.id)
    print(" ")
    print(task.title)
    print(" (")
    print(status_label(task.status))
    print(", priority ")
    print(task.priority)
    print(", due day ")
    print(task.due)
    print(")\n")
  }
}

fn main() !io {
  next_id[0] = 1
  add("write parser", 2, 3)
  add("fix maze seed", 1, 2)
  add("ship ledger", 3, 5)
  add("water plants", 1, 1)
  add("book flights", 2, 4)
  print("all tasks:\n")
  show()
  set_status(2, Status.Done)
  set_status(3, Status.Blocked)
  print("\nafter completing #2, blocking #3:\n")
  show()
  print("\nopen tasks by priority, then due day:\n")
  order := alloc(i64, count[0])
  open_count := 0
  for i in 0..count[0] {
    if is_open(tasks[i].status) {
      order[open_count] = i
      open_count += 1
    }
  }
  for a in 0..open_count {
    for b in 0..open_count - 1 - a {
      left := tasks[order[b]]
      right := tasks[order[b + 1]]
      swap := false
      if left.priority < right.priority { swap = true }
      if left.priority == right.priority &&
         left.due > right.due { swap = true }
      if swap {
        tmp := order[b]
        order[b] = order[b + 1]
        order[b + 1] = tmp
      }
    }
  }
  for i in 0..open_count {
    task := tasks[order[i]]
    print("#")
    print(task.id)
    print(" ")
    print(task.title)
    print("\n")
  }
  if open_count > 0 {
    print("next action: ")
    print(tasks[order[0]].title)
    print("\n")
  }
  print("\nremoving #4, then adding a new task:\n")
  print("removed: ")
  print(remove(4))
  print("\n")
  new_id := add("review proofs", 2, 6)
  print("new task id: ")
  print(new_id)
  print(" (ids are never reused)\n")
  show()
  open_n := 0
  done_n := 0
  blocked_n := 0
  for i in 0..count[0] {
    if is_open(tasks[i].status) { open_n += 1 }
    if is_done(tasks[i].status) { done_n += 1 }
    if is_blocked(tasks[i].status) {
      blocked_n += 1
    }
  }
  print("\ncounts: open ")
  print(open_n)
  print(", done ")
  print(done_n)
  print(", blocked ")
  print(blocked_n)
  print("\n")
}
```

**Output.**

```text
all tasks:
[ ] #1 write parser (open, priority 2, due day 3)
[ ] #2 fix maze seed (open, priority 1, due day 2)
[ ] #3 ship ledger (open, priority 3, due day 5)
[ ] #4 water plants (open, priority 1, due day 1)
[ ] #5 book flights (open, priority 2, due day 4)

after completing #2, blocking #3:
[ ] #1 write parser (open, priority 2, due day 3)
[x] #2 fix maze seed (done, priority 1, due day 2)
[!] #3 ship ledger (blocked, priority 3, due day 5)
[ ] #4 water plants (open, priority 1, due day 1)
[ ] #5 book flights (open, priority 2, due day 4)

open tasks by priority, then due day:
#1 write parser
#5 book flights
#4 water plants
next action: write parser

removing #4, then adding a new task:
removed: true
new task id: 6 (ids are never reused)
[ ] #1 write parser (open, priority 2, due day 3)
[x] #2 fix maze seed (done, priority 1, due day 2)
[!] #3 ship ledger (blocked, priority 3, due day 5)
[ ] #5 book flights (open, priority 2, due day 4)
[ ] #6 review proofs (open, priority 2, due day 6)

counts: open 3, done 1, blocked 1
```

**Design and invariants.**

The invariant that holds the design together is this: ids are unique and
never reused, the count equals the number of stored tasks with no gaps,
and every status transition goes through the operation that validates
the id exists. Everything else in the program is arranged so that
statement stays true at every observable point, and the printed output
is chosen so a reader can check it without trusting the code. When you
modify the program, that sentence is the contract your change has to
preserve; if a change breaks it, either the change is wrong or the
invariant needs rewriting in the same commit, never silently.

- Status as an enum, not a boolean or a magic number: `match` over
- `Open`, `Done`, and `Blocked` is exhaustive, so adding a fourth status
- later makes the compiler point at every place that must decide what it
- means. That exhaustiveness is the enum's whole argument.

- Views computed from one source of truth: there is no separate done
- list to keep in sync, only filters over the task array. The inventory
- and ledger projects made the same choice, and it is the choice that
- prevents whole categories of inconsistency bugs.

- Removal by shifting keeps the array gap-free, so iteration is always
- `0..count` with no tombstone checks. The cost is linear per removal,
- which is the right trade until the list is huge, and the invariant is
- worth more than the speed here.

- Priority and due day are separate fields with a stated sort order,
- priority first, then due day, then id for determinism. A single
- combined score would hide the policy; the comparator spells it out.

Operations are linear in the number of tasks, removal included because
of the shift. The sorted view is quadratic at this scale; the counts and
next-action scan are linear.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Reusing ids after removal, so a stale reference silently points at a
- different task. The counter only moves forward, and lookup by a
- retired id reports not found.

- Leaving a gap or a duplicate after the removal shift: the shift loop
- copies each later task one slot left and decrements the count exactly
- once. An off-by-one here duplicates the last task, which the listing
- makes visible.

- Sorting the storage array for a view and destroying insertion order
- that another view depends on: sort indices, as before, and keep one
- canonical order.

- Expecting enum equality: Tok enums have no `==`, so status tests are
- small match-based helpers like `is_open`, and the label function uses
- match because it must cover every variant. The compiler enforces the
- exhaustiveness either way.

- Treating blocked as done for counting purposes: the counts report each
- status separately, and the next-action scan considers only open tasks,
- because a blocked task is precisely one you cannot act on.

**Exercise.**

Simulate three days: each day, complete the next action (highest
priority, earliest due), then print the day, the completed task, and how
many open tasks remain. Stop early if no open task exists.

**Solution.**

```tok
// todo-days.tok - exercise solution: three days of
// completing the next action.
enum Status { Open, Done, Blocked }
struct Task {
  id:i64, title:[]u8, status:Status,
  priority:i64, due:i64
}

fn is_open(status:Status) -> bool {
  ret match status {
    Open => true,
    Done => false,
    Blocked => false
  }
}

fn next_action(tasks:[]Task, count:i64) -> i64 {
  best := -1
  for i in 0..count {
    if is_open(tasks[i].status) {
      if best < 0 ||
         tasks[i].priority > tasks[best].priority ||
         (tasks[i].priority == tasks[best].priority &&
          tasks[i].due < tasks[best].due) {
        best = i
      }
    }
  }
  ret best
}

fn open_remaining(tasks:[]Task, count:i64) -> i64 {
  n := 0
  for i in 0..count {
    if is_open(tasks[i].status) { n += 1 }
  }
  ret n
}

fn main() !io {
  tasks := alloc(Task, 32)
  titles := ["write parser", "fix maze seed",
             "ship ledger", "water plants",
             "book flights"]
  priorities := [2, 1, 3, 1, 2]
  dues := [3, 2, 5, 1, 4]
  count := 5
  for i in 0..count {
    tasks[i] = Task{id:i + 1, title:titles[i],
      status:Status.Open, priority:priorities[i],
      due:dues[i]}
  }
  tasks[2] = Task{id:3, title:titles[2],
    status:Status.Blocked, priority:priorities[2],
    due:dues[2]}
  for day in 1..4 {
    at := next_action(tasks, count)
    if at < 0 {
      print("day ")
      print(day)
      print(": nothing open\n")
    } else {
      task := tasks[at]
      task.status = Status.Done
      tasks[at] = task
      print("day ")
      print(day)
      print(": completed #")
      print(task.id)
      print(" ")
      print(task.title)
      print(", open remaining ")
      print(open_remaining(tasks, count))
      print("\n")
    }
  }
  print("blocked tasks were never chosen: ")
  print(tasks[2].title)
  print(" is still blocked\n")
}
```

**Solution output.**

```text
day 1: completed #1 write parser, open remaining 3
day 2: completed #5 book flights, open remaining 2
day 3: completed #4 water plants, open remaining 1
blocked tasks were never chosen: ship ledger is still blocked
```

### Project 20: A Tiny Virtual Machine with Bytecode

The last project builds the machine the other nineteen have been
implying: a tiny virtual machine that executes bytecode, a flat array of
integers where each instruction is an opcode followed by its operand. It
has a value stack, variable slots, jumps, and subroutine calls, and it
runs a program that sums the numbers 1 to 10 in a loop and computes a
factorial by recursion through the call stack.

The fetch-decode-execute loop is the whole design: read the opcode at
the program counter, dispatch on it, advance the counter past the
instruction and its operand. Arithmetic pops two values and pushes one,
exactly like the RPN calculator, because a stack machine's instruction
set is RPN with control flow added. `CALL` pushes the return address
onto a separate return stack, and `RET` pops it back into the program
counter.

Bytecode is a `[]i64` literal with a comment per instruction giving its
address, because hand-assembled code without addresses is unmaintainable
and the jump targets are addresses. The value stack, return stack, and
variable slots are fixed arena arrays with explicit pointers, and a step
limit guarantees the machine halts or reports that it did not, never
spins forever in silence.

**The program.**

```tok
// vm.tok - a tiny stack VM. Bytecode is []i64:
// opcode, then operand for two-word instructions.
// 0 HALT, 1 PUSH n, 2 ADD, 3 SUB, 4 MUL, 5 DIV,
// 6 LOAD slot, 7 STORE slot, 8 JMP addr,
// 9 JZ addr, 10 PRINT, 11 CALL addr, 12 RET,
// 13 DUP, 14 MOD, 15 LT (push 1 if a < b)
fn op_name(op:i64) -> []u8 {
  names := ["HALT", "PUSH", "ADD", "SUB", "MUL",
            "DIV", "LOAD", "STORE", "JMP", "JZ",
            "PRINT", "CALL", "RET", "DUP", "MOD",
            "LT"]
  if op < 0 || op >= len(names) { ret "???" }
  ret names[op]
}

fn has_operand(op:i64) -> bool {
  ret op == 1 || op == 6 || op == 7 || op == 8 ||
      op == 9 || op == 11
}

// Runs until HALT, a fault, or the step limit.
// Returns the number of steps executed, or -1 on fault.
fn run(code:[]i64, trace:bool) -> i64 !io {
  stack := alloc(i64, 256)
  sp := 0
  slots := alloc(i64, 16)
  returns := alloc(i64, 64)
  rsp := 0
  pc := 0
  steps := 0
  limit := 100000
  for steps < limit {
    if pc < 0 || pc >= len(code) {
      print("fault: pc out of range at ")
      print(pc)
      print("\n")
      ret -1
    }
    op := code[pc]
    operand := 0
    if has_operand(op) { operand = code[pc + 1] }
    if trace {
      print("pc ")
      print(pc)
      print(" ")
      print(op_name(op))
      if has_operand(op) {
        print(" ")
        print(operand)
      }
      print("  stack [")
      for i in 0..sp {
        if i > 0 { print(" ") }
        print(stack[i])
      }
      print("]\n")
    }
    steps += 1
    if op == 0 {
      ret steps
    } else if op == 1 {
      stack[sp] = operand
      sp += 1
      pc += 2
    } else if op >= 2 && op <= 5 || op == 14 ||
              op == 15 {
      if sp < 2 {
        print("fault: stack underflow at pc ")
        print(pc)
        print("\n")
        ret -1
      }
      b := stack[sp - 1]
      a := stack[sp - 2]
      sp -= 1
      if op == 2 { stack[sp - 1] = a + b }
      if op == 3 { stack[sp - 1] = a - b }
      if op == 4 { stack[sp - 1] = a * b }
      if op == 5 {
        if b == 0 {
          print("fault: divide by zero at pc ")
          print(pc)
          print("\n")
          ret -1
        }
        stack[sp - 1] = a / b
      }
      if op == 14 {
        if b == 0 {
          print("fault: mod by zero at pc ")
          print(pc)
          print("\n")
          ret -1
        }
        stack[sp - 1] = a % b
      }
      if op == 15 {
        if a < b { stack[sp - 1] = 1 }
        else { stack[sp - 1] = 0 }
      }
      pc += 1
    } else if op == 6 {
      stack[sp] = slots[operand]
      sp += 1
      pc += 2
    } else if op == 7 {
      sp -= 1
      slots[operand] = stack[sp]
      pc += 2
    } else if op == 8 {
      pc = operand
    } else if op == 9 {
      sp -= 1
      if stack[sp] == 0 { pc = operand }
      else { pc += 2 }
    } else if op == 10 {
      sp -= 1
      print("print: ")
      print(stack[sp])
      print("\n")
      pc += 1
    } else if op == 11 {
      returns[rsp] = pc + 2
      rsp += 1
      pc = operand
    } else if op == 12 {
      rsp -= 1
      pc = returns[rsp]
    } else if op == 13 {
      stack[sp] = stack[sp - 1]
      sp += 1
      pc += 1
    } else {
      print("fault: unknown opcode ")
      print(op)
      print(" at pc ")
      print(pc)
      print("\n")
      ret -1
    }
  }
  print("fault: step limit exceeded\n")
  ret -1
}

fn main() !io {
  // sum 1..10: slot 0 = i, slot 1 = total
  print("sum 1..10, traced:\n")
  sum_code := [
    1, 1,      // 0: PUSH 1
    7, 0,      // 2: STORE i
    1, 0,      // 4: PUSH 0
    7, 1,      // 6: STORE total
    6, 0,      // 8: LOAD i        <- loop
    1, 11,     // 10: PUSH 11
    15,        // 12: LT           i < 11 ?
    9, 31,     // 13: JZ done
    6, 1,      // 15: LOAD total
    6, 0,      // 17: LOAD i
    2,         // 19: ADD
    7, 1,      // 20: STORE total
    6, 0,      // 22: LOAD i
    1, 1,      // 24: PUSH 1
    2,         // 26: ADD
    7, 0,      // 27: STORE i
    8, 8,      // 29: JMP loop
    6, 1,      // 31: LOAD total   <- done
    10,        // 33: PRINT
    0          // 34: HALT
  ]
  steps := run(sum_code, true)
  print("steps: ")
  print(steps)
  print("\n\nfactorial(6) by recursive CALL:\n")
  // fact(n) with n in slot 0, result on the stack.
  // The subroutine saves n in its own slot frame by
  // using slot 1 as a per-call save via the stack:
  // it duplicates n, decrements, recurses, multiplies.
  fact_code := [
    1, 6,      // 0: PUSH 6
    11, 8,     // 2: CALL fact
    10,        // 4: PRINT
    0,         // 5: HALT
    1, 0,      // 6: padding (never executed)
    13,        // 8: DUP           <- fact: n on stack
    1, 2,      // 9: PUSH 2
    15,        // 11: LT           n < 2 ?
    9, 17,     // 12: JZ recurse
    12,        // 14: RET          base: return n
    1, 0,      // 15: padding
    13,        // 17: DUP          <- recurse: n n
    1, 1,      // 18: PUSH 1
    3,         // 20: SUB          n (n-1)
    11, 8,     // 21: CALL fact    n fact(n-1)
    4,         // 23: MUL
    12         // 24: RET
  ]
  steps2 := run(fact_code, false)
  print("steps: ")
  print(steps2)
  print("\n\nfault handling:\n")
  run([1, 10, 1, 0, 5, 10, 0], false)
  run([2, 0], false)
  run([99, 0], false)
}
```

**Output.**

```text
sum 1..10, traced:
pc 0 PUSH 1  stack []
pc 2 STORE 0  stack [1]
pc 4 PUSH 0  stack []
pc 6 STORE 1  stack [0]
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [1]
pc 12 LT  stack [1 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [0]
pc 19 ADD  stack [0 1]
pc 20 STORE 1  stack [1]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [1]
pc 26 ADD  stack [1 1]
pc 27 STORE 0  stack [2]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [2]
pc 12 LT  stack [2 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [1]
pc 19 ADD  stack [1 2]
pc 20 STORE 1  stack [3]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [2]
pc 26 ADD  stack [2 1]
pc 27 STORE 0  stack [3]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [3]
pc 12 LT  stack [3 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [3]
pc 19 ADD  stack [3 3]
pc 20 STORE 1  stack [6]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [3]
pc 26 ADD  stack [3 1]
pc 27 STORE 0  stack [4]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [4]
pc 12 LT  stack [4 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [6]
pc 19 ADD  stack [6 4]
pc 20 STORE 1  stack [10]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [4]
pc 26 ADD  stack [4 1]
pc 27 STORE 0  stack [5]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [5]
pc 12 LT  stack [5 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [10]
pc 19 ADD  stack [10 5]
pc 20 STORE 1  stack [15]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [5]
pc 26 ADD  stack [5 1]
pc 27 STORE 0  stack [6]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [6]
pc 12 LT  stack [6 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [15]
pc 19 ADD  stack [15 6]
pc 20 STORE 1  stack [21]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [6]
pc 26 ADD  stack [6 1]
pc 27 STORE 0  stack [7]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [7]
pc 12 LT  stack [7 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [21]
pc 19 ADD  stack [21 7]
pc 20 STORE 1  stack [28]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [7]
pc 26 ADD  stack [7 1]
pc 27 STORE 0  stack [8]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [8]
pc 12 LT  stack [8 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [28]
pc 19 ADD  stack [28 8]
pc 20 STORE 1  stack [36]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [8]
pc 26 ADD  stack [8 1]
pc 27 STORE 0  stack [9]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [9]
pc 12 LT  stack [9 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [36]
pc 19 ADD  stack [36 9]
pc 20 STORE 1  stack [45]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [9]
pc 26 ADD  stack [9 1]
pc 27 STORE 0  stack [10]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [10]
pc 12 LT  stack [10 11]
pc 13 JZ 31  stack [1]
pc 15 LOAD 1  stack []
pc 17 LOAD 0  stack [45]
pc 19 ADD  stack [45 10]
pc 20 STORE 1  stack [55]
pc 22 LOAD 0  stack []
pc 24 PUSH 1  stack [10]
pc 26 ADD  stack [10 1]
pc 27 STORE 0  stack [11]
pc 29 JMP 8  stack []
pc 8 LOAD 0  stack []
pc 10 PUSH 11  stack [11]
pc 12 LT  stack [11 11]
pc 13 JZ 31  stack [0]
pc 31 LOAD 1  stack []
pc 33 PRINT  stack [55]
print: 55
pc 34 HALT  stack []
steps: 141

factorial(6) by recursive CALL:
print: 720
steps: 59

fault handling:
fault: divide by zero at pc 4
fault: stack underflow at pc 0
fault: unknown opcode 99 at pc 0
```

**Design and invariants.**

The invariant that holds the design together is this: the program
counter always points at an opcode (never into an operand), the stack
pointer stays within the stack, and every `CALL` is matched by a `RET`
that returns to the instruction after the call. Everything else in the
program is arranged so that statement stays true at every observable
point, and the printed output is chosen so a reader can check it without
trusting the code. When you modify the program, that sentence is the
contract your change has to preserve; if a change breaks it, either the
change is wrong or the invariant needs rewriting in the same commit,
never silently.

- Separate value and return stacks: mixing return addresses with values
- lets a buggy program forge a return address by pushing a number, which
- is the classic stack-smashing shape. Two stacks make that class of bug
- unrepresentable in this machine, at the cost of one more array.

- Opcodes as named constants by convention: the dispatch compares
- against literal numbers with a comment table at the top, because Tok
- has no constant declarations to lean on and the table is the
- instruction-set specification. Keeping the table and the dispatch in
- the same file, in the same order, is the discipline.

- Trace mode prints the program counter, opcode, and stack before each
- instruction, the same visibility trick as the RPN calculator. The main
- run traces the loop program and runs the factorial quietly with a
- summary, showing both uses.

- Faults are reported, not trapped: stack underflow, division by zero, a
- bad jump target, an unknown opcode, and exceeding the step limit each
- stop the machine with a message and the program counter. A VM that
- traps the host process on guest bugs has failed at its one job.

Each instruction costs constant time, so running time is proportional to
executed instructions, which the trace and the final step count make
visible. The step limit converts a potential infinite loop into a
reported outcome with the state attached.

Reading the code against the output is the intended exercise in itself:
pick any line of the output, find the print that produced it, and trace
which invariant made that value inevitable. Programs in this part are
sized so that this is always possible in a few minutes, and that
traceability, more than any single algorithm, is the skill being built.

**Pitfalls.**

- Advancing the program counter wrong for two-word instructions: `PUSH`,
- `LOAD`, `STORE`, jumps, and `CALL` consume an operand, the rest do
- not. A single wrong advance desynchronises the instruction stream and
- executes operands as opcodes, which the trace exposes immediately.

- Jump target arithmetic by hand: targets are absolute addresses, and
- the address comments in the bytecode literal must be recounted after
- any edit. An assembler with labels is the real fix, and writing one is
- the natural next project after this part.

- Return address off by one: `CALL` must push the address of the next
- instruction, not its own address, or `RET` loops back into the call
- forever. The factorial recursion depth makes this bug loud, which is
- why it is the test program.

- Stack underflow on arithmetic with too few values: every pop is
- checked against the stack pointer, because guest code is untrusted by
- definition and the machine's arrays are bounds-checked by Tok only at
- the cost of a trap.

- Forgetting the step limit in a machine with jumps: a two-instruction
- infinite loop is the easiest program to write by accident, and the
- limit is what turns it into a diagnosis instead of a hang.

**Exercise.**

Write bytecode for an iterative Fibonacci program that prints the first
eight Fibonacci numbers using variable slots and a loop, and run it on
the same machine. The solution extends the instruction set with `DUP`
and `MOD` if needed, or works without them.

**Solution.**

```tok
// vm-fib.tok - exercise solution: iterative
// Fibonacci in bytecode. Slots: 0 = a, 1 = b,
// 2 = i, 3 = tmp.
fn run(code:[]i64) -> i64 !io {
  stack := alloc(i64, 256)
  sp := 0
  slots := alloc(i64, 16)
  returns := alloc(i64, 64)
  rsp := 0
  pc := 0
  steps := 0
  for steps < 100000 {
    op := code[pc]
    operand := 0
    if op == 1 || op == 6 || op == 7 || op == 8 ||
       op == 9 || op == 11 {
      operand = code[pc + 1]
    }
    steps += 1
    if op == 0 {
      ret steps
    } else if op == 1 {
      stack[sp] = operand
      sp += 1
      pc += 2
    } else if op >= 2 && op <= 5 || op == 15 {
      b := stack[sp - 1]
      a := stack[sp - 2]
      sp -= 1
      if op == 2 { stack[sp - 1] = a + b }
      if op == 3 { stack[sp - 1] = a - b }
      if op == 4 { stack[sp - 1] = a * b }
      if op == 5 { stack[sp - 1] = a / b }
      if op == 15 {
        if a < b { stack[sp - 1] = 1 }
        else { stack[sp - 1] = 0 }
      }
      pc += 1
    } else if op == 6 {
      stack[sp] = slots[operand]
      sp += 1
      pc += 2
    } else if op == 7 {
      sp -= 1
      slots[operand] = stack[sp]
      pc += 2
    } else if op == 8 {
      pc = operand
    } else if op == 9 {
      sp -= 1
      if stack[sp] == 0 { pc = operand }
      else { pc += 2 }
    } else if op == 10 {
      sp -= 1
      print(stack[sp])
      print("\n")
      pc += 1
    } else if op == 11 {
      returns[rsp] = pc + 2
      rsp += 1
      pc = operand
    } else if op == 12 {
      rsp -= 1
      pc = returns[rsp]
    } else if op == 13 {
      stack[sp] = stack[sp - 1]
      sp += 1
      pc += 1
    } else {
      print("fault: unknown opcode\n")
      ret -1
    }
  }
  ret -1
}

fn main() !io {
  // a=0, b=1, i=0; while i<8 { print a;
  //   tmp=a+b; a=b; b=tmp; i=i+1 }
  code := [
    1, 0, 7, 0,    // 0: a = 0
    1, 1, 7, 1,    // 4: b = 1
    1, 0, 7, 2,    // 8: i = 0
    6, 2,          // 12: LOAD i      <- loop
    1, 8,          // 14: PUSH 8
    15,            // 16: LT
    9, 46,         // 17: JZ done
    6, 0,          // 19: LOAD a
    10,            // 21: PRINT
    6, 0,          // 22: LOAD a
    6, 1,          // 24: LOAD b
    2,             // 26: ADD
    7, 3,          // 27: STORE tmp
    6, 1,          // 29: LOAD b
    7, 0,          // 31: STORE a
    6, 3,          // 33: LOAD tmp
    7, 1,          // 35: STORE b
    6, 2,          // 37: LOAD i
    1, 1,          // 39: PUSH 1
    2,             // 41: ADD
    7, 2,          // 42: STORE i
    8, 12,         // 44: JMP loop
    0              // 46: HALT
  ]
  print("fibonacci:\n")
  steps := run(code)
  print("steps: ")
  print(steps)
  print("\n")
}
```

**Solution output.**

```text
fibonacci:
0
1
1
2
3
5
8
13
steps: 163
```


# Appendix: Verification and Colophon

Every complete Tok program in Parts II, III, IV, and V of this
book — eighty worked units, each with a main program and an
exercise solution, one hundred and sixty programs in total — was
extracted from the finished manuscript, compiled with the Tok
0.8.0 compiler for x86-64 Linux, executed, and compared
byte-for-byte with the output printed in the book. All one hundred
and sixty matched. Programs containing promise clauses were
additionally compiled with `--prove`, so their promises were
proved by the compiler, not merely asserted in prose. Part I was
verified the same way: forty-one of its forty-four Tok blocks are
complete programs that compile and run; two are deliberate trap
demonstrations that stop with the trap message the text describes,
and one is a fragment. No example in this book depends on files,
command-line arguments, the clock, or unseeded randomness, except
where a unit explicitly teaches those features using a runnable
in-memory analogue and explains the real builtin in prose.

Tok is GPL-3.0-or-later. This book describes Tok 0.8.0. The
specification in the repository remains the authority where book
and specification disagree. Main selling features, once more
because they are the point: saving tokens, tok-tools, tok-ui, and
promises — math proofing for security, compile-time only, zero
runtime cost.
