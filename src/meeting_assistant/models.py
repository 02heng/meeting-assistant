from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SearchHit:
    title: str
    url: str
    content: str


@dataclass(frozen=True)
class QuestionVerdict:
    is_question: bool
    search_query: str = ""


@dataclass(frozen=True)
class Solution:
    conclusion: str
    steps: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)


@dataclass
class TranscriptItem:
    original: str
    translation: str
    is_question: bool = False
    solution: Solution | None = None
