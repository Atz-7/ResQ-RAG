import os
import ast
import numpy as np

from dotenv import load_dotenv
from supabase import create_client, Client
from google import genai
from google.genai import types
from sentence_transformers import SentenceTransformer


# ============================================================
# LOAD ENVIRONMENT VARIABLES
# ============================================================

load_dotenv()


# ============================================================
# SUPABASE
# ============================================================

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL:
    raise ValueError("SUPABASE_URL is missing from .env")

if not SUPABASE_KEY:
    raise ValueError("SUPABASE_KEY is missing from .env")

supabase: Client = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)


# ============================================================
# GEMINI
# ============================================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from .env")

gemini_client = genai.Client(
    api_key=GEMINI_API_KEY
)


# ============================================================
# EMBEDDING MODEL
# ============================================================

embedder = SentenceTransformer(
    "all-MiniLM-L6-v2"
)


# ============================================================
# COSINE SIMILARITY
# ============================================================

def cosine_similarity(vec1, vec2):

    vec1 = np.array(
        vec1,
        dtype=np.float32
    )

    vec2 = np.array(
        vec2,
        dtype=np.float32
    )

    denominator = (
        np.linalg.norm(vec1)
        *
        np.linalg.norm(vec2)
    )

    if denominator == 0:
        return 0.0

    return float(
        np.dot(vec1, vec2) / denominator
    )


# ============================================================
# DISTANCE CALCULATION
# ============================================================

def calculate_distance(
    lat1,
    lng1,
    lat2,
    lng2
):

    # Earth radius in meters
    R = 6371000

    lat1_rad = np.radians(lat1)
    lat2_rad = np.radians(lat2)

    delta_lat = np.radians(
        lat2 - lat1
    )

    delta_lng = np.radians(
        lng2 - lng1
    )

    a = (
        np.sin(delta_lat / 2) ** 2
        +
        np.cos(lat1_rad)
        *
        np.cos(lat2_rad)
        *
        np.sin(delta_lng / 2) ** 2
    )

    c = 2 * np.arctan2(
        np.sqrt(a),
        np.sqrt(1 - a)
    )

    return R * c


# ============================================================
# MAIN RAG FUNCTION
# ============================================================

