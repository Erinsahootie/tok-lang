# Tok promises — math proofing for security (phases 1-4 landed)

the maintainer, 2026-12-29, after the Rattle segment: code states a
security/correctness **promise**, a computer checks a mathematical
proof **before the code runs**. Fuck yeah. This is that, for Tok.

## The idea in one screen

```
fn transfer(bal:i64, amt:i64) -> i64
  promise amt >= 0 && amt <= bal
  ensures ret == bal - amt && ret >= 0
{
  ret bal - amt
}
```

- `promise` = what the caller must guarantee (precondition).
- `ensures` = what the function guarantees back (postcondition),
  `ret` names the return value.
- The checker proves, for **every** input satisfying `promise`,
  every path through the body satisfies `ensures`. Not tested.
  Not sampled. Proved, or it does not ship.
- A promise that cannot be proved is a compile error with a
  counterexample when one is findable: the exact inputs that
  break it.

The Rattle demo was a token ledger: *total supply always equals
the sum of all balances*. That is exactly an `ensures` on every
ledger operation, plus an invariant over the ledger struct
(phase 2, landed):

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
```

If the promise is stated right and the checker is
sound, whole bug classes — minting from nowhere, negative
balances, supply drift — become unrepresentable, including in
AI-written code. That is the point: AI writes it, math checks it.

## Honest bounds (what a proof does NOT do)

A proof proves the promise you wrote, nothing else. It does not
prove: the promise captures what you actually wanted, key
management, admin/governance powers, upgrade paths, external
calls, or economic design. `promise true ensures true` proves
instantly and means nothing. The discipline is writing promises
worth proving; the checker makes them stick.

## Design rules (Tok-shaped)

1. **One way**: `promise` / `ensures` clauses on the fn signature,
   nowhere else. No annotation zoo, no proof scripts in v1 —
   the checker discharges automatically or says no.
2. **Token-lean**: a promise is one line of ordinary Tok boolean
   expression over params, fields, and `ret`. No new expression
   language.
3. **No undefined behaviour, again**: Tok i64 wraps on overflow,
   so a proof over mathematical integers is only valid if nothing
   wraps. The checker therefore also proves every intermediate
   and the result stay inside i64 range under the promise — or
   refuses. Overflow freedom is part of the promise, automatically.
4. **Effects stay visible**: v1 proves pure fns only. `!io` fns
   cannot carry promises until the effect story is designed;
   claiming otherwise would be a lie with a proof attached.
5. **Fast**: checking is compile-time only, zero runtime cost.
   Proved code compiles to exactly the code it compiles to today.
6. **Both compilers**: per AGENTS.md, a language change lands in
   `tokc.py` AND `tokc.tok`, fixpoint byte-identical, SPEC + both
   books updated. Phases 1-4 have landed that way: both compilers
   parse the clauses/invariants, always shape-validate them, and
   prove them under `--prove` (below).

## Phases

- **Phase 0 (built and pushed 2026-12-29)**: standalone checker
  `proof/tokprove.py`. Pure i64 fns, linear arithmetic
  (+, -, constant multiply), comparisons, `&&`/`||`/`!`,
  `if`/`else`, locals, multiple `ret`s. Exact rational
  Fourier–Motzkin elimination — sound: if it says PROVED, no
  integer input breaks the promise. If it cannot prove, it says
  so and hunts a small counterexample. `--strip` emits plain Tok
  with the promises removed.
- **Phase 1 (landed)**: `--prove` in **both** `tokc.py` and
  `tokc.tok`. `promise`/`ensures` are reserved keywords, parsed
  after the effect and before the body, each at most once;
  `extern fn` cannot carry them. Clauses are **always
  shape-validated**, with or without `--prove`: pure (non-`!io`)
  fn, `i64` params and return, `ensures` required, clause
  variables are the params (plus `ret` in `ensures`), linear
  subset only. With `--prove`, both compilers prove every clause
  **before codegen** — pure `i64` body subset (`ret`, decl,
  `=`/`+=`/`-=`/`*=` assignment, `if`/`else`), linear arithmetic
  by exact Fourier–Motzkin, overflow obligations included,
  counterexample on failure, nonlinear terms (`x * y`) rejected
  honestly, not approximated. Without `--prove` the proof is not
  run (shape validation still is). Zero runtime cost: emitted
  assembly is identical modulo source comments.
- **Phase 2 (landed)**: struct invariants, slice sums, loop
  invariants, in **both** compilers under `--prove`:
  - `invariant` is a reserved keyword. A struct carries at most
    one invariant clause after its fields, over bare field names
    (`invariant supply == a + b && a >= 0`); proved structs have
    only `i64` / `[]i64` fields, and `sum(field)` / `len(field)`
    / `each(field)` work over `[]i64` fields. The invariant is
    **assumed on entry** for struct params and **proved on exit**
    for a struct return on every `ret` path — under `--prove`
    even when the fn has no clauses at all, so a minting fn that
    returns a ledger with supply != a + b does not compile.
  - Fn clauses extend to `i64`, `[]i64`, and struct params/return
    (struct fields `i64`/`[]i64`). Clause atoms: params,
    `p.field`, `ret` / `ret.field`, `sum(xs)`, `len(xs)`,
    `sum(p.balances)`, `len(p.balances)`, and `each(xs)` as a
    top-level conjunct comparison (`each(xs) >= 0`): every
    element satisfies it. `sum`/`each` are promise-only — using
    them in ordinary code is a checker error, unless you define
    your own fn with that name, which shadows the builtin in
    ordinary code (clauses always mean the builtin). `len` is
    the ordinary builtin. `ensures` speaks about **entry**
    values of params, even if the body assigns them.
  - Loop invariants: `for i in 0..n invariant F { ... }`,
    `for x in xs invariant F { ... }`,
    `for cond invariant F { ... }`. Proved by initiation +
    preservation (assigned vars/fields havoced, invariant +
    loop condition assumed, body executed, invariant re-proved
    for the next iteration, overflow obligations included) +
    exit facts into the continuation. In a for-slice invariant,
    ghost `seen` = sum of elements iterated so far and `count`
    = number iterated (initiation 0/0, preservation
    `seen += x`, `count += 1`, exit `seen == sum(xs)`,
    `count == len(xs)`); the element variable itself cannot be
    referenced (it has no value at the loop head). For-range /
    for-slice terminate by construction if bounds/slice are not
    mutated — mutating them inside a proved loop is rejected.
    **For-cond is partial correctness only**: initiation,
    preservation, and exit (invariant + not-cond) are proved;
    termination is NOT proved without a phase-4 `decreases`
    measure (below). (`ret`/`break`/`continue` inside a
    proved loop are phase 4, below.) A loop without an
    invariant in a
    proved fn is rejected honestly. Nested proved loops work.
  - Body subset extends to field assignment
    (`p.f =/+=/-=/*=`, linear), struct locals via literal or
    copy, `ret` of struct literal/var. Slice identity is
    tracked through assignment, so `sum` stays keyed to the
    same slice. (Element mutation `xs[i] = ...` was rejected
    in phase 2; phase 3 proves it with sum updates, below.) Overflow
    obligations cover every runtime intermediate, including
    loop bodies under preservation assumptions and struct
    field assignments. Counterexamples are hunted for i64-only
    fns; struct/slice/loop failures say no small counterexample.
  - Shape validation always runs, `--prove` or not: invariant
    clauses well-formed and typechecked in scope (loop var +
    locals; `seen`/`count` ghosts in for-slice; bare fields in
    struct invariants), clause vars valid, linear subset.
    Ordinary code using invariant syntax compiles and runs
    unchanged; invariants/`sum`/`each`/`seen`/`count` never
    reach codegen — assembly identical modulo comments.
  - Honest restrictions (rejected, not approximated):
    redeclaration/shadowing inside a proved fn, assignment to
    a slice variable/field or whole struct-with-slice-fields
    inside a proved loop. (Calls in a proved body were phase 3,
    below.)
  - Standalone `proof/tokprove.py` remains the phase-0/1 subset
    checker; its `--strip` does remove phase-2 invariant
    clauses too, so stripped output compiles as plain Tok.
- **Phase 3 (landed)**: proved-fn calls, element mutation,
  division/modulo, `!T`, in **both** compilers under `--prove`:
  - Calls: a proved fn may call another proved fn (pure, with
    `promise`/`ensures`, or returning an invariant struct) as
    the whole right-hand side of a declaration, assignment, or
    `ret` (also as a `match`/`?` scrutinee or a call argument).
    The callee's `promise` and struct-arg invariants are proved
    at the call site (`promise of NAME not proved at call site`
    on failure); its `ensures` and return invariant are assumed
    as facts, branching over disjunctive arms. A call to an
    unproved fn is rejected honestly. (Calls nested inside
    an expression are phase 4, below.) If the callee may mutate slice elements
    (directly or transitively), caller slice arguments are
    havoced after the call — length kept, `sum`/`each` dropped.
    Recursion and mutual recursion are **partial correctness
    only** without a phase-4 `decreases` clause, like
    for-cond: termination is not proved.
  - Element reads/mutation: `xs[i]`, `xs[i] = v`, `xs[i] += v`
    (and `/=`/`%=`), including struct slice fields. Bounds
    `0 <= i < len(xs)` are proved (`index bounds not proved`
    on failure); `sum` updates by the delta, `len` is kept,
    `each` bounds are kept when the new value proves them and
    weakened by the delta when its sign is provable. Repeated
    reads of the same element agree. Inside a proved loop a
    mutated slice is havoced (length kept) at preservation and
    exit; mutating the for-slice base is still rejected.
  - Division/modulo in the body (clauses are phase 4): divisor
    nonzero and not the `i64lo / -1` overflow case are proved
    (`division by zero not proved impossible`). A constant
    divisor is exact (`a == c*q + r`, `|r| < |c|`, truncation
    sign facts when the dividend sign is provable); a variable
    divisor contributes the sign facts provable from the path
    (unknown signs: only range facts — sound, weaker).
  - `!T`: params/return may be `!T` (inner `i64`/`[]i64`/
    struct). Clauses use `ok(x)` (boolean) and `err(x)` (the
    i64 code); `ret` is the payload:
    `ensures (ok(ret) && ret >= 0) || (!ok(ret) && err(ret) == 1)`.
    Bodies use `ret ok(v)` / `ret err(c)`, `x := f(a)?`
    propagation, and `match` on `Ok`/`Err`. A `!struct`
    invariant is assumed/proved on the ok path only.
  - Counterexamples were i64-only and only for bodies
    without calls/loops/division/mutation (phase 4 extends
    them); otherwise the failure names the unproved side goal.
- **Phase 4 (landed, the finishing phase)**: termination,
  jumps in proved loops, nested calls, nonlinear
  multiplication, division/element reads in clauses, in
  **both** compilers under `--prove`:
  - Termination: `decreases <expr>` is a reserved-keyword fn
    clause (at most once, always shape-validated, requires
    `ensures`). The measure must prove nonnegative on entry;
    at every recursive or mutual-recursive call (callee can
    reach the caller through calls) the callee must carry
    `decreases` too and its measure at the arguments must
    prove nonnegative and strictly below the caller's entry
    measure. Non-recursive helper calls are compositional —
    their measure may be larger. With `decreases`, total
    correctness is claimed; without it, recursion stays
    partial correctness, exactly as phase 3. Loops:
    `for cond invariant F decreases E { ... }` proves `E`
    nonnegative at the first head and every next head and
    strictly decreasing each iteration (for-range/for-slice
    terminate by construction and reject `decreases`).
  - `break`/`continue`/`ret` (and `?` propagation) inside a
    proved loop: `break` exits with head invariant +
    condition + break-path facts, `continue` re-proves the
    invariant (and decreases measure), `ret` proves
    `ensures`/struct invariant on that path. Body overflow
    obligations are checked on every jump path.
  - Nested proved-fn calls inside i64 expressions:
    `ret inc(x) + inc(x + 1)`. The callee promise is proved
    at the site and its ensures assumed. Only i64-returning,
    non-slice-mutating, single-arm-ensures callees nest;
    struct/`!T`/slice-returning, mutating, or disjunctive
    callees bind first (whole-RHS call), rejected honestly
    with that instruction. Calls are still not allowed
    inside a clause (`sum`/`len`/`each`/`err`/`ok` only).
  - Nonlinear multiplication `x * y`: a product atom (same
    factors, same atom, in body and clauses) with sound
    linear facts — square/sign rules, monotonicity once
    signs are known, constant corner bounds from bounded
    factors — accepted when each factor's sign or constant
    bounds are provable from the path context (a square
    always). The product carries an overflow obligation, so
    an unbounded `x * x` is accepted as a term but not
    proved. Truly unbounded `x * y` is rejected honestly:
    `nonlinear term rejected: sign/bounds of both factors
    not provable`. This is not SMT-grade nonlinear; it is
    the sound linearizable subset. Shape validation defers
    sign/bounds acceptance to `--prove`, like side goals.
  - Division/modulo and element reads inside clauses
    (`promise`/`ensures`/invariant), with the same side
    goals (nonzero divisor, no `i64lo / -1`, index bounds)
    proved from context; `ensures` keeps entry-value
    semantics, and a clause division is the same atom as the
    same division in the body. Conjuncts are assumed left to
    right, so write the guard first:
    `b != 0 && a / b >= 0`. Side goals inside a disjunction
    are not guarded by the disjunct — they must follow from
    the whole context.
  - Variable-divisor facts strengthened: `|q| <= |a|` and
    `|r| <= |a|` when the dividend sign is known, `|r| < |b|`
    via divisor sign cases, quotient sign from both signs.
    Unknown signs still contribute only range facts — sound,
    weaker. (This fixed a phase-3 unsoundness: the `a <= 0`,
    `b < 0` remainder bound had the wrong sign and could
    prove `ret > 0` for `-7 % -2`; regression-tested in
    both compilers.)
  - Counterexamples extended to division/modulo fns and to
    local array-literal mutation/index fns (i64 params and
    return). Struct/slice-param, loop, and call bodies still
    get no counterexample; the failure names the unproved
    side goal instead. `[]i64` literals in proved bodies
    are tracked (exact len/sum, cached elements, each-bounds
    for constant elements).
  - Standalone `proof/tokprove.py` brought to parity for
    the pure-i64 subset it handles: decreases (nonnegative
    under the promise; it has no calls, so no recursion to
    measure), nonlinear product atoms, division/modulo in
    body and clauses, compound assignment, `--strip` removes
    `decreases`. It still has no calls, loops, slices,
    structs, `!T`, or element reads — use `tokc --prove`
    beyond the subset. It is not retired; it is the small
    independent checker for the subset.
  - Prover pool caps in `tokc.tok` raised (48 dims, larger
    form/constraint/DNF pools; `promise proof too big
    (phase 4 limit)`).
- **Remaining honest bounds**: `!io` fns cannot carry
  promises; no f64 promises; nonlinear is the linearizable
  subset above, not SMT-grade; key management, governance,
  and the other bounds at the top of this file are not
  proved by any promise. Later / maybe: a real SMT backend,
  proof certificates emitted beside the binary so a third
  party can re-check without trusting tokc, Virust/Guardian
  promises ("never deletes", "report-only") proved the
  same way.

## Security promises worth writing first

- Ledger: supply == sum of balances; balances never negative;
  transfer conserves total.
- Guardian/Virust: report-only (no delete path reachable),
  score capped, never blocks boot.
- Universal router: VM is last resort (no route chooses VM when
  a lighter route matches); guardian ask/deny cannot be skipped.
- Rocky: guardian warning never steals focus / never modal.
- tok-js/tokc: arena bounds, no write outside allocation.

## Status

Phase 0 (standalone checker) built and pushed 2026-12-29
(tok-lang `9a8c44bf`); **phases 1-4 have landed**: both
`tokc.py` and `tokc.tok` parse
`promise`/`ensures`/`decreases`/`invariant`, always
shape-validate them, and prove them before codegen under
`--prove` (rules above; without `--prove` no proof runs).
Phase 4 (termination, jumps in proved loops, nested calls,
nonlinear multiplication, division/element reads in
clauses) is the finishing phase and has landed the same
way; the remaining bounds above are stated, not hidden. Promises are
one of Tok's main selling
features, alongside saving tokens, tok-tools, and tok-ui —
stated that way in README, SPEC, both books, and the wiki.
