"""Single-agent system: one LLM, two tools, max 5 attempts."""

import sys

from common import DEFAULT_QUERY, TokenTracker, run_tool_loop
from tools import CALC_TOOL, SEARCH_TOOL

MAX_ATTEMPTS = 5
SYSTEM = (
    "You are a helpful assistant with two tools: web_search (for facts) and "
    "calculate (for ALL math; never compute in your head). Use the tools as many "
    "times as needed, then give a short final answer. Do not re-verify facts; "
    "take the first reasonable number."
)


def ask_llm(question, tracker):
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question},
    ]
    return run_tool_loop(
        tracker, messages, [SEARCH_TOOL, CALC_TOOL], MAX_ATTEMPTS, "single"
    )


def run(query):
    tracker = TokenTracker("Single agent")
    answer = ask_llm(query, tracker)
    return answer, tracker


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or DEFAULT_QUERY
    ans, tr = run(q)
    print("\nANSWER:", ans)
    tr.report()
