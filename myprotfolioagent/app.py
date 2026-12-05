# ============================================================
# PART 1 — IMPORTS AND ENVIRONMENT
# ============================================================

import os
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

# Load variables from .env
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
EMBED_FORMAT = "title+text-fastembed-v1"

PORT = int(os.getenv("PORT", 8004))

RATE_LIMIT = "20 per minute"  # per IP, applied to /ask only

TOP_K = 5
SCORE_THRESHOLD = 0.35  # minimum cosine score to treat a result as relevant

NO_ANSWER_TAG = "NO_ANSWER"
NO_ANSWER_MESSAGE = (
    "Sorry, I couldn't find anything relevant to your question in my knowledge base. "
    "Try asking about Wasif's experience, projects, skills, education or AI learning."
)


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

    # Fingerprint of the knowledge file + embedding recipe, saved with every point in Qdrant
    with open(KNOWLEDGE_FILE, "rb") as f:
        content = f.read()

    return hashlib.sha256(content + EMBED_FORMAT.encode("utf-8")).hexdigest()[:16]


def create_collection():

    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(
            size=EMBEDDING_SIZE,
            distance=Distance.COSINE,
        ),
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


def upload_knowledge():

    with open(KNOWLEDGE_FILE, "r", encoding="utf-8") as f:
        documents = json.load(f)

    # Generate embeddings using FastEmbed
    texts = [f"{document['title']}. {document['text']}" for document in documents]

    embeddings = list(model.embed(texts))

    print(f"Generated {len(embeddings)} embeddings")

    points = []
    kb_hash = get_knowledge_hash()

    for i, document in enumerate(documents):

        point = PointStruct(
            id=i + 1,
            vector=embeddings[i].tolist(),
            payload={**document, "kb_hash": kb_hash},
        )

        points.append(point)

    client.upsert(collection_name=COLLECTION_NAME, points=points)

    print(f"Uploaded {len(points)} documents to Qdrant!")


def setup_collection():

    # Case 1 - collection does not exist, create it and feed data
    if not client.collection_exists(COLLECTION_NAME):
        print(f"Collection '{COLLECTION_NAME}' not found. Creating...")
        create_collection()
        upload_knowledge()
        return

    # Case 2 - collection exists, check if data is already there
    count = client.count(collection_name=COLLECTION_NAME, exact=True).count

    # Hash saved with the uploaded data -> tells us if the knowledge file has changed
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
# PART 5 — SEARCH QDRANT
# ============================================================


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

    # Generate query embedding using FastEmbed
    query_vector = next(model.embed([query])).tolist()

    candidates = client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=top_k,
        with_payload=True,
    ).points

    print(
        f"[SEARCH] Qdrant returned {len(candidates)} candidates "
        f"(threshold = {SCORE_THRESHOLD}):"
    )

    for candidate in candidates:

        status = "KEEP" if candidate.score >= SCORE_THRESHOLD else "DROP"

        print(
            f"[SEARCH]   {status} | score={candidate.score:.3f} | "
            f"{candidate.payload.get('category')} | "
            f"{candidate.payload.get('title')}"
        )

    results = [
        candidate for candidate in candidates if candidate.score >= SCORE_THRESHOLD
    ]

    return results


# ============================================================
# PART 6 — ASK THE LLM
# ============================================================


def get_system_prompt():

    # Built on every call so the LLM always knows today's date
    today = date.today().strftime("%B %d, %Y")

    return f"""
You are a helpful assistant that answers questions about Wasif Hussain.
Today's date is {today}.

Rules:
1. Answer ONLY using the information provided in the Context.
2. Do not use outside knowledge and do not make anything up.
3. You may calculate durations (for example total years of experience) from the
   dates in the Context and today's date. Count the internship and the full-time
   role separately, add them up, ignore gaps between roles, and give an
   approximate figure while briefly mentioning which roles it is based on.
4. Keep the answer clear, natural and concise.
5. If the Context does not contain the answer to the question,
   reply with exactly: {NO_ANSWER_TAG}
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

    return response.choices[0].message.content.strip()


# ============================================================
# PART 7 — COMPLETE RAG PIPELINE
# ============================================================


def rag_pipeline(question):

    print("\n" + "=" * 60)
    print(f"[QUERY] {question}")

    results = search(question)

    # No relevant context found in Qdrant
    if not results:
        print(
            "[RESULT] FAILED -> all matches scored below the threshold (lower SCORE_THRESHOLD)"
        )
        print("=" * 60 + "\n")
        return {"found": False, "answer": NO_ANSWER_MESSAGE, "sources": []}

    # Extract text from the search results
    context = "\n".join(result.payload["text"] for result in results)

    print(f"[CONTEXT] Sending {len(results)} chunks to the LLM:")
    print(context)

    answer = ask_llm(question, context)

    print(f"[LLM] Raw answer: {answer}")

    # LLM says the context does not satisfy the question
    if NO_ANSWER_TAG in answer:
        print(
            "[RESULT] FAILED -> LLM replied NO_ANSWER (context did not contain the answer)"
        )
        print("=" * 60 + "\n")
        return {"found": False, "answer": NO_ANSWER_MESSAGE, "sources": []}

    sources = [
        {
            "title": result.payload.get("title"),
            "category": result.payload.get("category"),
            "score": round(result.score, 3),
        }
        for result in results
    ]

    print("[RESULT] SUCCESS -> answered from context")
    print("=" * 60 + "\n")

    return {"found": True, "answer": answer, "sources": sources}


# ============================================================
# PART 8 — FLASK APP AND ROUTES
# ============================================================

app = Flask(__name__)

# Allow requests from any origin (localhost, deployed portfolio, any other URL)
CORS(app, origins="*")

# Rate limiting protects the Groq quota (counts are kept in memory, per IP)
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

    # Validate the query
    if not query:
        print("[ASK] Empty query received -> 400")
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

# Make sure collection and data are ready before serving requests
setup_collection()

if __name__ == "__main__":

    app.run(host="0.0.0.0", port=PORT, debug=False)
