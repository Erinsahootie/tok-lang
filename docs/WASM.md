# Tok -> WebAssembly (`--target wasm` / `wasm-wasi`) — design + host contract

Stage 1 (2026-12-18, the maintainer: "Both directions" — tok-wasm JIT
consumes `.wasm`; this target produces it). Both compilers
(`tokc.py` and `tokc.tok`) emit **byte-identical** `.wasm` for
the same source+flags; the bootstrap fixpoint is unchanged.
No optimiser runs for this target in either compiler (the
host engine optimises; `--no-opt` is accepted and identical),
no function is eliminated (every declared `extern fn` is an
import the host must provide, even if unused), and there is
no `.wat` dump in this stage (the module carries a name
section instead).

```sh
python3 tokc.py prog.tok --target wasm        # -> prog.wasm
python3 tokc.py prog.tok --target wasm-wasi   # -> prog.wasm (WASI)
python3 tokc.py prog.tok --target wasm -o out.wasm
python3 tokc.py lib.tok  --target wasm --lib  # library module
```

`--exe`/`--link` with `wasm`/`wasm-wasi` are usage errors. `--arena-mib N`
works as on other targets except `N > 1024` is a compile
error (wasm32 linear memory).

## Value mapping

| Tok | wasm |
|---|---|
| `i64`, `i32`, `u8`, `bool` | `i64` (i32 sign-extended, u8 zero-extended, bool 0/1 — the native invariant) |
| `f64` | `f64` (real float, not bits) |
| `[]T` slice | two `i64`: (pointer, length) |
| struct/enum/`!T` | one `i64` pointer to storage; copied (`memory.copy`) at every value boundary (decl, assign, argument, return via hidden sret pointer first, element store, `for x in xs`, match binding) |
| `void` | no result |

Layout of aggregates is the C layout of SPEC §8 (enum/`!T`:
i64 tag at 0, payload at 8), so `addr()` values are real
offsets into linear memory. Arithmetic wraps; narrow results
are re-wrapped. Integer `/`/`%` by zero trap (below);
`i64`-min / -1 wraps (special-cased, wasm would trap).
Shifts mask the count mod 64, `>>` is arithmetic — as native.
Stage-1 math builtins (`sqrt fabs floor ceil round trunc fmin
fmax`) are the native `f64.sqrt`/`f64.abs`/`f64.floor`/
`f64.ceil`/`f64.nearest`/`f64.trunc`/`f64.min`/`f64.max`
instructions (SPEC §8 semantics match wasm exactly); stage-2
libm builtins (`sin`, `pow`, ...) are a compile error naming
the target, since the host contract has no libm — declare an
`extern fn` and provide `env.<name>` yourself if you want one.
`f64` arithmetic/comparison is IEEE; `i64(f64)` is
`i64.trunc_sat_f64_s` (saturates, NaN -> 0 — the wasm-defined
result; native targets give their hardware result, SPEC §8).

Float *literals* are the one place the compilers cannot
compute bits identically in-language (`tokc.tok` keeps literal
text; the native assembler parses `.double`). So each literal
occurrence gets a slot in static memory, parsed **once** in
`tok_init` through the `env.__tok_f64_parse` import (below),
and the literal expression loads the slot. Integer literals
adapting to `f64` context compile to `f64.convert_i64_s`
instead, no import involved. A module with no float literals
still imports `__tok_f64_parse` (fixed import set, below) but
never calls it.

## Linear memory

One exported memory (`memory`), grown on demand:

```
0            reserved (4096 bytes; address 0 is never valid)
4096         static pool: string literals, float-literal
             text, trap messages, "true"/"false"
             f64 literal slots (8 bytes each)
             globals (native sizes: max(16, round8(size)))
             shadow stack (128 KiB, grows up; aggregate
             locals/temporaries; overflow traps)
             arena (--arena-mib MiB cap; bump allocator,
             16-byte aligned; memory.grow as needed)
```

Initial memory covers static+globals+shadow stack+one arena
page (a few pages for small programs — deliberately small:
hosts that sync exported memory per call, like tok-wasm in
tok-js, pay per byte). Maximum is declared as
arena-base + `--arena-mib`. `alloc`/`arena_mark`/
`arena_reset` keep native semantics (mark = bytes in use,
bad mark traps, reused space is not re-zeroed). One
observable difference from native: aggregate *temporaries*
(struct/enum/`!T` literals, aggregate call results) live on
the shadow stack, not in the arena, so `arena_mark()` does
not count them, and `addr()` of a temporary aggregate is
frame-scoped. Array literals, `alloc`, `readfile` and `arg`
allocate in the arena as native.

