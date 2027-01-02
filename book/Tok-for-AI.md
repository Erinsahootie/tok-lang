# Tok for AI — dense reference

Tok is a one-file systems language for an AI author: few tokens, one way to
do each thing, no implicit conversions, no undefined behaviour, effects in
signatures, predictable source-annotated assembly. This file describes the
**implemented subset** (`tokc.py` and self-hosted `tokc.tok`,
both emitting every target including `arm64-macos`), not future
design. Every ```tok block below is a complete program; plain fences are
fragments. Generate only what this file marks implemented. Main selling features: **saving tokens** (this book), **tok-tools** (25
token-saving AI tools in Tok + 28-tool MCP — use them),
**tok-ui** (token-lean UI in Tok), **promises** (math proofing
for security — §18, phases 1-4: EMIT allowed, prove with `--prove`).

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

Output: `42` then newline.

## 0. Compiler and targets

```
python3 tokc.py prog.tok                         # RISC-V asm -> prog.s (default)
python3 tokc.py prog.tok --target x86_64 --exe   # static x86-64 Linux ELF + .s (proven)
python3 tokc.py prog.tok --exe -o out.elf        # writes out.s and out.elf
python3 tokc.py prog.tok --no-opt                # naive reference mapping
python3 tokc.py prog.tok --arena-mib 256         # 256 MiB arena (default 64, 1..4096)
```

| Target (`--target`) | Status / proven where | Build + run |
|---|---|---|
| `riscv64` (default) | **Proven** in the risky emulator (bare-metal ELF). Both compilers. | `python3 tokc.py examples/hello.tok --target riscv64 --exe -o hello` then `rv64-emu --system hello.elf` |
| `riscv64-linux` | Both compilers. Linux lp64d ELF: own `_start` + raw syscalls (static, no libc) without `extern fn`; C `main` + lp64d C ABI with `extern fn` (link static musl). **Proven by running under the bundled RV64 Linux user-mode emulator** (`tests/run_riscv_linux.py`, prefers `qemu-riscv64` when present) incl. tokc.tok itself and the tok-ui runtime; **not yet run under QEMU or on RISC-V hardware / in the rustos guest** — that proof is owed. | `python3 tokc.py examples/hello.tok --target riscv64-linux --exe -o hello` then `qemu-riscv64 hello.elf` |
| `x86_64` (alias `x86_64-linux`) | **Proven** natively on Linux, incl. the reference machine (static ELF, no libc unless `extern fn`). Both compilers. | `python3 tokc.py examples/hello.tok --target x86_64 --exe -o hello` then `./hello.elf` |
| `x86_64-windows` | Both compilers; cross-assembled + linked in the Linux sandbox (clang + lld-link), **not yet run on real Windows**. PE32+ `.exe`, Win32 I/O, no CRT. | `python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello` → `hello.exe`, run on Windows |
| `x86_64-macos` | Both compilers; cross-assembled + linked in the sandbox (clang + ld64.lld + generated `libSystem.tbd` stub), **not run on a real Mac**. Mach-O, libSystem. | `python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello` then `./hello` on a Mac |
| `arm64-macos` | **both compilers** (`tokc.py` and self-hosted `tokc.tok`); cross-assembled + linked in the sandbox, ad-hoc signed by lld, **not run on real hardware**. No variadic `extern fn` on this target. | `python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello` then `./hello` on Apple Silicon |
| `wasm` | Both compilers, **byte-identical modules**. WebAssembly binary (`.wasm`) with a small `env` host-import contract (print/exit/files/argv; WASI form is `wasm-wasi` below) — see `docs/WASM.md`. No optimiser/dead-code elimination on this target; `--arena-mib` capped at 1024. **Proven in the sandbox** under Node and the tok-wasm JIT + interpreter fallback (`tests/run_wasm.py` 154/0: native vs Node vs tok-JIT vs fallback identical observables, py/tok byte parity; `tokc.tok` compiled to wasm recompiles itself byte-identically under Node). Known tok-JIT issue: `memory.grow` to ~1 MiB+ traps there (Node fine) — sieve/tokc.wasm under tok-JIT are blocked on that, direction-1 follow-up. | `python3 tokc.py examples/hello.tok --target wasm -o hello.wasm` then `node tests/wasm_host.js hello.wasm` |
| `wasm-wasi` | Both compilers, **byte-identical modules**. Same module as `wasm`, but the `env` runtime contract is implemented in-module over `wasi_snapshot_preview1` imports, so any WASI host runs it (`_start` entry; files under the first preopen; float literals parsed in-module, not correctly rounded) — see `docs/WASM.md`. Proven in the sandbox under Node `node:wasi` (`tests/run_wasi.py`: native vs WASI identical observables, py/tok byte parity, CHIP-8 emulator example). | `python3 tokc.py examples/hello.tok --target wasm-wasi -o hello.wasm` then `node tests/wasm_wasi_host.js hello.wasm` |

`--exe` builds an executable; `--elf` is kept as an alias. `-o` strips
a trailing `.elf`/`.s`, then appends `.s` (and `.elf` with
`--exe`/`--elf` on Linux/RISC-V, `.exe` on Windows, nothing on
macOS). Assembly-only needs no assembler. `--exe` needs `clang`+`ld`
(x86-64 Linux), `clang --target=riscv64 -march=rv64imfd -mabi=lp64`+
`ld.lld` (RISC-V), `clang`+`lld-link` (Windows; MSVC `ml64` does NOT
accept GAS Intel syntax; unsigned `.exe` may trigger SmartScreen),
or `clang`+`ld64.lld` (macOS cross-build; on a real Mac Xcode
`clang hello.s -o hello` works; ad-hoc-signed arm64 runs locally,
distribution needs Developer ID signing + notarisation or
right-click-open / `xattr -dr com.apple.quarantine`). Compile errors:
`tokc: prog.tok: line N: MESSAGE` on stderr, exit 1; bad CLI usage
exits 2. Same source, all targets, unless §9/§10 says otherwise —
but only `riscv64`, `riscv64-linux` (bundled emulator;
QEMU/hardware owed) and `x86_64` Linux are proven by running;
Windows/macOS are cross-assembled+linked only (`arm64-macos`
included, emitted by both compilers). Default to
writing code valid everywhere: that means the x86-64
argument-register budget (6) even when targeting RISC-V (8).

### DO NOT EMIT — specified, not implemented

`f32`, `ptr T`,
slices/arrays of `!T`,
named arenas/`defer`/free,
string interpolation, user effects other than `!io`. Also absent by
design, forever: `++`/`--`, ternary, comma operator, macros, headers,
classes, exceptions, GC, borrow checker, `goto`, format strings, implicit
conversions, operator overloading, stdin builtin,
methods, type annotations on declarations, `const`.
Bitwise/shift `& | ^ ~ << >>` (+ compound) are implemented,
i64-only: Rust-like precedence (shift > `&` > `^` > `|`, above
comparison, shift below `+ -`), `>>` arithmetic, count masked
`& 63`; convert other types with `i64(x)` first.
Nested slices are implemented: `[][]u8` string tables at any
depth (§3); string building via arena buffer (§13).

> **Update — modules, error values, floats are implemented**
> (both compilers, fixpoint intact). Modules: leading
> `use "file.tok"` lines only, one namespace, include-once,
> cycles are compile errors, paths relative to the importing
> file. Error values: `!T` = Ok(T)/Err(i64); `ok(v)`/`err(code)`
> are context-typed (bare `x := ok(1)` errors); `expr?`
> propagates, enclosing fn must return `!U`, and is valid as a
> bare statement (`chk(n)?`, value discarded); exhaustive
> `match r { Ok(v) => ..., Err(e) => ... }`;
> `tryreadfile(p) -> ![]u8`, `trywritefile(p, d) -> !bool`
> (empty file = `err(1)`). Floats: `f64` literals `1.5`,
> `1e10`, `1.5e-3`; `+ - * /` and comparisons, no `%`, no
> implicit int/f64 mixing for variables but integer literals
> adapt in f64 context; explicit `f64(x)` / `i64(x)`
> (truncate); IEEE division by zero (inf/NaN, no trap);
> `print(f64)` fixed-6-trimmed, scientific outside
> `[1e-4, 1e15)`. Twin goals: fewest tokens, fastest compiled
> code — `bench/` is the evidence; clang -O2 still wins.

> **Update — `extern fn` is implemented** (both compilers,
> fixpoint intact; SPEC §9). Emit it when C interop is wanted:
> `extern fn puts(s:[]u8) -> i32 !io` — no body, scalar/`void`
> return only (slice return is a compile error), slice params
> cross as (ptr, len) two C arguments, pointers are `i64`
> (`addr(x)` for a slice/struct/field address / out-params;
> declare the C struct as a Tok struct and pass `addr(p)`, or
> `alloc(u8, n)` byte buffers; aggregate by value in extern is
> an error), arguments past
> the registers spill to the stack (max 16 slots), `!io` only
> if declared. x86-64 Linux extern programs get a C `main` and link
> via clang/libc (`tokc.py --exe --link X11`; `--elf` alias); RISC-V
> emits the call with no libc to resolve it. Windows externs use the
> Win64 ABI (`rcx,rdx,r8,r9`, shadow space, stack args; cross-link
> stubs assume `kernel32.dll`/`msvcrt.dll`); macOS externs resolve
> against libSystem (on x86_64-macos the stat/dirent family gets
> the `$INODE64` symbol suffix, as a C compiler emits; arm64 plain);
> variadic externs are NOT supported on
> `arm64-macos` (non-variadic fine).
> **Update — `export fn` + `--lib` is implemented** (both
> compilers, arm64 included; SPEC §9). Emit it when a
> C/Rust host must call Tok: `export fn bump() -> i64 { ... }`
> compiled `--lib` = no entry point, no `main` required,
> `tok_init` + one C-ABI wrapper per export (verbatim symbol,
> `_` prefix Mach-O). Host may call `tok_init()` first or not:
> exports auto-initialise globals exactly once, idempotent
> either way, globals persist across calls. Params scalar or
> slice (ptr+len two C args), return scalar/`void`; aggregate
> by value, `!T`, slice return, `export fn main`, duplicate
> export, export/extern name clash = compile errors.
> Argument words ≤ register budget (6 x86-64, 8 RISC-V/arm64).
> Runs on host stack, single-threaded, one Tok lib per binary;
> traps/`exit` kill the host. Do NOT emit `export` for a
> normal program that just needs `main`.
> Also implemented: `addr(x) -> i64`, structs/enums/`match` (§3). Worked
> example: `ide.tok` in tok-native-ide (a GUI IDE in Tok over Xlib).

## 1. Lexical rules

- Comments `//` to end of line. No block comments.
- Identifiers `[A-Za-z_][A-Za-z0-9_]*`. Keywords: `fn ret if else for in
  break continue true false extern export struct enum match promise ensures invariant` (`extern fn`/`export fn` C interop IS
  implemented — see the note below this list).
  Type/builtin names (`i64 i32 u8 bool print len alloc sub readfile
  writefile nargs arg exit eprint`) are contextual identifiers; defining a
  function/global with a builtin name is an error (`print is a builtin
  name`), and names starting `__` are reserved (`__x: names starting __
  are reserved`). Never name anything `i64`/`i32`/`u8` either: calls to
  those names always parse as conversions.
