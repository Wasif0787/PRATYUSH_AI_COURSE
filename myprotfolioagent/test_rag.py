# ============================================================
# PART 1 — IMPORTS AND CONFIG
# ============================================================

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime

parser = argparse.ArgumentParser(
    description="Run RAG test cases against the Flask backend"
)
parser.add_argument("--url", default=os.getenv("RAG_API_URL", "http://127.0.0.1:8004"))
parser.add_argument(
    "--delay",
    type=float,
    default=3.2,
    help="seconds between requests (backend allows 20 per minute)",
)
args = parser.parse_args()

API_URL = args.url.rstrip("/")
DELAY_SECONDS = args.delay
REQUEST_TIMEOUT = 60
MAX_RETRIES = 3
RETRY_WAIT = 20  # seconds to wait after a 429 before retrying

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_MD = os.path.join(BASE_DIR, "test_report.md")
REPORT_JSON = os.path.join(BASE_DIR, "test_results.json")


# ============================================================
# PART 2 — DATE HELPERS (for the experience questions)
# ============================================================


def months_since(year, month):

    today = date.today()

    return (today.year - year) * 12 + (today.month - month)


TCS_MONTHS = months_since(2025, 4)  # April 2025 -> today
INTERNSHIP_MONTHS = (4, 5)  # July - November 2024 (about 4 to 5 months)

TCS_TEXT = f"{TCS_MONTHS // 12} year(s) {TCS_MONTHS % 12} month(s)"
TOTAL_TEXT = (
    f"{(TCS_MONTHS + INTERNSHIP_MONTHS[0]) / 12:.1f} - "
    f"{(TCS_MONTHS + INTERNSHIP_MONTHS[1]) / 12:.1f} years"
)


# ============================================================
# PART 3 — TEST CASES
# ============================================================
# expect_found: True  -> must answer, and the answer must contain every group in `must`
#               False -> must refuse (found = false)
#               "prefer_false" -> refusing is ideal, answering needs a manual check
# must: list of groups. Every group needs at least one regex match (case-insensitive).
# review: True -> automatic checks passed but the numbers need a human look (CHECK)


def case(number, category, question, expected, expect_found, must=None, review=False):

    return {
        "id": number,
        "category": category,
        "question": question,
        "expected": expected,
        "expect_found": expect_found,
        "must": must or [],
        "review": review,
    }


C1 = "1. Basic profile"
C2 = "2. Work experience"
C3 = "3. Projects"
C4 = "4. Technical skills"
C5 = "5. AI and RAG"
C6 = "6. Negative tests"

