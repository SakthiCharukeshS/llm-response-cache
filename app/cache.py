import chromadb
from sentence_transformers import SentenceTransformer

from app.config import SIMILARITY_THRESHOLD

_embedder = None
_client = None
_collection = None
_next_id = 0

# Where to persist the vector store on disk when the real server runs.
# Tests set this to None (see tests/conftest.py) so they use a fast
# in-memory store instead -- this avoids file-permission/locking issues
# some CI runners hit when writing chromadb's sqlite file to disk.
PERSIST_DIR = "./chroma_store"


def _get_embedder():
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer("all-MiniLM-L6-v2")
    return _embedder


def _get_collection():
    global _client, _collection, _next_id
    if _collection is None:
        if PERSIST_DIR:
            _client = chromadb.PersistentClient(path=PERSIST_DIR)
        else:
            _client = chromadb.EphemeralClient()
        _collection = _client.get_or_create_collection(name="llm_responses")
        _next_id = _collection.count()
    return _collection


def _embed(text: str):
    return _get_embedder().encode(text).tolist()


def find_similar(prompt: str):
    """
    Look for a previously answered prompt that's semantically close enough
    to count as 'the same question'. Returns (response, similarity) or (None, 0).
    """
    collection = _get_collection()

    if collection.count() == 0:
        return None, 0.0

    embedding = _embed(prompt)
    result = collection.query(query_embeddings=[embedding], n_results=1)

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
    collection = _get_collection()
    embedding = _embed(prompt)
    collection.add(
        ids=[str(_next_id)],
        embeddings=[embedding],
        metadatas=[{"prompt": prompt, "response": response}],
    )
    _next_id += 1


def reset():
    """Drops the in-memory handles so the next call opens a fresh connection.
    Used by tests to guarantee a clean store between test cases."""
    global _client, _collection, _next_id
    _client = None
    _collection = None
    _next_id = 0