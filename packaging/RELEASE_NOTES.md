# Tok v0.3.0 — riscv64-linux + wasm, math builtins, 25 AI tools

> New in this release pipeline: a Windows x86-64 zip and macOS
> x86-64/arm64 tarballs. Windows and macOS x86-64 are built and
> smoke-RUN on GitHub's Windows / Intel-macOS runners as part
> of the release (tokc --version, tool selftests, directory
> walking, compile+run hello). The arm64 tarball is CROSS-built
> on the Intel runner (Apple Silicon runners never acquired in
> three attempts) and verified - arm64 Mach-O, valid ad-hoc
> signature, version strings - but NOT smoke-run: no Apple
> Silicon execution proof yet, first run on real hardware is
> yours to report. The Linux
> packages below are the full family package; the Windows zip
> omits tokproof and tokbench (POSIX process model) and
> tok-ide (X11), the
> macOS tarballs omit tok-ide. All binaries unsigned/ad-hoc
> signed only - SmartScreen/Gatekeeper warnings apply, verify
> against SHA256SUMS.

What's new in 0.3.0 (family minor: bigger features;
patch = small bugfixes): riscv64-linux and wasm targets,
math builtins, compiler fixes found by other AIs writing
Tok corpora, 25 tools / 28-tool MCP. Before that, 0.2.0: Windows x86-64 and macOS x86-64 targets
(both compilers) and arm64 macOS (`tokc.py` only), modules
(`use`), error values (`!T`/`ok`/`err`/`?`), f64 floats,
self-hosted optimiser parity (inlining/peephole/regalloc),
tokdiag, tokjanitor, tokloop and tokweb as seventh-to-tenth
tools (tokloop: attempt ledger / loop breaker, STOP at 3
same-signature failures; tokweb: HTML -> markdown; both from
the r/AI_Agents token-cost thread), tokpack
saved-pack cache (content-hash keyed), FOR-AI.md token-saver
rules (MCP now 13 tools), native IDE
undo/selection/clipboard/F12, family versioning from
`VERSION` (`tokc --version`), and AI providers/presets in both
IDEs: Google Gemini and DeepSeek join Anthropic/
OpenAI-compatible/Ollama, with five model presets (Claude Opus
5.5, GPT-6.2 Sol, Claude Fable 5.2, Gemini 4 Neon, DeepSeek
V4.1 Flash; standard API IDs, model field editable).
Mock-proven only (web AI 147/147, native selftest 128 PASS);
live key proof still owed. Full history: `CHANGELOG.md`.

