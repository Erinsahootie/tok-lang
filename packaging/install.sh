#!/bin/sh
# Install the Tok binary tarball (whole family). Usage:
#   ./install.sh              # /usr/local (may need sudo)
#   PREFIX=$HOME/.local ./install.sh
#   DESTDIR=/tmp/stage PREFIX=/usr ./install.sh   # packaging
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
prefix=${PREFIX:-/usr/local}
dest=${DESTDIR:-}$prefix
mkdir -p "$dest/bin" "$dest/share" "$dest/share/man/man1"
install -m 0755 "$here/bin/tokc" "$here/bin/tokc-native" \
  "$here/bin/tokpack" "$here/bin/tokindex" "$here/bin/tokdigest" \
  "$here/bin/tokpatch" "$here/bin/tokproof" "$here/bin/tokbrief" \
  "$here/bin/tokdiag" "$here/bin/tokjanitor" "$here/bin/tokloop" "$here/bin/tokweb" \
  "$here/bin/tok-ide" "$here/bin/tok-mcp" "$dest/bin/"
cp -R "$here/share/tok" "$here/share/doc" "$dest/share/"
install -m 0644 "$here/share/man/man1/tokc.1" "$dest/share/man/man1/"
ver=$(cat "$here/share/tok/VERSION" 2>/dev/null || echo unknown)
echo "installed tok $ver family to $dest/bin (tokc tokpack tokindex tokdigest tokpatch tokproof tokbrief tokdiag tokjanitor tokloop tokweb tok-ide tok-mcp)"
echo "examples: $dest/share/doc/tok/examples"
echo "web IDE:  $dest/share/tok/web-ide/index.html"
case ":$PATH:" in
  *":$prefix/bin:"*) ;;
  *) echo "note: $prefix/bin is not on your PATH" ;;
esac
