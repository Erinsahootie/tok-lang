# AGENTS.md — Tok, for coding AIs

Tok is a small systems language designed for an AI author: twin
goals fewest tokens and fastest compiled code (evidence in
`bench/`; clang -O2 still wins, say so), one way to do each
thing, no undefined behaviour, effects
in signatures, predictable source-annotated assembly. Seven
targets (matrix below); RISC-V (bare-metal in risky,
Linux under the bundled emulator — QEMU/hardware owed) and
x86-64 Linux proven by running, Windows/macOS x86-64 proven
on GitHub runners (v0.2.0
release smoke), macOS arm64 cross-built not executed; wasm proven under Node + tok-wasm JIT/fallback in the sandbox (docs/WASM.md). Self-hosting
(both compilers emit every target, arm64 included).
GPL-3.0-or-later. Main selling features: **saving tokens**,
**tok-tools** (25 token-saving AI tools in Tok + 28-tool MCP),
**tok-ui** (token-lean UI in Tok: HTML+CSS / native scene / shared
draw list), and **promises** (math proofing for security, § below).
Keep all four front and centre in docs; never claim more than the
tests prove.

## Targets

| Target (`--target`) | Status / proven where | Build + run |
|---|---|---|
| `riscv64` (default) | **Proven** in the risky emulator (bare-metal ELF). Both compilers. | `python3 tokc.py examples/hello.tok --target riscv64 --exe -o hello` then `rv64-emu --system hello.elf` |
| `riscv64-linux` | Both compilers. Linux lp64d ELF: own `_start` + raw syscalls (static, no libc) without `extern fn`; C `main` + lp64d C ABI with `extern fn` (link static musl). **Proven by running under the bundled RV64 Linux user-mode emulator** (`tests/run_riscv_linux.py`, prefers `qemu-riscv64` when present) incl. tokc.tok itself and the tok-ui runtime; **not yet run under QEMU or on RISC-V hardware / in the rustos guest** — that proof is owed. | `python3 tokc.py examples/hello.tok --target riscv64-linux --exe -o hello` then `qemu-riscv64 hello.elf` |
| `x86_64` (alias `x86_64-linux`) | **Proven** natively on Linux, incl. the reference machine (static ELF, no libc unless `extern fn`). Both compilers. | `python3 tokc.py examples/hello.tok --target x86_64 --exe -o hello` then `./hello.elf` |
| `x86_64-windows` | Both compilers; **proven on GitHub's Windows runner** (v0.2.0 release smoke ran tokc + tools natively). Cross-build from Linux: clang + lld-link. PE32+ `.exe`, Win32 I/O, no CRT. | `python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello` → `hello.exe`, run on Windows |
| `x86_64-macos` | Both compilers; **proven on GitHub's Intel macOS runner** (v0.2.0 release smoke: native build + run). Cross-build: clang + ld64.lld + generated `libSystem.tbd` stub. Mach-O, libSystem. | `python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello` then `./hello` on a Mac |
| `arm64-macos` | **both compilers** (`tokc.py` and self-hosted `tokc.tok`); v0.2.0 arm64 tarball **cross-built on an Intel CI runner**, verified (file/lipo, ad-hoc signature, version) but **not executed** — no Apple Silicon proof yet. No variadic `extern fn` on this target. | `python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello` then `./hello` on Apple Silicon |
| `wasm` | Both compilers, **byte-identical modules**. WebAssembly binary (`.wasm`) with a small `env` host-import contract (print/exit/files/argv; WASI form is `wasm-wasi` below) — see `docs/WASM.md`. No optimiser/dead-code elimination on this target; `--arena-mib` capped at 1024. **Proven in the sandbox** under Node and the tok-wasm JIT + interpreter fallback (`tests/run_wasm.py` 167/0: native vs Node vs tok-JIT vs fallback identical observables, py/tok byte parity, bench sieve + tokc.wasm self-compile under tok-JIT; `tokc.tok` compiled to wasm recompiles itself byte-identically under Node and tok-JIT). | `python3 tokc.py examples/hello.tok --target wasm -o hello.wasm` then `node tests/wasm_host.js hello.wasm` |
| `wasm-wasi` | Both compilers, **byte-identical modules**. Same module as `wasm`, but the `env` runtime contract is implemented in-module over `wasi_snapshot_preview1` imports, so any WASI host runs it (`_start` entry; files under the first preopen; float literals parsed in-module, not correctly rounded) — see `docs/WASM.md`. Proven in the sandbox under Node `node:wasi` (`tests/run_wasi.py`: native vs WASI identical observables, py/tok byte parity, CHIP-8 emulator example). | `python3 tokc.py examples/hello.tok --target wasm-wasi -o hello.wasm` then `node tests/wasm_wasi_host.js hello.wasm` |

