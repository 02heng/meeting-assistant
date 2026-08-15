from __future__ import annotations

import sys

from PyQt6.QtGui import QAction, QColor, QIcon, QPixmap
from PyQt6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from meeting_assistant.config import AppConfig, load_config, save_config, validate_for_run
from meeting_assistant.models import TranscriptItem
from meeting_assistant.runtime import apply_http_proxy, configure_download_dirs
from meeting_assistant.ui.overlay import OverlayWindow
from meeting_assistant.ui.settings import SettingsDialog
from meeting_assistant.ui.state import OverlayState
from meeting_assistant.ui.workers import AnalyzeWorker, CaptureWorker


class MeetingAssistantApp:
    def __init__(self) -> None:
        configure_download_dirs()
        self.config = load_config()
        apply_http_proxy(self.config)
        if self.config.deepseek_api_key and self.config.tavily_api_key:
            save_config(self.config)
        self.state = OverlayState()
        self.overlay = OverlayWindow(self.state)
        self.overlay.set_opacity_value(self.config.overlay_opacity)
        self.capture_worker: CaptureWorker | None = None
        self.analyze_workers: list[AnalyzeWorker] = []
        self._connect()
        self._setup_tray()

    def _connect(self) -> None:
        self.overlay.start_requested.connect(self.start_listening)
        self.overlay.stop_requested.connect(self.stop_listening)
        self.overlay.search_requested.connect(self.force_search_latest)
        self.overlay.clear_requested.connect(self.clear_items)
        self.overlay.settings_requested.connect(self.open_settings)
        self.overlay.opacity_changed.connect(self._save_opacity)

    def _setup_tray(self) -> None:
        pixmap = QPixmap(32, 32)
        pixmap.fill(QColor("#2b6cb0"))
        self.tray = QSystemTrayIcon(QIcon(pixmap))
        self.tray.setToolTip("会议实时翻译助手")
        menu = QMenu()
        show_action = QAction("显示窗口", menu)
        show_action.triggered.connect(self.overlay.show)
        start_action = QAction("开始听", menu)
        start_action.triggered.connect(self.start_listening)
        stop_action = QAction("停止", menu)
        stop_action.triggered.connect(self.stop_listening)
        settings_action = QAction("设置", menu)
        settings_action.triggered.connect(self.open_settings)
        quit_action = QAction("退出", menu)
        quit_action.triggered.connect(self.quit)
        menu.addAction(show_action)
        menu.addAction(start_action)
        menu.addAction(stop_action)
        menu.addAction(settings_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray)
        self.tray.show()

    def _on_tray(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.overlay.show()
            self.overlay.raise_()

    def ensure_keys(self) -> bool:
        errors = validate_for_run(self.config)
        if not errors:
            return True
        return self.open_settings(first_run=True)

    def open_settings(self, first_run: bool = False) -> bool:
        dialog = SettingsDialog(self.config, parent=self.overlay, first_run=first_run)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return False
        self.config = dialog.apply_to_config()
        apply_http_proxy(self.config)
        save_config(self.config)
        errors = validate_for_run(self.config)
        if errors:
            QMessageBox.warning(self.overlay, "设置不完整", "\n".join(errors))
            return False
        return True

    def start_listening(self) -> None:
        if not self.ensure_keys():
            return
        if self.capture_worker is not None and self.capture_worker.isRunning():
            return
        self.capture_worker = CaptureWorker(self.config)
        self.capture_worker.transcript_ready.connect(self._on_transcript)
        self.capture_worker.failed.connect(self._on_error)
        self.capture_worker.finished.connect(self._on_capture_finished)
        self.capture_worker.start()
        self.state.mark_listening(True)
        self.overlay.refresh()

    def stop_listening(self) -> None:
        if self.capture_worker is not None:
            self.capture_worker.stop()
        self.state.mark_listening(False)
        self.overlay.refresh()

    def _on_capture_finished(self) -> None:
        self.state.mark_listening(False)
        self.overlay.refresh()

    def _on_transcript(self, text: str) -> None:
        self._analyze(text, force_search=False)

    def force_search_latest(self) -> None:
        if self.state.latest is None:
            self.state.status = "没有可搜索的句子"
            self.overlay.refresh()
            return
        if not self.ensure_keys():
            return
        self._analyze(self.state.latest.original, force_search=True)

    def _analyze(self, text: str, force_search: bool) -> None:
        worker = AnalyzeWorker(self.config, text, force_search)
        worker.item_ready.connect(self._on_item)
        worker.searching.connect(self._on_searching)
        worker.solved.connect(self._on_solved)
        worker.failed.connect(self._on_error)
        worker.finished.connect(lambda: self._cleanup_worker(worker))
        self.analyze_workers.append(worker)
        worker.start()

    def _cleanup_worker(self, worker: AnalyzeWorker) -> None:
        if worker in self.analyze_workers:
            self.analyze_workers.remove(worker)

    def _on_item(self, payload: object) -> None:
        if not isinstance(payload, TranscriptItem):
            return
        existing = next((item for item in self.state.items if item.original == payload.original), None)
        if existing is None:
            self.overlay.append_item(payload)
        else:
            existing.translation = payload.translation
            existing.is_question = payload.is_question
            self.overlay.refresh()

    def _on_searching(self, query: str) -> None:
        self.state.mark_searching(query)
        self.overlay.refresh()

    def _on_solved(self, payload: object) -> None:
        if not isinstance(payload, TranscriptItem) or payload.solution is None:
            return
        target = next((item for item in self.state.items if item.original == payload.original), payload)
        self.state.set_solution(target, payload.solution)
        self.overlay.refresh()

    def clear_items(self) -> None:
        self.state.clear()
        self.overlay.refresh()

    def _save_opacity(self, opacity: float) -> None:
        self.config.overlay_opacity = opacity
        save_config(self.config)

    def _on_error(self, message: str) -> None:
        self.state.status = f"出错：{message}"
        self.overlay.refresh()
        QMessageBox.warning(self.overlay, "运行出错", message)

    def quit(self) -> None:
        self.stop_listening()
        for worker in list(self.analyze_workers):
            worker.wait(1000)
        QApplication.instance().quit()

    def show(self) -> None:
        self.overlay.show()
        self.ensure_keys()


def run_app(argv: list[str] | None = None) -> int:
    configure_download_dirs()
    app = QApplication(argv or sys.argv)
    app.setQuitOnLastWindowClosed(False)
    controller = MeetingAssistantApp()
    controller.show()
    return app.exec()
