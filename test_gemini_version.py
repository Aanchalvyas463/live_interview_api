import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found")

# Create client
client = genai.Client(api_key=api_key)

# List available models
for model in client.models.list():
    print(model.name)
