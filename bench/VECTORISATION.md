# Vectorisation — proofs and design (SSE2 + AVX2)

Status: legality contract for the vectoriser (Stage A SSE2
2-lane, plus the AVX2 4-lane lowering behind runtime dispatch,
§7). This document is
the proof obligation; code that cannot discharge a condition here
must emit the scalar loop. Nothing here changes the language:
optimised output stays bit-identical to `--no-opt` (SPEC §10),
including trap behaviour and the memory state visible after a trap.
Vectorisation is an optimisation, never a semantics change, and
`--no-opt` never vectorises.

## 1. Scope: three kernels, one target

Stage A recognises exactly three loop shapes, over 8-byte elements
(`f64`, `i64`), and lowers them only on x86-64: AVX2 4 lanes
when runtime dispatch proves CPU+OS support and the trip is
16+, SSE2 2 lanes otherwise (§7; `--no-avx2` forces SSE2).
Every other target, shape, or element type stays scalar.

| Kernel | Shape | Lane op |
|---|---|---|
| Fill | `for i in 0..len(d) { d[i] = c }` | broadcast `c`, packed store |
| Elementwise map | `for i in 0..len(d) { d[i] = expr(s[i], t[i], c) }` | per-lane `+ - *` (f64); `+ -` (i64) |
| i64 sum | `for i in 0..len(s) { acc += s[i] }`, or `for x in s { acc += x }` | `paddq` partial sums |

Restrictions that make the proofs below go through — a loop outside
them is simply not a candidate:

- Single-statement body; the only index expression is `i` itself
  (no `i+1`, `n-1-i`, `s[j]`, gather/scatter). No `break`/`continue`,
  no calls, no conversions, no comparisons/selects, no division or
  modulo, no struct/enum elements, no `u8`/`i32` (narrow lanes are a
  later stage).
- Map expression is a tree of `+ - *` (f64) or `+ -` (i64) over
  `s[i]`-form loads and loop-invariant scalars. i64 `*` is excluded:
  SSE2 has no packed 64×64 multiply (`pmuludq` is 32×32→64), so an
  i64 map with `*` stays scalar in Stage A. (The i64 *sum* needs
  only `paddq`.)
- Invariants are literals or plain locals, evaluated once before the
  loop. Nothing that can trap (division, indexing, a call) may be
  hoisted: scalar code evaluates the body expression per iteration,
  and zero times when the trip count is zero, so hoisting a trapping
  expression would invent a trap. A global is not an invariant
  either: if the destination slice happened to point at that global
  (reachable via `addr`/extern, §2), each scalar iteration would
  reload a changed value.
- The bound is `len(d)` (or `len(s)` for sum), or a plain local /
  literal `n` (§3 covers the extra proof that form needs). Range
  bounds are evaluated once, as in scalar code; the body cannot
  assign the bound or any slice variable (single statement, no
  calls), so lengths are loop-invariant by construction.
- The accumulator of a sum is a plain local. Scalar locals cannot be
  aliased — `addr()` rejects scalars (SPEC §10) — so no slice store
  can reach `acc`. A sum has no stores at all, hence no aliasing
  question (§2) and no bounds question beyond its own slice (§3).

Explicit non-goals: f64 reductions and dot products
(§5 — reassociation is not licensed), RISC-V V / NEON
lowering (§7), masked or predicated tails,
SLP, loop interchange, outer-loop vectorisation, and any
fast-math-style flag. `bench/dot.tok` is the negative control: it
must stay scalar. `bench/vec.tok` is the positive control: f64
fill, f64 map (`a[i] = a[i] * 0.5 + b[i]`), i64 fill, i64 sum, at
`n = 100003` so the remainder path (§8) is exercised every run.

## 2. Aliasing model

