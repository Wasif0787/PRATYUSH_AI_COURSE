import json
import os
import random
from typing import Annotated, TypedDict

from dotenv import find_dotenv, load_dotenv
from groq import Groq
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel


# ============================================================
# SETUP
# ============================================================

load_dotenv(find_dotenv())

my_api_key = os.getenv("GROQ_API_KEY")
if not my_api_key:
    raise ValueError("GROQ_API_KEY environment variable is not set.")

client = Groq(api_key=my_api_key)
model = os.getenv("GROQ_MODEL_ID", "llama-3.3-70b-versatile")

MENU = {
    "pizza": 5,
    "burger": 3,
    "pasta": 4,
    "salad": 6,
    "biryani": 2,
    "sushi": 0,
}


# ============================================================
# STRUCTURED OUTPUT & LLM HELPER
# ============================================================


class OrderExtraction(BaseModel):
    intent: str
    dish_name: str
    required_quantity: int
    reply: str


schema = OrderExtraction.model_json_schema()


def ask_llm(system_prompt: str, user_prompt: str, json_mode: bool = False) -> str:
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    if json_mode:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "json_object"},
            temperature=0,
        )
    else:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0,
        )

    return response.choices[0].message.content


def extract_order(user_text: str, status: str, dish_name: str, available_quantity: str) -> OrderExtraction:
    system_prompt = f"""
You are a restaurant food-ordering AI assistant.
You are NOT a general-purpose LLM.

Rules:
1. If the user's message is unrelated to food ordering (e.g. general knowledge, math, weather, coding), set intent to "unrelated" and write a polite reply explaining you are only a food-ordering AI agent and not a general-purpose LLM.
2. Do NOT filter or reject dishes based on any menu. Even if the user asks for an uncommon dish (like kachori, dosa, tacos), set intent to "order" and extract dish_name and required_quantity so order_confirm can check the menu.
3. If current status is "PARTIAL" and the user agrees to go ahead with the available partial quantity (e.g. "yes", "ok", "confirm"), set intent to "confirm_partial".
4. If current status is "PARTIAL" and the user rejects the partial order or says "new order" / "something else" WITHOUT naming a dish yet, set intent to "reject_partial" and ask what dish and quantity they want.
5. Never return intent "order" with an empty dish_name. If no dish is named, use "reject_partial" and ask them to name a dish and quantity.
6. For intent "order", return dish_name in lowercase (fixing obvious spelling typos like "piizza" -> "pizza") and required_quantity as a positive integer (default 1 if not specified).

Current state:
- status: {status}
- dish_name: {dish_name or "none"}
- available_quantity: {available_quantity}

Extract the result strictly based on this JSON schema and return valid JSON only:
{schema}
"""

    user_prompt = f"""
User message:
{user_text}
"""

    answer = ask_llm(system_prompt, user_prompt, json_mode=True)
    data = json.loads(answer)
    return OrderExtraction(**data)


def cook_prob() -> bool:
    # 60% success, 40% fail
    return random.random() < 0.6


def serve_prob() -> bool:
    # 60% success, 40% fail
    return random.random() < 0.6


# ============================================================
# LANGGRAPH STATE
# ============================================================


class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    dish_name: str
    required_quantity: int
    available_quantity: str
    status: str
    order_retry_attempts: int
    cook_retry_attempts: int
    serve_retry_attempts: int
    final_result: str


# ============================================================
# NODES
# ============================================================


def user_input(state: State) -> dict:
    while True:
        text = input("\nYou: ").strip()
        if text:
            return {"messages": [HumanMessage(content=text)]}
        print("Please enter a valid message.")


