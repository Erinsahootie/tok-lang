# Tok for AI — dense reference

Tok is a one-file systems language for an AI author: few tokens, one way to
do each thing, no implicit conversions, no undefined behaviour, effects in
signatures, predictable source-annotated assembly. This file describes the
**implemented subset** (`tokc.py` and self-hosted `tokc.tok`), not future
design. Every ```tok block below is a complete program; plain fences are
fragments. Generate only what this file marks implemented.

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
python3 tokc.py prog.tok --target x86_64 --elf   # static x86-64 Linux ELF + .s
python3 tokc.py prog.tok --elf -o out.elf        # writes out.s and out.elf
python3 tokc.py prog.tok --no-opt                # naive reference mapping
```

`-o` strips a trailing `.elf`/`.s`, then appends `.s` (and `.elf` with
`--elf`). Assembly-only needs no assembler. `--elf` needs `clang`+`ld`
(x86-64) or `clang --target=riscv64 -march=rv64im -mabi=lp64`+`ld.lld`
(RISC-V). Compile errors: `tokc: prog.tok: line N: MESSAGE` on stderr,
exit 1; bad CLI usage exits 2. Same source, both targets, unless §10 says
otherwise. Default to writing code valid on **both**: that means the
x86-64 argument-register budget (6) even when targeting RISC-V (8).

### DO NOT EMIT — specified, not implemented

Floats (`f32`/`f64`), `ptr T`, structs, enums, `match`, error values
(`!T`, `?`), shifts `<<`/`>>`, bitwise `& | ^ ~`,
nested slices (`[][]u8`), modules/imports, named arenas/`defer`/free,
string interpolation, user effects other than `!io`. Also absent by
design, forever: `++`/`--`, ternary, comma operator, macros, headers,
classes, exceptions, GC, borrow checker, `goto`, format strings, implicit
conversions, operator overloading, function values/closures, stdin builtin,
methods/member access (`.`), type annotations on declarations, `const`.
Workarounds: shifts/bitwise via `*`/`/`/`%` by powers of two; structs via
parallel arrays (§13); nested data via flat slice + index arithmetic;
optional/error via sentinel + separate `bool`; string building via arena
buffer (§13).

> **Update — `extern fn` is implemented** (both compilers,
> fixpoint intact; SPEC §9). Emit it when C interop is wanted:
> `extern fn puts(s:[]u8) -> i32 !io` — no body, scalar/`void`
> return only (slice return is a compile error), slice params
> cross as (ptr, len) two C arguments, pointers are `i64`
> (`addr(xs)` for a slice address / out-params; C structs are
> `alloc(u8, n)` byte buffers at ABI offsets), arguments past
> the registers spill to the stack (max 16 slots), `!io` only
> if declared. x86-64 extern programs get a C `main` and link
> via clang/libc (`tokc.py --elf --link X11`); RISC-V emits the
> call with no libc to resolve it. No C callbacks into Tok.
> Also implemented: the `addr(xs) -> i64` builtin. Worked
> example: `ide.tok` in tok-native-ide (a GUI IDE in Tok over Xlib).

## 1. Lexical rules

- Comments `//` to end of line. No block comments.
- Identifiers `[A-Za-z_][A-Za-z0-9_]*`. Keywords: `fn ret if else for in
  break continue true false extern` (`extern fn` C interop IS
  implemented — see the note below this list).
  Type/builtin names (`i64 i32 u8 bool print len alloc sub readfile
  writefile nargs arg exit eprint`) are contextual identifiers; defining a
  function/global with a builtin name is an error (`print is a builtin
  name`), and names starting `__` are reserved (`__x: names starting __
  are reserved`). Never name anything `i64`/`i32`/`u8` either: calls to
  those names always parse as conversions.
- Integer literals: decimal or `0x` hex, `_` separators anywhere in the
  digits (`1_000_000`, `0xff`). No suffixes, no binary/octal, no floats.
  A literal is *untyped* until context types it (§4). Negative numbers are
  unary minus applied to a literal, not a literal.