Bounds, divide-by-zero, arena-exhausted, bad-arena-mark and
shadow-stack-overflow write the native trap message
(`trap: index out of bounds\n`, …) to stdout through
(matching native, where traps use the current output fd)
`env.__tok_write`, then execute `unreachable`. `!T` error
values are ordinary values, never traps. There are no tail
calls (the wasm tail-call proposal is not in tok-wasm):
deep recursion is bounded by the host call stack plus the
128 KiB shadow stack for aggregate frames.

## Exports

- `memory`
- `tok_init() -> i64` — always; runs global initialisers
  (and float-literal parsing) exactly once, idempotent,
  returns 0. The guard is set before initialisers run,
  matching native `--lib`.
- one export per `export fn`, under its own name, with the
  value mapping above (slice = two i64 words; narrow
  arguments are re-wrapped from the low bits; auto-inits).
  In JS, i64 words are `BigInt`s.
- unless `--lib`: `main() -> i64` (auto-init, run `main`,
  return its value or 0) and `_start() -> ()` (same, then
  `env.__tok_exit(code)`). No wasm start section:
  instantiation has no side effects; the host calls
  `_start`/`main`/`tok_init`/exports.
- `--lib`: no `main`/`_start` exports (a `main` fn is an
  ordinary internal function), as native.

`export fn` named `memory` or (non-lib) `_start` is a
compile error (export-name collision). Internal argument
budget for this target is 64 words (wasm has no register
file); `extern fn` stays at 16 words, as native.

## Imports (the `env` host contract)

Fixed runtime set, always imported, in this order; then one
import per declared `extern fn` under `env.<name>` with the
value mapping above (slice = ptr+len words, scalar/void
return; narrow returns re-wrapped). An `extern fn` named
like a runtime import is a compile error. Pointers/lengths
are i64 byte offsets into the exported memory. On the plain `wasm` target nothing here pretends to
be WASI; `--target wasm-wasi` is the WASI form (below).

| Import | Signature | Meaning |
|---|---|---|
| `__tok_write` | `(ptr, len, err) -> ()` | write bytes to stdout (`err=0`) / stderr (`err=1`) |
| `__tok_exit` | `(code) -> ()` | terminate; if it returns, the module traps (`unreachable`) |
| `__tok_f64_parse` | `(ptr, len) -> f64` | parse a Tok float literal (underscores ignored) |
| `__tok_file_size` | `(path_ptr, path_len) -> i64` | file size, or -1 on failure/empty |
| `__tok_read_file` | `(path_ptr, path_len, dst, cap) -> i64` | bytes read into memory, or -1 |
| `__tok_write_file` | `(path_ptr, path_len, data_ptr, data_len) -> i64` | 1 on success, 0 on failure |
| `__tok_nargs` | `() -> i64` | argument count including program name |
| `__tok_arg_len` | `(n) -> i64` | byte length of argument n, 0 if out of range |
| `__tok_arg_copy` | `(n, dst) -> ()` | copy argument n into memory |

`print`/`eprint` (int/bool/string formatted in-module,
f64 via the usual Tok prelude), `readfile`/`writefile`/
`tryreadfile`/`trywritefile` (err(1) on failure, empty file
is failure), `nargs`/`arg`/`exit` are built on these with
native semantics. A reference host (Node + tok-js) is
`tests/wasm_host.js`; `tests/run_wasm.py` is the
differential suite (native x86-64 vs Node vs tok-wasm JIT
vs tok-wasm interpreter fallback).

## WASI (`--target wasm-wasi`, stage 2, 2026-12-23)

Same module, same value/memory mapping, but the nine `env`
runtime imports are replaced by in-module wrapper functions
implementing that contract over eight
`wasi_snapshot_preview1` imports (`fd_write`, `proc_exit`,
`args_sizes_get`, `args_get`, `path_open`, `fd_read`,
`fd_close`, `fd_seek`), so any WASI host (wasmtime, Node
`node:wasi`, browsers with a WASI shim) runs it with no
Tok-specific host code. `_start` is the WASI entry; `main`
and `tok_init` stay exported. Declared `extern fn`s still
import from `env`. Files resolve under the host's first
preopen (fd 3): `readfile`/`writefile` paths are relative
to it, and the host decides what that directory is.
Float literals are parsed in-module on this target (decimal
accumulate + scale by powers of ten, exponent capped):
not correctly rounded, so a literal can differ by an ulp
from the native/`env` parse — printing is unaffected for
ordinary literals. The argv block lives in the arena, so
an `arena_reset` to a mark taken before the first
`nargs`/`arg` call can clobber argv strings. Reference
host: `tests/wasm_wasi_host.js` (preopen `/` ->
`$TOK_WASI_PREOPEN` or `.`); differential suite
`tests/run_wasi.py` (native vs Node WASI identical
stdout/stderr/exit, py/tok byte parity, incl. the CHIP-8
emulator example `examples/chip8.tok`).

