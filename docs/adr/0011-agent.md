# 11. From pipeline to agent: tools, planning, memory, MCP, human in the loop, agent evals

Status: accepted · 2026-12-13 (requested by Devansh: "Add all these and tech needed for each, all free")

## Context
The graph in ADR 0002 is a fixed pipeline: every question takes the same path. That is a good RAG system but not an agent. An agent decides its own next step: which tool to call, whether the evidence is enough, when to ask the user, when to stop. Rules still apply: free, hosted models only, licenses checked (13 Dec 2026).

## Decision
Keep the fixed pipeline as **`answer_v1`** (the baseline, and the fallback when the agent fails or hits its budget). Build the agent as **`answer_v2`**, a second LangGraph graph over the same tools, and compare them on the same eval (E11). Both are callable by the API and the eval harness.

### 1. Tool use
The agent node is Gemini with **function calling**; LangGraph's `ToolNode` runs the calls.

| Tool | Does | Tech (all free) | Guard rails |
|---|---|---|---|
| `search_corpus(query, k, subject?)` | Hybrid retrieval + rerank (the v1 retrieve and rerank nodes as a function) | Neon, Gemini embeddings, Cloudflare / Decision 1 | k ≤ 10 |
| `get_section(section_id)` | Full text of a section, to read around a hit | Neon | one section, size-capped |
| `query_metadata(sql)` | Read-only SQL over a small catalogue: sources, documents, sections, licenses, chunk counts ("which sources cover B-trees?", "how many PostgreSQL pages mention VACUUM?") | Neon; `sqlglot` (MIT) parses the SQL and allows a single `SELECT` on whitelisted views only | separate Postgres role with `SELECT` on views only, `statement_timeout` 2 s, 50-row limit |
| `run_python(task)` | Work out a CS example: subnet maths, a page-replacement or scheduling trace, a Big-O count, running a snippet from the Python docs | **Gemini code execution** tool (runs in Google's sandbox; no extra fee beyond tokens; 30 s limit; Python only; fixed libraries). Gemini 3 and 4 models can combine it with function calling | code never runs on your server; output is shown as "computed", not cited |

Fallback for `run_python` if Gemini's code execution isn't on your free tier: **E2B** Hobby (Apache-2.0 SDK; free with $100 one-time credits, 1-hour sessions, 10 concurrent; usually no card, some accounts are asked for a one-time $5 verification).

### 2. Planning and loops
- **Planner node**: for a multi-part question, Gemini writes up to 3 sub-questions as structured output; a simple question goes straight to the agent.
- **Agent loop**: agent → tools → agent, until it answers or hits the **step budget** (default 6 tool calls; E12 tests 2 / 4 / 8).
- **Evidence check** before answering: Gemini Decision 1 "do the gathered passages answer every sub-question?". If not, and budget remains, back to the agent with the gap named; otherwise answer what is supported and say what isn't.
- Hitting the budget is a refusal with a reason, never a silent guess.

### 3. Conversation memory
- **LangGraph checkpointer `PostgresSaver`** (`langgraph-checkpoint-postgres`, MIT) on the same Neon database; `thread_id` is a random id kept in the browser's `localStorage`. No accounts.
- Follow-ups ("and how does that compare with UDP?") are rewritten into stand-alone questions from the history before retrieval.
- Keep the last 6 turns plus a running summary in state, so prompts don't grow without limit.
- Delete threads older than 7 days (a daily SQL job from GitHub Actions), and say so in the UI. Watch Neon's 1 GB.

### 4. MCP server
- Expose the read-only tools (`search_corpus`, `get_section`, `list_sources`) as an **MCP server** with the official MCP Python SDK (`mcp`, MIT, `FastMCP`), using Streamable HTTP mounted at `/mcp` on the same FastAPI app on Render. Same rate limit and daily cap as `/ask`. No SQL or code tools over MCP.
- Test with MCP Inspector (`npx @modelcontextprotocol/inspector`) and by adding it as a custom connector in Claude or another MCP client; record a short demo.
- Optional: `langchain-mcp-adapters` (MIT) to have your own agent call the tools through MCP, to show both sides.

### 5. Human in the loop
- **Clarify node**: Gemini Decision 1 yes/no "is this question ambiguous for this corpus?" (e.g. "explain paging", which could mean OS memory paging or pagination in SQL). Above the threshold, LangGraph **`interrupt()`** pauses the graph and returns a clarifying question with up to 3 options; the UI shows them; the answer resumes the graph with `Command(resume=...)`. Needs the checkpointer above.
- Threshold tuned in E14: asking too often is as bad as guessing wrong.

### 6. Agent evals
- In LangSmith (ADR 0007), with **`agentevals`** (MIT, LangChain) for trajectory evaluators plus your own code:
  - task success (same correctness/faithfulness judge as v1),
  - tool-choice accuracy (expected tools vs called tools; `agentevals` trajectory match in "superset" or "unordered" mode),
  - steps per task, tokens and cost per task, p50/p95 latency,
  - clarification precision and recall (asked when it should, didn't when it shouldn't),
  - multi-turn success on follow-up conversations.
- New eval items in `eval/agent/` (EVAL.md section 7).

## API and UI changes
- `POST /chat` `{thread_id, message}` streams graph events (Server-Sent Events): tool calls, clarifying question, final answer with citations. `POST /chat/resume` `{thread_id, choice}`. `POST /ask` stays as the v1 single-shot endpoint.
- The Next.js page becomes a chat: message list, a collapsible "steps" panel showing each tool call (good for demos), clarify buttons, citations with license.

## Costs and limits
- An agent run makes several model calls (guard, clarify, planner, 2 to 6 agent turns, evidence check, cite check). The global daily cap (ADR 0008) counts every model call, not every question. Measure cost per task in E11; it's an interview number.
- Free-tier generation limits apply per model; put the agent on the cheapest Gemini model that passes the eval, and keep model names in config.

## Alternatives
- `create_react_agent` from `langgraph.prebuilt`: quicker, but hides the loop you want to explain. Write the graph yourself; `ToolNode` is fine.
- A multi-agent setup (supervisor plus sub-agents): more moving parts than this corpus needs.
- E2B or Modal as the main code sandbox: real sandboxes, but credits are one-off; Gemini code execution is free beyond tokens.
