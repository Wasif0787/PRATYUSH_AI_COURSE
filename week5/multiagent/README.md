# Single-Agent vs Multi-Agent (no LangGraph)

Groq (GPT-OSS) + Tavily search + safe calculator. Compares token usage.

## Files
- `tools.py` – Tavily search + calculator and their tool schemas
- `common.py` – Groq client, token tracker, tool-calling loop
- `single_agent.py` – one LLM, two tools, max 5 attempts
- `multi_agent.py` – manager (no tools) + search LLM + math LLM, `notes.md` tracking
- `compare.py` – runs both and prints the token comparison

## Run
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
# open .env and paste your GROQ_API_KEY and TAVILY_API_KEY

python single_agent.py          # single agent only
python multi_agent.py           # multi agent only (writes notes.md)
python compare.py               # both + comparison table
python compare.py "your own query here"
```

Get keys: console.groq.com and app.tavily.com (both free).
If you hit Groq free-tier rate limits, the code waits and retries automatically.