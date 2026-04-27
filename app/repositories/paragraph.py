import re
from typing import Literal

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Paragraph


class ParagraphRepository:
    """All database access for paragraphs. No business logic lives here."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def save(self, content: str) -> Paragraph:
        """Insert a new paragraph row and return the persisted instance."""
        paragraph = Paragraph(content=content)
        self._db.add(paragraph)
        await self._db.commit()
        await self._db.refresh(paragraph)
        return paragraph

    async def get_all(self) -> list[Paragraph]:
        """Return every stored paragraph."""
        result = await self._db.execute(select(Paragraph))
        return list(result.scalars().all())

    async def search(
        self,
        words: list[str],
        op: Literal["and", "or"],
    ) -> list[Paragraph]:
        """
        Return paragraphs matching `words` with AND/OR logic using whole-word
        matching.

        SQLite has no native REGEXP support via aiosqlite's async driver, so we
        use a two-pass strategy:
        1. Broad OR-LIKE scan in SQL to pull candidate rows (avoids full table
           scan per word; LIKE is index-friendly and fast at this scale).
        2. Precise \b word-boundary filter in Python so that searching for
           'shop' does not match 'grasshopper'.
        """
        # Pass 1: fetch any row that contains at least one word as a substring.
        # This is always an OR so we don't miss AND candidates either.
        candidates_q = select(Paragraph).where(
            or_(*[Paragraph.content.ilike(f"%{word}%") for word in words])
        )
        result = await self._db.execute(candidates_q)
        candidates = result.scalars().all()

        # Pass 2: precise whole-word check in Python.
        patterns = [re.compile(rf"\b{re.escape(w)}\b", re.IGNORECASE) for w in words]

        if op == "and":
            return [p for p in candidates if all(pat.search(p.content) for pat in patterns)]
        else:
            return [p for p in candidates if any(pat.search(p.content) for pat in patterns)]