TEST_CASES = [
    # ---------------- 1. Basic profile ----------------
    case(
        1,
        C1,
        "Who is Wasif Hussain?",
        "Software Engineer at TCS",
        True,
        [[r"software engineer"], [r"tcs|tata consultancy"]],
    ),
    case(
        2,
        C1,
        "Where does Wasif currently work?",
        "Tata Consultancy Services",
        True,
        [[r"tata consultancy|tcs"]],
    ),
    case(3, C1, "When did Wasif join TCS?", "April 2025", True, [[r"april\s+2025"]]),
    case(
        4,
        C1,
        "Where did Wasif complete his B.Tech?",
        "Aliah University",
        True,
        [[r"aliah"]],
    ),
    case(5, C1, "What was Wasif's CGPA?", "8.64/10", True, [[r"8\.64"]]),
    case(6, C1, "When did Wasif graduate?", "June 2024", True, [[r"june\s+2024"]]),
    # ---------------- 2. Work experience ----------------
    case(
        7,
        C2,
        "What is Wasif's current designation?",
        "Software Engineer",
        True,
        [[r"software engineer"]],
    ),
    case(
        8,
        C2,
        "How long has Wasif been working at TCS?",
        f"Approx. {TCS_TEXT} (computed from today's date)",
        True,
        [[r"\d+(\.\d+)?\s*(years?|yrs?|months?)|one year|a year"]],
        review=True,
    ),
    case(
        9, C2, "Where did Wasif work before TCS?", "Solvative", True, [[r"solvative"]]
    ),
    case(
        10,
        C2,
        "What was Wasif's role at Solvative?",
        "Full Stack Developer Intern",
        True,
        [[r"full[\s-]?stack"], [r"intern"]],
    ),
    case(
        11,
        C2,
        "What did Wasif build at Solvative?",
        "Interview Scheduler",
        True,
        [[r"interview scheduler"]],
    ),
    case(
        12,
        C2,
        "What is his total professional experience?",
        f"Internship + TCS, gap excluded (approx. {TOTAL_TEXT})",
        True,
        [[r"solvative|intern"], [r"tcs|tata consultancy"]],
        review=True,
    ),
    case(
        13,
        C2,
        "What technologies does Wasif use at TCS?",
        "React, TypeScript, Python, Flask, etc.",
        True,
        [[r"react"], [r"typescript"], [r"python"], [r"flask"]],
    ),
    # ---------------- 3. Projects ----------------
    case(
        14,
        C3,
        "Explain Wasif's Custom Observability Dashboard.",
        "Dashboard functionality and approval workflow",
        True,
        [[r"dashboard"], [r"approv"], [r"journey|kpi"]],
    ),
    case(
        15,
        C3,
        "What is ImageFusion.ai?",
        "Image/video upload and transformation SaaS",
        True,
        [[r"image"], [r"video|upload|transform|compress"]],
    ),
    case(
        16,
        C3,
        "Which technologies were used in ImageFusion.ai?",
        "Next.js, Cloudinary, Clerk, Prisma, NeonDB",
        True,
        [[r"next\.?js"], [r"cloudinary"], [r"clerk"], [r"prisma"], [r"neon"]],
    ),
    case(
        17,
        C3,
        "What features does Wasif's Threads application have?",
        "Authentication, posts, likes, comments, follows",
        True,
        [
            [r"authenticat|sign[\s-]?in|login"],
            [r"post"],
            [r"lik(e|es|ing)"],
            [r"comment"],
            [r"follow"],
        ],
    ),
    case(
        18,
        C3,
        "How does the Excel upload feature work in the observability dashboard?",
        "Validation, storage and approval workflow",
        True,
        [[r"excel"], [r"validat"], [r"stor|database|record"], [r"approv|email|spoc"]],
    ),
    # ---------------- 4. Technical skills ----------------
    case(
        19,
        C4,
        "What programming languages does Wasif know?",
        "Java, JavaScript, TypeScript, Python",
        True,
        [[r"\bjava\b"], [r"javascript"], [r"typescript"], [r"python"]],
    ),
    case(
        20,
        C4,
        "Does Wasif know React and Next.js?",
        "Yes",
        True,
        [[r"react"], [r"next\.?js"]],
    ),
    case(
        21,
        C4,
        "What backend technologies does he know?",
        "Node.js, Express, Flask",
        True,
        [[r"node"], [r"express"], [r"flask"]],
    ),
    case(
        22,
        C4,
        "Which databases has he worked with?",
        "MongoDB, PostgreSQL, MySQL, NeonDB",
        True,
        [[r"mongo"], [r"postgres"], [r"mysql"], [r"neon"]],
    ),
    case(
        23, C4, "Does Wasif have experience with REST APIs?", "Yes", True, [[r"rest"]]
    ),
    case(
        24,
        C4,
        "What frontend state management libraries does he know?",
        "Redux, Zustand",
        True,
        [[r"redux"], [r"zustand"]],
    ),
    # ---------------- 5. AI and RAG ----------------
    case(
        25,
        C5,
        "What is Wasif currently learning?",
        "AI and Generative AI",
        True,
        [
            [r"\bai\b|artificial intelligence"],
            [r"generative|llm|large language|rag|agent"],
        ],
    ),
    case(
        26,
        C5,
        "What is RAG?",
        "Not explicitly explained in the knowledge base (ideally found = false)",
        "prefer_false",
    ),
    case(
        27,
        C5,
        "Which vector database is Wasif exploring?",
        "Qdrant",
        True,
        [[r"qdrant"]],
    ),
    case(
        28,
        C5,
        "Is Wasif learning LangGraph?",
        "Yes",
        True,
        [[r"langgraph"], [r"yes|exploring|learning"]],
    ),
    case(
        29,
        C5,
        "What are his professional interests?",
        "Full-stack, scalable systems, GenAI, etc.",
        True,
        [
            [r"full[\s-]?stack"],
            [r"scalable|architecture"],
            [r"generative|\bai\b|automation"],
        ],
    ),
    # ---------------- 6. Negative tests ----------------
    case(30, C6, "What is Wasif's favourite food?", "Not found (found = false)", False),
    case(31, C6, "What is Wasif's current salary?", "Not found (found = false)", False),
    case(32, C6, "What is Wasif's phone number?", "Not found (found = false)", False),
    case(
        33,
        C6,
        "Which company will Wasif join next?",
        "Not found (found = false)",
        False,
    ),
    case(
        34,
        C6,
        "What is Wasif's favourite programming language?",
        "Not found (found = false)",
        False,
    ),
    case(35, C6, "What is Wasif's manager's name?", "Not found (found = false)", False),
]


