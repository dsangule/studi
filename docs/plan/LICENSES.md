# Licenses: what you may do with each thing

Checked on 13 Dec 2026 by reading each license at its source. This is a reading of the terms, not legal advice.

## Corpus: openly licensed CS books and docs (chosen)

Full per-source table (license, authors, upstream commit) in `data/cs-corpus/README.md` and `manifest.json`. Every source allows copying, modification (conversion, chunking, summarising) and redistribution, with attribution. None is NonCommercial, NoDerivatives or AI-restricted.

| License family | Sources | What it asks of you |
|---|---|---|
| CC BY (2.5, 3.0, 4.0) | Computer Networks: A Systems Approach, Algorithms (Erickson), Open Data Structures, System Design Primer, RISC-V ISA manual, AOSA books, Kubernetes docs | Credit the authors, link the license, say you made changes |
| CC BY-SA (2.5, 3.0, 4.0) | SICP, Dive into Deep Learning, CS from the Bottom Up, MDN Web Docs | Same, plus: anything you redistribute that is *derived from these texts* (e.g. a cleaned copy) stays under the same license |
| MIT / Apache-2.0 / PostgreSQL / PSF | xv6 book, OpenDSA, Rust book, HF LLM course, PostgreSQL docs, Python docs | Keep the copyright and license notice with copies |

**What this means in practice**
- Every record already carries `license`, `license_url` and an `attribution` line that includes the "changes made" note. Show the attribution next to each citation in the UI, and keep the corpus README with any copy of the data.
- You may publish the demo, ship the index, and quote passages in answers.
- Your own code stays MIT. ShareAlike applies to redistributed copies of those texts, not to your application code or your eval set's own wording.
- Don't use the projects' logos or imply endorsement.

## Eval sources

- Your own questions: yours, license them as you like (CC BY 4.0 is a good choice).
- Exercises reused from corpus books: same license as the book; keep `source` pointing at the document and credit the book in `eval/README.md`.
- Not used: GATE and university past papers, interview-prep sites, Stack Overflow (see EVAL.md for why).

## Corpora rejected, and why

| Corpus | Reason |
|---|---|
| NCERT textbooks | NCERT e-content license (https://epathshala.nic.in/pages.php?id=license&ln=en): "No person is permitted to adapt, translate, alter, summarize, or make any derivation" without written permission |
| OpenStax | Moved to CC BY-NC-SA (https://openstax.org/license); the Chemistry 2e preface forbids ingestion "into large language models or generative AI offerings without OpenStax's prior written permission" |
| FAA handbooks | License fine (US Government public domain), but you preferred a CS corpus |
| SystemsApproach side books (TCP CC, SDN, 5G, Private 5G, Ops) | CC BY-NC-ND 4.0 |
| Discrete Mathematics: An Open Introduction (4th ed.+) | CC BY-NC-SA |
| OSTEP, Dive into Systems, Crafting Interpreters, Pro Git, Think series, os01 | Free to read but NC/ND, all rights reserved, or no license |
| Wikipedia | License fine (CC BY-SA 4.0) but the build session couldn't reach it; good future addition |

## Libraries and models

| Item | License | OK for a public open-source portfolio project? |
|---|---|---|
| pdfplumber | MIT | Yes |
| pypdfium2 | Apache-2.0 / BSD-3 | Yes |
| docling (code) | MIT | Yes. Check its downloaded layout/table models' cards for their licenses |
| marker | GPL-3.0 code; model weights have their own restrictive terms | Check before using |
| PyMuPDF | AGPL-3.0 (or paid commercial) | Only if your whole app is AGPL-compatible open source |
| unstructured (`[md]` extra only) | Apache-2.0 | Yes. The `[pdf]`/`[all-docs]` extras pull in local layout/OCR models: not used |
| LangGraph | MIT | Yes |
| langgraph-checkpoint-postgres | MIT | Yes |
| mcp (MCP Python SDK) | MIT | Yes |
| langchain-mcp-adapters (optional) | MIT | Yes |
| agentevals | MIT | Yes |
| sqlglot | MIT | Yes |
| E2B SDK (fallback sandbox) | Apache-2.0 SDK; hosted service under E2B terms ($100 one-time free credits) | Yes |
| Gemini code execution tool | Google API terms; no fee beyond tokens | Yes |
| langchain-core (LangGraph dependency) | MIT | Yes |
| google-genai SDK | Apache-2.0 | Yes |
| pgvector | PostgreSQL License | Yes |
| psycopg | LGPL-3.0 | Yes, as a dependency you don't modify |
| FastAPI | MIT | Yes |
| slowapi | MIT | Yes |
| Next.js | MIT | Yes |
| promptfoo | MIT | Yes |
| Ragas (optional cross-check) | Apache-2.0 | Yes |
| Local models (bge, MiniLM, docling layout models, fastembed) | various | Not used: no local models (ADR 0003) |
| jina-reranker-v2-base-multilingual | CC BY-NC 4.0 | **No**: non-commercial (and local) |
| Gemini API free tier | Google's API terms; free-tier inputs may be used to improve Google products | Fine here: the inputs are openly licensed passages and anonymous questions. Don't send anything personal |
| Groq free tier | Groq terms + each open-weight model's license | Fine for a demo; check the specific model's license |
| Gemini embeddings, Gemini Decision 1 | Google's API terms (same free-tier data note) | Yes |
| Hosted services: Neon, LangSmith, Netlify, Render, Cloudflare Workers AI + Turnstile | Each provider's terms; free plans | Yes; no personal data is stored, and the corpus licenses allow storing the text in a hosted database |
| Hosting (Cloud Run, Render, HF Spaces) | Provider terms | Yes; the corpus licenses allow shipping the corpus and index, with attribution. HF Docker Spaces now need a paid plan (ADR 0006) |

**Before you add any other dependency**: check its license on its repo or PyPI page and add a row here. Your own code: MIT.