- Integer literals: decimal or `0x` hex, `_` separators anywhere in the
  digits (`1_000_000`, `0xff`); at least one hex digit must follow
  `0x` (`0x`/`0x_` are compile errors, never 0). No suffixes, no
  binary/octal.
  Float literals `1.5`, `1e10`, `1.5e-3` are `f64`, `_` separators
  allowed including before the `.`/`e` (`1_000.5`, `1_.5`, `1_e5`)
  (a `.` joins
  a number only if a digit follows, so `0..n` ranges lex).
  A literal is *untyped* until context types it (§4). Negative numbers are
  unary minus applied to a literal, not a literal.
- Char literals `'a'`, `'\n'`: exactly one byte/escape, type `u8`
  (`'é'` errors — two UTF-8 bytes; identifiers/digits ASCII only).
  `print('a')` prints `97`, not `a`.
- String literals `"..."`: type `[]u8`, compile-time length, **not**
  NUL-terminated, stored in read-only data. Escapes only
  `\n \t \r \0 \\ \" \'`. Raw newline inside is an error
  (`newline in string`); unknown escape is `bad escape`. Non-ASCII text is
  UTF-8 bytes; `len` and indexing count bytes. Source is bytes:
  a raw non-UTF-8 byte in a string/comment round-trips unchanged
  in both compilers.
- Statements need no terminator; `;` is accepted and ignored (also between
  top-level items). Blocks `{ }` introduce a scope. Whitespace/newlines
  are otherwise insignificant — which creates adjacency traps (§12):
  `ret` on its own line followed by an expression returns that expression;
  an expression statement followed by a line starting `-`, `[`, `(` etc.
  continues the expression. Use `;` or restructure when in doubt.
- Operators/punctuation, complete list: `-> .. := == != <= >= && || += -=
  *= /= %= &= |= ^= <<= >>= << >> & | ^ ~ ? => ( ) { } [ ] , : ; + - * / %
  < > = ! .` (`.` is field access / variant construction; `?` is
  result propagation). `$`/`#`/`@` give `unexpected character '$'`
  (with the actual character).

## 2. Grammar (implemented subset, complete)

```
Program  ::= { Global | Fn | TypeDecl | ";" }
Global   ::= IDENT ":=" Expr
TypeDecl ::= "struct" IDENT "{" Field { "," Field } [","] "}"
           | "enum" IDENT "{" Variant { "," Variant } [","] "}"
Field    ::= IDENT ":" Type
Variant  ::= IDENT [ "(" Type ")" ]
Fn       ::= [ "extern" | "export" ] "fn" IDENT "(" [ Param { "," Param } [","] ] ")"
             [ "->" Type ] [ "!io" ] [ Block ]
Param    ::= IDENT ":" Type
Type     ::= Scalar | IDENT | "[]" ( Scalar | IDENT )
Scalar   ::= "i64" | "i32" | "u8" | "bool"
Block    ::= "{" { Stmt [";"] | ";" } "}"
Stmt     ::= "ret" [ Expr ]
           | "if" Expr Block [ "else" ( Block | IfStmt ) ]
           | "for" IDENT "in" Expr ".." Expr Block
           | "for" IDENT "in" Expr Block
           | "for" Expr Block
           | "break" | "continue"
           | IDENT ":=" Expr
           | ( IDENT | Index | Field ) ("="|"+="|"-="|"*="|"/="|"%="|"&="|"|="|"^="|"<<="|">>=") Expr
           | Expr
Expr     ::= Or
Or       ::= And { "||" And }
And      ::= Cmp { "&&" Cmp }
Cmp      ::= Add { ("=="|"!="|"<"|"<="|">"|">=") Add }
Add      ::= Mul { ("+"|"-") Mul }
Mul      ::= Unary { ("*"|"/"|"%") Unary }
Unary    ::= ("-"|"!") Unary | Postfix
Postfix  ::= Atom { "[" Expr "]" | "." IDENT [ "(" [ Expr ] ")" ] }
Atom     ::= INT | CHAR | STRING | "true" | "false" | IDENT
           | IDENT "(" [ Expr { "," Expr } [","] ] ")"
           | IDENT "{" IDENT ":" Expr { "," IDENT ":" Expr } [","] "}"
           | "match" Expr "{" Arm { [","] Arm } "}"
           | "[" [ Expr { "," Expr } [","] ] "]"
           | "(" Expr ")"
Arm      ::= ( IDENT [ "(" ( IDENT | "_" ) ")" ] | "_" ) "=>"
             ( Expr | Block )
```


Consequences: a trailing comma is allowed in every comma list (parameters, fn types, call/variant/`alloc` arguments, array elements, struct literals, type declarations, match arms — `f(a, b,)`, `[1, 2,]`); a leading/doubled comma is an error. Calls on bare names, fn-typed
variables/fields/index results (§6.1); `else if` is sugar for a nested `if` in the else branch;
`if`/`for` bodies always require braces; comparison does not chain
(`1<2<3` parses as `(1<2)<3`, a type error); there is no `void` type name
— omit `-> Type` for void (`-> void` gives
`unknown type 'void' (subset: i64 i32 u8 bool []T)`); return type may be
a slice; `!io` comes after the return type: `fn f() -> i64 !io { }`.

## 3. Types

| Type | Meaning | Range / representation |
|---|---|---|
| `i64` | signed 64 | −2⁶³..2⁶³−1, full register |
| `i32` | signed 32 | −2³¹..2³¹−1, sign-extended in register |
| `u8` | unsigned byte, char/string element | 0..255, zero-extended |
| `bool` | `true`/`false` | stored 0/1 |
| `[]T` | slice, T scalar, struct/enum, fn, or another slice | (ptr,len) pair |
| `Point` | declared struct | C layout, value copy |
| `fn(i64) -> i64` | fn value / closure | (code, env) fat pointer, 16B, §6.1 |
| `Shape` | declared enum | i64 tag + payload, value copy |
| void | no value | return position only, written by omission |

