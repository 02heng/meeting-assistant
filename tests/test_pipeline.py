from __future__ import annotations

from meeting_assistant.llm.deepseek import DeepSeekClient
from meeting_assistant.models import SearchHit
from meeting_assistant.pipeline import AssistantPipeline
from meeting_assistant.search.tavily_search import TavilySearch


class ScriptedCompleter:
    def __init__(self, answers: list[str]) -> None:
        self.answers = list(answers)

    def complete(self, messages: list[dict[str, str]], *, temperature: float = 0.3) -> str:
        if not self.answers:
            raise AssertionError("unexpected complete() call")
        return self.answers.pop(0)

    def stream(self, messages: list[dict[str, str]], *, temperature: float = 0.3):
        yield self.complete(messages, temperature=temperature)


class ScriptedSearch:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def search(self, query: str, max_results: int = 5) -> dict[str, object]:
        self.queries.append(query)
        return {
            "results": [
                {
                    "title": "REST vs GraphQL",
                    "url": "https://example.com/compare",
                    "content": "Use REST for simple CRUD, GraphQL for flexible queries.",
                }
            ]
        }


def test_pipeline_translates_statement_without_search() -> None:
    events: list[str] = []
    llm = DeepSeekClient(
        ScriptedCompleter(
            [
                "我们午饭后再继续。",
                '{"is_question": false, "search_query": ""}',
            ]
        )
    )
    search = TavilySearch(ScriptedSearch())
    pipeline = AssistantPipeline(llm, search, on_event=lambda event: events.append(event.kind))
    item = pipeline.handle_transcript("Let's continue after lunch.")
    assert item.translation == "我们午饭后再继续。"
    assert item.is_question is False
    assert item.solution is None
    assert "searching" not in events


def test_pipeline_searches_when_question_detected() -> None:
    backend = ScriptedSearch()
    llm = DeepSeekClient(
        ScriptedCompleter(
            [
                "REST 和 GraphQL 有什么区别？",
                '{"is_question": true, "search_query": "REST vs GraphQL"}',
                '{"conclusion": "按场景选择", "steps": ["简单 CRUD 用 REST"], '
                '"sources": ["https://example.com/compare"]}',
            ]
        )
    )
    events: list[str] = []
    pipeline = AssistantPipeline(
        llm,
        TavilySearch(backend),
        on_event=lambda event: events.append(event.kind),
    )
    item = pipeline.handle_transcript("What is the difference between REST and GraphQL?")
    assert item.is_question is True
    assert item.solution is not None
    assert item.solution.conclusion == "按场景选择"
    assert backend.queries == ["REST vs GraphQL"]
    assert events == ["translated", "searching", "solved"]


def test_pipeline_force_search_on_statement() -> None:
    backend = ScriptedSearch()
    llm = DeepSeekClient(
        ScriptedCompleter(
            [
                "我们用微服务。",
                '{"is_question": false, "search_query": ""}',
                '{"conclusion": "可以", "steps": ["拆分服务"], "sources": []}',
            ]
        )
    )
    pipeline = AssistantPipeline(llm, TavilySearch(backend))
    item = pipeline.handle_transcript("We use microservices.", force_search=True)
    assert item.solution is not None
    assert backend.queries == ["We use microservices."]
