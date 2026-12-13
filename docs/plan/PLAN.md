# CS RAG: implementation plan

A question-answering system over an 8.3-million-word corpus of openly licensed computer-science books and documentation. It answers with section-level citations, says "not in my sources" when the corpus doesn't cover the question, and comes with an eval set and experiment write-up that you built and can defend in an interview.

**You build this by hand.** This plan says what to build, in what order, what to learn first, which decisions to make and how to know a step is done. It contains no application code on purpose.

Companion files:
- [EVAL.md](EVAL.md): how to build the eval set and what to measure.
- [LICENSES.md](LICENSES.md): licenses for the corpus, libraries and models.
- `data/cs-corpus/README.md`: the corpus itself, what's in it, record format, known rough edges.

---

## 0. Why this project, and what "done" looks like

Your job-market research (`research/AI Engineer job requirements 2026.md`) says freshers get hired on **one deployed project with a measured eval they can defend**. A plain "chat with your PDF" app proves nothing. The value here is:

1. **An eval set you labelled yourself** (about 200 questions with gold answers and gold sections).
2. **Experiments with numbers** (chunking, dense vs hybrid, reranking, filtering by source) and a write-up of what moved them and why.
3. **Hard cases handled and measured**: code blocks, tables, maths, near-duplicate pages, terse API reference pages, and refusals when the answer isn't in the corpus.
4. **Real engineering**: deployed, with p50/p95 latency and cost per query, tests, and a README explaining the trade-offs.

**Definition of done**
- A public URL where anyone can ask a CS question and get an answer with clickable citations (source, section, link, license), or a clear refusal.
- A results table in the README with retrieval and answer metrics, each with a confidence interval, for at least 4 system variants.
- An error-analysis section: top failure modes, with counts and examples.
- You can explain every number in a 30-minute interview without notes.

**What this is not**: a tutor, a product for students, a web crawler. Keep scope small and deep.

**Why this corpus**: NCERT's license forbids summaries without permission, OpenStax now forbids generative-AI ingestion, and FAA handbooks were off-topic for you. This corpus uses only sources whose licenses allow copying, modifying and redistributing with attribution, so you can index it, quote it and publish the demo. Details in LICENSES.md.

---

## 1. Scope decision: index everything, label a core

The corpus (in `data/cs-corpus/`) has 17 sources: networks, algorithms, data structures, OS (xv6, CS from the Bottom Up), computer organisation (RISC-V), DBMS (PostgreSQL docs), programming (SICP, Python, Rust), system design, software architecture, deep learning, LLMs, Kubernetes and web (MDN).

| Option | Pros | Cons |
|---|---|---|
| **A. Index all 17 sources, write eval questions mainly on 5 "core placement" sources (recommended)** | Realistic: retrieval must find the right passage among 8M words of distractors; your labelling stays focused on subjects you know | Embedding the whole corpus takes a while on a laptop |
| B. Index and label only the 5 core sources | Fastest start | Retrieval is artificially easy; weaker story |
| C. Label across all 17 | Broad | You can't write good gold answers for Kubernetes and RISC-V edge cases; labelling never ends |

**Recommendation**: A. Core sources for labelling: `cn-systems-approach`, `algorithms-erickson` + `open-data-structures` + `opendsa`, `xv6-book` + `cs-from-the-bottom-up`, `postgresql-docs`, `system-design-primer`. Add 20 to 30 questions on the others later for breadth.

**Start small anyway**: run M3 and M4 on the 5 core sources first (fast to embed), then switch the index to the full corpus in M5 and measure what the distractors cost you. That before/after is itself an experiment.

---

## 2. Architecture and tech choices

The architecture and stack are written up in `docs/architecture.md` and decided one at a time in `docs/adr/` (0001 to 0011). Rule from Devansh: **no local models anywhere**; every model is a hosted API. In short:

