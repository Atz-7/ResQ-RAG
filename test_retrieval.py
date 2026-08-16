import os
import ast
import numpy as np

from dotenv import load_dotenv
from supabase import create_client
from sentence_transformers import SentenceTransformer


# ==========================================
# LOAD ENVIRONMENT
# ==========================================

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)


# ==========================================
# LOAD EMBEDDING MODEL
# ==========================================

print("Loading embedding model...")

embedder = SentenceTransformer(
    "all-MiniLM-L6-v2"
)

print("Embedding model loaded.")


# ==========================================
# GET SOP
# ==========================================

print("\nReading SOP from Supabase...")

response = (
    supabase
    .table("sops")
    .select("id,title,lat,lng,embedding")
    .limit(1)
    .execute()
)

rows = response.data or []

print("Rows found:", len(rows))

if not rows:
    print("ERROR: No SOP found.")
    exit()

sop = rows[0]

print("\nSOP:")
print("ID:", sop["id"])
print("Title:", sop["title"])
print("Location:", sop["lat"], sop["lng"])


# ==========================================
# GET STORED EMBEDDING
# ==========================================

stored_embedding_text = sop["embedding"]

print("\nStored embedding type:")
print(type(stored_embedding_text))

print("\nStored embedding starts with:")
print(stored_embedding_text[:100])


stored_embedding = np.array(
    ast.literal_eval(stored_embedding_text),
    dtype=np.float32
)

print("\nStored embedding dimensions:")
print(len(stored_embedding))


# ==========================================
# CREATE QUERY EMBEDDING
# ==========================================

query = (
    "Heavy rainfall is causing flooding near "
    "a residential area. What should we do?"
)

query_embedding = embedder.encode(query)

print("\nQuery embedding dimensions:")
print(len(query_embedding))


# ==========================================
# LOCAL SIMILARITY
# ==========================================

similarity = np.dot(
    query_embedding,
    stored_embedding
) / (
    np.linalg.norm(query_embedding)
    *
    np.linalg.norm(stored_embedding)
)

print("\n===================================")
print("LOCAL COSINE SIMILARITY")
print("===================================")

print("Similarity:", similarity)


# ==========================================
# TEST 1
# SEND STORED EMBEDDING TO RPC
# ==========================================

print("\n===================================")
print("TEST 1: STORED EMBEDDING")
print("===================================")

try:

    rpc1 = supabase.rpc(
        "search_sops",
        {
            "query_embedding_text": stored_embedding_text,
            "match_threshold": 0.0,
            "match_count": 3
        }
    ).execute()

    print("\nRPC RESULT USING STORED EMBEDDING:")
    print(rpc1.data)

    print(
        "\nRESULT COUNT:",
        len(rpc1.data or [])
    )

except Exception as e:

    print("\nRPC ERROR:")
    print(type(e).__name__)
    print(str(e))


# ==========================================
# TEST 2
# SEND QUERY EMBEDDING TO RPC
# ==========================================

print("\n===================================")
print("TEST 2: QUERY EMBEDDING")
print("===================================")

query_embedding_text = str(
    query_embedding.tolist()
)

print("\nQuery vector string starts with:")
print(query_embedding_text[:100])

try:

    rpc2 = supabase.rpc(
        "search_sops",
        {
            "query_embedding_text": query_embedding_text,
            "match_threshold": 0.0,
            "match_count": 3
        }
    ).execute()

    print("\nRPC RESULT USING QUERY EMBEDDING:")
    print(rpc2.data)

    print(
        "\nRESULT COUNT:",
        len(rpc2.data or [])
    )

except Exception as e:

    print("\nRPC ERROR:")
    print(type(e).__name__)
    print(str(e))