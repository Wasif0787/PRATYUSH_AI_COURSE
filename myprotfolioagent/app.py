# ============================================================
# PART 1 — IMPORTS AND ENVIRONMENT
# ============================================================

import os
import re
import json
import hashlib
import traceback
from datetime import date

from dotenv import load_dotenv
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    PayloadSchemaType,
)

# from sentence_transformers import SentenceTransformer
from fastembed import TextEmbedding
from groq import Groq

load_dotenv(override=True)

QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL_ID")

print("Environment variables loaded:")
print(f"QDRANT_URL: {QDRANT_URL}")
print(f"GROQ_MODEL: {GROQ_MODEL}")


# ============================================================
# PART 2 — CONSTANTS
# ============================================================

COLLECTION_NAME = "wasifhussainknowledge"
EMBEDDING_SIZE = 384
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KNOWLEDGE_FILE = os.path.join(BASE_DIR, "knowledge_base.json")
# EMBED_FORMAT = "title+text-v1"  # change this to force a re-upload when the embedding recipe changes
# EMBED_FORMAT = "title+text-fastembed-v1"
EMBED_FORMAT = "title+text+questions-fastembed-v2"  # bump to force a re-upload

PORT = int(os.getenv("PORT", 8004))
RATE_LIMIT = "20 per minute"

TOP_K = 6
# Low on purpose: short casual questions score low against MiniLM.
# The LLM decides final relevance (NO_ANSWER), not the score.
SCORE_THRESHOLD = 0.20

NO_ANSWER_TAG = "NO_ANSWER"
NO_ANSWER_MESSAGE = (
    "Sorry, I couldn't find anything relevant to your question in my knowledge base. "
    "Try asking about Wasif's experience, projects, skills, education or AI learning."
)

GREETING_MESSAGE = (
    "Hi! 👋 I'm Wasif's portfolio assistant. Ask me about his experience, projects, "
    "skills, education or what he's learning in AI."
)
THANKS_MESSAGE = "You're welcome! Feel free to ask anything else about Wasif."
BYE_MESSAGE = "Goodbye! Thanks for stopping by."

# Words people type casually -> the names used in the knowledge base
QUERY_ALIASES = {
    r"next\s?js": "Next.js",
    r"react\s?js": "React.js",
    r"node\s?js": "Node.js",
    r"express\s?js": "Express.js",
    r"ts": "TypeScript",
    r"js": "JavaScript",
    r"genai|gen\s?ai": "Generative AI",
    r"llms?": "LLMs",
    r"mongo": "MongoDB",
    r"postgres": "PostgreSQL",
    r"tailwind": "Tailwind CSS",
    r"tcs": "Tata Consultancy Services TCS",
    r"yoe": "years of experience",
    r"exp": "experience",
}


# ============================================================
# PART 3 — CONNECT TO QDRANT, EMBEDDING MODEL AND GROQ
# ============================================================

client = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
print("Connected to Qdrant Cloud!")

print("Loading embedding model...")
model = TextEmbedding(model_name="sentence-transformers/all-MiniLM-L6-v2")
print("Embedding model ready!")

groq_client = Groq(api_key=GROQ_API_KEY)


# ============================================================
# PART 4 — SETUP COLLECTION (RUNS ONCE AT STARTUP)
# ============================================================


def get_knowledge_hash():
    with open(KNOWLEDGE_FILE, "rb") as f:
        content = f.read()
    return hashlib.sha256(content + EMBED_FORMAT.encode("utf-8")).hexdigest()[:16]


def create_collection():
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=EMBEDDING_SIZE, distance=Distance.COSINE),
    )
    client.create_payload_index(
        collection_name=COLLECTION_NAME,
        field_name="category",
        field_schema=PayloadSchemaType.KEYWORD,
    )
    print(f"Created collection: {COLLECTION_NAME}")


# def upload_knowledge():

#     # Load our knowledge
#     with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as f:
#         documents = json.load(f)

#     # Create embeddings (title + text, so the title also helps the search find the chunk)
#     texts = [f"{document['title']}. {document['text']}" for document in documents]
#     embeddings = model.encode(texts)

#     print(f"Generated {len(embeddings)} embeddings")

#     # Create points
#     points = []
#     kb_hash = get_knowledge_hash()

#     for i in range(len(documents)):

#         point = PointStruct(
#             id=i + 1,
#             vector=embeddings[i].tolist(),
#             payload={**documents[i], "kb_hash": kb_hash},
#         )

#         points.append(point)

#     # Upload to Qdrant
#     client.upsert(collection_name=COLLECTION_NAME, points=points)  # upload+insert

