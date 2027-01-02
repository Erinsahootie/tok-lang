# Tok — language specification

**Tok** is a small systems language designed for an AI author: every
token earns its place, there is one way to do each thing, nothing is
implicit, and the assembly it compiles to is predictable enough to
verify by reading. It compiles the same source to pure assembly
for five targets (matrix below): **RISC-V (RV64IM)** bare-metal,
**x86-64 Linux**, **x86-64 Windows**, and **x86-64/arm64 macOS**
(x86-64 assembly is GAS, Intel syntax).

The main selling features are **saving tokens** (this spec),
**tok-tools** (25 token-saving AI tools written in Tok + a 28-tool
MCP server), **tok-ui** (token-lean UI framework in Tok: one source
to HTML+CSS, native scene, and a shared draw list), and
**promises** — math proofing for security (§6.4, phases 1-4:
parsed by both compilers, proved under `--prove`).

Name: *tok*, as in token — the unit the language is designed to
spend carefully. Source files end in `.tok`; the compiler is `tokc`.

Learning material: `book/Programming-in-Tok.md` (thorough book
for humans), `book/Tok-for-AI.md` (dense reference for AI
readers), and `wiki/` (GitHub wiki pages). This document is the
formal specification; where the books and this spec disagree,
this spec and the test suites win.

Targets (`--target NAME`; `--exe` builds an executable, `--elf`
kept as an alias; assembly-only is the default):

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
written. Honest status: `riscv64`, `x86_64` (Linux) and
`riscv64-linux` (bundled emulator; QEMU/hardware proof owed)
are proven by running; the Windows and macOS targets are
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

Status markers: **[subset]** = implemented in `tokc.py` today and
covered by tests. **[spec]** = designed here, not yet implemented.
Nothing is silently absent: §11 lists every gap.

**Self-hosting:** the compiler also exists in Tok itself —
`tokc.tok`, bootstrapped by `tokc.py`, with a byte-identical
assembly fixpoint (stage-1 and stage-2 output hash equal; see
README and `tests/run_selfhost.py`). The Tok compiler implements
the same subset, checker and headline optimisations (§10), emits
assembly for every target including `arm64-macos`, and
byte-identical `.wasm` for `wasm` (docs/WASM.md) — and is
assembly-only
(no `--exe`/`--elf`; use clang+ld, lld-link for Windows,
ld64.lld/Xcode clang for macOS). It does inlining, register allocation and peephole cleanup,
toward `tokc.py` parity.

## 1. Goals and non-goals

Twin goals, in order:

1. **Fewest tokens, no ceremony.** No headers, no semicolons required,
   no repeated type names, no format strings. Every feature must
   justify its tokens: shortest unambiguous syntax, inference where
   it does not hurt readability or correctness, no boilerplate.
2. **Fastest compiled code.** Zero-cost abstractions, no hidden
   runtime or GC, arena allocation, bounds-check elision where
   provable, inlining, register allocation, strength reduction,
   tail calls where safe. Evidence, not adjectives: `bench/`
   runs the same programs in Tok and C (`clang -O2`) and reports
   tokens-to-write beside seconds-to-run (see README). Tok does
   not beat clang -O2 across the board yet — vectorisation is
   AVX2 4-lane (runtime dispatch) / SSE2 2-lane for proven
   idioms only (below);
   f64 locals/temps now live in float registers (below), which
   brought the float kernels to parity in `bench/` — and the
   table says so.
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
  for in break continue true false extern export struct enum match
  promise ensures invariant`.
- Integer literals: decimal or `0x` hex, `_` separators allowed
  (also in float literals, including before the `.`/`e`:
  `1_000.5`, `1_.5`, `1_e5`). At least one hex digit must
  follow `0x` — `0x` and `0x_` are compile errors, never 0.
  A literal is *untyped* until context gives it a type; it must fit
  that type or compilation fails. Decimal magnitude is capped at
  2⁶³ (so `-9223372036854775808` lexes); a larger decimal literal
  is a compile error, never a silent wrap. Bare
  `9223372036854775808` fits no integer type and is rejected
  wherever it lands (declaration, `print`, binary op, …); only
  negated, or inside an explicit conversion such as
  `i64(9223372036854775808)`, is it accepted. Hex is the one
  exception (2026-12-22): a hex literal is a 64-bit
  pattern, up to `0xffffffffffffffff`, and its value is that
  pattern read as signed `i64` — `0xffffffffffffffff` is `-1`,
  `0x8000000000000000` is `-9223372036854775808` (negating it
  overflows and is rejected), `0xffffffff` is `4294967295`.
  Narrow contexts range-check that signed value, so
  `0xffffffff` does not fit `i32`; write `i32(0xffffffff)` to
  wrap explicitly. There are no binary literals, so hex is the
  only bit-pattern spelling.
- Char literals: `'a'`, `'\n'` — type `u8`, exactly one byte
  (`'é'` is two UTF-8 bytes and an error; write the string `"é"`).
  Identifiers and digits are ASCII only. Source is bytes:
  non-ASCII text in strings/comments is UTF-8 bytes (`len`
  counts bytes), and a raw non-UTF-8 byte there round-trips
  unchanged in both compilers.
- String literals: `"..."` with escapes `\n \t \r \0 \\ \" \'` —
  type `[]u8`, length known at compile time, not NUL-terminated.
- Statements need no terminator; `;` is accepted and ignored.
  Blocks are `{ ... }` and introduce a scope.
- A trailing comma is allowed in every comma-separated list:
  function/closure/fn-type parameters, call arguments (direct,
  indirect, variant payload, `alloc(T, n,)`), array elements,
  struct-literal fields, struct/enum declarations and match
  arms — `f(a, b,)`, `[1, 2,]`, `P{x:1,}`. A leading or doubled
  comma is still a compile error.

## 3. Types **[subset, except where marked]**

| Type | Meaning |
|---|---|
| `i64` `i32` | signed integers, two's complement |
| `u8` | unsigned byte (also char/string element) |
| `bool` | `true` / `false`, stored 0/1 |
| `[]T` | slice: pointer + length, always together; T may itself be a slice (`[][]u8` string table, any depth) |
| `fn(T,…) -> R` / `fn(T) !io` | fn value (closure): code + env fat pointer, §6.3 |
| `void` | no value (return type only; may be omitted) |
| `f32` `f64` | **[spec]** IEEE floats |
| `ptr T` | **[spec]** raw pointer, for C interop and MMIO |
| `struct Name { … }` / `enum Name { … }` | declared aggregate types, §8 |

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
- Fn types are **strictly invariant**: parameter types, return
  type and effect must match exactly. A pure fn value cannot go
  where `fn(…) !io` is expected and vice versa — no implicit
  effect widening in either direction (§6.3).

## 4. Expressions **[subset]**

