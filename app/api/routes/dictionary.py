from fastapi import APIRouter, Depends

from app.schemas.dictionary import DictionaryResponse
from app.services.dictionary import DictionaryService
from app.api.dependencies import get_dictionary_service

router = APIRouter()


@router.get("/dictionary", response_model=DictionaryResponse)
async def get_dictionary(
    service: DictionaryService = Depends(get_dictionary_service),
) -> DictionaryResponse:
    """
    Return the top 10 most frequent words across all stored paragraphs,
    enriched with definitions from dictionaryapi.dev.
    """
    words = await service.get_top_definitions()
    return DictionaryResponse(words=words)
