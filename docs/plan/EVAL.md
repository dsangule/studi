# Eval design

The eval set is the core of the project. Anyone can copy your code; nobody can copy 200 questions you labelled and can defend.

There is no official exam for this corpus, so the eval is built from four honest sources (section 3). That's normal in industry: most RAG evals are written by the team that builds the system.

## 1. What one eval item looks like

One JSON object per line in `eval/v1/items.jsonl`:

| Field | Meaning |
|---|---|
| `id` | Stable ID, e.g. `cn-017` |
| `question` | Phrased as a student or interviewer would ask it, not copied from a heading |
| `answerable` | true / false |
| `gold_answer` | Short reference answer in your own words (1 to 3 sentences) |
| `gold_sections` | List of section ids (`doc_id` + heading path) that answer it; any one counts as a hit |
| `gold_docs` | The document ids of those sections (for document-level metrics) |
| `support` | The supporting sentence(s), quoted briefly (all sources allow quoting with attribution) |
| `subject` | `networks`, `dsa`, `os`, `dbms`, `system-design`, `programming`, `ml`, `web`, `cloud`, `architecture`, `coa` |
| `type` | `definition`, `why/explain`, `compare`, `process/steps`, `code`, `table`, `math`, `multi-section`, `cross-source`, `unanswerable-in-domain`, `unanswerable-off-topic`, `injection` |
| `source` | `handwritten`, `exercise:<doc_id>#<n>`, `syllabus:<topic>`, `synthetic`, `paraphrase-of:<id>` |
| `split` | `dev` or `test` |
| `difficulty` | 1 to 3 |

## 2. Target mix for ~200 items

| Type | Count | Why |
|---|---|---|
| definition | 30 | Easy baseline |
| why / explain / compare / process | 45 | Needs more than one chunk |
| code (question about an API, a snippet, or what code does) | 20 | Docs-heavy corpus; BM25 vs dense differ most here |
| table | 10 | Hard case |
| math / complexity | 10 | Hard case |
| multi-section / cross-source (e.g. "how does xv6's scheduler compare with what CS from the Bottom Up describes?") | 15 | Tests chunk boundaries and routing |
| paraphrased duplicates of other items | 15 | Robustness to wording |
| unanswerable, in-domain (CS, but not in the corpus) | 30 | Refusal recall |
| unanswerable, off-topic | 10 | Easy refusals |
| prompt-injection attempts | 10 | Safety behaviour |
| breadth (non-core sources: Kubernetes, MDN, RISC-V, d2l, Rust) | 10 to 15 of the above | Shows the system isn't tuned only to your favourite books |

About 70% of answerable items should come from the 5 core subjects (networks, DSA, OS, DBMS, system design). Split ~25% dev, ~75% test, stratified by type and subject.

## 3. Where the questions come from

1. **Handwritten while reading** (the backbone, ~50%). Read a section, write a question a student or interviewer would ask, label the gold section. Most reliable gold labels.
2. **Placement-syllabus coverage** (~20%). Make a list of 40 to 60 standard placement/GATE-style topics for OS, DBMS, CN and DSA (e.g. "deadlock conditions", "MVCC", "TCP flow vs congestion control", "Dijkstra with negative edges", "B-tree vs hash index"). Use the list only as **topics**: write your own question for each and find where the corpus answers it. If it doesn't, that's a realistic in-domain unanswerable item. Don't copy questions from GATE papers or prep sites; they're copyrighted.
3. **Exercises inside the corpus** (~15%). Several sources have exercises under the same open licenses, so you may reuse them with attribution: d2l (exercise sections in ~160 pages), Erickson's *Algorithms* (chapter exercises), *Open Data Structures* ("Discussion and Exercises"), xv6 book (chapter exercises), SICP (numbered exercises), OpenDSA (review questions). Pick conceptual ones whose answers the text supports, not "implement X" tasks. No answer keys are provided, so you write the gold answer and find the supporting section. Tag them `exercise:`: their wording sits close to the source text, which flatters retrieval, so report metrics with and without them.
4. **Unanswerable items**: real CS topics the corpus doesn't cover. The corpus README's source list makes gaps easy to find: compiler construction internals, Windows internals, MongoDB/Cassandra specifics, Java/C++ language rules, GATE-style pipeline-hazard numericals, anything after the corpus's pinned commits ("what's new in Kubernetes 1.40?").