## Honest partials (stage 1)

- `wasm` target: hosts implement the `env` table above;
  `wasm-wasi` needs only a WASI host (above).
- No optimiser, no dead-function/import elimination, no
  tail calls, no `.wat` dump.
- `--arena-mib` capped at 1024 on this target.
- Float literals need the host parse import (once, in
  `tok_init`); a correctly-rounded in-compiler decimal->f64
  in both compilers is the eventual fix.
- Aggregate temporaries are shadow-stack, not arena
  (above); `addr()` of one is frame-scoped.
- Single-threaded, one instance's globals/arena are its
  own; no GC exists in Tok to map.
- Closures/fn values: code word = wasm function index, env
  word = arena env pointer (0 if non-capturing). One funcref
  table + element segment put function *i* at table index
  *i* (imports included); indirect calls are `call_indirect`
  (type `(sret?, env, args...)`, table 0). Indirect
  signatures are emitted in intern order (parsed fn types,
  nested before outer, then closure/wrapper signatures in
  checking order) identically by both compilers, so modules
  stay byte-identical.

## Proof (sandbox, 2026-12-18/19)

- `tests/run_wasm.py` full (with
  `TOK_WASM_TOKC=<self-hosted tokc>`): **167 passed, 0
  failed** — every case byte-identical py vs tok, identical
  stdout+exit native x86-64 vs Node vs tok-wasm JIT vs
  tok-wasm interpreter fallback (big kernels skip fallback:
  interpreter minutes, no signal), lib/extern/trap/error
  cases included. Modules validate with Node
  `WebAssembly.validate` (host checks on every run).
- Bootstrap fixpoint unchanged (stage-1 == stage-2 assembly
  sha256 `f986b0d5...` at time of writing); main suite
  224 passed / 118 failed, all 118 the pre-existing missing
  `rv64-emu` environment.
- `tokc.tok` compiled to wasm (270,690 bytes) running under
  Node recompiles `tokc.tok` to a byte-identical `.wasm`,
  and to x86-64 assembly byte-identical to the native
  self-hosted compiler's output. The same self-compile
  under the tok-wasm JIT (in the suite) is also
  byte-identical (~30 s whole-process in the sandbox,
  mostly JS-side validate in tok-js; native run ~1 s
  for a hello compile).
- Bench (`bench/run_wasm_bench.py`, whole-process medians,
  shared sandbox CPU, rerun after the large-memory fix;
  sieve now completes under tok-JIT): sieve native
  0.133 s [0.091-0.195], wasm/Node 1.078 s
  [0.296-1.436], wasm/tok-JIT 1.868 s [1.594-2.354];
  other kernels wasm/tok-JIT ~1.7x (sieve) to ~4.6x
  (fib) wasm/Node whole-process, including JS-side
  validate + JIT compile.
- Direction-1 large-memory fix (2026-12-18): the ~1 MiB
  `memory.grow` trap was the JS byte-array ceiling
  (one packed double per byte; doubling growth past the
  engine dv pool, and the OOM dummy-offset copy loop
  trapped instead of unwinding). ArrayBuffers >= 64 KiB
  in both preludes are now native mmap buffers
  (`__tokBytes` bridge), shared as wasm linear-memory
  backing (no sync copy), and the JIT emit buffer is
  4 MiB (tokc.wasm deopted code-too-big at 256 KiB).
  `alloc(u8, 1000000)`, 16 MiB sparse alloc, bench
  sieve (2M flags) and tokc.wasm self-compile all pass
  under tok-JIT + fallback (suite cases above).
- `tokc.tok` caps on this target (clear compile errors,
  `tokc.py` uncapped): 8192 interned strings / float
  literals. Wasm globals in `tokc.tok` allocate lazily
  only for `--target wasm`, so native self-compilation
  keeps its 64 MiB arena headroom.

---

**Tok's main selling features:** **saving tokens** (fewest tokens,
one way to do each thing, nothing implicit, no undefined
behaviour); **tok-tools** (25 token-saving AI tools written in Tok
+ a 28-tool MCP server — context packing, indexing, digesting,
patching, proof receipts); **tok-ui** (token-lean UI framework in
Tok — one source to HTML+CSS, native scene, and a draw list every
host paints the same way); and **promises** (new: math proofing
for security — `promise`/`ensures`/`invariant` clauses proved before the code
runs, compile-time only, zero runtime cost and zero wasm size; phases 1-4
landed in both compilers, `--prove` proves before codegen). See
`README.md` and `docs/PROOF.md`.
