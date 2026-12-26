# Roadmap | نقشه راه

1. Scientific foundation: source registry, versioned schema, provenance and review policy.
2. Core: Unicode inventory generated from pinned Unicode data; distinguish letters, punctuation, unassigned code points and Pazand-specific characters. Test exact round trips and RTL.
3. Vue 3 / TypeScript / Vite bilingual RTL-first PWA, accessible light/dark UI.
4. Keyboard and editor; no invented translation or automatic normalization of source texts.
5. Lessons, exercises and spaced repetition based on reviewed data.
6. Lexicon with edition-level citations and uncertainty markers.
7. Digital library with license checks and source-preserving transcriptions.
8. CI, security, accessibility, offline deployment and independent scholarly review.

Each iteration must record actual changes, tests run and remaining blockers. No stable scientific release before independent review. Do not claim tests passed without evidence.

Copyright: Amin AskariX | AminAskariX.ir

## Phase 2 progress

- Shared Avestan block classification is used by the inventory builder,
  transliteration validator and [source-text inspector](TEXT_INSPECTION.md).
- Source inspection covers logical order and exact Unicode, UTF-16 and UTF-8
  positions, including mixed-direction text and supplementary code points.
- Local regression suite: 47 tests; evidence registry and schemas validated.
- Remaining: generate the inventory using independently verified Unicode
  17.0.0 data and its digest, retain the applicable license, and verify
  real browser RTL rendering. Linguistic data still require specialist review.