`--exe` builds an executable (`--elf` alias); assembly-only needs
no clang. Windows `.s` needs clang + lld-link (MSVC `ml64` does
not accept GAS Intel syntax); unsigned `.exe` may trigger
SmartScreen. On a real Mac, Xcode `clang hello.s -o hello` works;
ad-hoc-signed arm64 runs locally, distribution needs Developer ID
signing + notarisation or right-click-open /
`xattr -dr com.apple.quarantine`. Windows/macOS x86-64 run
(proven on GitHub runners, unsigned/not notarised); never claim
arm64 macOS has executed — cross-built/verified only. Both
compilers emit `arm64-macos`; variadic `extern fn` is
unsupported there.

## Promises (math proofing for security)

`promise`/`ensures`/`decreases` clauses on a fn signature plus
struct/loop `invariant` clauses, proved before the code runs, compile-time
only, zero runtime cost (`docs/PROOF.md`, SPEC §6.4).
**Phases 1-4 landed (phase 4 is the finishing phase) — EMIT
allowed**: both `tokc.py` and `tokc.tok` parse them
(`promise`/`ensures`/`decreases`/`invariant` reserved;
clauses after the effect, before the body, each at most once;
one struct invariant after the fields; loop invariant before
the loop body; `extern fn` clauses rejected). Clauses and
invariants are **always shape-validated**: pure non-`!io` fn,
params/return `i64`/`[]i64`/struct-of-`i64`/`[]i64`-fields,
`ensures` required if `promise`/`decreases` present,
invariant typechecked in scope (`seen`/`count` ghosts only in
a for-slice invariant). Clause atoms include `p.field`,
`ret.field`, `sum(xs)`/`len(xs)`/`each(xs)` (top-level conjunct
comparison; `sum`/`each` promise-only in ordinary code unless
shadowed by a user fn). Compile with `--prove` to prove before
codegen: struct invariant assumed on entry, proved on exit
(even without clauses); loop invariants by
initiation/preservation/exit (for-cond/recursion = partial
correctness without `decreases`; loop without invariant,
bound/slice mutation rejected); linear Fourier–Motzkin plus
product/division atoms, overflow obligations on every
intermediate, counterexample for i64 fns. Without `--prove`
no proof runs. Assembly identical modulo source comments.
Phase 3 landed: proved-fn calls (whole RHS of
decl/assign/`ret`; callee `promise` checked at call site,
`ensures` assumed), element mutation/reads `xs[i]` (bounds
proved, `sum` updated, `each` kept/weakened by delta),
division/modulo in body (nonzero + no `i64lo / -1` proved),
`!T` (`ok(ret)`/`err(ret)` in clauses;
`ok(v)`/`err(c)`/`?`/`match` in body). Phase 4 landed:
`decreases <expr>` termination (recursive/mutual calls
strictly decrease a nonnegative measure; total correctness
with it, partial without), `invariant F decreases E` on
for-cond loops, `break`/`continue`/`ret` in proved loops,
nested i64 proved-fn calls in expressions (non-mutating,
single-arm ensures only), nonlinear `x * y` when each
factor's sign/bounds are provable (truly unbounded rejected
honestly), division/modulo and element reads inside clauses
(guard first: `b != 0 && a / b >= 0`). Do not emit in a
proved fn: call to unproved fn, call inside a clause,
struct/`!T`/slice-returning or mutating or disjunctive call
nested in an expression (bind it first), unbounded `x * y`,
`!io`/f64 promises.

## Before writing Tok

Read `book/Tok-for-AI.md` (or call the `tok_reference` MCP tool
from tok-tools). Generate only the implemented subset. DO NOT
EMIT: `ptr T`,
`++`,
ternary, format strings, implicit conversions. Workarounds are in
the book §13 (arena buffers for strings). Bitwise/shift
(`& | ^ ~ << >>` plus `&= |= ^= <<= >>=`) are i64-only,
Rust-like precedence (shift > `&` > `^` > `|`, all above
comparison; shift below `+ -`), `>>` arithmetic, shift count
masked `& 63` — convert narrow/float operands with `i64(x)`.

