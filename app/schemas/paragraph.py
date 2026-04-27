from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ParagraphOut(BaseModel):
    id: int
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SearchRequest(BaseModel):
    words: list[str]
    op: Literal["and", "or"]


class SearchResponse(BaseModel):
    results: list[ParagraphOut]
    count: int