Precedence, low to high: `||`, `&&`, comparison
(`== != < <= > >=`), `|`, `^`, `&`, `<< >>`, `+ -`, `* / %`,
unary `- ! ~`, indexing `xs[i]`, calls. Parentheses group.
`&&`/`||` short-circuit. This is Rust-like, not C-like: bitwise
binds tighter than comparison, so `x & 0xff == 0` is
`(x & 0xff) == 0`, and shift sits below `+ -`, so `a << 1 + 2`
is `a << (1 + 2)`. Single `&`/`|` are bitwise; `&&`/`||` are
the short-circuit logical operators on `bool`.

- Arithmetic on `i64`/`i32`/`u8` **wraps** modulo 2ⁿ — defined,
  always, on every target, optimised or not (including narrow
  declarations, compound assignment, arguments, returns and slice
  elements: `x := u8(200); x += 100` is 44 in every mode).
  Division truncates toward zero; `%` takes the dividend's sign.
  Division or modulo by zero **traps**: prints
  `trap: division by zero`, exits 1. `i64` minimum `/ -1` wraps
  to `i64` minimum and `% -1` is 0 on every target (x86-64
  special-cases it; `idiv` would otherwise raise SIGFPE).
- Bitwise `& | ^`, unary `~`, and shifts `<< >>` are
  **i64-only** (the SWAR width): both operands must be `i64`
  (untyped literals adapt); `f64`/`i32`/`u8`/`bool` operands
  are compile errors — convert explicitly, `i64(x) & 0xff`.
  `>>` is arithmetic (sign-extending). The shift count is
  **masked to 6 bits** (`count & 63`) on every target, exactly
  as the hardware does: `1 << 64` is 1, `8 >> -1` is
  `8 >> 63`. No trap, no undefined behaviour. Compound forms
  `&= |= ^= <<= >>=` assign in place (variable, `xs[i]`, or
  struct field), also i64-only. The optimiser constant-folds
  bitwise/shift expressions, applies identities that keep
  evaluation of the other side (`x & -1`, `x | 0`, `x ^ 0`,
  `x << 0`, `~~x`), and vectorises proven i64 `& | ^`
  elementwise maps (`pand`/`por`/`pxor`, AVX2 `vpand`/`vpor`/
  `vpxor` when dispatched, §10); shifts
  stay scalar.
- An untyped literal adapting to a narrow type must fit it,
  including negated literals and literals in binary operations:
  `ret -1` from a `u8` function and `x + 300` on a `u8` are
  compile errors; write `u8(300)` to wrap explicitly. That
  explicit conversion is the one place a literal wraps:
  `u8(300)` is 44 by design, because the conversion is written
  out. A unary-minus chain is range-checked at its true signed
  value, so `ret --300` from a `u8` function is the same error
  as `ret 300` (and `ret --1` is fine: it is 1).
- **Slice equality**: `a == b` / `a != b` on two slices of the
  same scalar element type (`i64`/`i32`/`u8`/`bool`/`f64`, so
  strings compare directly: `"tok" == name`). Lengths must
  match, then elements compare pairwise, stopping at the first
  mismatch — it is a loop, and costs like one. Both operands
  are evaluated left to right before comparing. `f64`
  elements use IEEE equality: a slice containing NaN is
  unequal to everything, itself included, and `-0.0` equals
  `0.0`. Empty slices are equal whatever their pointers.
  Ordering (`<` etc.) and arithmetic on slices are compile
  errors, as is equality on slices of structs/enums/fn values
  or of slices (`[][]u8 == [][]u8` — aggregates have padding
  and nested values, fn values have no equality; compare
  fields/elements in a loop, inner slices compare as usual).
- Indexing is bounds-checked; out of range (including negative)
  traps with `trap: index out of bounds`, exit 1. The optimiser
  removes a check only when it can prove the index in range
  (literal index into a known-length literal; `xs[i]` inside
  `for i in 0..len(xs)`).
- Array literals `[1, 2, 3]` allocate in the arena and evaluate
  elements left to right. Element type is inferred from the first
  element (integer literals default to `i64`); later elements must
  match or adapt, so `[1, 2]` is `[]i64` even where `[]u8` is
  expected. The **empty literal `[]` is context-typed**: it takes
  the slice type its context expects — argument (`f([])`), `ret`,
  assignment (variable, `xs[i]`, `p.field`), struct-literal field,
  enum/`ok` payload, array element (`[[], [1]]`, a leading empty
  row taking its type from a sibling row, and `f([[], []])` for
  `[][]T`), match arm (from the expected type or an earlier arm),
  and the other operand of `==`/`!=` (`xs == []`, `"" == []`).
  It is exactly `alloc(T, 0)` for that `T`: length 0, indexing
  traps, empty slices compare equal whatever their pointers.
  With no slice context — `x := []`, `len([])`, `print([])`,
  `for x in []`, `[] == []` — it remains a compile error
  (`empty array literal has no element type here …`); write
  `alloc(T, 0)` there. See `examples/empty-slices.tok`.
- **Nested slices**: `[][]T` at any depth — `["ada", "grace"]`
  is a `[][]u8` string table, `[[1, 2], [3, 4, 5]]` a matrix
  whose rows may differ in length. An inner slice is an ordinary
  16-byte `(ptr, len)` element (stride 16, alignment 8), copied
  by value on index/`for`-in/assignment while the storage behind
  it is shared, so `ys := xs; ys[0] = "z"` reseats a row for
  both, and `xs[0][0] = 'A'` writes through to shared bytes
  (never through a string literal — §7). Everything a slice can
  do, a nested slice can: parameter/return (two registers),
  global, struct field, enum/`!T` payload (`![][]u8`), closure
  capture, `len`, `sub`, `addr(xs[i])`, bounds-checked indexing
  at every level. `alloc([]u8, n)` builds a table at runtime;
  fresh elements are empty slices. `[]!T` remains rejected at
  every depth. See `examples/nested-slices.tok`.
- Builtins: `print(x)` / `eprint(x)` for `i64`/`i32`/`u8`/`bool`/
  `[]u8` (no newline added; requires `!io`; on bare metal both go
  to the UART), `len(xs)`, `alloc(T, n)` (§7), `sub(xs, lo, hi)`
  (bounds-checked slice view, same type), `addr(x)` (address of a slice, struct/enum,
  field or element as `i64`, for C interop §9), the conversion forms
  `i64(x)` etc., the math builtins (§8, Floats), and the host
  builtins (§6.1).

## 5. Statements **[subset]**

