# Closures / fn values — design (queued, #1 after #5 speed)

Source: Gemini design relayed by Erin 2026-12-21 ("this is for #1 later from gemini").
Status: not built. Build after AVX2 + arm64 tokc.tok (#5).

## Gemini design (verbatim substance)

1. Fat pointer (code_ptr, env_ptr), 16 bytes like slices. Non-capturing (fn_addr, 0) zero alloc; capturing (thunk, arena env struct).
2. Syntax: `cb: fn(i64,i64) -> i64`, `on_click: fn(i64) !io`; pass top-level by name `apply(xs, double)`; inline `f := fn(x: i64) -> i64 { ret x + k }`; context-typed `fn(x) { ... }` optional shorthand. Call is `cb(a,b)`. No implicit effect widening; strictly invariant effects in v1.
3. Capture by value into arena env struct; captures read-only inside (reassign = compile error); shared mutable state via captured slice/global. arena_reset dangles env like slices.
4. Lowered hidden first param __env: i64; indirect call shifts args; fn value = 2 arg regs, call reserves 1. Top-level fn value via wrapper thunk (direct calls unchanged). WASM: table index + call_indirect.
5. extern/export boundary: fn values not allowed in signatures; handle pattern (index into table + export dispatch).

## Hootie notes to check at build time

- Sound overall; matches slice ABI, arena, effect system, one-way rule.
- Decide: context-typed shorthand in v1 or later (parser/checker cost vs tokens).
- Capture of f64/struct/slice locals: env layout = struct layout, test each.
- Equality of fn values: probably reject (code_ptr compare meaningless across thunks).
- Recursion: named inline closure referencing itself — v1 reject or env self-slot?
- Optimiser: devirtualise known fn value (direct call) when provable; vectoriser untouched.
- tok-js/tok-ui adoption proof after landing.
