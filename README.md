# llm-response-cache

A caching gateway that sits in front of an LLM API. Instead of caching by exact
string match, it embeds each incoming prompt and checks for a **previously
answered prompt with a similar meaning**. If one is found, it returns the
stored response instantly instead of paying for another API call.

**Live demo:** _add your Railway URL here once deployed_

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
                                    call Claude API ──▶ store (prompt, response)
                                              │
                                              ▼
                                        return response
```

- **app/main.py** — FastAPI app, exposes `/chat` and `/stats`
- **app/cache.py** — embeds prompts (sentence-transformers) and does similarity
  search (Chroma, an embedded vector store — no separate service needed)
- **app/llm_client.py** — wraps the actual call to the Claude API
- **app/db.py** — logs every request (hit/miss, latency) to SQLite for the
  stats dashboard
- **dashboard/index.html** — single-page stats view (hit rate, savings,
  recent requests)

## Run it locally

```bash
git clone https://github.com/yourusername/llm-response-cache.git
cd llm-response-cache
cp .env.example .env          # then add your ANTHROPIC_API_KEY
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
4. In the Railway dashboard, add environment variable `ANTHROPIC_API_KEY`.
5. Settings → Networking → Generate Domain to get a public URL.
6. Every push to `main` auto-redeploys.

## What this demonstrates

Version control → local dev → automated tests (pytest) → CI (GitHub Actions)
→ containerization (Docker) → CD (Railway auto-deploy on push) → a public,
shareable URL with a working stats dashboard on top.
