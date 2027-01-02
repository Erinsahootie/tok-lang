#!/bin/sh
# Build a macOS tarball: tok-<ver>-macos-<arch>.tar.gz
#   packaging/build-macos.sh <x86_64|arm64> [outdir]  # default dist/
# Version comes from ../VERSION (single source of truth).
#
# On a Mac runner clang assembles+links Tok's .s against
# libSystem with -arch <arch>, then ad-hoc codesign. Both CI
# legs run on macos-15-intel: x86_64 native (smoke-RUN there,
# real-Mac proof), arm64 CROSS-built on Intel (macos-15 arm64
# runners cancelled 3x for capacity, runs #4-#6; chosen approach:
# cross-build over waiting). arm64 binaries are verified
# (file/lipo arch, codesign --verify, version strings) but NOT
# executed in CI - no Apple Silicon proof yet. codesign ad-hoc
# signing is arch-independent, and ld64 also ad-hoc signs arm64
# output at link time, so the cross-built binaries carry the
# signature arm64 macOS requires to run at all. Cross-builds
# from Linux via tokc.py's ld64.lld + generated libSystem.tbd
# route remain for content simulation.
#
# Contents: bin/tokc + all 25 tools, tokc.py, web IDE
# files, examples, books, wiki, docs, VERSION.
# NOT included: tok-ide (X11; no macOS port). arm64 caveat: the
# arm64 tokc binary is compiled from tokc.tok by tokc.py's arm64
# codegen, but tokc.tok itself does not emit arm64 yet - use
# tokc.py for --target arm64-macos. Variadic extern fn is
# unsupported on arm64-macos.
#
# Tool sources read Linux struct layouts (dirent d_type@18/
# d_name@19, stat st_mode@24/st_size@48). macOS differs
# (d_type@20/d_name@21, st_mode@4, st_size@96, both arches;
# d_reclen@16 on both), and CLOCK_MONOTONIC is 6, not 1, so
# this script builds from offset-patched COPIES and fails loudly
# if a patch does not apply (checked both ways: Linux offsets
# gone AND macOS offsets present). The compiler emits the
# $INODE64 symbol spellings for the stat/dirent family on
# x86_64-macos (plain names are the legacy 32-bit-inode
# variants there; arm64 uses plain names). The proper fix is a
# target-aware layout in the tools; until then the runner smoke
# test (which really walks a directory) is what proves the patch.
set -eu
cd "$(dirname "$0")/.."
arch=${1:?usage: build-macos.sh <x86_64|arm64> [outdir]}
case "$arch" in x86_64|arm64) ;; *) echo "bad arch $arch" >&2; exit 1;; esac
out=${2:-dist}
version=$(tr -d " \t\r\n" < VERSION)
tools_src=${TOK_TOOLS_SRC:-../tok-tools}
web_src=${TOK_WEB_IDE_SRC:-../tok-web-ide}
[ -d "$tools_src" ] || { echo "missing sibling checkout: $tools_src" >&2; exit 1; }
[ -d "$web_src" ] || { echo "missing sibling checkout: $web_src" >&2; exit 1; }
command -v python3 >/dev/null && command -v clang >/dev/null || {
  echo "need python3 and clang on PATH" >&2; exit 1; }
echo "building tok $version macos-$arch tarball"
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
stage="$work/tok-$version-macos-$arch"
mkdir -p "$stage/bin" "$work/src"

# offset-patched copies of the tool sources (see header)
for s in pack index digest patch proof brief diag janitor loop web fmt lint deps bench doc semdiff json pin dedup read skel slice grep count state; do
  sed -e 's/e + 18, ncopy/e + 20, ncopy/' \
      -e 's/reclen - 18/reclen - 20/' \
      -e 's/stat_field(st, 24, 4)/stat_field(st, 4, 4)/' \
      -e 's/stat_field(st, 48, 8)/stat_field(st, 96, 8)/' \
      -e 's/clock_gettime(1, addr(ts))/clock_gettime(6, addr(ts))/' \
      -e 's/st\[24 + i\]/st[4 + i]/' \
      -e 's/st\[48 + i\]/st[96 + i]/' \
      "$tools_src/$s.tok" > "$work/src/$s.tok"
