import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app import cache, db
from app.llm_client import call_llm

app = FastAPI(title="llm-response-cache")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init_db()

STATIC_DIR = Path(__file__).parent / "static"


class ChatRequest(BaseModel):
    prompt: str


class ChatResponse(BaseModel):
    response: str
    cache_hit: bool
    similarity: float
    latency_ms: float


@app.get("/")
def root():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"status": "ok", "service": "llm-response-cache"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    start = time.time()

    cached_response, similarity = cache.find_similar(req.prompt)

    if cached_response is not None:
        latency_ms = (time.time() - start) * 1000
        db.log_request(req.prompt, True, similarity, latency_ms)
        return ChatResponse(
            response=cached_response,
            cache_hit=True,
            similarity=round(similarity, 4),
            latency_ms=round(latency_ms, 2),
        )

    response_text = call_llm(req.prompt)
    cache.store(req.prompt, response_text)

    latency_ms = (time.time() - start) * 1000
    db.log_request(req.prompt, False, similarity, latency_ms)

    return ChatResponse(
        response=response_text,
        cache_hit=False,
        similarity=round(similarity, 4),
        latency_ms=round(latency_ms, 2),
    )


@app.get("/stats")
def stats():
    return db.get_stats()