**Nested slices** work at any depth: `["ada","grace"]` is a
`[][]u8` string table, `[[1,2],[3,4,5]]` a ragged matrix,
`alloc([]u8, n)` a runtime table whose fresh rows are empty
slices. The inner slice is a 16-byte `(ptr,len)` element copied
by value (index/`for`-in/assignment reseat a row); the storage
behind it is shared, so `xs[0][0] = 'A'` writes through (never
through a string literal). Params/returns/globals/struct
fields/enum and `!T` payloads (`![][]u8`)/closure captures all
take them; indexing is bounds-checked at every level. Outer
equality/ordering are still errors (below); `[]!T` is rejected
at every depth. `examples/nested-slices.tok`.

**Structs/enums/match.** `struct Point { x:i64, y:i64 }` — C layout:
declaration order, natural alignment (i64/slice/aggregate 8, i32 4,
u8/bool 1), size padded to max alignment. Literal names every field
once, any order: `Point{y:4, x:3}`; `p.x`, `p.x = 1`, `xs[i].x += 1`.
Fields scalar/slice/struct/enum; no by-value self-containment
(`struct Node { next:[]Node }` is the recursive form).
`enum Shape { Circle(i64), Rect(Point), Empty }` — tag i64 at
offset 0 in declaration order, payload at offset 8, size
`round8(8 + max payload)`, align 8. Construct `Shape.Circle(3)` /
`Shape.Empty`. `match` exhaustive or trailing `_`:
`match s { Circle(r) => r*r, Rect(p) => p.x*p.y, Empty => 0 }`
expression (arms one type), or block arms as statement.
Missing/duplicate/unknown variant = compile error. Dead code
after `ret`, or after a statement match whose arms all `ret`,
is accepted (never executes). Aggregates copy
on decl/assign/arg/ret/element-store/for-in/match-binding; no
aggregate print/equality. Calling convention: ≤16 bytes = 2
registers (≤8 bytes: second register zero, frame slot 16B
minimum); >16 = hidden pointer in, hidden sret pointer first out;
counts in register budget. `extern fn` aggregate by value = error,
pass `addr(p)`. Forward type references allowed.
Example: `examples/structs.tok`.
`[]bool` is legal (alloc/array/for-in/index) but not printable. A slice
can never lose its length; there is no bare pointer, no null.
Slice equality `a == b` / `a != b` works on same-type
scalar-element slices (`i64`/`i32`/`u8`/`bool`/`f64`):
lengths first, then elementwise, first mismatch stops, so
`"tok" == name` compares strings. `f64` elements are IEEE
(NaN-containing slice unequal to itself, `-0.0 == 0.0`).
No slice ordering/arithmetic; struct/enum/fn/slice-element
slices reject equality — compare fields/elements in a loop
(inner slices of a table compare as usual: `xs[0] == "ada"`).
Slice assignment copies the (ptr,len)
pair and **aliases** the elements.

### 3.1 No implicit conversions

Binary operands must have identical types; assignment, `ret`, arguments,
and array elements must match exactly. The sole exception: an untyped
integer literal adapts to the required integer type **if it fits**:

```
x := u8(200)     // decl: type u8; x += 100 wraps to 44, every mode
y := x + 1       // literal 1 adapts to u8; y is u8
z := x + i64(1)  // ERROR: +: u8 and i64 differ (...)
```

Adaptation contexts: binary op with a typed other side, assignment,
`ret`, call argument, array elements after the first, index, range
bounds, `sub`/`alloc`/`arg`/`exit` numeric arguments (all `i64`).
Literal ranges: `u8` 0..255, `i32` −2³¹..2³¹−1, `i64` −2⁶³..2⁶³−1; a
direct out-of-range literal is rejected (`ret: 300 does not fit in u8`).
Literals are range-checked in compound contexts too: `x + 300` for
`x:u8`, `ret -1` from `u8` are compile errors; write `u8(300)` — the
explicit conversion is the one place a literal wraps, by design.
A minus chain checks at its true value: `ret --300` from `u8` is the
same error, `ret --1` is 1 and fine. Decimal magnitude caps at 2⁶³:
`99999999999999999999` is a compile error, and bare
`9223372036854775808` fits no integer type — only
`-9223372036854775808` or explicit `i64(9223372036854775808)`.
Hex is a 64-bit pattern read as signed `i64`:
`0xffffffffffffffff` is `-1`, `0x8000000000000000` is
`-9223372036854775808`, `0xffffffff` is `4294967295` (does not fit
`i32`; write `i32(0xffffffff)` to wrap). No binary literals.
A literal with no typed context defaults to
`i64` (declaration, global, both sides of a binary op, first array
element). A literal never adapts to `bool` or a slice
(`integer literal is not bool` in the relevant `what:` prefix form).

Declaration type inference: literal→`i64`, char→`u8`, string→`[]u8`,
bool→`bool`, array literal→`[]`+first-element type (`[]` alone needs a slice context, §4), index→element type,
comparison/`&&`/`||`/`!`→`bool`, arithmetic/unary `-`→operand type,
call→return type, `len`→`i64`, `alloc(T,n)`→`[]T`, `sub`→input slice
type, struct literal→struct, `E.V`/`E.V(x)`→`E`, field→field type,
match→arm type. No annotations: `x:i64 := 1` is a syntax error.
`x := u8(200)` reliably wraps in both modes.

### 3.2 Conversions

`i64(x)`, `i32(x)`, `u8(x)`: one argument, integer or literal only
(`cannot convert bool to i64`, `cannot convert []u8 to i64`). Semantics:
widening sign-extends from `i32`, zero-extends from `u8`; narrowing keeps
low bits (`u8(300)`=44, `i32` of 2³¹=−2³¹); `i64` of `u8` is 0..255,
`i64` of `i32` preserves sign. No `bool(x)`; bool→int is
`if b { ret 1 } ret 0` in a helper; int→bool is `x != 0`.

```tok
fn add32(x:i32, y:i32) -> i32 { s := x + y; ret s }
fn add8(x:u8, y:u8) -> u8 { s := x + y; ret s }
fn main() !io {
  print(add32(2000000000, 1000000000)); print(" ")
  print(add8(200, 100)); print(" ")
  print(-7 / 2); print(" "); print(-7 % 2); print(" "); print(7 % -2)
  print(" "); print(i64('a')); print(" "); print(true); print("\n")
}
```

Output: `-1294967296 44 -3 -1 1 97 true` then newline.

## 4. Expression semantics

Precedence (low→high): `||`, `&&`, comparison, `|`, `^`, `&`,
`<< >>`, `+ -`, `* / %`, unary `- ! ~`, indexing, calls. Binary ops
are left-associative. Parentheses group; they cost nothing at
runtime. Bitwise/shift are i64-only (convert with `i64(x)`);
`>>` arithmetic, shift count masked `& 63`; compound
`&= |= ^= <<= >>=` also i64-only.

- Arithmetic `+ - *` and unary `-` on `i64`/`i32`/`u8` **wrap** modulo
  2ⁿ, defined on every target, optimised or not. Compound `+= -= *=`
  wraps the same way; `/=` and `%=` exist too (`%=` integers only —
  on f64 it is a compile error, like `%`).
- `/` truncates toward zero; `%` takes the dividend's sign:
  `-7/2=-3`, `-7%2=-1`, `7%-2=1`. `u8` division is unsigned (values are
  0..255). Comparisons are signed for `i64`/`i32`, effectively unsigned
  for `u8`; `bool` compares as 0/1 (`false < true` is `true`), but bool
  arithmetic is rejected.
- `&&`/`||` short-circuit and require `bool` operands. This is the guard
  idiom: `j >= 0 && xs[j] > v` never indexes out of bounds.
- Evaluation order: binary left then right; call arguments left to right;
  array elements left to right (allocation happens before elements are
  evaluated); index: slice expression, then index, then bounds check;
  indexed assignment: slice, index, bounds check, then right-hand side
  (compound `xs[i] += e`: `e` is evaluated before the old element is
  loaded, so side effects in `e` on `xs[i]` are seen). Variable compound
  assignment loads the old value, then evaluates the RHS. The optimiser
  may delete a trapping subexpression only when it proves it cannot trap;
  identities like `x * 0` keep evaluation unless `x` is a plain
  variable/literal.
- Indexing requires an `i64` index (`index: expected i64, got i32 ...`)
  and is bounds-checked with an unsigned comparison, so negative indices
  trap too. `xs[i]` is an lvalue only as an assignment target; there are
  no references.
