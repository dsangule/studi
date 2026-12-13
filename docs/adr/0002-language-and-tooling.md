# 2. Python 3.12 + LangGraph for the backend, TypeScript only for the web app

Status: accepted · 2026-12-13 (revised: LangGraph requested by Devansh)

## Decision
- Backend and eval: Python 3.12, `uv` (env + lockfile), `ruff`, `pytest`, `pydantic` for configs and API models, YAML configs. One installable package `src/studi/`.
- **Orchestration: LangGraph** (MIT). The question-answering pipeline is one compiled `StateGraph` (nodes and edges in `docs/architecture.md`). `answer(question, config)` is a thin wrapper around `graph.invoke(...)`; the API and the eval harness both call it.
- **What stays hand-written**: chunking, the SQL for dense/BM25/hybrid retrieval, prompts, citation mapping and metrics. Use LangGraph for control flow, state and tracing, not LangChain's retriever or vector-store classes. Those classes hide exactly what an interviewer will ask you to explain.
- Model calls inside nodes use the official `google-genai` SDK behind the small provider interface of ADR 0004 (so a fake can replace it in tests). LangGraph traces every node to LangSmith automatically (ADR 0007).
- Web app: TypeScript, Next.js (ADR 0005). It never calls a model; it only calls the API.

## Alternatives
- Plain Python functions, no framework (the previous draft): least magic, but you asked for LangGraph, and conditional edges (refuse early, retry retrieval) plus free tracing are a fair reason.
- LangGraph.js inside Next.js route handlers on Netlify (one TypeScript codebase, no Render): possible, but the eval, statistics and data tooling are much stronger in Python, and Netlify Free's 300 credits a month are thin for server functions (ADR 0005).
- LlamaIndex: good retrieval abstractions, but they replace the retrieval code you want to own.

## Consequences
- LangGraph pulls in `langchain-core`; pin versions in `uv.lock` and upgrade on purpose.
- Keep every node a plain function `(state) -> partial state` that you can unit-test without the graph.
