from __future__ import annotations

from typing import Protocol

from meeting_assistant.models import SearchHit


class SearchBackend(Protocol):
    def search(self, query: str, max_results: int = 5) -> dict[str, object]: ...


class TavilySearch:
    def __init__(self, backend: SearchBackend) -> None:
        self._backend = backend

    def search(self, query: str, max_results: int = 5) -> list[SearchHit]:
        cleaned = query.strip()
        if not cleaned:
            raise ValueError("检索词不能为空")
        payload = self._backend.search(cleaned, max_results=max_results)
        raw_results = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(raw_results, list):
            return []
        hits: list[SearchHit] = []
        for item in raw_results:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            url = str(item.get("url") or "").strip()
            content = str(item.get("content") or "").strip()
            if not title or not url:
                continue
            hits.append(SearchHit(title=title, url=url, content=content))
            if len(hits) >= max_results:
                break
        return hits


class TavilyApiBackend:
    def __init__(self, api_key: str) -> None:
        if not api_key.strip():
            raise ValueError("缺少 Tavily API Key")
        self._api_key = api_key.strip()

    def search(self, query: str, max_results: int = 5) -> dict[str, object]:
        from tavily import TavilyClient

        client = TavilyClient(api_key=self._api_key)
        return client.search(query=query, max_results=max_results, search_depth="basic")
