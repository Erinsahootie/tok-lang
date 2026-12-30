# Contributing to Tok

Tok is a small language with strong opinions. Contributions are
welcome; these rules keep it Tok.

## The design rules (not negotiable without discussion)

1. **Few tokens, no ceremony.** If a feature adds repeated
   boilerplate to every program, it is probably wrong.
2. **One way to do each thing.** No second loop, no alternative
   syntax for an existing construct.
3. **No undefined behaviour, ever.** Every operation is defined
   or traps with a message. The optimiser must never trade
   defined behaviour for speed: a folded expression traps exactly
   when the unfolded one would.
4. **Nothing implicit.** No implicit conversions, no hidden
   allocation, no hidden control flow. Effects stay visible in
   signatures (`!io`).
5. **Predictable assembly.** Output stays source-annotated;
   optimisations that remove code say so in a comment.
6. **Promises prove, or they don't ship.** Security/correctness
   promises (`promise`/`ensures`/`invariant`, `docs/PROOF.md`,
   SPEC §6.4) are parsed by both compilers and always
   shape-validated (pure non-`!io`, `i64`/`[]i64`/struct
   params + return, `ensures` required with `promise`, linear
   subset); `--prove` in either compiler proves them
   mathematically before codegen, compile-time only, zero
   runtime cost. Never weaken the checker to make a promise pass;
   an unprovable promise is an error with a counterexample.
7. **Spec and subset stay honest.** Anything designed but not
   implemented is marked **[spec]** in `SPEC.md` and listed in
   §11. Never document a feature as working before tests prove it.

## Making a change

- The compiler exists twice: `tokc.py` (bootstrap) and
  `tokc.tok` (self-hosted). A language change is not done until
  **both** compilers implement it and the bootstrap fixpoint
  still holds (stage-1 and stage-2 assembly byte-identical).
- Add tests: run-cases execute on both targets, optimised and
  `--no-opt`; error cases check the exact rejection message;
  trap cases check runtime behaviour.
- Update `SPEC.md`, `README.md`, the books in `book/`, and the
  wiki pages in `wiki/` if behaviour or syntax changes. The main
  selling features — saving tokens, tok-tools, tok-ui, and
  promises — stay front and centre in all of them, stated only as
  strongly as the tests prove. Every
  complete Tok program in the docs must compile and run.
- Run the full suites before submitting:

  ```sh
  python3 tests/run_tests.py      # language + optimiser
  python3 tests/run_selfhost.py   # bootstrap fixpoint + self-hosted compiler
  ```

## Versioning

Semantic versioning, bumped by stage/round: **patch** for fixes,
**minor** for a feature stage, **major** for breaking changes.
One version for the whole family (tok-lang, tok-tools,
tok-native-ide, tok-web-ide), recorded in each repo's `VERSION`
file — the single source of truth. A release stage bumps every
`VERSION`, adds a `CHANGELOG.md` entry, and updates the embedded
`--version` strings; `tests/run_version.py` fails if any of them
disagree, and packaging reads `VERSION` rather than hardcoding.

## Roadmap order

Structs + `match`, then error values, then `extern fn` C
interop, then inlining/register allocation in the self-hosted
optimiser. Floats, raw pointers, shifts/bitwise, nested slices,
modules, and named arenas are specified in `SPEC.md` §11.

## Licence

Tok is released under the [GPL-3.0-or-later licence](LICENSE). By
contributing, you agree your contributions are licensed the
same way.
