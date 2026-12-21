#!/bin/sh
# Build the Windows x86-64 zip: tok-<ver>-windows-x86_64.zip
#   packaging/build-windows.sh [outdir]     # default: dist/
# Version comes from ../VERSION (single source of truth).
#
# Runs on a Windows runner (Git Bash) or cross-builds from Linux;
# either way it needs python3, clang, lld-link and llvm-dlltool
# (the LLVM suite). The CI smoke step then RUNS the .exes on
# windows-latest - that run is the first real-Windows proof.
#
# Contents: native tokc.exe (compiled from tokc.tok) + 23 of the
# 25 tok-tools as .exe (compiled from Tok, linked with
# windows/posix-shim.c because msvcrt.dll does not export
# opendir/readdir/lstat/...), tokc.py, web IDE files, examples,
# books, wiki, docs, VERSION.
# NOT included, honestly: tokproof and tokbench (fork/execvp
# process model, no Windows port yet) and tok-ide (X11; no
# Windows port). The release notes say so.
set -eu
cd "$(dirname "$0")/.."
version=$(tr -d " \t\r\n" < VERSION)
out=${1:-dist}
tools_src=${TOK_TOOLS_SRC:-../tok-tools}
web_src=${TOK_WEB_IDE_SRC:-../tok-web-ide}
[ -d "$tools_src" ] || { echo "missing sibling checkout: $tools_src" >&2; exit 1; }
[ -d "$web_src" ] || { echo "missing sibling checkout: $web_src" >&2; exit 1; }
for t in python3 clang; do
  command -v "$t" >/dev/null || { echo "need $t on PATH" >&2; exit 1; }
done
# LLVM tools may carry a version suffix (lld-link-23 on Debian).
find_tool() {
  command -v "$1" 2>/dev/null && return
  for c in /usr/bin/"$1"-[0-9]* /usr/lib/llvm*/bin/"$1"; do
    [ -x "$c" ] && { echo "$c"; return; }
  done
  echo "need $1 on PATH" >&2; exit 1
}
LLD_LINK=$(find_tool lld-link)
DLLTOOL=$(find_tool llvm-dlltool)
echo "building tok $version windows-x86_64 zip"
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
stage="$work/tok-$version-windows-x86_64"
mkdir -p "$stage"

# kernel32 import lib generated from a .def, so no Windows SDK
# libpath is needed on the runner (or when cross-building).
cat > "$work/kernel32.def" <<'EOF'
LIBRARY kernel32.dll
EXPORTS
CloseHandle
CreateFileA
DeleteFileA
ExitProcess
FindClose
FindFirstFileA
FindNextFileA
GetCommandLineA
GetCurrentDirectoryA
GetEnvironmentVariableA
GetFileAttributesA
GetFileAttributesExA
GetFileSizeEx
GetProcessHeap
GetStdHandle
GetSystemTimeAsFileTime
GetCurrentProcessId
HeapAlloc
HeapFree
MoveFileExA
ReadFile
SetFileAttributesA
WriteFile
CreateDirectoryA
EOF
"$DLLTOOL" -m i386:x86-64 -d "$work/kernel32.def" -l "$work/kernel32.lib"
clang --target=x86_64-pc-windows-msvc -O2 -fno-builtin -c \
  packaging/windows/posix-shim.c -o "$work/posix-shim.obj"