def llm_agent(state: State) -> dict:
    messages = state.get("messages", [])
    status = state.get("status", "PENDING")

    # If the latest message is from the user, parse it with the LLM
    if messages and isinstance(messages[-1], HumanMessage):
        user_text = str(messages[-1].content)
        result = extract_order(
            user_text,
            status,
            state.get("dish_name", ""),
            state.get("available_quantity", "0"),
        )

        if result.intent == "unrelated":
            reply = result.reply or "I am a food-ordering AI agent, not a general-purpose LLM."
            print(f"\nAgent: {reply}")
            return {
                "status": "UNRELATED",
                "messages": [AIMessage(content=reply)],
            }

        if result.intent == "confirm_partial" and status == "PARTIAL":
            avail_qty = int(state["available_quantity"])
            dish = state["dish_name"]
            reply = f"Confirmed! Proceeding with {avail_qty} {dish}. Sending your order to the kitchen."
            print(f"\nAgent: {reply}")
            return {
                "required_quantity": avail_qty,
                "status": "CONFIRMED",
                "messages": [AIMessage(content=reply)],
            }

        if result.intent == "reject_partial":
            reply = result.reply or "Okay! Please tell me the dish name and quantity you would like to order."
            print(f"\nAgent: {reply}")
            return {
                "status": "PENDING",
                "messages": [AIMessage(content=reply)],
            }

        dish = result.dish_name.strip().lower()
        if not dish:
            reply = result.reply or "Please tell me which dish and quantity you would like to order."
            print(f"\nAgent: {reply}")
            return {
                "status": "PENDING",
                "messages": [AIMessage(content=reply)],
            }

        qty = result.required_quantity if result.required_quantity > 0 else 1
        reply = f"Checking menu availability for {qty} {dish}..."
        print(f"\nAgent: {reply}")
        return {
            "dish_name": dish,
            "required_quantity": qty,
            "status": "ORDER_EXTRACTED",
            "messages": [AIMessage(content=reply)],
        }

    # Otherwise react to state updated by order_confirm / cook / serve
    dish = state["dish_name"]
    req_qty = state["required_quantity"]
    avail_qty = state["available_quantity"]
    order_retries = state["order_retry_attempts"]
    cook_retries = state["cook_retry_attempts"]
    serve_retries = state["serve_retry_attempts"]

    if status == "CONFIRMED":
        reply = f"Great! {req_qty} {dish} is available. Sending your order to cook."
        print(f"\nAgent: {reply}")
        return {"messages": [AIMessage(content=reply)]}

    if status == "PARTIAL":
        if order_retries <= 0:
            reply = (
                f"Sorry, only {avail_qty} {dish} is available out of {req_qty}, and you have used all 3 order attempts. "
                "Ending session."
            )
            print(f"\nAgent: {reply}")
            return {
                "status": "FAILED",
                "final_result": "FAILED: Order retry attempts exhausted.",
                "messages": [AIMessage(content=reply)],
            }

        reply = (
            f"Only {avail_qty} {dish} is available (you asked for {req_qty}). "
            f"Do you want to go ahead with {avail_qty} {dish}, or place a new order? "
            f"(Order attempts remaining: {order_retries})"
        )
        print(f"\nAgent: {reply}")
        return {"messages": [AIMessage(content=reply)]}

    if status == "NOT_AVAILABLE":
        if order_retries <= 0:
            reply = (
                f"Sorry, '{dish}' is not available (available quantity: {avail_qty}), and you have used all 3 order attempts. "
                "Ending session."
            )
            print(f"\nAgent: {reply}")
            return {
                "status": "FAILED",
                "final_result": "FAILED: Order retry attempts exhausted.",
                "messages": [AIMessage(content=reply)],
            }

        reply = (
            f"Sorry, '{dish}' is not available (available quantity: {avail_qty}). "
            f"Please place another order. (Order attempts remaining: {order_retries})"
        )
        print(f"\nAgent: {reply}")
        return {"messages": [AIMessage(content=reply)]}

    if status == "COOK_FAILED":
        if cook_retries <= 0:
            reply = f"We sincerely apologize, cooking failed for {dish} after all retry attempts. Order could not be completed."
            print(f"\nAgent: {reply}")
            return {
                "status": "FAILED",
                "final_result": "FAILED: Cook retry attempts exhausted.",
                "messages": [AIMessage(content=reply)],
            }

        reply = f"Cooking failed for {dish}. Retrying cook now (Cook retries remaining: {cook_retries})..."
        print(f"\nAgent: {reply}")
        return {"messages": [AIMessage(content=reply)]}

    if status == "SERVE_FAILED":
        if serve_retries <= 0 or cook_retries <= 0:
            reason = "cook retry attempts exhausted" if cook_retries <= 0 else "serve retry attempts exhausted"
            reply = f"We sincerely apologize, serving failed for {dish} ({reason}). Order could not be completed."
            print(f"\nAgent: {reply}")
            return {
                "status": "FAILED",
                "final_result": f"FAILED: {reason}.",
                "messages": [AIMessage(content=reply)],
            }

        new_cook_retries = cook_retries - 1
        reply = (
            f"Serving failed for {dish} (Serve retries remaining: {serve_retries}). "
            f"Calling cook again to retry (Cook retries remaining after dispatch: {new_cook_retries})..."
        )
        print(f"\nAgent: {reply}")
        return {
            "cook_retry_attempts": new_cook_retries,
            "messages": [AIMessage(content=reply)],
        }

    if status == "COMPLETE":
        reply = f"Your order of {req_qty} {dish} is complete!"
        print(f"\nAgent: {reply}")
        return {
            "final_result": "COMPLETED: Order served successfully.",
            "messages": [AIMessage(content=reply)],
        }

    reply = "Unexpected state. Ending session."
    print(f"\nAgent: {reply}")
    return {
        "status": "FAILED",
        "final_result": "FAILED: Unexpected state.",
        "messages": [AIMessage(content=reply)],
    }


