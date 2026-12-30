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
  once (`promise`/`ensures` are reserved keywords; `extern fn`
  cannot carry them), and are **always shape-validated**: pure
  non-`!io`, `i64` params + return, `ensures` required, variables
  are the params (plus `ret` in `ensures`), linear subset.
- Honest bound: a proof proves the promise you wrote, nothing
  else — not key management, governance, or economics. Writing
  promises worth proving is the discipline.

## Status

**Phase 1 has landed in both compilers.** `tokc.py` and
`tokc.tok` parse `promise`/`ensures`, always shape-validate them
(above), and prove them **before codegen** under `--prove`:
pure `i64` body subset (`ret`, decl, `=`/`+=`/`-=`/`*=`
assignment, `if`/`else`), linear arithmetic (exact rational
Fourier–Motzkin), overflow obligations, counterexample on
failure, nonlinear terms rejected honestly. Without `--prove`
the proof is not run. Try it from a repo checkout:

```sh
python3 tokc.py proof/examples/ledger.tok --prove
```

All four ledger promises (supply conservation, no negative
balances) prove; a false minting promise fails with a
counterexample. (The phase 0 standalone checker
`proof/tokprove.py` still exists.) Phase 2: struct/loop
invariants, `sum(xs)` so the ledger promise covers real
balances. Phase 3: proved-function calls. Both still future.
Full design: `docs/PROOF.md` and SPEC §6.4 in the repo.
