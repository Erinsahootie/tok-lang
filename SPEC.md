# Tok — language specification

**Tok** is a small systems language designed for an AI author: every
token earns its place, there is one way to do each thing, nothing is
implicit, and the assembly it compiles to is predictable enough to
verify by reading. It compiles to pure assembly for **RISC-V
(RV64IM)** and **x86-64** (GAS, Intel syntax) from the same source.

Name: *tok*, as in token — the unit the language is designed to
spend carefully. Source files end in `.tok`; the compiler is `tokc`.

Learning material: `book/Programming-in-Tok.md` (thorough book
for humans), `book/Tok-for-AI.md` (dense reference for AI
readers), and `wiki/` (GitHub wiki pages). This document is the
formal specification; where the books and this spec disagree,
this spec and the test suites win.

Status markers: **[subset]** = implemented in `tokc.py` today and
covered by tests. **[spec]** = designed here, not yet implemented.
Nothing is silently absent: §11 lists every gap.

**Self-hosting:** the compiler also exists in Tok itself —
`tokc.tok`, bootstrapped by `tokc.py`, with a byte-identical
assembly fixpoint (stage-1 and stage-2 output hash equal; see
README and `tests/run_selfhost.py`). The Tok compiler implements
the same subset, checker and headline optimisations (§10), emits
assembly for both targets, and is assembly-only (no `--elf`; use
clang+ld). It does not do inlining, register allocation or
peephole cleanup — those remain Python-compiler optimisations.

## 1. Goals and non-goals

Goals, in order:

1. **Few tokens, no ceremony.** No headers, no semicolons required,
   no repeated type names, no format strings.
2. **One way to do each thing.** One loop keyword, one conditional
   statement, no `++`/`--`, no ternary, no comma operator.
3. **No undefined behaviour.** Every operation is defined or traps
   with a message. The compiler never exploits UB.
4. **Predictable assembly.** Each construct maps to a fixed
   instruction pattern (§10); output assembly carries the source
   line above each block. Optimisation is on by default and can be
   switched off with `--no-opt` to see the naive mapping.
5. **Effects are visible.** A function that does I/O says `!io` in
   its signature. A pure function cannot secretly print or allocate
   from the arena in a way that matters — allocation is explicit
   at the call site (§7).
6. **Small enough to hold in your head** — the whole language, and
   a compiler one person (or one AI) can read end to end.

Non-goals: garbage collection, a borrow checker, exceptions,
classes/inheritance, macros, operator overloading, implicit
conversions of any kind, a package ecosystem. Interop is via the C
ABI (§9), not via growing the language.

## 2. Lexical rules **[subset]**

- Comments: `//` to end of line. No block comments (one way).
- Identifiers: `[A-Za-z_][A-Za-z0-9_]*`. Keywords: `fn ret if else
  for in break continue true false extern` (`extern` is [spec]).
- Integer literals: decimal or `0x` hex, `_` separators allowed.
  A literal is *untyped* until context gives it a type; it must fit
  that type or compilation fails.
- Char literals: `'a'`, `'\n'` — type `u8`.
- String literals: `"..."` with escapes `\n \t \r \0 \\ \" \'` —
  type `[]u8`, length known at compile time, not NUL-terminated.
- Statements need no terminator; `;` is accepted and ignored.
  Blocks are `{ ... }` and introduce a scope.

## 3. Types **[subset, except where marked]**

| Type | Meaning |
|---|---|
| `i64` `i32` | signed integers, two's complement |
| `u8` | unsigned byte (also char/string element) |
| `bool` | `true` / `false`, stored 0/1 |
| `[]T` | slice: pointer + length, always together |
| `void` | no value (return type only; may be omitted) |
| `f32` `f64` | **[spec]** IEEE floats |
| `ptr T` | **[spec]** raw pointer, for C interop and MMIO |
| `struct` / `enum` | **[spec]** §8 |

Rules:

- **No implicit conversions, ever.** `i64(x)`, `i32(x)`, `u8(x)` are
  explicit conversions (truncate/wrap/sign-extend as the target
  dictates). Binary operators require both operands to have the
  same type. The one exception is an untyped integer literal, which
  adapts to the other operand's type if it fits.
- A slice can never lose its length. There is no bare array pointer
  in safe Tok; that is what `ptr T` [spec] is for, and it is visibly
  unsafe to use.
- `len(xs)` returns `i64`. Indexing requires an `i64` index.

## 4. Expressions **[subset]**

Precedence, low to high: `||`, `&&`, comparison
(`== != < <= > >=`), `+ -`, `* / %`, unary `- !`, indexing `xs[i]`,
calls. Parentheses group. `&&`/`||` short-circuit.

- Arithmetic on `i64`/`i32`/`u8` **wraps** modulo 2ⁿ — defined,
  always, on both targets, optimised or not. Division truncates
  toward zero; `%` takes the dividend's sign. Division or modulo
  by zero **traps**: prints `trap: division by zero`, exits 1.
