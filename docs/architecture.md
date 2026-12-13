# Architecture

Status: **accepted** (13 Dec 2026; revised the same day: hosted models only, Neon, LangGraph, LangSmith, Next.js on Netlify). Decisions live in `docs/adr/` (0001 to 0011); this page shows how they fit together. Accepted by Devansh on 13 Dec 2026. Nothing here is built yet.

## One-paragraph summary

A monorepo with a Python library and a small Next.js app. An **offline pipeline** on your laptop turns the corpus JSONL into sections and chunks, embeds them with **Gemini embeddings** (cached), and writes a versioned index into **Neon Postgres** (pgvector + BM25). An **online API** (FastAPI on Render free) runs one **LangGraph** graph per question: guard, route, hybrid retrieve, hosted rerank, refusal gate, generate, citation check. Citations are mapped back to sources in code. A **Next.js static site on Netlify** is the UI. The **eval harness** calls the same `answer()` function and logs experiments to **LangSmith**, which also traces production. No model runs on your machine or the server: every model is an API call.

## Diagram

```mermaid
flowchart LR
  subgraph Offline["Offline (your laptop)"]
    C[data/cs-corpus/docs/*.jsonl] --> S[sectionize] --> K[chunk]
    K --> EC[(embedding cache<br/>Parquet)]
    EC --> IB[index build]
    V[eval/v1/items.jsonl] --> H[eval harness]
    H --> R[runs/date-variant/]
  end
  subgraph Graph["LangGraph: answer()"]
    direction TB
    GU[guard] -->|ok| RO[route] --> RE[retrieve: dense + BM25, RRF] --> RR[rerank] --> GA[gate]
    GA -->|answerable| GEN[generate] --> CC[cite check] --> OUT[answer + citations]
    GU -->|blocked| REF[refuse]
    GA -->|not answerable| REF
  end
  U[Next.js static site<br/>Netlify] -->|POST /ask| API[FastAPI on Render free]
  API --> Graph
  H -. calls same answer() .-> Graph
  IB --> DB[(Neon Postgres<br/>chunks, halfvec HNSW, BM25, logs)]
  RE <--> DB
  RE <--> GE[[Gemini embeddings]]
  RR <--> CF[[Cloudflare bge-reranker / Gemini Decision 1]]
  GU & RO & GA & CC <--> D1[[Gemini Decision 1]]
  GEN <--> LLM[[Gemini / Groq]]
  Graph -. traces .-> LS[[LangSmith]]
  H -. experiments .-> LS
```

## The graph

| Node | Does | Model call | Experiment |
|---|---|---|---|
| `guard` | Length check, then injection / off-topic check | Decision 1 yes/no | ADR 0008 |
| `route` | Pick subject filter(s), or none | Decision 1 choice (or none) | E5 |
| `retrieve` | Embed query, top 50 dense + top 50 BM25 in SQL, fuse by RRF, keep top 20 | Gemini embedding | E1 to E4, E8 |
| `rerank` | Top 20 → 5; timeout falls back to RRF order | Cloudflare or Decision 1 (or none) | E6 |
| `gate` | Do these passages answer the question? | Decision 1 yes/no, or score threshold | E7 |
| `generate` | Grounded answer as JSON: answer, cited IDs, refused | Gemini (Groq fallback) | E0 |
| `cite_check` | Drop citations whose passage doesn't support the sentence | Decision 1 yes/no per sentence | E9 |
| `refuse` | Fixed message with the reason (blocked, not in sources) | none | |

Experiment E10 adds one conditional edge from `gate` back to `retrieve` (rewrite the query once before refusing); that loop is the main thing LangGraph gives you over plain function calls.

Every node is configurable (`off` is always an option), so each experiment is a config diff. State is one pydantic model: question, filters, hits, answer, citations, refused, reason, timings.

## The agent (`answer_v2`, ADR 0011)

```mermaid
flowchart TB
  IN[message + thread_id] --> GU[guard] --> CL{clarify?}
  CL -->|ambiguous| INT[[interrupt: ask user, resume with choice]] --> PL
  CL -->|clear| PL[planner: up to 3 sub-questions]
  PL --> AG[agent: Gemini function calling]
  AG -->|tool calls| TN[ToolNode: search_corpus, get_section, query_metadata, run_python]
  TN --> AG
  AG -->|draft ready| EV{evidence enough?}
  EV -->|no, budget left| AG
  EV -->|yes, or budget spent| ANS[answer + citations] --> CC[cite check] --> OUT[stream to UI]
  CP[(PostgresSaver checkpointer on Neon)] -. state per thread .- AG
```

The fixed pipeline above stays as `answer_v1`: the baseline in E11 and the fallback when the agent errors. The same read-only tools are also served over MCP at `/mcp`.

## Components