| Layer | Choice | ADR |
|---|---|---|
| Scope | Index all 17 sources, label 5 core subjects | 0001 |
| Language / orchestration | Python 3.12, `uv`, `ruff`, `pytest`, `pydantic`; **LangGraph** for the answer pipeline; retrieval SQL, prompts and metrics hand-written | 0002 |
| Chunking | **Unstructured** open-source library: `partition_md` + `chunk_elements` / `chunk_by_title`; Markdown extra only, no hosted API | 0010 |
| Embeddings | **`gemini-embedding-2`** at 768 dims, with a local embedding cache (vectors, not a model) | 0003 |
| Vector store | **Neon Postgres free**: pgvector `halfvec` HNSW + BM25 (`lakebase_text`, or Postgres full-text), hybrid via RRF | 0003 |
| Reranker | Hosted: Cloudflare `bge-reranker-base` vs Gemini Decision 1 | 0003 |
| LLM | Provider interface: Gemini free tier, Groq fallback, fake for tests | 0004 |
| API / UI | FastAPI on Render + **Next.js static export on Netlify** | 0005 |
| Hosting | Render free (512 MB, ~1-min cold start), Netlify Free, Neon Free | 0006 |
| Eval / observability | **LangSmith** datasets + `evaluate()` with your own evaluators and bootstrap CIs; LangSmith tracing | 0007 |
| Agent | Second LangGraph graph: Gemini function calling + `ToolNode`, planner, step budget, evidence check; tools = corpus search, section read, read-only SQL (`sqlglot`), Gemini code execution (E2B fallback); `PostgresSaver` memory on Neon; `interrupt()` for clarifying questions; MCP server (`mcp` SDK); `agentevals` | 0011 |
| Safety | Turnstile, rate limit + daily cap, Decision 1 guard node, delimited passages, citations by code; promptfoo red-team suite | 0008 |
| CI/CD | GitHub Actions (tests with fakes, smoke eval on `main`, weekly red-team); Render and Netlify deploy from `main` | 0009 |
| PDF (optional M1 track) | `pdfplumber` (no models); avoid PyMuPDF (AGPL). docling is out: it runs local layout models | — |

**Framework question**: LangGraph runs the control flow (guard, route, retrieve, rerank, gate, generate, cite check) and gives you LangSmith traces for free. Don't use LangChain's retriever or vector-store classes: write the SQL, the fusion and the prompts yourself so you can explain them.

**Embedding cost and time**: 8.3M words is roughly 11 to 12M tokens, or about 25,000 to 30,000 chunks at 400 to 500 tokens. At about $0.20 per 1M tokens ($0.10 by batch), one full-corpus embedding is roughly $1.20 by batch. Google publishes no free-tier limits for this model, and community-reported limits for the older one (about 30k tokens a minute, 1,000 requests a day) make the full corpus take a day or more for free. So: embed the 5 core sources on the free tier in M3, and pay about a dollar for the full corpus batch in M5. Cache every vector by text hash so you never pay twice for the same chunk.

---

## 3. Milestones

Each milestone ends with something you can run and a check. Rough times assume ~10 hours a week.

### M0. Repo and ground rules (½ week)

**Learn first**: `uv` basics; how to write an ADR.

1. The repo is `dsangule/studi` (public). The first commit holds the docs, ADRs, the corpus README, manifest and build script; the corpus data stays git-ignored.
2. `LICENSE` (MIT) for your code. README section: the corpus comes from openly licensed sources listed in the manifest, with attribution.
3. Review the drafted ADRs in `docs/adr/` (scope, tooling, retrieval, LLM, API/UI, hosting, eval and observability, safety, CI/CD).
4. Create the free accounts: Google AI Studio (Gemini key), Neon, LangSmith, Netlify, Render, Cloudflare (Workers AI + Turnstile). Put keys in a git-ignored `.env` and in GitHub repository secrets; write `.env.example`. Change any you disagree with, then mark them accepted.
5. `CONTEXT.md` glossary: *document, section, chunk, source, gold section, refusal, faithfulness, hit@k*.

