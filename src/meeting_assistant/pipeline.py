from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from meeting_assistant.llm.deepseek import DeepSeekClient
from meeting_assistant.models import TranscriptItem
from meeting_assistant.search.tavily_search import TavilySearch


@dataclass(frozen=True)
class PipelineEvent:
    kind: str
    item: TranscriptItem | None = None
    message: str = ""


class AssistantPipeline:
    def __init__(
        self,
        llm: DeepSeekClient,
        search: TavilySearch,
        on_event: Callable[[PipelineEvent], None] | None = None,
    ) -> None:
        self._llm = llm
        self._search = search
        self._on_event = on_event or (lambda _event: None)

    def handle_transcript(self, text: str, force_search: bool = False) -> TranscriptItem:
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("转写文本不能为空")
        translation = self._llm.translate(cleaned)
        verdict = self._llm.classify_question(cleaned)
        item = TranscriptItem(
            original=cleaned,
            translation=translation,
            is_question=verdict.is_question or force_search,
        )
        self._on_event(PipelineEvent(kind="translated", item=item))
        should_search = item.is_question or force_search
        if not should_search:
            return item
        query = verdict.search_query or cleaned
        self._on_event(PipelineEvent(kind="searching", item=item, message=query))
        hits = self._search.search(query)
        item.solution = self._llm.compose_solution(cleaned, hits)
        self._on_event(PipelineEvent(kind="solved", item=item))
        return item
