# 1. Scope: open CS corpus, index all, label a core

Status: accepted · 2026-12-13

## Context
NCERT, OpenStax and FAA handbooks were rejected (licenses or fit; see `docs/plan/LICENSES.md`). An 8.3M-word corpus of 17 openly licensed CS sources is in `data/cs-corpus/`.

## Decision
Index all 17 sources. Write eval questions mainly on five core subjects: networks, DSA, OS, DBMS, system design. Develop first on the core sources only, then switch the index to the full corpus and measure the difference (experiment E4).

## Consequences
- Retrieval faces realistic distractors; labelling stays in subjects you know.
- Corpus is pinned by `manifest.json` (commit per source); the eval set is versioned with it.
- Every answer must display attribution; ShareAlike sources stay ShareAlike when redistributed.
