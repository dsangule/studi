# 6. Hosting the demo

Status: accepted · 2026-12-13

## Context (checked 13 Dec 2026)
- Hugging Face Spaces: CPU Basic is 2 vCPU / 16 GB, but the docs now say "Gradio and Docker Spaces run on compute and require a paid plan to create" (PRO, ~$9/month). Static Spaces stay free.
- Render free web service: 512 MB RAM, no credit card, spins down after 15 minutes idle, cold start "about one minute", 750 free instance hours a month.
- Google Cloud Run: free tier per month of 2 million requests, 180,000 vCPU-seconds and 360,000 GiB-seconds (request-based billing); scales to zero; needs a Google Cloud billing account with a card.
- Development and evaluation run on your laptop regardless; hosting only matters from M8.

## Options
| Option | Cost | Fits | Downsides |
|---|---|---|---|
| **Google Cloud Run** (recommended) | Free within quota; card required | 1 to 2 GiB per instance: small model, reranker and index fit comfortably; cold start seconds, not a minute | Card on file; set a budget alert and max instances = 1 |
| Render free | Free, no card | 512 MB: small embedding model + index only, no reranker in production | ~1-minute cold start after 15 idle minutes; a recruiter may give up |
| Hugging Face Spaces (PRO) | ~$9/month | 16 GB: anything fits, easiest deploy | Paid |

## Decision
**Render free web service** (chosen by Devansh, 13 Dec 2026): no card, no cost.

## Consequences (revised 13 Dec 2026: no local models, index in Neon, UI on Netlify)
- **Memory**: with embeddings, rerank and vector search all hosted, the container is just FastAPI + LangGraph + HTTP clients, well inside 512 MB. Measure peak RSS in M8 anyway and record it.
- **Cold start ~1 minute** after 15 idle minutes. The Next.js page on Netlify (ADR 0005) loads instantly and shows "waking the server up" while it polls `/health`. Say so in the README.
- The image holds no index; the API reads Neon (ADR 0003). Request logs go to stdout and LangSmith (ADR 0007).
- If cold starts hurt the demo, the fallback is Google Cloud Run (needs a card; budget alert; max instances 1).