```
x := expr            declare (type inferred; literal -> i64)
x = expr             assign (types must match exactly)
x += expr            also -=  *=  /=  %=   (numbers; %= is
                     integers only, bitwise &= |= ^= <<= >>=
                     is i64 only; xs[i] += expr,
                     p.field += expr too)
match e { A(n) => { }, _ => { } }   statement form, §8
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

Dead code is accepted, never an error: statements after a `ret`,
and after a statement `match` whose arms all `ret` (§8), compile
fine and simply never execute.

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

All require `!io`. `exit(code)` needs no trailing `ret` after it
in a `void` function (including `void` main): it terminates the
process with `code`'s low byte as the exit code. The
return-checker does not treat `exit` as returning, though, so a
non-void function ending in `exit(...)` still needs an explicit
`ret` after it to compile. On x86-64 Linux they are direct syscalls
(openat/read/write/close, argv from the initial stack). On
Windows they are Win32 console/file I/O (`GetStdHandle`/
`WriteFile`/`CreateFileA`, …) with simple command-line parsing
for `nargs`/`arg`, no CRT, custom entry; on macOS (x86-64 and
arm64) they are libSystem calls (`write`/`exit`/stdio file I/O)
behind a `_main` entry. Windows/macOS host behaviour is
implemented and cross-assembled+linked in the Linux sandbox, not
yet run on real Windows/a real Mac. On
bare-metal RISC-V there is no filesystem or argv, so the defined
behaviour is failure: `readfile`/`arg` return an empty slice,
`writefile` returns `false`, `nargs()` returns 0. That is why the
self-hosted compiler runs natively and its RISC-V build, run in
risky, prints usage and exits 2.

### 6.2 Modules: `use "file.tok"` **[subset]**

A program may span files. Leading `use` lines include another
file's declarations:

```
use "math.tok"
use "text.tok"
fn main() !io { banner(4) }
```

- One namespace: included functions/structs/enums/globals are
  visible exactly as if written in the main file (name clashes
  are the usual duplicate-declaration error). No visibility
  modifiers, no qualified names — fewest tokens, one way.
- Paths resolve relative to the importing file. Include-once:
  diamond imports (`main` uses `a` and `b`, both use `c`) include
  `c` once. Cycles are a compile error naming the cycle.
- Only the leading block (blank/comment/`use` lines) is scanned;
  a `use` after other code is a parse error.
- Both compilers implement it identically (`examples/modules/`).
  Token cost: `use "math.tok"` — 2 tokens, vs Rust `mod math;`
  + `use crate::math::*;` or C `#include "math.h"` plus a header
  to maintain.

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
  `rdi rsi rdx rcx r8 r9`; a slice takes two; a struct/enum of
  ≤16 bytes takes two, larger takes one hidden pointer to a
  caller copy, and a >16-byte return takes a hidden sret
  pointer first — §8). Tok functions needing more argument
  registers than the target has are rejected at compile time —
  checked for every function before optimisation, so dead or
  inlined over-budget functions cannot compile in one mode
  only — rather than spilling silently; `extern fn` (§9)
  follows the C ABI and spills extra arguments to the stack,
  up to 16 argument slots.
- `main` takes no arguments, returns `void`/`i64`/`i32`; the
  process exit code is the low byte of the returned value
  (`ret 300` exits 44, `ret -1` exits 255). A `void` main exits
  0 — whether it falls off the end or returns early with a bare
  `ret`.

### 6.3 Closures / fn values **[subset]**

A fn value is a fat pointer `(code, env)`, 16 bytes like a
slice, two argument registers wherever it travels (parameter,
return, struct field, enum/`!T` payload, slice element —
`alloc(fn(i64) -> i64, n)` included — global, local):

```
struct Button { label: []u8, on_click: fn(i64) !io }
fn apply(xs: []i64, cb: fn(i64) -> i64) -> i64 { … }
apply(xs, twice)                 // top-level fn by name
apply(xs, fn(x) { ret x * x })   // shorthand, context-typed
f := fn(x: i64) -> i64 { ret x + k }
btn.on_click(5)                  // field call
handlers[i](x)                   // index/return-value call
```

- **Inline closures** `fn(params) -> R !io { body }` capture
  enclosing locals/parameters **by value** into an arena env
  struct (natural alignment, struct layout §8, first-reference
  order). Non-capturing closures allocate nothing: env is 0.
  A top-level fn used as a value goes through a generated
  wrapper thunk with env 0; direct calls are unchanged.
  Builtins and `extern fn`s cannot be fn values — wrap them in
  a Tok fn.
- **Captures are read-only** inside the closure: assignment,
  compound assignment, or redeclaring a captured name (decl,
  loop variable, match binding) is a compile error. Shared
  mutable state goes through a captured slice (the slice header
  is copied, the elements are shared) or a global. Globals are
  never captured; they are read/written directly at call time.
  Capture types may be any value type: scalars, `f64`, slices,
  structs, enums, `!T`, other fn values. Nested closures capture
  from the enclosing closure the same way.
- **Context-typed shorthand** (v1): where an expected `fn(…)`
  type is known — argument, assignment, return, struct field,
  enum/`!T` payload, array element after the first, match arm
  after an earlier arm — parameter types, return type and
  effect may be omitted and are taken from the context:
  `fn(x) { ret x * x }`. An explicitly written signature that
  disagrees with the context is an invariant-type error.
  Without a context, untyped parameters are a compile error;
  omitted return/effect default to `void`/pure.
- **Effects are invariant** (§3): calling an `!io` fn value
  requires the caller to declare `!io`; a closure body's effect
  is its own and does not inherit the enclosing function's.
- **No fn equality**: `==`/`!=` (and every other operator,
  `match`, `print`, indexing, `len`, `sub`, for-in) on a fn
  value is a compile error. Compare a tag or handle instead.
- **No self-recursion in v1**: `f := fn(…) { … f(…) … }` where
  `f` is not already an outer variable/function is a compile
  error. Use a top-level fn, or pass the fn value to itself as
  an argument. Assigning a closure to an existing variable
  captures that variable's *previous* value.
- **Lifetime is the arena's**: the env struct lives in the
  arena like slice storage; `arena_reset` past its creation
  dangles it exactly like a slice (§7). There is no GC and no
  per-closure free.
- **Register budget**: an indirect call reserves one register
  for the hidden env pointer (first argument word, after any
  sret pointer), so `fn(i64,i64,i64,i64,i64,i64) -> i64` needs
  7 argument registers and is a compile error on x86-64
  (6-register subset), legal on RISC-V/arm64 (8). The check
  runs before optimisation in both modes.
- **C boundary**: fn values are banned from `extern fn` and
  `export fn` signatures, nested or not — there is no C ABI for
  a closure (§9). The handle pattern: pass an `i64` index into
  a table (slice) of fn values and `extern`/`export` a dispatch
  function that looks the index up and calls it.
- **Optimiser**: devirtualisation of a provably-known fn value
  and indirect tail calls are deferred; a known fn value still
  calls through its wrapper/indirect path. Opt and `--no-opt`
  agree (differential suite). The vectoriser is untouched.
- **Wasm**: the code word is the wasm function index; one
  funcref table + element segment put function *i* at index
  *i*, and indirect calls are `call_indirect` with signature
  `(sret?, env, args…)`. Both compilers emit byte-identical
  modules, closures included (`docs/WASM.md`).

### 6.4 Promises: math proofing for security **[subset — phases 1-4]**

A function may state a security/correctness promise on its
signature, and a checker proves it mathematically **before the
code runs** (Rattle-style; the maintainer 2026-12-29; full design in
`docs/PROOF.md`):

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