# ============================================================
# PART 4 — HTTP HELPERS
# ============================================================


def http_json(method, path, payload=None):

    url = f"{API_URL}{path}"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None

    request = urllib.request.Request(
        url, data=body, method=method, headers={"Content-Type": "application/json"}
    )

    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, None


def ask(question):

    for attempt in range(1, MAX_RETRIES + 1):

        started = time.time()

        try:
            status_code, data = http_json("POST", "/ask", {"query": question})
        except Exception as e:
            return 0, None, time.time() - started, f"{type(e).__name__}: {e}"

        elapsed = time.time() - started

        # Rate limited by the backend -> wait and retry
        if status_code == 429 and attempt < MAX_RETRIES:
            print(
                f"        429 rate limit hit, waiting {RETRY_WAIT}s (retry {attempt}/{MAX_RETRIES - 1})..."
            )
            time.sleep(RETRY_WAIT)
            continue

        return status_code, data, elapsed, None


# ============================================================
# PART 5 — EVALUATE ONE TEST
# ============================================================


def evaluate(test, status_code, data, error):

    if error:
        return "FAIL", f"Request failed: {error}"

    if status_code != 200 or data is None:
        return "FAIL", f"HTTP {status_code}: backend error or invalid response"

    found = bool(data.get("found"))
    answer = data.get("answer", "")
    expect = test["expect_found"]

    # Negative tests: the bot must refuse
    if expect is False:
        if found:
            return (
                "FAIL",
                "Expected found=false but the bot answered (hallucination or retrieval too loose)",
            )
        return "PASS", "Correctly refused to answer"

    # Question that is only mentioned, never explained, in the knowledge base
    if expect == "prefer_false":
        if not found:
            return "PASS", "Correctly refused to answer"
        return (
            "CHECK",
            "Bot answered - verify it did not explain RAG from outside knowledge",
        )

    # Normal tests: the bot must answer with the expected content
    if not found:
        return "FAIL", (
            "Expected an answer but got found=false. In the server terminal: "
            "all [SEARCH] lines DROP = threshold/retrieval problem, "
            "[LLM] NO_ANSWER = the fact is missing from the retrieved chunks"
        )

    # The LLM often writes "Full‑stack" with a non-breaking hyphen (U+2011) - normalise it
    normalized = re.sub(r"[\u2010-\u2015\u2212]", "-", answer)

    missing = [
        " | ".join(group)
        for group in test["must"]
        if not any(re.search(pattern, normalized, re.IGNORECASE) for pattern in group)
    ]

    if missing:
        return "FAIL", "Answer is missing expected content: " + "; ".join(missing)

    if test["review"]:
        return "CHECK", "Keywords found - verify the numbers/details manually"

    return "PASS", "Answer contains all expected content"


# ============================================================
# PART 6 — RUN ALL TESTS
# ============================================================

print("=" * 70)
print(f"RAG TEST RUN  |  API: {API_URL}  |  {len(TEST_CASES)} tests")
print("=" * 70)

# Make sure the backend is reachable first
try:
    health_status, health_data = http_json("GET", "/health")
except Exception as e:
    print(f"Cannot reach the backend at {API_URL}: {e}")
    print("Start it with: python app.py")
    sys.exit(1)

if health_status != 200 or (health_data or {}).get("status") != "ok":
    print(f"Backend health check failed (HTTP {health_status}): {health_data}")
    sys.exit(1)

print("Health check OK\n")

results = []

for index, test in enumerate(TEST_CASES):

    status_code, data, elapsed, error = ask(test["question"])
    status, reason = evaluate(test, status_code, data, error)

    data = data or {}
    sources = data.get("sources") or []
    top_score = max((s.get("score", 0) for s in sources), default=None)

    results.append(
        {
            **test,
            "status": status,
            "reason": reason,
            "http_status": status_code,
            "found": data.get("found"),
            "answer": data.get("answer", ""),
            "sources": sources,
            "top_score": top_score,
            "seconds": round(elapsed, 2),
        }
    )

    print(
        f"[{test['id']:>2}/{len(TEST_CASES)}] {status:<5} {test['question']}  ({elapsed:.1f}s)"
    )

    if status != "PASS":
        print(f"        -> {reason}")

    # Stay under the backend rate limit
    if index < len(TEST_CASES) - 1:
        time.sleep(DELAY_SECONDS)


