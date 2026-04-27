from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from fastapi import Depends
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.api.dependencies import get_dictionary_service, get_paragraph_service
from app.core.database import Base, get_db
from app.main import app
from app.repositories.paragraph import ParagraphRepository
from app.services.dictionary import DictionaryService
from app.services.paragraph import ParagraphService
from app.third_party.dictionaryapi import DictionaryApiClient
from app.third_party.metaphorpsum import MetaphorpsumClient

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def db_engine():
    """Fresh in-memory SQLite engine per test — full isolation."""
    engine = create_async_engine(TEST_DB_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine):
    """Async session bound to the in-memory test engine."""
    factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session


@pytest.fixture
def mock_metaphorpsum():
    """Mock MetaphorpsumClient with a default paragraph response."""
    mock = AsyncMock(spec=MetaphorpsumClient)
    mock.get_paragraph.return_value = (
        "The quick brown fox jumps over the lazy dog. " * 10
    )
    return mock


@pytest.fixture
def mock_dictionaryapi():
    """Mock DictionaryApiClient with a default definition response."""
    mock = AsyncMock(spec=DictionaryApiClient)
    mock.get_definition.return_value = "A sample definition."
    return mock


@pytest_asyncio.fixture
async def http_client(db_engine, mock_metaphorpsum, mock_dictionaryapi):
    """
    Full-stack AsyncClient wired to:
    - in-memory SQLite (overrides get_db)
    - mocked third-party clients (overrides service factories)
    - patched init_db so lifespan doesn't touch the real DB file
    """
    factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with factory() as session:
            yield session

    def override_get_paragraph_service(
        db: AsyncSession = Depends(override_get_db),
    ) -> ParagraphService:
        return ParagraphService(repo=ParagraphRepository(db), client=mock_metaphorpsum)

    def override_get_dictionary_service(
        db: AsyncSession = Depends(override_get_db),
    ) -> DictionaryService:
        return DictionaryService(repo=ParagraphRepository(db), client=mock_dictionaryapi)

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_paragraph_service] = override_get_paragraph_service
    app.dependency_overrides[get_dictionary_service] = override_get_dictionary_service

    with patch("app.main.init_db", new_callable=AsyncMock):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            yield client

    app.dependency_overrides.clear()
