# Tok v0.1.0 — first packaged release

> Note (added after 0.1.0, draft): Windows/macOS compiler targets
> now exist as cross-built code, but the 0.1.0 packages below
> predate them and were not rebuilt; see the drafts in
> `packaging/windows/` and `packaging/macos/`.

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

- **`tokc`** — the compiler (structs, enums, exhaustive `match`,
  `extern fn` C interop, arena mark/reset, defined wrapping
  overflow, bounds/div-zero traps)
- **`tokpack` / `tokindex` / `tokdigest`** — AI context tools
  written in Tok (pack a repo under a token budget, blast radius
  of a symbol, digest a log without dropping a distinct error)
- **`tokpatch` / `tokproof` / `tokbrief`** — AI work tools
  written in Tok (anchored all-or-nothing patches that refuse on
  drift, proof receipts tying a test run to its exact tree, repo
  briefs — llms.txt/AGENTS.md — inside a token budget)
- **`tok-mcp`** — MCP server exposing the tools and compiler to
  other AIs (9 tools: tokpack, tokindex, tokdigest, tokpatch,
  tokproof, tokbrief, tok_compile, tok_run, tok_reference)
- **`tok-ide`** — native IDE written in Tok (X11/XWayland)
- **Web IDE** — static files at `/usr/share/tok/web-ide/index.html`
- Examples, SPEC.md, both books (Programming in Tok; Tok for AI),
  man page (`man tokc`)

## Install

Debian / Ubuntu:

```sh
sudo apt install ./tok_0.1.0-1_amd64.deb
```

Fedora / RHEL:

```sh
sudo dnf install ./tok-0.1.0-1.x86_64.rpm
```

openSUSE / SUSE:

```sh
sudo zypper install --allow-unsigned-rpm ./tok-0.1.0-1.x86_64.rpm
```

Arch Linux:

```sh
sudo pacman -U ./tok-0.1.0-1-x86_64.pkg.tar.zst
```

Any x86-64 Linux (binary tarball, native self-hosted tokc):

```sh
tar xzf tok-0.1.0-x86_64-linux.tar.gz
cd tok-0.1.0-x86_64-linux && sudo ./install.sh   # or PREFIX=$HOME/.local
```

Source: `tok-0.1.0.tar.gz` (whole family; `packaging/build-packages.sh`
rebuilds every package from it).

Verify downloads against `SHA256SUMS`:
`sha256sum -c SHA256SUMS`

Dependencies: python3, libX11, curl (declared by the packages);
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
Binary tarball: remove `tokc tokc-native tokpack tokindex
tokdigest tokpatch tokproof tokbrief tok-ide tok-mcp` from
`$PREFIX/bin` and
`$PREFIX/share/tok`, `$PREFIX/share/doc/tok`.

MIT licence. Packages are unsigned (no signing key yet) — your
package manager may warn; the SHA256SUMS file is the integrity
check for this release.
