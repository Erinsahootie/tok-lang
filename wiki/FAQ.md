# FAQ

## Why does Tok exist?

It was designed for an AI author: fewest tokens, easiest to
understand, most efficient to write, compiling down to pure
assembly. Every token is a chance to make a mistake and a cost to
read back later, so the language says everything once, the same
way every time, and never makes the author guess. The honest
caveat: terse and uniform is optimised for an AI; descriptive
names and cheap comments are the concession to human readers.

## Why no `++`, ternary, or `while`?

One way to do each thing. `i += 1` says exactly when the
increment happens; one `for` keyword with three header shapes
(range, slice, condition) replaces the loop zoo. Fewer forms
means fewer inconsistent choices and fewer bugs.

## Why no undefined behaviour?

In C, signed overflow, out-of-bounds access, and friends let the
compiler do anything — and every author, human or AI,
occasionally writes them. In Tok overflow wraps (defined),
bounds and divide-by-zero trap with a message, and the optimiser
never exploits UB. A folded expression traps exactly when the
unfolded one would.

## Why no borrow checker or garbage collector?

Token and attention cost. Memory is explicit but simple: allocate
slices from an arena, never free individually. Most systems code
— a compiler pass, a request, a frame — naturally works that
way. Slices always carry their length, so the classic C
pointer-loses-its-length bug class is gone.

## What does `!io` mean?

An effect declaration. A function that prints, reads files, or
calls another `!io` function must say `!io` in its signature, so
you can tell what a function touches without reading its body.

## How fast is it?

Optimisation is on by default (constant folding, inlining,
strength reduction, provable bounds-check removal, register
locals, tail calls, peephole). On `examples/bench.tok`: x86-64
0.583 s unoptimised → 0.131 s optimised (4.5×); in risky,
77,915,155 → 20,528,815 instructions retired (3.8× fewer). Fast
never beats defined: no UB tricks.

## What is not implemented yet?

Raw pointers
(`ptr T`),
slices/arrays of `!T`, and named arenas with free.
(Promises phases 1-4 `--prove` have landed, above: proved-fn
calls, element mutation, division/modulo, `!T`.) Nested
slices (`[][]u8` string tables) have landed.
These are designed in `SPEC.md` and flagged **[spec]** there.
The implemented subset is multi-file (`use "file.tok"`),
integer/bool/f64/slice plus structs/enums/`match`, error values
(`!T`/`ok`/`err`/`?`, `tryreadfile`/`trywritefile`), closures/fn
values (`fn(i64) -> i64`, capture by value, invariant effects),
arena
mark/reset, and `extern fn` — enough
for real programs and a self-hosting compiler, not yet enough
for a kernel.

## Can Tok call C?

Yes — `extern fn` is implemented in both compilers (SPEC §9):
declare `extern fn puts(s:[]u8) -> i32 !io`, link x86-64 Linux
programs through libc (`--exe --link X11` for Xlib; `--elf` is an
alias), and call C directly. The native IDE (tok-native-ide) is
written in Tok this way. On Windows, externs use the Win64 ABI
(`rcx, rdx, r8, r9`, shadow space, stack arguments) and cross-link
stubs assume `kernel32.dll`/`msvcrt.dll`; on macOS they resolve
against libSystem — except variadic externs (e.g. `printf` with
extra args), which are not supported on `arm64-macos`.

## Can C (or Rust) call Tok?

Yes — `export fn` + `--lib` (both compilers, SPEC §9): mark
functions `export fn`, compile `--lib` for library assembly
with no entry point and no `main` required, and link the
object into the host. `tok_init()` runs global initialisers
exactly once (idempotent; exports also auto-initialise on
first call), globals persist across calls, and the ABI
mirrors `extern fn` (scalars, slices as pointer+length,
scalar/`void` return).

## Does Tok run on Windows / macOS?

Yes for x86-64: Windows and Intel macOS are proven on GitHub's
Windows/Intel-macOS runners (v0.2.0 release smoke; unsigned/not
notarised). Arm64 macOS is cross-built and verified but not yet
executed on Apple Silicon. RISC-V (risky) and x86-64 Linux are
proven locally:

| Target (`--target`) | Status / proven where | Build + run |
|---|---|---|
| `riscv64` (default) | **Proven** in the risky emulator (bare-metal ELF). Both compilers. | `python3 tokc.py examples/hello.tok --target riscv64 --exe -o hello` then `rv64-emu --system hello.elf` |
| `x86_64` (alias `x86_64-linux`) | **Proven** natively on Linux, incl. the reference machine (static ELF, no libc unless `extern fn`). Both compilers. | `python3 tokc.py examples/hello.tok --target x86_64 --exe -o hello` then `./hello.elf` |
| `x86_64-windows` | Both compilers; **proven on GitHub's Windows runner** (v0.2.0 release smoke ran tokc + tools natively). Cross-build from Linux: clang + lld-link. PE32+ `.exe`, Win32 I/O, no CRT. | `python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello` → `hello.exe`, run on Windows |
| `x86_64-macos` | Both compilers; **proven on GitHub's Intel macOS runner** (v0.2.0 release smoke: native build + run). Cross-build: clang + ld64.lld + generated `libSystem.tbd` stub. Mach-O, libSystem. | `python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello` then `./hello` on a Mac |
| `arm64-macos` | **both compilers** (`tokc.py` and self-hosted `tokc.tok`); v0.2.0 arm64 tarball **cross-built on an Intel CI runner**, verified (file/lipo, ad-hoc signature, version) but **not executed** — no Apple Silicon proof yet. No variadic `extern fn` on this target. | `python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello` then `./hello` on Apple Silicon |

`--exe` builds the executable (`--elf` kept as an alias). On a
real Mac with Xcode clang, `clang hello.s -o hello` assembles the
emitted assembly directly; on Windows the `.s` needs clang +
lld-link (MSVC `ml64` does not accept GAS Intel syntax) and an
unsigned `.exe` may trigger SmartScreen. Ad-hoc-signed arm64
binaries run locally on macOS; distributing to other Macs needs
Developer ID signing + notarisation, or users right-click-open /
`xattr -dr com.apple.quarantine` them.

## What are Tok's main selling features?

**Saving tokens** (fewest tokens, one way, nothing implicit),
**tok-tools** (25 token-saving AI tools written in Tok + a
28-tool MCP server), **tok-ui** (token-lean UI in Tok: one source
to HTML+CSS, native scene, shared draw list), and **promises**
(math proofing for security, below).

## What are promises? Do they slow Tok down?

Math proofing for security: state a `promise`/`ensures` on a
function (and `invariant`s on structs/loops), a computer checks
a mathematical proof before the code runs — every input,
overflow included, or it does not ship. No slowdown: checking
is compile-time only, zero runtime cost, assembly identical
modulo source comments. Phases 1-4 have landed in both
compilers (phase 4 is the finishing phase): clauses/invariants are always shape-validated and
`--prove` proves them before codegen (ledger supply
conservation, struct/loop invariants, `sum(xs)`/`each(xs)`);
without `--prove` no proof runs. A proof
proves the promise you wrote, not key
management or governance. See [[Promises]].

## Where do I learn it?

[[Getting Started]], then [[Language Tour]]. Thoroughly: the two
books in the repository's `book/` folder — *Programming in Tok*
for humans, *Tok for AI* for AI readers. Formally: `SPEC.md`.
