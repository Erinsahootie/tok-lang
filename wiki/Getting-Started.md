# Getting Started

## Easiest: install the package

One `tok` package installs the whole family (compiler, tokpack/
tokindex/tokdigest, MCP server, native IDE, web IDE). Download
from [GitHub Releases](https://github.com/Erinsahootie/tok-lang/releases),
check `SHA256SUMS`, then:

```sh
sudo apt install ./tok_0.1.0-1_amd64.deb          # Debian/Ubuntu
sudo dnf install ./tok-0.1.0-1.x86_64.rpm         # Fedora/RHEL
sudo zypper install --allow-unsigned-rpm ./tok-0.1.0-1.x86_64.rpm  # openSUSE/SUSE
sudo pacman -U ./tok-0.1.0-1-x86_64.pkg.tar.zst   # Arch
tar xzf tok-0.1.0-x86_64-linux.tar.gz && cd tok-0.1.0-x86_64-linux && sudo ./install.sh
```

Then `tokc /usr/share/doc/tok/examples/hello.tok --target x86_64 --elf -o hello && ./hello.elf`.
The rest of this page is the from-source route.

## What you need (from source)

- **Python 3** — runs the compiler, `tokc.py`. No other Python
  dependencies.
- For x86-64 executables: `clang` and `ld`.
- For RISC-V executables: `clang` and `ld.lld`, plus the
  [risky](https://github.com/infektedpc/risky-riscv-emulator)
  emulator to run them.
- Assembly-only mode needs neither clang nor a linker — useful
  just to read what the compiler made.

Clone the repository, then from its root:

## Hello, Tok (x86-64, native)

```sh
python3 tokc.py examples/hello.tok --target x86_64 --elf -o build/hello.elf
./build/hello.elf
# hello from tok
```

## Hello, Tok (RISC-V, in risky)

```sh
python3 tokc.py examples/fib.tok --elf -o build/fib-rv.elf
rv64-emu --system build/fib-rv.elf
# 0 1 1 2 3 5 8 13 21 34 55
# sum=42
```

(`rv64-emu` is risky's command-line emulator; adjust the path to
wherever you built it.)

## Read the assembly

Tok's output assembly carries the source line above each block it
produced, so you can always verify what you got:

```sh
python3 tokc.py examples/fib.tok                 # RISC-V .s
python3 tokc.py examples/fib.tok --target x86_64 # x86-64 .s (GAS Intel syntax)
python3 tokc.py examples/fib.tok --no-opt        # naive mapping, for comparison
```

Optimisation is on by default; `--no-opt` shows the boring
reference mapping — every local in a frame slot, every bounds
check present.

## Your first program

Save as `mine.tok`:

```tok
fn main() !io {
  for i in 1..6 {
    print(i * i)
    print(" ")
  }
  print("\n")
}
```

Compile and run it exactly as above. It prints `1 4 9 16 25 `.
Notes: `!io` in `main`'s signature declares that it does I/O
(printing); the range `1..6` excludes the top end; there is no
semicolon and no format string, because `print` knows the type of
what you hand it.

Next: [[Language Tour]].