- `promise` (precondition): what the caller must guarantee.
  `ensures` (postcondition): what the function guarantees back;
  `ret` names the return value, and params in `ensures` mean
  their **entry** values. `invariant` on a struct (one clause,
  after the fields, over bare field names) states what always
  holds of that struct; `invariant` on a loop states what holds
  at every loop head. All are ordinary Tok boolean expressions
  — one way, token-lean, no proof scripts.
  `promise`/`ensures`/`decreases`/`invariant` are reserved
  keywords, parsed by **both** `tokc.py` and `tokc.tok`; fn
  clauses come after the effect and before the body, each at
  most once; `extern fn` cannot carry clauses. `decreases
  <expr>` (phase 4) states a termination measure; a loop
  invariant may carry one too:
  `for cond invariant F decreases E { ... }`.
- Clauses/invariants are **always shape-validated**, with or
  without `--prove`: the fn must be pure (non-`!io`), params
  and return are `i64`, `[]i64`, a struct whose fields are
  `i64`/`[]i64`, or `!T` of any of those, `ensures` is
  required if `promise` or `decreases` is present,
  clause variables are the params (plus `ret` in `ensures`),
  invariants typecheck in scope (loop var + locals; ghost
  `seen`/`count` only in a for-slice invariant; bare fields in
  a struct invariant), and everything stays in the linear
  subset. Clause atoms include `p.field`, `ret.field`,
  `sum(xs)`, `len(xs)`, `sum(p.balances)`, and `each(xs)` as a
  top-level conjunct comparison (`each(xs) >= 0` — every
  element satisfies it), and for a `!T` variable `ok(x)` as a
  boolean predicate and `err(x)` as its i64 error code
  (`ret` itself is the payload; the idiom is
  `(ok(ret) && ret >= 0) || (!ok(ret) && err(ret) == 1)`). `sum`/`each` are promise-only: using
  them in ordinary code is a checker error unless a user fn of
  that name shadows the builtin there (clauses always mean the
  builtin); `len` is the ordinary builtin.
- Under `--prove` (both compilers, before codegen), the checker
  proves, for **every** input satisfying `promise` (and the
  struct invariant of struct params, assumed on entry), every
  path through the body satisfies `ensures` and the struct
  invariant of a struct return — the latter on every `ret`
  path **even if the fn has no clauses**. Loop invariants are
  proved by initiation + preservation + exit facts; in a
  for-slice invariant `seen` is the sum of elements iterated
  so far and `count` the number iterated (exit:
  `seen == sum(xs)`, `count == len(xs)`). For-range/for-slice
  terminate by construction when bounds/slice are not mutated
  (mutation inside a proved loop is rejected); **for-cond is
  partial correctness only without a `decreases` measure**
  (phase 4, below). A loop without an invariant in a proved
  fn is rejected honestly.
  Phase 3, also under `--prove`: a proved fn may **call**
  another proved fn as the whole right-hand side of a
  declaration, assignment, or `ret` — the callee's `promise`
  (and struct-arg invariants) are proved at the call site and
  its `ensures` assumed; calls to unproved fns are rejected;
  recursion is partial correctness only without `decreases`,
  like for-cond. **Element reads
  and mutation** `xs[i]` / `xs[i] += v` are proved with
  bounds `0 <= i < len(xs)`, `sum` updated by the delta, and
  `each` bounds kept or weakened by the delta. **Division
  and modulo** in the body prove the divisor nonzero and not
  the `i64lo / -1` overflow case; a constant divisor is exact
  (`a == c*q + r`), a variable divisor contributes the sign
  facts that are provable. **`!T`** bodies use `ok(v)` /
  `err(c)`, `x := f(a)?` propagation, and `match` on
  `Ok`/`Err`; a `!struct` invariant is assumed/proved on the
  ok path only. Phase 4, also under `--prove`, is the
  finishing phase: **termination** — a `decreases` measure
  proved nonnegative on entry and strictly decreasing at
  every recursive/mutual-recursive call (the callee must
  carry `decreases` too), and `invariant F decreases E` on
  for-cond loops; with `decreases`, total correctness is
  claimed, without it partial correctness as before.
  **`break`/`continue`/`ret`** inside a proved loop (break
  exits with invariant + path facts, continue re-proves the
  invariant and measure, ret proves `ensures` on that path).
  **Nested proved-fn calls** inside i64 expressions
  (i64-returning, non-mutating, single-arm ensures only;
  anything else binds first). **Nonlinear multiplication**
  `x * y` as a product atom with sound linear facts when
  each factor's sign or constant bounds are provable (a
  square always), overflow obligation included; truly
  unbounded `x * y` is rejected honestly, not approximated.
  **Division/modulo and element reads inside clauses**, side
  goals (nonzero divisor, index bounds) proved from context,
  conjuncts assumed left to right — write the guard first:
  `b != 0 && a / b >= 0`. Every runtime intermediate is also
  proved inside i64 range (Tok wraps on overflow, so a proof
  without overflow-freedom would lie). Arithmetic is linear
  (exact Fourier–Motzkin) plus the product/division atoms
  above; this is not SMT-grade nonlinear. An unprovable
  promise is an error, with a counterexample when one is
  findable (i64 fns, including division and local
  array-literal mutation bodies). Without
  `--prove` the proof is not run — shape validation above
  still is, and ordinary code using invariant syntax compiles
  and runs unchanged.
- Checking is compile-time only: **zero runtime cost**; emitted
  assembly is identical modulo source comments, and
  `sum`/`each`/`seen`/`count` never reach codegen. A proof
  proves the promise written, nothing else — not key
  management, governance, or whether the promise captured what
  you wanted.
- **Status, honestly:** phases 1-4 have landed in both
  compilers (above; phase 4 is the finishing phase), on top
  of the phase 0 standalone checker `proof/tokprove.py`
  (pure-i64 subset, phase-4 parity for decreases/nonlinear/
  clause division; its `--strip` removes invariant and
  decreases clauses too) and `proof/examples/ledger.tok`.
  Remaining bounds: `!io` fns cannot carry promises, no f64
  promises, nonlinear is the linearizable subset only.

## 7. Memory: arenas **[subset, simplified]**

No GC, no borrow checker, no per-object free. Allocation is from a
bump arena:

```
buf := alloc(u8, 256)     // []u8, zero-filled by fresh arena pages
xs  := alloc(i64, n)      // []i64
```

In the subset there is one global arena (64 MiB of BSS by
default; the stack is 16 MiB — a compiler compiling itself
needs both); allocation is 16-byte aligned and exhaustion traps
with `trap: arena exhausted`. Array literals allocate here too.
Strings live in read-only data and must not be written through.