- Char literals `'a'`, `'\n'`: exactly one character/escape, type `u8`.
  `print('a')` prints `97`, not `a`.
- String literals `"..."`: type `[]u8`, compile-time length, **not**
  NUL-terminated, stored in read-only data. Escapes only
  `\n \t \r \0 \\ \" \'`. Raw newline inside is an error
  (`newline in string`); unknown escape is `bad escape`. Non-ASCII text is
  UTF-8 bytes; `len` and indexing count bytes.
- Statements need no terminator; `;` is accepted and ignored (also between
  top-level items). Blocks `{ }` introduce a scope. Whitespace/newlines
  are otherwise insignificant — which creates adjacency traps (§12):
  `ret` on its own line followed by an expression returns that expression;
  an expression statement followed by a line starting `-`, `[`, `(` etc.
  continues the expression. Use `;` or restructure when in doubt.
- Operators/punctuation, complete list: `-> .. := == != <= >= && || += -=
  *= ( ) { } [ ] , : ; + - * / % < > = ! .` (`.` alone is lexed but has no
  valid use). Single `&`/`|`/`^`/`~`/`?`/`$`/`#`/`@` give
  `unexpected character '&'` (with the actual character).

## 2. Grammar (implemented subset, complete)

```
Program  ::= { Global | Fn | ";" }
Global   ::= IDENT ":=" Expr
Fn       ::= "fn" IDENT "(" [ Param { "," Param } ] ")"
             [ "->" Type ] [ "!io" ] Block
Param    ::= IDENT ":" Type
Type     ::= Scalar | "[]" Scalar
Scalar   ::= "i64" | "i32" | "u8" | "bool"
Block    ::= "{" { Stmt [";"] | ";" } "}"
Stmt     ::= "ret" [ Expr ]                  (* bare only before } or ; *)
           | "if" Expr Block [ "else" ( Block | IfStmt ) ]
           | "for" IDENT "in" Expr ".." Expr Block     (* range *)
           | "for" IDENT "in" Expr Block               (* slice *)
           | "for" Expr Block                          (* while *)
           | "break" | "continue"
           | IDENT ":=" Expr                           (* declare *)
           | ( IDENT | Index ) ("="|"+="|"-="|"*=") Expr
           | Expr                                      (* usually a call *)
Expr     ::= Or
Or       ::= And { "||" And }
And      ::= Cmp { "&&" Cmp }
Cmp      ::= Add { ("=="|"!="|"<"|"<="|">"|">=") Add }
Add      ::= Mul { ("+"|"-") Mul }
Mul      ::= Unary { ("*"|"/"|"%") Unary }
Unary    ::= ("-"|"!") Unary | Postfix
Postfix  ::= Atom { "[" Expr "]" }
Atom     ::= INT | CHAR | STRING | "true" | "false" | IDENT
           | IDENT "(" [ Expr { "," Expr } ] ")"       (* call/builtin *)
           | "[" Expr { "," Expr } "]"                 (* array literal *)
           | "(" Expr ")"
```

Consequences: no trailing commas anywhere; calls only on bare names (no
function values); `else if` is sugar for a nested `if` in the else branch;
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
| `[]T` | slice, T ∈ {i64,i32,u8,bool} | (ptr,len) pair, always together |
| void | no value | return position only, written by omission |

No nested slices: `[][]u8` → `nested slices are not in the subset`.
`[]bool` is legal (alloc/array/for-in/index) but not printable. A slice
can never lose its length; there is no bare pointer, no null, no slice
equality/comparison/arithmetic. Slice assignment copies the (ptr,len)
pair and **aliases** the elements.

### 3.1 No implicit conversions

Binary operands must have identical types; assignment, `ret`, arguments,
and array elements must match exactly. The sole exception: an untyped
integer literal adapts to the required integer type **if it fits**:

```
x := u8(200)     // decl: type u8 (but see optimiser quirk, §12)
y := x + 1       // literal 1 adapts to u8; y is u8
z := x + i64(1)  // ERROR: +: u8 and i64 differ (...)
```