Core facts: types `i64 i32 u8 bool f64 []T !T` (slice = ptr+len;
nested slices `[][]T` any depth — string tables, ragged
matrices, `alloc([]u8, n)` fresh rows empty; inner slice is a
16-byte element copied by value, storage shared; outer-slice
equality/ordering rejected, `[]!T` rejected; empty literal
`[]` context-typed (`f([])`, `ret []`, `xs = []`, field/
payload/element/match-arm/`==` operand; no context = error,
write `alloc(T, 0)`); trailing commas in every comma list;
`!T` = Ok(T)/Err(i64), `ok(v)`/`err(code)` context-typed,
`expr?` propagates, exhaustive `match Ok/Err`;
`tryreadfile`/`trywritefile` return `!T`, empty file = failure;
no `[]!T`) plus
modules (leading `use "file.tok"` only, one namespace,
include-once, cycles error, paths relative to importing file),
floats (literals `1.5`/`1e10`, integer literals adapt in f64
context, explicit `f64(x)`/`i64(x)` conversions, IEEE div-zero,
print fixed-6-trimmed/scientific, RISC-V `-march=rv64imfd`),
structs/enums with exhaustive `match` (C layout, value copies,
≤16B in 2 registers, larger hidden pointer/sret, `addr(p)` for C);
`:=` declares; one loop (`for i in 0..n`, `for x in xs`,
`for cond`); `ret`; overflow wraps (defined); bounds and
divide-by-zero trap; `!io` effect must propagate to callers;
`alloc(T, n)` arena allocation (64 MiB default,
`--arena-mib N` 1..4096 both compilers/all targets), `arena_mark()`/`arena_reset(mark)`
to reclaim scratch in loops/long-running programs; `print(x)` no
format string; globals are top-level `name := expr`;
`extern fn` for C interop (scalar/void return, slices cross as
ptr+len, pointers are `i64` via `addr()`, no aggregate by value).
Closures/fn values: `cb: fn(i64) -> i64`, `on_click: fn(i64) !io`,
fat pointer (code, env) 16B/2 regs like slices, inline
`fn(x:i64) -> i64 { ret x + k }` captures by value into an arena
env (read-only captures; shared mutable via captured slice/global;
non-capturing env=0, zero alloc), top-level fn by name via wrapper
thunk, context-typed shorthand `fn(x) { ... }` where a fn type is
expected, effects strictly invariant (no widening either way),
no fn equality, no self-recursive closure in v1, fn values banned
in extern/export signatures (i64 handle + dispatch fn instead);
see SPEC §6.3, examples/closures.tok.
Math builtins (pure, f64 only, names shadowable by a user
fn/extern): stage-1 `sqrt fabs floor ceil round trunc fmin fmax`
hardware everywhere (round half-to-even, fmin/fmax NaN-propagating,
-0 below +0); stage-2 `sin cos tan asin acos atan atan2 exp log
log2 log10 pow hypot` auto-declared libm externs, libc targets
only (bare riscv64/wasm compile error naming the target).
`export fn` + `--lib` is the reverse: library assembly with no
entry/`main`, `tok_init` + C-ABI wrappers for a C/Rust host
(auto-init once, globals persist, host stack, single-threaded;
SPEC §9).

## Build / test

```sh
python3 tokc.py examples/fib.tok --target x86_64 --exe -o /tmp/fib.elf && /tmp/fib.elf
python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello  # -> hello.exe (proven on GitHub Windows runner)
python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello     # both compilers, cross-built, not executed
python3 tokc.py examples/fib.tok            # RISC-V assembly
python3 tests/run_tests.py                  # main suite
python3 tests/run_selfhost.py               # bootstrap fixpoint + self-hosted runs
```

Assembly-only needs no clang; `--exe` (alias `--elf`) needs
clang+ld (x86-64 Linux), clang+ld.lld (RISC-V), clang+lld-link
(Windows), or clang+ld64.lld (macOS).

## Changing the language

The compiler exists twice: `tokc.py` and `tokc.tok` (Tok in Tok).
Any language/compiler change MUST land in both, keep the
bootstrap fixpoint byte-identical (stage1 assembly == stage2),
update SPEC.md + both books, and keep both test suites green.
No exceptions: both compilers emit `arm64-macos` too
(cross-built/verified only, never executed yet).
See CONTRIBUTING.md. Design rules: one way to do each thing, no
undefined behaviour ever, effects visible, token economy, humans
must still be able to read it.

## Sibling repos

- `../tok-tools` — 25 tools (tokpack/tokindex/tokdigest/
  tokpatch/tokproof/tokbrief/tokdiag/tokjanitor/tokloop/tokweb/
  tokfmt/toklint/tokdeps/tokbench/tokdoc/toksemdiff/tokjson/
  tokpin/tokdedup/tokread/tokskel/tokslice/tokgrep/tokcount/
  tokstate) + MCP server (28 tools)
  (`mcp/tok_mcp_server.py`): prefer tokpack over reading whole
  repos, tokindex before changing a symbol, tokdigest over raw
  logs. If you have MCP, connect it; config in tok-tools/mcp/README.md.
- `../tok-web-ide`, `../tok-native-ide` — IDEs (native one is
  written in Tok over Xlib).
