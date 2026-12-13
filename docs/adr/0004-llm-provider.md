# 4. LLM behind a small provider interface; Gemini free tier first

Status: accepted · 2026-12-13

## Decision
- One `LLM` interface (official `google-genai` SDK for Gemini, called from LangGraph nodes) with three implementations: Gemini (default, free tier), Groq (fallback, free tier), and a deterministic fake for tests and CI.
- Structured JSON output (answer, cited chunk ids, refused flag). Citations, links and attributions are filled in by code from chunk ids, never written by the model.
- Retries with backoff on 429/5xx, a hard timeout, token counting on every call, and a judge model that differs from the generator where the free tiers allow.
- Model names live in config, because free-tier models change often (several Gemini models were deprecated or re-priced on 1 Dec 2026). Check ai.google.dev for current free models and limits before M3.

## Alternatives
- Local models (Ollama etc.): ruled out (no local models anywhere).
- Paid OpenAI/Anthropic: better, but costs money; keep the interface so you can switch.

## Consequences
Free-tier prompts may be used by Google to improve its products; fine here (public corpus, anonymous questions, no accounts). Don't send anything personal.