- Array literals `[1, 2, 3]` allocate in the arena (mutable, unlike
  string literals), element type from the first element, later elements
  must match/adapt. The empty literal `[]` is context-typed: it
  takes the slice type its context expects — argument `f([])`,
  `ret []`, assignment `xs = []` (also `xs[i] = []`, `p.f = []`),
  struct field `P{xs: []}`, enum/`ok` payload, array element
  (`[[], [1]]`; `f([[], []])` for `[][]T`), match arm (expected
  type or earlier arm), `==`/`!=` operand (`xs == []`, `"" == []`).
  It lowers as `alloc(T, 0)`. With no slice context (`x := []`,
  `len([])`, `print([])`, `[] == []`) it is
  `empty array literal has no element type here …`; use
  `alloc(T, 0)` there. `[u8(1), 2]` is `[]u8`;
  `[1, u8(2)]` is an error (first element fixes `[]i64`).

### 4.1 Traps — exact behaviour

| Cause | Message (with newline) | Then |
|---|---|---|
| `/` or `%` by zero | `trap: division by zero` | exit 1 |
| index out of bounds (incl. negative) | `trap: index out of bounds` | exit 1 |
| `sub` with lo/hi out of range or hi<lo | `trap: index out of bounds` | exit 1 |
| arena exhausted, or negative/huge `alloc` count | `trap: arena exhausted` | exit 1 |

Trap text goes to stdout on x86-64, the UART on RISC-V; output printed
before the trap is already out (each `print` is its own write). There is
no recovery, no stack trace, no error value. `i64` minimum `/ -1`
wraps to `i64` minimum, `% -1` is 0, every target (x86-64 codegen
special-cases `idiv`).

```tok
fn main() !io {
  print("before\n")
  x := 0
  print(1 / x)
  print("after\n")
}
```

Output: `before`, then `trap: division by zero`, exit code 1;
`after` never prints.

## 5. Statements, scope, loops

```
x := expr          declare, type inferred, initialiser evaluated first
x = expr           assign, exact type match; target must already exist
x += e  x -= e  x *= e  x /= e  x %= e   numbers (%= integers
                           only; &= |= ^= <<= >>= i64 only);
                           also xs[i] += e, p.x += e
if cond { } else if cond { } else { }
for i in lo..hi { }        range, hi exclusive, i:i64
for x in xs { }            elements copied, x:element type
for cond { }               while
break / continue           innermost loop only
ret expr / ret             ret; or ret } for bare return
expr                       e.g. a call; value discarded
```

- Conditions must be `bool` (`if condition must be bool`,
  `for condition must be bool`). No truthiness.
- Shadowing: an inner block may redeclare a name; the same scope may not
  (`x already declared in this scope`). A declaration's initialiser sees
  the *outer* binding of the same name, if any. Assignment to an
  undeclared name → `unknown variable x` (no implicit declaration).
  Parameters are one scope: duplicate names error; a parameter or
  local may shadow a global. Loop variables live in their own scope wrapping the body.
- Range loop: `lo`/`hi` are `i64` (literals adapt), each evaluated
  **once** before the loop; iterates `lo, lo+1, …, hi-1`; zero iterations
  if `lo >= hi` (no downward ranges — count up and index from the end, or
  use `for cond`). Assigning to the loop variable inside the body is
  allowed and affects iteration (the increment happens after the body).
  Write the bounds-check-provable form exactly as `for i in 0..len(xs)`
  when indexing `xs[i]` (§11).
- Slice loop: the slice expression is evaluated once (ptr+len snapshot);
  each element is copied into the loop variable — assigning to it does
  not write back; mutations of the underlying elements by the body *are*
  seen by later iterations; length changes via reassignment of the source
  variable are not.
- `for cond` re-evaluates `cond` before every iteration. `break`/
  `continue` outside a loop → `break outside a loop`.
- Dead code after `ret` in a block is removed by the optimiser but still
  type-checked. Unreachable functions are still type-checked too.

```tok
fn main() !io {
  s := 0
  for i in 1..11 { if i % 2 == 0 { continue } s += i }
  print(s); print(" ")
  for c in "tok" { print(c); print(" ") }
  i := 0
  for i < 100 { i += 7; if i > 20 { break } }
  print(i); print("\n")
}
```

Output: `25 116 111 107 21` then newline (`c` is `u8`, printed as a
number).

## 6. Functions, effects, main

- Functions may be defined in any order, call each other, and recurse.
  No overloading, no default/variadic arguments, exact arity
  (`f takes 1 arguments, got 0` — grammar of the message is fixed).
  Unknown callee → `unknown function f`; unknown variable →
  `unknown variable y`.
- `!io` is the only effect. It is required by `print`, `eprint`,
  `readfile`, `writefile`, `nargs`, `arg`, `exit`, and by calling any
  `!io` function: the effect propagates up the whole call chain.
  `alloc`, `len`, `sub`, `arena_mark`, `arena_reset`, conversions, and pure user functions need no
  effect. Declaring `!io` unnecessarily is legal but infects callers, so
  declare it only where needed. Errors:
  `print needs !io on the function signature`,
  `show has !io; caller main must declare !io`.
- A non-void function that can reach its end →
  `f may reach its end without ret`. The checker recognises `ret` at
  block level and `if`/`else` where both branches return; it does not
  know `exit()` never returns or that a loop is infinite, so end such
  functions with an explicit `ret`. `ret expr` in a void function →
  `void function returns a value`; bare `ret` in a value function →
  `ret needs a i64 value` (type substituted). A void call used as a value
  is an error (`cannot store void` when declaring from it).
- A call in `ret` position, `ret f(args)`, is a **tail call** in
  optimised builds (both compilers): constant stack at any depth.
  Arguments are fully evaluated before the jump. Non-tail recursion uses
  the 16 MiB stack; deep non-tail recursion overflows it (crash, no trap
  message).
- Argument registers: RISC-V `a0`–`a7` (8), x86-64 `rdi rsi rdx rcx r8
  r9` (6). A scalar takes 1, a slice takes 2 (ptr then len). Exceeding
  the budget is a compile error, never silent spilling:
  `f needs 7 argument registers; x86_64 subset allows 6`. So portable
  code: at most 6 registers — e.g. 3 slices, or 2 slices + 2 scalars, or
  6 scalars. Bundle extra state in globals or parallel slices instead of
  widening signatures. Aggregates count 2 slots (≤16B) or 1 hidden
  pointer (>16B), +1 sret for >16B return. Check runs before
  optimisation for every function. Returns: scalar `a0`/`rax`,
  slice/≤16B aggregate (`a0`,`a1`)/(`rax`,`rdx`), larger via sret.
- `main` takes no arguments (`main takes no arguments`), returns void
  (omit), `i64`, or `i32` (`main must return void, i64 or i32`); the
  value's low byte is the process exit code; void main exits 0
  (falling off the end or bare `ret` alike). Exactly
  one `main` (`no main function`, `duplicate function main`). `main` may
  omit `!io` if it does no I/O. Command-line access is via `nargs`/`arg`,
  never parameters.

```tok
count := 0
fn bump() -> i64 { count += 1; ret count }
fn down(n:i64, acc:i64) -> i64 {
  if n == 0 { ret acc }
  ret down(n - 1, acc + n)
}
fn main() !io {
  print(bump()); print(bump()); print(" ")
  print(down(100000, 0)); print("\n")
}
```

Output: `12 5000050000` then newline. `down` is a tail call, so 100 000
deep is fine optimised; `--no-opt` has no tail calls.

### 6.1 Closures / fn values

```
struct Button { on_click: fn(i64) !io }
fn apply(xs: []i64, cb: fn(i64) -> i64) -> i64 { … }
apply(xs, twice)                 // top-level fn by name (wrapper thunk)
apply(xs, fn(x) { ret x * x })   // shorthand: types from context
f := fn(x: i64) -> i64 { ret x + k }
btn.on_click(5); handlers[i](x); make()(x)
```

- Fat pointer `(code, env)`, 16B / 2 registers like a slice;
  local/global/param/return/struct field/enum/`!T` payload/
  slice element (`alloc(fn(i64) -> i64, n)` too).
- Capture by value into an arena env struct; non-capturing
  env = 0, zero allocation. **Captures are read-only** —
  assign/compound-assign/redeclare a captured name is a
  compile error; shared mutable state = captured slice
  (elements shared) or global (globals are never captured,
  read/written directly at call time). `arena_reset` dangles
  env exactly like slice storage.
- Shorthand `fn(x) { ... }` only where an expected fn type is
  known (argument, assignment, return, field, payload, array
  element after the first, match arm after an earlier arm);
  explicit signature disagreeing with context errors. No
  context + untyped params errors; omitted return/effect
  default void/pure.
