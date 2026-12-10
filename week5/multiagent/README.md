# Single-Agent vs Multi-Agent (no LangGraph)

Groq (GPT-OSS) + Tavily search + safe calculator. Compares token usage.

## Files
- `tools.py` – Tavily search + calculator and their tool schemas
- `common.py` – Groq client, token tracker, tool-calling loop
- `single_agent.py` – one LLM, two tools, max 5 attempts
- `multiagent.py` – manager (no tools) + search LLM + math LLM, `notes.md` tracking
- `compare.py` – runs both and prints the token comparison

## Run
```bash
uv run python single_agent.py          # single agent only
uv run python multiagent.py            # multi agent only (writes notes.md)
uv run python compare.py               # both + comparison table
uv run python compare.py "your own query here"
```

Get keys: console.groq.com and app.tavily.com (both free).
If you hit Groq free-tier rate limits, the code waits and retries automatically.