"""Multi-agent system (no LangGraph): manager + search LLM + math LLM."""

import json
import re
import sys

from common import DEFAULT_QUERY, TokenTracker, chat, run_tool_loop
from tools import CALC_TOOL, SEARCH_TOOL

NOTES_FILE = "notes.md"
MAX_ROUNDS = 8
HELPER_MAX_ATTEMPTS = 3

MANAGER_SYSTEM = """You are a MANAGER. You have NO tools and cannot search or calculate.
Your only job is to decide the next step by delegating to a helper:
- "search": the search helper can only do web searches.
- "math": the math helper can only do calculations.
- "final": you have everything needed; give the final answer.
Helpers have no memory, so put every needed number/fact inside the task text.
Read the NOTES (results from helpers so far) before deciding.
Respond ONLY with JSON:
{"action": "search" | "math" | "final", "task": "<task for helper>", "answer": "<final answer if action is final>"}"""

SEARCH_SYSTEM = (
    "You are a search specialist. You only have the web_search tool. "
    "Do the search once, take the first reasonable result, and reply with "
    "the facts briefly. Do not re-verify."
)
MATH_SYSTEM = (
    "You are a math specialist. You only have the calculate tool. Use "
    "calculate for every step; never compute in your head. Reply with the result briefly."
)


def ask_manager_llm(tracker, question, notes, force_final=False):
    user = f"QUESTION:\n{question}\n\nNOTES SO FAR:\n{notes or '(empty)'}"
    if force_final:
        user += "\n\nYou must choose action 'final' now."
    msg = chat(
        tracker,
        messages=[
            {"role": "system", "content": MANAGER_SYSTEM},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
    )  # no tools passed to manager
    text = msg.content or ""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                pass
        return {"action": "final", "answer": text}


def ask_search_llm(tracker, task):
    messages = [
        {"role": "system", "content": SEARCH_SYSTEM},
        {"role": "user", "content": task},
    ]
    return run_tool_loop(
        tracker, messages, [SEARCH_TOOL], HELPER_MAX_ATTEMPTS, "search"
    )


def ask_math_llm(tracker, task):
    messages = [
        {"role": "system", "content": MATH_SYSTEM},
        {"role": "user", "content": task},
    ]
    return run_tool_loop(tracker, messages, [CALC_TOOL], HELPER_MAX_ATTEMPTS, "math")


def run(query):
    tracker = TokenTracker("Multi agent")
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        f.write("")  # fresh notes file
    for step in range(1, MAX_ROUNDS + 1):
        with open(NOTES_FILE, encoding="utf-8") as f:
            notes = f.read()
        d = ask_manager_llm(tracker, query, notes, force_final=(step == MAX_ROUNDS))
        action, task = d.get("action"), d.get("task", "")
        print(f"  [manager] round {step}: {action} | {task[:90]}")
        if action == "final" or action not in ("search", "math"):
            return d.get("answer", ""), tracker
        helper = ask_search_llm if action == "search" else ask_math_llm
        result = helper(tracker, task)
        with open(NOTES_FILE, "a", encoding="utf-8") as f:
            f.write(
                f"## Step {step} ({action} helper)\nTask: {task}\nResult: {result}\n\n"
            )
    return "Manager did not finish.", tracker


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or DEFAULT_QUERY
    ans, tr = run(q)
    print("\nANSWER:", ans)
    tr.report()
