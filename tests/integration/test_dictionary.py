"""
Integration tests for GET /dictionary.
Uses full FastAPI stack with in-memory SQLite and mocked DictionaryApiClient.
"""
import pytest


async def test_dictionary_returns_404_when_no_paragraphs_stored(http_client):
    response = await http_client.get("/dictionary")
    assert response.status_code == 404


async def test_dictionary_returns_top_10_words(http_client, mock_metaphorpsum, mock_dictionaryapi):
    mock_metaphorpsum.get_paragraph.return_value = (
        "cat cat cat dog dog bird fish fish fish fish whale shark tiger lion bear "
        "wolf wolf wolf wolf wolf eagle eagle eagle eagle eagle eagle"
    )
    mock_dictionaryapi.get_definition.return_value = "A definition."
    await http_client.post("/fetch")

    response = await http_client.get("/dictionary")
    assert response.status_code == 200
    words = response.json()["words"]
    assert len(words) <= 10


async def test_dictionary_words_ordered_by_frequency(http_client, mock_metaphorpsum, mock_dictionaryapi):
    mock_metaphorpsum.get_paragraph.return_value = (
        "cat cat cat cat cat dog dog dog bird bird fish"
    )
    mock_dictionaryapi.get_definition.return_value = "A definition."
    await http_client.post("/fetch")

    response = await http_client.get("/dictionary")
    words = response.json()["words"]
    frequencies = [w["frequency"] for w in words]
    assert frequencies == sorted(frequencies, reverse=True)


async def test_dictionary_definition_is_none_when_word_not_found(
    http_client, mock_metaphorpsum, mock_dictionaryapi
):
    mock_metaphorpsum.get_paragraph.return_value = "cat cat cat dog dog bird fish whale shark tiger"
    mock_dictionaryapi.get_definition.return_value = None
    await http_client.post("/fetch")

    response = await http_client.get("/dictionary")
    words = response.json()["words"]
    assert all(w["definition"] is None for w in words)


async def test_dictionary_returns_502_when_dictionaryapi_unavailable(
    http_client, mock_metaphorpsum, mock_dictionaryapi
):
    from app.core.exceptions import DefinitionFetchError
    mock_metaphorpsum.get_paragraph.return_value = "cat cat cat dog dog bird fish whale shark tiger"
    mock_dictionaryapi.get_definition.side_effect = DefinitionFetchError("upstream down")
    await http_client.post("/fetch")

    response = await http_client.get("/dictionary")
    assert response.status_code == 502
