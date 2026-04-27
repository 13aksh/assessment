"""
Unit tests for DictionaryService.
All external dependencies (repo, client) are mocked — no DB or HTTP involved.
"""
from unittest.mock import AsyncMock

import pytest

from app.core.exceptions import NoParagraphsError
from app.models import Paragraph
from app.repositories.paragraph import ParagraphRepository
from app.services.dictionary import STOPWORDS, DictionaryService
from app.third_party.dictionaryapi import DictionaryApiClient


@pytest.fixture
def mock_repo():
    return AsyncMock(spec=ParagraphRepository)


@pytest.fixture
def mock_client():
    return AsyncMock(spec=DictionaryApiClient)


@pytest.fixture
def service(mock_repo, mock_client):
    return DictionaryService(repo=mock_repo, client=mock_client)


# ── _compute_frequencies ──────────────────────────────────────────────────────

def test_compute_frequencies_filters_stopwords(service):
    paragraphs = [Paragraph(content="the cat sat on the mat the cat")]
    result = service._compute_frequencies(paragraphs)
    words = [w for w, _ in result]
    assert "the" not in words
    assert "on" not in words


def test_compute_frequencies_returns_correct_order(service):
    paragraphs = [Paragraph(content="cat cat cat dog dog bird")]
    result = service._compute_frequencies(paragraphs)
    assert result[0] == ("cat", 3)
    assert result[1] == ("dog", 2)
    assert result[2] == ("bird", 1)


def test_compute_frequencies_returns_at_most_10(service):
    # 15 unique non-stopword words
    content = " ".join(f"word{i}" * 2 for i in range(15))
    paragraphs = [Paragraph(content=content)]
    result = service._compute_frequencies(paragraphs)
    assert len(result) <= 10


def test_compute_frequencies_strips_punctuation(service):
    paragraphs = [Paragraph(content="hello, world! hello.")]
    result = service._compute_frequencies(paragraphs)
    words = [w for w, _ in result]
    assert "hello" in words
    assert "hello," not in words


# ── get_top_definitions ───────────────────────────────────────────────────────

async def test_get_top_definitions_raises_when_no_paragraphs(service, mock_repo):
    mock_repo.get_all.return_value = []

    with pytest.raises(NoParagraphsError):
        await service.get_top_definitions()


async def test_get_top_definitions_returns_none_definition_when_word_not_found(
    service, mock_repo, mock_client
):
    mock_repo.get_all.return_value = [
        Paragraph(content="cat cat cat dog dog bird fish fish fish fish")
    ]
    mock_client.get_definition.return_value = None

    result = await service.get_top_definitions()

    assert all(w.definition is None for w in result)


async def test_get_top_definitions_fetches_definitions_concurrently(
    service, mock_repo, mock_client
):
    mock_repo.get_all.return_value = [
        Paragraph(content="cat cat dog dog bird fish whale shark tiger lion")
    ]
    mock_client.get_definition.return_value = "A definition."

    result = await service.get_top_definitions()

    # One call per unique top word
    assert mock_client.get_definition.call_count == len(result)


async def test_get_top_definitions_enriches_words_with_definitions(
    service, mock_repo, mock_client
):
    mock_repo.get_all.return_value = [
        Paragraph(content="cat cat cat dog dog bird")
    ]
    mock_client.get_definition.side_effect = lambda word: f"Definition of {word}."

    result = await service.get_top_definitions()

    assert result[0].word == "cat"
    assert result[0].definition == "Definition of cat."
    assert result[0].frequency == 3
