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
- **Zero runtime cost.** Checking is compile-time only; proved
  code compiles to exactly today's code. It does not slow Tok
  down.
- Honest bound: a proof proves the promise you wrote, nothing
  else — not key management, governance, or economics. Writing
  promises worth proving is the discipline.

## Status

Phase 0 built and pushed: standalone checker
`proof/tokprove.py` (pure i64 functions, linear arithmetic, exact
rational Fourier–Motzkin, overflow obligations, counterexamples;
nonlinear terms rejected honestly), ledger example
`proof/examples/ledger.tok` (supply conservation, no negative
balances — all PROVED), `tests/run_proof.py` 10/10 including a
false minting promise caught with a counterexample.

**Neither compiler accepts `promise`/`ensures` yet.** Try it from
a repo checkout:

```sh
python3 proof/tokprove.py proof/examples/ledger.tok
```

`--strip` emits plain Tok today's compilers accept unchanged.
Phase 1: `--prove` in both `tokc.py` and `tokc.tok`, fixpoint
byte-identical. Phase 2: struct/loop invariants, `sum(xs)` so the
ledger promise covers real balances. Phase 3: proved-function
calls. Full design: `docs/PROOF.md` and SPEC §6.4 in the repo.
