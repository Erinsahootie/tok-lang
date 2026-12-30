# Tok for Windows — packaging

> The release workflow builds `tok-<ver>-windows-x86_64.zip`
> with `../build-windows.sh` on windows-latest and smoke-RUNS it
> there (tokc/tools --version + --selftest, directory walking,
> compile+run hello.exe) - that runner run is the real-Windows
> proof. Native `tokc.exe` + 23 of the 25 tools (tokproof and
> tokbench excluded: fork/execvp process model; tok-ide
> excluded: X11), linked
> kernel32-only via `posix-shim.c` (msvcrt.dll does not export
> opendir/readdir/lstat/...). Still draft: winget submission
> and code signing (unsigned = SmartScreen warnings).

## Proposed zip layout

`tok-0.3.0-windows-x86_64.zip` (version from `../../VERSION`):

```
tok-0.3.0-windows-x86_64/
  tokc.exe + 23 tool .exes native compiler + tools (see header)
  tokc.py                  compiler (needs Python 3 on PATH)
  tokc.cmd                 wrapper: python "%~dp0tokc.py" %*
  examples/                hello.tok, fib.tok, ...
  book/                    Programming-in-Tok.md, Tok-for-AI.md
  wiki/                    short docs
  SPEC.md  README.md  LICENSE  AGENTS.md  llms.txt
```

Not in the Windows zip: `tokproof` and `tokbench` (POSIX
process model, Windows port pending), `tok-mcp`, and `tok-ide`
(X11-based; no Windows port). Saying so in the release notes
beats shipping untested binaries.

Requirements on the Windows machine:

- Python 3 (runs `tokc.py`; assembly-only mode needs nothing else)
- clang + lld-link to assemble/link `--exe` output. MSVC's `ml64`
  does **not** accept Tok's GAS Intel-syntax `.s` — do not suggest
  it in install docs.
- An unsigned `.exe` (Tok's own output, and any future installer)
  may trigger SmartScreen; code signing is an open TODO.

## Build steps (scripted: `../build-windows.sh`)

The release workflow runs `bash packaging/build-windows.sh dist`
on windows-latest and smoke-runs the zip there; the same script
cross-builds from Linux (clang + lld-link + llvm-dlltool):

```sh
# 1. sanity: cross-build hello and (once possible) run it on Windows
python3 tokc.py examples/hello.tok --target x86_64-windows --exe -o hello
#    -> hello.exe (PE32+, Win32 console/file I/O, no CRT, custom entry)
#    copy hello.exe to a real Windows machine and run it there.

# 2. stage the zip layout above into tok-0.3.0-windows-x86_64/
#    (tokc.py, tokc.cmd wrapper, examples/, book/, wiki/, docs)

# 3. zip + checksum
zip -r tok-0.3.0-windows-x86_64.zip tok-0.3.0-windows-x86_64
sha256sum tok-0.3.0-windows-x86_64.zip   # -> winget manifest + SHA256SUMS
```

## winget

`winget/Erinsahootie.Tok.yaml` is a **draft** singleton manifest:
version `0.3.0` (from `VERSION`), release URL and
`InstallerSha256` (checked against the release `SHA256SUMS`),
portable aliases for `tokc.exe` + the tools in the zip
(23 tools in the current zip; the draft manifest below still
lists the v0.2.0 asset's nine until the 0.3.0 release exists).
Before any submission to microsoft/winget-pkgs:

1. Split/convert to the multi-file manifest layout winget-pkgs
   currently requires (version / installer / locale files), e.g.
   with `wingetcreate`, and validate with `winget validate`.
2. Test `winget install --manifest ...` on a real Windows machine.
3. Decide on code signing (unsigned downloads may trigger
   SmartScreen); `tokc.exe` is native, Python 3 is only needed
   for `tokc.py`/`tokc.cmd`.

Publisher: Erin / Erinsahootie. Package identifier (proposed):
`Erinsahootie.Tok`.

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
tok-ui are not in the Windows zip yet; tok-tools are (23/25).
