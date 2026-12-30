# Promises — math proofing for security

New (Erin, 2026-12-29, Rattle-style), and one of Tok's main
selling features alongside **saving tokens**, **tok-tools**
(25 token-saving AI tools in Tok + 28-tool MCP), and **tok-ui**
(token-lean UI in Tok).

Code states a security/correctness promise; a computer checks a
mathematical proof **before the code runs**:

```
fn transfer(bal:i64, amt:i64) -> i64
  promise amt >= 0 && amt <= bal
  ensures ret == bal - amt && ret >= 0
{
  ret bal - amt
}
```

- `promise` — what the caller must guarantee.
- `ensures` — what the function guarantees back; `ret` is the
  result.
- Proved for **every** input satisfying the promise, every path,
  overflow-freedom included (Tok wraps, so a proof without it
  would lie). Not tested, not sampled — proved, or it does not
  ship. Unprovable = error, with a counterexample when findable.
- **Zero runtime cost.** Checking is compile-time only; emitted
  assembly is identical modulo source comments. It does not slow
  Tok down.
- Clauses sit after the effect, before the body, each at most
  once (`promise`/`ensures`/`decreases`/`invariant` are
  reserved keywords; `extern fn` cannot carry clauses), and
  are **always shape-validated**: pure non-`!io`,
  `i64`/`[]i64`/struct/`!T` params + return, `ensures`
  required with `promise`/`decreases`.
- A struct carries an `invariant` after its fields
  (`invariant supply == a + b && a >= 0`): assumed on entry,
  proved on exit — even for a fn with no clauses, so minting
  does not compile. Loops carry an `invariant` before the body,
  proved by initiation/preservation/exit. `sum(xs)`/`each(xs)`
  are promise-only (`each(xs) >= 0` = every element
  non-negative); for-slice invariants get ghost `seen`/`count`
  (sum/number iterated so far).
- Honest bound: a proof proves the promise you wrote, nothing
  else — not key management, governance, or economics. Writing
  promises worth proving is the discipline.

## Status

**Phases 1-4 have landed in both compilers** (phase 4 is the
finishing phase). `tokc.py` and `tokc.tok` parse
`promise`/`ensures`/`decreases`/`invariant`, always
shape-validate them (above), and prove them **before codegen**
under `--prove`: struct invariants preserved, loop invariants
by initiation/preservation/exit, linear arithmetic (exact
Fourier–Motzkin) plus product/division atoms, overflow
obligations, counterexample on failure for i64 fns. Phase 3:
proved-fn calls (callee `promise` checked at the call site,
`ensures` assumed), element mutation/reads with bounds proved
and `sum` updated, division/modulo with nonzero divisor
proved, and `!T` error returns (`ok(ret)`/`err(ret)` in
clauses). Phase 4: termination — `decreases <expr>` proved
nonnegative and strictly decreasing at recursive/mutual calls
(total correctness with it; partial without), `invariant F
decreases E` on for-cond loops; `break`/`continue`/`ret` in
proved loops; nested i64 proved-fn calls in expressions;
nonlinear `x * y` when each factor's sign/bounds are provable
(truly unbounded rejected honestly); division/modulo and
element reads inside clauses (guard first:
`b != 0 && a / b >= 0`). Remaining bounds: no `!io` or f64
promises, no SMT-grade nonlinear.
Without
`--prove` the proof is not run. Try it from a repo checkout:

```sh
python3 tokc.py proof/examples/ledger.tok --prove
```

All four ledger promises (supply conservation, no negative
balances) prove; a false minting promise fails with a
counterexample. (The phase 0 standalone checker
`proof/tokprove.py` still exists — pure-i64 subset with
phase-4 parity for decreases/nonlinear/clause division; its
`--strip` removes invariant and decreases clauses too.) Full design: `docs/PROOF.md` and SPEC §6.4 in
the repo.
