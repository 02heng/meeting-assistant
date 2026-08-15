from __future__ import annotations

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
)

from meeting_assistant.config import AppConfig


class SettingsDialog(QDialog):
    def __init__(self, config: AppConfig, parent=None, first_run: bool = False) -> None:
        super().__init__(parent)
        self._config = config
        self.setWindowTitle("首次设置" if first_run else "设置")
        self.resize(520, 280)
        layout = QVBoxLayout(self)
        if first_run:
            hint = QLabel(
                "请填入 DeepSeek 与 Tavily API Key。若 Cursor 的 settings.json 已有 deepseekAPI / tavilyAPI，会自动导入。"
            )
            hint.setWordWrap(True)
            layout.addWidget(hint)

        form = QFormLayout()
        self.deepseek_edit = QLineEdit(config.deepseek_api_key)
        self.deepseek_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.tavily_edit = QLineEdit(config.tavily_api_key)
        self.tavily_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.model_combo = QComboBox()
        self.model_combo.addItems(["tiny", "base", "small", "medium"])
        index = self.model_combo.findText(config.whisper_model)
        self.model_combo.setCurrentIndex(max(0, index))
        self.llm_combo = QComboBox()
        self.llm_combo.addItems(["deepseek-chat", "deepseek-v4-flash", "deepseek-reasoner"])
        llm_index = self.llm_combo.findText(config.deepseek_model)
        if llm_index >= 0:
            self.llm_combo.setCurrentIndex(llm_index)
        else:
            self.llm_combo.setCurrentText(config.deepseek_model)
        self.proxy_edit = QLineEdit(config.http_proxy)
        self.proxy_edit.setPlaceholderText("例如 http://127.0.0.1:7897")
        form.addRow("DeepSeek API Key", self.deepseek_edit)
        form.addRow("Tavily API Key", self.tavily_edit)
        form.addRow("HTTP 代理", self.proxy_edit)
        form.addRow("Whisper 模型", self.model_combo)
        form.addRow("DeepSeek 模型", self.llm_combo)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def apply_to_config(self) -> AppConfig:
        self._config.deepseek_api_key = self.deepseek_edit.text().strip()
        self._config.tavily_api_key = self.tavily_edit.text().strip()
        self._config.http_proxy = self.proxy_edit.text().strip()
        self._config.whisper_model = self.model_combo.currentText()
        self._config.deepseek_model = self.llm_combo.currentText()
        return self._config
