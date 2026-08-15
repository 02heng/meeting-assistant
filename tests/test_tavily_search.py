from __future__ import annotations

import pytest

from meeting_assistant.models import SearchHit
from meeting_assistant.search.tavily_search import TavilySearch


class FakeTavilyBackend:
    def __init__(self, payload: dict[str, object] | None = None) -> None:
        self.payload = payload or {"results": []}
        self.queries: list[tuple[str, int]] = []

    def search(self, query: str, max_results: int = 5) -> dict[str, object]:
        self.queries.append((query, max_results))
        return self.payload


def test_search_maps_results_to_hits() -> None:
    backend = FakeTavilyBackend(
        {
            "results": [
                {
                    "title": "JWT Intro",
                    "url": "https://example.com/jwt",
                    "content": "JSON Web Token overview",
                },
                {
                    "title": "OAuth",
                    "url": "https://example.com/oauth",
                    "content": "OAuth 2.0 guide",
                },
            ]
        }
    )
    client = TavilySearch(backend)
    hits = client.search("jwt auth", max_results=5)
    assert hits == [
        SearchHit("JWT Intro", "https://example.com/jwt", "JSON Web Token overview"),
        SearchHit("OAuth", "https://example.com/oauth", "OAuth 2.0 guide"),
    ]
    assert backend.queries == [("jwt auth", 5)]


def test_search_skips_incomplete_items() -> None:
    backend = FakeTavilyBackend(
        {
            "results": [
                {"title": "", "url": "https://example.com", "content": "x"},
                {"title": "Ok", "url": "https://ok.example", "content": "body"},
            ]
        }
    )
    hits = TavilySearch(backend).search("q")
    assert hits == [SearchHit("Ok", "https://ok.example", "body")]


def test_search_rejects_empty_query() -> None:
    with pytest.raises(ValueError):
        TavilySearch(FakeTavilyBackend()).search("   ")


def test_search_limits_to_max_results() -> None:
    backend = FakeTavilyBackend(
        {
            "results": [
                {"title": f"T{i}", "url": f"https://e/{i}", "content": "c"}
                for i in range(8)
            ]
        }
    )
    hits = TavilySearch(backend).search("q", max_results=3)
    assert len(hits) == 3
    assert backend.queries == [("q", 3)]
