#!/bin/sh
# tokc - wrapper around the self-hosted native compiler
# (tokc-native, assembly-only) that adds --elf assemble+link,
# mirroring the tokc.py command line exactly:
#   tokc prog.tok [--target riscv64|x86_64] [--elf] [--no-opt]
#                 [--link lib]... [-o out]
# Writes out.s and, with --elf, out.elf.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
native="$here/tokc-native"
[ -x "$native" ] || native=$(command -v tokc-native || true)
if [ -z "${native:-}" ] || [ ! -x "$native" ]; then
  echo "tokc: tokc-native not found next to $0 or on PATH" >&2
  exit 1
fi
target=riscv64; elf=0; opt=1; out=""; src=""; libs=""
while [ $# -gt 0 ]; do
  case "$1" in
    --version) exec "$native" --version ;;
    --target) target=$2; shift 2 ;;
    --elf|--exe) elf=1; shift ;;
    --no-opt) opt=0; shift ;;
    --link) libs="$libs -l$2"; shift 2 ;;
    -o) out=$2; shift 2 ;;
    -*) echo "tokc: unknown option $1" >&2; exit 2 ;;
    *) if [ -n "$src" ]; then
         echo "usage: tokc prog.tok [--target riscv64|x86_64] [--elf] [--no-opt] [--link lib]... [-o out]" >&2
         exit 2
       fi
       src=$1; shift ;;
  esac
done
if [ -z "$src" ] || { [ "$target" != riscv64 ] && [ "$target" != x86_64 ]; }; then
  echo "usage: tokc prog.tok [--target riscv64|x86_64] [--elf] [--no-opt] [--link lib]... [-o out]" >&2
  exit 2
fi
base=${out:-${src%.*}}
case "$base" in *.elf|*.s) base=${base%.*} ;; esac
asm="$base.s"
if [ "$opt" = 1 ]; then
  "$native" "$src" --target "$target" -o "$asm"
else
  "$native" "$src" --target "$target" --no-opt -o "$asm"
fi
# tokc-native already prints the wrote-.s line
[ "$elf" = 1 ] || exit 0
obj="$asm.o"; elf_path="$base.elf"
if [ "$target" = riscv64 ]; then
  clang --target=riscv64 -march=rv64imfd -mabi=lp64 -c "$asm" -o "$obj"
  ldscript="$asm.ld"
  cat > "$ldscript" <<'LD'
ENTRY(_start)
SECTIONS { . = 0x80000000;
  .text : { *(.text) } .rodata : { *(.rodata) }
  .data : { *(.data) } .bss : { *(.bss) } }
LD
  ld.lld -T "$ldscript" "$obj" -o "$elf_path"
else
  clang -c "$asm" -o "$obj"
  if grep -q '^\.globl main$' "$asm" || [ -n "$libs" ]; then
    # extern fn / --link: C runtime + libc, as tokc.py does
    # shellcheck disable=SC2086
    clang "$obj" -o "$elf_path" $libs
  else
    ld -o "$elf_path" "$obj"
  fi
fi
echo "wrote $elf_path ($(wc -c < "$elf_path" | tr -d ' ') bytes)"
