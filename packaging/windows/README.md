# Tok for Windows — packaging

> The release workflow builds `tok-<ver>-windows-x86_64.zip`
> with `../build-windows.sh` on windows-latest and smoke-RUNS it
> there (tokc/tools --version + --selftest, directory walking,
> compile+run hello.exe) - that runner run is the real-Windows
> proof. Native `tokc.exe` + seven tools (tokproof excluded:
> fork/execvp process model; tok-ide excluded: X11), linked
> kernel32-only via `posix-shim.c` (msvcrt.dll does not export
> opendir/readdir/lstat/...). Still draft: winget submission
> and code signing (unsigned = SmartScreen warnings).

## Proposed zip layout

`tok-0.2.0-windows-x86_64.zip` (version from `../../VERSION`):

```
tok-0.2.0-windows-x86_64/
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

# 2. stage the zip layout above into tok-0.2.0-windows-x86_64/
#    (tokc.py, tokc.cmd wrapper, examples/, book/, wiki/, docs)

# 3. zip + checksum
zip -r tok-0.2.0-windows-x86_64.zip tok-0.2.0-windows-x86_64
sha256sum tok-0.2.0-windows-x86_64.zip   # -> winget manifest + SHA256SUMS
```

## winget

`winget/Erinsahootie.Tok.yaml` is a **draft** singleton manifest:
version `0.2.0` (from `VERSION`), placeholder download URL, and a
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