def order_confirm(state: State) -> dict:
    dish = state["dish_name"].strip().lower()
    req_qty = state["required_quantity"]
    avail = MENU.get(dish, 0)

    if avail <= 0:
        return {
            "available_quantity": "0",
            "status": "NOT_AVAILABLE",
            "order_retry_attempts": max(0, state["order_retry_attempts"] - 1),
        }

    if avail < req_qty:
        return {
            "available_quantity": str(avail),
            "status": "PARTIAL",
            "order_retry_attempts": max(0, state["order_retry_attempts"] - 1),
        }

    return {
        "available_quantity": str(avail),
        "status": "CONFIRMED",
    }


def cook(state: State) -> dict:
    if cook_prob():
        return {"status": "READY"}

    return {
        "status": "COOK_FAILED",
        "cook_retry_attempts": max(0, state["cook_retry_attempts"] - 1),
    }


def serve(state: State) -> dict:
    if serve_prob():
        return {"status": "COMPLETE"}

    return {
        "status": "SERVE_FAILED",
        "serve_retry_attempts": max(0, state["serve_retry_attempts"] - 1),
    }


# ============================================================
# DECISION FUNCTIONS (CONDITIONAL EDGES)
# ============================================================


def decide_after_llm(state: State) -> str:
    status = state.get("status", "PENDING")

    if status in ("UNRELATED", "PENDING", "PARTIAL", "NOT_AVAILABLE"):
        return "user_input"
    if status == "ORDER_EXTRACTED":
        return "order_confirm"
    if status in ("CONFIRMED", "COOK_FAILED", "SERVE_FAILED"):
        return "cook"
    return "end"


def decide_after_cook(state: State) -> str:
    if state.get("status") == "READY":
        return "serve"
    return "llm_agent"


# ============================================================
# BUILD LANGGRAPH
# ============================================================

builder = StateGraph(State)
builder.add_node("user_input", user_input)
builder.add_node("llm_agent", llm_agent)
builder.add_node("order_confirm", order_confirm)
builder.add_node("cook", cook)
builder.add_node("serve", serve)

builder.set_entry_point("user_input")

builder.add_edge("user_input", "llm_agent")

builder.add_conditional_edges(
    "llm_agent",
    decide_after_llm,
    {
        "user_input": "user_input",
        "order_confirm": "order_confirm",
        "cook": "cook",
        "end": END,
    },
)

builder.add_edge("order_confirm", "llm_agent")

builder.add_conditional_edges(
    "cook",
    decide_after_cook,
    {
        "serve": "serve",
        "llm_agent": "llm_agent",
    },
)

builder.add_edge("serve", "llm_agent")

graph = builder.compile()


# ============================================================
# RUN THE AGENT
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("RESTAURANT ORDER MANAGEMENT AI AGENT")
    print("=" * 60)
    print("Menu:", ", ".join(f"{k} ({v})" for k, v in MENU.items()))

    start_state: State = {
        "messages": [],
        "dish_name": "",
        "required_quantity": 0,
        "available_quantity": "0",
        "status": "PENDING",
        "order_retry_attempts": 3,
        "cook_retry_attempts": 2,
        "serve_retry_attempts": 2,
        "final_result": "",
    }

    result = graph.invoke(start_state, config={"recursion_limit": 50})

    print("\n--- Final Order Summary ---")
    print("Dish:", result["dish_name"])
    print("Requested Qty:", result["required_quantity"])
    print("Available Qty:", result["available_quantity"])
    print("Status:", result["status"])
    print("Final Result:", result["final_result"])
