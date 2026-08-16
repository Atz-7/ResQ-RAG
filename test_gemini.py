import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

print("Gemini key loaded:", bool(api_key))

if not api_key:
    print("ERROR: GEMINI_API_KEY was not found in .env")
    exit()

print("Creating Gemini client...")

client = genai.Client(api_key=api_key)

print("Calling Gemini...")

response = client.models.generate_content(
    model="gemini-3.6-flash",
    contents="Say hello in one short sentence."
)


print("\nGemini response:")
print(response.text)