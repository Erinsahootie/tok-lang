# Language Tour

The whole implemented language. For the friendly, thorough
version see *Programming in Tok* in the repository's `book/`
folder; for the formal version see `SPEC.md`.

## Values and types

Types: `i64`, `i32`, `u8`, `bool`, slices `[]T` (pointer +
length, always together), and your own structs/enums (below).
Strings are `[]u8`, not NUL-terminated. Char literals like `'a'`
are `u8` — exactly one byte, so `'é'` is an error (write `"é"`);
identifiers and digits are ASCII only. Source is bytes: a raw
non-UTF-8 byte in a string/comment round-trips unchanged.

**No implicit conversions, ever.** Binary operators need both
sides the same type; convert explicitly with `i64(x)`, `i32(x)`,
`u8(x)`. The one exception is an integer literal, which adapts to
context if it fits — and compilation fails if it does not.

Overflow **wraps**, defined, on both targets. Division truncates
toward zero; division by zero and out-of-bounds indexing **trap**
with a message and exit code 1. There is no undefined behaviour.

## Variables and globals

```tok
x := 41          // declare, type inferred (i64)
x += 1           // also -=  *=  /=  %=  (bitwise &= |= ^= <<= >>=)
```

Top-level `name := expr` declares a mutable global, initialised
in source order before `main`, visible everywhere; locals may
shadow it. An inner block may redeclare a name; the same scope
may not.

## Functions and effects

```tok
fn area(w:i64, h:i64) -> i64 { ret w * h }
fn greet() !io { print("hi\n") }
```

`!io` means the function does I/O; any caller must declare `!io`
too, so effects propagate visibly up the call chain. Return type
omitted means `void`. A non-void function that can reach its end
without `ret` is a compile error. Recursion is allowed; a call in
`ret` position is a tail call in optimised builds. `main` takes
no arguments and may return `void`/`i64`/`i32` as the exit code.

Functions are values too: `cb: fn(i64) -> i64`,
`on_click: fn(i64) !io`. Pass a top-level fn by name
(`apply(xs, twice)`), or an inline closure
`fn(x: i64) -> i64 { ret x + k }` capturing `k` by value into
an arena env (captures read-only; shared mutable state via a
captured slice or global). Where the fn type is known,
`fn(x) { ret x * x }` shorthand takes its types from context.
Effects are strictly invariant — a pure fn value never fits an
`!io` slot or vice versa. See `examples/closures.tok`.

## Control flow: one loop

```tok
if cond { } else if other { } else { }
for i in 0..n { }     // range, top excluded
for x in xs { }       // slice elements
for cond { }          // while-style
break
continue
```

One loop keyword, three header shapes. There is deliberately no
`++`: `i += 1` says exactly when the increment happens.

## Slices, strings, arena

```tok
xs := [10, 20, 12]        // array literal, arena-allocated
buf := alloc(u8, 256)     // []u8 from the arena
n := len(xs)              // i64
part := sub(xs, 1, 3)     // bounds-checked view
word := "assembly"        // []u8
```

The empty literal `[]` takes its slice type from context —
`f([])`, `ret []`, `xs = []`, `xs == []`
(`examples/empty-slices.tok`); with no context (`x := []`) it
is an error and `alloc(T, 0)` names the type. Trailing commas
are allowed in every comma-separated list (`[1, 2,]`,
`f(a, b,)`).

Allocation is from one bump arena (64 MiB by default;
`--arena-mib N`, 1..4096, sizes it): no garbage
collection, no per-object free, exhaustion traps. Indexing is
bounds-checked; the optimiser removes a check only when it can
prove the index in range.

## Printing, files, arguments

`print(x)` / `eprint(x)` accept integers, `bool`, and `[]u8`,
add no newline, and need no format string. Host builtins (all
`!io`): `readfile(path)`, `writefile(path, data)`, `nargs()`,
`arg(n)`, `exit(code)`. On bare-metal RISC-V there is no
filesystem or argv, so these return defined failure (empty slice
/ `false` / 0) instead of crashing.

Math builtins are pure `f64 -> f64` calls: `sqrt`, `fabs`,
`floor`, `ceil`, `round` (half-to-even), `trunc`, `fmin`, and
`fmax` are hardware instructions on every target; `sin`, `cos`,
`tan`, `asin`, `acos`, `atan`, `atan2`, `exp`, `log`, `log2`,
`log10`, `pow`, and `hypot` call libm with no `extern fn`
declaration needed (libc targets only — bare-metal RISC-V and
wasm give a compile error naming the target).

## Structs, enums, match

```tok
struct Point { x:i64, y:i64 }
enum Shape { Circle(i64), Rect(Point), Empty }
fn area(s:Shape) -> i64 {
  ret match s { Circle(r) => r * r, Rect(p) => p.x * p.y, Empty => 0 }
}
```

C-compatible layout, values copy on assignment/passing/return,
`match` must be exhaustive (or end with `_`). `addr(p)` hands a
struct to C as a real pointer. See `examples/structs.tok`.

## Promises — math proofing for security (phases 1-4)

New, and one of Tok's main selling features alongside saving
tokens, tok-tools, and tok-ui: a function states a `promise`
(what the caller guarantees) and `ensures` (what it guarantees
back, `ret` = result), and a checker proves it for every input
before the code runs — overflow-freedom included, compile-time
only, zero runtime cost (assembly identical modulo source
comments). Phases 1-4 have landed in both compilers
(phase 4 is the finishing phase):
clauses/invariants are always shape-validated, and `--prove`
proves them before codegen — ledger supply conservation and
struct/loop invariants proved, `sum(xs)`/`each(xs)`
promise-only, false minting caught, proved-fn calls, element
mutation, division/modulo, `!T` error returns, termination via
`decreases`, nested proved-fn calls, bounded nonlinear
products, and division/element reads in clauses proved.
Without `--prove` no
proof runs. See [[Promises]].

```
fn transfer(bal:i64, amt:i64) -> i64
  promise amt >= 0 && amt <= bal
  ensures ret == bal - amt && ret >= 0
{
  ret bal - amt
}
```

## What is not there yet

Raw pointers and
named arenas are specified but not implemented. (Promises
phases 1-4 — proved-fn calls, element mutation,
division/modulo, `!T`, termination, and the finishing
phase-4 subset — have landed.) Nested
slices (`[][]u8`) have landed — see
`examples/nested-slices.tok`. Modules (`use`), error values (`!T`, `?`) and
floats (`f64`) and closures/fn values have landed — see
`examples/modules/`, `examples/errors.tok`,
`examples/floats.tok`, `examples/closures.tok`. See [[FAQ]] and
[[Reference]].
