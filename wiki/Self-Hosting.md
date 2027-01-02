# Self-Hosting

Tok's compiler exists twice: `tokc.py` (Python, the bootstrap)
and `tokc.tok` — the full compiler written in Tok itself: lexer,
parser, checker, optimiser, and code generators for RISC-V,
x86-64 Linux, x86-64 Windows, x86-64 macOS, and arm64 macOS —
every target — emitting source-annotated assembly. No
special-casing its own source, no embedded output, no calling
Python. Data structures are parallel arena arrays; names are
(offset, length) pairs into the source.

## Targets, and who emits them

| Target (`--target`) | Status / proven where | Build + run |
|---|---|---|
| `riscv64` (default) | **Proven** in the risky emulator (bare-metal ELF). Both compilers. | `python3 tokc.py examples/hello.tok --target riscv64 --exe -o hello` then `rv64-emu --system hello.elf` |
| `x86_64` (alias `x86_64-linux`) | **Proven** natively on Linux, incl. the reference machine (static ELF, no libc unless `extern fn`). Both compilers. | `python3 tokc.py examples/hello.tok --target x86_64 --exe -o hello` then `./hello.elf` |
| `x86_64-windows` | Both compilers; **proven on GitHub's Windows runner** (v0.2.0 release smoke ran tokc + tools natively). Cross-build from Linux: clang + lld-link. PE32+ `.exe`, Win32 I/O, no CRT. | `python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello` → `hello.exe`, run on Windows |
| `x86_64-macos` | Both compilers; **proven on GitHub's Intel macOS runner** (v0.2.0 release smoke: native build + run). Cross-build: clang + ld64.lld + generated `libSystem.tbd` stub. Mach-O, libSystem. | `python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello` then `./hello` on a Mac |
| `arm64-macos` | **both compilers** (`tokc.py` and self-hosted `tokc.tok`); v0.2.0 arm64 tarball **cross-built on an Intel CI runner**, verified (file/lipo, ad-hoc signature, version) but **not executed** — no Apple Silicon proof yet. No variadic `extern fn` on this target. | `python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello` then `./hello` on Apple Silicon |

The self-hosted compiler emits assembly only (no `--exe`/`--elf`);
`--exe` above is `tokc.py` assembling+linking for you. The
bootstrap proof below runs on x86-64 Linux, a proven target.

## The bootstrap proof

```sh
python3 tokc.py tokc.tok --target x86_64 --exe -o A.elf  # stage 0
./A.elf tokc.tok --target x86_64 -o B.s                  # stage 1
clang -c B.s -o B.o && ld -o B.elf B.o
./B.elf tokc.tok --target x86_64 -o C.s                  # stage 2
sha256sum B.s C.s   # identical: the fixpoint
```

Stage-1 and stage-2 assembly are byte-identical
(sha256 `5589a365f25cd0ea7ce41ebed064425d36208af2e19d806ddf310d995330edfa`).
That is the fixpoint: Tok compiles itself, and Python can be
thrown away. Compiling `tokc.tok` takes about 0.02 s.

Self-hosting runs natively on x86-64, because bare-metal RISC-V
in risky has no filesystem for the compiler to read source from.
The RISC-V build of the compiler still runs in risky; its file
builtins return defined failure, so it prints usage and exits 2.

## The token test

| | lines | chars | lexical tokens |
|---|---|---|---|
| `tokc.tok` | 2,806 | 76,971 | **18,424** |
| `tokc.py` | 1,743 | 77,346 | 20,047 |

More lines (one statement per line), but fewer tokens and
slightly fewer characters — while carrying the backends, the
checker, and the optimiser. The language working as designed.

## Honest differences

The self-hosted optimiser does constant folding, dead-function
and dead-branch elimination, strength reduction, provable
bounds-check removal, tail calls, inlining, register
allocation, or peephole cleanup, so its output is slower on hot
loops than the Python compiler's. It is deterministic, which is
what makes the fixpoint exact. It emits assembly only (no
`--exe`/`--elf`); assemble/link with clang + ld (lld-link for
Windows, ld64.lld / Xcode clang for macOS). No parity
exceptions: `arm64-macos` codegen is in both compilers
(cross-built/verified only, not executed yet).

Promises (math proofing for security — `promise`/`ensures`/
`invariant` proved before code runs, zero runtime cost; one
of Tok's main selling features with saving tokens, tok-tools,
and tok-ui) followed the self-hosting rule exactly: phases
1-4 landed in `tokc.py` AND `tokc.tok` — both parse the
clauses/invariants, always shape-validate them, and prove
before codegen under `--prove`, assembly identical modulo
source comments.

The proof is a test suite: `python3 tests/run_selfhost.py`
(67 checks: fixpoint, examples compiled by the self-hosted
compiler for the proven targets and run, error cases rejected).
