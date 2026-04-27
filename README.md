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
│       └── exceptions.py        # Domain exceptions + HTTP handlers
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

**Search — SQL LIKE with AND/OR logic**
Search filters are built as `LIKE '%word%'` conditions joined with SQLAlchemy's `and_()` or `or_()`. This is clear, maintainable, and sufficient for the dataset size. At production scale, PostgreSQL's `tsvector` + `GIN` index would give sub-millisecond full-text search without application-level filtering.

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
pytest

# Run with coverage report
pytest --cov=app --cov-report=term-missing

# Run only unit tests
pytest tests/unit/

# Run only integration tests
pytest tests/integration/
```

---

## Deployment on GCP

### Prerequisites
- GCP project with billing enabled
- `gcloud` CLI authenticated (`gcloud auth login`)
- Docker installed locally

### 1. Build and push the image

```bash
export PROJECT_ID=your-gcp-project-id
export REGION=asia-south1
export IMAGE=gcr.io/$PROJECT_ID/portcast-api

docker build -t $IMAGE .
docker push $IMAGE
```

Or using Artifact Registry (recommended):

```bash
export IMAGE=$REGION-docker.pkg.dev/$PROJECT_ID/portcast/api

gcloud artifacts repositories create portcast \
  --repository-format=docker \
  --location=$REGION

gcloud auth configure-docker $REGION-docker.pkg.dev
docker build -t $IMAGE .
docker push $IMAGE
```

### 2. Deploy to Cloud Run

```bash
gcloud run deploy portcast-api \
  --image $IMAGE \
  --region $REGION \
  --platform managed \
  --allow-unauthenticated \
  --port 8000 \
  --set-env-vars DATABASE_URL=sqlite+aiosqlite:///./data/paragraphs.db
```

> **Note:** Cloud Run is stateless. For a persistent SQLite file in production, mount a Cloud Filestore NFS volume or — preferably — migrate to Cloud SQL (PostgreSQL). The application code requires no changes for the PostgreSQL migration beyond updating `DATABASE_URL`.

### 3. Verify deployment

```bash
gcloud run services describe portcast-api --region $REGION --format 'value(status.url)'
# Visit <url>/docs to confirm the API is live
```

---

## AI Assistance Disclosure

This project was built with AI assistance (Claude) for:
- Architecture discussion and decision rationale
- Scaffolding and boilerplate generation

The following were author's own decisions and design:
- Technology choices and trade-off reasoning
- Layer structure and naming conventions
- Test case design
- All implementation logic within each module
