import asyncio
import re
from collections import Counter

from app.core.exceptions import NoParagraphsError
from app.models import Paragraph
from app.repositories.paragraph import ParagraphRepository
from app.schemas.dictionary import WordDefinition
from app.third_party.dictionaryapi import DictionaryApiClient

# Common English stopwords excluded from word frequency analysis.
# At production scale this would be replaced with nltk.corpus.stopwords.
STOPWORDS: frozenset[str] = frozenset({
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "was", "are", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "shall", "can", "not", "no", "it",
    "its", "this", "that", "these", "those", "i", "you", "he", "she", "we",
    "they", "what", "which", "who", "as", "if", "then", "than", "so", "up",
})


class DictionaryService:
    def __init__(
        self,
        repo: ParagraphRepository,
        client: DictionaryApiClient,
    ) -> None:
        self._repo = repo
        self._client = client

    async def get_top_definitions(self) -> list[WordDefinition]:
        """
        Compute the top 10 most frequent words across all stored paragraphs,
        fetch their definitions concurrently, and return enriched results.
        """
        paragraphs = await self._repo.get_all()
        if not paragraphs:
            raise NoParagraphsError("No paragraphs stored yet. Call /fetch first.")

        top_words = self._compute_frequencies(paragraphs)

        # Fetch all definitions concurrently via the lifespan AsyncClient.
        definitions = await asyncio.gather(
            *[self._client.get_definition(word) for word, _ in top_words]
        )

        return [
            WordDefinition(word=word, frequency=freq, definition=defn)
            for (word, freq), defn in zip(top_words, definitions)
        ]

    def _compute_frequencies(
        self,
        paragraphs: list[Paragraph],
    ) -> list[tuple[str, int]]:
        """
        Return (word, count) pairs for the top 10 words after
        lowercasing, stripping punctuation, and filtering stopwords.
        """
        all_text = " ".join(p.content for p in paragraphs)
        words = re.findall(r"[a-zA-Z]+", all_text.lower())
        filtered = [w for w in words if w not in STOPWORDS and len(w) > 1]
        return Counter(filtered).most_common(10)
