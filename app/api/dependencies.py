from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.repositories.paragraph import ParagraphRepository
from app.services.paragraph import ParagraphService
from app.services.dictionary import DictionaryService
from app.third_party.metaphorpsum import MetaphorpsumClient
from app.third_party.dictionaryapi import DictionaryApiClient


def get_paragraph_service(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> ParagraphService:
    """
    Assemble ParagraphService with its repository and third-party client.
    The shared AsyncClient is pulled from app.state (set in lifespan).
    """
    client = MetaphorpsumClient(
        client=request.app.state.http_client,
        base_url=settings.metaphorpsum_base_url,
    )
    return ParagraphService(repo=ParagraphRepository(db), client=client)


def get_dictionary_service(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> DictionaryService:
    """
    Assemble DictionaryService with its repository and third-party client.
    The shared AsyncClient is pulled from app.state (set in lifespan).
    """
    client = DictionaryApiClient(
        client=request.app.state.http_client,
        base_url=settings.dictionary_base_url,
    )
    return DictionaryService(repo=ParagraphRepository(db), client=client)
