"""
Integration tests for GET /search.
Uses full FastAPI stack with in-memory SQLite pre-seeded with known paragraphs.
"""
import pytest


@pytest.fixture
async def seeded_client(http_client, mock_metaphorpsum):
    """Client with two known paragraphs already stored."""
    mock_metaphorpsum.get_paragraph.return_value = "The quick brown fox jumps high."
    await http_client.post("/fetch")

    mock_metaphorpsum.get_paragraph.return_value = "The lazy dog sleeps all day."
    await http_client.post("/fetch")

    return http_client


async def test_or_returns_paragraphs_containing_any_word(seeded_client):
    response = await seeded_client.get("/search?words=fox,dog&op=or")
    assert response.status_code == 200
    assert response.json()["count"] == 2


async def test_and_returns_only_paragraphs_containing_all_words(seeded_client):
    response = await seeded_client.get("/search?words=fox,dog&op=and")
    assert response.status_code == 200
    assert response.json()["count"] == 0


async def test_and_returns_match_when_paragraph_contains_all_words(http_client, mock_metaphorpsum):
    mock_metaphorpsum.get_paragraph.return_value = "The fox and the dog played."
    await http_client.post("/fetch")

    response = await http_client.get("/search?words=fox,dog&op=and")
    assert response.json()["count"] == 1


async def test_search_returns_200_with_empty_list_on_no_match(seeded_client):
    response = await seeded_client.get("/search?words=elephant&op=or")
    assert response.status_code == 200
    assert response.json()["count"] == 0
    assert response.json()["results"] == []


async def test_search_returns_422_for_invalid_op(http_client):
    response = await http_client.get("/search?words=fox&op=xor")
    assert response.status_code == 422


async def test_search_returns_422_when_words_missing(http_client):
    response = await http_client.get("/search?op=and")
    assert response.status_code == 422