A slice value is a `(ptr, len)` pair. Assignment, parameter passing
and return copy the pair, not the elements (SPEC §7). Two slice
names may therefore denote the same storage, overlapping storage,
or disjoint storage, and the type system says nothing about which.
The vectoriser may assume disjointness only from the provenance
facts below, or establish it with a runtime check (§4). Everything
else is may-alias.

### 2.1 Fresh arena allocation is disjoint — within one epoch

`alloc(T, n)` (and array literals, `readfile` buffers: the same
allocator) bumps a single arena pointer. The request is rounded up
to a multiple of 16 bytes, the returned pointer is 16-byte aligned,
and the bump pointer advances past the rounded request (SPEC §7;
`__alloc` in both compilers). Therefore, for two successful
allocations `A` then `B` with no intervening `arena_reset`:

- `B.ptr >= A.ptr + round16(A.len * esize)`, so the byte intervals
  `[ptr, ptr + len*esize)` are disjoint. (A zero-length allocation
  has an empty interval and may share its pointer with the next
  allocation; empty is disjoint from everything, vacuously.)
- Both pointers are 16-byte aligned (§8).

This is the common case in practice — `a := alloc(f64, n)`,
`b := alloc(f64, n)`, then map over both — and it needs no runtime
check, provided the compiler can still see the provenance at the
loop: neither slice variable reassigned since allocation, and no
invalidating event (below) in between. Inlining may expose this
provenance for what were parameters; if it doesn't, §4's check
covers it.

### 2.2 `arena_reset` ends the epoch

`arena_reset(mark)` rewinds the bump pointer; the next allocation
reuses that space and may land exactly on, or partially overlapping,
a still-named older slice, which now dangles (SPEC §7 is explicit
that the language does not check this). Consequences:

- Every disjointness/alignment fact about arena slices is
  invalidated by an `arena_reset` that could rewind past them.
  Stage A is conservative: any `arena_reset` between allocation and
  loop invalidates provenance for all slices allocated before it.