- **Effects strictly invariant**: pure fn value never fits
  `fn(…) !io` and vice versa; calling an `!io` fn value
  requires `!io` caller; closure body effect is its own.
- No fn equality/operators/`match`/`print`/index/`len`/`sub`/
  for-in. No self-recursive closure in v1 (top-level fn, or
  pass the fn value to itself); assigning to an existing
  variable captures its previous value.
- Builtins/`extern fn` cannot be fn values — wrap in a Tok
  fn. Fn values banned in `extern fn`/`export fn` signatures
  (nested too): pass an `i64` handle/index + dispatch fn.
- Indirect call reserves 1 register for hidden env (first
  argument word, after sret): `fn(i64×6) -> i64` needs 7
  registers = error on x86-64, fine on RISC-V/arm64.
- Optimiser: no devirtualisation, no indirect tail calls
  (deferred); opt/no-opt agree. Wasm: table index +
  `call_indirect`, byte-identical modules. SPEC §6.3,
  `examples/closures.tok`.

## 7. Globals

Top-level `name := expr`, same inference as locals. Initialised in source
order before `main`, in an `!io` context (initialisers may print, read
files, call any function). An initialiser may use **earlier** globals
only. Globals are mutable and visible in every function; locals may
shadow them. Duplicate/clashing names error. Each global is a BSS
slot sized to its type (16B minimum, aggregate inline), zero before
its initialiser. Narrow globals wrap like locals in every mode.
Globals are the
sanctioned shared state: compiler tables, buffers, counters, and the
escape hatch for the argument-register limit all live here. Keep them at
the top of the file, initialised in dependency order.

## 8. Memory: one arena, slices everywhere

- `alloc(T, n)` → `[]T`, T scalar, declared struct/enum, `[]T`
  (nested table) or `fn(...)`, written literally, `n:i64`. Aggregate elements zero-valued (enum: first
  variant). One global bump arena: 64 MiB of
  BSS by default (`--arena-mib N`, 1..4096, both compilers, all
  targets incl. `--lib`, sizes it at compile time; bad value =
  usage error exit 2), 16-byte aligned, **never freed**, no
  per-object free, no GC, no borrow checker. Fresh arena memory is zero-filled (BSS), so first-use
  `alloc` results start zeroed. `alloc(T, 0)` is a valid empty slice.
  Negative or arena-exceeding counts trap `trap: arena exhausted`.
- `arena_mark() -> i64` (bytes in use) and `arena_reset(mark)` rewind
  the bump pointer: the long-running-program pattern is mark →
  allocate freely (incl. `readfile`) → copy out what you keep →
  reset. Negative or beyond-current-use marks trap
  `trap: bad arena mark`. Slices from after the mark dangle after
  reset (unchecked); reused space is NOT re-zeroed. Allocating in a
  loop/redraw without reset leaks to exhaustion — do not do it.
  Array literals allocate here too. Budget: every array literal, `alloc`,
  `readfile`, and buffer growth permanently consumes arena; a loop that
  allocates per iteration will exhaust the arena (64 MiB default) — allocate once outside,
  reuse, or grow geometrically (§13).
- Slices are views: `sub(xs, lo, hi)` returns the same slice type over
  `xs[lo..hi]`, aliasing the original; bounds-checked as a trap
  (`0 <= lo <= hi <= len(xs)` required; `sub(xs, len(xs), len(xs))` is a
  valid empty view). `len(xs)` is `i64`, O(1). Passing/returning/
  assigning slices copies only (ptr,len).
- String literals live in read-only data (identical literals are
  deduplicated): **never write through them** — `s := "abc"; s[0] = 'x'`
  compiles but faults at runtime. Copy into `alloc(u8, n)` to mutate.
  The same applies to `arg(n)` results (they point into argv). Array
  literals, `alloc` results, `sub` views of those, and `readfile`
  results are writable.
- Empty slices from failed `readfile`/`arg` have ptr 0, len 0; indexing
  them traps on bounds before any dereference. There is no way to test
  ptr-ness — test `len(xs) == 0`.

```tok
fn main() !io {
  xs := [10, 20, 30, 40]
  ys := sub(xs, 1, 3)
  ys[0] = 99
  print(xs[1]); print(" "); print(len(ys)); print(" ")
  buf := alloc(u8, 3)
  buf[0] = 'h'; buf[1] = 'i'; buf[2] = '!'
  print(buf); print("\n")
}
```

Output: `99 2 hi!` then newline — `ys` aliases `xs`.

## 9. Builtins

| Builtin | Signature | `!io` | Semantics |
|---|---|---|---|
| `print(x)` | x: i64/i32/u8/bool/[]u8/literal → void | yes | decimal for ints (sign per type), `true`/`false`, raw bytes for `[]u8`; **no newline, no spaces added** |
| `eprint(x)` | same → void | yes | same formatting, stderr on x86-64; UART (same as print) on RISC-V |
| `len(xs)` | []T → i64 | no | element count |
| `alloc(T,n)` | type name, i64 → []T | no | arena slice, zero-filled (§8) |
| `addr(x)` | slice/struct/enum/field/element → i64 | no | C-interop address, C-layout offsets |
| `sub(xs,lo,hi)` | []T,i64,i64 → []T | no | bounds-checked aliasing view |
| `i64(x)` `i32(x)` `u8(x)` | int → int | no | explicit conversion (§3.2) |
| `readfile(path)` | []u8 → []u8 | yes | whole file into arena; **empty slice on any failure** |
| `writefile(path,data)` | []u8,[]u8 → bool | yes | create/truncate, write all; `false` on failure |
| `nargs()` | → i64 | yes | argument count **including program name** |
| `arg(n)` | i64 → []u8 | yes | argv[n]; empty slice if out of range (incl. negative) |
| `exit(code)` | i64 → void | yes | terminate immediately, low byte is exit code; never returns |
| `sqrt(x)` `fabs(x)` `floor(x)` `ceil(x)` `round(x)` `trunc(x)` | f64 → f64 | no | hardware on every target; `round` half-to-even; signed zero preserved; NaN/inf pass through; `sqrt(-1)` NaN, `sqrt(-0.0)` = `-0.0` |
| `fmin(x,y)` `fmax(x,y)` | f64,f64 → f64 | no | hardware; NaN propagates (either order); `-0.0` orders below `+0.0` |
| `sin cos tan asin acos atan exp log log2 log10` (1 arg), `atan2 pow hypot` (2 args) | f64 → f64 | no | libm builtins: auto-declared extern, no declaration needed; libc targets only — bare-metal `riscv64`/`wasm` compile error naming the target (unless `--lib`); precision is platform libm's |

Math names are **not reserved**: a user `fn`/`extern fn` named
`sqrt` (etc.) shadows the builtin. An `i64` variable argument is
a compile error (`sqrt argument: expected f64, got i64 ... write
f64(x)`); integer literals adapt (`sqrt(2)`). Stage-1 calls
constant-fold exactly under the optimiser; stage-2 never folds.

Arity/type errors are exact: `print(x) takes one argument`,
`print cannot print []i64`, `len(xs) takes one slice`,
`sub(xs, lo, hi) takes three arguments`, `sub needs a slice, got i64`,
`readfile(path) takes one argument`,
`writefile(path, data) takes two arguments`,
`nargs() takes no arguments`, `arg(n) takes one argument`,
`exit(code) takes one argument`, plus `what:`-prefixed mismatches like
`readfile path: expected []u8, got i64 (no implicit conversion; write
[]u8(x))`. Each `!io` builtin used without the effect gives
`<name> needs !io on the function signature`.

Target differences (the only ones). Windows/macOS rows are
implemented + cross-linked, not yet run on real hardware:

| | x86-64 Linux (proven) | bare-metal RISC-V (proven) | x86-64 Windows (cross-built) | macOS x86-64/arm64 (cross-built) |
|---|---|---|---|---|
| `print` | `write(1,…)` syscall | bytes to UART `0x10000000` | Win32 `WriteFile` to stdout handle | libSystem `write(1,…)` |
| `eprint` | `write(2,…)` | UART, identical to `print` | Win32 `WriteFile` to stderr handle | libSystem `write(2,…)` |
| `readfile` | `openat`/`fstat`/`read`/`close` syscalls | always empty slice | Win32 `CreateFileA` + read | libSystem stdio file I/O |
| `writefile` | `openat(O_CREAT\|O_TRUNC\|O_WRONLY, 0644)`/write/close | always `false` | Win32 `CreateFileA` + write | libSystem stdio file I/O |
| `nargs()` | real argc (≥1) | `0` | parsed from command line (incl. program name) | real argc (≥1) |
| `arg(n)` | real argv slice | always empty slice | parsed command-line argument | real argv slice |
| `exit(c)` / main return | `exit` syscall | `ebreak`, `a0=0xdead`, `a1=code` | Win32 exit, custom entry, no CRT | libSystem `exit`, `_main` entry |

