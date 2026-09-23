import chromadb
from sentence_transformers import SentenceTransformer

from app.config import SIMILARITY_THRESHOLD

# Loaded once at startup - a small, fast local embedding model (no API key needed)
_embedder = SentenceTransformer("all-MiniLM-L6-v2")

_client = chromadb.PersistentClient(path="./chroma_store")
_collection = _client.get_or_create_collection(name="llm_responses")

_next_id = _collection.count()


def _embed(text: str):
    return _embedder.encode(text).tolist()


def find_similar(prompt: str):
    """
    Look for a previously answered prompt that's semantically close enough
    to count as 'the same question'. Returns (response, similarity) or (None, 0).
    """
    if _collection.count() == 0:
        return None, 0.0

    embedding = _embed(prompt)
    result = _collection.query(query_embeddings=[embedding], n_results=1)

    if not result["ids"][0]:
        return None, 0.0

    distance = result["distances"][0][0]
    # Chroma returns cosine distance (0 = identical); convert to similarity
    similarity = 1 - distance
    response = result["metadatas"][0][0]["response"]

    if similarity >= SIMILARITY_THRESHOLD:
        return response, similarity
    return None, similarity


def store(prompt: str, response: str):
    global _next_id
    embedding = _embed(prompt)
    _collection.add(
        ids=[str(_next_id)],
        embeddings=[embedding],
        metadatas=[{"prompt": prompt, "response": response}],
    )
    _next_id += 1
