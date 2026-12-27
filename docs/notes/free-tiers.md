# Free tiers

Read from each service's public pages on 2026-12-27. Check your account dashboard before relying on a number.

| Service | Free limits | Source |
|---|---|---|
| Gemini API | Per minute requests / tokens / per day requests: `gemini-embedding-2` 100 / 30K / 1K; 3.5 Flash Lite 15 / 250K / 500; 3.1 Flash Lite 15 / 250K / 500; Decision 1 200 / 50K / 10K; Gemma 4 31B 30 / 16K / 14.4K. Daily quota resets at midnight Pacific. From the account dashboard. | [AI Studio](https://aistudio.google.com/rate-limit) |
| Neon | 100 CU-hours per project per month, 1 GB storage per project, 10 branches per project, 5 GB egress, scales to zero after 5 min. No card. | [pricing](https://neon.com/pricing) |
| LangSmith | 5,000 free traces per month, then pay-as-you-go. 14-day retention, 1 seat. Whether a card is required: **not checked**. | [pricing](https://www.langchain.com/pricing) |
| Cloudflare Workers AI | 10,000 neurons per day, resets 00:00 UTC. | [pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) |
| Cloudflare Turnstile | 20 widgets, 10 hostnames per widget. | [plans](https://developers.cloudflare.com/turnstile/plans/) |
| Groq | `gpt-oss-120b`, `gpt-oss-20b`, `qwen3.8-27b`: 30 requests/min, 1K/day, 8K tokens/min, 200K tokens/day. `gpt-oss-safeguard-20b`: 3/min, 1K/day, 2K tokens/min, 200K/day. `llama-prompt-guard-2` (22m, 86m): 30/min, 14.4K/day, 15K tokens/min, 500K/day. From the account dashboard. | [limits](https://console.groq.com/settings/limits) |
| Render | 750 instance hours per month, 0.1 CPU / 512 MB, sleeps after 15 min idle, about 1 min to wake. | [free](https://render.com/docs/free) |
| Netlify | 300 credits (production deploy 15, bandwidth 20 per GB, 2 per 10k requests). | [pricing](https://www.netlify.com/pricing/) |
| GitHub Actions | Standard runners are free for public repos. | [billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) |

## Neon extensions

On the free plan (Postgres 18.7), both work: `vector` 0.8.7 and `lakebase_text` 0.1.3. E3 can use BM25.