`--arena-mib N` (both compilers, all targets, `--lib`
included) sizes the arena at compile time: `N` MiB of BSS,
default 64, range 1..4096; anything else (missing, non-numeric,
out of range) is a usage error, exit 2. It changes only the
emitted arena reservation (`__arena: .skip N*1048576`); the
default output is byte-for-byte what it was before the flag.
`-o NAME` is a base name in both compilers: a trailing
`.elf`/`.exe`/`.s`/`.wasm` is stripped and `.s` (`.wasm` on
the wasm target) appended; with no `-o` the base is the input
path minus its extension. Unwritable output is
`tokc: cannot write …`, exit 1, in both.
Embedders that outgrow 64 MiB — tok-js inside Pluto is the
motivating case — compile with e.g. `--arena-mib 256`; small
programs may shrink it. Note the arena is BSS: a larger arena
reserves address space (and, once touched, memory), it does not
grow the file.

Long-running programs reclaim scratch space with a mark/reset pair
(no `!io` needed; both compilers, all targets — arm64 via
`tokc.py` only):

```
mark := arena_mark()      // i64: bytes of arena in use
got  := readfile(path)    // allocates in the arena
copy_out(got)             // keep what you need elsewhere
arena_reset(mark)         // rewind: that space is reusable
```

`arena_reset(mark)` rewinds the bump pointer to `mark`. A mark
that is negative or beyond current use traps with
`trap: bad arena mark` — never a wild pointer. Slices allocated
after the mark dangle after reset; using one is a bug the
language does not check (same honesty as raw arena lifetimes).
Reused space is *not* re-zeroed. The pattern is for frames,
requests, and file reads in a loop: mark, allocate freely, reset.
Allocating in a loop *without* reset leaks until exhaustion —
the native IDE's first version did exactly that in its redraw
path and trapped on a real desktop; it now preallocates its
scratch buffers and mark/resets around file reads.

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

## 8. Structs, enums, match, error values **[subset]**

```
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
  p := Point{x:3, y:4}
  q := p
  q.x = 10            // q is a copy; p.x is still 3
  print(area(Shape.Rect(p)))
}
```

- **Structs** are plain aggregates with **C-compatible layout**:
  fields in declaration order, each at its natural alignment
  (`i64`/slice/struct/enum align 8 unless a smaller member says
  otherwise, `i32` 4, `u8`/`bool` 1), size padded to the largest
  field alignment — the layout C would give the same fields, so
  `addr(p)` can be handed to C as a `struct Point*` (§9).
  Literals name every field exactly once, in any order:
  `Point{y:4, x:3}`. Field access is `p.x`; assignment targets
  include `p.x`, `xs[i].x` and compound forms. Fields may be
  scalars, slices, or other structs/enums (nested by value);
  a type may not contain itself by value (use a slice of itself
  for recursion: `struct Node { v:i64, next:[]Node }`).
  `alloc(Point, n)` and `[]Point` slices work as for scalars,
  with the struct size as the stride; `for p in xs` copies each
  element. Array literals of structs/enums and of slices
  (nested slices, §4) work.
- **Enums** are tagged unions. Variants take at most one payload
  (scalar, slice, struct or enum) or none. Layout: `i64` tag at
  offset 0 (variants numbered in declaration order), payload at
  offset 8, size rounded up to 8 past the largest payload,
  alignment 8. Construction is `Shape.Circle(3)` /
  `Shape.Empty`; a payload variant without its payload, or a
  no-payload variant with parentheses, is a compile error.
- **`match`** is exhaustive: every variant must have an arm, or
  a trailing `_` arm catches the rest. Missing, duplicate or
  unknown variants are compile errors. An arm may bind the
  payload (`Circle(r)`, or `Circle(_)` to ignore it). As an
  expression, arms are expressions of one type (integer
  literals adapt, range-checked) and the match yields that
  value; as a statement, arms are blocks. The binding is scoped
  to its arm; a block arm may shadow it. Code after a statement
  `match` whose arms all `ret` is dead but accepted (§5).
- **Value semantics.** Structs/enums copy on declaration,
  assignment, argument passing, return, slice-element store,
  `for x in xs` and match binding. There is no aliasing except
  through slices and `addr()`. Equality/comparison and `print`
  do not accept aggregates — compare/print fields.
- **Calling convention.** A struct/enum of ≤16 bytes passes and
  returns in two registers, like a slice; an aggregate of
  ≤8 bytes has no second word, so that register is zero (never
  read past the object), and frame slots for aggregates are
  16 bytes minimum so both words spill safely. Larger values pass as
  one hidden pointer to a fresh caller copy (the callee copies
  it into its frame) and return through a hidden sret pointer
  passed first. These slots count against the argument-register
  budget (§6). Tail calls are not used for aggregate returns.
- Forward references between type declarations, and from
  functions/globals declared before the type, are allowed.
  Type names share the top-level namespace with functions and
  globals. `main` cannot return an aggregate.

- **Error values.** `!T` is "T or an error code": a synthetic
  enum `Ok(T) / Err(i64)`, tag at offset 0, payload at offset 8,
  zero-cost beyond the enum value. Constructors `ok(v)` /
  `err(code)` are context-typed (return, argument, assignment,
  field, variant payload, known array element); a bare
  `x := ok(1)` is an error because no `!T` context exists, and
  match-arm `ok(...)` has no context either. Postfix `expr?`
  unwraps `!T` to `T` and propagates the `Err` code; the
  enclosing function must return `!U` for some U. `expr?` is
  also valid as a bare statement (`chk(n)?`): the unwrapped
  value is discarded, an `Err` still propagates. Handling is
  exhaustive `match r { Ok(v) => ..., Err(e) => ... }`.
  `!!T`, `!void`, slices/arrays of `!T`, and `extern fn`
  taking/returning `!T` by value are rejected. Host builtins
  `tryreadfile(path) -> ![]u8` and `trywritefile(path, data) ->
  !bool` (both `!io`) return `err(1)` on failure; an empty file
  counts as failure, matching `readfile`. The older
  `readfile`/`writefile` defined-failure forms remain. No
  exceptions, no unwinding — a trap is for bugs (bounds,
  div-zero, arena), an error value is for expected failure.
