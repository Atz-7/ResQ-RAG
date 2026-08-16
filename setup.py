import os
from dotenv import load_dotenv
from supabase import create_client, Client
from sentence_transformers import SentenceTransformer

# 1. Load variables from .env
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

print(f"Connecting to Supabase at: {SUPABASE_URL}")

if not SUPABASE_URL or "your-project" in SUPABASE_URL:
    raise ValueError("SUPABASE_URL is missing or still set to the placeholder in .env!")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# 2. Initialize Local Embedding Model
print("Loading local embedding model...")
embedder = SentenceTransformer('all-MiniLM-L6-v2')

def ingest_sop(title: str, content: str, lat: float, lng: float):
    print(f"Generating embedding for: {title}...")
    
    # 384-dimensional vector from Hugging Face
    embedding = embedder.encode(content).tolist()
    location_wkt = f"POINT({lng} {lat})"

    print("Pushing to Supabase...")
    data, count = supabase.table('disaster_knowledge').insert({
        "title": title,
        "content": content,
        "embedding": embedding,
        "location": location_wkt
    }).execute()
    
    print("Success! Data ingested into Supabase.")
    return data

# --- Sample Flood Protocol ---
sample_title = "Flood Evacuation SOP - Sector 4"
sample_text = """
Initiate immediate evacuation if water levels breach the 2-meter mark at the 
Sector 4 river gauge. Primary egress route is via Highway 9 northbound. 
Secondary egress is via the elevated transit rail line. Dispatch inflatable 
rescue boats to coordinate grid 4A.
"""

ingest_sop(sample_title, sample_text, 22.5726, 88.3639)