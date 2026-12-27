# Studi

[![ci](https://github.com/dsangule/studi/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/dsangule/studi/actions/workflows/ci.yml)

Studi is a grounded computer-science question-answering system. Ask a CS question and it should answer with section-level citations from openly licensed textbooks and docs, or refuse when the sources don't cover it. A hand-labelled eval set and measured experiments (chunking, hybrid retrieval, reranking, refusal gating) are the point of the project.

> **Status: early.** The corpus and the design are done. The retrieval, answering, eval and web app are **planned, not built**.

## What exists today

| Piece | State |
|---|---|
| Corpus: 17 openly licensed CS books and docs sets, about 8.3M words in 5,624 documents ([manifest](data/cs-corpus/manifest.json), [build script](data/cs-corpus/tools/build_corpus.py)) | Built. The cleaned JSONL is gitignored; rebuild it with the script |
| Plan, architecture, license review, 11 accepted ADRs | Written ([plan](docs/plan/PLAN.md), [architecture](docs/architecture.md), [ADRs](docs/adr/), [licenses](docs/plan/LICENSES.md)) |
| Python 3.12 package with a `studi hello` CLI, ruff, one smoke test | Built |
| Chunking, embeddings, index, hybrid retrieval, reranking | Planned |
| Answer pipeline (LangGraph), refusal gate, citation check | Planned |
| Eval set (about 200 labelled questions) and experiment write-up ([eval plan](docs/plan/EVAL.md)) | Planned |
| FastAPI backend and Next.js UI | Planned |
| Tool-using agent with memory | Planned |

## Planned design

Everything below is decided in the ADRs but not implemented.

- **Models:** hosted APIs only (Gemini for embeddings and generation, Groq as fallback). No local models.
- **Retrieval:** Unstructured for chunking, Neon Postgres with pgvector and BM25, fused by reciprocal rank fusion, then a hosted reranker.
- **Pipeline:** one LangGraph graph per question: guard, route, retrieve, rerank, gate, generate, citation check.
- **Eval:** LangSmith datasets with bootstrap confidence intervals, so each experiment is a config diff with a number.
- **Hosting:** everything on free tiers (Render, Netlify, Neon).

## Corpus and licenses

All 17 sources allow copying, modification and redistribution with attribution (CC BY, CC BY-SA, MIT, Apache-2.0, PostgreSQL and PSF licenses). Each record carries its license and attribution line. See [`data/cs-corpus/README.md`](data/cs-corpus/README.md) for the source list and record format, and [`docs/plan/LICENSES.md`](docs/plan/LICENSES.md) for what each license asks of you.

## Development

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run studi hello
uv run pytest
uv run ruff check .
```

Copy `.env.example` to `.env` for API keys once the pipeline lands. Nothing reads them yet.

## Contributing

Issues are tracked in GitHub Issues. Domain terms are in [`CONTEXT.md`](CONTEXT.md).

## License

Code is under the [MIT License](LICENSE). Corpus content keeps its original licenses, listed in the manifest.
