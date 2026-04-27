from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.core.config import settings
from app.core.database import init_db
from app.core.exceptions import (
    DefinitionFetchError,
    NoParagraphsError,
    ParagraphFetchError,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: create the shared AsyncClient and initialise the database.
    Shutdown: close the AsyncClient cleanly.
    """
    app.state.http_client = httpx.AsyncClient(timeout=settings.http_timeout)
    await init_db()
    yield
    await app.state.http_client.aclose()


app = FastAPI(title="Portcast API", lifespan=lifespan)

app.include_router(router)


# ── Exception handlers ────────────────────────────────────────────────────────

@app.exception_handler(ParagraphFetchError)
async def paragraph_fetch_error_handler(request: Request, exc: ParagraphFetchError):
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.exception_handler(DefinitionFetchError)
async def definition_fetch_error_handler(request: Request, exc: DefinitionFetchError):
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.exception_handler(NoParagraphsError)
async def no_paragraphs_error_handler(request: Request, exc: NoParagraphsError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})