Tok is a small programming language designed for an AI to write:
fewest tokens, one way to do each thing, no undefined behaviour,
effects in the signature, and assembly you can predict and verify.
It compiles the same source to RISC-V assembly (runs in the
[risky](https://github.com/infektedpc/risky-riscv-emulator)
emulator) and x86-64 assembly (runs natively on Linux). The
compiler is self-hosting: `tokc.tok` compiles itself, bootstrap
fixpoint byte-identical.

## One package, whole family

Every package below installs all of it:

- **`tokc`** — the compiler (modules, error values, f64 floats,
  structs, enums, exhaustive `match`, `extern fn` C interop,
  arena mark/reset, defined wrapping overflow, bounds/div-zero
  traps; RISC-V + x86-64 Linux proven locally, Windows/macOS
  x86-64 proven on GitHub runners, macOS arm64 cross-built
  not executed)
- **`tokpack` / `tokindex` / `tokdigest`** — AI context tools
  written in Tok (pack a repo under a token budget, blast radius
  of a symbol, digest a log without dropping a distinct error)
- **`tokpatch` / `tokproof` / `tokbrief` / `tokdiag` /
  `tokjanitor` / `tokloop` / `tokweb` / `tokfmt` / `toklint` /
  `tokdeps` / `tokbench` / `tokdoc` / `toksemdiff` / `tokjson` /
  `tokpin` / `tokdedup` / `tokread` / `tokskel` / `tokslice` /
  `tokgrep` / `tokcount` / `tokstate`** — AI work tools written
  in Tok (anchored all-or-nothing patches, proof receipts, repo
  briefs, logs to tiny JSON, disk/cache survey, loop breaker,
  HTML to markdown, formatting/lint/deps/docs, semantic diff,
  JSON columnarising, cache-prefix pinning, dedup, re-read
  guards, skeletons/slices, grep, token counting, handoff
  state; tokpack packs are cached by content hash). Windows
  zip carries 23 of the 25 (no tokproof/tokbench); macOS and
  Linux carry all 25.
- **`tok-mcp`** — MCP server exposing the tools and compiler to
  other AIs (28 tools: the 25 tools plus tok_compile, tok_run,
  tok_reference)
- **`tok-ide`** — native IDE written in Tok (X11/XWayland)
- **Web IDE** — static files at `/usr/share/tok/web-ide/index.html`
- Examples, SPEC.md, both books (Programming in Tok; Tok for AI),
  man page (`man tokc`)

## Install

Debian / Ubuntu:

```sh
sudo apt install ./tok_0.3.0-1_amd64.deb
```

Fedora / RHEL:

```sh
sudo dnf install ./tok-0.3.0-1.x86_64.rpm
```

openSUSE / SUSE:

```sh
sudo zypper install --allow-unsigned-rpm ./tok-0.3.0-1.x86_64.rpm
```

Arch Linux:

```sh
sudo pacman -U ./tok-0.3.0-1-x86_64.pkg.tar.zst
```

Any x86-64 Linux (binary tarball, native self-hosted tokc):

```sh
tar xzf tok-0.3.0-x86_64-linux.tar.gz
cd tok-0.3.0-x86_64-linux && sudo ./install.sh   # or PREFIX=$HOME/.local
```

Source: `tok-0.3.0.tar.gz` (whole family; `packaging/build-packages.sh`
rebuilds every package from it).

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
not. The arm64 tarball was cross-built on an Intel CI runner
and verified but not executed there (see top). The arm64
`tokc` binary cannot itself emit arm64 yet
(`tokc.tok` codegen is x86-64/RISC-V; use `tokc.py` for
`--target arm64-macos`).

Verify downloads against `SHA256SUMS`:
`sha256sum -c SHA256SUMS`

Dependencies: python3, libX11 runtime, curl (declared by the
packages; the .rpm names the `libX11.so.6()(64bit)` soname so
one rpm installs on both Fedora and openSUSE);
clang + lld recommended for `tokc --elf` assemble+link.
Assembly-only mode needs neither.

## Try it

```sh
tokc /usr/share/doc/tok/examples/hello.tok --target x86_64 --elf -o hello
./hello.elf            # hello from tok
tokpack . --budget 4000 --query "arena reset"
tok-ide                # native IDE (needs a display)
```

## Uninstall

`sudo apt remove tok` / `sudo dnf remove tok` /
`sudo zypper remove tok` / `sudo pacman -R tok`.
Binary tarball: remove `tokc tokc-native tokpack tokindex tokdigest tokpatch tokproof tokbrief tokdiag tokjanitor tokloop tokweb tokfmt toklint tokdeps tokbench tokdoc toksemdiff tokjson tokpin tokdedup tokread tokskel tokslice tokgrep tokcount tokstate
tok-ide tok-mcp` from
`$PREFIX/bin` and
`$PREFIX/share/tok`, `$PREFIX/share/doc/tok`.

MIT licence. Packages are unsigned (no signing key yet) — your
package manager may warn; the SHA256SUMS file is the integrity
check for this release.

---

**Since this release (unreleased):** promises — math proofing for
security (`promise`/`ensures`/`invariant` proved before code runs,
compile-time only, zero runtime cost; phases 1-2 landed in both
compilers — `--prove` proves before codegen, ledger supply
conservation proved — not in any package yet). Tok's main selling features,
stated up front everywhere now: **saving tokens**, **tok-tools**
(25 token-saving AI tools in Tok + 28-tool MCP), **tok-ui**
(token-lean UI in Tok), and **promises**. Licence is now
GPL-3.0-or-later (changed after v0.3.0; the MIT line above is
this release's historical licence).
