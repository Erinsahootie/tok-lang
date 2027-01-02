# Getting Started

## Easiest: install the package

One `tok` package (v0.3.0) installs the whole family
(compiler, all 25 tok-tools, MCP server with 28 tools,
native IDE, web IDE). Download
from [GitHub Releases](https://github.com/Erinsahootie/tok-lang/releases),
check `SHA256SUMS`, then:

```sh
sudo apt install ./tok_0.3.0-1_amd64.deb          # Debian/Ubuntu
sudo dnf install ./tok-0.3.0-1.x86_64.rpm         # Fedora/RHEL
sudo zypper install --allow-unsigned-rpm ./tok-0.3.0-1.x86_64.rpm  # openSUSE/SUSE
sudo pacman -U ./tok-0.3.0-1-x86_64.pkg.tar.zst   # Arch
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
Current version: **0.8.0**. Tok versions by stage/round with
semantic versioning (patch = small bugfixes, minor = bigger
features, major = breaking); the family version is in each
repo's `VERSION` file, and `tokc --version` reports it. The rest
of this page is the from-source route.

## What you need (from source)

- **Python 3** — runs the compiler, `tokc.py`. No other Python
  dependencies.
- For x86-64 Linux executables: `clang` and `ld`.
- For RISC-V executables: `clang` and `ld.lld`, plus the
  [risky](https://github.com/infektedpc/risky-riscv-emulator)
  emulator to run them.
- To cross-build Windows `.exe`s from Linux: `clang` and
  `lld-link`. To cross-build macOS binaries: `clang` and
  `ld64.lld` (on a real Mac, Xcode clang assembles the `.s`
  directly: `clang hello.s -o hello`).
- Assembly-only mode needs neither clang nor a linker — useful
  just to read what the compiler made.

Clone the repository, then from its root:

## Targets

| Target (`--target`) | Status / proven where | Build + run |
|---|---|---|
| `riscv64` (default) | **Proven** — RISC-V bare-metal ELF, runs in the risky emulator. Both compilers. | `python3 tokc.py examples/hello.tok --target riscv64 --exe -o hello` then `rv64-emu --system hello.elf` |
| `x86_64` (alias `x86_64-linux`) | **Proven** — x86-64 Linux ELF, static/no-libc unless `extern fn`; runs natively, incl. on the reference machine. Both compilers. | `python3 tokc.py examples/hello.tok --target x86_64 --exe -o hello` then `./hello.elf` |
| `x86_64-windows` | Implemented in **both** compilers; **proven on GitHub's Windows runner** (v0.2.0 release smoke ran tokc + tools natively). Cross-build from Linux: clang + lld-link. PE32+ `.exe`, Win32 console/file I/O, no CRT, custom entry. | From Linux: `python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello` → `hello.exe`; run `hello.exe` on Windows |
| `x86_64-macos` | Implemented in **both** compilers; **proven on GitHub's Intel macOS runner** (v0.2.0 release smoke: native build + run). Cross-build: clang + ld64.lld + generated `libSystem.tbd` stub. Mach-O, libSystem, `_main` entry. | `python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello` then `./hello` on a Mac |
| `arm64-macos` | **both compilers** (`tokc.py` and self-hosted `tokc.tok`). The v0.2.0 arm64 tarball was **cross-built on an Intel CI runner** and verified (arm64 Mach-O via file/lipo, ad-hoc signature, version strings) but **not executed** — no Apple Silicon proof yet. Mach-O (Apple Silicon), libSystem. Variadic `extern fn` (e.g. `printf` with extra args) is not supported on this target; non-variadic externs are fine. | `python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello` then `./hello` on Apple Silicon |

`--exe` builds an executable as well as assembly; `--elf` is kept as
an alias for it. Without either flag, only assembly (`.s`) is
written. Honest status: only `riscv64` and `x86_64` (Linux) are
proven by running; the Windows and macOS targets are
proven on GitHub's Windows/Intel-macOS runners (v0.2.0 release
smoke); `arm64-macos` is emitted by both compilers, cross-built and verified
but not executed.

Cross-compiling notes: on a real Mac with Xcode clang, the emitted
`.s` also assembles directly with `clang hello.s -o hello`. On
Windows the `.s` needs clang + lld-link — MSVC's `ml64` does **not**
accept GAS Intel syntax. An unsigned Windows `.exe` may trigger
SmartScreen. On macOS, an ad-hoc-signed arm64 binary runs locally,
but distributing to other Macs needs Developer ID signing +
notarisation, or users must right-click-open / run
`xattr -dr com.apple.quarantine` on it.

## Hello, Tok (x86-64, native)

```sh
python3 tokc.py examples/hello.tok --target x86_64 --exe -o build/hello.elf
./build/hello.elf
# hello from tok
```

## Hello, Tok (RISC-V, in risky)

```sh
python3 tokc.py examples/fib.tok --exe -o build/fib-rv.elf
rv64-emu --system build/fib-rv.elf
# 0 1 1 2 3 5 8 13 21 34 55
# sum=42
```

(`rv64-emu` is risky's command-line emulator; adjust the path to
wherever you built it.)

## Hello, Tok (Windows / macOS)

From Linux:

```sh
python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello
# -> hello.exe (PE32+, Win32 I/O, no CRT); run it on Windows.
#    Unsigned: may trigger SmartScreen. The .s needs clang +
#    lld-link; MSVC ml64 does NOT accept GAS Intel syntax.
python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello
python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello
# -> ./hello (Mach-O, libSystem); run it on a Mac.
#    arm64-macos is emitted by both compilers, ad-hoc signed
#    so it runs locally; distributing to other Macs
#    needs Developer ID signing + notarisation, or users
#    right-click-open / xattr -dr com.apple.quarantine it.
#    On a real Mac with Xcode clang, clang hello.s -o hello works too.
```

Honestly: Windows and macOS x86-64 are proven on GitHub's
Windows/Intel-macOS runners (v0.2.0 release smoke; unsigned/not
notarised); arm64 macOS is cross-built and verified but not yet
executed. RISC-V and x86-64 Linux above are proven locally.

## Read the assembly

Tok's output assembly carries the source line above each block it
produced, so you can always verify what you got:

```sh
python3 tokc.py examples/fib.tok                 # RISC-V .s
python3 tokc.py examples/fib.tok --target x86_64 # x86-64 .s (GAS Intel syntax)
python3 tokc.py examples/fib.tok --no-opt        # naive mapping, for comparison
```

Optimisation is on by default; `--no-opt` shows the boring
reference mapping — every local in a frame slot, every bounds
check present.

## Your first program

Save as `mine.tok`:

```tok
fn main() !io {
  for i in 1..6 {
    print(i * i)
    print(" ")
  }
  print("\n")
}
```

Compile and run it exactly as above. It prints `1 4 9 16 25 `.
Notes: `!io` in `main`'s signature declares that it does I/O
(printing); the range `1..6` excludes the top end; there is no
semicolon and no format string, because `print` knows the type of
what you hand it.

Next: [[Language Tour]].

Tok's main selling features: **saving tokens**, **tok-tools**
(25 token-saving AI tools in Tok + 28-tool MCP), **tok-ui**
(token-lean UI in Tok), and **promises** — math proofing for
security, proved before code runs, zero runtime cost (phases
1-4 landed in both compilers; phase 4 is the finishing phase). Try it from a repo checkout, one
command:

```sh
python3 tokc.py proof/examples/ledger.tok --prove
```

All four ledger promises prove. See [[Promises]].
