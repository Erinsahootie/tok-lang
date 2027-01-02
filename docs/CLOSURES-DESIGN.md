# Closures / fn values — design (built, local, unpushed)

Source: Gemini design relayed by the maintainer 2026-12-21 ("this is for #1 later from gemini").
Status: **built 2026-12-21** in both compilers (`tokc.py` +
`tokc.tok`), bootstrap fixpoint byte-identical, local only —
push awaits the maintainer's word. SPEC §6.3 is the normative text;
`examples/closures.tok` is the adoption proof (tok-ui-style
click handler with captured slice state + tok-js-style
callback), run native + wasm + riscv64-linux in the suites.

## Gemini design (verbatim substance)

1. Fat pointer (code_ptr, env_ptr), 16 bytes like slices. Non-capturing (fn_addr, 0) zero alloc; capturing (thunk, arena env struct).
2. Syntax: `cb: fn(i64,i64) -> i64`, `on_click: fn(i64) !io`; pass top-level by name `apply(xs, double)`; inline `f := fn(x: i64) -> i64 { ret x + k }`; context-typed `fn(x) { ... }` optional shorthand. Call is `cb(a,b)`. No implicit effect widening; strictly invariant effects in v1.
3. Capture by value into arena env struct; captures read-only inside (reassign = compile error); shared mutable state via captured slice/global. arena_reset dangles env like slices.
4. Lowered hidden first param __env: i64; indirect call shifts args; fn value = 2 arg regs, call reserves 1. Top-level fn value via wrapper thunk (direct calls unchanged). WASM: table index + call_indirect.
5. extern/export boundary: fn values not allowed in signatures; handle pattern (index into table + export dispatch).

## the assistant notes to check at build time

- Sound overall; matches slice ABI, arena, effect system, one-way rule.
- Decide: context-typed shorthand in v1 or later (parser/checker cost vs tokens).
- Capture of f64/struct/slice locals: env layout = struct layout, test each.
- Equality of fn values: probably reject (code_ptr compare meaningless across thunks).
- Recursion: named inline closure referencing itself — v1 reject or env self-slot?
- Optimiser: devirtualise known fn value (direct call) when provable; vectoriser untouched.
- tok-js/tok-ui adoption proof after landing.

## Decisions as built

- **Context-typed shorthand: in v1.** Where an expected fn
  type is known (argument, assignment, return, struct field,
  enum/`!T` payload, array element after the first, match arm
  after an earlier arm), `fn(x) { ret x * x }` takes
  parameter/return/effect from the context. Explicit signature
  disagreeing with context = invariant-type error. No context
  + untyped parameter = clear compile error; omitted
  return/effect default to void/pure.
- **Fn equality: rejected.** `==`/`!=` and every other
  operator, `match`, `print`, indexing, `len`, `sub`, for-in
  on a fn value are compile errors; compare a tag/handle.
- **Self-recursion: rejected in v1** with a clear error
  (top-level fn, or pass the fn value to itself). Assigning a
  closure to an existing variable captures its previous value.
- **Captures read-only**, including redeclaring a captured
  name inside its closure (decl/loop var/match binding).
  Globals are never captured — read/written directly.
- **Effects strictly invariant** both directions; closure
  body effect is its own.
- **Extern/export ban** includes nested fn types; error
  names the handle pattern. Extern fns and builtins cannot
  be fn values; wrap in a Tok fn.
- **Register budget** counts the hidden env register (first
  argument word, after sret); clear error before optimisation
  in both modes.
- **Optimiser**: devirtualisation deferred (known fn value
  still goes through wrapper + indirect call), indirect tail
  calls deferred, vectoriser untouched; opt/no-opt agree.
  Indirect call cost measured in the sandbox: 200M calls
  0.49 s indirect vs 0.54 s direct non-inlined (0.13 s
  inlined) — indirect is in direct-call territory.
- **Wasm**: code word = function index, one funcref table +
  elem segment (function i at index i), `call_indirect`
  signature `(sret?, env, args...)`; indirect signatures in
  intern order in both compilers so modules stay
  byte-identical.
- **Owed proofs**: arm64/Windows/macOS execution (cross-built
  + linked only, platform suite), bare-metal risky run
  (rv64-emu missing in the sandbox; riscv64-linux run under
  the bundled emulator instead), on-box run on the reference machine.

---

**Tok's main selling features:** **saving tokens** (fewest tokens,
one way to do each thing, nothing implicit, no undefined
behaviour); **tok-tools** (25 token-saving AI tools written in Tok
+ a 28-tool MCP server — context packing, indexing, digesting,
patching, proof receipts); **tok-ui** (token-lean UI framework in
Tok — one source to HTML+CSS, native scene, and a draw list every
host paints the same way); and **promises** (new: math proofing
for security — `promise`/`ensures`/`invariant` clauses proved before the code
runs, compile-time only, zero runtime cost; phases 1-4 landed in
both compilers, `--prove` proves before codegen). See
`README.md` and `docs/PROOF.md`.
