# Self-Hosting

Tok's compiler exists twice: `tokc.py` (Python, the bootstrap)
and `tokc.tok` — the full compiler written in Tok itself: lexer,
parser, checker, optimiser, and code generators for both RISC-V
and x86-64, emitting source-annotated assembly. No
special-casing its own source, no embedded output, no calling
Python. Data structures are parallel arena arrays; names are
(offset, length) pairs into the source.

## The bootstrap proof

```sh
python3 tokc.py tokc.tok --target x86_64 --elf -o A.elf  # stage 0
./A.elf tokc.tok --target x86_64 -o B.s                  # stage 1
clang -c B.s -o B.o && ld -o B.elf B.o
./B.elf tokc.tok --target x86_64 -o C.s                  # stage 2
sha256sum B.s C.s   # identical: the fixpoint
```

Stage-1 and stage-2 assembly are byte-identical
(sha256 `5589a365f25cd0ea7ce41ebed064425d36208af2e19d806ddf310d995330edfa`).
That is the fixpoint: Tok compiles itself, and Python can be
thrown away. Compiling `tokc.tok` takes about 0.02 s.

Self-hosting runs natively on x86-64, because bare-metal RISC-V
in risky has no filesystem for the compiler to read source from.
The RISC-V build of the compiler still runs in risky; its file
builtins return defined failure, so it prints usage and exits 2.

## The token test

| | lines | chars | lexical tokens |
|---|---|---|---|
| `tokc.tok` | 2,806 | 76,971 | **18,424** |
| `tokc.py` | 1,743 | 77,346 | 20,047 |

More lines (one statement per line), but fewer tokens and
slightly fewer characters — while carrying both backends, the
checker, and the optimiser. The language working as designed.

## Honest differences

The self-hosted optimiser does constant folding, dead-function
and dead-branch elimination, strength reduction, provable
bounds-check removal, and tail calls — but not inlining, register
allocation, or peephole cleanup, so its output is slower on hot
loops than the Python compiler's. It is deterministic, which is
what makes the fixpoint exact. It emits assembly only (no
`--elf`); assemble/link with clang + ld.

The proof is a test suite: `python3 tests/run_selfhost.py`
(37 checks: fixpoint, examples compiled by the self-hosted
compiler for both targets and run, error cases rejected).
