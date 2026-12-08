import json
import os
import time

from dotenv import load_dotenv
from groq import BadRequestError, Groq, RateLimitError

from tools import TOOL_FUNCS

load_dotenv()
MODEL = os.getenv("GROQ_MODEL_ID", "openai/gpt-oss-120b")
client = Groq(api_key=os.environ["GROQ_API_KEY"])

DEFAULT_QUERY = (
    "Search the height in meters of the Eiffel Tower and of the Burj Khalifa. "
    "Then calculate what percentage of the Burj Khalifa's height the Eiffel Tower is. "
    "Then calculate how many Eiffel Towers stacked on top of each other would "
    "be needed to reach the Burj Khalifa's height."
)


class TokenTracker:
    def __init__(self, name):
        self.name = name
        self.prompt = 0
        self.completion = 0
        self.calls = 0

    def add(self, prompt, completion):
        self.prompt += prompt or 0
        self.completion += completion or 0
        self.calls += 1

    @property
    def total(self):
        return self.prompt + self.completion

    def report(self):
        print(
            f"[{self.name}] LLM calls={self.calls} prompt={self.prompt} "
            f"completion={self.completion} total={self.total}"
        )


def chat(tracker, **kwargs):
    """One LLM call with rate-limit retry and token tracking."""
    kwargs.setdefault("temperature", 0)
    for i in range(6):
        try:
            resp = client.chat.completions.create(model=MODEL, **kwargs)
            break
        except RateLimitError:
            wait = 15 * (i + 1)
            print(f"  (rate limit hit, waiting {wait}s...)")
            time.sleep(wait)
    else:
        raise RuntimeError("Rate limit: giving up after retries")
    tracker.add(resp.usage.prompt_tokens, resp.usage.completion_tokens)
    return resp.choices[0].message


def run_tool_loop(tracker, messages, tools, max_attempts, label):
    """Let the LLM call the given tools until it answers or attempts run out."""
    allowed = {t["function"]["name"] for t in tools}
    for attempt in range(1, max_attempts + 1):
        try:
            msg = chat(tracker, messages=messages, tools=tools, tool_choice="auto")
        except BadRequestError:
            messages.append(
                {
                    "role": "user",
                    "content": "Invalid tool call. Use only the provided tools with valid JSON arguments.",
                }
            )
            continue
        if not msg.tool_calls:
            return msg.content or ""
        messages.append(
            {
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ],
            }
        )
        for tc in msg.tool_calls:
            name = tc.function.name
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            if name not in allowed:
                result = f"Error: tool '{name}' is not available. Use only: {sorted(allowed)}"
            else:
                result = TOOL_FUNCS[name](**args)
            print(
                f"  [{label}] attempt {attempt}: {name}({args}) -> {str(result)[:100]!r}"
            )
            messages.append(
                {"role": "tool", "tool_call_id": tc.id, "content": str(result)}
            )
    messages.append(
        {
            "role": "user",
            "content": "Attempt limit reached. Give your best final answer now using what you have.",
        }
    )
    return chat(tracker, messages=messages).content or ""