Adaptation contexts: binary op with a typed other side, assignment,
`ret`, call argument, array elements after the first, index, range
bounds, `sub`/`alloc`/`arg`/`exit` numeric arguments (all `i64`).
Literal ranges: `u8` 0..255, `i32` −2³¹..2³¹−1, `i64` −2⁶³..2⁶³−1; a
direct out-of-range literal is rejected (`ret: 300 does not fit in u8`).
Keep every literal in range for its context even inside compound
expressions (`x + 300` with `x:u8` is not range-checked and misbehaves
under optimisation; §12). A literal with no typed context defaults to
`i64` (declaration, global, both sides of a binary op, first array
element). A literal never adapts to `bool` or a slice
(`integer literal is not bool` in the relevant `what:` prefix form).

Declaration type inference: literal→`i64`, char→`u8`, string→`[]u8`,
bool→`bool`, array literal→`[]`+first-element type, index→element type,
comparison/`&&`/`||`/`!`→`bool`, arithmetic/unary `-`→operand type,
call→return type, `len`→`i64`, `alloc(T,n)`→`[]T`, `sub`→input slice
type. There is no way to annotate: `x:i64 := 1` is a syntax error
(`unexpected ':'`). To force a narrow type, initialise from a conversion,
parameter, index, or call returning it — and read §12 before trusting
`x := u8(200)` to wrap.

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

Output: `-1294967296 44 -3 -1 1 97 true` then newline. Note the helper
bodies use two statements so the optimiser does not inline-and-fold them
into untyped literals (§12).

## 4. Expression semantics

Precedence (low→high): `||`, `&&`, comparison, `+ -`, `* / %`, unary
`- !`, indexing, calls. Binary ops are left-associative. Parentheses
group; they cost nothing at runtime.

- Arithmetic `+ - *` and unary `-` on `i64`/`i32`/`u8` **wrap** modulo
  2ⁿ, defined on both targets, optimised or not. Compound `+= -= *=`
  wraps the same way. No `/=`/`%=`.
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
  must match/adapt. `[]` → `empty array literal has no element type`;
  use `alloc(T, 0)` for an empty slice. `[u8(1), 2]` is `[]u8`;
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
no recovery, no stack trace, no error value. One hardware caveat:
`i64` minimum `/ -1` (and `% -1`) wraps on RISC-V but raises SIGFPE on
x86-64 despite the wrap rule — never emit it; guard or widen logic
manually. (`i32`/`u8` cannot hit this; they are computed in 64-bit
registers and wrapped after.)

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
x += e  x -= e  x *= e     integers only; also xs[i] += e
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
  Parameters are one scope: duplicate parameter names error, and —
  implementation quirk — a parameter may not share a global's name
  (`duplicate parameter g`); a local declaration may shadow a global or
  parameter. Loop variables live in their own scope wrapping the body.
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
  widening signatures. (The check runs after optimisation: a dead or
  inlined-away over-budget function may slip through optimised builds;
  do not rely on it.) Return values: scalar in `a0`/`rax`, slice in
  (`a0`,`a1`)/(`rax`,`rdx`).
- `main` takes no arguments (`main takes no arguments`), returns void
  (omit), `i64`, or `i32` (`main must return void, i64 or i32`); the
  value's low byte is the process exit code; void main exits 0. Exactly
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

## 7. Globals

Top-level `name := expr`, same inference as locals. Initialised in source
order before `main`, in an `!io` context (initialisers may print, read
files, call any function). An initialiser may use **earlier** globals
only. Globals are mutable and visible in every function; locals may
shadow them, parameters may not reuse their names (§5). Duplicate global
→ `duplicate global g`; global/function name clash →
`g is both a global and a function`. Each global occupies a 16-byte BSS
slot (scalar in the first 8 bytes; slice as ptr+len), zero before its
initialiser runs. Two quirks to avoid: (1) a global initialiser calling a
small pure function that reads a global can crash the Python compiler
(optimiser inlining into the initialiser) — inline the expression
yourself or make the call non-trivial; (2) `g := u8(200)` loses its `u8`
wrap under optimisation, exactly like a local (§12) — initialise narrow
globals from a non-literal or re-wrap at use sites. Globals are the
sanctioned shared state: compiler tables, buffers, counters, and the
escape hatch for the argument-register limit all live here. Keep them at
the top of the file, initialised in dependency order.

