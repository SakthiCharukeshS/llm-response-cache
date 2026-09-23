import sqlite3
import time
from contextlib import contextmanager

DB_PATH = "cache.db"


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt TEXT NOT NULL,
                cache_hit INTEGER NOT NULL,
                similarity REAL,
                latency_ms REAL,
                created_at REAL
            )
        """)
        conn.commit()


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn
    finally:
        conn.close()


def log_request(prompt: str, cache_hit: bool, similarity: float, latency_ms: float):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO requests (prompt, cache_hit, similarity, latency_ms, created_at) VALUES (?, ?, ?, ?, ?)",
            (prompt, int(cache_hit), similarity, latency_ms, time.time()),
        )
        conn.commit()


def get_stats():
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
        hits = conn.execute("SELECT COUNT(*) FROM requests WHERE cache_hit = 1").fetchone()[0]
        avg_hit_latency = conn.execute(
            "SELECT AVG(latency_ms) FROM requests WHERE cache_hit = 1"
        ).fetchone()[0] or 0
        avg_miss_latency = conn.execute(
            "SELECT AVG(latency_ms) FROM requests WHERE cache_hit = 0"
        ).fetchone()[0] or 0
        recent = conn.execute(
            "SELECT prompt, cache_hit, similarity, created_at FROM requests ORDER BY id DESC LIMIT 10"
        ).fetchall()

    hit_rate = (hits / total * 100) if total else 0
    # Rough cost model: assume a miss costs $0.001, a hit costs ~$0
    estimated_savings = hits * 0.001

    return {
        "total_requests": total,
        "cache_hits": hits,
        "cache_misses": total - hits,
        "hit_rate_pct": round(hit_rate, 1),
        "avg_hit_latency_ms": round(avg_hit_latency, 1),
        "avg_miss_latency_ms": round(avg_miss_latency, 1),
        "estimated_savings_usd": round(estimated_savings, 4),
        "recent_requests": [
            {"prompt": r[0], "cache_hit": bool(r[1]), "similarity": r[2], "created_at": r[3]}
            for r in recent
        ],
    }
