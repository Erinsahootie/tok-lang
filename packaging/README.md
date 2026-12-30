# Tok packaging

One `tok` package (v0.3.0), whole family: `tokc` compiler,
all 25 tok-tools, `tok-mcp` MCP server (28 tools),
native `tok-ide` (X11),
web IDE static files
(`/usr/share/tok/web-ide`), examples, spec, both books, man page.

## Build everything

Needs sibling checkouts `../tok-tools`, `../tok-native-ide`,
`../tok-web-ide` (or the family source tarball, which vendors
them), Python 3, clang, libX11 headers/runtime for the IDE link.

```sh
packaging/build-packages.sh          # version read from ../VERSION
ls dist/
```

Produces in `dist/`:

| Artifact | For |
|---|---|
| `tok_0.3.0-1_amd64.deb` | Debian / Ubuntu |
| `tok-0.3.0-1.x86_64.rpm` | Fedora / RHEL, openSUSE / SUSE |
| `tok-0.3.0-1-x86_64.pkg.tar.zst` | Arch Linux |
| `tok-0.3.0.tar.gz` | source (whole family) |
| `tok-0.3.0-x86_64-linux.tar.gz` | binary tarball + `install.sh` |
| `SHA256SUMS` | checksums for all of the above |

deb/rpm/arch come from one nfpm config (`nfpm.yaml`); the build
script compiles the native family binaries from Tok sources,
stages the installed tree, and runs each binary's `--selftest`
before packaging. If `nfpm` is not on PATH it is pip-installed
into a scratch dir (PyPI wheel = static Go binary).

Native definitions, for building without nfpm or for distro
submission: `debian/` (copy to `./debian`, `dpkg-buildpackage`),
`rpm/tok.spec` (one spec, Fedora + openSUSE notes inside),
`arch/PKGBUILD` + `.SRCINFO` (AUR-style; fill `sha256sums` from
the release SHA256SUMS once assets exist).

## Install / uninstall

See `RELEASE_NOTES.md` for exact per-distro commands. Short form:

```sh
sudo apt install ./tok_0.3.0-1_amd64.deb          # Debian/Ubuntu
sudo dnf install ./tok-0.3.0-1.x86_64.rpm         # Fedora/RHEL
sudo zypper install --allow-unsigned-rpm ./tok-0.3.0-1.x86_64.rpm
sudo pacman -U ./tok-0.3.0-1-x86_64.pkg.tar.zst   # Arch
tar xzf tok-0.3.0-x86_64-linux.tar.gz && cd tok-0.3.0-x86_64-linux \
  && sudo ./install.sh                            # anywhere x86-64
```

Dependencies (declared): python3, libX11 runtime, curl; clang
+ lld recommended for `tokc --elf`. The .rpm declares the X11
dep as the `libX11.so.6()(64bit)` soname, not a package name,
because Fedora calls that package `libX11` and openSUSE calls
it `libX11-6` - the soname is what both provide, so one rpm
installs on both. Uninstall with your package
manager's remove command (`apt remove tok`, etc.).

Native binaries make distro packages x86-64 only. The source
tarball is architecture-independent (tokc.py runs anywhere
Python 3 does; tools/IDE compile from Tok sources).

## Windows / macOS

Windows zip and macOS x86_64/arm64 tarballs (v0.3.0), built
by the
release workflow. Windows + macOS x86-64 smoke-ran natively on
GitHub's Windows/Intel-macOS runners; the arm64 tarball was
cross-built on the Intel runner and verified (file/lipo, ad-hoc
signature, version) but not executed. Unsigned (Windows) /
ad-hoc signed, not notarised (macOS). `windows/` and `macos/`
hold draft winget/Homebrew manifests filled with the real
release URLs/checksums (unsubmitted — see their READMEs;
refresh per release).

## Releasing

`.github/workflows/release.yml`: the version comes from
`VERSION` (a pushed `v*` tag must match it). Actions checks out
the four family repos, builds all packages, verifies real
installs on Ubuntu/Fedora/openSUSE/Arch containers, then creates
the GitHub Release with assets + SHA256SUMS using
`RELEASE_NOTES.md`. `workflow_dispatch` does the same and creates
the `v<VERSION>` tag itself. Packages are unsigned for now.

---

**Tok's main selling features:** **saving tokens** (fewest tokens,
one way to do each thing, nothing implicit, no undefined
behaviour); **tok-tools** (25 token-saving AI tools written in Tok
+ a 28-tool MCP server — context packing, indexing, digesting,
patching, proof receipts); **tok-ui** (token-lean UI framework in
Tok — one source to HTML+CSS, native scene, and a draw list every
host paints the same way); and **promises** (new: math proofing
for security — `promise`/`ensures`/`invariant` clauses proved before the code
runs, compile-time only, zero runtime cost; phases 1-4 landed in
both compilers in the repo, `--prove` proves before codegen).
See `README.md` and `docs/PROOF.md`. Note: promises phases 1-4 and
tok-ui are family pieces not yet in this package; tok-tools are.