- Indexing is bounds-checked; out of range (including negative)
  traps with `trap: index out of bounds`, exit 1. The optimiser
  removes a check only when it can prove the index in range
  (literal index into a known-length literal; `xs[i]` inside
  `for i in 0..len(xs)`).
- Array literals `[1, 2, 3]` allocate in the arena and evaluate
  elements left to right. Element type is inferred from the first
  element (integer literals default to `i64`).
- Builtins: `print(x)` / `eprint(x)` for `i64`/`i32`/`u8`/`bool`/
  `[]u8` (no newline added; requires `!io`; on bare metal both go
  to the UART), `len(xs)`, `alloc(T, n)` (§7), `sub(xs, lo, hi)`
  (bounds-checked slice view, same type), the conversion forms
  `i64(x)` etc., and the host builtins (§6.1).

## 5. Statements **[subset]**

```
x := expr            declare (type inferred; literal -> i64)
x = expr             assign (types must match exactly)
x += expr            also -=  *=   (integers; xs[i] += expr too)
if cond { } else if cond { } else { }
for i in lo..hi { }  range, hi exclusive, i is i64
for x in xs { }      slice elements, copied
for cond { }         while-style: same keyword, header says which
break / continue
ret expr  /  ret
expr                 e.g. a call
```

One loop keyword, three headers — the header shape tells you the
iteration kind, so there is no `while`/`do`/`foreach` zoo to choose
from or misremember. There is deliberately **no** `++`: `i += 1`
says exactly when the increment happens.

Shadowing: an inner block may redeclare a name; the same scope may
not. Assignment to an undeclared name is a compile error.

## 6. Functions, globals and effects **[subset]**

Mutable globals are declared at top level with the same `:=` as
locals, initialised in source order before `main`, and visible to
every function (a local or parameter may shadow one):

```
count := 0
buf := alloc(i64, 1024)
fn bump() -> i64 { count += 1; ret count }
```

A global initialiser may use earlier globals and any function, and
runs in an `!io` context. Names starting `__` are reserved for the
runtime. Globals exist because a compiler needs shared tables;
they are the one deliberate piece of shared mutable state, and
they are all visible at the top of the file.

### 6.1 Host builtins **[subset]**

```
readfile(path:[]u8) -> []u8        // empty slice on failure
writefile(path:[]u8, data:[]u8) -> bool
nargs() -> i64                     // including program name
arg(n:i64) -> []u8                 // empty slice out of range
exit(code:i64)                     // never returns
```

All require `!io`. On x86-64 Linux they are direct syscalls
(openat/read/write/close, argv from the initial stack). On
bare-metal RISC-V there is no filesystem or argv, so the defined
behaviour is failure: `readfile`/`arg` return an empty slice,
`writefile` returns `false`, `nargs()` returns 0. That is why the
self-hosted compiler runs natively and its RISC-V build, run in
risky, prints usage and exits 2.

```
fn name(a:i64, xs:[]u8) -> i64 !io {
  ret a + len(xs)
}
```

- Return type omitted means `void`. A non-void function that can
  reach its end without `ret` is a compile error.
- `!io` is the only effect in the subset. `print` requires it, and
  calling a `!io` function requires the caller to declare it too —
  the effect propagates visibly up the call chain. [spec] adds
  `!alloc` and user-defined effect names using the same syntax.
- Recursion is allowed. A call in `ret` position is a **tail call**
  in optimised builds: constant stack however deep the recursion.
- Arguments are passed in registers (RISC-V `a0`–`a7`, x86-64
  `rdi rsi rdx rcx r8 r9`; a slice takes two). The subset rejects
  functions needing more argument registers than the target has —
  honestly, at compile time, rather than spilling silently.
- `main` takes no arguments, returns `void`/`i64`/`i32`; the value
  is the process exit code (low byte).

## 7. Memory: arenas **[subset, simplified]**

No GC, no borrow checker, no per-object free. Allocation is from a
bump arena:

```
buf := alloc(u8, 256)     // []u8, zero-filled by fresh arena pages
xs  := alloc(i64, n)      // []i64
```

In the subset there is one global arena (64 MiB of BSS; the stack
is 16 MiB — a compiler compiling itself needs both); allocation
is 16-byte aligned, never freed, and exhaustion traps with
`trap: arena exhausted`. Array literals allocate here too. Strings
live in read-only data and must not be written through.

[spec] generalises this to named arenas with lifetimes:

```
a := arena(1<<20)
xs := a.alloc(i64, 3)
defer a.free()        // whole arena freed at scope exit
```

Ownership stays simple: a value has one owner, assignment of a slice
copies the (ptr, len) pair, and the arena's lifetime is the memory's
lifetime. That is the whole memory model — most systems code
(a compiler pass, a request, a frame) already works this way.

## 8. Structs, enums, errors **[spec]**

Designed, not in the subset:

```
struct Point { x:i64, y:i64 }
enum Shape { Dot, Circle(r:i64), Box(w:i64, h:i64) }
fn area(s:Shape) -> i64 {
  match s {
    Dot => ret 0
    Circle(r) => ret 3 * r * r
    Box(w,h) => ret w * h
  }
}
```

`match` must be exhaustive. Errors are values: `!T` is "T or an
error code", `x := f()?` propagates. No exceptions, no unwinding —
a trap is for bugs (bounds, div-zero, arena), an error value is for
expected failure. The subset has traps only.

## 9. C interop **[spec]**

```
extern fn write(fd:i32, buf:ptr u8, n:i64) -> i64 !io
```

Tok uses the platform C calling convention on both targets, so an
`extern fn` is a direct call and a Tok function can be called from
C. Slices cross the boundary as (ptr, len) pairs, which C sees as
two arguments. This is how Tok gets C's fifty years of libraries
without importing C's language.

## 10. Assembly mapping guarantees

Both targets, optimised or not:

- Source lines appear as comments above the code they produced.
  Optimisations that remove code say so in a comment
  (`# bounds check proven, omitted`, `# strength: *8 as shift`).
- Scalars live in the primary register (`a0` / `rax`) during
  expression evaluation; a slice is (ptr, len) in (`a0`,`a1`) /
  (`rax`,`rdx`). `i32` is sign-extended, `u8` zero-extended,
  `bool` is 0/1 — one representation, no surprises.
- With `--no-opt`: every local has a frame slot in source order,
  expressions use an explicit push/pop stack, every bounds check
  is present. This is the reference mapping — boring on purpose.
- With optimisation (default): constant folding, dead-code and
  dead-function elimination, small pure-function inlining, strength
  reduction (×2ⁿ → shift; u8 ÷/%2ⁿ → shift/mask), provable
  bounds-check elimination, register allocation for scalar locals
  and loop variables (callee-saved `s1`–`s6` / `rbx,r12`–`r15`),
  tail calls, and peephole cleanup (push/pop pairs, self-moves,
  jumps to the next label). Defined behaviour is never traded for
  speed: a folded expression traps exactly when the unfolded one
  would, and an identity rule never deletes a trapping subexpression.
  The self-hosted compiler (`tokc.tok`) implements the same list
  minus inlining, register allocation and peephole; its locals are
  frame slots, so its output is correct and deterministic (that is
  what makes the bootstrap fixpoint byte-identical) but slower
  than the Python compiler's on hot loops.
- Runtime: RISC-V output is a bare-metal ELF for risky
  (`--system`): entry at `0x80000000`, UART at `0x10000000`, halt
  via `ebreak` with `a0=0xdead`, exit code in `a1`. x86-64 output
  is a static Linux ELF: `_start`, `write` syscall for print,
  `exit` syscall. No libc on either target.

Measured on `examples/bench.tok` (sum over a 1024-element slice,
200 000 rounds; same source, same output):

| | unoptimised | optimised | ratio |
|---|---|---|---|
| x86-64 native wall time | 0.583 s | 0.131 s | **4.5×** |
| risky instructions retired (2 000-round variant) | 77 915 155 | 20 528 815 | **3.8× fewer** |

## 11. Deliberately left out, and subset gaps

Left out of the *language*: `++`/`--`, ternary, comma operator,
implicit conversions, header files, macros, operator overloading,
classes, exceptions, GC, borrow checker, `goto`, fallthrough
switch, format strings. Each omission removes a choice an author
could make inconsistently and a class of bugs that comes with it.

In the spec but **not yet in the subset**: floats, `ptr T`, structs,
enums/`match`, error values, named arenas with free, `extern fn`,
shifts `<<`/`>>`, bitwise `& | ^`, nested slices (`[][]u8`),
more than 6 (x86-64) / 8 (RISC-V) argument registers, string
interpolation, modules/imports. The subset is one file,
integer/bool/slice only — enough to write real programs and a
compiler for itself (see `examples/` and `tokc.tok`), not yet
enough to write a kernel.

## 12. Token comparison

Same program — sum a slice, print it — in Tok, C, and Rust.
Counted mechanically (characters; tokens ≈ words + symbols):

Tok (129 chars, 58 tokens):
```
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

C (287 chars, 111 tokens): needs two headers, `size_t` length passed
separately from the pointer, a format string, and a cast.
Rust (142 chars, 62 tokens): close to Tok — Rust is already terse
here; Tok's edge is `:=` inference, no `let mut`, no `&`/`&[...]`
borrow ceremony, and `print` knowing its argument's type.

Tok is ~2.2× fewer characters than C and slightly fewer than Rust
on this program, while keeping C's predictability and dropping
both languages' implicit-conversion and (for C) UB hazards. The
honest caveat from the design discussion stands: terse and uniform
is optimised for an AI author; descriptive names and cheap comments
are the concession to human readers, and they cost tokens on purpose.