- **Floats.** `f64` is IEEE-754 double, hardware FP on every
  target (RISC-V D extension; `_start` sets `mstatus.FS`,
  assemble with `-march=rv64imfd`). Literals `1.5`, `1e10`,
  `1.5e-3` (a `.` joins a number only if a digit follows, so
  `0..n` still lexes). `+ - * /`, comparisons, unary `-`,
  `+= -= *= /=`; `%` and `%=` on f64 are rejected
  (`%= needs integers`). No implicit int/f64
  mixing for variables; integer literals adapt in f64 context.
  Conversions are explicit: `f64(int)`, and `i64(f64)` /
  `i32(f64)` / `u8(f64)` truncating toward zero (out-of-range
  and NaN give the hardware result, defined). Division by zero
  is IEEE inf/NaN, never a trap. `print(f64)` uses fixed
  notation with 6 fractional digits, trailing zeros trimmed to
  one digit (`3.75`, `7.0`), scientific outside `[1e-4, 1e15)`,
  plus `inf`/`-inf`/`nan`/`-0.0`; it is not shortest-roundtrip.
  Internally an f64 crosses function boundaries as its bits in
  the primary integer register, preserving the calling
  convention; optimised, f64 locals/parameters live in float
  registers (xmm8-xmm15 / fs0-fs7, §10). `extern fn`
  f64 arguments/returns follow each platform ABI (SysV xmm
  counted separately, Win64 position-wise xmm, AAPCS64 d-regs,
  RISC-V lp64d fa-regs); extern f64 beyond register capacity
  is rejected except on Win64 stack positions, and arm64
  variadic externs remain unsupported.
  Math builtins (pure, no `!io`; `f64 -> f64`, integer literals
  adapt, an `i64` variable is a compile error — write `f64(x)`):
  stage 1 `sqrt fabs floor ceil round trunc` and two-argument
  `fmin fmax` lower to hardware instructions on every target
  (x86-64 SSE2 baseline: `sqrtsd`, sign-mask `and`, and
  `cvttsd2si` sequences for floor/ceil/round/trunc — no SSE4.1
  `roundsd` assumed; RISC-V `fsqrt.d`/`fabs.d`/`fmin.d`/
  `fmax.d`/`fcvt.l.d` rounding modes; arm64 `fsqrt`/`fabs`/
  `frint*`/`fmin`/`fmax`; wasm `f64.sqrt`/`f64.abs`/`f64.floor`/
  `f64.ceil`/`f64.nearest`/`f64.trunc`/`f64.min`/`f64.max`).
  Semantics are one spec on all targets: IEEE-754 —
  `sqrt(-1)` is NaN, `sqrt(-0.0)` is `-0.0`, floor/ceil/round/
  trunc preserve signed zero and pass NaN/inf/`|x| >= 2^52`
  through unchanged, `round` is round-half-to-even (not libm
  `round` half-away, not JS `Math.round` half-up), and
  `fmin`/`fmax` propagate NaN (unlike libm `fmin`, which returns
  the non-NaN operand) and order `-0.0` below `+0.0`. NaN
  payloads are unspecified. The optimiser constant-folds stage 1
  exactly (`tokc.py` for any literal argument; `tokc.tok` for
  integer-literal arguments, since float-literal text is
  assembler-parsed there — same observable result); stage 2 is
  never folded, so a folded result can never differ in the last
  ulp from the libm call. Stage 2 `sin cos tan asin acos atan
  exp log log2 log10` and two-argument `atan2 pow hypot` lower
  to an auto-declared `extern fn` libm call — no declaration
  needed; using one makes the program a libc program (C entry
  `main` on Linux, `-lm` added by `--exe` linking on Linux;
  msvcrt on Windows, libSystem on macOS; `--lib` hosts link
  libm themselves). Bare-metal `riscv64` and `wasm` have no
  libm: a stage-2 call there is a compile error naming the
  target (unless `--lib`, where the host provides the symbol).
  Precision is the platform libm's: correctly-rounded-ish, not
  guaranteed bit-identical across platforms (the same licence
  JS gives `Math.*`, which is implementation-approximated).
  Math names are not reserved: a user `fn`/`extern fn` named
  e.g. `sqrt` shadows the builtin, so code that declared
  `extern fn sqrt(x:f64) -> f64` keeps compiling unchanged.

## 9. C interop **[subset]**

```
extern fn puts(s:[]u8) -> i32 !io
extern fn printf(fmt:i64, x:i64) -> i32 !io
extern fn abs(x:i32) -> i32
```

`extern fn` declares a C function with no Tok body (an optional
`;` may follow). It is implemented in both compilers, with the
bootstrap fixpoint intact. Tok already uses the platform C
calling convention, so the call is direct: arguments in
`a0`–`a7` (RISC-V) / `rdi rsi rdx rcx r8 r9` (x86-64 Linux and
macOS), extra arguments on the stack per the C ABI (up to 16
slots — Xlib's nine-argument `XCreateSimpleWindow` is the
motivating case), and on x86-64 the stack is 16-byte aligned
around the call with `al = 0` for variadic callees. Windows
externs use the Win64 ABI instead: `rcx, rdx, r8, r9`, 32-byte
shadow space, further arguments on the stack; cross-link stubs
assume externs live in `kernel32.dll`/`msvcrt.dll`. On
`arm64-macos`, non-variadic externs are fine but variadic
`extern fn` (e.g. `printf` with extra args) is **not supported**
(AAPCS64 variadic stack rule). Narrow returns (`i32`/`u8`/`bool`)
are re-extended to Tok's representation invariant. Symbol
spelling follows the C compiler: Mach-O `_` prefix, and on
`x86_64-macos` the stat/dirent family (`stat`, `lstat`, `fstat`,
`fstatat`, `opendir`, `readdir`, `readdir_r`, `scandir`,
`alphasort`, `statfs`, `fstatfs`, `getfsstat`) gets the
`$INODE64` suffix for the 64-bit-inode struct layouts (the plain
symbols are the legacy 32-bit-inode variants there; `arm64-macos`
is 64-bit-inode-only and uses the plain names).

Rules of the subset:

- Parameters are scalars or slices — **not** structs/enums by
  value (C's aggregate ABI differs per class/target; declaring
  one is a compile error). Pass `addr(p)` as `i64` instead:
  Tok's C layout (§8) means the pointer is a real
  `struct Point*` / `XEvent*`-style mapping. A slice crosses as a
  (pointer, length) pair, which C sees as two arguments — so
  `[]u8` matches C's `(char*, int)` shape exactly, and a
  trailing `[]u8` also works for a plain `char*` parameter
  (the extra length register is ignored; NUL-terminate the
  string yourself, e.g. `"hello\0"`). A slice in the middle
  shifts later arguments, as C would see them. A nested slice
  crosses the same way: `[][]u8` is a pointer to an array of
  `{const char* ptr; long len}` headers plus the row count —
  declare that struct in C to read a string table.
