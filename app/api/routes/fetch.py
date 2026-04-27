from fastapi import APIRouter, Depends

from app.schemas.paragraph import ParagraphOut
from app.services.paragraph import ParagraphService
from app.api.dependencies import get_paragraph_service

router = APIRouter()


@router.post("/fetch", response_model=ParagraphOut, status_code=201)
async def fetch_paragraph(
    service: ParagraphService = Depends(get_paragraph_service),
) -> ParagraphOut:
    """
    Fetch one paragraph from metaphorpsum.com (50 sentences),
    persist it, and return it. Returns 201 because a new resource is created.
    """
    paragraph = await service.fetch_and_store()
    return ParagraphOut.model_validate(paragraph)
