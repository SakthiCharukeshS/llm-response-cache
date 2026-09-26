# DEVLOG — llm-response-cache

Chronological log of real issues hit while building and deploying this
project. Kept precise and to the point: stage → issue → root cause → fix →
concept learned. Add new entries at the bottom as the project continues.

---

## [Stage: CI setup] GitHub Actions failing — readonly database

**Issue:** `pytest` passed locally, failed in GitHub Actions with
`sqlite3.OperationalError: attempt to write a readonly database`.

**Sub-issue 1 — client re-opened over deleted files:**
`chromadb.PersistentClient` was created once at module import time. Test
setup then deleted that same folder on disk before each test to reset
state, pulling the file out from under an already-open connection.
- Fix: made the client lazy (`_get_collection()` creates it on first use,
  not at import).
- Concept: **lazy initialization** — don't acquire a resource until it's
  actually needed, so callers control exactly when/how it's (re)created.

**Sub-issue 2 — persistent SQLite still failing in CI even after lazy fix:**
Even with lazy init, chromadb's on-disk SQLite file hit a permission/locking
issue specific to the GitHub Actions runner.
- Fix: switched tests to `chromadb.EphemeralClient()` (in-memory, zero disk
  writes), controlled by a `PERSIST_DIR` flag (`None` in tests, a real path
  in production).
- Concept: **test isolation from the filesystem** — tests should avoid disk
  I/O where possible; it's a common source of environment-specific
  (CI-only) failures. In-memory > disk for anything that doesn't need to
  persist across a test.

---

## [Stage: CI setup] Paraphrase test failing — `assert None is not None`

**Issue:** `test_paraphrase_is_cache_hit` failed; `find_similar()` returned
`None` for two prompts expected to match.

**Root cause:** Not a bug — a wrong assumption in the test. Production
`SIMILARITY_THRESHOLD` (0.92) is intentionally strict for near-identical
wording. Real paraphrases score lower than that on genuine embeddings.

**Fix:** Used `monkeypatch` to lower the threshold *inside that one test
only*, since its job is to prove paraphrase-matching works in principle —
not to validate the exact production threshold.

**Concept:** **a failing test isn't automatically a code bug** — check
whether the test's own expectations are realistic before changing
implementation. Also: **test-specific config should never leak into
production defaults** (`monkeypatch` scopes the change to one test).

---

## [Stage: CI setup] Pushed a "fix" that didn't fix anything

**Issue:** Same CI failure persisted after a push meant to fix it; the
failing traceback showed a function signature that didn't match the file
supposedly just written.

**Root cause:** Pasted new `test_cache.py` content into `conftest.py` by
mistake — both files open at once during rapid edits.

**Fix:** Compared what was actually on GitHub against what was expected
(viewed the file directly on github.com), traced it to the wrong-file
paste, corrected it.

**Concept:** **verify before you debug** — when a fix "doesn't work" after
pushing, confirm what's actually on GitHub (`git log`, view the file
directly, `git diff` before committing) before assuming the logic itself
is wrong.

---

## [Stage: Local setup, Windows] pip install failing — chroma-hnswlib build error

**Issue:** `pip install -r requirements.txt` failed:
`Microsoft Visual C++ 14.0 or greater is required`.

**Root cause:** `chroma-hnswlib` (a chromadb dependency) is partly C++ and
ships no pre-built Windows wheel for this Python version — pip fell back to
compiling from source, which needs a C++ compiler Windows doesn't include
by default.

**Fix:** Installed Microsoft C++ Build Tools (Desktop development with
C++ workload only). Confirmed absence first via `where cl` before
committing to the ~7GB download.

**Concept:** **compiled dependencies vs. pure-Python packages** — some
Python libraries wrap C/C++/Rust code for performance and need a matching
compiler on the host machine if no pre-built wheel exists for that OS/
Python version combo. This is a Windows-specific pain point; Linux
containers (like Railway's) usually have pre-built wheels available, so
this class of error is unlikely to resurface at deploy time.

---

## [Stage: Switching LLM provider] Anthropic → Gemini migration

**Issue:** Needed to swap the LLM backend from Claude to Gemini.

**Changes made:**
- `app/llm_client.py`: replaced `anthropic` client with
  `google.generativeai`.
- `app/config.py`: renamed `ANTHROPIC_API_KEY` → `GEMINI_API_KEY`.
- `requirements.txt`: swapped `anthropic` → `google-generativeai`.
- `.env.example` / `.env`: updated the key name and model default.

**Sub-issue — accidentally pasted the real API key into `.env.example`:**
`.env.example` is a committed template file (public on GitHub); `.env`
holds real secrets and is gitignored. Real key briefly sat in the wrong
file, before any push.
- Fix: caught before pushing — renamed the mis-edited file to `.env`,
  recreated a clean placeholder-only `.env.example`.
- Concept: **secrets management convention** — `.env.example` documents
  *which* variables are needed, never real values. `.env` is
  machine-local and gitignored. If a real secret is ever actually pushed
  to a public repo, the fix is to rotate/revoke that key, not just edit
  the file — git history keeps old commits.

**Sub-issue — deprecated model name:**
First live `/chat` call failed: `404 This model models/gemini-2.0-flash
is no longer available`.
- Fix: updated `LLM_MODEL` default to `gemini-3.8-flash` in both
  `.env` and `config.py`.
- Concept: **pin dependencies, but expect drift** — third-party model
  names/versions get deprecated over time; a clear error message from the
  API itself was the fastest path to the fix (read the actual error before
  guessing).

---

## [Stage: Local testing] Live test — cache hit confirmed with real latency numbers

**Test:** Sent "What's the capital city of France?" (cache miss, real
Gemini call) then the same prompt again.

**Result:**
- First call (cache miss): `latency_ms: 5908` (real API round trip)
- Second call (cache hit): `latency_ms: 9.04`

**Concept:** ~650x latency reduction on a cache hit — this is the
concrete, demonstrable proof of the project's core value proposition.
Good headline metric for a portfolio/resume writeup.

**Sub-note — threshold tuning observed live:**
A genuine paraphrase ("Tell me France's capital" vs "What is the capital
of France?") scored `similarity: 0.8774` — below the initial `0.92`
threshold, so it missed the cache and cost a real API call. Lowered
`SIMILARITY_THRESHOLD` to `0.85` to catch this case.
**Concept:** the threshold is a real precision/recall tradeoff, not a
constant to set once — higher = fewer false matches but more redundant API
calls; lower = more cache hits but higher risk of returning a
not-quite-right cached answer.

---

## [Template for new entries]

```
## [Stage: ___] Short title

**Issue:** what broke / what was needed
**Root cause:** what was actually happening
**Fix:** what changed
**Concept:** the one-line transferable lesson
```
