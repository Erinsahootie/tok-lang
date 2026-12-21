#!/bin/sh
# Build every Tok release package into dist/ - ONE `tok` package
# with the whole family: tokc compiler, all 25 tok-tools, MCP
# (28 tools),
# native tok-ide (X11), web IDE static files,
# examples, spec, books, man page.
#
#   packaging/build-packages.sh [version]     # default: ../VERSION
# The family version lives in VERSION (single source of truth);
# an explicit argument must match it, so packages cannot drift.
#
# Produces:
#   tok_<ver>-1_amd64.deb                 Debian/Ubuntu
#   tok-<ver>-1.x86_64.rpm                Fedora/RHEL, openSUSE/SUSE
#   tok-<ver>-1-x86_64.pkg.tar.zst        Arch Linux
#   tok-<ver>.tar.gz                      source tarball (family)
#   tok-<ver>-x86_64-linux.tar.gz         binary tarball (family)
#   SHA256SUMS
#
# Needs sibling checkouts (or the family source tarball layout):
#   ../tok-tools  ../tok-native-ide  ../tok-web-ide
# Override with TOK_TOOLS_SRC / TOK_NATIVE_IDE_SRC / TOK_WEB_IDE_SRC.
# deb/rpm/arch are built with nfpm (packaging/nfpm.yaml); if nfpm
# is not on PATH it is installed with pip into a scratch dir (the
# PyPI wheel ships the static Go binary). NFPM=/path overrides.
# Native definitions: packaging/debian, packaging/rpm/tok.spec,
# packaging/arch/PKGBUILD.
# Native binaries (tools, IDE, self-hosted tokc) are compiled from
# Tok sources with tokc.py + clang; tok-ide links libX11.
set -eu
cd "$(dirname "$0")/.."
version=$(tr -d " \t\r\n" < VERSION)
if [ $# -ge 1 ] && [ "$1" != "$version" ]; then
  echo "version argument $1 does not match VERSION ($version)" >&2
  exit 1
fi
echo "building tok $version (from VERSION)"
dist=dist
work=$(mktemp -d)
stage=packaging/.stage
cleanup() { rm -rf "$work" "$stage"; }
trap cleanup EXIT
mkdir -p "$dist"
# drop artifacts from older versions so dist/ is one release
find "$dist" -maxdepth 1 -type f ! -name "*$version*" -delete

tools_src=${TOK_TOOLS_SRC:-}
[ -n "$tools_src" ] || { [ -d tok-tools ] && tools_src=tok-tools || tools_src=../tok-tools; }
ide_src=${TOK_NATIVE_IDE_SRC:-}
[ -n "$ide_src" ] || { [ -d tok-native-ide ] && ide_src=tok-native-ide || ide_src=../tok-native-ide; }
web_src=${TOK_WEB_IDE_SRC:-}
[ -n "$web_src" ] || { [ -d tok-web-ide ] && web_src=tok-web-ide || web_src=../tok-web-ide; }
for d in "$tools_src" "$ide_src" "$web_src"; do
  [ -d "$d" ] || { echo "missing sibling checkout: $d" >&2; exit 1; }
done
echo "family sources: $tools_src $ide_src $web_src"

nfpm=${NFPM:-$(command -v nfpm || true)}
if [ -z "$nfpm" ]; then
  echo "nfpm not found; installing via pip into $work/nfpm-pkg"
  python3 -m pip install --quiet --target "$work/nfpm-pkg" nfpm
  nfpm="$work/nfpm-pkg/bin/nfpm"
fi
echo "using $nfpm"

# --- compile native family binaries (x86-64) ---
mkdir -p "$work/bin"
compile() { # src.tok out [extra tokc args...]
  src=$1; out=$2; shift 2
  python3 tokc.py "$src" --target x86_64 --elf "$@" -o "$work/bin/$out" >/dev/null
  mv "$work/bin/$out.elf" "$work/bin/$out"
  chmod 0755 "$work/bin/$out"
}
compile tokc.tok tokc-native
TOOLS="pack:tokpack index:tokindex digest:tokdigest patch:tokpatch proof:tokproof brief:tokbrief diag:tokdiag janitor:tokjanitor loop:tokloop web:tokweb fmt:tokfmt lint:toklint deps:tokdeps bench:tokbench doc:tokdoc semdiff:toksemdiff json:tokjson pin:tokpin dedup:tokdedup read:tokread skel:tokskel slice:tokslice grep:tokgrep count:tokcount state:tokstate"
for pair in $TOOLS; do
  compile "$tools_src/${pair%%:*}.tok" "${pair##*:}"
done
compile "$ide_src/ide.tok" tok-ide --link X11
tools_version=$(tr -d " \t\r\n" < "$tools_src/VERSION")
for pair in $TOOLS; do
  b=${pair##*:}
  "$work/bin/$b" --selftest >/dev/null || {
    echo "selftest failed: $b" >&2; exit 1; }
  got=$("$work/bin/$b" --version)
  [ "$got" = "$b $tools_version" ] || {
    echo "version mismatch: $b reports '$got', tok-tools VERSION is $tools_version" >&2; exit 1; }
done
"$work/bin/tok-ide" --selftest >/dev/null || {
  echo "selftest failed: tok-ide" >&2; exit 1; }
got=$("$work/bin/tok-ide" --version)
[ "$got" = "tok-ide $version" ] || {
  echo "version mismatch: tok-ide reports '$got', VERSION is $version" >&2; exit 1; }
echo "native binaries built + selftests passed"

# --- stage installed tree (shared by nfpm + binary tarball) ---
# stage_tree <root>: <root>/bin, <root>/share/...
stage_tree() {
  root=$1
  mkdir -p "$root/bin" "$root/share/tok/tools" "$root/share/tok/mcp" \
           "$root/share/tok/web-ide" "$root/share/tok/book" \
           "$root/share/doc/tok/examples" "$root/share/doc/tok/book" \
           "$root/share/man/man1"
  install -m 0755 tokc.py "$root/bin/tokc"
  for pair in $TOOLS; do
    install -m 0755 "$work/bin/${pair##*:}" "$root/bin/"
  done
  install -m 0755 "$work/bin/tok-ide" "$root/bin/"
  install -m 0755 packaging/tok-mcp.sh "$root/bin/tok-mcp"
  # MCP server expects TOK_LANG_DIR/tokc.py + book/Tok-for-AI.md
  install -m 0644 VERSION "$root/share/tok/VERSION"
  install -m 0644 tokc.py "$root/share/tok/tokc.py"
  install -m 0644 tokc.tok "$root/share/tok/tokc.tok"
  install -m 0644 book/Tok-for-AI.md "$root/share/tok/book/"
  for pair in $TOOLS; do
    cp "$tools_src/${pair%%:*}.tok" "$root/share/tok/tools/"
  done
  cp "$ide_src/ide.tok" "$root/share/tok/"
  install -m 0644 "$tools_src/mcp/tok_mcp_server.py" \
                  "$tools_src/mcp/README.md" "$root/share/tok/mcp/"
  install -m 0644 "$web_src/index.html" "$web_src/README.md" \
                  "$root/share/tok/web-ide/"
  cp examples/*.tok "$root/share/doc/tok/examples/"
  cp -R examples/modules "$root/share/doc/tok/examples/"
  cp book/*.md "$root/share/doc/tok/book/"
  cp README.md SPEC.md CHANGELOG.md LICENSE "$root/share/doc/tok/"
  for pair in $TOOLS; do
    cp "$tools_src/${pair##*:}.md" "$root/share/doc/tok/"
  done
  cp "$tools_src"/FOR-AI.md "$root/share/doc/tok/"
  sed "s/@VERSION@/$version/g" packaging/tokc.1 \
    > "$root/share/man/man1/tokc.1"
  # normalise modes: workspace group perms must not leak into pkgs
  find "$root" -type d -exec chmod 0755 {} +
  find "$root" -type f -exec chmod 0644 {} +
  chmod 0755 "$root"/bin/*
}
rm -rf "$stage"
stage_tree "$stage/usr"

# --- distro packages ---
sed -e "s/@VERSION@/$version/g" \
    -e "s|changelog: ./packaging/changelog.yml|changelog: $work/changelog.yml|" \
    packaging/nfpm.yaml > "$work/nfpm.yaml"
sed "s/@VERSION@/$version/g" packaging/changelog.yml > "$work/changelog.yml"
for packager in deb rpm archlinux; do
  "$nfpm" package -f "$work/nfpm.yaml" -p "$packager" -t "$dist/"
done

# --- source tarball: family sources, no build artifacts ---
src="tok-$version"
mkdir -p "$work/$src"
cp -R VERSION tokc.py tokc.tok examples tests book wiki packaging \
      README.md SPEC.md CHANGELOG.md CONTRIBUTING.md LICENSE \
      AGENTS.md llms.txt .github "$work/$src/"
for pair in "$tools_src:tok-tools" "$ide_src:tok-native-ide" \
            "$web_src:tok-web-ide"; do
  from=${pair%%:*}; to=${pair##*:}
  mkdir -p "$work/$src/$to"
  cp -R "$from"/. "$work/$src/$to/"
done
# strip binaries/artifacts from vendored siblings
for pair in $TOOLS; do
  rm -f "$work/$src/tok-tools/${pair##*:}"
done
rm -f "$work/$src/tok-native-ide/tok-ide" \
      "$work/$src/tok-native-ide/screenshot.png"
find "$work/$src" -name '__pycache__' -type d -prune -exec rm -rf {} +
find "$work/$src" \( -name '*.pyc' -o -name '*.elf' -o -name '*.o' \
  -o -name '*.s' -o -name '.stage' \) -exec rm -rf {} + 2>/dev/null || true
tar -czf "$dist/$src.tar.gz" -C "$work" "$src"

# --- binary tarball: whole family, native tokc included ---
bin="tok-$version-x86_64-linux"
mkdir -p "$work/$bin"
stage_tree "$work/$bin"
# binary tarball tokc = self-hosted native + wrapper (no Python);
# distro packages use tokc.py as /usr/bin/tokc.
install -m 0755 "$work/bin/tokc-native" "$work/$bin/bin/tokc-native"
install -m 0755 packaging/tokc-wrapper.sh "$work/$bin/bin/tokc"
install -m 0755 packaging/install.sh "$work/$bin/install.sh"
cat > "$work/$bin/README.txt" <<TXT
Tok $version - x86-64 Linux binary tarball (whole family)

  bin/tokc       self-hosted Tok compiler (native) + --elf wrapper
  bin/tokpack    context packer for AI readers
  bin/tokindex   codebase indexer (def/refs/callers/blast)
  bin/tokdigest  log digester (never drops a distinct error)
  bin/tokpatch   anchored patcher (all-or-nothing, refuses on drift)
  bin/tokproof   proof receipts (run a command, get a tiny receipt)
  bin/tokbrief   repo brief generator (llms.txt/AGENTS.md in budget)
  bin/tokdiag    diagnostics (log -> tiny structured JSON)
  bin/tokjanitor context janitor (read-only disk/cache survey)
  bin/tokloop    attempt ledger / loop breaker (STOP at 3 repeats)
  bin/tokweb     webpage HTML -> clean markdown
  bin/tokfmt/toklint/tokdeps/tokbench/tokdoc/toksemdiff
               formatter, linter, deps, bench, doc, semantic diff
  bin/tokjson/tokpin/tokdedup
               JSON columnariser, cache-prefix pin, dedup tombstones
  bin/tokread/tokskel/tokslice/tokgrep/tokcount/tokstate
               re-read guard, skeletons, slice, grep, count, state
  bin/tok-mcp    MCP server exposing the tools to other AIs (28 tools)
  bin/tok-ide    native IDE written in Tok (X11/XWayland)
  share/tok/web-ide/index.html   web IDE, open in a browser

Try it:
  bin/tokc share/doc/tok/examples/hello.tok --target x86_64 --elf -o hello
  ./hello.elf
  bin/tokpack . --budget 4000 --query "arena reset"

Install system-wide or per-user:
  sudo ./install.sh                 # /usr/local
  PREFIX=\$HOME/.local ./install.sh  # per-user

Needs: libX11 + curl (tok-ide), python3 (tok-mcp). Assembly-only
tokc needs no clang/linker; --elf needs clang + ld (x86-64) or
clang + ld.lld (RISC-V).
TXT
tar -czf "$dist/$bin.tar.gz" -C "$work" "$bin"

(cd "$dist" && sha256sum tok_* tok-*.tar.gz tok-*.rpm \
  tok-*.pkg.tar.zst > SHA256SUMS)
echo "built in $dist/:"
ls -lh "$dist"
cat "$dist/SHA256SUMS"