## 8. Memory: one arena, slices everywhere

- `alloc(T, n)` → `[]T`, T ∈ {i64,i32,u8,bool} written literally as a
  type name (`alloc is written alloc(T, n), T = i64/i32/u8/bool`
  otherwise), `n:i64` (literal adapts). One global bump arena: 64 MiB of
  BSS, 16-byte aligned, **never freed**, no per-object free, no GC, no
  borrow checker. Fresh arena memory is zero-filled (BSS), so first-use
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
  allocates per iteration will exhaust 64 MiB — allocate once outside,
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
| `sub(xs,lo,hi)` | []T,i64,i64 → []T | no | bounds-checked aliasing view |
| `i64(x)` `i32(x)` `u8(x)` | int → int | no | explicit conversion (§3.2) |
| `readfile(path)` | []u8 → []u8 | yes | whole file into arena; **empty slice on any failure** |
| `writefile(path,data)` | []u8,[]u8 → bool | yes | create/truncate, write all; `false` on failure |
| `nargs()` | → i64 | yes | argument count **including program name** |
| `arg(n)` | i64 → []u8 | yes | argv[n]; empty slice if out of range (incl. negative) |
| `exit(code)` | i64 → void | yes | terminate immediately, low byte is exit code; never returns |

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

Target differences (the only ones):

| | x86-64 Linux | bare-metal RISC-V (risky) |
|---|---|---|
| `print` | `write(1,…)` syscall | bytes to UART `0x10000000` |
| `eprint` | `write(2,…)` | UART, identical to `print` |
| `readfile` | `openat`/`fstat`/`read`/`close` syscalls | always empty slice |
| `writefile` | `openat(O_CREAT\|O_TRUNC\|O_WRONLY, 0644)`/write/close | always `false` |
| `nargs()` | real argc (≥1) | `0` |
| `arg(n)` | real argv slice | always empty slice |
| `exit(c)` / main return | `exit` syscall | `ebreak`, `a0=0xdead`, `a1=code` |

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
  `# tok line N: <source line, trimmed, ≤90 chars>`. Optimisations that
  remove code say so (`# bounds check proven, omitted`,
  `# strength: *8 as shift`). Function label = function name, except
  `main` → `tok_main`; runtime labels start `__` (`__print_i64`,
  `__alloc`, `__trap_bounds`, `__init_globals`, `__g_<global>`,
  `.Lstr<N>`).
- Representations, always: scalar in primary register (`a0`/`rax`),
  slice (ptr,len) in (`a0`,`a1`)/(`rax`,`rdx`); `i32` sign-extended,
  `u8` zero-extended, `bool` 0/1. Element sizes: i64 8, i32 4, u8/bool 1.
  Locals/params: one distinct frame slot per declaration in source order,
  never reused (slices 16 bytes); params spilled from argument registers
  on entry. `--no-opt` is exactly this naive mapping with push/pop
  expression evaluation and every bounds check present — the reference
  semantics.
- x86-64: GAS Intel syntax (`.intel_syntax noprefix`), static ELF,
  `_start`, no libc, no dynamic linking. Runtime switches to its own
  16 MiB BSS stack, records argc/argv, runs `__init_globals`, calls
  `tok_main`, exits via syscall 60. Print is syscall 1 (`write`);
  file builtins use `openat` 257, `fstat` 5, `read` 0, `close` 3.
- RISC-V: RV64IM, lp64. Bare-metal ELF linked at `0x80000000`
  (`ENTRY(_start)`; `.text .rodata .data .bss` in that order), own
  16 MiB stack, UART at `0x10000000` (byte stores), halt via `ebreak`
  with `a0=0xdead` and exit code in `a1` (traps: `a1=1`). No interrupts,
  threads, or syscalls are used or available to Tok code.
