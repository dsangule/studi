# 5. FastAPI on Render + Next.js (static export) on Netlify

Status: accepted · 2026-12-13 (revised: Next.js on Netlify requested by Devansh)

## Decision
- **API**: FastAPI with `POST /ask` and `GET /health`, on Render free (ADR 0006). `/ask` calls `answer()` (the LangGraph graph). Response: answer, citations (source title, section path, link, license, attribution), refused flag, refusal reason, per-node timings, trace id.
- **Web**: Next.js (App Router, TypeScript) built as a **static export** (`output: 'export'`) and hosted on **Netlify Free**. The browser calls the Render API directly; CORS allows only the Netlify domain and `localhost`. Pages: ask page, an "about / results" page that renders the README results table, and a sources page with every source's license and attribution.
- Render answers as Markdown text without raw HTML (no `dangerouslySetInnerHTML`, no `rehype-raw`), so a crafted answer cannot inject script.
- While the API cold-starts (~1 minute), the page polls `/health` and shows "waking the server up".
- Cloudflare Turnstile widget on the ask form (free), token verified by the API (ADR 0008).

## Why static export
Netlify Free is **300 credits a month with a hard limit; when they run out, every site on the account is paused until the next cycle**. Costs per Netlify docs: production deploy 15 credits, 1 GB bandwidth 20 credits, 10,000 requests 2 credits, 1 GB-hour of function compute 10 credits; deploy previews and branch deploys are free. A static export uses no functions, so credits go only to deploys and bandwidth. Next.js route handlers or server rendering would run as Netlify Functions (60-second sync limit) and spend credits on every question.

## Consequences
- Budget about 10 production deploys a month (150 credits) and keep the rest for bandwidth. Deploy production only from `main`, and skip builds when `web/` didn't change (ADR 0009).
- No server-side secrets in the web app; everything secret stays in the API.

## Alternatives
- GitHub Pages with one HTML file (previous draft): simpler, but you asked for Next.js, and a real front end is useful proof.
- Next.js with route handlers proxying to the API on Netlify: hides the API URL, but spends credits per question. Not worth it.
- Vercel Hobby: the natural Next.js host, but you chose Netlify.
