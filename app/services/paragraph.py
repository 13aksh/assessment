from typing import Literal

from app.models import Paragraph
from app.repositories.paragraph import ParagraphRepository
from app.third_party.metaphorpsum import MetaphorpsumClient


class ParagraphService:
    def __init__(
        self,
        repo: ParagraphRepository,
        client: MetaphorpsumClient,
    ) -> None:
        self._repo = repo
        self._client = client

    async def fetch_and_store(self) -> Paragraph:
        """
        Fetch one paragraph from metaphorpsum (50 sentences),
        persist it, and return the stored model.
        """
        content = await self._client.get_paragraph(sentences=50)
        return await self._repo.save(content)

    async def search(
        self,
        words: list[str],
        op: Literal["and", "or"],
    ) -> list[Paragraph]:
        """Delegate search to the repository."""
        return await self._repo.search(words, op)
