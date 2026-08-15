from __future__ import annotations

import json
import re
from collections.abc import Iterator, Sequence
from typing import Protocol

from meeting_assistant.models import QuestionVerdict, SearchHit, Solution

_JSON_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)
_QUESTION_HINTS = (
    "?",
    "？",
    "what ",
    "why ",
    "how ",
    "when ",
    "where ",
    "who ",
    "can you",
    "could you",
    "would you",
    "什么",
    "为什么",
    "怎么",
    "如何",
)


class ChatCompleter(Protocol):
    def complete(self, messages: list[dict[str, str]], *, temperature: float = 0.3) -> str: ...

    def stream(self, messages: list[dict[str, str]], *, temperature: float = 0.3) -> Iterator[str]: ...


def _extract_json(text: str) -> dict[str, object] | None:
    stripped = text.strip()
    fenced = _JSON_FENCE.search(stripped)
    candidate = fenced.group(1) if fenced else stripped
    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError:
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        try:
            parsed = json.loads(candidate[start : end + 1])
        except json.JSONDecodeError:
            return None
    return parsed if isinstance(parsed, dict) else None


def _looks_like_question(text: str) -> bool:
    lowered = text.strip().lower()
    return any(hint in lowered for hint in _QUESTION_HINTS)


class DeepSeekClient:
    def __init__(self, completer: ChatCompleter) -> None:
        self._completer = completer

    def translate(self, text: str, target_language: str = "zh") -> str:
        messages = self._translate_messages(text, target_language)
        return self._completer.complete(messages, temperature=0.3).strip()

    def translate_stream(self, text: str, target_language: str = "zh") -> Iterator[str]:
        messages = self._translate_messages(text, target_language)
        yield from self._completer.stream(messages, temperature=0.3)

    def classify_question(self, text: str) -> QuestionVerdict:
        messages = [
            {
                "role": "system",
                "content": (
                    "判断用户听到的会议发言是否是需要检索资料才能回答的问题。"
                    "只输出 JSON：{\"is_question\": true/false, \"search_query\": \"英文或中文检索词\"}。"
                    "闲聊、陈述、确认语一律 is_question=false。"
                ),
            },
            {"role": "user", "content": text},
        ]
        raw = self._completer.complete(messages, temperature=0.0)
        parsed = _extract_json(raw)
        if parsed is None:
            return QuestionVerdict(
                is_question=_looks_like_question(text),
                search_query=text.strip() if _looks_like_question(text) else "",
            )
        is_question = bool(parsed.get("is_question"))
        query = str(parsed.get("search_query") or "").strip()
        if is_question and not query:
            query = text.strip()
        return QuestionVerdict(is_question=is_question, search_query=query)

    def compose_solution(self, question: str, hits: Sequence[SearchHit]) -> Solution:
        cleaned = question.strip()
        if not cleaned:
            raise ValueError("问题不能为空")
        lines = [f"问题：{cleaned}", "", "检索结果："]
        for index, hit in enumerate(hits, start=1):
            lines.append(f"{index}. {hit.title} | {hit.url}")
            lines.append(hit.content)
        messages = [
            {
                "role": "system",
                "content": (
                    "根据检索结果用中文给出可执行方案。"
                    "只输出 JSON：{\"conclusion\": \"一句话结论\", "
                    "\"steps\": [\"步骤1\"], \"sources\": [\"url\"]}。"
                ),
            },
            {"role": "user", "content": "\n".join(lines)},
        ]
        raw = self._completer.complete(messages, temperature=0.2)
        parsed = _extract_json(raw) or {}
        steps = parsed.get("steps") if isinstance(parsed.get("steps"), list) else []
        sources = parsed.get("sources") if isinstance(parsed.get("sources"), list) else []
        return Solution(
            conclusion=str(parsed.get("conclusion") or "").strip() or "暂无可靠结论",
            steps=[str(item).strip() for item in steps if str(item).strip()],
            sources=[str(item).strip() for item in sources if str(item).strip()],
        )

    def _translate_messages(self, text: str, target_language: str) -> list[dict[str, str]]:
        language_label = "中文" if target_language.startswith("zh") else target_language
        return [
            {
                "role": "system",
                "content": (
                    f"你是会议同传译员。把发言翻译成{language_label}。"
                    "只输出译文，不要解释，不要加引号。"
                ),
            },
            {"role": "user", "content": text},
        ]


# Re-export for callers that import from this module.
__all__ = ["ChatCompleter", "DeepSeekClient", "QuestionVerdict", "Solution"]