| Component | Responsibility | Key interface |
|---|---|---|
| `corpus` | Load JSONL, validate against `manifest.json` | `load_documents(sources) -> Iterator[Document]` |
| `sections` | Unstructured `partition_md` → elements; heading path from `Title` elements | `sectionize(doc) -> list[Section]` |
| `chunking` | Unstructured `chunk_elements` or `chunk_by_title` by config; attach record metadata (ADR 0010) | `chunk(doc, config) -> list[Chunk]` |
| `embedding` | Gemini embedding client with batching, retries and the cache | `embed(texts, kind="query"\|"doc") -> vectors` |
| `store` | SQL migrations, index build per version, dense / keyword / hybrid queries | `build_index(chunks, version)`, `search(query_vec, text, k, mode, filters)` |
| `rerank` | Cloudflare and Decision 1 behind one interface | `rerank(query, hits, k) -> list[Hit]` |
| `llm` | Provider interface (Gemini, Groq, fake); Decision 1 client | `LLM.generate(prompt, schema)`, `decide(question, options)` |
| `graph` | LangGraph nodes and edges; `answer(question, config)` | `answer() -> Answer` |
| `tools` | search_corpus, get_section, query_metadata (read-only SQL), run_python (Gemini code execution) | plain functions, wrapped as LangGraph tools and MCP tools |
| `agent` | `answer_v2` graph, checkpointer, clarify interrupt | `chat(thread_id, message)`, `resume(thread_id, choice)` |
| `mcp` | FastMCP server mounted at `/mcp` | MCP Streamable HTTP |
| `api` | FastAPI `/ask`, `/chat` (SSE), `/chat/resume`, `/health`, `/feedback`; Turnstile, rate limit, daily cap | HTTP JSON / SSE |
| `eval` | Dataset sync, evaluators, bootstrap CIs, judge cache | `studi eval run --config ... --split dev` |
| `web/` | Next.js static export: chat page with steps panel and clarify buttons, results page, sources page | `fetch(API_URL + '/ask')` |

**The rule that keeps this honest**: the API and the eval harness both call `answer()`. No logic lives only in the API.

## Data and versioning

- `data/cs-corpus/` (data git-ignored, manifest committed): input.
- Embedding cache (git-ignored Parquet): `sha256(text) + model + dims → vector`.
- Neon: one table set per index version (`chunks_<version>`), named by config, e.g. `heading500-gemb2-768`; a `request_log` table and a `daily_usage` counter.
- `configs/*.yaml`: one file per system variant (index version, node settings, k, models, prompt version).
- `eval/v1/` and `eval/redteam/`: frozen sets (committed), mirrored as LangSmith datasets.
- `runs/<date>-<variant>/`: per-question outputs, metrics with CIs, config, LangSmith experiment link.

## Hosting and services (all free tiers; limits in the ADRs)

| Piece | Where | ADR |
|---|---|---|
| UI | Netlify Free, Next.js static export (300 credits a month, hard limit) | 0005 |
| API | Render free web service (512 MB, sleeps after 15 min, ~1-min cold start) | 0006 |
| Vectors, text, logs | Neon Free (1 GB per project, no inactivity pause) | 0003 |
| Embeddings, LLM, Decision 1 | Gemini API (Groq as LLM fallback) | 0003, 0004 |
| Rerank | Cloudflare Workers AI or Decision 1 | 0003 |
| Traces, eval experiments | LangSmith Developer (5k traces a month) | 0007 |
| Bot protection | Cloudflare Turnstile | 0008 |
| CI/CD | GitHub Actions; Render and Netlify deploy from `main` | 0009 |

## Request path and latency budget (targets, to be measured, warm instance)

| Stage | Target p50 | Note |
|---|---|---|
| Guard (Decision 1) | < 300 ms | Google quotes 150 to 250 ms |
| Query embedding (Gemini) | < 300 ms | network call now, not local CPU |
| Hybrid SQL over ~30k chunks | < 100 ms | HNSW + BM25 index; first query after Neon idles is slower |
| Rerank top 20 | < 500 ms | hosted |
| Gate (Decision 1) | < 300 ms | can run in parallel with generation and cancel it |
| Generation | 1 to 3 s | dominates; stream later if needed |
| Citation check | < 500 ms | one batched call |

## Repo layout

```
studi/                      (GitHub: dsangule/studi)
  src/studi/                corpus, sections, chunking, embedding, store, rerank,
                            llm, graph, api, eval
  web/                      Next.js app (static export)
  configs/                  index and system variants (YAML)
  migrations/               SQL files
  eval/v1/, eval/redteam/   frozen eval and red-team sets
  runs/                     results cited in the README
  data/cs-corpus/           corpus (data git-ignored)
  docs/plan/, docs/adr/     plan and decisions
  tests/                    pytest with fakes; SQL tests on a Postgres container
  promptfoo/                red-team suite
  Dockerfile, pyproject.toml, uv.lock, netlify.toml, .github/workflows/
```

## What scales how (interview answers you should be able to give)

- **10x corpus**: ~300k chunks is about 2.5 GB per index version; move to Neon's paid tier or split by subject into separate tables; HNSW keeps queries fast. Re-embedding cost is about $12 by batch.
- **10x traffic**: the API is stateless, so add instances; the Gemini rate limit is the bottleneck, then Neon compute hours. Add a response cache keyed by normalised question + config.
- **Cost per query**: guard + route + gate + cite check (Decision 1, a few hundred tokens each) + one embedding + one generation. Write the formula with list prices in the README.
