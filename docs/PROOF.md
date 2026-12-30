# Tok promises — math proofing for security (phase 1 landed)

Erin, 2026-12-29, after the Rattle segment: code states a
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
(phase 2). If the promise is stated right and the checker is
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
   books updated. Phase 1 has landed that way: both compilers
   parse the clauses, always shape-validate them, and prove them
   under `--prove` (below).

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
- **Phase 2**: struct invariants (`invariant supply == a + b + c`
  on a ledger), proved preserved by every fn taking the struct;
  slice sums (`sum(xs)`) as a promise-only builtin so the ledger
  promise is over real balances, not fixed fields. Loop invariants
  (`for` + `invariant` clause) — the hard, valuable part.
- **Phase 3**: calls between proved fns (use callee `ensures` as
  a fact, check callee `promise` at the call site), `!T` error
  returns in promises, division/modulo with nonzero promises.
- **Later / maybe**: a real SMT backend for nonlinear, proof
  certificates emitted beside the binary so a third party can
  re-check without trusting tokc, Virust/Guardian promises
  ("never deletes", "report-only") proved the same way.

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
(tok-lang `9a8c44bf`); **phase 1 has landed**: both `tokc.py`
and `tokc.tok` parse `promise`/`ensures`, always shape-validate
them, and prove them before codegen under `--prove` (rules
above; without `--prove` no proof runs). Phase 2 (struct/loop
invariants, `sum(xs)`) and phase 3 (proved-fn calls) are still
future. Promises are one of
Tok's main selling features, alongside saving tokens, tok-tools,
and tok-ui — stated that way in README, SPEC, both books, and
the wiki.
