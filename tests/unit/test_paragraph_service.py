"""
Unit tests for ParagraphService.
All external dependencies (repo, client) are mocked — no DB or HTTP involved.
"""
from unittest.mock import AsyncMock

import pytest

from app.core.exceptions import ParagraphFetchError
from app.models import Paragraph
from app.repositories.paragraph import ParagraphRepository
from app.services.paragraph import ParagraphService
from app.third_party.metaphorpsum import MetaphorpsumClient


@pytest.fixture
def mock_repo():
    return AsyncMock(spec=ParagraphRepository)


@pytest.fixture
def mock_client():
    return AsyncMock(spec=MetaphorpsumClient)


@pytest.fixture
def service(mock_repo, mock_client):
    return ParagraphService(repo=mock_repo, client=mock_client)


async def test_fetch_and_store_calls_client_with_50_sentences(service, mock_client, mock_repo):
    mock_client.get_paragraph.return_value = "Some text."
    mock_repo.save.return_value = Paragraph(id=1, content="Some text.")

    await service.fetch_and_store()

    mock_client.get_paragraph.assert_called_once_with(sentences=50)


async def test_fetch_and_store_persists_content_returned_by_client(service, mock_client, mock_repo):
    mock_client.get_paragraph.return_value = "Fetched content."
    mock_repo.save.return_value = Paragraph(id=1, content="Fetched content.")

    result = await service.fetch_and_store()

    mock_repo.save.assert_called_once_with("Fetched content.")
    assert result.content == "Fetched content."


async def test_fetch_and_store_propagates_paragraph_fetch_error(service, mock_client):
    mock_client.get_paragraph.side_effect = ParagraphFetchError("upstream down")

    with pytest.raises(ParagraphFetchError):
        await service.fetch_and_store()


async def test_search_delegates_to_repository_with_correct_args(service, mock_repo):
    mock_repo.search.return_value = []

    await service.search(words=["fox", "dog"], op="and")

    mock_repo.search.assert_called_once_with(["fox", "dog"], "and")


async def test_search_returns_repository_results(service, mock_repo):
    expected = [Paragraph(id=1, content="The fox."), Paragraph(id=2, content="The dog.")]
    mock_repo.search.return_value = expected

    result = await service.search(words=["fox"], op="or")

    assert result == expected