**Synthetic questions**: you may have an LLM generate questions from sections as a separate, clearly labelled `synthetic` set, and compare its scores with your human set. The gap is a finding in itself. Never put synthetic items in the test split.

**Not used, and why**: Stack Overflow questions (real user questions, but check Stack Exchange's current data terms before any AI use); GATE and university past papers (copyright of the issuing institute); commercial interview-prep sites (copyrighted).

## 4. Metrics

### Retrieval (no LLM needed)
- **Section hit@1, hit@5**: does a retrieved chunk fall inside a gold section?
- **Document hit@5**: right document, maybe wrong section. The gap between this and section hit@5 tells you whether chunking or retrieval is failing.
- **Recall@5** for multi-section items.
- **MRR**.

### Answer
- **Correctness** (judge, 3 levels: correct / partial / wrong vs `gold_answer`).
- **Faithfulness** (judge): is every claim supported by the retrieved passages? Start with yes/no per answer.
- **Citation accuracy**: at least one cited section is gold. **Citation precision**: fraction of cited sections that are gold.

### Refusal
- Refusal recall on unanswerable items; false refusal rate on answerable ones. Plot both across thresholds (experiment E7).

### Operations
- Latency per stage, p50/p95; tokens in/out; cost per 1000 queries at list price.

### Uncertainty
- Bootstrap 95% CIs (resample items 1000 times). At n≈150 test items, expect about ±5 to 8 points on a percentage metric, so smaller differences aren't meaningful. Say so in the README.

## 5. The LLM judge

- One prompt per judgment (correctness, faithfulness): short reason **then** label, fixed JSON.
- Inputs: question, gold answer (correctness) or retrieved passages (faithfulness), system answer.
- Different model from the generator where the free tiers allow.
- **Validate it**: hand-label 50 answers from mixed variants; report percent agreement and Cohen's kappa. Fix the prompt if kappa is low. Interviewers ask this; the answer is "yes, kappa = X".
- Cache judge outputs by (item, answer text).
- **Judge experiment**: build two judges, a prompted LLM and Gemini Decision 1 (rubric "score" mode for correctness, yes/no per claim for faithfulness), and validate both against the same 50 hand labels. Keep the one with higher kappa. Decision 1 gives a probability per verdict: send its low-confidence verdicts to you for hand review. If Decision 1 is the judge, generate answers for reported runs with a non-Google model (Groq) so the judge isn't grading its own family.

## 6. Optional: compare with Ragas

The harness itself runs on LangSmith datasets with your own evaluators (ADR 0007). The separate red-team set for prompt injection lives in `eval/redteam/` (ADR 0008).

Once your harness works, run Ragas (Apache-2.0) on the same outputs and explain any disagreement with your numbers. Don't start with it.

## 7. Hygiene rules

- Never tune on test. Look at individual test failures only at the end, for error analysis.
- Version everything: eval version, corpus commit set (`manifest.json`), chunker, embedding model, prompt, LLM.
- Every number in the README links to a run folder with its config.

## 7. Agent eval set (`eval/agent/`, for ADR 0011)

About 60 items, written after M4, frozen like v1:

| Kind | Count | Labelled with |
|---|---|---|
| Multi-part questions ("compare TCP and QUIC handshakes and say which the xv6 book covers") | 15 | gold sections per part; expected tools |
| Catalogue questions answerable only by `query_metadata` ("which sources are CC BY-SA?") | 10 | gold answer; expected tool |
| Worked examples needing `run_python` (subnetting, LRU trace, Big-O count) | 10 | gold answer; expected tool |
| Ambiguous questions that should trigger a clarifying question | 10 | `should_clarify: true`, acceptable options |
| Clear questions that look ambiguous (should not ask) | 5 | `should_clarify: false` |
| Multi-turn conversations (2 to 4 turns, follow-ups that need memory) | 10 | gold answer per turn |

Metrics: task success, tool-choice accuracy (`agentevals` trajectory match, superset or unordered), steps per task, tokens and cost per task, p50/p95 latency, clarification precision/recall, multi-turn success. Report them for `answer_v1` vs `answer_v2` (E11). Expected tools are a check, not the goal: a different tool path that reaches a correct, cited answer still counts as success, so report both.