#     print(f"Uploaded {len(points)} documents to Qdrant!")


def build_embedding_text(document):
    # Title + text + the questions people might ask -> much better matching
    questions = " ".join(document.get("questions", []))
    return f"{document['title']}. {document['text']} Related questions: {questions}"


def upload_knowledge():
    with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as f:
        documents = json.load(f)

    texts = [build_embedding_text(d) for d in documents]
    embeddings = list(model.embed(texts))
    print(f"Generated {len(embeddings)} embeddings")

    kb_hash = get_knowledge_hash()
    points = [
        PointStruct(
            id=i + 1,
            vector=embeddings[i].tolist(),
            payload={**document, "kb_hash": kb_hash},
        )
        for i, document in enumerate(documents)
    ]

    client.upsert(collection_name=COLLECTION_NAME, points=points)
    print(f"Uploaded {len(points)} documents to Qdrant!")


def setup_collection():
    if not client.collection_exists(COLLECTION_NAME):
        print(f"Collection '{COLLECTION_NAME}' not found. Creating...")
        create_collection()
        upload_knowledge()
        return

    count = client.count(collection_name=COLLECTION_NAME, exact=True).count
    stored_points, _ = client.scroll(
        collection_name=COLLECTION_NAME, limit=1, with_payload=True
    )
    stored_hash = stored_points[0].payload.get("kb_hash") if stored_points else None
    current_hash = get_knowledge_hash()

    if count == 0:
        print(f"Collection '{COLLECTION_NAME}' is empty. Uploading data...")
        upload_knowledge()
    elif stored_hash != current_hash:
        print("Knowledge file or embedding format changed. Re-creating collection...")
        client.delete_collection(COLLECTION_NAME)
        create_collection()
        upload_knowledge()
    else:
        print(
            f"Collection '{COLLECTION_NAME}' already has {count} documents. Skipping upload."
        )


# ============================================================
# PART 5 — QUERY HANDLING AND SEARCH
# ============================================================


def small_talk_reply(query):
    # Greetings / thanks / bye never need search or the LLM
    q = re.sub(r"[^a-z\s]", "", query.lower()).strip()

    if re.fullmatch(
        r"(hi+|hello+|hey+|heya|hola|yo|sup|namaste|good\s(morning|afternoon|evening)|"
        r"hi there|hello there|hey there|howdy|whats up|how are you)",
        q,
    ):
        return GREETING_MESSAGE

    if re.fullmatch(
        r"(thanks|thank you|thankyou|thx|ty|thanks a lot|great thanks|ok thanks)", q
    ):
        return THANKS_MESSAGE

    if re.fullmatch(r"(bye|goodbye|see you|see ya|cya|good night)", q):
        return BYE_MESSAGE

    return None


def normalize_query(query):
    # "does he know nextjs" -> "does Wasif know Next.js"
    q = query.strip()
    q = re.sub(r"\bhis\b", "Wasif's", q, flags=re.IGNORECASE)
    q = re.sub(r"\b(he|him)\b", "Wasif", q, flags=re.IGNORECASE)

    for pattern, replacement in QUERY_ALIASES.items():
        q = re.sub(rf"\b{pattern}\b", replacement, q, flags=re.IGNORECASE)

    # Make sure the person is always named so the search has an anchor
    if "wasif" not in q.lower():
        q = f"Wasif Hussain: {q}"

    return q


# def search(query, top_k=TOP_K):

#     # Convert the question into an embedding
#     query_vector = model.encode(query).tolist()

#     # Search Qdrant for similar vectors
#     # No score_threshold here: we filter in Python so we can print the dropped matches too
#     candidates = client.query_points(
#         collection_name=COLLECTION_NAME,
#         query=query_vector,
#         limit=top_k,
#         with_payload=True,
#     ).points

#     print(
#         f"[SEARCH] Qdrant returned {len(candidates)} candidates (threshold = {SCORE_THRESHOLD}):"
#     )

#     for candidate in candidates:

#         status = "KEEP" if candidate.score >= SCORE_THRESHOLD else "DROP"

#         print(
#             f"[SEARCH]   {status} | score={candidate.score:.3f} | "
#             f"{candidate.payload.get('category')} | {candidate.payload.get('title')}"
#         )

#     # Keep only the results that are relevant enough
#     results = [c for c in candidates if c.score >= SCORE_THRESHOLD]

#     return results


