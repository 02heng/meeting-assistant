from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSlider,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from meeting_assistant.models import TranscriptItem
from meeting_assistant.ui.state import OverlayState


class OverlayWindow(QWidget):
    start_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    search_requested = pyqtSignal()
    clear_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    opacity_changed = pyqtSignal(float)

    def __init__(self, state: OverlayState) -> None:
        super().__init__()
        self._state = state
        self._drag_offset = None
        self.setWindowTitle("会议实时翻译助手")
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(920, 520)
        self._build()
        self.refresh()

    def _build(self) -> None:
        shell = QFrame(self)
        shell.setObjectName("shell")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(shell)

        layout = QVBoxLayout(shell)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        title = QLabel("会议实时翻译与问答")
        title.setObjectName("title")
        self.status_label = QLabel("就绪")
        self.status_label.setObjectName("status")

        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.status_label)
        layout.addLayout(header)

        body = QHBoxLayout()
        self.transcript_list = QListWidget()
        self.transcript_list.setObjectName("transcripts")
        self.answer_view = QTextEdit()
        self.answer_view.setReadOnly(True)
        self.answer_view.setObjectName("answer")
        left = QVBoxLayout()
        left.addWidget(QLabel("对方原话 / 译文"))
        left.addWidget(self.transcript_list)
        right = QVBoxLayout()
        right.addWidget(QLabel("问题方案"))
        right.addWidget(self.answer_view)
        body.addLayout(left, 3)
        body.addLayout(right, 2)
        layout.addLayout(body, 1)

        controls = QHBoxLayout()
        self.start_button = QPushButton("开始听")
        self.stop_button = QPushButton("停止")
        self.search_button = QPushButton("搜索当前句")
        self.clear_button = QPushButton("清空")
        self.settings_button = QPushButton("设置")
        self.stop_button.setEnabled(False)
        for button, signal in (
            (self.start_button, self.start_requested),
            (self.stop_button, self.stop_requested),
            (self.search_button, self.search_requested),
            (self.clear_button, self.clear_requested),
            (self.settings_button, self.settings_requested),
        ):
            button.clicked.connect(signal)
            controls.addWidget(button)
        controls.addStretch()
        controls.addWidget(QLabel("透明度"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(40, 100)
        self.opacity_slider.setValue(85)
        self.opacity_slider.setFixedWidth(120)
        self.opacity_slider.valueChanged.connect(self._on_opacity)
        controls.addWidget(self.opacity_slider)
        layout.addLayout(controls)

        self.setStyleSheet(
            """
            #shell {
                background: rgba(18, 22, 30, 230);
                border: 1px solid rgba(120, 160, 220, 90);
                border-radius: 14px;
            }
            QLabel { color: #d7e3f4; font-size: 13px; }
            #title { font-size: 16px; font-weight: 600; color: #f3f7ff; }
            #status { color: #8fd0a8; }
            QListWidget, QTextEdit {
                background: rgba(10, 14, 20, 210);
                color: #e8eef7;
                border: 1px solid rgba(255, 255, 255, 20);
                border-radius: 8px;
                font-size: 13px;
            }
            QPushButton {
                background: #2b6cb0;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 12px;
            }
            QPushButton:disabled { background: #3a4658; color: #9aa6b8; }
            QPushButton:hover { background: #3182ce; }
            """
        )

    def _on_opacity(self, value: int) -> None:
        opacity = value / 100.0
        self.setWindowOpacity(max(0.4, min(opacity, 1.0)))
        self.opacity_changed.emit(opacity)

    def set_opacity_value(self, opacity: float) -> None:
        self.opacity_slider.setValue(int(opacity * 100))
        self.setWindowOpacity(opacity)

    def refresh(self) -> None:
        self.status_label.setText(self._state.status)
        self.start_button.setEnabled(not self._state.listening)
        self.stop_button.setEnabled(self._state.listening)
        self.transcript_list.clear()
        for item in self._state.items:
            row = QListWidgetItem(f"{item.original}\n→ {item.translation}")
            self.transcript_list.addItem(row)
        if self.transcript_list.count():
            self.transcript_list.setCurrentRow(self.transcript_list.count() - 1)
        self.answer_view.setPlainText(self._format_solution())

    def append_item(self, item: TranscriptItem) -> None:
        self._state.add_item(item)
        self.refresh()

    def _format_solution(self) -> str:
        solution = self._state.current_solution
        if solution is None:
            return "识别到对方提问后，会在这里给出检索后的方案。"
        lines = [f"结论：{solution.conclusion}", "", "步骤："]
        if solution.steps:
            lines.extend(f"{index}. {step}" for index, step in enumerate(solution.steps, start=1))
        else:
            lines.append("（无分步说明）")
        if solution.sources:
            lines.extend(["", "来源："])
            lines.extend(solution.sources)
        return "\n".join(lines)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)
