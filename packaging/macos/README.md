# Tok for macOS — packaging

> The release workflow builds `tok-<ver>-macos-x86_64.tar.gz`
> and `tok-<ver>-macos-arm64.tar.gz`, both on the
> macos-15-intel runner, with `../build-macos.sh`. x86_64 is
> smoke-RUN there (tokc/tools --version + --selftest, directory
> walking, compile+run hello) - that is the real-Mac proof.
> arm64 is CROSS-built on Intel (macos-15 arm64 runners
> cancelled 3x for capacity) and verified only (file/lipo arch,
> codesign --verify, version strings) - NOT executed, no Apple
> Silicon proof yet. All ten tools included; tok-ide excluded
> (X11). Binaries are
> ad-hoc signed (`codesign -s -`), NOT Developer ID signed or
> notarised: Gatekeeper quarantine applies to downloads. Still
> draft: Homebrew formula. arm64 caveat: `tokc.tok` does not
> emit arm64 yet, so use `tokc.py` for `--target arm64-macos`;
> variadic `extern fn` unsupported on arm64-macos.

## Proposed tarball layout

One tarball per architecture (version from `../../VERSION`):
`tok-0.2.0-macos-x86_64.tar.gz` and
`tok-0.2.0-macos-arm64.tar.gz`, each containing:

```
tok-0.2.0-macos-<arch>/
  bin/tokc                 wrapper script (execs python3 tokc.py)
  lib/tok/tokc.py          compiler (needs Python 3)
  share/doc/tok/examples/  hello.tok, fib.tok, ...
  share/doc/tok/book/      Programming-in-Tok.md, Tok-for-AI.md
  share/doc/tok/           SPEC.md, README.md, LICENSE, AGENTS.md, llms.txt
  install.sh               copies bin/ + lib/ + share/ under $PREFIX
                           (default /usr/local; PREFIX=$HOME/.local works)
```

Not in the first macOS tarball (until each is built *and run* on
a Mac): the native family tools (`tokpack`, `tokindex`, …),
`tok-mcp`, and `tok-ide` (X11-based; no macOS port). Note also:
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

## Build steps (proposed, not yet scripted)

Cross-build from Linux; do not add this to
`packaging/build-packages.sh` until the Mac run is proven:

```sh
# 1. sanity: cross-build hello for both Mac architectures and
#    (once possible) run each on real hardware
python3 tokc.py examples/hello.tok --target x86_64-macos --exe -o hello
python3 tokc.py examples/hello.tok --target arm64-macos --exe -o hello
#    -> ./hello (Mach-O, libSystem, _main entry); run on a Mac.

# 2. stage the tarball layout above per architecture

# 3. tar + checksum
tar czf tok-0.2.0-macos-arm64.tar.gz tok-0.2.0-macos-arm64
sha256sum tok-0.2.0-macos-*.tar.gz   # -> Homebrew formula + SHA256SUMS
```

## Homebrew

`tok.rb` is a **draft** formula: placeholder URL and placeholder
`sha256` (TODO), version `0.2.0`. It installs `tokc.py` plus a
`tokc` wrapper and the docs/examples, and depends on Python 3.
Before publishing (own tap first; homebrew-core has notability
rules this would not meet yet):

1. Publish real tarballs at stable release URLs and fill in the
   real `url`/`sha256` per architecture (never ship placeholders).
2. `brew audit --strict tok`, `brew install --build-from-source`,
   and `brew test tok` on real Intel + Apple Silicon Macs.
3. Decide the bottle story (prebuilt bottles vs source-only) and
   the signing/notarisation story for any native binaries.
