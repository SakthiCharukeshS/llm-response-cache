# llm-response-cache

A caching gateway that sits in front of an LLM API. Instead of caching by exact
string match, it embeds each incoming prompt and checks for a **previously
answered prompt with a similar meaning**. If one is found, it returns the
stored response instead of paying for another API call.

**Live demo:** https://llm-response-cache-production.up.railway.app/docs

## The problem

Apps that call LLM APIs pay for every request, even when many requests are
near-duplicates — the same question asked with different wording. Exact-match
caching misses almost all of this. This project catches it.

## Architecture

```
client ──▶ POST /chat ──▶ embed prompt ──▶ search vector store
                                              │
                          similar enough? ────┼──── yes ──▶ return cached response
                                              │
                                              no
                                              │
                                              ▼
                                    call Gemini API ──▶ store (prompt, response)
                                              │
                                              ▼
                                        return response
```

- **app/main.py** — FastAPI app, exposes `/chat` and `/stats`
- **app/cache.py** — embeds prompts (sentence-transformers) and does similarity
  search (Chroma, an embedded vector store — no separate service needed)
- **app/llm_client.py** — wraps the actual call to the Gemini API
- **app/db.py** — logs every request (hit/miss, latency) to SQLite for the
  stats dashboard
- **dashboard/index.html** — single-page stats view (hit rate, savings,
  recent requests)

## Results (measured, not estimated)

Tested locally with `all-MiniLM-L6-v2` embeddings and a 0.85 similarity
threshold:

| Call | Cache result | Latency |
|---|---|---|
| "What's the capital city of France?" (first ask) | miss — real Gemini call | ~5,900 ms |
| "Tell me France's capital" (paraphrase, second ask) | **hit** | **~9 ms** |

That's roughly a **650x** latency reduction on a cache hit, plus zero
marginal API cost for that second call.

**Note on the live Railway deployment:** on Railway's free-tier shared CPU,
every `/chat` call — hit or miss — spends ~10–12 seconds computing the
prompt's embedding before the cache lookup even happens, so the dramatic
speedup above is most visible when running locally or on a machine with a
dedicated CPU. The cache is still working correctly in production
(`cache_hit: true` on repeats, and zero extra Gemini calls) — the
constrained hosting tier just makes the embedding step itself the
bottleneck instead of the LLM call. See `DEVLOG.md` for the full
investigation.

## Run it locally

```bash
git clone https://github.com/yourusername/llm-response-cache.git
cd llm-response-cache
cp .env.example .env          # then add your GEMINI_API_KEY
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Try it:

```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is the capital of France?"}'

curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Tell me the capital city of France"}'
# second call should return cache_hit: true
```

Open `dashboard/index.html` in a browser to see live stats.

## Run the tests

```bash
pytest tests/ -v
```

## Run with Docker

```bash
docker build -t llm-response-cache .
docker run -p 8000:8000 --env-file .env llm-response-cache
```

## Deploy (Railway)

1. Push this repo to GitHub.
2. On [railway.app](https://railway.app), New Project → Deploy from GitHub
   repo → select this repo.
3. Railway detects the Dockerfile and builds automatically.
4. In the Railway dashboard's Variables tab, add: `GEMINI_API_KEY`,
   `SIMILARITY_THRESHOLD` (e.g. `0.85`), `LLM_MODEL` (e.g. `gemini-3.8-flash`),
   `DATABASE_URL` (`sqlite:///./cache.db`).
5. Settings → Networking → Generate Domain to get a public URL.
6. Every push to `main` auto-redeploys.

## What this demonstrates

Version control → local dev → automated tests (pytest) → CI (GitHub Actions)
→ containerization (Docker) → CD (Railway auto-deploy on push) → a public,
shareable URL with a working stats dashboard on top.

See `DEVLOG.md` for a detailed log of every real issue hit while building
and deploying this (CI infra bugs, a Windows build-tooling gap, an API
migration, and a production performance finding) — kept as an honest record
rather than a polished afterthought.
