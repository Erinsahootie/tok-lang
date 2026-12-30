# Tok for macOS — packaging

> The release workflow builds `tok-<ver>-macos-x86_64.tar.gz`
> and `tok-<ver>-macos-arm64.tar.gz`, both on the
> macos-15-intel runner, with `../build-macos.sh`. x86_64 is
> smoke-RUN there (tokc/tools --version + --selftest, directory
> walking, compile+run hello) - that is the real-Mac proof.
> arm64 is CROSS-built on Intel (macos-15 arm64 runners
> cancelled 3x for capacity) and verified only (file/lipo arch,
> codesign --verify, version strings) - NOT executed, no Apple
> Silicon proof yet. All 25 tools included; tok-ide excluded
> (X11). Binaries are
> ad-hoc signed (`codesign -s -`), NOT Developer ID signed or
> notarised: Gatekeeper quarantine applies to downloads. Still
> draft: Homebrew formula. arm64 caveat: `tokc.tok` does not
> emit arm64 yet, so use `tokc.py` for `--target arm64-macos`;
> variadic `extern fn` unsupported on arm64-macos.

## Proposed tarball layout

One tarball per architecture (version from `../../VERSION`):
`tok-0.3.0-macos-x86_64.tar.gz` and
`tok-0.3.0-macos-arm64.tar.gz`, each containing:

```
tok-0.3.0-macos-<arch>/
  bin/tokc + 25 tools      native compiler + all 25 tok-tools
  tokc.py                  compiler (needs Python 3)
  examples/ book/ wiki/    examples, books, short docs
  SPEC.md README.md LICENSE AGENTS.md llms.txt CHANGELOG.md
  README-MACOS.txt         Gatekeeper/quarantine notes
  web-ide/index.html       web IDE
```

Not in the macOS tarballs: `tok-mcp` and `tok-ide` (X11-based;
no macOS port). Note also:
variadic `extern fn` is not supported on `arm64-macos`
(non-variadic externs are fine).

Requirements on the Mac:

- Python 3 (runs `tokc.py`; assembly-only mode needs nothing else)
- Xcode command-line tools (clang) to assemble/link `--exe`
  output natively: on a real Mac, `clang hello.s -o hello` works
  directly on Tok's emitted assembly.
- Signing: an ad-hoc-signed arm64 binary runs locally, but
  distributing binaries to other Macs needs Developer ID signing
  + notarisation, or users must right-click-open / run
  `xattr -dr com.apple.quarantine` on them. A tarball of scripts
  mostly sidesteps this; a future native `tokc` binary would not.

## Build steps (scripted: `../build-macos.sh <arch>`)

The release workflow runs `bash packaging/build-macos.sh <arch> dist`
on macos-15-intel (x86_64 smoke-run, arm64 cross-built); the
same script cross-builds from Linux via ld64.lld:

```sh
# 1. sanity: cross-build hello for both Mac architectures and
#    (once possible) run each on real hardware
python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello
python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello
#    -> ./hello (Mach-O, libSystem, _main entry); run on a Mac.

# 2. stage the tarball layout above per architecture

# 3. tar + checksum
tar czf tok-0.3.0-macos-arm64.tar.gz tok-0.3.0-macos-arm64
sha256sum tok-0.3.0-macos-*.tar.gz   # -> Homebrew formula + SHA256SUMS
```

## Homebrew

`tok.rb` is a **draft** formula: release `url`/`sha256` per
architecture (checked against the release `SHA256SUMS`). It
installs the native `bin/tokc` + all 25 tools, `tokc.py` (Python
3 dependency) and the docs/examples. Before publishing (own tap
first; homebrew-core has notability rules this would not meet yet):

1. `brew audit --strict tok` and `brew test tok` on real Intel +
   Apple Silicon Macs (arm64 tarball is cross-built, not yet
   executed on Apple Silicon).
2. Decide the signing/notarisation story for the native binaries
   (ad-hoc signed only today).

---

**Tok's main selling features:** **saving tokens** (fewest tokens,
one way to do each thing, nothing implicit, no undefined
behaviour); **tok-tools** (25 token-saving AI tools written in Tok
+ a 28-tool MCP server — context packing, indexing, digesting,
patching, proof receipts); **tok-ui** (token-lean UI framework in
Tok — one source to HTML+CSS, native scene, and a draw list every
host paints the same way); and **promises** (new: math proofing
for security — `promise`/`ensures`/`invariant` clauses proved before the code
runs, compile-time only, zero runtime cost; phases 1-2 landed in
both compilers in the repo, `--prove` proves before codegen).
See `README.md` and `docs/PROOF.md`. Promises phases 1-2 and
tok-ui are not in the macOS tarballs yet; tok-tools are.
