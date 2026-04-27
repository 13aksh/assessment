# Portcast API

A REST API built with FastAPI and SQLite that fetches, stores, and searches text paragraphs.

---

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/fetch` | Fetch a paragraph from metaphorpsum.com, persist it, return it. Returns **201** because a new resource is created. |
| `GET` | `/search?words=x,y&op=and\|or` | Search stored paragraphs by keyword with AND/OR logic. Returns **200** with an empty list when no results match. |
| `GET` | `/dictionary` | Return the top 10 most frequent words across all stored paragraphs, enriched with definitions from dictionaryapi.dev. |

---

## Project Structure

```
portcast/
├── app/
│   ├── main.py                  # App factory, lifespan, exception handlers
│   ├── models.py                # SQLAlchemy ORM model (Paragraph)
│   ├── api/
│   │   ├── dependencies.py      # FastAPI Depends factories — service assembly
│   │   └── routes/
│   │       ├── fetch.py
│   │       ├── search.py
│   │       └── dictionary.py
│   ├── services/
│   │   ├── paragraph.py         # fetch + search business logic
│   │   └── dictionary.py        # word frequency + definition enrichment
│   ├── repositories/
│   │   └── paragraph.py         # all DB access, no business logic
│   ├── third_party/
│   │   ├── metaphorpsum.py      # MetaphorpsumClient
│   │   └── dictionaryapi.py     # DictionaryApiClient
│   ├── schemas/
│   │   ├── paragraph.py         # ParagraphOut, SearchRequest, SearchResponse
│   │   └── dictionary.py        # WordDefinition, DictionaryResponse
│   └── core/
│       ├── config.py            # Settings via pydantic-settings
│       ├── database.py          # Engine, session factory, WAL setup
│       └── exceptions.py        # Domain exceptions (handlers wired in main.py)
├── tests/
│   ├── conftest.py              # Shared fixtures: in-memory DB, mock HTTP client
│   ├── unit/                    # Service-layer tests, all deps mocked
│   └── integration/             # End-to-end via FastAPI TestClient
├── data/                        # SQLite file lives here (volume-mounted)
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## Architecture Decisions

**Framework — FastAPI**
Chosen for its async-native design, automatic OpenAPI docs, and Pydantic v2 validation. All routes and service calls are `async def`, enabling non-blocking I/O throughout.

**Storage — SQLite with WAL mode**
SQLite is a valid persistent storage layer for this scale and requires no separate service. WAL (Write-Ahead Logging) mode is enabled on startup via a single pragma, allowing reads to proceed concurrently during a write — so `/search` and `/dictionary` are never blocked by a `/fetch`. At production scale this would be replaced with Cloud SQL (PostgreSQL).

**Search — two-pass word-boundary matching**
A broad OR-LIKE query pulls candidate rows from SQLite (fast, index-friendly). A second pass in Python applies `re.search(r'\bword\b')` to enforce whole-word boundaries, preventing substring false-positives (e.g. searching "shop" would otherwise match "grasshopper"). SQLite has no native async-compatible REGEXP support via `aiosqlite`, so the boundary check runs in Python on the already-small candidate set. At production scale, PostgreSQL's `tsvector` + `GIN` index would replace both passes with sub-millisecond full-text search.

**HTTP client — single lifespan AsyncClient**
A single `httpx.AsyncClient` is created at app startup and stored on `app.state`. This keeps the TCP connection pool alive across requests, avoiding per-request handshake overhead. The client is passed into third-party classes via FastAPI's dependency injection and closed cleanly on shutdown.

**Stopwords — hardcoded set**
A hardcoded set of ~50 common English stopwords is used to filter noise from word frequency counts. At production scale this would be replaced with `nltk.corpus.stopwords`, which covers 179 languages and is regularly maintained.

**Dependency injection — no tight coupling**
Services, repositories, and third-party clients are assembled in `api/dependencies.py` using FastAPI's `Depends`. This means the entire dependency graph can be swapped in tests by overriding a single factory function — no monkeypatching required.

---

## Local Setup

**Prerequisites:** Docker and Docker Compose.

```bash
# 1. Clone the repo
git clone <repo-url> && cd portcast

# 2. Copy environment file
cp .env.example .env

# 3. Start the service
docker compose up --build

# 4. API is available at http://localhost:8000
# 5. Interactive docs at http://localhost:8000/docs
```

---

## Running Tests

```bash
# Install dependencies
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run all tests
python -m pytest tests/ -v

# Run with coverage report
python -m pytest tests/ --cov=app --cov-report=term-missing

# Run only unit tests
python -m pytest tests/unit/

# Run only integration tests
python -m pytest tests/integration/
```

> **Note:** use `python -m pytest` rather than bare `pytest` to ensure the test runner uses the active virtual environment's interpreter, especially if you have conda or multiple Python versions on your PATH.

---

## Configuration

All settings are read from environment variables (or a `.env` file). Copy `.env.example` to `.env` to get started — the defaults work out of the box for local development.

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./data/paragraphs.db` | SQLAlchemy async DB URL |
| `METAPHORPSUM_BASE_URL` | `http://metaphorpsum.com` | Base URL for the paragraph source |
| `DICTIONARY_BASE_URL` | `https://api.dictionaryapi.dev/api/v2/entries/en` | Base URL for definitions |
| `HTTP_TIMEOUT` | `10.0` | Timeout in seconds for outbound HTTP requests |
| `HTTP_RETRIES` | `2` | Unused by current clients; reserved for retry middleware |

---

## AI Assistance Disclosure

I built this project with significant use of AI (Claude Sonnet 4.6 to be precise). It was a deliberate choice as I use it for my day to day coding and Architecture decisions and tasks. Below is the description of how I've used the AI and made decision.

**What I did**
- Decided to go with FastAPI with SQLite after careful consideration and tradeoffs, django would've been too heavy, pure python would've been too much "re-inventing the wheel".
- Iterated for finalising the architecture, scaffolding, naming convention. 
- All the logic, coding style, modularity in code. Also key decision within each API to implement.
- In `/search` API I've used the exact match so that if the search is for the key word "shop", then the paragraph with "grasshopper" should not be selected. My suggestion: we should also have type of search option just like we have in our coding IDEs (contains, case-match, exact-word).
- In `/dictionary` I hardcoded a list of 50 stop-words, as they'll always be more present than any other words. In production env, I would prefere using some library to keep track of such words.
- Decided to keep the lifespan approach for `AsyncClient` after discussing the tradeoffs (connection pooling, lifecycle correctness)
- Preferred top-down approach for implementation (routes first, services second, repository last), as the scope and requirements were specifically for the APIs.
- Review the code, check the design choices, implementation sync with the architecture decisions made above.

**What did AI do**
- Created the decided repo structure, scaffolding.
- Implemented the code as per the decided architecture and tradeoffs above.
- Wrote all the test cases.
- Created Dockerfile, docker-compose.yml, `.gitignore`, `.dockerignore`
- Updated README file

**What I would've done if I had more time**
- Asked more questions about scale, what RPM/RPS is required, uptime requirements, infra preferences etc.
- Used PostgreSQL as the DB - and depending on the above point, I would've decided that should it be multi AZ, read-write, or other architecture.
- CI/CD pipeline. This is usually my first preference, once we decide on the infra, this is the first thing I do.
- Used AI more heavily, more time discussing the trade-offs of architecture choices.

**Why this approach:**
AI assistance was used to move fast on predictable, structural work — scaffolding, boilerplate, and test harness — while keeping architectural decisions and code review in human hands.

## **Note**
In this README, this section `AI Assistance Disclosure` is completely written by me, all other things were written by AI.
