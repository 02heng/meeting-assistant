from __future__ import annotations

from meeting_assistant.models import Solution, TranscriptItem


class OverlayState:
    def __init__(self) -> None:
        self.items: list[TranscriptItem] = []
        self.latest: TranscriptItem | None = None
        self.current_solution: Solution | None = None
        self.status: str = "就绪"
        self.listening: bool = False

    def add_item(self, item: TranscriptItem) -> None:
        self.items.append(item)
        self.latest = item
        if item.solution is not None:
            self.current_solution = item.solution
        self.status = "已翻译"

    def set_solution(self, item: TranscriptItem, solution: Solution) -> None:
        item.solution = solution
        self.current_solution = solution
        self.status = "已生成方案"

    def mark_searching(self, query: str) -> None:
        self.status = f"正在搜索：{query}"

    def mark_listening(self, listening: bool) -> None:
        self.listening = listening
        self.status = "正在听对方说话" if listening else "已停止"

    def clear(self) -> None:
        self.items.clear()
        self.latest = None
        self.current_solution = None
        self.status = "已清空"