done
# fail loudly on patch drift, both ways: Linux offsets gone...
if grep -l 'stat_field(st, 24, 4)\|stat_field(st, 48, 8)\|e + 18, ncopy\|reclen - 18\|clock_gettime(1,\|st\[24 + i\]\|st\[48 + i\]' \
     "$work"/src/*.tok >/dev/null; then
  echo "macOS offset patch did not apply cleanly" >&2; exit 1
fi
# ...and macOS offsets present where the walk/stat code lives
for s in pack index proof brief janitor grep; do
  grep -q 'e + 20, ncopy' "$work/src/$s.tok" && \
  grep -q 'reclen - 20' "$work/src/$s.tok" || {
    echo "macOS dirent patch missing in $s.tok" >&2; exit 1; }
done
for s in pack index proof brief patch janitor grep; do
  grep -q 'stat_field(st, 4, 4)' "$work/src/$s.tok" && \
  grep -q 'stat_field(st, 96, 8)' "$work/src/$s.tok" || {
    echo "macOS stat patch missing in $s.tok" >&2; exit 1; }
done
grep -q 'clock_gettime(6, addr(ts))' "$work/src/proof.tok" || {
  echo "macOS clock patch missing in proof.tok" >&2; exit 1; }
grep -q 'clock_gettime(6, addr(ts))' "$work/src/bench.tok" || {
  echo "macOS clock patch missing in bench.tok" >&2; exit 1; }
grep -q 'st\[4 + i\]' "$work/src/read.tok" && \
grep -q 'st\[96 + i\]' "$work/src/read.tok" || {
  echo "macOS stat patch missing in read.tok" >&2; exit 1; }

build_bin() { # src.tok name
  if [ "$(uname -s)" = "Darwin" ]; then
    python3 tokc.py "$1" --target "$arch-macos" -o "$work/$2.s" >/dev/null
    # -arch is load-bearing for the arm64-on-Intel cross leg:
    # without it clang targets the host (x86_64) and rejects
    # arm64 assembly.
    clang -arch "$arch" "$work/$2.s" -o "$stage/bin/$2"
    # ad-hoc sign: required to run arm64 at all; x86_64 harmless.
    # Signing works cross-arch on an Intel host (ld64 also
    # ad-hoc signs arm64 at link time). This is NOT Developer ID
    # signing/notarisation - downloads will still hit Gatekeeper
    # quarantine (see README-MACOS). Verify so a silent unsigned
    # arm64 binary can never ship.
    codesign -s - --force "$stage/bin/$2"
    codesign --verify --strict "$stage/bin/$2"
  else
    python3 tokc.py "$1" --target "$arch-macos" --exe \
      -o "$work/$2" >/dev/null
    cp "$work/$2" "$stage/bin/$2"
  fi
  chmod 0755 "$stage/bin/$2"
  echo "built bin/$2"
}
build_bin tokc.tok tokc
for pair in pack:tokpack index:tokindex digest:tokdigest \
    patch:tokpatch proof:tokproof brief:tokbrief diag:tokdiag \
    janitor:tokjanitor loop:tokloop web:tokweb fmt:tokfmt \
    lint:toklint deps:tokdeps bench:tokbench doc:tokdoc \
    semdiff:toksemdiff json:tokjson pin:tokpin dedup:tokdedup \
    read:tokread skel:tokskel slice:tokslice grep:tokgrep \
    count:tokcount state:tokstate; do
  build_bin "$work/src/${pair%%:*}.tok" "${pair##*:}"
done
# tok-ide: excluded (X11).

cross_note=""
[ "$arch" = arm64 ] && cross_note="Cross-built on an Intel CI runner and verified (arch, signature,
version strings) but not smoke-run on Apple Silicon in CI yet;
the arm64 tokc binary cannot itself emit arm64 - use tokc.py
for --target arm64-macos."
cp tokc.py VERSION SPEC.md README.md LICENSE AGENTS.md llms.txt \
   CHANGELOG.md "$stage/"
cp -r examples book wiki "$stage/"
mkdir -p "$stage/web-ide"
cp "$web_src/index.html" "$stage/web-ide/" 2>/dev/null || true
cat > "$stage/README-MACOS.txt" <<EOF
Tok $version for macOS $arch (ad-hoc signed only, NOT notarised).
$cross_note
Gatekeeper will quarantine a downloaded tarball: either
right-click the binary and choose Open the first time, or run
  xattr -dr com.apple.quarantine tok-$version-macos-$arch
Verify the tarball against SHA256SUMS from the release page.

  ./bin/tokc --version
  ./bin/tokc examples/hello.tok --target $arch-macos -o hello.s
  clang hello.s -o hello && ./hello
  ./bin/tokpack . --budget 4000 --query "arena reset"

Included: tokc + all 25 tools, tokc.py, web IDE
(web-ide/index.html), examples, books. Not included: tok-ide
(X11). Python 3 runs tokc.py; Xcode command-line tools provide
clang for assembling --exe output.
EOF
tarball="$out/tok-$version-macos-$arch.tar.gz"
rm -f "$tarball"
tar czf "$tarball" -C "$work" "tok-$version-macos-$arch"
ls -l "$tarball"