- Both: 64 MiB arena + 16 MiB stack in BSS, so binaries are small on
  disk but reserve ~80 MiB of address space. Behaviour (output, traps,
  exit codes) is identical across targets and optimisation levels, with
  the documented exceptions: host builtins (§9), `eprint` destination,
  `i64`-min/`-1` on x86-64 (§4.1), and the §12 quirks.

## 11. Optimiser

On by default; `--no-opt` disables everything below. Python `tokc.py`
does all of it; self-hosted `tokc.tok` does the same **minus inlining,
register allocation, and peephole** (its locals stay in frame slots, so
its output is slower on hot loops but byte-deterministic — §15).

- Constant folding (arithmetic with wrapping, comparisons, `len` of a
  string/array literal, literal conversions, `!`/`-` of constants).
  Division/modulo by a constant zero is **never** folded — it still
  traps at runtime. Short-circuit folds keep required evaluation.
- Identities (`x+0`, `x*1`, `x/1`, `x*0` only when `x` cannot trap).
- Dead branches (`if true/false`, `for false`), dead code after `ret`,
  dead-function elimination (only what `main` and global initialisers
  reach is emitted — but everything is still type-checked first).
- Inlining (Python only): pure, single-`ret`-expression, ≤14 AST nodes,
  no calls except `len`/conversions; an argument used more than once is
  inlined only if it is a variable/literal. Inlining is why a tiny
  helper may not appear in the assembly — and why §12's fold quirks bite.
- Strength reduction: `x * 2^k` (either side) → shift; `u8` `/`/`%` by
  `2^k` → shift/mask. No shift operators exist in the source; write the
  multiply/divide and let this fire.
- Provable bounds-check elimination, exactly two shapes: literal index
  into a string/array literal in range, and `xs[i]` inside
  `for i in 0..len(xs)` where `xs` is a plain variable. Write loops in
  that exact shape for hot code; do not reassign `xs` inside such a loop
  (the proof assumes the length is stable).
- Register allocation (Python only): first scalar params/locals/loop
  variables go in callee-saved registers (RISC-V `s1`–`s6`, x86-64 `rbx`,
  `r12`–`r15`); slices always live in frame slots. Source order decides,
  so declare hot scalars early.
- Tail calls (§6) and peephole cleanup (push/pop pairs, self-moves,
  jump-to-next-label).
- Defined behaviour is preserved: a folded expression traps exactly when
  the unfolded one would; overflow wraps identically. Measured on
  `examples/bench.tok`: x86-64 0.583 s → 0.131 s (4.5×); risky
  77 915 155 → 20 528 815 instructions retired (3.8× fewer).

## 12. Known quirks — write around these

These are implementation facts of the current compilers, verified
against `tokc.py`. Correct-first-try code avoids depending on any of
them; where a workaround exists it is given.

1. **Folded narrow declarations lose wrap.** `x := u8(200)` then
   `x += 100` prints `300` optimised, `44` with `--no-opt`: the optimiser
   folds `u8(200)` to an untyped literal, and codegen then treats `x` as
   `i64`. Same for `i32(...)`, narrow globals, and tiny pure helpers
   returning a folded narrow value that get inlined
   (`fn f() -> u8 { ret u8(200) }`). Workarounds: derive narrow values
   from a parameter, index, `alloc` element, or multi-statement function
   (not inlined); or re-wrap at the use site (`print(u8(x + 100))`); or
   just use `i64` and mask with `% 256` where wrap is the point. When
   wrap matters, test optimised **and** `--no-opt` and require agreement.
2. **Compound literals are not range-checked.** Only a *direct* literal
   in an adaptation context is range-checked (§3.1). `x + 300` for
   `x:u8`, or `ret -1` from a `u8` function, compiles; combined with
   quirk 1 the result can be a non-wrapped value. Keep literals in range
   for their type, always.
3. **Parameter/global name clash** errors as `duplicate parameter`
   (§5), despite shadowing being allowed for locals. Rename the parameter.
