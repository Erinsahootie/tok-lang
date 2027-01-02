# Tok

A small programming language designed for an AI to write: fewest
tokens, one way to do each thing, no undefined behaviour, effects
in the signature, and assembly you can predict and verify. It
compiles the same source to assembly for seven targets: RISC-V
bare-metal (runs in
[risky](https://github.com/infektedpc/risky-riscv-emulator)),
RISC-V Linux, x86-64 Linux (runs natively), x86-64 Windows and
x86-64 macOS (both proven on GitHub's Windows/Intel-macOS
runners in the v0.2.0 release), arm64 macOS (cross-built, not
yet executed on Apple Silicon), and WebAssembly — see the
target matrix below. Full design in
[SPEC.md](SPEC.md).

## Why Tok — the main selling features

Tok's main selling features, in order:

1. **Saving tokens.** Tok is designed for an AI author: fewest
   tokens, one way to do each thing, nothing implicit, no undefined
   behaviour, effects in the signature, predictable
   source-annotated assembly. Every token saved is money, context,
   and one less chance to make a mistake — and the same program is
   cheaper to read back, review, and maintain.
2. **[tok-tools](https://github.com/Erinsahootie/tok-tools) — token
   saving for the whole workflow, not just the code.** 25 tools
   written in Tok itself (context packing, indexing, log digesting,
   anchored patching, proof receipts, skeletons/slices, re-read
   guards, token counting, dedup, and more) plus a 28-tool MCP
   server, so an AI working on *any* codebase spends its context on
   the work, not on re-reading files and logs.
3. **tok-ui — interfaces in the same token-lean language.** A small,
   fast, opinionated UI framework written in Tok: one source
   compiles to HTML+CSS for the browser, a native scene, and a
   paint-only draw list that browser canvas, Pluto, the rustos
   framebuffer, and RustV bare metal all paint the same way.
   42 primitives, Bright & Cool identity, Tok Mono + Sightline
   house fonts.
4. **Promises — math proofing for security (new).** Code states a
   security/correctness promise and a computer checks a
   mathematical proof *before the code runs* (Rattle-style,
   the maintainer 2026-12-29):

   ```
   fn transfer(bal:i64, amt:i64) -> i64
     promise amt >= 0 && amt <= bal
     ensures ret == bal - amt && ret >= 0
   {
     ret bal - amt
   }
   ```

   `promise` is what the caller must guarantee; `ensures` is what
   the function guarantees back (`ret` is the result); a struct
   `invariant` (e.g. `invariant supply == a + b && a >= 0` on a
   ledger) and loop `invariant`s state what always holds. The
   checker proves it for *every* input satisfying the promise —
   not tested, not sampled, proved, or it does not ship —
   including that nothing overflows i64 on the way. Checking is
   compile-time only: **zero runtime cost** — emitted assembly
   is identical modulo source comments. **Phases 1-3 have landed
   in both compilers**: `tokc.py` and `tokc.tok` parse
   `promise`/`ensures`/`invariant` (reserved keywords; `extern
   fn` clauses rejected), always shape-validate them (pure
   non-`!io`; `i64`/`[]i64`/struct/`!T` params and return;
   `ensures`
   required with `promise`; linear subset; `sum(xs)`/`each(xs)`
   promise-only), and prove them before codegen under `--prove`
   (struct invariant assumed on entry, proved on exit even
   without clauses; loop invariants by initiation/preservation/
   exit, for-cond/recursion partial correctness without a
   `decreases` measure; without `--prove` no proof runs; a
   false promise fails with a counterexample for i64 fns).
   Try `python3 tokc.py proof/examples/ledger.tok --prove` —
   supply conservation, no negative balances, all proved.
   Phase 3 landed proved-fn calls, element mutation,
   division/modulo, and `!T` error returns; phase 4 (the
   finishing phase) landed termination (`decreases`),
   `break`/`continue`/`ret` in proved loops, nested proved-fn
   calls in expressions, nonlinear multiplication with
   provable sign/bounds, and division/element reads inside
   clauses, all proved the same way. Design, phases, and what a proof does not prove:
   [`docs/PROOF.md`](docs/PROOF.md).

**Learn Tok:** [Programming in Tok](book/Programming-in-Tok.md)
is a thorough, friendly book for humans, with exercises and
solutions. [Tok for AI](book/Tok-for-AI.md) is a dense reference
optimised for an AI reader generating Tok code. Shorter wiki
pages live in [`wiki/`](wiki/Home.md) (also published on the
GitHub wiki).

## Where Tok sits now

Family version **0.8.0** (semantic versioning bumped by
stage: patch = small bugfixes, minor = bigger features,
major = breaking). Since the v0.2.0 packaged release, `main`
has gained the `riscv64-linux` and `wasm` targets, math
builtins, and compiler fixes found by other AIs writing Tok
corpora (bare-`ret` void-main exit code, bounds-check-
elimination invalidation, RISC-V ≤8-byte struct-by-value) —
see `CHANGELOG.md` 0.3.0. Release assets are built by the
release workflow from the v0.3.0 tag.

- **Language:** structs, enums and exhaustive `match`, modules
  (`use "file.tok"`), error values (`!T`, `ok`/`err`, `?`), `f64`
  floats, `extern fn`/`export fn` C interop (`--lib` embeds Tok in a
  C/Rust host), arena allocation (no GC), and an
  optimiser (inlining, peephole, register allocation) in both
  compilers. `tokc.tok` is self-hosting with a byte-identical
  bootstrap fixpoint.
- **Targets, honestly:** x86-64 Linux and RISC-V bare-metal are
  **proven by running**, and Windows x86-64 + macOS x86-64 are
  **proven on GitHub's Windows/Intel-macOS runners** (v0.2.0
  release smoke, both compilers). macOS arm64 is emitted by both compilers;
  its v0.2.0 tarball was cross-built on an Intel runner and
  verified (file/lipo, ad-hoc signature, version) but **not
  executed** — no Apple Silicon proof yet. `wasm` is proven in the sandbox under Node and the tok-wasm JIT/interpreter (both compilers byte-identical; `docs/WASM.md`). Binaries are unsigned
  (Windows) / ad-hoc signed, not notarised (macOS).
- **AI tools:** [tok-tools](https://github.com/Erinsahootie/tok-tools)
  is now **25 tools written in Tok** (v0.4.0) — context packing,
  indexing, digesting, patching, proofs, re-read guards,
  skeletons/slices, grep, token counting, handoff state, JSON
  columnarising, cache-prefix pinning, dedup, and more — plus a
  **28-tool MCP server** so other AIs can call them, with short
  "use when X, not Y" descriptions. Registry listings (official
  MCP registry, Smithery, Glama) are drafted, not yet submitted.
- **IDEs:** a web IDE and a native IDE written in Tok itself.
  Both have an AI panel with five providers (Anthropic, OpenAI,
  Google Gemini, DeepSeek, local Ollama) and five model presets
  (Claude Opus 5.5, GPT-6.2 Sol, Claude Fable 5.2, Gemini 4
  Neon, DeepSeek V4.1 Flash; standard API IDs, editable). The AI
  panels are **mock-proven only** — live proof with real keys is
  still owed.
- **Packages:** one unified `tok` package — `.deb` (amd64/
  arm64), `.rpm` (x86_64/aarch64), Arch, Linux tarball, Windows
  zip, macOS x86_64/arm64 tarballs, `SHA256SUMS`.
  **v0.3.0** — Linux `.deb`/`.rpm`/Arch/tarball, Windows zip,
  macOS tarballs (all 25 tools; Windows zip 23) + 28-tool MCP.
- **Tests:** RISC-V Linux suite 180/0 and wasm suite 127/0
  (both compilers, opt/`--no-opt`); tok-tools integration
  196/196, MCP 77/77. Main language suite needs the risky
  emulator present for its bare-RISC-V cases.
- **Next:** wider vectorisation stages (AVX2 4-lane behind
  runtime cpuid/xgetbv dispatch landed, SSE2 2-lane fallback,
  `--no-avx2` forces SSE2; Tok writes in fewer tokens than C in
  our benchmarks and the
  float kernels are now at parity with clang `-O2` within
  noise, but clang still wins the integer/scan races —
  fastest is the goal, not a claim),
  a Windows port of `tokproof`, arm64 codegen in `tokc.tok`,
  MCP registry listings, and the GitHub wiki's first page.

## Install (packages)

One `tok` package (v0.3.0) installs the whole family:
`tokc` compiler, all 25 tools, the
`tok-mcp` MCP server, the
native `tok-ide`, and the web IDE as static files
(`/usr/share/tok/web-ide/index.html`), plus examples, spec and
books. Grab the file for your distro from the
[v0.3.0 Release](https://github.com/Erinsahootie/tok-lang/releases/tag/v0.3.0),
verify it against `SHA256SUMS`, then:

```sh
sudo apt install ./tok_0.3.0-1_amd64.deb          # Debian/Ubuntu
sudo dnf install ./tok-0.3.0-1.x86_64.rpm         # Fedora/RHEL
sudo zypper install --allow-unsigned-rpm ./tok-0.3.0-1.x86_64.rpm  # openSUSE/SUSE
sudo pacman -U ./tok-0.3.0-1-x86_64.pkg.tar.zst   # Arch
# any x86-64 Linux:
tar xzf tok-0.3.0-x86_64-linux.tar.gz && cd tok-0.3.0-x86_64-linux && sudo ./install.sh
```

Windows x86-64 (zip, unsigned - SmartScreen may warn; "More info"
-> "Run anyway" if you trust it, and check `SHA256SUMS`):

```powershell
Expand-Archive tok-0.3.0-windows-x86_64.zip
cd tok-0.3.0-windows-x86_64
.\tokc.exe --version
.\tokpack.exe examples --budget 2000 --query hello
```

The zip has native `tokc.exe` + 23 of the 25 tools as `.exe`s,
`tokc.py`, web IDE, examples and books. Not in it: `tokproof`
and `tokbench` (POSIX process model; Windows port pending)
and `tok-ide` (X11). Assembling Tok output needs
clang + lld-link (MSVC `ml64` rejects Tok's assembly syntax).

macOS (tarball per arch, ad-hoc signed, NOT notarised -
Gatekeeper quarantines downloads: right-click -> Open once, or
`xattr -dr com.apple.quarantine tok-0.3.0-macos-<arch>`):

```sh
tar xzf tok-0.3.0-macos-arm64.tar.gz   # or -x86_64 for Intel
cd tok-0.3.0-macos-arm64
./bin/tokc --version
./bin/tokc examples/hello.tok --target arm64-macos -o hello.s
clang hello.s -o hello && ./hello
```

All 25 tools are in the macOS tarballs; `tok-ide` (X11) is
not. The arm64 `tokc` binary cannot itself emit arm64 yet
(`tokc.tok` codegen is x86-64/RISC-V; use `tokc.py` for
`--target arm64-macos`).

Then `tokc /usr/share/doc/tok/examples/hello.tok --target x86_64 --exe -o hello && ./hello.elf`.
Current version: **0.8.0** (see `VERSION` and `CHANGELOG.md`).
Tok uses semantic versioning bumped by stage/round: patch for
small bugfixes, minor for bigger features, major for breaking;
the whole family shares one version. `tokc --version` (and
`--version` on every tool and `tok-ide`) reports it. The 0.3.0
packages include the Windows/macOS targets and the
modules/error-values/floats/optimiser work — Windows and macOS
x86-64 proven on GitHub runners, macOS arm64 cross-built and
verified but not executed (see matrix).
Uninstall with `apt remove tok` / `dnf remove tok` /
`zypper remove tok` / `pacman -R tok`. Packaging sources and
build script: [`packaging/`](packaging/README.md).

## Requirements

- Python 3 (runs `tokc.py`; no other dependencies)
- `clang` + `ld` for x86-64 Linux executables
- `clang` + `ld.lld` for RISC-V executables, plus the
  [risky](https://github.com/infektedpc/risky-riscv-emulator)
  emulator to run them
- `clang` + `lld-link` to cross-build Windows `.exe`s from Linux;
  `clang` + `ld64.lld` to cross-build macOS Mach-O binaries
  (on a real Mac, Xcode clang assembles the `.s` directly)
- Assembly-only mode needs neither clang nor a linker

## Targets

| Target (`--target`) | Status / proven where | Build + run |
|---|---|---|
| `riscv64` (default) | **Proven** — RISC-V bare-metal ELF, runs in the risky emulator. Both compilers. | `python3 tokc.py examples/hello.tok --target riscv64 --exe -o hello` then `rv64-emu --system hello.elf` |
| `riscv64-linux` | Both compilers. Linux lp64d ELF: own `_start` + raw syscalls (static, no libc) without `extern fn`; C `main` + lp64d C ABI with `extern fn` (link static musl). **Proven by running under the bundled RV64 Linux user-mode emulator** (`tests/run_riscv_linux.py`, prefers `qemu-riscv64` when present) incl. tokc.tok itself and the tok-ui runtime; **not yet run under QEMU or on RISC-V hardware / in the rustos guest** — that proof is owed. | `python3 tokc.py examples/hello.tok --target riscv64-linux --exe -o hello` then `qemu-riscv64 hello.elf` |
| `x86_64` (alias `x86_64-linux`) | **Proven** — x86-64 Linux ELF, static/no-libc unless `extern fn`; runs natively, incl. on the reference machine. Both compilers. | `python3 tokc.py examples/hello.tok --target x86_64 --exe -o hello` then `./hello.elf` |
| `x86_64-windows` | Implemented in **both** compilers; **proven on GitHub's Windows runner** (v0.2.0 release smoke ran tokc + tools natively). Cross-build from Linux: clang + lld-link. PE32+ `.exe`, Win32 console/file I/O, no CRT, custom entry. | From Linux: `python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello` → `hello.exe`; run `hello.exe` on Windows |
| `x86_64-macos` | Implemented in **both** compilers; **proven on GitHub's Intel macOS runner** (v0.2.0 release smoke: native build + run). Cross-build: clang + ld64.lld + generated `libSystem.tbd` stub. Mach-O, libSystem, `_main` entry. | `python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello` then `./hello` on a Mac |
| `arm64-macos` | **both compilers** (`tokc.py` and self-hosted `tokc.tok`). The v0.2.0 arm64 tarball was **cross-built on an Intel CI runner** and verified (arm64 Mach-O via file/lipo, ad-hoc signature, version strings) but **not executed** — no Apple Silicon proof yet. Mach-O (Apple Silicon), libSystem. Variadic `extern fn` (e.g. `printf` with extra args) is not supported on this target; non-variadic externs are fine. | `python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello` then `./hello` on Apple Silicon |
| `wasm` | Both compilers, **byte-identical modules**. WebAssembly binary (`.wasm`) with a small `env` host-import contract (print/exit/files/argv; WASI form is `wasm-wasi` below) — see `docs/WASM.md`. No optimiser/dead-code elimination on this target; `--arena-mib` capped at 1024. **Proven in the sandbox** under Node and the tok-wasm JIT + interpreter fallback (`tests/run_wasm.py` 154/0: native vs Node vs tok-JIT vs fallback identical observables, py/tok byte parity; `tokc.tok` compiled to wasm recompiles itself byte-identically under Node). Known tok-JIT issue: `memory.grow` to ~1 MiB+ traps there (Node fine) — sieve/tokc.wasm under tok-JIT are blocked on that, direction-1 follow-up. | `python3 tokc.py examples/hello.tok --target wasm -o hello.wasm` then `node tests/wasm_host.js hello.wasm` |
| `wasm-wasi` | Both compilers, **byte-identical modules**. Same module as `wasm`, but the `env` runtime contract is implemented in-module over `wasi_snapshot_preview1` imports, so any WASI host runs it (`_start` entry; files under the first preopen; float literals parsed in-module, not correctly rounded) — see `docs/WASM.md`. Proven in the sandbox under Node `node:wasi` (`tests/run_wasi.py`: native vs WASI identical observables, py/tok byte parity, CHIP-8 emulator example). | `python3 tokc.py examples/hello.tok --target wasm-wasi -o hello.wasm` then `node tests/wasm_wasi_host.js hello.wasm` |

`--exe` builds an executable as well as assembly; `--elf` is kept as
an alias for it. Without either flag, only assembly (`.s`) is
written. Honest status: `riscv64`, `riscv64-linux`
(bundled emulator; QEMU/hardware proof owed), `x86_64` (Linux),
`x86_64-windows` and `x86_64-macos` are proven by running (the
last two on GitHub's Windows/Intel-macOS runners, v0.2.0 release
smoke — not on the maintainers' own hardware, and unsigned/not
notarised). `arm64-macos` is emitted by both compilers, cross-built and
verified but not executed.

Cross-compiling notes: on a real Mac with Xcode clang, the emitted
`.s` also assembles directly with `clang hello.s -o hello`. On
Windows the `.s` needs clang + lld-link — MSVC's `ml64` does **not**
accept GAS Intel syntax. An unsigned Windows `.exe` may trigger
SmartScreen. On macOS, an ad-hoc-signed arm64 binary runs locally,
but distributing to other Macs needs Developer ID signing +
notarisation, or users must right-click-open / run
`xattr -dr com.apple.quarantine` on it.

## Compile and run

RISC-V, in risky:

```sh
python3 tokc.py examples/fib.tok --exe -o build/fib-rv.elf
rv64-emu --system build/fib-rv.elf   # risky's CLI emulator; adjust path
# 0 1 1 2 3 5 8 13 21 34 55
# sum=42
```

x86-64, natively:

```sh
python3 tokc.py examples/fib.tok --target x86_64 --exe -o build/fib-x86.elf
./build/fib-x86.elf
```

Assembly only (source lines as comments — read what you got):

```sh
python3 tokc.py examples/fib.tok                 # RISC-V .s
python3 tokc.py examples/fib.tok --target x86_64 # x86-64 .s (GAS Intel syntax)
python3 tokc.py examples/fib.tok --no-opt        # naive mapping, for comparison
```

The compiler needs `clang` + `ld.lld` for RISC-V ELF output,
`clang` + `ld` for x86-64 Linux, `clang` + `lld-link` for Windows
and `clang` + `ld64.lld` for macOS cross-builds; assembly-only
mode needs neither. Windows/macOS examples:
`python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello`
(→ `hello.exe`), `--target x86_64-macos --exe -o hello`, and
`--target arm64-macos --exe -o hello`.

## Contributing and licence

See [CONTRIBUTING.md](CONTRIBUTING.md) — note the compiler
exists twice (`tokc.py` and self-hosted `tokc.tok`), and a
language change must land in both with the bootstrap fixpoint
intact — no exceptions: both compilers emit every target,
including `arm64-macos`. Tok is released under the [GPL-3.0-or-later licence](LICENSE) — keeping stuff open over maximum adoption (2026-12-23).

## The language in one screen

```tok
fn sum(xs:[]i64) -> i64 {
  s := 0
  for x in xs { s += x }
  ret s
}
fn main() !io {
  print(sum([10, 20, 12]))
  print("\n")
}
```

- Types: `i64 i32 u8 bool []T` (slice = pointer + length, always),
  plus structs/enums with exhaustive `match` (C layout, value
  copies — `examples/structs.tok`) and fn values
  (`cb: fn(i64) -> i64`, `on_click: fn(i64) !io`): closures are
  fat pointers (code + env) like slices, capture by value into
  an arena env, captures read-only, effects strictly invariant
  (`examples/closures.tok`, SPEC §6.3).
  No implicit conversions — write `u8(x)`. The empty literal
  `[]` is context-typed (`f([])`, `ret []`, `xs = []`,
  `xs == []` — `examples/empty-slices.tok`); with no slice
  context write `alloc(T, 0)`. Trailing commas are allowed in
  every comma-separated list.
- One loop: `for i in 0..n`, `for x in xs`, `for cond`. No `++`.
- Overflow wraps (defined); bounds and divide-by-zero trap with a
  message and exit 1.
- `!io` in a signature means it does I/O; callers must declare it.
- `alloc(T, n)` allocates a slice from the arena. No GC, no
  per-object free; `arena_mark()` / `arena_reset(mark)` reclaim
  scratch space in long-running programs (SPEC §7).
- `print(x)` prints integers, bools, strings, and `f64`; no format
  string.
- Math builtins (pure, `f64 -> f64`): `sqrt fabs floor ceil round
  trunc fmin fmax` are hardware instructions on every target
  (`round` is half-to-even; `fmin`/`fmax` propagate NaN and order
  `-0.0` below `+0.0`); `sin cos tan asin acos atan atan2 exp log
  log2 log10 pow hypot` call libm with no `extern fn` declaration
  needed (libc targets only — bare-metal RISC-V/wasm are a compile
  error naming the target). A user function with a math name
  shadows the builtin. See SPEC §8.

Examples in `examples/`: `hello`, `fib` (recursion + slices),
`fizzbuzz`, `primes`, `strings` (arena + mutation), `structs`
(structs/enums/match), `closures` (handlers + callbacks),
`nested-slices` (string tables), `empty-slices` (context-typed
`[]`), `bench`
(the optimisation benchmark). All run identically on the two
proven targets (RISC-V in risky, x86-64 Linux); Windows/macOS
x86-64 smoke-ran in the v0.2.0 release CI, and arm64 macOS is
cross-built only, so no identical-output claim is made for it.

Globals are top-level `name := expr`, initialised in order before
`main`. Host builtins (all `!io`): `readfile`, `writefile`,
`nargs`, `arg`, `exit`, plus `eprint` and `sub(xs, lo, hi)`.
On bare-metal RISC-V the file/argv builtins return defined
failure (empty slice / `false` / 0).

## Optimiser

On by default, `--no-opt` for the naive mapping. Constant folding,
dead-code/function elimination, small-function inlining, strength
reduction (×8 → shift), provable bounds-check elimination, scalar
locals and loop variables in callee-saved registers, float
register allocation (first eight `f64` locals/params in
`xmm8`–`xmm15` / `fs0`–`fs7`, pure float arithmetic trees in
float temp registers, pooled float literals), tail calls,
peephole cleanup, and vectorisation of proven `0..len(x)`
map/fill/copy + i64 sum idioms on x86-64 — AVX2 4-lane behind
runtime cpuid/xgetbv dispatch for trips of 16+, SSE2 2-lane
otherwise (`--no-avx2` forces SSE2; runtime length/overlap
guards, scalar fallback; f64 reductions never reassociated, no
FMA — SPEC §10, bench/VECTORISATION.md). Optimised assembly stays source-annotated and
comments say what was removed and why.

`examples/bench.tok`, same source and output: x86-64 native
0.583 s → 0.131 s (4.5×); risky instructions retired
77 915 155 → 20 528 815 (3.8× fewer, 2 000-round variant).

## Self-hosting

`tokc.tok` is the Tok compiler written in Tok: lexer, parser,
checker, optimiser (folding, dead functions/branches, strength
reduction, provable bounds-check removal, register allocation
incl. float registers, inlining, peephole, tail calls), and
codegen for every
target, including `arm64-macos`. It emits assembly
only; assemble/link with clang+ld as
above. Bootstrap proof, exact commands:

```sh
python3 tokc.py tokc.tok --target x86_64 --exe -o A.elf  # stage 0
./A.elf tokc.tok --target x86_64 -o B.s                  # stage 1
clang -c B.s -o B.o && ld -o B.elf B.o
./B.elf tokc.tok --target x86_64 -o C.s                  # stage 2
sha256sum B.s C.s   # identical: the fixpoint
```

Measured: A compiles `tokc.tok` in ~0.06 s, B in ~0.06 s.
`tokc.tok` is about 6 500 lines; `tokc.py` about 4 700 — the Tok
version is more lines (one statement per line, runtime emitted
line by line), while also carrying the backends and the checker. The RISC-V
build of the compiler runs in risky but has no filesystem there,
so it prints usage and exits 2; self-hosting runs natively.

## Tests

```sh
python3 tests/run_tests.py      # main suite (needs risky rv64-emu)
python3 tests/run_selfhost.py   # bootstrap fixpoint
python3 tests/run_riscv_linux.py # 180 passed, 0 failed
python3 tests/run_wasm.py       # 127 passed, 0 failed
python3 tests/run_differential.py
python3 tests/run_platform.py
python3 bench/run_bench.py      # Tok vs C clang -O2, tokens + seconds
```

Every run-case executes on both proven targets (RISC-V in risky
and x86-64 Linux), optimised and not;
error cases check that type errors, implicit conversions, missing
`!io`, and friends are rejected with the right message; trap cases
check bounds/div-zero behaviour at runtime.

## Benchmarks: fewest tokens, fastest code — the evidence

Twin goals: fewest tokens to write, fastest compiled code.
`bench/run_bench.py` runs the same eight programs in Tok
(optimised) and C (`clang -O2`), median of 5, outputs checked
equal; Rust timings are not claimed (no `rustc` in the sandbox
where these were measured). Measured 2026-12-15 in the sandbox:

| program | Tok tokens | C tokens | Tok s | Tok --no-opt s | C -O2 s |
|---|---:|---:|---:|---:|---:|
| fib | 82 | 102 | 0.020 | 0.023 | 0.011 |
| loopsum | 120 | 187 | 0.075 | 0.576 | 0.044 |
| sieve | 171 | 220 | 0.023 | 0.033 | 0.011 |
| floatloop | 65 | 102 | 0.161 | 0.676 | 0.165 |
| dot | 174 | 257 | 0.034 | 0.130 | 0.025 |
| mandel | 275 | 339 | 0.151 | 0.326 | 0.134 |
| strscan | 189 | 270 | 0.882 | 1.034 | 0.126 |
| vec | 311 | 442 | 0.016 | 0.088 | 0.008 |

Honest reading: Tok is consistently fewer tokens to write.
Float register allocation took floatloop 0.655 s → 0.161 s,
dot 0.134 s → 0.034 s and mandel 0.327 s → 0.151 s (before/
after, same sandbox): the float kernels are now at parity
with clang -O2 within run-to-run noise, while clang still
wins dot and the scan race. Vectorisation landed for proven
map/fill/i64-sum idioms (vec kernel 0.088 s no-opt -> 0.016 s
SSE2, C -O2 0.008 s; loopsum 0.075 s vs C 0.044 s); the AVX2
4-lane path (runtime dispatch, n>=16) narrows the vec gap
further in the sandbox (median-of-5 ~8.6–11.0 ms vs SSE2
~11.2–11.3 ms, clang -O2 ~5.6–5.9 ms, clang -O2 -mavx2
~4.7–4.8 ms, noisy shared CPU) — clang's FMA/reassociation
still wins where Tok's proofs stop. "Fastest" is the goal the
optimiser is built toward, not a claim these numbers support
across the board.

## Honest limits

The implemented subset is integer/bool/f64/slice/struct/enum/
error-value (`!T`, `ok`/`err`, `?`)/closure, multi-file via leading
`use "file.tok"` lines (one namespace, include-once, cycles are
errors), one global arena (mark/reset reclaim, no per-object
free), at most 8 (RISC-V) / 6 (x86-64) argument registers, no slices/arrays of `!T`. Nested slices
(`[][]u8` string tables, ragged matrices, `alloc([]u8, n)`)
have landed in both compilers. Raw pointers and
named arenas are specified in SPEC.md but not yet implemented.
Bitwise/shift operators (`& | ^ ~ << >>`, compound forms too)
have landed: i64-only, Rust-like precedence, arithmetic `>>`,
shift count masked `& 63`. `extern fn` C interop (including f64
arguments/returns per platform ABI), structs/enums/`match`,
modules, error values, floats and closures/fn values have
landed, in both
compilers, with the bootstrap fixpoint intact. The self-hosted
compiler is assembly-only (no `--exe`/`--elf`) and now does
inlining, register allocation and peephole cleanup toward
`tokc.py` parity.
Target honesty: Windows and macOS x86-64 are proven on GitHub's
Windows/Intel-macOS runners (v0.2.0 release smoke; unsigned/not
notarised, not yet run on the maintainers' hardware).
`arm64-macos` is emitted by both compilers, cross-built on an
Intel runner and verified but not executed (variadic
`extern fn` is also unsupported there).

## IDEs

- [tok-web-ide](https://github.com/Erinsahootie/tok-web-ide) —
  browser IDE, one self-contained HTML file: editor, examples,
  Run in the page, RISC-V/x86-64 assembly view, token counter.
- [tok-native-ide](https://github.com/Erinsahootie/tok-native-ide)
  — native IDE written in Tok itself, reaching Xlib through
  `extern fn`; compiles with `tokc.py` and with the self-hosted
  compiler.

## Licence

GPL-3.0-or-later (see LICENSE). Dependencies keep their own licences.
