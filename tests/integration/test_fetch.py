"""
Integration tests for POST /fetch.
Uses full FastAPI stack with in-memory SQLite and mocked MetaphorpsumClient.
"""
import pytest


async def test_fetch_returns_201(http_client):
    response = await http_client.post("/fetch")
    assert response.status_code == 201


async def test_fetch_returns_paragraph_shape(http_client):
    response = await http_client.post("/fetch")
    body = response.json()
    assert "id" in body
    assert "content" in body
    assert "created_at" in body


async def test_fetch_persists_paragraph(http_client):
    await http_client.post("/fetch")
    search = await http_client.get("/search?words=fox&op=or")
    assert search.status_code == 200
    assert search.json()["count"] >= 1


async def test_fetch_returns_502_when_upstream_unavailable(http_client, mock_metaphorpsum):
    from app.core.exceptions import ParagraphFetchError
    mock_metaphorpsum.get_paragraph.side_effect = ParagraphFetchError("upstream down")

    response = await http_client.post("/fetch")
    assert response.status_code == 502