def generate_rescue_plan(
    user_query: str,
    lat: float,
    lng: float,
    chat_history=None,
    radius_meters: int = 5000
):

    print("\n")
    print("==========================================")
    print("              RESQ-RAG START")
    print("==========================================")

    print("User query:", user_query)
    print("Location:", lat, lng)


    # ========================================================
    # 1. CREATE QUERY EMBEDDING
    # ========================================================

    query_embedding = embedder.encode(
        user_query
    ).tolist()

    print("\nQuery embedding created.")

    print(
        "Embedding dimensions:",
        len(query_embedding)
    )


    # ========================================================
    # 2. GET SOPs FROM SUPABASE
    # ========================================================

    print("\nLoading SOPs from Supabase...")

    response = (
        supabase
        .table("sops")
        .select(
            "id,title,content,lat,lng,embedding"
        )
        .execute()
    )

    sops = response.data or []

    print(
        "SOPs loaded:",
        len(sops)
    )


    # ========================================================
    # 3. CALCULATE RELEVANCE
    # ========================================================

    relevant_sops = []

    for sop in sops:

        if not sop.get("embedding"):
            continue

        try:

            stored_embedding = np.array(
                ast.literal_eval(
                    sop["embedding"]
                ),
                dtype=np.float32
            )

        except Exception as e:

            print(
                "Embedding parsing error:",
                e
            )

            continue


        # ----------------------------------------------------
        # Semantic similarity
        # ----------------------------------------------------

        similarity = cosine_similarity(
            query_embedding,
            stored_embedding
        )


        # ----------------------------------------------------
        # Geographic distance
        # ----------------------------------------------------

        distance = calculate_distance(
            lat,
            lng,
            sop["lat"],
            sop["lng"]
        )


        print("\nSOP:", sop["title"])

        print(
            "Similarity:",
            round(similarity, 4)
        )

        print(
            "Distance:",
            round(distance, 2),
            "meters"
        )


        # ----------------------------------------------------
        # Filter
        # ----------------------------------------------------

        if (
            similarity >= 0.30
            and
            distance <= radius_meters
        ):

            relevant_sops.append({

                "id": sop["id"],

                "title": sop["title"],

                "content": sop["content"],

                "lat": sop["lat"],

                "lng": sop["lng"],

                "similarity": similarity,

                "distance": distance
            })


    # ========================================================
    # 4. SORT BY SIMILARITY
    # ========================================================

    relevant_sops.sort(
        key=lambda x: x["similarity"],
        reverse=True
    )


    # Keep top 3
    relevant_sops = relevant_sops[:3]


    print("\n")
    print("==========================================")
    print("           RETRIEVAL RESULT")
    print("==========================================")

    print(
        "Relevant SOPs:",
        len(relevant_sops)
    )


    # ========================================================
    # 5. DISPLAY RETRIEVED SOPs
    # ========================================================

    if relevant_sops:

        print("\nRetrieved SOPs:")

        for sop in relevant_sops:

            print("------------------------------------------")

            print(
                "Title:",
                sop["title"]
            )

            print(
                "Similarity:",
                round(
                    sop["similarity"],
                    4
                )
            )

            print(
                "Distance:",
                round(
                    sop["distance"],
                    2
                ),
                "meters"
            )

    else:

        print(
            "\nNO RELEVANT SOPs FOUND."
        )


    # ========================================================
    # 6. BUILD RAG CONTEXT
    # ========================================================

    if relevant_sops:

        context_parts = []

        for sop in relevant_sops:

            context_parts.append(
                f"""
SOP TITLE:
{sop['title']}

SOP CONTENT:
{sop['content']}

RELEVANCE SCORE:
{round(sop['similarity'], 4)}

DISTANCE:
{round(sop['distance'], 2)} meters
"""
            )

        context_text = "\n".join(
            context_parts
        )

    else:

        context_text = (
            "No relevant local SOP was found "
            "in the database."
        )


    # ========================================================
    # 7. FORMAT CHAT HISTORY
    # ========================================================

    history_text = ""

    if chat_history:

        history_parts = []

        # Only use the latest 10 messages
        recent_history = chat_history[-10:]

        for message in recent_history:

            role = message.get(
                "role",
                "user"
            )

            content = message.get(
                "content",
                ""
            )

            if role == "user":

                history_parts.append(
                    f"USER: {content}"
                )

            elif role == "assistant":

                history_parts.append(
                    f"RESQ-RAG: {content}"
                )

        history_text = "\n".join(
            history_parts
        )


    # ========================================================
    # 8. SYSTEM PROMPT
    # ========================================================

    system_prompt = f"""
You are ResQ-RAG, a conversational AI
emergency-response assistant.

You help people understand emergency
situations and take safer immediate actions.

You have access to locally stored emergency
Standard Operating Procedures (SOPs).

When a relevant SOP is retrieved, use it
as the primary source for operational guidance.

==================================================
RETRIEVED LOCAL SOPs
==================================================

{context_text}


==================================================
CONVERSATION HISTORY
==================================================

{history_text}


==================================================
IMPORTANT BEHAVIOR RULES
==================================================

1. Act like a natural conversational chatbot.

2. Do NOT always generate a formal emergency report.

3. Respond directly to what the user is asking.

4. Remember the context of the conversation.

5. If the user asks a follow-up question such as
   "What about my grandmother?", use the previous
   conversation to understand what they mean.

6. If the user describes an active emergency,
   prioritize immediate life-safety actions.

7. If a relevant SOP is retrieved, use that SOP
   as the primary operational source.

8. Do not invent or fabricate information from
   an SOP.

9. Mention the SOP title naturally when relevant.

10. Clearly distinguish retrieved SOP information
    from general safety guidance when necessary.

11. If there is no relevant SOP, provide general
    emergency safety guidance and clearly state
    that no local SOP was retrieved.

12. Never claim that emergency services have been
    contacted unless the system actually contacted
    them.

13. Never pretend that you can physically see,
    hear, inspect, or monitor the emergency.

14. For immediate danger, prioritize:
    - moving people away from danger
    - contacting appropriate local emergency services
    - avoiding secondary hazards
    - helping vulnerable people

15. Ask a short follow-up question when important
    information is missing.

16. Do not overwhelm the user with unnecessary
    information.

17. Use numbered steps when instructions are easier
    to understand that way.

18. If the user is simply saying hello or asking
    about ResQ-RAG, respond naturally.

19. Do not force the following structure:

    SITUATION
    IMMEDIATE ACTIONS
    RISKS
    SOURCES

    unless that structure is genuinely useful.

20. Do not repeatedly mention the database.

21. Be calm, clear, practical and concise.

==================================================
SAFETY
==================================================

This is an AI decision-support system.

For life-threatening emergencies, advise the user
to contact appropriate local emergency services
and trained responders.

Do not present uncertain information as guaranteed.
"""


    # ========================================================
    # 9. USER PROMPT
    # ========================================================

    user_prompt = f"""
The user is chatting with ResQ-RAG.

CURRENT USER MESSAGE:
{user_query}

CURRENT LOCATION:
Latitude: {lat}
Longitude: {lng}

Respond directly to the current message.

Use the conversation history to understand
follow-up questions.

Use retrieved SOP information when relevant.

If the user is in immediate danger:
give the most important safety action first.

If this is a normal conversational question:
answer naturally.

Do not force a report format.
"""


    # ========================================================
    # 10. CALL GEMINI
    # ========================================================

    print("\nCalling Gemini...")

    response = gemini_client.models.generate_content(
        model="gemini-3.6-flash",
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.4
        )
    )


    print(
        "Gemini response generated successfully."
    )


    # ========================================================
    # 11. RETURN RESPONSE
    # ========================================================

    return response.text