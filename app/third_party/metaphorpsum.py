import httpx

from app.core.exceptions import ParagraphFetchError


class MetaphorpsumClient:
    """HTTP client for metaphorpsum.com paragraph generation."""

    def __init__(self, client: httpx.AsyncClient, base_url: str) -> None:
        self._client = client
        self._base_url = base_url

    async def get_paragraph(self, sentences: int = 50) -> str:
        """
        Fetch one paragraph with `sentences` sentences.
        Raises ParagraphFetchError on any HTTP or timeout failure.
        """
        try:
            response = await self._client.get(
                f"{self._base_url}/paragraphs/1/{sentences}"
            )
            response.raise_for_status()
            return response.text.strip()
        except httpx.TimeoutException as exc:
            raise ParagraphFetchError(f"Timed out fetching paragraph: {exc}") from exc
        except httpx.HTTPStatusError as exc:
            raise ParagraphFetchError(
                f"HTTP {exc.response.status_code} fetching paragraph"
            ) from exc
        except httpx.RequestError as exc:
            raise ParagraphFetchError(f"Request error fetching paragraph: {exc}") from exc