- A call between allocation and loop is treated the same way unless
  the callee is known not to reset the arena or write through
  escaped pointers: the callee may `arena_reset`, allocate over
  dangling space, or mutate globals. (The loop body itself contains
  no calls, so nothing mutates during the loop except the
  destination stores — that is what makes §6's induction work.)

### 2.3 `sub()` views can overlap at any shift

`sub(xs, lo, hi)` is bounds-checked (`0 <= lo <= hi <= len(xs)`,
else `trap: index out of bounds`) and returns
`(xs.ptr + lo*esize, hi - lo)` — a view of the same storage, not a
copy. Views of one allocation can overlap with any element shift:

```tok
d := sub(xs, 1, n)
s := sub(xs, 0, n - 1)
for i in 0..len(d) { d[i] = s[i] + 1 }
```

Scalar semantics propagate: iteration `i` reads what iteration
`i-1` wrote, so `xs` ends up a running ramp. A vector loop that
loads two lanes before storing either reads the pre-loop values and
produces a different result. Shifted overlap is therefore the
central hazard, and it is not exotic — it is one `sub` away from
any slice. Note the asymmetry: destination *behind* source
(`d.ptr < s.ptr`) happens to be safe for a forward loop, since
stores land on already-read elements; Stage A does not exploit
this (§4 falls back instead) because the exact-overlap-plus-disjoint
check is simpler to prove and shifted copies are rare in kernels
worth vectorising.

Two exceptions are safe and worth naming:

- **Read–read overlap** between two sources is harmless: loads do
  not mutate. Only destination-vs-source pairs need checks.
- **Exact overlap** (`d.ptr == s.ptr`, same element size): each
  element is read before its own store, in scalar and vector code
  alike. Loading lanes `i, i+1` before storing either is safe
  because scalar iteration `i`'s store touches only `s[i]`, never
  `s[i+1]` — the value lane `i+1` must read. This licenses the
  in-place map `a[i] = a[i] * 0.5 + b[i]` in `bench/vec.tok`.

### 2.4 Parameters, globals, and escaped addresses: unknown

- A slice **parameter** may be any slice the caller had: a fresh
  allocation, a `sub` view shifted against another parameter, a
  string literal's read-only storage, a `readfile` buffer. Two
  parameters may alias at any shift. No provenance, no alignment
  (a `sub(xs, 1, n)` parameter is 8 mod 16 for 8-byte elements),
  no length relation between parameters.
- A **global** slice is the same, plus any earlier call may have
  reassigned it or written through it.
- **`addr()` / `extern fn`** is the escape hatch: `addr(xs)`,
  `addr(xs[i])`, `addr(struct)` hand a raw address to C as `i64`
  (SPEC §9). C may retain it, write through it at any later call,
  or — given `addr(xs)`, the address of the pair itself — rewrite
  `ptr` and `len`. After an address escapes and any extern call
  intervenes, *all* facts about that slice (provenance, alignment,
  length, contents) are void; if the escaped address points into
  the arena, facts about other arena slices are void too, since C
  can walk from one allocation into the next. Stage A rule: an
  escaped slice is may-alias with everything and needs §4's runtime
  check, or stays scalar.
- A destination that is actually read-only string storage faults on
  store in scalar code; the vector store faults the same way and
  §3's in-bounds proof means no *other* address is touched. Forged
  slices (a `ptr`/`len` pair fabricated via `addr`/extern pointing
  at unmapped or non-slice memory) are outside the safe model
  entirely — SPEC §9 calls this visibly unsafe — and no proof here
  covers them. The §4 guards still avoid *introducing* accesses
  scalar code would not make on any slice that is valid at all.

## 3. Bounds proof

Scalar indexing traps on out-of-range access (SPEC §4); the
optimiser already elides a check it can prove. Vectorisation must
not widen an access past what scalar code would touch: a 16-byte
load at the last element would read one element beyond the slice —
into the next arena allocation, or off a page — where scalar code
reads nothing. Hence:

**Idiom `for i in 0..len(xs) { ... xs[i] ... }`.** Loop invariant:
at iteration `i`, `0 <= i < len(xs)` (range semantics: `i` starts
at 0, increments by 1, body runs only while `i < len(xs)`; if
`len(xs) <= 0` the body never runs). So `xs[i]` is in bounds and
its check is elidable — this is the existing scalar proof. For the
vector body, which touches `i` and `i+1`, the vector loop runs
only while `i + 2 <= len(xs)`, so both lanes satisfy the invariant.
The at-most-one leftover element goes through the scalar remainder
(§8), where the original invariant applies. No lane ever touches
`xs[len(xs)]`.

**Multiple slices.** With bound `len(d)`, a source `s[i]` needs
`i < len(s)`, i.e. `len(s) >= len(d)` — proven statically when the
lengths are the same expression, the same slice, or allocations of
the same immutable count; otherwise a runtime check (§4). If the
check fails, control goes to the scalar loop, which stores
`d[0..len(s))` and then traps at `i = len(s)` exactly as
unvectorised code does. The vector path must decide *before its
first store*: storing a full vector chunk and then discovering the
source was short would both overrun the source and change the
memory state at the trap.

**Bound `for i in 0..n`.** Needs `n <= len(x)` for every slice `x`
touched, proven or runtime-checked the same way. `n <= 0` is a
no-op in scalar semantics and must stay one: the §4 guard
(`n < 2` → scalar) covers it, and the scalar loop then does
nothing.

**Sum `for x in xs`.** The iterator visits exactly the elements of
`xs` in order; equivalent to the index idiom with bound `len(xs)`,
same proof.

**Address arithmetic.** `ptr + i*8` for `i < len` stays inside the
slice's byte interval, which for arena slices lies inside the
64 MiB arena — no wraparound. For parameter slices the §4 guard
additionally requires the byte extent not to wrap the address
space (`len` small enough that `len*8` and `ptr + len*8` are exact
in unsigned 64-bit), falling back to scalar otherwise; scalar code
on such a slice traps or faults exactly as it would unvectorised,
because the guard itself performs no memory access.

## 4. Runtime checks and scalar fallback

When provenance (§2.1) does not settle a question, emit an O(1)
guard before the loop; on failure, branch to the unmodified scalar
loop (which doubles as the remainder loop entered at `i = 0`). All
checks happen before any store, so the fallback preserves scalar
semantics exactly, including partial stores before a bounds trap
(§3) — the vector path is entered only when §6 proves no trap can
occur inside it.

For a map/fill with trip count `n` (after §3's length conditions),
destination `d`, and each source `s`, accessed byte extents
`[d.ptr, d.ptr + 8n)` and `[s.ptr, s.ptr + 8n)`:

```
guard:
  n >= 2                                  // else scalar; covers n <= 0
  len(s) >= n  for each source s          // §3, when not proven
  8n exact, d.ptr + 8n and s.ptr + 8n     // no unsigned wraparound
      do not wrap
  d.ptr == s.ptr                          // exact overlap, §2.3, or
  or d.ptr + 8n <= s.ptr                  // disjoint, d before s, or
  or s.ptr + 8n <= d.ptr                  // disjoint, s before d
  for each source s                       // else scalar
```

Notes:

- The overlap test uses the *accessed* extent `8n`, not the full
  slice lengths: two `sub` views of one allocation whose accessed
  windows do not meet are genuinely disjoint for this loop.
- Comparisons are unsigned on addresses; the no-wrap condition is
  what makes them meaningful. A cheap sufficient form: require
  `n < 2^60` (so `8n < 2^63`) and check each `ptr + 8n` against
  `ptr` for wraparound. Real slices (64 MiB arena) pass trivially;
  forged ones fall back.
- Fill needs only `n >= 2` and the no-wrap condition (no source).
  Sum needs only `n >= 2` (no store, no aliasing; §3 bounds are
  intrinsic). Length conditions apply to map only.
- The guard is a handful of compares, predictable-branch friendly,
  and hoisted out of any enclosing loop only if the slices and `n`
  are invariant there — Stage A does not require that; per-entry
  checks on a 100k-element kernel are noise. A profitability
  threshold above 2 (e.g. `n >= 8`) is a tuning knob, not a
  correctness condition; the scalar path below it is the same code
  either way.
- Emitted assembly should say what happened, per SPEC §10's
  source-annotation rule: e.g.
  `# vectorised: f64 map, SSE2 2 lanes, disjoint-or-exact checked`
  above the vector loop, so a reader can audit the claim against
  this document.

## 5. Floating point: elementwise yes, reduction no

Tok does not license FP reassociation. SPEC §10: "No reassociation
is ever done: floating-point results are bit-identical optimised or
not." That sentence decides both halves of this section.

**f64 reduction / dot product: not vectorised, in any stage,
without a language change.** A vector reduction keeps one partial
sum per lane and combines them at the end; that is a different
parenthesisation of the additions, and IEEE-754 addition is not
associative because every operation rounds: `(0.1 + 0.2) + 0.3` is
`0.6000000000000001`, `0.1 + (0.2 + 0.3)` is `0.6`. Reordering also
changes NaN payloads, the sign of a zero result, and where
`inf - inf` produces NaN. A dot product additionally invites FMA
contraction (`a[i]*b[i] + s` with a single rounding instead of
two), which changes results again. `s += a[i] * b[i]` in
`bench/dot.tok` and the accumulation in `bench/floatloop.tok`
therefore stay scalar and sequential. If Tok ever wants vector FP
reductions it needs an explicit opt-in in the language (a
reassociation permission the programmer writes), with SPEC and both
books updated — an optimiser flag that silently changes results
would break the bit-identical guarantee. Stage A does not add one.

**Elementwise f64 map/fill: exact.** Each element's computation is
independent; lane `i` performs the same operations, in the same
order, with the same rounding, as scalar iteration `i`. Packed
SSE2 `addpd`/`subpd`/`mulpd` are IEEE-754 double operations per
lane, identical to scalar `addsd`/`subsd`/`mulsd` on the same
inputs — including NaN propagation, infinities, signed zeros and
denormals (both forms obey the same MXCSR; Tok's runtime does not
set FTZ/DAZ, and even if an extern call did, scalar and packed SSE
are affected identically, so the equivalence survives). There is
no FMA in SSE2, so no contraction can sneak in; the AVX2
lowering (§7) likewise emits separate `vmulpd` and
`vaddpd`/`vsubpd`, never `vfmadd`, unless the language licenses
contraction. Packed AVX2 ops are per-lane IEEE-754 / mod-2^64
exactly as their SSE2 forms, so §5–§6 carry over lane-for-lane
at width 4. The only reordering is
*across* elements — lane `i+1` computed before element `i` is
stored — which §6 shows is unobservable under the §4 conditions.

## 6. Exactness proofs

Reference semantics: iterations execute sequentially; each loads,
computes, stores, and may trap, in program order. Claim: under
§1's restrictions and §4's guard (or §2.1 provenance discharging
the same conditions statically), the vector loop plus scalar
remainder leaves identical memory and accumulator state, and traps
in neither.

**Elementwise map/fill.** Induction on chunks. Invariant at chunk
start `i` (even, `i + 2 <= n`): memory equals scalar memory after
`i` iterations. In particular `d[0..i)` holds final values and
every source element `s[i..n)` still holds its pre-loop value:
previous stores touched only `d[0..i)`, which by disjointness does
not meet `s[i..n)`, and under exact overlap (`d.ptr == s.ptr`)
meets only `s[0..i)`. The chunk loads lanes `i, i+1` — by the
invariant, the same values scalar iterations `i, i+1` would load
(scalar iteration `i`'s store cannot affect `s[i+1]`: disjoint, or
exact-overlap where it writes `s[i]` only). Lane arithmetic equals
scalar arithmetic per element: f64 by §5; i64 `paddq`/`psubq`
compute addition/subtraction modulo 2^64, which is exactly Tok's
defined wrapping semantics (SPEC §4). Invariant scalars are the
same values each iteration (locals/literals, §1; nothing in the
loop can assign them). The packed store writes `d[i], d[i+1]` and
nothing else (§3: both in bounds). So after the chunk, memory
equals scalar memory after `i+2` iterations. Fill is the same
argument with no source load. No operation in the whitelist traps
(f64 `+ - *` never trap; i64 `+ -` wrap; accesses in bounds), so
the vector path cannot diverge by trapping part-way.

**i64 sum.** Tok `i64` addition is addition in the ring
Z/2^64: overflow wraps, defined, never traps (SPEC §4). Ring
addition is associative and commutative — this is the whole proof,
and it is exactly what C signed addition lacks and f64 addition
lacks (§5). Scalar: `acc_n = acc_0 + x_0 + ... + x_{n-1}` in
Z/2^64. Vector: lane partials `p_0 = x_0 + x_2 + ...`,
`p_1 = x_1 + x_3 + ...` accumulated with `paddq` (addition mod
2^64 per lane), combined as `acc_0 + p_0 + p_1`, plus the scalar
remainder element if `n` is odd. By associativity/commutativity in
Z/2^64 both equal `acc_0 + sum(x_i)` as ring elements, hence as
64-bit patterns, hence as signed `i64` values. Intermediate
overflow is irrelevant: every partial result is already reduced
mod 2^64, which is the semantics. Empty/short inputs take the
scalar path (`n < 2` guard), leaving `acc` untouched exactly as
scalar code does. (Subtraction and product reductions are also
ring operations, but Stage A whitelists only `+=`: `acc -= x` and
packed i64 multiply are excluded by §1, the latter for want of an
SSE2 instruction.)

**Trap preservation, assembled.** Either the guard fails and the
scalar loop runs untouched — traps, partial stores and all — or
the guard passes and the proofs above show no trap can occur and
the final state matches. There is no third outcome where vector
code stores some elements and then traps differently.

## 7. CPU dispatch

| Target | Stage A | Future |
|---|---|---|
| x86-64 (Linux/Windows/macOS) | SSE2, 2×i64/f64 lanes, no feature test; AVX2 4 lanes behind runtime `cpuid`/`xgetbv` dispatch, n≥16 | — |
| RISC-V (`rv64imfd`) | scalar | V extension, if/when targeted |
| arm64 (`arm64-macos`, `tokc.py`-only) | scalar | NEON, 2 lanes |

- **x86-64 / SSE2 is the baseline, not a feature.** SSE2 is part of
  the x86-64 architecture definition; every x86-64 CPU has
  `movupd`, `addpd`/`subpd`/`mulpd`, `paddq`/`psubq`, `pshufd`.
  No `cpuid`, no OSXSAVE check, no dispatch branch: the vector
  loop is emitted unconditionally (subject to §4's guard) on all
  three x86-64 operating systems, since the loop is pure
  computation and calling conventions never enter it. Vector
  temporaries come from the existing temp pool (`xmm0`–`xmm7`),
  never the `xmm8`–`xmm15` float-local registers (SPEC §10); the
  loop contains no calls, so no spill interaction arises on SysV,
  Win64, or macOS.
- **AVX2 is a runtime decision, never a compile-host assumption**
  (implemented, both compilers; `--no-avx2` forces the SSE2 path
  for bench/differential). Per kernel entry, after every §4 guard
  has passed and only when `n >= 16` (below that the `cpuid` cost
  is not worth paying; the SSE2 loop runs unchanged), dispatch
  runs before any AVX instruction is executed:
  1. `cpuid` leaf 0: max basic leaf `>= 7` (unsigned), so leaf 7
     exists;
  2. `cpuid` leaf 1: ECX OSXSAVE (bit 27) **and** AVX (bit 28) —
     OSXSAVE is what licenses executing `xgetbv` at all;
  3. `xgetbv` XCR0 bits 1 (xmm) and 2 (ymm) both set — the OS
     saves/restores ymm state; AVX2 silicon under an OS that does
     not must take the SSE2 path;
  4. `cpuid` leaf 7 subleaf 0: EBX AVX2 (bit 5).
  Any check failing branches to the SSE2 loop with no AVX
  instruction executed. `cpuid` clobbers `rax`/`rbx`/`rcx`/`rdx`
  and `xgetbv` clobbers `rax`/`rdx`; dispatch therefore pushes
  `rbx` (callee-saved) and `rdx` (the trip count `n`) and pops
  them on both exits. The slice pointers (`rsi`/`rdi`/`r8`), the
  scalar bits (`r9`) and its SSE2 splat (`xmm2`) are untouched by
  both instructions, so no other live register needs saving.
  The AVX2 loop uses `ymm0`/`ymm1`/`ymm2` only: `vmovupd`
  unaligned loads/stores (same alignment argument as §8),
  `vaddpd`/`vsubpd`/`vmulpd`, `vpaddq`/`vpsubq`/`vpand`/`vpor`/
  `vpxor`, scalar splat via `vbroadcastsd ymm2, xmm2` from the
  existing SSE2 splat (whose low 128 bits survive for the SSE2
  remainder), swapped subtraction as 3-operand VEX
  (`vsubpd ymm1, ymm2, ymm0`), prescale as a separate `vmulpd`
  before the add/sub — no FMA (§5). The i64 sum accumulates in
  `ymm0`, then `vextracti128 xmm1, ymm0, 1` + `vpaddq xmm0, xmm0,
  xmm1` folds the upper pair into the SSE2 accumulator (ring
  associativity, §6, at width 4). Every exit from the AVX2 path
  executes `vzeroupper` before legacy SSE, scalar code, any call
  or return, so no AVX/SSE transition penalty or dirty-upper
  state leaks; the dispatch-failure exit never touched ymm state
  and needs none. Remainder cascades 4 → 2 → 1 (§8).
- **RISC-V: V is not assumed.** Tok emits `rv64imfd` (SPEC §10);
  the risky emulator target and the profile Tok targets do not
  include the V extension, so Stage A RISC-V output is scalar,
  full stop. A future V stage needs a target/profile decision
  first, then runtime discovery appropriate to the environment
  (bare metal: `misa`/device tree; Linux: hwcap), and a
  length-agnostic loop (`vsetvli` with EEW=64) whose remainder is
  handled by the hardware strip-mining rather than a scalar tail.
  The §2–§6 proofs carry over unchanged; only lowering differs.
- **arm64 / NEON: future, and `tokc.py`-only until parity.**
  AArch64 NEON (ASIMD) with 2×f64 lanes (`fadd.2d`, `fmul.2d`,
  `add.2d`, unaligned `ldr`/`str` of `q` registers) is effectively
  baseline on Apple Silicon, so dispatch would be trivial — but
  `arm64-macos` codegen is `tokc.py`-only and keeps f64 as bits in
  integer registers today (SPEC §10), so NEON waits for that
  groundwork. Never claim `tokc.tok` parity for it.

Parity rule (AGENTS.md): a compiler change lands in both `tokc.py`
and `tokc.tok` with the bootstrap fixpoint byte-identical, except
the standing `arm64-macos` exception. Vectorisation is no
different: Stage A is not done until both compilers emit it and
the fixpoint holds. Because the compiler's own source contains
candidate loops, the fixpoint check is also a free differential
test — a mis-vectorised loop in `tokc.tok` shows up as a stage1 ≠
stage2 assembly diff or a self-host failure.

## 8. Remainder and alignment

**Remainder.** SSE2 path: write `n = 2q + r`, `r ∈ {0, 1}`. The
vector loop covers chunks `i = 0, 2, ..., 2q-2`; if `r = 1`, one
scalar iteration handles `i = 2q = n-1`, entered with the same
registers the scalar loop would have. AVX2 path cascades
4 → 2 → 1: the 4-lane loop covers `i = 0, 4, ..., 4⌊n/4⌋-4`,
`vzeroupper`, then the existing SSE2 pair loop covers a
remaining pair if `n mod 4 >= 2`, then the same scalar tail for
a final odd element (for the sum, the folded `xmm0` accumulator
feeds the SSE2 pair and the existing horizontal combine). §6's
induction covers the chunks at either width; the remainder
iterations are literally the SSE2/scalar code, so the
composition is exact for every `n`, including the `n < 2`
all-scalar case and the `n < 16` SSE2-only case.
No masked loads, no overlapping final chunk (the "store the last
16 bytes again" trick would re-store element `n-2` — harmless for
fill, wrong for a map whose source is the destination, and a
needless proof burden). `bench/vec.tok` uses odd `n = 100003` so
every bench run executes the remainder.

**Alignment.** Fresh arena allocations are 16-byte aligned (§2.1),
so for 8-byte elements a chunk at even `i` from an allocation base
is 16-byte aligned and could use `movapd`. But `sub(xs, 1, n)`
shifts the pointer by 8 bytes (8 mod 16), a parameter slice may
have any alignment its provenance gave it, and an odd chunk offset
would misalign even an aligned base. Stage A therefore always
emits unaligned accesses — `movupd` load/store — which are correct
at any alignment and, on modern x86, the same speed as aligned
forms when the address happens to be aligned. `movapd` on a
misaligned address raises #GP, a trap Tok semantics does not
contain; it may be emitted only with a static proof that
`ptr % 16 == 0` and the chunk offset is a multiple of 16 bytes,
which Stage A does not attempt. The §3 in-bounds proof is what
licenses the 16-byte access at all: both elements are inside the
slice, so the access touches only memory scalar code would touch
(possibly split across a cache line or page, which `movupd`
handles; both pages are part of the valid slice). One SSE2 trap
for the unwary: legacy packed arithmetic with a memory operand
(`addpd xmm0, [mem]`, `paddq xmm1, [mem]`) *does* require 16-byte
alignment of that operand — only `movupd`/`movdqu` are unaligned
forms. So every source slice is loaded with `movupd`/`movdqu` into
a register first and arithmetic is register-to-register; a pooled
broadcast constant may be a memory operand only if the pool entry
is 16-byte aligned. (VEX-encoded AVX forms lift this restriction,
the AVX2 lowering uses register operands throughout too.) Broadcast
constants (fill value, invariant scalar) are splatted once before
the loop — `movsd` + `shufpd` for f64, `movq` + `pshufd` for i64,
or a 16-byte-aligned pooled constant as a memory operand.

**Lowering sketch** (x86-64, map `a[i] = a[i] * 0.5 + b[i]`,
pointers and `n` already in registers, guard passed):

```asm
# vectorised: f64 map, SSE2 2 lanes, disjoint-or-exact checked
.Lvec:  movupd xmm0, [rax + rcx*8]     # a[i], a[i+1]
        mulpd  xmm0, [rip + .Lhalf2]   # * 0.5; constant pool 16B-aligned
        movupd xmm1, [rdx + rcx*8]     # b[i], b[i+1]; never addpd [mem]
        addpd  xmm0, xmm1
        movupd [rax + rcx*8], xmm0
        add    rcx, 2
        cmp    rcx, r8                 # r8 = n & ~1
        jb     .Lvec
        # scalar remainder / fallback follows
```

Sum: `pxor xmm1, xmm1`, loop `movdqu xmm0, [ptr + i*8];
paddq xmm1, xmm0` (again, no `paddq` memory operand), then
horizontal combine (`pshufd xmm0, xmm1, 0x4E; paddq xmm1, xmm0;
movq rax, xmm1`), add into `acc`, scalar remainder. Fill: splat
once, loop `movupd [ptr + i*8], xmm0`.

## 9. Verification checklist for the implementation

Differential, optimised vs `--no-opt`, identical stdout and exit
code (and identical trap message where applicable):

- Trip counts 0, 1, 2, 3, odd/even, large; negative bound `0..n`.
  AVX2 threshold/remainders: 15, 16, 17, 18, 19, 20, 21, 31, 33,
  each opt (AVX2 dispatch) vs `--no-avx2` (SSE2) vs `--no-opt`
  identical (`tests/run_differential.py` vec-* cases).
- Exact overlap in-place map; shifted `sub` overlap both
  directions (must take scalar path — check the assembly comment);
  disjoint `sub` windows of one allocation (may vectorise).
- Parameter slices: same slice twice, shifted views, source
  shorter than destination (partial stores, then bounds trap,
  identical memory at trap), source longer than destination.
- `arena_reset` reuse: allocate, reset, reallocate overlapping,
  map — result must match scalar.
- i64 sum overflow: elements near `i64` min/max, sum wrapping
  multiple times; odd count so the remainder participates.
- f64 map over NaN, ±inf, -0.0, denormals: bit-identical results.
- `sub(xs, 1, n)` destination (8 mod 16): no alignment fault.
- `bench/dot.tok` assembly contains no packed FP add/mul in the
  reduction loop; `bench/vec.tok` assembly shows the vector loops
  and its output matches `bench/vec.c` exactly (integer checksum,
  so `run_bench.py` needs no float tolerance for it).
- Both test suites green and bootstrap fixpoint byte-identical
  (§7 parity rule); RISC-V and arm64 output unchanged (scalar).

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
`README.md` and `docs/PROOF.md`. (Promises are user-facing
security proofs; this document's proofs are the vectoriser's
internal legality obligations — different layer, same discipline:
prove it or emit the safe thing.)
