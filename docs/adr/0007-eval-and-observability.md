# 7. Eval harness on LangSmith datasets + own metrics; LangSmith for tracing

Status: accepted · 2026-12-13 (revised: LangSmith requested by Devansh)

## LangSmith free (Developer) plan, checked 13 Dec 2026
1 seat; up to 5,000 base traces a month, then pay-as-you-go; base traces kept 14 days; online and offline evals, datasets and annotation queues included. The pricing page also says "Free for new users until 12/31", so check what applies when you sign up, and whether overage needs a card.

## Decision
- **Tracing**: LangSmith via environment variables (`LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`). LangGraph traces each node; tag runs with index version, config name and git SHA. Production traffic goes to project `studi-prod`, evals to `studi-eval`.
- **Eval harness = LangSmith datasets + `evaluate()` with your own evaluators**:
  - `eval/v1/items.jsonl` in git stays the source of truth; `studi eval sync` uploads it as a LangSmith dataset (one dataset version per eval version).
  - `studi eval run --config configs/x.yaml --split dev` calls `evaluate(answer_fn, data=..., evaluators=[...])`. Evaluators are your code: section hit@1/@5, recall@5, MRR, doc-level hit@5, refusal correctness, citation accuracy, injection blocked; plus an LLM judge for correctness and faithfulness.
  - The same command also writes per-question rows to `runs/<date>-<variant>/` and computes **bootstrap 95% CIs** locally; LangSmith compares experiments side by side but does not give you CIs.
  - Judge: two candidates (a prompted Gemini judge, and Gemini Decision 1 rubric scores), validated on 50 hand labels with Cohen's kappa; cache judge outputs. If Decision 1 wins, generate reported answers with a non-Google model so Google isn't grading Google.
- **Trace budget**: one eval question is about one trace. 200 questions x 25 runs is the whole 5,000. So run sweeps on the 80-question dev set, set `LANGSMITH_TRACING=false` for exploratory sweeps (results still go to `runs/`), and trace only runs you report. Sample production tracing at 100% until you near the limit, then lower it.
- **Monitoring**: LangSmith dashboards for latency per node, error rate, token use and refusal rate. One JSON log line per request to stdout too (Render keeps recent logs), with the trace id.
- **Feedback**: thumbs up/down in the UI posted to `/feedback`, recorded as LangSmith feedback on the trace. No personal data; no accounts.

## Alternatives
- Ragas or DeepEval as the harness: their metrics are LLM prompts you can't defend as well as your own; keep Ragas as an optional cross-check at the end (EVAL.md section 6).
- Langfuse (open source, free cloud tier): good, but you chose LangSmith, and it pairs natively with LangGraph.
- Own harness only (previous draft): still the core; LangSmith adds the experiment UI and traces you can show in an interview.
