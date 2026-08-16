import os
import traceback

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from supabase import create_client, Client
from sentence_transformers import SentenceTransformer

from retrieval import generate_rescue_plan


# ============================================================
# LOAD ENVIRONMENT
# ============================================================

load_dotenv()


# ============================================================
# FASTAPI
# ============================================================

app = FastAPI(
    title="ResQ-RAG Backend",
    description="Conversational emergency-response RAG system"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,

    allow_origins=["*"],

    allow_credentials=True,

    allow_methods=["*"],

    allow_headers=["*"],
)


# ============================================================
# SUPABASE
# ============================================================

SUPABASE_URL = os.getenv(
    "SUPABASE_URL"
)

SUPABASE_KEY = os.getenv(
    "SUPABASE_KEY"
)

if not SUPABASE_URL:
    raise ValueError(
        "SUPABASE_URL is missing from .env"
    )

if not SUPABASE_KEY:
    raise ValueError(
        "SUPABASE_KEY is missing from .env"
    )


supabase: Client = create_client(
    SUPABASE_URL,
    SUPABASE_KEY
)


# ============================================================
# EMBEDDING MODEL FOR INGESTION
# ============================================================

embedder = SentenceTransformer(
    "all-MiniLM-L6-v2"
)


# ============================================================
# REQUEST MODELS
# ============================================================

class ChatMessage(BaseModel):

    role: str

    content: str


class EmergencyReport(BaseModel):

    query: str

    lat: float

    lng: float

    history: list[ChatMessage] = []


class SOPIngestion(BaseModel):

    title: str

    content: str

    lat: float

    lng: float


# ============================================================
# ROOT ENDPOINT
# ============================================================

@app.get("/")
async def root():

    return {
        "status": "online",
        "service": "ResQ-RAG",
        "message": "ResQ-RAG backend is running."
    }


# ============================================================
# CHAT / EMERGENCY ENDPOINT
# ============================================================

@app.post("/api/emergency")
async def handle_emergency(
    report: EmergencyReport
):

    try:

        print("\n")
        print("===================================")
        print("NEW CHAT MESSAGE")
        print("===================================")

        print(
            "User:",
            report.query
        )

        print(
            "Location:",
            report.lat,
            report.lng
        )

        print(
            "History messages:",
            len(report.history)
        )


        # Convert Pydantic models to dictionaries

        history = [
            {
                "role": message.role,
                "content": message.content
            }

            for message in report.history
        ]


        # Generate conversational RAG response

        plan = generate_rescue_plan(

            user_query=report.query,

            lat=report.lat,

            lng=report.lng,

            chat_history=history
        )


        return {

            "status": "success",

            "plan": plan

        }


    except Exception as e:

        print(
            "--- CRITICAL BACKEND ERROR ---"
        )

        traceback.print_exc()

        raise HTTPException(

            status_code=500,

            detail=str(e)

        )


# ============================================================
# INGEST SOP
# ============================================================

@app.post("/api/ingest")
async def ingest_sop(
    sop: SOPIngestion
):

    try:

        print(
            "\nIngesting SOP:",
            sop.title
        )


        # Create embedding

        embedding = embedder.encode(
            sop.content
        ).tolist()


        # Insert into Supabase

        supabase.table(
            "sops"
        ).insert({

            "title": sop.title,

            "content": sop.content,

            "lat": sop.lat,

            "lng": sop.lng,

            "embedding": embedding

        }).execute()


        return {

            "status": "success",

            "message":
                f"Successfully synced '{sop.title}' to database!"

        }


    except Exception as e:

        print(
            "--- INGESTION ERROR ---"
        )

        traceback.print_exc()

        raise HTTPException(

            status_code=500,

            detail=str(e)

        )


# ============================================================
# RUN SERVER
# ============================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(

        "main:app",

        host="0.0.0.0",

        port=8000,

        reload=True

    )