**Done when**: public repo, README stub, LICENSE, ADRs reviewed, accounts and `.env.example`, CONTEXT.md, and `ci.yml` running ruff and an empty pytest (ADR 0009).

### M1. Load and understand the corpus (1 week)

**Learn first**: JSONL; Markdown structure; what makes text hard to chunk (code blocks, tables, lists, maths).

1. Load all JSONL files; print per-source document counts, word counts and the 10 longest and shortest documents. Check they match `manifest.json`.
2. Read 2 random documents from each source. Write a short note per source: what the text looks like, what will be hard. The corpus README lists known rough edges; confirm or add to them.
3. **Section index**: run Unstructured `partition_md` on each record and build sections from its `Title` elements (ADR 0010), keeping the heading path (e.g. `Computer Networks › 5.2 Reliable Byte Stream (TCP) › Flow Control`). This "section" is your unit of citation and of gold labels.
4. **Optional PDF track** (recommended, it's a real skill): extract text from `raw/algorithms-erickson/*.pdf` yourself with pdfplumber, and compare with the provided `pdftotext` version on 3 pages with maths and pseudocode. Write which is best and why (ADR-0003). If yours is better, use it.

**Done when**: the three checks in ADR 0010 (code blocks, tables, NLTK data) are answered and written into it; one command prints corpus stats; a `sections.jsonl` exists with section ids, heading paths and text; a test checks that 3 known sections exist with the right heading path; notes per source.

### M2. Build the eval set, version 1 (1½ to 2 weeks, in parallel with M3)

The most important milestone. Do it **before** tuning anything. Full design in [EVAL.md](EVAL.md).

1. Write 60 questions by hand on the core sources (about 12 per subject), spread over the question types in EVAL.md.
2. For each: gold answer, gold section id(s), the supporting sentence(s), type tags.
3. Add 20 unanswerable questions (CS topics the corpus doesn't cover, and off-topic).
4. Have a classmate answer 10 of your questions using only the cited sections, to sanity-check your gold labels.
5. Freeze as `eval/v1/`. Later additions go to v2.

**Done when**: 80 labelled questions; 20 marked "dev" (you may inspect failures) and 60 "test" (aggregate numbers only until the end).

### M3. Naive RAG baseline, end to end (1 week)

**Learn first**: embeddings; cosine similarity; pgvector and HNSW; top-k retrieval; why chunk size matters; grounded-answer prompts (instructions, context with IDs, question, output format); LangGraph `StateGraph` basics (state, nodes, edges, conditional edges).

1. **Chunking v0**: Unstructured `partition_md` then `chunk_elements` (basic, ignores headings) at `max_characters` 2000 (about 500 tokens) with 200 overlap (ADR 0010). Each chunk keeps `doc_id`, `section_id`, heading path, `web_url`/`url`, `license`, `attribution`.
2. Write the SQL migrations; embed the 5 core sources with `gemini-embedding-2` at 768 dims through your cached embedding client (dense only); load chunks, metadata and vectors into Neon (ADR 0003).
3. Retrieve top 5 by cosine.
4. Prompt: answer **only** from the given passages, cite passage IDs, use a fixed refusal string when the passages don't contain the answer. Structured output: answer, cited passage IDs, refused yes/no.
5. Map cited passage IDs to section, link and attribution in code. Never let the model write links or citations itself.
6. Wire it as a three-node LangGraph graph (retrieve → generate → map citations) behind `answer()`; turn on LangSmith tracing and look at one trace.
7. CLI: `ask "question"` prints answer, citations and latency.

**Done when**: the CLI answers 10 dev questions with real citations; you've read all 10 outputs and written down what went wrong.

### M4. Eval harness (1 week)

**Learn first**: hit@k, recall@k, MRR; faithfulness; LLM-as-judge and why to validate it; bootstrap confidence intervals; LangSmith datasets, `evaluate()` and custom evaluators.

1. Sync `eval/v1` to a LangSmith dataset. A command that runs the system on an eval split through `evaluate()` with your own evaluators and writes one JSONL row per question: retrieved chunk and section ids, answer, citations, refused flag, per-stage latency, tokens in/out.
2. Retrieval metrics from gold sections (no LLM needed): section hit@1/@5, recall@5, MRR. Also report **document-level** hit@5 (right document, maybe wrong section) to see where retrieval fails.
3. Refusal precision and recall.
4. Citation accuracy: does a cited section match a gold section?
5. Correctness and faithfulness with an LLM judge (prompts in EVAL.md).
6. **Validate the judge** on 50 answers you label yourself; report agreement and Cohen's kappa. Fix the judge before trusting it.
7. Bootstrap 95% CIs for every metric.
8. Save runs under `runs/<date>-<variant>/` with their config.

**Done when**: one command produces a metrics table with CIs; judge agreement is measured; runs reproduce from config.

### M5. Experiments (2 to 3 weeks)

Change **one thing at a time**, same eval split, record in `EXPERIMENTS.md`.

| # | Experiment | Variants | What you're testing |
|---|---|---|---|
| E0 | Closed-book baseline | LLM with no retrieval | These books and docs are in most LLMs' training data. If closed-book scores well, your RAG has to prove its value through citations and faithfulness. Strong interview point |
| E1 | Chunk size and embedding | `max_characters` 1000 / 2000 / 4000 (about 250 / 500 / 1000 tokens); then `gemini-embedding-2` at 768 vs 1536 dims vs `gemini-embedding-001` at 768 | Precision vs context; does a bigger vector or the older model change anything? |
| E2 | Chunking strategy | Unstructured `chunk_elements` (basic) vs `chunk_by_title` (new chunk per heading, small sections merged) | Does structure-aware chunking help? |
| E3 | Retrieval type | keyword (BM25 or Postgres full-text) vs dense vs hybrid (RRF) | Code identifiers (`fork()`, `VACUUM`, `asyncio.gather`) usually favour BM25 |
| E4 | Corpus size | 5 core sources vs all 17 | What do 8M words of distractors cost? |
| E5 | Metadata filter / routing | none vs subject filter chosen by the LLM vs Gemini Decision 1 choice call (probability per subject; search the top two when the top one is below a threshold) | Does routing win back what E4 lost? Does a calibrated router beat an LLM label? |
| E6 | Reranking | none vs Cloudflare `bge-reranker-base` vs Gemini Decision 1, on top 20 → 5 | Quality vs latency vs cost; which one ships (ADR 0003) |
| E7 | Refusal gate | prompt-only vs retrieval-score threshold vs Gemini Decision 1 yes/no "do these passages answer it?" with a probability threshold | Trade-off curve: wrong answers vs wrong refusals |
| E9 | Citation check | none vs Gemini Decision 1 yes/no per answer sentence: "is this supported by the passage it cites?"; drop or flag unsupported citations | Faithfulness and citation precision gained vs latency added |
| E8 | Contextual chunk headers | chunk text alone vs heading path prepended before embedding | Cheap trick that often helps on docs |
| E10 | Retry loop (LangGraph) | when the gate says "not answerable", rewrite the query once and retrieve again (a conditional edge back to `retrieve`) vs refuse straight away | Does one retry recover answerable questions without raising wrong answers? What does it add to p95? |

Rules: tune on dev, report on test, run test rarely. Overlapping CIs mean "no clear difference"; say so. For each experiment write hypothesis, result, why, what you keep.

**Done when**: at least E0, E1 or E2, E3, E4, E6, E7 done, with a results table and a paragraph each.

### M6. Hard cases (1½ weeks)

1. Tag eval questions by type and report metrics **per type** (EVAL.md lists them).
2. **Code**: never split inside a fenced code block; try embedding code-heavy chunks with their surrounding prose. Measure on `code` questions.
3. **Tables**: keep a Markdown table in one chunk with its heading and introductory sentence (PostgreSQL docs, xv6, RISC-V have many).
4. **Maths**: ODS, d2l and Erickson use `$...$` or flattened maths. Check retrieval on formula questions; try normalising LaTeX.
5. **Near-duplicates**: OpenDSA slide modules repeat textbook modules. Measure how often top-5 is wasted on duplicates; try deduplicating at index time (e.g. MinHash or embedding similarity) and compare.
6. **Terse reference pages** (Python, PostgreSQL): see whether answers from reference pages are more or less faithful than from textbook prose.

**Done when**: per-type metrics before vs after for at least code, tables and duplicates.

### M7. From pipeline to agent (3 weeks)

**Learn first**: function calling; the ReAct loop; LangGraph `ToolNode`, conditional edges, checkpointers and `interrupt()`; MCP basics (tools, transports); trajectory evaluation. Design in ADR 0011.

1. Turn the v1 nodes into tools: `search_corpus`, `get_section`, `query_metadata` (read-only SQL views + a restricted Postgres role + `sqlglot` check), `run_python` (Gemini code execution). Unit-test each tool on its own.
2. Agent graph `answer_v2`: guard → clarify → planner → agent ⇄ tools (step budget) → evidence check → answer → cite check. Fall back to `answer_v1` on errors.
3. Memory: `PostgresSaver` checkpointer on Neon, `thread_id` per conversation, follow-up rewriting, last 6 turns + summary, 7-day deletion.
4. Human in the loop: the clarify node interrupts with up to 3 options; resume with the choice.
5. Agent eval set `eval/agent/` (EVAL.md section 7) and evaluators: task success, tool-choice accuracy (`agentevals`), steps, cost, clarification precision/recall, multi-turn success.
6. Experiments E11 to E14 (below).

| # | Experiment | Variants | What you're testing |
|---|---|---|---|
| E11 | Pipeline vs agent | `answer_v1` vs `answer_v2` on the same items | Does the agent earn its extra latency and cost? On which question types? |
| E12 | Step budget | 2 / 4 / 8 tool calls | Success vs cost curve; where it stops helping |
| E13 | Planner | off vs on, on multi-section and cross-source questions | Does decomposition help retrieval recall? |
| E14 | Clarify threshold | never ask vs 3 thresholds | Clarification precision/recall vs answer quality on ambiguous items |

**Done when**: the agent passes the v1 eval at least as well as the pipeline on answer quality, E11 to E14 are written up, and a recorded multi-turn conversation shows a tool call, a re-retrieval and a clarifying question.

### M8. Serve and deploy, with safety, latency and cost (2 weeks)

**Learn first**: FastAPI; Server-Sent Events; Docker; Next.js static export; CORS; p50/p95; handling free-tier 429s; prompt injection (direct and indirect); MCP Streamable HTTP.

1. Serve both graphs: `answer_v1` (with the M5 winners switched on) behind `POST /ask`, and the agent behind `POST /chat` (streams events) and `POST /chat/resume` (ADR 0011).
2. `POST /ask` returns answer, citations (source title, section path, link, license, attribution), refused flag and reason, per-node timings, trace id. `GET /health`. `POST /feedback` records thumbs up/down on the LangSmith trace.
3. Protections (ADR 0008): question length limit, Turnstile verification, per-IP rate limit, global daily cap in Neon, LLM timeouts, friendly 429 message.
4. Red-team set (`eval/redteam/`, 30 items + the planted-passage test index); run it with promptfoo; report attack success and false-block rate.
5. MCP server at `/mcp` (read-only tools, same rate limit); test with MCP Inspector and one MCP client.
6. Next.js app in `web/`: chat page with a steps panel, clarify buttons, "waking the server up" state, citations with license and attribution, Markdown without raw HTML, results page, sources page. Static export.
7. Docker; deploy the API to Render (auto-deploy after CI) and the web app to Netlify (previews on PRs, production from `main`) (ADRs 0005, 0006, 0009).
8. Light load test (100 eval questions): p50/p95 per node from LangSmith; cost per 1000 queries at paid list prices.

**Done when**: public URL works; red-team numbers, latency and cost tables are in the README.

### M9. Grow the eval to ~200 and analyse errors (2 weeks)

1. Add book-exercise-based and breadth questions (EVAL.md, section 3) to reach ~200.
2. Re-run baseline and best config on the full set.
3. **Error analysis**: read every dev failure, label it in one line, group and count. Top 3 to 5 failure modes with examples go in the README.

**Done when**: ~200-question eval, final results table, error-analysis section.

### M10. Portfolio polish (1 week)

1. README order: pitch, live link, 30-second GIF, **results table**, architecture diagram, key decisions (ADRs), error analysis, limits, how to run, licenses and attribution.
2. CI as in ADR 0009: tests with fakes on every PR, a 20-question smoke eval on `main`, weekly red-team run.
3. A one-page write-up: "What moved the numbers in my CS RAG".
4. Practise explaining: chunking choice, hybrid vs dense, judge validation, CI width at n=200, 10x traffic, a budget.

**Done when**: a stranger understands the project in 2 minutes and can reproduce your numbers in under an hour.

---

## 4. Timeline

About 17 to 21 weeks at 10 hours a week. To shorten, cut the PDF track in M1, E5, E8 and the maths part of M6. **Never cut M2, M4 or the error analysis.**

## 5. Risks

| Risk | Mitigation |
|---|---|
| Free LLM tier limits change | Keep the LLM behind one small interface; support two providers; cache judge outputs |
| Labelling feels endless | Time-box: 60 questions, get results, then grow |
| Embedding the full corpus is slow or rate-limited | Start with 5 core sources on the free tier; cache vectors by text hash; full corpus via Batch API (~$1) |
| A free tier changes or runs out (Netlify credits, LangSmith traces, Neon compute hours) | Static export on Netlify; trace only reported runs; check usage pages monthly; every service sits behind config so it can be swapped |
| Upstream docs change | `manifest.json` pins every source to a commit; version it with the eval set |
| LLM already knows the material | E0 closed-book baseline; report faithfulness and citation accuracy, not only correctness |
| Attribution gets lost in the UI | Every citation shows license and attribution from the record; test it |
| Over-engineering | Each milestone ships something runnable; no new tool without an ADR |

## 6. What to learn, mapped to milestones

| Milestone | Concepts | Good free sources |
|---|---|---|
| M1 | Markdown structure, PDF extraction (optional) | pdfplumber README |
| M3 | Embeddings, pgvector, grounded prompting, LangGraph basics | Hugging Face LLM course (it's in your corpus too); Gemini embeddings docs; pgvector README; LangGraph docs (Graph API) |
| M4 | IR metrics, LLM-as-judge, bootstrap, LangSmith evaluation | Hamel Husain's evals FAQ; Eugene Yan on evals; LangSmith evaluation docs |
| M5 | BM25, hybrid, RRF, reranking | Neon Lakebase Search / Postgres full-text docs; Cloudflare Workers AI reranker docs |
| M7 | Function calling, agent loops, checkpointers, interrupts, MCP, trajectory evals | LangGraph docs (tools, persistence, human-in-the-loop); Gemini function calling and code execution docs; modelcontextprotocol.io; agentevals README |
| M8 | FastAPI, Docker, Next.js static export, prompt injection, latency percentiles | FastAPI tutorial; Next.js static exports guide; OWASP Top 10 for LLM apps; promptfoo red-team docs; Render and Netlify docs |
| M9 | Error analysis | Hamel Husain's error-analysis posts |
