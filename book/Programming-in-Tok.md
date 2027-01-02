# Programming in Tok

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
| `x86_64` (alias `x86_64-linux`) | **Proven** — x86-64 Linux ELF, static/no-libc unless `extern fn`; runs natively, incl. on the reference machine. Both compilers. | `python3 tokc.py examples/hello.tok --target x86_64 --exe -o hello` then `./hello.elf` |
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
~/workspace/risky-riscv-emulator/target/release/rv64-emu \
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
