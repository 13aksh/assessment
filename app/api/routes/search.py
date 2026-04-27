from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.schemas.paragraph import ParagraphOut, SearchResponse
from app.services.paragraph import ParagraphService
from app.api.dependencies import get_paragraph_service

router = APIRouter()


@router.get("/search", response_model=SearchResponse)
async def search_paragraphs(
    words: str = Query(..., description="Comma-separated words, e.g. one,two,three"),
    op: Literal["and", "or"] = Query(..., description="Boolean operator: 'and' or 'or'"),
    service: ParagraphService = Depends(get_paragraph_service),
) -> SearchResponse:
    """
    Search stored paragraphs by keyword.
    Returns 200 with an empty list when no paragraphs match — not a 404.
    """
    word_list = [w.strip() for w in words.split(",") if w.strip()]
    results = await service.search(word_list, op)
    return SearchResponse(
        results=[ParagraphOut.model_validate(p) for p in results],
        count=len(results),
    )
