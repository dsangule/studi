# 3. Retrieval: Gemini embeddings + Neon Postgres (pgvector + BM25), hybrid with RRF, hosted rerank

Status: accepted · 2026-12-13 (revised: no local models, Gemini embeddings, hosted vector store)

## Context
Devansh's rules: **Gemini embeddings, no local models anywhere**, free hosted storage. The index has to survive a demo that nobody opens for a month. Checked 13 Dec 2026 (vendor docs where readable, otherwise third-party comparisons dated Oct to Nov 2026; recheck on sign-up):

| Store | Free limits | Idle behaviour | Card | Keyword/BM25 |
|---|---|---|---|---|
| **Neon Postgres** | 1 GB per project, 20 GB per account, 100 CU-hours per project per month | **No pause for inactivity**; compute scales to zero after 5 idle minutes and wakes on the next query | No | Yes: Postgres full-text search built in; BM25 via Neon's `lakebase_text` extension (GA Sep 2026; free-plan availability not confirmed) |
| Qdrant Cloud | 1 GB RAM / 4 GB disk cluster | Suspended after 1 week unused, deleted after 4 | Reported no | Sparse vectors |
| Supabase (pgvector) | 500 MB database | Paused after 1 week inactive | No | Postgres full-text |
| Weaviate Cloud | 100k objects | Suspended after 7 days, deleted after 30 | No | BM25 hybrid |
| MongoDB Atlas M0 | 512 MB | Paused after 30 days with no connections | No | Atlas Search full-text |
| Pinecone Starter | 2 GB, 1M reads / 2M writes a month | None reported | Reported no | Sparse-dense hybrid |
| Upstash Vector | 1 GB, 10k queries+updates a day | None reported | Only to upgrade | No |
| Cloudflare Vectorize | 5M stored dimensions (~6,500 vectors at 768) | None reported | No | No; too small anyway |

## Decision
- **Embeddings: `gemini-embedding-2`** at **768 dimensions** (`output_dimensionality`; the model supports 128 to 3072 and normalises truncated vectors). 8,192-token input limit. It has no `task_type` field; put the task in the text instead: queries as `task: search result | query: {q}`, chunks as `title: {heading path} | text: {chunk}`. Model name and dimensions live in config.
  - Cost: about $0.20 per 1M tokens, $0.10 with the Batch API (third-party price list, 13 Dec 2026; check Google's pricing page). The full corpus is about 11 to 12M tokens, so one full embedding is roughly **$1.20 by batch**. Google publishes no free-tier limits for it; community reports for the older model are about 100 requests/min, 30k tokens/min and 1,000 requests/day, which makes the full corpus slow on the free tier. Do the 5 core sources on the free tier first; pay about a dollar for the full-corpus batch when you get to E4.
  - **Embedding cache**: store every vector keyed by `sha256(chunk text) + model + dims` (a Parquet file on your laptop, git-ignored). Rebuilding an index after a change you didn't make to the text costs nothing.
  - Free-tier inputs may be used by Google to improve its products; fine for a public corpus and anonymous questions.
- **Store: Neon Postgres (free plan)**, one database holding chunks, metadata, vectors, the BM25 index and request logs.
  - Vectors as `halfvec(768)` (pgvector) with an HNSW index: about 1.5 KB per chunk, so about 250 MB per index version including text and indexes for ~30k chunks. That fits 2 to 3 versions in the 1 GB project; drop old versions, or put an experiment's index in a second free project.
  - Keyword side: `lakebase_text` BM25 if your Neon project offers it; otherwise Postgres `tsvector` with `ts_rank_cd`. Call the second one "Postgres full-text ranking", not BM25, in the write-up.
  - Hybrid: two SQL queries (top 50 dense, top 50 keyword) fused by reciprocal rank fusion in Python. Each index version is its own table set (`chunks_<version>`), named by config.
- **Rerank (hosted only)**: behind one `rerank()` interface with a short timeout and fallback to "no rerank". Candidates for experiment E6: Cloudflare Workers AI `bge-reranker-base` (Devansh's pick for production; reported 10,000 free Neurons a day) and **Gemini Decision 1** (calibrated probabilities, $0.10 per 1M input tokens, no-cost tier in AI Studio; one non-peer-reviewed benchmark ranked it 24th of 31 rerankers and saw Google's content filter block 6.8% of queries, so treat a blocked call as "no rerank"). Decision 1 is also the router (E5), refusal gate (E7), citation checker (E9), injection guard (ADR 0008) and a judge candidate (ADR 0007).
- **No local models**: no fastembed, sentence-transformers, ONNX or cross-encoders anywhere, including experiments.

## Alternatives
- **Pinecone Starter** (runner-up): no idle pause reported, real sparse-dense hybrid, 2 GB. But chunk text and logs need a second store, and you learn less SQL.
- **Qdrant Cloud**: best vector features, but the free cluster is suspended after a week unused and deleted after four.
- `gemini-embedding-001` (text-only, $0.15 per 1M, 2,048-token limit, supports `task_type`): run it once in E1 as a comparison, not as the default.

## Consequences
- Every query costs one embedding call (about 20 tokens), so retrieval needs network and quota, and the free-tier rate limit also caps your eval speed. Cache query embeddings for eval items.
- Neon's compute wakes in well under the Render cold start, so it adds no visible delay to the demo; measure it anyway.
- Changing chunking or embedding model means re-embedding (cached where text is unchanged) and a new table set; no Docker rebuild.