`readfile` details (x86-64): path must be <1024 bytes (longer → empty);
missing, unreadable, directory, or **empty file** → empty slice, so
"missing" and "empty" are indistinguishable — design for that. The
result is a writable arena copy, length = bytes actually read.
`writefile`: path <1024 bytes or `false`; creates with mode 0644 subject
to umask, truncates existing; empty data creates/truncates to empty and
returns `true`. Paths are `[]u8`, not NUL-terminated in Tok; the runtime
copies and terminates them. There is no stdin, no append mode, no
directory listing, no environment access.

```tok
fn main() -> i64 !io {
  if nargs() < 2 { print("usage: prog FILE\n"); ret 2 }
  data := readfile(arg(1))
  if len(data) == 0 { eprint("empty or missing\n"); ret 1 }
  print(writefile("tok-out.txt", data)); print(" ")
  print(len(data)); print("\n")
  ret 0
}
```

Run with no arguments: prints `usage: prog FILE`, exit 2. Run as
`./prog input.txt` where `input.txt` holds 5 bytes: copies it to
`tok-out.txt`, prints `true 5`, exit 0. On RISC-V it always takes the
usage branch (`nargs()` is 0).

```tok
fn main() !io {
  eprint("warn\n")
  print("ok\n")
  exit(3)
}
```

Stdout `ok`, stderr `warn`, exit 3 (on RISC-V both lines go to the UART,
in order).

## 10. Codegen guarantees (what the assembly looks like)