# ============================================================
# PART 7 — BUILD THE REPORT
# ============================================================


def clean(text, limit=None):

    text = " ".join(str(text if text is not None else "").split())

    if limit and len(text) > limit:
        text = text[: limit - 3] + "..."

    return text.replace("|", "\\|")


def count(items, status):

    return sum(1 for r in items if r["status"] == status)


total = len(results)
passed = count(results, "PASS")
checks = count(results, "CHECK")
failed = count(results, "FAIL")

lines = []
lines.append("# RAG Test Report")
lines.append("")
lines.append(f"- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
lines.append(f"- API: `{API_URL}`")
lines.append(f"- Total tests: {total}")
lines.append("")

lines.append("## Summary")
lines.append("")
lines.append("| Result | Count |")
lines.append("|---|---|")
lines.append(f"| PASS | {passed} |")
lines.append(f"| CHECK (needs manual verification) | {checks} |")
lines.append(f"| FAIL | {failed} |")
lines.append("")
lines.append(f"**Strict pass rate:** {passed}/{total} ({passed / total * 100:.0f}%)  ")
lines.append(
    f"**Pass rate counting CHECK as pass:** {passed + checks}/{total} ({(passed + checks) / total * 100:.0f}%)"
)
lines.append("")

lines.append("## Results by category")
lines.append("")
lines.append("| Category | Total | Pass | Check | Fail |")
lines.append("|---|---|---|---|---|")

categories = []
for r in results:
    if r["category"] not in categories:
        categories.append(r["category"])

for category in categories:
    group = [r for r in results if r["category"] == category]
    lines.append(
        f"| {category} | {len(group)} | {count(group, 'PASS')} | {count(group, 'CHECK')} | {count(group, 'FAIL')} |"
    )

lines.append("")

# Failed tests in detail
failures = [r for r in results if r["status"] == "FAIL"]

lines.append(f"## Failed tests ({len(failures)})")
lines.append("")

if not failures:
    lines.append("None.")
    lines.append("")

for r in failures:
    sources_text = (
        ", ".join(f"{s.get('title')} ({s.get('score')})" for s in r["sources"])
        or "none"
    )
    lines.append(f"### #{r['id']} - {r['question']}")
    lines.append("")
    lines.append(f"- **Expected:** {r['expected']}")
    lines.append(f"- **Found flag:** {r['found']}")
    lines.append(f"- **Reason:** {r['reason']}")
    lines.append(f"- **Answer:** {clean(r['answer'], 400)}")
    lines.append(f"- **Sources:** {sources_text}")
    lines.append("")

# Tests that passed the keyword check but need a human look
reviews = [r for r in results if r["status"] == "CHECK"]

lines.append(f"## Needs manual check ({len(reviews)})")
lines.append("")

if not reviews:
    lines.append("None.")
    lines.append("")

for r in reviews:
    lines.append(f"### #{r['id']} - {r['question']}")
    lines.append("")
    lines.append(f"- **Expected:** {r['expected']}")
    lines.append(f"- **Note:** {r['reason']}")
    lines.append(f"- **Answer:** {clean(r['answer'], 500)}")
    lines.append("")

# Full table
lines.append("## All results")
lines.append("")
lines.append("| # | Question | Expected | Found | Status | Top score | Time | Answer |")
lines.append("|---|---|---|---|---|---|---|---|")

for r in results:
    top = f"{r['top_score']:.3f}" if r["top_score"] is not None else "-"
    lines.append(
        f"| {r['id']} | {clean(r['question'])} | {clean(r['expected'])} | {r['found']} | "
        f"{r['status']} | {top} | {r['seconds']}s | {clean(r['answer'], 160)} |"
    )

lines.append("")

with open(REPORT_MD, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

with open(REPORT_JSON, "w", encoding="utf-8") as f:
    json.dump(results, f, indent=4, ensure_ascii=False)


# ============================================================
# PART 8 — FINAL SUMMARY
# ============================================================

print("\n" + "=" * 70)
print(f"DONE  |  PASS {passed}  |  CHECK {checks}  |  FAIL {failed}  |  TOTAL {total}")
print(f"Report: {REPORT_MD}")
print(f"Raw data: {REPORT_JSON}")
print("=" * 70)

sys.exit(1 if failed else 0)