# Git Bash / MSYS2 rewrites arguments that look like POSIX paths
# before a native Windows binary sees them, and it reads
# "/out:/tmp/.../tokc.exe" as a colon-separated path LIST:
# lld-link was handed 'C:\Program Files\Git\out;C:\Users\...\
# tokc.exe' and failed to open it. Defences, belt and braces:
#  - dash-form options (-entry: -subsystem: -out:), which
#    lld-link accepts on every platform; no argument starts
#    with '/', so there is no path-shaped option to rewrite.
#  - MSYS2_ARG_CONV_EXCL='*' + MSYS_NO_PATHCONV=1 on the
#    lld-link call only (Git Bash honours the second, MSYS2
#    the first), so no argument is rewritten at all...
#  - ...which means the file paths must already be
#    Windows-shaped: winpath() converts with cygpath -m
#    (C:/Users/...) when cygpath exists (Git Bash/MSYS2) and
#    passes through unchanged on Linux (cross-build).
# Audit of the other native-tool calls in this script
# (llvm-dlltool, both clang calls, python3): they pass only
# plain or relative paths and dash options, where MSYS
# conversion of /tmp/... to a Windows path is exactly what a
# native binary needs, so they are deliberately left alone.
# Setting the exclusion variables globally would break them.
winpath() {
  if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"
  else printf '%s\n' "$1"; fi
}
build_exe() { # src.tok name
  python3 tokc.py "$1" --target x86_64-windows -o "$work/$2.s" >/dev/null
  clang --target=x86_64-pc-windows-msvc -c "$work/$2.s" -o "$work/$2.obj"
  MSYS2_ARG_CONV_EXCL='*' MSYS_NO_PATHCONV=1 "$LLD_LINK" \
    -entry:tok_entry -subsystem:console \
    "-out:$(winpath "$stage/$2.exe")" \
    "$(winpath "$work/$2.obj")" \
    "$(winpath "$work/posix-shim.obj")" \
    "$(winpath "$work/kernel32.lib")"
  echo "built $2.exe"
}
build_exe tokc.tok tokc
for pair in pack:tokpack index:tokindex digest:tokdigest \
    patch:tokpatch brief:tokbrief diag:tokdiag \
    janitor:tokjanitor loop:tokloop web:tokweb fmt:tokfmt \
    lint:toklint deps:tokdeps doc:tokdoc semdiff:toksemdiff \
    json:tokjson pin:tokpin dedup:tokdedup read:tokread \
    skel:tokskel slice:tokslice grep:tokgrep count:tokcount \
    state:tokstate; do
  build_exe "$tools_src/${pair%%:*}.tok" "${pair##*:}"
done
# tokproof + tokbench: excluded (fork/execvp - see header).
# tok-ide: X11.

cp tokc.py VERSION SPEC.md README.md LICENSE AGENTS.md llms.txt \
   CHANGELOG.md "$stage/"
printf '@echo off\r\npython "%%~dp0tokc.py" %%*\r\n' > "$stage/tokc.cmd"
cp -r examples book wiki "$stage/"
mkdir -p "$stage/web-ide"
cp "$web_src/index.html" "$stage/web-ide/" 2>/dev/null || true
cat > "$stage/README-WINDOWS.txt" <<EOF
Tok $version for Windows x86-64 (unsigned - SmartScreen may warn;
choose "More info" then "Run anyway" if you trust the download,
and verify the zip against SHA256SUMS from the release page).

  tokc.exe --version
  tokc.exe examples\\hello.tok --target x86_64-windows -o hello.s
  (assemble+link hello.s with clang + lld-link; MSVC ml64 does
   not accept Tok's assembly syntax)
  tokpack.exe . --budget 4000 --query "arena reset"

Included: tokc + 23 tools (tokpack tokindex tokdigest tokpatch
tokbrief tokdiag tokjanitor tokloop tokweb tokfmt toklint
tokdeps tokdoc toksemdiff tokjson tokpin tokdedup tokread
tokskel tokslice tokgrep tokcount tokstate), tokc.py, web IDE
(web-ide\\index.html), examples, books.
Not included: tokproof and tokbench (POSIX process model,
Windows port pending) and tok-ide (X11). Python 3 runs
tokc.py / tokc.cmd.
EOF
zip="$out/tok-$version-windows-x86_64.zip"
rm -f "$zip"
python3 - "$work" "$zip" "tok-$version-windows-x86_64" <<'PY'
import os, sys, zipfile
work, zippath, top = sys.argv[1], sys.argv[2], sys.argv[3]
with zipfile.ZipFile(zippath, "w", zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk(os.path.join(work, top)):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(root, f)
            z.write(p, os.path.relpath(p, work))
print("wrote", zippath)
PY
ls -l "$zip"
