from __future__ import annotations

from meeting_assistant.models import Solution, TranscriptItem
from meeting_assistant.ui.state import OverlayState


def test_add_item_keeps_latest_and_history() -> None:
    state = OverlayState()
    first = TranscriptItem(original="Hi", translation="你好")
    second = TranscriptItem(original="Bye", translation="再见")
    state.add_item(first)
    state.add_item(second)
    assert [item.original for item in state.items] == ["Hi", "Bye"]
    assert state.latest is second


def test_set_solution_updates_current_answer() -> None:
    state = OverlayState()
    item = TranscriptItem(original="Q", translation="问")
    state.add_item(item)
    solution = Solution(conclusion="答", steps=["一步"], sources=["https://a"])
    state.set_solution(item, solution)
    assert state.current_solution == solution
    assert item.solution == solution
    assert state.status == "已生成方案"


def test_clear_resets_all() -> None:
    state = OverlayState()
    state.add_item(TranscriptItem(original="A", translation="甲"))
    state.status = "工作中"
    state.clear()
    assert state.items == []
    assert state.latest is None
    assert state.current_solution is None
    assert state.status == "已清空"
