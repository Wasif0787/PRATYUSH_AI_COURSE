"""Run both systems on the same query and compare token usage."""

import sys

import multi_agent
import single_agent
from common import DEFAULT_QUERY

q = " ".join(sys.argv[1:]) or DEFAULT_QUERY
print("QUERY:", q, "\n")

print("=== SINGLE AGENT ===")
s_ans, s = single_agent.run(q)
print("ANSWER:", s_ans, "\n")

print("=== MULTI AGENT ===")
m_ans, m = multi_agent.run(q)
print("ANSWER:", m_ans, "\n")

print("=== TOKEN COMPARISON ===")
print(f"{'':14}{'LLM calls':>10}{'Prompt':>10}{'Completion':>12}{'Total':>10}")
for t in (s, m):
    print(f"{t.name:14}{t.calls:>10}{t.prompt:>10}{t.completion:>12}{t.total:>10}")
more, less = (m, s) if m.total > s.total else (s, m)
diff = more.total - less.total
pct = diff / less.total * 100 if less.total else 0
print(f"\n{more.name} used MORE tokens: +{diff} ({pct:.0f}% more than {less.name}).")