4. **Global initialiser + inlined helper reading a global** can crash
   `tokc.py` with a Python traceback (§7). Restructure the initialiser.
5. **`i64` minimum `/ -1` / `% -1`** SIGFPEs on x86-64 (§4.1).
6. **Adjacency parsing.** No terminators means `ret` followed by an
   expression on the next line returns it; a statement starting with `-`,
   `[`, or `(` continues the previous expression. End bare `ret` with
   `;`, and put `;` after expression statements when the next line starts
   with an operator-like token.
7. **Argument-register check is post-optimisation** (§6): dead/inlined
   over-budget functions may compile optimised and fail `--no-opt` or on
   the other target. Stay within 6 registers unconditionally.
8. Writing through a string literal or `arg()` slice compiles and faults
   (§8). Copy first.

## 13. Idioms (the struct/enum/string substitutes)

**Parallel arrays** replace structs; **(offset,len) into a byte pool**
replaces nested slices and string tables; a flat slice with computed
indices replaces 2-D arrays (`grid[y*w+x]`).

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
`sub(buf, 0, n)`. String compare is a length check plus a byte loop —
there is no `==` for slices.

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
| nested slice | `nested slices are not in the subset` | flat slice + offsets (§13) |
| float/ptr/struct type | `unknown type 'f64' (subset: i64 i32 u8 bool []T)` | DO NOT EMIT list (§0) |
| `-> void` | `unknown type 'void' (subset: i64 i32 u8 bool []T)` | omit the return type |
| empty array literal | `empty array literal has no element type` | `alloc(T, 0)` |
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
| bitwise/shift ops | `unexpected character '&'` (etc.) | `*`/`/`/`%` by powers of two |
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
2. Nothing from the DO NOT EMIT list; types only `i64 i32 u8 bool []T`.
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
   whole run < 64 MiB; no per-iteration allocation without reuse.
10. Division/modulo denominators provably non-zero or trap accepted;
    no `i64`-min/`-1`; wrap intended where overflow is possible.
11. Narrow (`u8`/`i32`) wrap not dependent on folded literal
    declarations (§12); literals in range everywhere.
12. Verify: compile `--target x86_64 --elf`, run, compare output/exit
    code; compile `--target riscv64 --elf`; re-run `--no-opt` and
    require identical behaviour. Read the annotated `.s` if unsure.

## 17. Bootstrap / self-host facts

`tokc.tok` is the whole compiler in Tok (lexer, parser, checker,
optimiser, both codegens), bootstrapped by `tokc.py`. It implements the
same subset, checker, and headline optimisations minus inlining,
register allocation, and peephole (§11), emits assembly only (no
`--elf`; assemble/link with clang+ld), and takes
`tokc prog.tok [--target riscv64|x86_64] [--no-opt] [-o out.s]`
(usage error: message on stderr, exit 2; its RISC-V build in risky has
no filesystem/argv, so it prints usage and exits 2 — self-hosting runs
natively). Bootstrap proof: stage 0 `tokc.py` compiles `tokc.tok` to
`A.elf`; `A` compiles `tokc.tok` to `B.s`; `B` (assembled/linked)
compiles `tokc.tok` to `C.s`; `B.s` and `C.s` are byte-identical,
sha256 beginning `5589a365…` — the fixpoint. Sizes: `tokc.tok` 2 806
lines / 76 971 chars / 18 424 lexical tokens; `tokc.py` 1 743 lines /
77 346 chars / 20 047 tokens (Tok version: more lines, fewer tokens,
both backends plus checker). Each stage compiles `tokc.tok` in ~0.02 s.
Tests: `tests/run_tests.py` 120 passed, `tests/run_selfhost.py` 37
passed; every run-case executes on both targets, optimised and not.
Examples in `examples/`: `hello`, `fib`, `fizzbuzz`, `primes`,
`strings`, `bench` — all run identically on both targets. Design
rationale and the full future spec (structs, match, errors, extern,
named arenas) are in `SPEC.md`; when SPEC and this file disagree about
what compiles today, this file (the subset) wins.
