# Tok for Windows — packaging DRAFT

> **DRAFT — nothing here is built, released, or proven on Windows
> yet.** The `dist/` 0.1.0 packages predate Windows/macOS target
> support and were **not** rebuilt for it. There is no Windows zip,
> no winget submission, and no code signing yet. The
> `x86_64-windows` compiler target itself is implemented in both
> `tokc.py` and `tokc.tok` and cross-assembled + linked in the
> Linux sandbox (clang + lld-link), but it has **not yet run on
> real Windows** (no Wine in the sandbox). First step before any
> of this ships: run a cross-built `hello.exe` on real Windows.

## Proposed zip layout

`tok-0.1.0-windows-x86_64.zip` (version is a placeholder):

```
tok-0.1.0-windows-x86_64/
  tokc.py                  compiler (needs Python 3 on PATH)
  tokc.cmd                 wrapper: python "%~dp0tokc.py" %*
  examples/                hello.tok, fib.tok, ...
  book/                    Programming-in-Tok.md, Tok-for-AI.md
  wiki/                    short docs
  SPEC.md  README.md  LICENSE  AGENTS.md  llms.txt
```

Not in the first Windows zip (until each is built *and run* on
Windows): the native family tools (`tokpack`, `tokindex`, …),
`tok-mcp`, and `tok-ide` (X11-based; no Windows port). Saying so
in the release notes beats shipping untested binaries.

Requirements on the Windows machine:

- Python 3 (runs `tokc.py`; assembly-only mode needs nothing else)
- clang + lld-link to assemble/link `--exe` output. MSVC's `ml64`
  does **not** accept Tok's GAS Intel-syntax `.s` — do not suggest
  it in install docs.
- An unsigned `.exe` (Tok's own output, and any future installer)
  may trigger SmartScreen; code signing is an open TODO.

## Build steps (proposed, not yet scripted)

Cross-build from Linux; do not add this to
`packaging/build-packages.sh` until the Windows run is proven:

```sh
# 1. sanity: cross-build hello and (once possible) run it on Windows
python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello
#    -> hello.exe (PE32+, Win32 console/file I/O, no CRT, custom entry)
#    copy hello.exe to a real Windows machine and run it there.

# 2. stage the zip layout above into tok-0.1.0-windows-x86_64/
#    (tokc.py, tokc.cmd wrapper, examples/, book/, wiki/, docs)

# 3. zip + checksum
zip -r tok-0.1.0-windows-x86_64.zip tok-0.1.0-windows-x86_64
sha256sum tok-0.1.0-windows-x86_64.zip   # -> winget manifest + SHA256SUMS
```

## winget

`winget/Erinsahootie.Tok.yaml` is a **draft** singleton manifest:
placeholder version `0.1.0`, placeholder download URL, and a
placeholder `InstallerSha256` clearly marked TODO. Before any
submission to microsoft/winget-pkgs:

1. Publish a real zip at a stable release URL and fill in the real
   SHA256 (never submit the placeholder).
2. Split/convert to the multi-file manifest layout winget-pkgs
   currently requires (version / installer / locale files), e.g.
   with `wingetcreate`, and validate with `winget validate`.
3. Test `winget install --manifest ...` on a real Windows machine.
4. Decide on code signing (unsigned downloads may trigger
   SmartScreen) and on whether the package declares a Python 3
   dependency or bundles a native `tokc.exe` later.

Publisher: Erin / Erinsahootie. Package identifier (proposed):
`Erinsahootie.Tok`.
