# Changelog

Tok uses semantic versioning, bumped by stage/round: **patch**
(0.3.x) for small bugfixes, **minor** (0.x.0) for bigger
features, **major** (x.0.0) for breaking changes. The family
version is **0.8.0** (tok-lang, tok-tools, tok-native-ide,
tok-web-ide), recorded in each repo's `VERSION` file — the
single source of truth packaging and `--version` output are
checked against (`tests/run_version.py`). tok-js (0.8.0) and
tok-ui carry their own stage numbers and are never downgraded
to match the family.

## 0.8.0 — 2026-12-30

- Promises phase 4 (2026-12-30, "do whatever else
  finishes it" — the finishing phase): termination
  (`decreases <expr>` fn clause and `invariant F decreases E`
  on for-cond loops; total correctness with a measure,
  partial correctness without, as before),
  `break`/`continue`/`ret` inside proved loops, nested i64
  proved-fn calls inside expressions (non-mutating,
  single-arm ensures; struct/`!T`/slice/mutating/disjunctive
  callees bind first), nonlinear multiplication `x * y` as a
  product atom with sound linear facts when each factor's
  sign or constant bounds are provable (truly unbounded
  rejected honestly; not SMT-grade), division/modulo and
  element reads inside clauses (guard first:
  `b != 0 && a / b >= 0`), stronger variable-divisor facts
  (`|q| <= |a|`, `|r| < |b|` via sign cases), counterexamples
  extended to division and local array-literal mutation fns,
  `[]i64` literals tracked in proved bodies, and raised
  prover pool caps in `tokc.tok` — in **both compilers**
  under `--prove`, always shape-validated without it. Zero
  runtime cost: proved assembly identical modulo source
  comments. Bootstrap fixpoint byte-identical; prove parity
  cases in `tests/run_selfhost.py` (118/118 both-compiler
  checks), compiler cases in `tests/run_proof.py` (59/59).
  Standalone `proof/tokprove.py` brought to parity for its
  pure-i64 subset (decreases/nonlinear/clause division;
  `--strip` removes `decreases`); it still has no
  calls/loops/slices/structs/`!T` — use `tokc --prove`
  beyond the subset. Remaining honest bounds: `!io` and f64
  promises, SMT-grade nonlinear, key management/governance
  (docs/PROOF.md).
- Fixed a phase-3 prover unsoundness: the variable-divisor
  remainder bound for dividend <= 0 and divisor < 0 had the
  wrong sign, so `ensures ret > 0` for `a % b` with
  `a == -7 && b == -2` was wrongly proved in both compilers
  and `proof/tokprove.py`. Fixed in all three;
  regression-tested (`ret <= 0 && ret >= -1` proved,
  `ret > 0` rejected with counterexample).
- Family version 0.7.0 -> 0.8.0 sweep: VERSION files,
  embedded `--version` strings, packaging, README, wiki,
  llms.txt (tok-tools cache-key strings left as format keys).

## 0.7.0 — 2026-12-30

- Promises phase 3 (2026-12-30): proved-fn calls (whole
  right-hand side of decl/assign/`ret`; callee `promise`
  checked at the call site, `ensures` assumed, disjunctive
  arms branched; mutation frame havoc; recursion partial
  correctness), element mutation/reads (`xs[i] += v`, bounds
  proved, `sum` updated, `each` bounds kept or weakened by
  the delta), division/modulo in the body (nonzero divisor
  and no `i64lo / -1` proved; constant divisor exact), and
  `!T` params/return (`ok(ret)`/`err(ret)` in clauses;
  `ok(v)`/`err(c)`/`?`/`match` in the body; `!struct`
  invariant on the ok path) — in **both compilers** under
  `--prove`, always shape-validated without it. Zero runtime
  cost: proved assembly identical modulo source comments.
  Bootstrap fixpoint byte-identical; prove parity cases in
  `tests/run_selfhost.py`, compiler cases in
  `tests/run_proof.py` (36/36). Standalone `proof/tokprove.py`
  remains the phase-0/1 subset checker. Family version
  bumped to **0.7.0**; sibling repos swept to 0.7.0.

## 0.6.0 — 2026-12-29

- Promises phase 2 (2026-12-29): struct invariants
  (`invariant supply == a + b && a >= 0` after the fields,
  assumed on entry, proved on exit even without clauses),
  slice sums (`sum(xs)`/`each(xs)` promise-only builtins,
  `len(xs)`), and loop invariants (for-range/for-slice/
  for-cond, initiation/preservation/exit; for-slice ghosts
  `seen`/`count`; for-cond partial correctness, termination
  not proved) — in **both compilers** under `--prove`, always
  shape-validated without it. Fn clauses extend to
  `[]i64`/struct params and return; element mutation, calls
  in a proved body, and loop-without-invariant are rejected
  honestly (phase 3). Zero runtime cost: proved assembly is
  identical modulo source comments. Bootstrap fixpoint
  byte-identical; prove parity cases in
  `tests/run_selfhost.py`, compiler cases in
  `tests/run_proof.py`. Standalone `proof/tokprove.py` remains
  the phase-0/1 subset; its `--strip` removes invariant
  clauses too. Family version bumped to **0.6.0** in tok-lang;
  sibling repos swept to 0.6.0.

## 0.5.0 — 2026-12-29

- Promises phase 1 (2026-12-29): `promise`/`ensures`
  clauses are now in **both compilers** — parsed on the fn
  signature, shape-validated always, and proved with `--prove`
  before codegen (pure i64 fns, linear arithmetic, Fourier–
  Motzkin, overflow obligations, counterexamples; nonlinear
  rejected honestly). Zero runtime cost: proved assembly is
  identical modulo source comments. Bootstrap fixpoint
  byte-identical; prove parity cases in `tests/run_selfhost.py`,
  compiler cases in `tests/run_proof.py` (14/14). Phase 2
  (struct/loop invariants, `sum(xs)`) and phase 3 (proved-fn
  calls) still to come. Family version bumped to **0.5.0** in
  tok-lang; sibling repos swept to 0.5.0.

- Docs: every `.md` in the repo (README, SPEC, AGENTS,
  CONTRIBUTING, both books, wiki incl. new Promises page,
  packaging, design docs) updated with promises and with the main
  selling features stated up front: **saving tokens, tok-tools,
  tok-ui, and promises** (math proofing for security). Stale MIT
  licence lines corrected to GPL-3.0-or-later.

- Promises phase 0 (2026-12-29, Rattle-style math proofing):
  scope `docs/PROOF.md`, standalone checker `proof/tokprove.py`
  (pure i64, linear arithmetic, exact Fourier–Motzkin, overflow
  obligations, counterexamples), ledger example, tests
  `tests/run_proof.py` 10/10 at the time; phase 1 above
  landed it in both compilers.

## 0.4.2 — 2026-12-23

- Licence changed to GPL-3.0-or-later (keeping stuff open over maximum adoption). See LICENSE.

## 0.4.1 — 2026-12-23

- `wasm-wasi` target in both compilers (byte-identical
  modules): the `wasm` env runtime contract implemented
  in-module over `wasi_snapshot_preview1`, so any WASI host
  runs Tok programs (`_start`, argv, files under the first
  preopen; float literals parsed in-module, not correctly
  rounded). Reference host `tests/wasm_wasi_host.js`,
  differential suite `tests/run_wasi.py` 26/0 (native vs
  Node WASI, py/tok byte parity). New
  `examples/chip8.tok`: a CHIP-8 emulator core in Tok,
  identical output native / wasm / wasm-wasi. Plain `wasm`
  output byte-unchanged.

## 0.4.0 — 2026-12-22

- Semantics parity (rounds S+T judgment probes: 250
  programs — evaluation order, loop/match/result/closure
  capture semantics, globals/name clashes, arena/addr/host
  builtins, big-aggregate ABI, `_` bindings — opt, x86-64
  run + wasm byte parity, both compilers; 204 of them
  again `--no-opt`; 15 `--lib`/`export fn` C-host cases).
  No divergence found and no compiler change needed; slice
  ordering and struct/enum/result equality still rejected
  in both, pending the maintainer's decision. Regression tests in
  `run_selfhost.py` (st/st-reject blocks, both compilers,
  opt/no-opt).
- Diagnostics/CLI parity (rounds Q+R probes: 198 invalid/
  edge programs + 70 CLI flag cases, both compilers —
  accept/reject, line number, exit code and crash-freedom
  compared; slice ordering and struct/enum/result equality
  still rejected in both, pending the maintainer's decision).
  `tokc.tok` bad-`use`-line errors now carry the expanded
  line number (matching `tokc.py`'s parse-error line, nested
  `use` included), `use` cycles print the input filename and
  the full chain (`tokc: FILE: use cycle: a -> b -> a`, was
  `use cycle involving a` with no filename), and a missing
  `use` file names the input file too. `--target ""` is an
  unknown target in `tokc.tok` (it silently defaulted to
  riscv64); an empty-string input argument is `no input
  file`, exit 2, in both (`tokc.py` said `cannot read `,
  exit 1; `-o ""` already meant "default" in both). A
  zero-byte `use`d file is still accepted by `tokc.py` and
  rejected by `tokc.tok` (readfile: empty is failure) — the
  documented empty-file limitation. Regression tests in
  `run_selfhost.py` (CLI + use-diagnostics blocks).
- CLI/diagnostics parity (rounds O+P probes: 51 CLI cases,
  101 semantics cases × opt/no-opt — every valid program ran
  identically; all differences were wording). Both compilers
  now accept `--help`/`-h` (usage to stdout, exit 0; it was an
  unknown option in both). Usage errors name the problem on
  stderr, exit 2, in both (`tokc.py` printed its long help to
  *stdout* for a bad target / wrong file count; `tokc.tok`
  printed generic usage for everything) — unknown option,
  unknown target, missing `--target`/`-o`/`--arena-mib`
  value, no/extra input file. The assembly-only self-hosted
  compiler rejects `--exe`/`--elf`/`--link` by name instead
  of generic usage. `tokc.tok` diagnostics now carry the
  input filename like `tokc.py` (`tokc: FILE: line N: …`,
  including the need-`!io`, type-mismatch and libm sites that
  bypassed `die`), and name the variable/parameter in
  unknown-variable, already-declared and duplicate-parameter
  errors; `no main function` has no line part in either.
  Empty input: `tokc.py` says `no main function`; `tokc.tok`
  cannot tell missing from empty through `readfile` (empty
  is failure by design), so it says `cannot read … (missing
  or empty)` — same for an empty `use`d file. Slice ordering
  and struct/enum/result equality stay rejected in both,
  pending the maintainer's decision. Stale docs fixed: `tokc.py` help
  no longer calls Windows/macOS unrun, and the book no
  longer calls `arm64-macos` `tokc.py`-only. Regression
  tests in `run_selfhost.py` (CLI block, both compilers).
- Fix: `-o` means the same in both compilers, and an
  unwritable output is a clean error in `tokc.py`. `-o` is a
  base name (trailing `.elf`/`.exe`/`.s`/`.wasm` stripped,
  `.s`/`.wasm` appended — `tokc.py`'s rule, already the
  documented one); `tokc.tok` used the value verbatim, so
  `-o hello` wrote `hello` there and `hello.s` in `tokc.py`
  (and `-o hello.wasm` on wasm vs `-o hello`). Default output
  is now input-minus-extension in both. `tokc.py` also
  trace-backed when the output directory did not exist; it
  now prints `tokc: cannot write …`, exit 1, matching
  `tokc.tok`. Found by a CLI parity probe (53 cases; the
  remaining differences are message wording and the
  documented assembly-only `--exe`/`--link`); a 235-case
  semantics/opt/wasm-parity probe the same round agreed
  everywhere. Regression tests in `run_tests.py`/
  `run_selfhost.py`, docs mirrored.
- Fix: declared types past the hundredth work in `tokc.tok`.
  Its type codes were `200 + index`, so struct/enum #101+
  (closure environments count too) fell out of the aggregate
  band and slice/result of them collided with other bands —
  `alloc(S250, 2)` was rejected as indexing a non-slice
  while `tokc.py` compiled it. Declared types are now
  `1000 + index` (the full 1024 table) and slice/result of
  a declared type interns as a composite type, like nested
  slices. Found by a semantics/robustness parity probe
  (454 cases); regression tests in all three suites.
- Fix: compiler table overflows in `tokc.tok` are clean
  errors, never `trap: index out of bounds`. Scope depth
  (was 1024), live locals, parameters, captures/free
  variables, match arms, loop labels, string literals,
  fn-type parameters and `use` paths/files all trapped at
  their pool sizes; pools are enlarged (locals/params/
  fields/captures 32768, scopes/loops 16384, composites
  32768) and every cap now dies with a `too many …` /
  `… nested too deeply` message. Same probe.
- Fix: parser nesting is capped at 4096 in both compilers
  (`expression/blocks/type nested too deeply`). Past
  ~25000 nested parens `tokc.tok`'s parser recursion
  overflowed its 16 MiB BSS stack into the arena
  (corruption, traps, segfault); `tokc.py` rejected ~80
  parens on Python's recursion limit. `tokc.py` now raises
  its limit and runs `main()` on a big-stack thread, and
  its wasm `type_of` is memoised (long operator chains
  were O(n²): 4000-term sum 54s → instant). Docs mirrored
  (SPEC §11, both books, wiki).

- Fix: `_` separators in float literals work everywhere in
  both compilers, including before the `.`/`e` (`1_.5`,
  `1_e5`, `1_000.5`). The float-printing prelude trigger
  missed `1_.5`/`1_e5`, so `print(1_e5)` crashed `tokc.py`
  (internal `KeyError`) and trapped `tokc.tok`; and
  `tokc.tok` emitted `.double 1_000.5` verbatim, which the
  assembler rejects, so any `_` float broke its native
  output (wasm was fine). Trigger now scans the whole
  digit run in both; `.double` emission strips `_`.
  Found by a literals/operators parity probe; regression
  tests in `run_tests.py`/`run_selfhost.py`/`run_wasm.py`,
  docs mirrored (SPEC, both books, wiki).
- Fix: a hex literal needs at least one digit after `0x`
  in both compilers. `print(0x)`/`print(0x_)` silently
  compiled to `0` in `tokc.tok` and crashed `tokc.py`
  (internal `ValueError`); both now give the clean compile
  error `hex literal needs at least one digit after 0x`.
  Same probe (461 wasm-parity cases + 308 target-matrix
  cases, the only mismatches); regression tests in
  `run_tests.py`/`run_selfhost.py`, docs mirrored.
- Fix: CLI/input errors in `tokc.py` are clean, never
  tracebacks — `-o`/`--link` without a value (exit 2, like
  `--target`), unreadable input file/directory (`tokc: cannot
  read …`, exit 1, matching `tokc.tok`). Source is bytes in
  both compilers: a raw non-UTF-8 byte in a string/comment
  now round-trips in `tokc.py` (surrogateescape) exactly as
  in `tokc.tok`, wasm byte-identical, instead of a
  `UnicodeDecodeError`. Found by a CLI/target parity probe
  (116 cases; the `--exe` riscv64 asymmetry is the
  documented assembly-only `tokc.tok`).
- Fix: identifiers, digits and char literals are ASCII in
  `tokc.py` too (SPEC §2). It used Python `str.isalpha`/
  `isdigit`, so `café := 1`, `print(٣)`, `print(1.٥)` and
  `print('é')` compiled there and were rejected by
  `tokc.tok`. All four are now compile errors in both;
  non-ASCII in strings/comments stays UTF-8 bytes. Found by
  a declaration/closure/struct parity probe (226 cases, the
  only mismatches); regression tests in
  `run_tests.py`/`run_selfhost.py`, docs mirrored (SPEC,
  both books, wiki).

- Fix: `%=` on `f64` is a compile error in both compilers
  (`%= needs integers`), like binary `%`. It was accepted
  everywhere before: `tokc.tok` emitted integer-mod code on
  the float bits, `tokc.py` crashed with a bare `KeyError:
  '%'` on x86-64/wasm and silently accepted on RISC-V.
  Found by a compound-operator × type parity probe (the
  other 49 combinations already agreed). Docs mirrored:
  SPEC, both books, and the wiki now list the full compound
  set `+= -= *= /= %=` (bitwise forms `i64` only) instead
  of the stale pre-`/=`/`%=` lists. Regression tests in
  `run_tests.py`/`run_selfhost.py`.
- Fix: float-printing prelude trigger parity (both compilers).
  `tokc.tok` injected the prelude on any bare math-builtin
  name, so bench `loopsum`/`strscan` (loop variable `round`)
  produced wasm ~1.3 KB larger than `tokc.py` — bench byte
  parity broken. `tokc.py` had the mirror bug: its regex
  required `(` right after optional whitespace, so a call
  split by a comment (`sqrt // root` then `(2)`) got no
  prelude and failed to link (`__tok_print_f64` undefined).
  Both now trigger on exactly the same thing: an `f64` type,
  a float literal, or a builtin call with only whitespace
  and `//` comments between name and `(`. All eight bench
  programs are wasm byte-identical between compilers again;
  regression tests in `run_tests.py`/`run_wasm.py`.
- Trailing commas (both compilers): every comma-separated
  list now accepts one trailing comma — function/closure/
  fn-type parameters, call arguments (direct, indirect,
  variant payload, `alloc(T, n,)`), array elements, struct
  literals, struct/enum declarations and match arms (the
  last three already did). `f(a, b,)`, `[1, 2,]`, `P{x:1,}`
  parse; a leading or doubled comma stays a compile error.
  Parser-only: no AST or codegen change, bootstrap fixpoint
  and wasm byte parity unchanged in kind.
- Context-typed empty array literal (both compilers, all
  targets incl. wasm): `[]` takes the slice type its context
  expects — `f([])`, `ret []`, `xs = []`, `P{xs: []}`,
  `E.V([])`, `ok([])`, `[[], [1]]` (leading empty row typed
  by a sibling), `f([[], []])` for `[][]T`, match arms (from
  the expected type or an earlier arm), and `xs == []` /
  `"" == []`. It lowers exactly as `alloc(T, 0)`. With no
  slice context (`x := []`, `len([])`, `print([])`,
  `[] == []`) it stays a compile error naming the remedy,
  and a non-empty literal still takes its first element's
  type (`f([1, 2])` for `[]u8` remains an error).
  `tokc.py` annotates the literal node with the context type
  (mirroring `nty[]` in `tokc.tok`); wasm output
  byte-identical between compilers, bootstrap fixpoint
  byte-identical. `examples/empty-slices.tok`; tests in all
  three suites.
- Nested slices / string tables (both compilers, all targets
  incl. wasm): `[][]T` at any depth — `["ada", "grace"]` is a
  `[][]u8`, `[[1, 2], [3, 4, 5]]` a ragged matrix,
  `alloc([]u8, n)` a runtime table (fresh elements are empty
  slices). The inner slice is a 16-byte `(ptr, len)` element
  copied by value; storage behind it is shared. Works as
  parameter/return, global, struct field, enum/`!T` payload
  (`![][]u8`), closure capture, `for`-in, `len`/`sub`/`addr`,
  bounds-checked at every level. Equality/ordering on the
  outer slice stay compile errors (scalar-element equality
  only; inner slices compare as usual), and `[]!T` stays
  rejected at every depth. `tokc.tok` interns the composite
  type codes its arithmetic bands cannot encode (legacy
  encodings unchanged); wasm output byte-identical between
  compilers, bootstrap fixpoint byte-identical.
  `examples/nested-slices.tok`; tests in all three suites.

- Slice equality (both compilers, all targets incl. wasm):
  `a == b` / `a != b` on same-type scalar-element slices
  (`i64`/`i32`/`u8`/`bool`/`f64`), lengths first then
  elementwise, first mismatch stops; strings compare
  directly. `f64` elements are IEEE: NaN-containing slices
  are unequal to everything including themselves, `-0.0`
  equals `0.0`. Ordering/arithmetic on slices and equality
  on struct/enum/fn-element slices remain compile errors
  with named remedies. Wasm output byte-identical between
  compilers; regression tests in `run_tests.py`/`run_wasm.py`.

- Hex bit-pattern literals (2026-12-22, both compilers):
  a hex literal is a 64-bit pattern read as signed `i64`, so
  `0xffffffffffffffff` is `-1` and `0x8000000000000000` is
  `-9223372036854775808`; more than 16 significant hex digits
  is a compile error. Decimal keeps the 2⁶³ magnitude cap.
  Narrow contexts range-check the signed value
  (`0xffffffff` = 4294967295 does not fit `i32`;
  `i32(0xffffffff)` wraps explicitly). No binary literals
  exist, so hex is the only bit-pattern spelling. Found
  probing it: a hex literal adapting to `f64` emitted
  `.double 0xffff...` from `tokc.tok`, which the assembler
  reads as a huge float; the float pool now emits exact bits.
- Fix: narrow literal overflow through a unary-minus chain
  (both compilers). `u8(300)` wrapping to 44 is by design —
  the explicit conversion is where wrapping is asked for, and
  a bare `300` in a `u8` context was already rejected — but
  `ret --300` from a `u8` function slipped past the fit check
  (only a single minus was unwrapped) and returned 300.
  Literal fit checks now evaluate the whole minus chain at
  its true signed value in every context (return, argument,
  assignment/compound, binary op, array/struct/enum/`ok`
  payload, match arm). Same round: decimal literal magnitude
  is capped at 2⁶³ in the lexer, so
  `99999999999999999999` is a compile error instead of
  silently wrapping (or emitting assembly
  the assembler rejected), and bare `9223372036854775808` is
  rejected in i64-default contexts (declaration, global,
  `print`, binary/bitwise operands, array first element,
  match arm, expression statement) and in `f64` contexts;
  `-9223372036854775808` and explicit `i64(9223372036854775808)`
  still work. Also fixed `tokc.py` crashing with an internal
  error on a match whose later arm is an int literal adapting
  to `f64` (`A => 1.5, B => 2`): it now converts, matching
  `tokc.tok`. Regression tests in both suites; bootstrap
  fixpoint unchanged in kind (B == C byte-identical).
  Same round, found probing it: the optimiser inlined small
  pure single-`ret` functions with a `u8`/`i32`/`f64`
  parameter or return, and a substituted int literal lost
  that type — `f(x:u8) -> u8 { ret x + 100 }` at `f(200)`
  folded to 300 instead of 44, `f(x:f64) -> f64 { ret x }`
  at `f(2)` printed `2` instead of `2.0`, optimised-only,
  in both compilers (tokc.tok only on the arithmetic form).
  Such functions no longer inline; opt and `--no-opt` agree.

- Closures / fn values (both compilers, all targets incl.
  wasm): `cb: fn(i64,i64) -> i64`, `on_click: fn(i64) !io` —
  fat pointer (code, env) 16 bytes / two registers like a
  slice, stored in locals, globals, parameters, returns,
  struct fields, enum/`!T` payloads and slice elements
  (`alloc(fn(i64) -> i64, n)` included). Inline
  `fn(x:i64) -> i64 { ret x + k }` captures enclosing locals
  by value into an arena env struct (read-only captures;
  shared mutable state via captured slice/global;
  non-capturing closures allocate nothing, env = 0);
  top-level fns pass by name through a wrapper thunk (direct
  calls unchanged); context-typed shorthand `fn(x) { ... }`
  where a fn type is expected. Effects strictly invariant
  (no widening either way; calling an `!io` fn value needs
  `!io` caller). No fn equality, no self-recursive closure
  in v1, fn values banned in `extern fn`/`export fn`
  signatures (i64 handle + dispatch fn pattern). Hidden env
  register counted in the argument-register budget. Wasm:
  code word is the function index, one funcref table +
  `call_indirect`, byte-identical modules from both
  compilers. Devirtualisation and indirect tail calls
  deferred. Design: docs/CLOSURES-DESIGN.md; SPEC §6.3;
  `examples/closures.tok`.

- Compound `/=` and `%=` (both compilers, all targets):
  `n /= 7`, `xs[i] %= 5`, `p.x /= 4`, `f /= 2.0` now parse and
  lower like `+= -= *=` (found by DeepSeek's 300-program
  corpus, 2026-12-21: four programs used `n /= 10`).
  Integer forms trap on zero divisor and wrap i64-min / -1,
  exactly as `/` and `%`.

- `arm64-macos` codegen in the self-hosted compiler: `tokc.tok`
  gains `--target arm64-macos` (target 6) matching `tokc.py`'s
  Arm64 backend — AAPCS64 x0/x1, args x0-x7, x29 frame,
  callee-saved x19-x24 register locals, no f64 register locals,
  16-aligned push/pop, `movz`/`movk` constants, adrp/@PAGE
  globals, extern ABI incl. f64 d-registers and stack args,
  `--lib` export wrappers, libSystem runtime with `_main`.
  Both compilers now emit every target; arm64 remains
  cross-assembled/linked only (Mach-O arm64, ad-hoc signed),
  not executed on Apple Silicon, and variadic `extern fn`
  remains unsupported there. Also fixed `tokc.py`'s arm64
  `_main` storing argc through an unset register (`__argc`
  address now loaded with adrp/add first, as `tokc.tok` emits).

- AVX2 vectorisation (both compilers, x86-64): proven
  map/fill/copy + i64 sum idioms lower to a 4-lane AVX2 loop
  when runtime dispatch (`cpuid` max-leaf ≥ 7, leaf 1
  OSXSAVE+AVX, `xgetbv` XCR0 xmm+ymm, leaf 7 EBX AVX2) proves
  CPU+OS ymm support and the trip is 16+, after the existing
  length/overlap guards; remainder cascades 4 → SSE2 pair →
  scalar tail, `vzeroupper` on every AVX2 exit, no FMA, f64
  reductions still never reassociated. `--no-avx2` forces the
  SSE2 2-lane path (byte-identical to the pre-AVX2 emission).
  Proofs/design: bench/VECTORISATION.md §7–§8; differential
  coverage at lengths 0,1,2,3,15–21,31,33 (opt vs `--no-avx2`
  vs `--no-opt`).

## 0.3.0 — 2026-12-21

Family minor bump (bigger features since 0.2.0: riscv64-linux
and wasm targets, math builtins, optimiser/self-hosting fixes
below). Packaged release assets are still v0.2.0 until the
0.3.0 release is built/tagged.

- Fix: passing a struct/enum of ≤8 bytes by value corrupted
  caller locals on RISC-V — a ≤16B aggregate travels in two
  registers and the callee spills both words into its param
  slot, but the slot was sized to the type (8B), so the
  second-word spill overwrote the slot above it (saved `s0`),
  and every caller local addressed through `s0` then read as
  0 (`len(xs)` trapped). Frame aggregate slots are now
  16 bytes minimum (as globals already were), and the absent
  second word of a ≤8B aggregate is zeroed instead of read
  past the object. Both compilers. Found by Gemini's corpus
  batch 4 (212, 2026-12-20). Regression cases in
  `tests/run_tests.py` and `tests/run_riscv_linux.py`
  (both compilers, opt/--no-opt); SPEC/books state the rule.

- Fix: unsound bounds-check elimination in
  `for i in 0..len(xs)` loops — the proof was taken at loop
  entry and applied to the whole body, so assigning the loop
  variable (`i += 5`) or reassigning the slice (`xs = [99]`)
  before `xs[i]` read out of bounds under the optimiser where
  `--no-opt` trapped. The proof is now invalidated when either
  name is assigned or shadowed (decl, nested loop variable,
  match binding) anywhere in the body, and a global slice
  gets no proof (a call could reassign it); element mutation
  and `addr(xs)` stay proven. Both compilers. Found by
  Gemini's corpus batch 3 (149/150, shadow cases 160/161,
  2026-12-20). Regression cases in `tests/run_tests.py`
  (x86-64 + bare RISC-V, opt/--no-opt) and
  `tests/run_riscv_linux.py` (both compilers, opt/--no-opt);
  SPEC/books state the rule.

- Docs: SPEC §5/§6/§8 (and books) now state as fact the corners
  Claude's corpus batch 2 verified 47/47 (2026-12-20): dead
  code after `ret` / after a statement `match` whose arms all
  `ret` is accepted; `expr?` is valid as a bare statement;
  `exit(code)` needs no trailing `ret` in a void function/main
  (a non-void function still needs one — the return-checker
  does not treat `exit` as returning); main's exit code is the
  low byte of its return value (`ret 300` → 44, `ret -1` →
  255); a bare `ret` in void main exits 0.

- Fix: bare `ret` in a `void` function (notably `void` main)
  returned whatever stale value sat in the return register —
  as main's exit code that meant garbage instead of 0. The
  void zeroing was emitted before the return label, so the
  jump from a bare `ret` skipped it; the label now comes
  first, in both compilers (all native targets; wasm was
  already correct). Found by Claude's corpus batch 1
  (`two_pointer`, 2026-12-20). SPEC/books now state plainly:
  void main exits 0, fall-off or bare `ret` alike. Regression
  cases R1–R4 in `tests/run_tests.py` (x86-64 + bare RISC-V,
  opt/--no-opt) and `tests/run_riscv_linux.py` (both
  compilers, opt/--no-opt).

- Math builtins (both compilers, SPEC §8): stage-1
  `sqrt fabs floor ceil round trunc fmin fmax` lower to hardware
  instructions on every target (x86-64 SSE2 sequences — no
  SSE4.1 `roundsd` assumed; RISC-V `fsqrt.d`/`fcvt` rounding
  modes; arm64 `frint*`; wasm `f64.*`), one documented
  semantics (`round` half-to-even, `fmin`/`fmax` propagate NaN
  and order `-0.0` below `+0.0`, signed zeros preserved), and
  constant-fold exactly under the optimiser. Stage-2
  `sin cos tan asin acos atan atan2 exp log log2 log10 pow
  hypot` lower to auto-declared libm externs (no declaration
  needed; `--exe` adds `-lm` on Linux; msvcrt/libSystem on
  Windows/macOS); bare-metal `riscv64` and `wasm` are a compile
  error naming the target instead of a link failure. Math
  names are not reserved — a user `fn`/`extern fn` of the same
  name shadows the builtin. tok-js drops its hand-declared
  libm externs and uses the builtins in its Math fast/general
  paths (`trunc`/`fmin`/`fmax` included); its JIT Math
  intrinsics were already inline/libm-shim and are unchanged.

- `wasm` target in both compilers: Tok compiles to
  WebAssembly (`.wasm` binary, byte-identical modules from
  `tokc.py` and `tokc.tok`; design + `env` host contract in
  `docs/WASM.md`, reference host `tests/wasm_host.js`).
  Full language subset (structs/enums/`!T`/match, slices,
  floats via a once-in-`tok_init` host parse import,
  globals, `export fn`/`--lib`, `extern fn` as imports,
  files/argv/exit builtins, traps with native messages).
  No optimiser/dead-code elimination/tail calls/`.wat` on
  this target; `--arena-mib` capped at 1024; WASI is a
  later stage, not faked. Proven in the sandbox:
  differential suite 154/0 (native vs Node vs tok-wasm JIT
  vs interpreter fallback, py/tok byte parity), bootstrap
  fixpoint byte-identical, `tokc.tok`->wasm under Node
  recompiles itself byte-identically. Known tok-wasm JIT
  issue: `memory.grow` to ~1 MiB+ traps there (Node fine).
  Family version bump (minor, feature stage) deferred:
  VERSION is shared across tok-tools/IDEs/packaging and
  must move family-wide in one stack.

- `riscv64-linux` target in both compilers (bare-metal
  `riscv64` unchanged): Linux lp64d ELF, own `_start` + raw
  syscalls (write/read/openat/close/fstat/exit_group) and
  static/no-libc when no `extern fn` is used; C `main` entry
  + lp64d C ABI when it is (link e.g. static musl:
  `riscv64-linux-musl-gcc -static`, or set `TOK_RISCV_CC`).
  `--lib` works too. Two latent RISC-V codegen bugs fixed for
  real programs in both compilers: frame slots beyond the
  12-bit load/store offset (frames > ~2 KiB, e.g. tok-ui
  runtime main) expand via t6, and every codegen jump/branch
  is far-safe (auipc+jalr; jal reaches only +-1 MiB and
  branches +-4 KiB, tok-ui runtime text is >2 MB). The
  frame expansion only fires out of range; far jumps change
  RISC-V assembly for every program (x86/arm64 unchanged). Motivating case:
  tok-ui runtime for the rustos RISC-V guest (tok-js
  interpreter-only there; JIT emits x86-64). Proven in the
  sandbox under the new bundled RV64IMFDC Linux user-mode
  emulator (`tests/rv64_linux_emu.py`; `run_riscv_linux.py`
  prefers `qemu-riscv64` when present): riscv64-linux suite
  100/0 (examples both compilers opt/no-opt, argv/files/
  traps, extern/lib/bare shapes, runtime-text parity),
  tokc.tok compiled for riscv64-linux compiling fib
  byte-identically, bootstrap fixpoint byte-identical.
  Not yet proven under QEMU, on RISC-V hardware, or in the
  rustos guest — owed on the reference machine.


- `--arena-mib N` in both compilers (all targets, `--lib`
  included; arm64-macos tokc.py-only as usual): sizes the BSS
  bump arena at compile time, default 64 MiB, range 1..4096,
  anything else a usage error (exit 2). Default output is
  byte-for-byte unchanged; `--arena-mib 256` emits
  `__arena: .skip 268435456` from both compilers. Motivating
  case: embedders such as tok-js in Pluto outgrowing 64 MiB.
  SPEC §7/§9, both books, wiki updated. Proven: a 100 MiB
  alloc runs on x86-64 with `--arena-mib 256` (both compilers)
  and traps `arena exhausted` at the default; 256 MiB assembly
  assembles for every target. Language 345/0, self-host 106/0
  (bootstrap fixpoint byte-identical, also under
  `--arena-mib 256`), differential 281/0, platform 75/0,
  version pass.

- Bitwise/shift operators in both compilers (arm64-macos
  tokc.py-only, as usual): `& | ^ ~ << >>` plus compound
  `&= |= ^= <<= >>=`, for SWAR-style packed-lane work
  (tok-ui blending). i64-only — `f64`/`i32`/`u8`/`bool`
  operands are compile errors, convert with `i64(x)`.
  Rust-like precedence: shift > `&` > `^` > `|`, all above
  comparison (`x & 0xff == 0` is `(x & 0xff) == 0`), shift
  below `+ -`. `>>` arithmetic; shift count masked `& 63`
  on every target (hardware semantics, no trap). Optimiser
  constant-folds, applies evaluation-preserving identities,
  and vectorises proven i64 `& | ^` maps (pand/por/pxor);
  shifts stay scalar. SPEC §4, books, llms.txt updated.
  Platform 75/0, version pass, bootstrap fixpoint
  byte-identical; x86-64 run/differential green (RISC-V
  run proof pending emulator rebuild in sandbox; RISC-V
  assembly assembles clean).

- `export fn` + `--lib` in both compilers (arm64-macos
  tokc.py-only, as usual): Tok as a static library for a
  C/Rust host. `--lib` emits no entry point and requires no
  `main`; it emits `tok_init` (global initialisers exactly
  once, idempotent) plus one C-ABI wrapper per `export fn`
  (verbatim symbol, `_` prefix on Mach-O). Exports
  auto-initialise on first call; globals persist across
  calls; code runs on the host's stack, single-threaded, one
  Tok library per binary. ABI mirrors `extern fn`: scalar or
  slice (ptr+len) parameters, scalar/`void` return; aggregate
  by value, `!T`, slice return, `export fn main`, duplicate
  exports and export/extern name clashes are compile errors.
  Motivating case: embedding tok-js in Pluto. SPEC §9.
  Proven by running: C and Rust hosts on x86-64 Linux
  (auto-init, idempotent tok_init, persistent globals,
  f64/slice/narrow args, nested extern call), both compilers;
  RISC-V/Windows/macOS/arm64 library objects cross-assembled
  only, not executed. Language 289/0, self-host 83/0 fixpoint
  byte-identical, differential 271/0, platform 69/0.

- Vectorisation in both compilers (optimised, x86-64 SSE2
  2-lane): proven `0..len(x)` elementwise map/fill/copy
  ([]i64/[]f64, f64 scaled map with separate mul/add, no FMA)
  and i64 sum reduction, gated by runtime length/overlap/
  wraparound checks with scalar fallback (shifted-overlap
  sub() views and short sources keep scalar trap semantics).
  Proofs/design in bench/VECTORISATION.md. Not vectorised:
  f64 reductions/dot (reassociation not licensed), i64
  multiply maps (no SSE2 packed 64-bit multiply), RISC-V
  (no V assumed), arm64. Bench: new vec 0.088 s no-opt ->
  0.016 s (C -O2 0.008 s, 311 vs 442 tokens), loopsum
  0.075 s (C 0.044 s). Language 272/0, self-host 75/0
  fixpoint byte-identical, differential 271/0, platform 65/0.

- Float register allocation in both compilers (optimised only):
  first eight f64 locals/params in `xmm8`–`xmm15` (x86-64) /
  `fs0`–`fs7` (RISC-V), spilled around calls on SysV/macOS
  (caller-saved xmm), saved/restored on Win64/RISC-V
  (callee-saved); pure f64 arithmetic trees evaluated in a
  float temp pool, direct FP compound assignment, pooled float
  literals as memory operands. arm64-macos keeps f64 in GPRs.
  Bench (median of 5, sandbox): floatloop 0.655 s → 0.161 s
  (C -O2 0.165 s), new dot 0.134 s → 0.034 s (C 0.025 s), new
  mandel 0.327 s → 0.151 s (C 0.134 s) — float kernels at
  parity within noise, clang still wins dot/loopsum/strscan;
  no vectoriser (deferred with rationale in SPEC §10: aliasing/
  bounds/alignment proofs, remainder, CPU-feature dispatch and
  FP-reassociation rules are missing). Language 272/0,
  self-host 75/0 with byte-identical fixpoint, differential
  249/0, platform 65/0.

- Self-hosted compiler optimiser fix: `alloc` stores its element
  type in the call node's `na[]`, which the optimiser read as a
  function index and tried to inline over the alloc (trapped
  compiling tokdigest). All `na[]`-as-function-index sites now
  guard with `!is_builtin`; regression in run_selfhost (71/0,
  fixpoint intact). tok-tools `build.sh --selfhost` links
  `_start` tools (tokdiag) with ld, extern tools with clang.
- tokloop (ninth tok-tool: attempt ledger / loop breaker, STOP
  receipt + exit 3 at 3 same-signature failures) and tokweb
  (tenth: HTML -> clean markdown, 94% saved on synthetic article
  fixture), both from the r/AI_Agents token-cost thread and
  credited in tok-tools/tokloop.md + tokweb.md, added to all
  packaging lists (Linux packages, Windows zip, macOS tarballs,
  man page, release notes); Windows shim gains `time()`;
  tokproof gains `--budget-tokens`/`--max-seconds` guard (exit 4).
  MCP server now 13 tools, tool descriptions trimmed (definitions
  resent every call: ~2,124 tokens for 11 tools -> ~1,957 for 13).
  Workflow smoke lists still need tokjanitor+tokloop+tokweb added
  via browser re-upload before CI smokes them.

## 0.2.0 — 2026-12-15

Feature stage: platforms, language growth, optimiser parity,
seventh tool, IDE stage.

- Targets: x86-64 Windows (PE32+ `.exe`, Win32 I/O, no CRT) and
  x86-64 macOS (Mach-O, libSystem) in both compilers;
  arm64 macOS in `tokc.py` only. All three are cross-assembled
  and linked in the Linux sandbox and have **not yet run on real
  Windows/a real Mac**. RISC-V and x86-64 Linux remain the
  proven-by-running targets. Honest matrix in README/wiki/SPEC.
- Windows argv fix (found by the first real-Windows release
  run): the in-place command-line parser overwrote the token
  delimiter with its NUL terminator before testing it, so
  `argv` was truncated to one entry and every `.exe` saw no
  arguments. Fixed in both compilers; regression-tested by
  executing the emitted Windows runtime under Win32 stubs
  (`tests/run_platform.py`).
- Modules: leading `use "file.tok"`, one namespace, include-once,
  cycles are errors.
- Error values: `!T` (`Ok(T)`/`Err(i64)`), context-typed
  `ok(v)`/`err(code)`, `expr?` propagation, exhaustive
  `match Ok/Err`, `tryreadfile`/`trywritefile`.
- Floats: f64 literals/arithmetic/comparisons/printing, explicit
  conversions, IEEE div-zero (inf/NaN, never a trap), extern ABI
  per platform.
- Self-hosted optimiser: inlining, peephole and register
  allocation in `tokc.tok` (bench 0.383s -> 0.124s, parity with
  `tokc.py`). Benchmarks vs clang -O2 in `bench/`: Tok wins
  tokens on every program, clang still wins every race.
- tokdiag: seventh AI tool (log -> tiny structured JSON);
  MCP server now exposes 10 tools.
- Native IDE stage: undo/redo ring, selection, X clipboard,
  F12 go-to-definition (current file), tokpack-style packed AI
  context; selftest 128 PASS. XWayland clipboard bridging to
  real Wayland apps still needs on-box proof.
- AI providers/presets in both IDEs: Google Gemini (default
  `gemini-2.5-flash`) and DeepSeek (default `deepseek-flash`)
  join Anthropic/OpenAI-compatible/Ollama, plus five model
  presets (Claude Opus 5.5, GPT-6.2 Sol, Claude Fable 5.2,
  Gemini 4 Neon, DeepSeek V4.1 Flash) using standard API model
  IDs with the model field still editable. Web AI tests
  147/147, native selftest 128 PASS — mock-proven only; live
  key proof still owed.
- Versioning: `VERSION` file per repo, `--version` on tokc
  (both compilers), every tool and tok-ide; packaging reads
  `VERSION`; packages rebuilt at 0.2.0 with all of the above.
- Packaging drafts for Windows (winget) and macOS (Homebrew);
  placeholder URLs/checksums. Release workflow gains Windows
  x64 and macOS Intel/Apple Silicon builder jobs (smoke-run on
  GitHub runners) plus the openSUSE verify fix — workflow file
  lands via the browser route, then a rerun cuts the release.

## 0.1.0 — 2026-12-15

First packaged release. Easy-install packages for Debian/Ubuntu
(.deb), Fedora/RHEL and openSUSE/SUSE (.rpm), Arch Linux
(.pkg.tar.zst), plus source and x86-64 binary tarballs — see
`packaging/README.md`.

Language and compiler at this release:

- Tok compiles the same source to RISC-V (RV64IM) assembly and
  x86-64 assembly, source-annotated, optimised or `--no-opt`
  with identical defined behaviour.
- Integer/bool/slice/struct/enum types, exhaustive `match`,
  `extern fn` C interop, mutable globals, arena allocation with
  `arena_mark`/`arena_reset`.
- No undefined behaviour: defined wrapping overflow, bounds and
  div-zero traps, explicit conversions only, `!io` effects in
  signatures.
- Self-hosting: `tokc.tok` compiles itself; bootstrap fixpoint
  byte-identical between stages.
- Whole family in one package: tokpack/tokindex/tokdigest/
  tokpatch/tokproof/tokbrief, tok-mcp MCP server (9 tools),
  native tok-ide, web IDE static files.
- Docs: SPEC.md, Programming in Tok (humans), Tok for AI,
  examples, man page.