- Source annotation: each statement's code is preceded by
  `# tok line N: <source line, trimmed, ≤90 chars>` (backslashes in
  the source line are shown as `/`: a trailing backslash in an asm
  comment splices the next instruction into the comment under
  Mach-O's assembler). Optimisations that
  remove code say so (`# bounds check proven, omitted`,
  `# strength: *8 as shift`). The `for i in 0..len(xs)`
  bounds-check proof is taken at loop entry, so it is only
  used when neither `i` nor `xs` is assigned or shadowed
  anywhere in the body and `xs` is a local (a global slice
  could be reassigned by a call); otherwise the check stays
  and the program traps exactly as `--no-opt` does. Element
  mutation (`xs[i] = ...`) and `addr(xs)` do not invalidate
  the proof. Function label = function name, except
  `main` → `tok_main`; runtime labels start `__` (`__print_i64`,
  `__alloc`, `__trap_bounds`, `__init_globals`, `__g_<global>`,
  `.Lstr<N>`).
- Representations, always: scalar in primary register (`a0`/`rax`),
  slice (ptr,len) in (`a0`,`a1`)/(`rax`,`rdx`); aggregate = pointer
  to storage in primary, copied at boundaries; `i32` sign-extended,
  `u8` zero-extended, `bool` 0/1. Sizes: i64 8, i32 4, u8/bool 1,
  slice 16, aggregate C-layout size.
  Locals/params: one distinct frame slot per declaration in source order,
  never reused (slices and aggregates 16 bytes minimum); params spilled from argument registers
  on entry. `--no-opt` is exactly this naive mapping with push/pop
  expression evaluation and every bounds check present — the reference
  semantics.
- x86-64 Linux: GAS Intel syntax (`.intel_syntax noprefix`), static
  ELF, `_start`, no libc unless `extern fn`, no dynamic linking
  otherwise. Runtime switches to its own 16 MiB BSS stack, records
  argc/argv, runs `__init_globals`, calls `tok_main`, exits via
  syscall 60. Print is syscall 1 (`write`); file builtins use
  `openat` 257, `fstat` 5, `read` 0, `close` 3. Proven natively.
- x86-64 Windows: GAS Intel syntax, PE32+ `.exe`, Win32 console/file
  I/O (`GetStdHandle`/`WriteFile`/`CreateFileA`), no CRT, custom
  entry, simple command-line parsing for `nargs`/`arg`. Both
  compilers; cross-assembled+linked in Linux sandbox (clang +
  lld-link), NOT run on real Windows. `.s` needs clang + lld-link
  (MSVC `ml64` rejects GAS Intel syntax); unsigned `.exe` may
  trigger SmartScreen.
- macOS x86-64 + arm64: Mach-O, libSystem (`write`/`exit`/stdio file
  I/O), `_main` entry. Both compilers, x86-64 and arm64 alike;
  arm64 ad-hoc signature from lld,
  variadic `extern fn` unsupported. Both cross-assembled+linked in
  sandbox (clang + ld64.lld + generated `libSystem.tbd` stub), NOT
  run on a real Mac. Real Mac + Xcode clang: `clang hello.s -o
  hello`. Distribution needs Developer ID signing + notarisation
  or right-click-open / `xattr -dr com.apple.quarantine`.
- RISC-V: RV64IM, lp64. Bare-metal ELF linked at `0x80000000`
  (`ENTRY(_start)`; `.text .rodata .data .bss` in that order), own
  16 MiB stack, UART at `0x10000000` (byte stores), halt via `ebreak`
  with `a0=0xdead` and exit code in `a1` (traps: `a1=1`). No interrupts,
  threads, or syscalls are used or available to Tok code.
- All targets: 64 MiB arena (default; `--arena-mib N`, 1..4096)
  + 16 MiB stack in BSS, so binaries are small on disk but
  reserve ~80 MiB of address space by default. Behaviour
  (output, traps, exit codes) is identical across the proven targets
  (RISC-V, x86-64 Linux) and optimisation levels, with the documented
  exceptions: host builtins (§9), `eprint` destination. Windows/macOS
  aim at the same behaviour but are cross-built only — do not claim
  identical output there until run on real hardware.

## 11. Optimiser

On by default; `--no-opt` disables everything below. Both compilers
do all of it, float register allocation included (bootstrap
fixpoint byte-identical — §15).

- Constant folding (arithmetic with wrapping, comparisons, `len` of a
  string/array literal, literal conversions, `!`/`-` of constants).
  Division/modulo by a constant zero is **never** folded — it still
  traps at runtime. Short-circuit folds keep required evaluation.
- Identities (`x+0`, `x*1`, `x/1`, `x*0` only when `x` cannot trap).
- Dead branches (`if true/false`, `for false`), dead code after `ret`,
  dead-function elimination (only what `main` and global initialisers
  reach is emitted — but everything is still type-checked first).
- Inlining (Python only): pure, single-`ret`-expression, ≤14 AST nodes,
  no calls except `len`/conversions, no aggregates, never a body
  reading a global (call-site shadowing capture). An argument used
  more than once is inlined only if variable/literal.
- Strength reduction: `x * 2^k` (either side) → shift; `u8` `/`/`%` by
  `2^k` → shift/mask. Shift/bitwise operators exist in the source
  (i64-only); write the
  multiply/divide and let this fire.
- Provable bounds-check elimination, exactly two shapes: literal index
  into a string/array literal in range, and `xs[i]` inside
  `for i in 0..len(xs)` where `xs` is a plain variable. Write loops in
  that exact shape for hot code; do not reassign `xs` inside such a loop
  (the proof assumes the length is stable).
- Register allocation: first scalar params/locals/loop
  variables go in callee-saved registers (RISC-V `s1`–`s6`, x86-64 `rbx`,
  `r12`–`r15`); slices always live in frame slots. Source order decides,
  so declare hot scalars early.
- Float register allocation: first eight `f64` params/locals go in
  `xmm8`–`xmm15` (x86-64) / `fs0`–`fs7` (RISC-V), spilled around
  calls where the ABI makes them caller-saved; pure `f64`
  arithmetic trees (no calls in the tree) evaluate in float temp
  registers. Declare hot floats early; keep call-free arithmetic
  in one expression. Vectorisation: x86-64 AVX2 4-lane behind
  runtime cpuid/xgetbv dispatch (trip >= 16) with SSE2 2-lane
  fallback (`--no-avx2` forces SSE2) for proven `0..len(x)`
  map/fill/copy and i64 sum idioms, runtime overlap/length
  guards with scalar fallback; f64 reductions never
  reassociated, no FMA (SPEC §10, bench/VECTORISATION.md).
- Tail calls (§6) and peephole cleanup (push/pop pairs, self-moves,
  jump-to-next-label).
- Defined behaviour is preserved: a folded expression traps exactly when
  the unfolded one would; overflow wraps identically. Measured on
  `examples/bench.tok`: x86-64 0.583 s → 0.131 s (4.5×); risky
  77 915 155 → 20 528 815 instructions retired (3.8× fewer).

## 12. Known quirks — write around these

Old optimiser quirks fixed (2026-12-13): narrow wrap identical
opt/`--no-opt` on the proven targets,
`if`-shadowing does not leak, `i64`-min/`-1` wraps on x86-64,
register budget checked pre-optimisation. Guarded by
`tests/run_differential.py`. Remaining:

1. **Adjacency parsing.** `ret` + next-line expression returns it;
   a statement starting `-`/`[`/`(` continues the previous
   expression. Use `;` when in doubt.
2. Writing through a string literal or `arg()` slice compiles and
   faults (§8). Copy first.

## 13. Idioms (string/collection patterns)

Prefer structs/enums (§3) and nested slices for tables
(`[][]u8`, §3). **(offset,len) into a byte pool** is still the
leaner shape when every row lives in one allocation you append
to; a flat slice with computed indices (`grid[y*w+x]`) beats a
matrix of rows when the grid is rectangular and hot.

```tok
fn main() !io {
  pool := "albo"
  off := [0, 2]
  ln := [2, 2]
  score := [7, 9]
  for i in 0..len(off) {
    print(sub(pool, off[i], off[i] + ln[i]))
    print("="); print(score[i]); print(" ")
  }
  print("\n")
}
```

Output: `al=7 bo=9 ` (trailing space) then newline. For a growable table keep parallel
`alloc` slices plus a count and a capacity in globals, doubling on
growth; names are appended to a byte pool with their (offset,len)
recorded in two more parallel arrays.

**Buffer growth / string building**: arena memory is never freed, so
grow geometrically and keep the live length separately; finish with
`sub(buf, 0, n)`. String compare is just `out == "tok!"`:
slice `==` checks lengths, then bytes, stopping at the first
mismatch (the loop below is what it compiles to, roughly).

```tok
fn eq(a:[]u8, b:[]u8) -> bool {
  if len(a) != len(b) { ret false }
  for i in 0..len(a) { if a[i] != b[i] { ret false } }
  ret true
}
fn main() !io {
  buf := alloc(u8, 2)
  n := 0
  for c in "tok!" {
    if n == len(buf) {
      nb := alloc(u8, len(buf) * 2)
      for i in 0..n { nb[i] = buf[i] }
      buf = nb
    }
    buf[n] = c
    n += 1
  }
  out := sub(buf, 0, n)
  print(out); print(" "); print(eq(out, "tok!")); print(" ")
  print(eq(out, "tok")); print("\n")
}
```

Output: `tok! true false` then newline. Variants: append a slice with a
copy loop; append an integer by formatting digits into a small fixed
`alloc(u8, 20)` backwards, then copying; join with a pre-sized buffer
when lengths are known (`alloc(u8, len(a)+len(b))`, two copy loops) —
cheaper than growth when sizes are known.

**Sorting** a slice in place (insertion sort; note the short-circuit
guard and the exact `0..len(xs)` shape):

```tok
fn sort(xs:[]i64) {
  for i in 1..len(xs) {
    v := xs[i]
    j := i - 1
    for j >= 0 && xs[j] > v { xs[j + 1] = xs[j]; j -= 1 }
    xs[j + 1] = v
  }
}
fn main() !io {
  xs := [5, 2, 9, 1]
  sort(xs)
  for x in xs { print(x); print(" ") }
  print("\n")
}
```

Output: `1 2 5 9 ` (trailing space) then newline. For parallel arrays, swap every array at
the same indices; for records keyed by name, sort an index array
(`ord[i]`) instead of moving data.

**Parsing** bytes: char literals are `u8`, so digit/letter tests are
range comparisons; convert with `i64(c - '0')`.

```tok
fn parse(s:[]u8) -> i64 {
  n := 0
  for c in s {
    if c < '0' || c > '9' { ret -1 }
    n = n * 10 + i64(c - '0')
  }
  ret n
}
fn main() !io {
  print(parse("4207")); print(" "); print(parse("4x")); print("\n")
}
```

Output: `4207 -1` then newline. Sentinel `-1` (or a separate `bool`
result via a global) is the error-value substitute; pick sentinels
outside the valid range and check them at every call site.

More patterns, in words: **state machines** — `i64` state constants plus
`if`/`else if` chains (no enum/match); **optional** — value + `bool`
present flag in parallel arrays/globals; **hash table** — parallel
`keys_off/keys_len/vals/used` arrays, hash = multiply-and-`% cap`
(capacity a power of two, `%` is the mask substitute), linear probing
with `for` + `break`; **stack/queue** — `alloc` slice + count, push/pop
by index; **file slurp and scan** — `data := readfile(path)`, then one
pass with index arithmetic and `sub` views for tokens (no copying);
**argv parsing** — loop `for i in 1..nargs()`, compare `arg(i)` with
literals via `eq` above; **formatting** — `print` each piece in order,
`print("\n")` explicitly; there is no format string to get wrong.

## 14. Common mistakes → exact compiler errors

Errors are `tokc: FILE: line N: MESSAGE`, exit 1. Fix by the right column.

| Mistake | Exact message | Fix |
|---|---|---|
| print in pure fn | `print needs !io on the function signature` | add `!io` |
| call `!io` fn from pure fn | `show has !io; caller main must declare !io` | add `!io` to caller, up the chain |
| mix `i64`+`u8` | `+: i64 and u8 differ (no implicit conversion; write i64(x))` | convert one side explicitly |
| assign wrong type | `assignment: expected i64, got u8 (no implicit conversion; write i64(x))` | `x = i64(y)` |
| nested-slice equality | `slice equality needs scalar elements, got [][]u8` | compare rows in a loop (`xs[i] == ys[i]`) |
| ptr type | `unknown type` | DO NOT EMIT list (§0) |
| `-> void` | `unknown type 'void' (subset: i64 i32 u8 bool []T)` | omit the return type |
| `[]` with no slice context | `empty array literal has no element type here …` | give it a context (`f([])`, `ret []`, `xs == []`) or `alloc(T, 0)` |
| `i32`/`u8` index | `index: expected i64, got i32 (no implicit conversion; write i64(x))` | `xs[i64(i)]` |
| integer condition | `if condition must be bool` | `if x != 0` |
| redeclare same scope | `x already declared in this scope` | assign, or rename/shadow in inner block |
| use before declare | `unknown variable y` | declare with `:=` first |
| call undefined | `unknown function f` | define it (order does not matter) |
| wrong arity | `f takes 1 arguments, got 0` | match the signature |
| missing return | `f may reach its end without ret` | add `ret` (also after `exit(...)`) |
| return value from void | `void function returns a value` | bare `ret`, or declare a return type |
| bare ret in value fn | `ret needs a i64 value` | `ret expr` |
| bad alloc | `alloc is written alloc(T, n), T = i64/i32/u8/bool` | `alloc(u8, n)` |
| print a slice of ints | `print cannot print []i64` | loop and print elements |
| len of non-slice | `len(xs) takes one slice` | only slices have `len` |
| break outside loop | `break outside a loop` | restructure with `ret`/flag |
| duplicate parameter | `duplicate parameter a` | rename (also vs. globals, §5) |
| main with parameters | `main takes no arguments` | use `nargs()`/`arg(n)` |
| too many parameters | `f needs 7 argument registers; x86_64 subset allows 6` | ≤6 registers; bundle via globals/slices |
| nesting too deep | `expression nested too deeply` (also `blocks/type nested too deeply`) | parser nesting cap is 4096 in both compilers; flatten with named locals/fns |
| bitwise on f64/u8/bool | `bitwise/shift needs i64 operands ... i64-only` | convert with `i64(x)` |
| `x++` | `unexpected '+'` | `x += 1` |
| typed declaration | `unexpected ':'` | `x := expr`, force type via initialiser |
| bad string escape | `bad escape` | only `\n \t \r \0 \\ \" \'` |
| multi-char literal | `char literal is one character` | string `"ab"` or single char |
| bool arithmetic | `+: bool and int differ (no implicit conversion; write bool(x))` | helper fn / `if` |
| chained comparison | `<: bool and int differ (no implicit conversion; write bool(x))` | `a < b && b < c` |
| for-in over non-slice | `for-in needs a slice, got int` | range loop or slice |
| store void | `cannot store void` | call as a statement |
| literal out of range | `ret: 300 does not fit in u8` | convert/wrap explicitly, fix value |
| name is a builtin | `print is a builtin name` | rename |
| `__` name | `__x: names starting __ are reserved` | rename |

Runtime (not compile) failures are only the four traps in §4.1 plus
stack overflow from deep non-tail recursion and faults from writing
read-only string/argv memory. If a program compiles, those are the whole
failure surface.

## 15. Token economy (write terse, stay correct)

- `:=` inference, no semicolons, no `let mut`, no headers, no format
  strings: the language already spends the minimum; do not re-add
  ceremony. One statement per line, short names for locals (`xs`, `n`,
  `buf`, `i`), descriptive names only for functions/globals.
- Prefer `for x in xs` over index loops when the index is unused;
  `for i in 0..len(xs)` when it is (also the bounds-check-provable
  shape). Prefer `x += 1` (only option), early `ret` over nested `else`,
  `else if` chains over nested `if`.
- `print` pieces in order instead of building strings:
  `print("n="); print(n); print("\n")` on one line with `;` separators.
- Keep values `i64` unless a byte/32-bit representation is the point;
  every narrow value costs conversions at each boundary. Keep literals
  bare (they adapt) instead of `i64(5)`.
- Bundle state to fit 6 argument registers: parallel slices and globals
  are cheaper than wide signatures, and slices carry their length, so
  never pass a separate length.
- Comments cost tokens; spend them on invariants (arena budget, sentinel
  meanings, why a global exists), not narration. The compiler annotates
  assembly with source lines for free.
- Correctness beats brevity at the known cliffs: explicit conversion
  rather than a mixed-type expression that fails; `;` after bare `ret`
  and before operator-led lines; multi-statement helper bodies when
  narrow wrap must survive optimisation (§12); a final `ret` after
  `exit(...)` in value functions.

## 16. First-try checklist

1. One file, one `main` (no args; void/`i64`/`i32` return), every
   function/global defined once, no builtin/`__` names.
2. Nothing from the DO NOT EMIT list; types `i64 i32 u8 bool f64 []T !T` plus structs/enums.
3. Every binary op: same types both sides, or a bare in-range literal on
   one side. Conversions explicit. Indices, range bounds, `alloc`/`sub`
   counts are `i64`.
4. `!io` on every function that prints, does file/argv/exit work, or
   calls one that does — propagated to `main`.
5. Signatures within 6 argument registers (slice = 2).
6. Non-void functions return on every path the checker can see; bare
   `ret` only in void functions, written `ret;` or before `}`.
7. Loops: range `lo..hi` hi-exclusive and ascending; slice loop copies;
   `break`/`continue` inside loops; conditions `bool`.
8. Slices: no `==`, no writing string literals/`arg()` results, `sub`
   bounds valid, empty cases (`alloc(T,0)`, failed `readfile`) handled.
9. Arena budget: total `alloc`/array-literal/`readfile` bytes over the
   whole run < arena size (64 MiB default, `--arena-mib N`);
   no per-iteration allocation without reuse.
10. Division/modulo denominators provably non-zero or trap accepted;
    no `i64`-min/`-1`; wrap intended where overflow is possible.
11. Narrow (`u8`/`i32`) wrap not dependent on folded literal
    declarations (§12); literals in range everywhere.
12. Verify: compile `--target x86_64 --exe`, run, compare output/exit
    code; compile `--target riscv64 --exe`; re-run `--no-opt` and
    require identical behaviour. Read the annotated `.s` if unsure.

## 17. Bootstrap / self-host facts

`tokc.tok` is the whole compiler in Tok (lexer, parser, checker,
optimiser, codegens for riscv64/riscv64-linux/x86_64/x86_64-windows/x86_64-macos),
bootstrapped by `tokc.py`. It does NOT emit `arm64-macos` — that
target is `tokc.py`-only in this stage, so parity claims exclude it.
It implements the same subset, checker, and headline optimisations
minus inlining, register allocation, and peephole (§11), emits
assembly only (no `--exe`/`--elf`; assemble/link with clang+ld /
lld-link / ld64.lld), and takes
`tokc prog.tok [--target riscv64|riscv64-linux|x86_64|x86_64-linux|x86_64-windows|x86_64-macos] [--no-opt] [--no-avx2] [--lib] [--arena-mib N] [-o out]`
(`-o` is a base name in both compilers: a trailing
`.elf`/`.exe`/`.s`/`.wasm` is stripped, then `.s` — or
`.wasm` on the wasm target — is appended, so `-o hello`,
`-o hello.s` and `-o hello.elf` all write `hello.s`;
unwritable output is `tokc: cannot write …`, exit 1.
Usage error: message on stderr, exit 2; its RISC-V build in risky has
no filesystem/argv, so it prints usage and exits 2 — self-hosting runs
natively). Bootstrap proof: stage 0 `tokc.py` compiles `tokc.tok` to
`A.elf`; `A` compiles `tokc.tok` to `B.s`; `B` (assembled/linked)
compiles `tokc.tok` to `C.s`; `B.s` and `C.s` are byte-identical,
sha256 beginning `5589a365…` — the fixpoint. Sizes: `tokc.tok` 2 806
lines / 76 971 chars / 18 424 lexical tokens; `tokc.py` 1 743 lines /
77 346 chars / 20 047 tokens (Tok version: more lines, fewer tokens,
the backends plus checker). Each stage compiles `tokc.tok` in ~0.02 s.
Tests: `tests/run_tests.py` 234 passed, `tests/run_selfhost.py` 67
passed; every run-case executes on both proven targets (RISC-V,
x86-64 Linux), optimised and not.
Examples in `examples/`: `hello`, `fib`, `fizzbuzz`, `primes`,
`strings`, `structs`, `bench` — all run identically on both proven
targets (Windows/macOS cross-built only). Design
rationale and the full future spec (structs, match, errors, extern,
named arenas) are in `SPEC.md`; when SPEC and this file disagree about
what compiles today, this file (the subset) wins.

## 18. Promises — math proofing for security [phases 1-4, EMIT with --prove]

`promise`/`ensures` on a fn signature plus struct/loop
`invariant` clauses, proved before code runs, compile-time
only, zero runtime cost (SPEC §6.4, `docs/PROOF.md`):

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

Status: **phases 1-4 landed in both compilers (phase 4
finishing) — EMIT allowed.**
`promise`/`ensures`/`decreases`/`invariant` are reserved
keywords, parsed
by `tokc.py` AND `tokc.tok` (fn clauses after the effect,
before the body, each at most once; one struct invariant after
the fields; loop invariant before the loop body; `extern fn`
clauses rejected). Clauses/invariants are **always
shape-validated** (even without `--prove`): pure non-`!io` fn,
params/return `i64`/`[]i64`/struct-of-`i64`/`[]i64`-fields
or `!T` of those,
`ensures` required with `promise`/`decreases`, invariant
typechecked in scope (ghost `seen`/`count` only in a for-slice
invariant; element var not referenceable there). Clause atoms:
params, `p.field`, `ret`/`ret.field`, `sum(xs)`, `len(xs)`,
`each(xs)` as a top-level conjunct comparison; `sum`/`each`
promise-only in ordinary code unless shadowed by a user fn;
`ensures` params mean entry values. Compile with `--prove`
(either compiler) to prove before codegen: struct invariant
assumed on entry, proved on exit even without clauses; loop
invariants by initiation/preservation/exit (for-cond/recursion
partial correctness without `decreases`; loop without
invariant and bound/slice mutation rejected); linear arithmetic
(Fourier–Motzkin) plus product/division atoms, overflow
obligations on every intermediate, counterexample for i64
fns. Without
`--prove` the proof is NOT run — always pass it for promise
code. Zero runtime cost: assembly identical modulo source
comments. Ledger example: `python3 tokc.py
proof/examples/ledger.tok --prove`. Phase 3 landed: proved-fn
calls (whole RHS of decl/assign/`ret`; callee `promise`
checked at the call site, `ensures` assumed), element
mutation/reads `xs[i]` (bounds proved, `sum` updates, `each`
bounds kept or weakened by the delta), division/modulo in the
body (nonzero + no `i64lo / -1` proved; constant divisor
exact, variable divisor sign/bound facts), and `!T`
params/return (`ok(ret)`/`err(ret)` in clauses, `ok(v)`/
`err(c)`/`?`/`match` in the body). Phase 4 landed:
`decreases <expr>` termination (nonnegative, strictly
decreasing at recursive/mutual calls — total correctness with
it, partial without), `invariant F decreases E` on for-cond
loops, `break`/`continue`/`ret` in proved loops, nested i64
proved-fn calls in expressions, nonlinear `x * y` with
provable sign/bounds, division/modulo and element reads in
clauses (guard first: `b != 0 && a / b >= 0`). DO NOT EMIT
in a proved fn: a call to an unproved fn, a call inside a
clause, a struct/`!T`/slice-returning/mutating/disjunctive
call nested in an expression (bind it first), unbounded
`x * y`, `!io`/f64 promises.