def search(query, top_k=TOP_K):
    query_vector = next(iter(model.embed([query]))).tolist()

    candidates = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
        with_payload=True,
    ).points

    print(
        f"[SEARCH] '{query}' -> {len(candidates)} candidates (threshold = {SCORE_THRESHOLD}):"
    )
    for c in candidates:
        status = "KEEP" if c.score >= SCORE_THRESHOLD else "DROP"
        print(
            f"[SEARCH]   {status} | score={c.score:.3f} | "
            f"{c.payload.get('category')} | {c.payload.get('title')}"
        )

    return [c for c in candidates if c.score >= SCORE_THRESHOLD]


# ============================================================
# PART 6 — ASK THE LLM
# ============================================================


def get_system_prompt():
    today = date.today().strftime("%B %d, %Y")

    return f"""
You are the friendly portfolio assistant for Wasif Hussain. Today's date is {today}.

Rules:
1. Answer ONLY using the information in the Context. Never invent facts.
2. Questions may be casual, short or misspelled (for example "does he know nextjs",
   "python agents?"). Interpret them sensibly. "He/his" always means Wasif.
3. For "does he know X" questions: if X (or a clear equivalent) appears in the Context,
   answer "Yes" and briefly say where he used it. If he is only learning it, say so honestly.
4. You may combine information from several Context chunks to answer.
5. You may calculate durations (e.g. total experience) from the dates in the Context
   and today's date. Count the internship and the full-time role separately, add them,
   and give an approximate figure mentioning which roles it is based on.
6. Keep the answer clear, natural and concise (2-4 sentences unless a list is asked for).
7. Only if the Context truly has nothing related to the question, reply with exactly: {NO_ANSWER_TAG}
   Do not use {NO_ANSWER_TAG} when the Context is partly relevant; answer with what is known.
"""


def ask_llm(question, context):
    user_prompt = f"""
Context:
{context}

Question:
{question}
"""

    response = groq_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": get_system_prompt()},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0,
    )

    content = response.choices[0].message.content
    return (content or "").strip()


# ============================================================
# PART 7 — COMPLETE RAG PIPELINE
# ============================================================


def rag_pipeline(question):
    print("\n" + "=" * 60)
    print(f"[QUERY] {question}")

    # Greetings etc. -> no search, no LLM
    reply = small_talk_reply(question)
    if reply:
        print("[RESULT] small talk")
        print("=" * 60 + "\n")
        return {"found": True, "answer": reply, "sources": []}

    search_query = normalize_query(question)
    results = search(search_query)

    if not results:
        print("[RESULT] FAILED -> all matches scored below the threshold")
        print("=" * 60 + "\n")
        return {"found": False, "answer": NO_ANSWER_MESSAGE, "sources": []}

    context = "\n\n".join(
        f"[{r.payload.get('title')}]\n{r.payload['text']}" for r in results
    )

    print(f"[CONTEXT] Sending {len(results)} chunks to the LLM")

    # Send the normalized question so the LLM also sees "Wasif" and proper tech names
    answer = ask_llm(search_query, context)
    print(f"[LLM] Raw answer: {answer}")

    if not answer or NO_ANSWER_TAG in answer:
        print("[RESULT] FAILED -> LLM returned NO_ANSWER or empty")
        print("=" * 60 + "\n")
        return {"found": False, "answer": NO_ANSWER_MESSAGE, "sources": []}

    sources = [
        {
            "title": r.payload.get("title"),
            "category": r.payload.get("category"),
            "score": round(r.score, 3),
        }
        for r in results
    ]

    print("[RESULT] SUCCESS")
    print("=" * 60 + "\n")
    return {"found": True, "answer": answer, "sources": sources}


# ============================================================
# PART 8 — FLASK APP AND ROUTES
# ============================================================

app = Flask(__name__)
CORS(app, origins="*")
limiter = Limiter(get_remote_address, app=app, storage_uri="memory://")


@app.errorhandler(429)
def too_many_requests(e):
    return (
        jsonify({"error": "Too many requests. Please wait a moment and try again."}),
        429,
    )


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/ask", methods=["POST"])
@limiter.limit(RATE_LIMIT)
def ask():
    data = request.get_json(silent=True) or {}
    query = (data.get("query") or "").strip()

    if not query:
        return jsonify({"error": "Please provide a 'query' in the request body."}), 400

    try:
        result = rag_pipeline(query)
    except Exception as e:
        print(f"[ERROR] {type(e).__name__}: {e}")
        traceback.print_exc()
        return (
            jsonify({"error": "Something went wrong while processing your query."}),
            500,
        )

    return jsonify({"query": query, **result})


# ============================================================
# PART 9 — RUN THE APP
# ============================================================

setup_collection()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=False)
