import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./cache.db")

# Cosine similarity threshold above which two prompts are treated as "the same question"
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.92"))

# Which Claude model to call on a cache miss
LLM_MODEL = os.getenv("LLM_MODEL", "claude-haiku-4-5-20251001")
