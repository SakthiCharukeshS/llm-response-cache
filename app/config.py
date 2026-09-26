import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./cache.db")

# Cosine similarity threshold above which two prompts are treated as "the same question"
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.92"))

# Which Gemini model to call on a cache miss
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-3.8-flash")