- The return type is scalar or `void`; returning a slice is a
  compile error (C's struct-return ABI differs). Return `i64`
  and use a buffer instead.
- Pointers are `i64` values (`ptr T` remains [spec]).
  `addr(xs)` gives a slice's address for out-parameters and
  `char*` arguments; C structs are either declared as Tok
  structs with the same fields and passed by `addr()`, or byte
  buffers (`alloc(u8, n)`) read/written at their ABI offsets. This is visibly unsafe
  territory: a wrong declaration is a wrong call, exactly as
  in C. C calling into Tok is `export fn` + `--lib`, below.
- `!io` is the declarer's choice: an `!io` extern propagates
  the effect to callers like any `!io` function; a pure
  declaration (e.g. `abs`) may be called from pure code. The
  compiler trusts the declaration.
- Fn values cannot appear in an `extern fn` or `export fn`
  signature (no C ABI for a closure, §6.3); use the handle
  pattern there. An `extern fn` also cannot be used as a fn
  value — wrap it in a Tok fn.
- `main` cannot be `extern`.

Linking: on x86-64 Linux, a program using `extern fn` gets a C
`main` entry (the C runtime initialises libc, then Tok's stack,
globals and `main` run; `nargs`/`arg` work as usual) and must
be linked through the C compiler, e.g.
`tokc.py prog.tok --target x86_64 --exe --link X11` (`--link
NAME` adds `-lNAME`, repeatable; with the self-hosted compiler,
assemble and link with `clang prog.o -lX11`). Programs without
`extern fn` keep the bare `_start` + `ld` static link. On
bare-metal RISC-V there is no libc: the call is emitted and
resolving the symbol is the linker's job, honestly reported
if it cannot.

One mixing caveat: libc stdio is buffered, Tok's `print` is a
direct `write` syscall, so interleaved `puts`/`print` output
can reorder. Declare `fflush` and call it, or pick one side.

This is how Tok gets C's fifty years of libraries without
importing C's language — the native IDE ([tok-native-ide](https://github.com/Erinsahootie/tok-native-ide)) is
written in Tok against Xlib this way.

### Exporting to a host: `export fn` and `--lib`

`export fn` is `extern fn` in reverse: a Tok function with a
C-ABI wrapper symbol a C/Rust host can call.

```
counter := 41
export fn bump() -> i64 { counter += 1; ret counter }
export fn addf(a:f64, b:i64) -> f64 { ret a + f64(b) }
export fn sum_bytes(xs:[]u8) -> i64 {
  s := 0; for x in xs { s += i64(x) } ret s
}
```

Compile with `--lib` (both compilers, every target):

```
python3 tokc.py lib.tok --target x86_64 --lib -o lib
clang -c lib.s -o lib.o        # host assembles/archives/links
```

`--lib` emits **no entry point** (no `_start`/`main`/
`tok_entry`/`_main`) and requires **no `main`** (a `main`, if
present, is an ordinary internal function; `export fn main`
is a compile error). It emits `tok_init` plus one wrapper per
`export fn`. The exported symbol is the function name verbatim
(leading `_` on Mach-O, per platform convention).

**Initialisation.** `tok_init() -> i64` (returns 0) runs the
global initialisers exactly once and is idempotent. Every
export wrapper also auto-initialises on first call, so the
host may call `tok_init` first or not — either way globals
initialise once and persist across calls. (The guard is set
before initialisers run, so an export called re-entrantly
*during* global initialisation does not re-initialise; it
would see partially initialised globals — do not do that.)

**ABI.** The mirror of `extern fn`: parameters are scalars
(`i64`/`i32`/`u8`/`bool`/`f64`) or slices (`[]T` crosses as
two C arguments, `const T*` + `long` length); the return is
scalar or `void`. Structs/enums by value, `!T`, and slice
returns are compile errors (return a scalar status and use an
out buffer). Narrow arguments (`i32`/`u8`/`bool`) are
re-extended from the low bits C provides. Argument *words*
(slice = 2) are bounded by the internal register budget —
6 on x86-64, 8 on RISC-V/arm64 — so on SysV/lp64d/AAPCS64
every argument arrives in a register (f64 in `xmm`/`fa`/`d`
registers, counted separately); Win64 positions 4–5 arrive on
the stack and are read from there. Duplicate exports and an
`export`/`extern` name clash are duplicate-function errors;
`tok_init` is reserved.

**Host contract.** Exported code runs on the **host's stack**
(no stack switch): Tok frames save every callee-saved register
they use and `extern` call sequences align the stack
themselves, so an export may call `extern fn`s and the host
may call back into an export. The host must provide an
adequate stack (deep Tok recursion wants a large thread stack,
e.g. 16 MiB — the size the entry point would have used).
State is global (globals, the arena — 64 MiB by default,
`--arena-mib N` to size it, §7 — the init guard):
calls must be **single-threaded / externally synchronised**,
and one Tok library per host binary (a second Tok object's
`tok_init`/runtime symbols would collide). In `--lib` mode
`nargs()` is 0 and `arg(i)` is empty; `print`/`alloc` work as
usual; a trap (bounds/div0/arena) or `exit(code)` terminates
the host process — there is no error-return channel in this
stage. On bare-metal RISC-V `tok_init` also enables the FPU,
as `_start` would.

## 10. Assembly mapping guarantees

The `wasm`/`wasm-wasi` targets are not assembly: both compilers emit byte-identical `.wasm` modules (value/memory/host mapping in `docs/WASM.md`), with no optimiser, no dead-code elimination and no tail calls in this stage; `--arena-mib` is capped at 1024 there. The guarantees below are the native assembly targets.

All native targets, optimised or not (both compilers):

- Source lines appear as comments above the code they produced.
  Optimisations that remove code say so in a comment
  (`# bounds check proven, omitted`, `# strength: *8 as shift`).
- The `for i in 0..len(xs)` bounds-check proof is taken at loop
  entry, so it is only used when neither `i` nor `xs` is
  assigned or shadowed anywhere in the body and `xs` is a
  local (a global slice could be reassigned by a call);
  otherwise the check stays and the program traps exactly as
  `--no-opt` does. Element mutation (`xs[i] = ...`) and
  `addr(xs)` do not invalidate the proof.
- Scalars live in the primary register (`a0` / `rax`) during
  expression evaluation; a slice is (ptr, len) and a fn value
  is (code, env), both in (`a0`,`a1`) / (`rax`,`rdx`) /
  (`x0`,`x1`); an indirect call passes env as the first
  argument word (after any sret pointer) and branches through
  a scratch register (`call r10` / `jalr ra, 0(t0)` /
  `blr x16`); a struct/enum value is a pointer to its
  storage in the primary register (copied at every value
  boundary, §8). `i32` is sign-extended, `u8` zero-extended,
  `bool` is 0/1 — one representation, no surprises.
- With `--no-opt`: every local has a frame slot in source order,
  expressions use an explicit push/pop stack, every bounds check
  is present. This is the reference mapping — boring on purpose.
- With optimisation (default): constant folding, dead-code and
  dead-function elimination, small pure-function inlining, strength
  reduction (×2ⁿ → shift; u8 ÷/%2ⁿ → shift/mask), provable
  bounds-check elimination, register allocation for scalar locals
  and loop variables (callee-saved `s1`–`s6` / `rbx,r12`–`r15`),
  float register allocation, tail calls, and peephole cleanup
  (push/pop pairs, self-moves, jumps to the next label). Defined
  behaviour is never traded for speed: a folded expression traps
  exactly when the unfolded one would, and an identity rule never
  deletes a trapping subexpression. The self-hosted compiler
  (`tokc.tok`) implements the same list, float registers
  included; the bootstrap fixpoint stays byte-identical.
- Float register allocation (optimised, both compilers): the
  first eight f64 locals/parameters (incl. `for x in xs` element
  and `match` bindings) live in `xmm8`–`xmm15` on x86-64 /
  `fs0`–`fs7` on RISC-V instead of as bits in integer registers
  or frame slots; further f64 locals fall back to integer
  registers, then slots. A scalar local's address is never taken
  (`addr()` rejects scalars), so a float-register local cannot be
  aliased. x86-64 SysV/macOS xmm registers are caller-saved, so
  they are spilled to home slots around every call (Tok, runtime
  and `extern fn` alike; the spill is emitted before the
  extern-call sequence re-purposes `rbp`); Win64 `xmm6`–`xmm15`
  and RISC-V `fs` registers are callee-saved and are
  saved/restored in the prologue/epilogue. Pure f64 arithmetic
  trees (no calls anywhere in the tree) are evaluated
  register-to-register in a temp pool (`xmm1,xmm0,xmm2`–`xmm7` /
  `fa1,fa0,fa2`–`fa7`, depth-capped), compound assignment and
  declaration/assignment of such trees operate directly on the
  destination register, and float literals are pooled constants
  usable as memory operands (`addsd xmm8, [rip+.Lf0]`).
  `sqrt`/`fabs`/`fmin`/`fmax` calls are part of a pure tree
  (in-register); floor/ceil/round/trunc and comparisons and
  impure trees (other calls, `match`, conversions) keep the
  generic path, so NaN/flag semantics live in one place. `arm64-macos` keeps f64 as bits in
  integer registers for now. No reassociation is ever done:
  floating-point results are bit-identical optimised or not.
- Vectorisation (optimised, x86-64 only, both compilers):
  proven loop idioms over `0..len(x)` — elementwise map/fill/
  copy for `[]i64`/`[]f64` (`+`/`-`, plus f64 `*` and scaled
  `a[i] = b[i] * c +/- d[i]` with separate mul/add, no FMA)
  and i64 sum reduction — lower to packed ops with unaligned
  loads/stores: AVX2 4-lane when runtime dispatch (`cpuid`
  max-leaf ≥ 7, leaf 1 OSXSAVE+AVX, `xgetbv` XCR0 xmm+ymm bits,
  leaf 7 EBX AVX2) proves CPU+OS ymm support and the trip is
  16+, else SSE2 2-lane (architectural baseline, no cpuid);
  `--no-avx2` (both compilers) forces the SSE2 path. Remainder
  cascades AVX2 4 → SSE2 2 → scalar 1, with `vzeroupper` on
  every AVX2 exit before legacy SSE/scalar code. Runtime length, extent-
  wraparound and overlap checks gate the vector path before
  the first store; shifted-overlap `sub()` views, short
  sources and tiny trips fall back to the scalar loop
  unchanged, so bounds traps and aliasing semantics are
  preserved exactly (proofs: `bench/VECTORISATION.md`).
  Exact-overlap (in-place) maps are safe and vectorise.
  Deliberately not vectorised: f64 reductions/dot (FP
  reassociation is not licensed — order is preserved),
  i64 multiply maps (no packed 64×64 multiply in SSE2/AVX2),
  and everything on RISC-V (`rv64imfd`, no V assumed) and
  arm64 (NEON is future work). No FMA contraction in the AVX2
  path: prescale multiply and add/sub stay separate.
- Runtime: RISC-V output is a bare-metal ELF for risky
  (`--system`): entry at `0x80000000`, UART at `0x10000000`, halt
  via `ebreak` with `a0=0xdead`, exit code in `a1`. x86-64 Linux
  output is a static ELF: `_start`, `write` syscall for print,
  `exit` syscall, no libc — unless the program uses `extern fn`
  (§9), in which case the entry is a C `main`, libc is linked,
  and Tok still runs on its own stack/arena. Those two are the
  proven-by-running targets. Windows output is a PE32+ `.exe`:
  Win32 console/file I/O, no CRT, custom entry, simple
  command-line parsing; cross-assembled+linked in the Linux
  sandbox (clang + lld-link; MSVC `ml64` does not accept the GAS
  Intel-syntax `.s`), not yet run on real Windows; unsigned
  `.exe`s may trigger SmartScreen. macOS output (x86-64 and
  arm64) is a Mach-O linked against libSystem with a `_main`
  entry; cross-assembled+linked in the sandbox (clang +
  ld64.lld + generated `libSystem.tbd` stub; on a real Mac,
  Xcode `clang hello.s -o hello` also works), not run on a real
  Mac. arm64 binaries are ad-hoc signed by lld and run locally;
  distribution to other Macs needs Developer ID signing +
  notarisation or right-click-open / `xattr -dr
  com.apple.quarantine`.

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

In the spec but **not yet in the subset**: `ptr T`
(pointers are `i64` + `addr()` today, §9),
named arenas with free,
slices/arrays of `!T`, more than 6 (x86-64) / 8 (RISC-V)
argument registers for Tok functions (extern calls spill to
the stack, §9), variadic `extern fn` on
`arm64-macos`, a run of the Windows/macOS targets on real
hardware (cross-built only so far), string interpolation,
C callbacks into Tok, a `.wat` dump, optimiser/dead-code elimination/tail calls on `wasm`/`wasm-wasi`. The subset is multi-file (`use`, §6.2),
integer/bool/f64/slice/struct/enum/error-value/closure — enough to
write real programs and a compiler for itself (see
`examples/` and `tokc.tok`), not yet enough to write a kernel.

Promises (§6.4) deliberately stop at: pure fns only (no
`!io`), i64/`[]i64`/struct/`!T` values (no f64), linear
arithmetic plus sign/bounds-provable product and division
atoms (no SMT-grade nonlinear), and the promise written —
not key management or governance.

Implementation limits (both compilers, clean compile errors —
never a crash or trap): parser nesting (expressions, blocks
and types along one path) is capped at 4096
(`expression/blocks/type nested too deeply`); the self-hosted
compiler's tables cap a program at 131072 tokens / AST nodes,
1024 functions, 1024 declared types (struct/enum, closure
environments included), 1024 globals, 1024 fn types and 4096
`use` files, with larger pools for locals/parameters/fields/
captures (32768) and scopes (16384) — `tokc.py` may accept
programs past the table caps, but a program inside them
compiles identically in both.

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

### Token audit: modules, error values, floats

Counted mechanically with `bench/run_bench.py`'s counter
(identifiers, numbers, operators; strings/comments excluded).

- Modules: Tok `use "math.tok"` = 2 tokens. Rust `mod math;`
  plus `use crate::math::square;` to call unqualified = 10;
  C `#include "math.h"` = 3 plus a header file to maintain;
  Python `from math import square` = 4. Tok is cheapest
  because inclusion is textual and one-namespace — the honest
  cost is no visibility or qualified names.
- Error values: Tok `fn load(p:[]u8) -> ![]u8 !io { ret
  tryreadfile(p) }` and call-site `text := load(p)?` — the
  propagation operator is 1 token, same as Rust's `?`; the
  type `![]u8` is 4 tokens vs Rust `Result<Vec<u8>, i64>` at
  9. C has no equivalent (out-params + status checks);
  Python raises instead, costing a `try/except` block.
- Floats: Tok `area(r:f64) -> f64 { ret 3.14159 * r * r }`
  with integer literals adapting (`area(2)`) vs C needing
  `double` spelled out and Rust `2.0` suffix discipline.
  Same operator tokens; Tok saves on literal adaptation and
  `print(x)` knowing the type.
