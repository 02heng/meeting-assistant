from __future__ import annotations

from collections.abc import Iterator

import pytest

from meeting_assistant.llm.deepseek import DeepSeekClient, QuestionVerdict, Solution
from meeting_assistant.models import SearchHit


class FakeCompleter:
    def __init__(self, response: str = "", chunks: list[str] | None = None) -> None:
        self.response = response
        self.chunks = chunks or []
        self.messages: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]], *, temperature: float = 0.3) -> str:
        self.messages.append(messages)
        return self.response

    def stream(self, messages: list[dict[str, str]], *, temperature: float = 0.3) -> Iterator[str]:
        self.messages.append(messages)
        yield from self.chunks


def test_translate_returns_model_text() -> None:
    client = DeepSeekClient(FakeCompleter("你好，世界"))
    assert client.translate("Hello, world") == "你好，世界"


def test_translate_prompt_asks_for_chinese() -> None:
    completer = FakeCompleter("译文")
    client = DeepSeekClient(completer)
    client.translate("How are you?", target_language="zh")
    user_content = completer.messages[0][-1]["content"]
    assert "How are you?" in user_content
    assert "中文" in completer.messages[0][0]["content"]


def test_translate_stream_joins_chunks() -> None:
    completer = FakeCompleter(chunks=["你", "好"])
    client = DeepSeekClient(completer)
    assert "".join(client.translate_stream("Hi")) == "你好"


def test_classify_question_parses_json() -> None:
    completer = FakeCompleter('{"is_question": true, "search_query": "REST vs GraphQL"}')
    client = DeepSeekClient(completer)
    verdict = client.classify_question("What is the difference between REST and GraphQL?")
    assert verdict == QuestionVerdict(is_question=True, search_query="REST vs GraphQL")


def test_classify_question_handles_markdown_fence() -> None:
    completer = FakeCompleter(
        '```json\n{"is_question": false, "search_query": ""}\n```'
    )
    client = DeepSeekClient(completer)
    verdict = client.classify_question("Let's continue after lunch.")
    assert verdict.is_question is False
    assert verdict.search_query == ""


def test_classify_question_falls_back_when_json_invalid() -> None:
    completer = FakeCompleter("not-json")
    client = DeepSeekClient(completer)
    verdict = client.classify_question("Can you help me?")
    assert isinstance(verdict, QuestionVerdict)
    assert verdict.is_question is True


def test_compose_solution_parses_structured_answer() -> None:
    completer = FakeCompleter(
        '{"conclusion": "用 JWT", "steps": ["签发 token", "校验签名"], '
        '"sources": ["https://example.com/jwt"]}'
    )
    client = DeepSeekClient(completer)
    hits = [SearchHit(title="JWT", url="https://example.com/jwt", content="JSON Web Token")]
    solution = client.compose_solution("How do we auth APIs?", hits)
    assert solution == Solution(
        conclusion="用 JWT",
        steps=["签发 token", "校验签名"],
        sources=["https://example.com/jwt"],
    )


def test_compose_solution_includes_search_hits_in_prompt() -> None:
    completer = FakeCompleter(
        '{"conclusion": "ok", "steps": [], "sources": []}'
    )
    client = DeepSeekClient(completer)
    hits = [SearchHit(title="Docs", url="https://docs.example", content="Use HTTPS")]
    client.compose_solution("How to secure HTTP?", hits)
    prompt = completer.messages[0][-1]["content"]
    assert "How to secure HTTP?" in prompt
    assert "https://docs.example" in prompt
    assert "Use HTTPS" in prompt


def test_compose_solution_rejects_empty_question() -> None:
    client = DeepSeekClient(FakeCompleter("{}"))
    with pytest.raises(ValueError):
        client.compose_solution("  ", [])
