import httpx

from app.core.exceptions import DefinitionFetchError


class DictionaryApiClient:
    """HTTP client for dictionaryapi.dev word definitions."""

    def __init__(self, client: httpx.AsyncClient, base_url: str) -> None:
        self._client = client
        self._base_url = base_url

    async def get_definition(self, word: str) -> str | None:
        """
        Fetch the first definition for `word`.
        Returns None when the word is not found (404) — not treated as an error.
        Raises DefinitionFetchError on 5xx or timeout.
        """
        try:
            response = await self._client.get(f"{self._base_url}/{word}")
            if response.status_code == 404:
                return None
            response.raise_for_status()
            data = response.json()
            return data[0]["meanings"][0]["definitions"][0]["definition"]
        except httpx.TimeoutException as exc:
            raise DefinitionFetchError(
                f"Timed out fetching definition for '{word}': {exc}"
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise DefinitionFetchError(
                f"HTTP {exc.response.status_code} fetching definition for '{word}'"
            ) from exc
        except (KeyError, IndexError):
            # Malformed response — treat as not found
            return None
