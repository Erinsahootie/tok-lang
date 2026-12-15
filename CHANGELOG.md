# Changelog

## 0.1.0 — 2026-12-15

First packaged release. Easy-install packages for Debian/Ubuntu
(.deb), Fedora/RHEL and openSUSE/SUSE (.rpm), Arch Linux
(.pkg.tar.zst), plus source and x86-64 binary tarballs — see
`packaging/README.md`.

Language and compiler at this release:

- Tok compiles the same source to RISC-V (RV64IM) assembly and
  x86-64 assembly, source-annotated, optimised or `--no-opt`
  with identical defined behaviour.
- Integer/bool/slice/struct/enum types, exhaustive `match`,
  `extern fn` C interop, mutable globals, arena allocation with
  `arena_mark`/`arena_reset`.
- No undefined behaviour: defined wrapping overflow, bounds and
  div-zero traps, explicit conversions only, `!io` effects in
  signatures.
- Self-hosting: `tokc.tok` compiles itself; bootstrap fixpoint
  byte-identical between stages.
- Whole family in one package: tokpack/tokindex/tokdigest/
  tokpatch/tokproof/tokbrief, tok-mcp MCP server (9 tools),
  native tok-ide, web IDE static files.
- Docs: SPEC.md, Programming in Tok (humans), Tok for AI,
  examples, man page.
