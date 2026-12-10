"""Base class for plugin pages with a shared header and log panel."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from app.core.plugin_base import PluginBase
from app.ui.theme import COLORS
from app.ui.widgets import Card, LogTable, Pill, PluginIcon, StatusDot


class PageBase(QWidget):
    def __init__(self, plugin: PluginBase, parent: QWidget | None = None, show_header: bool = True):
        super().__init__(parent)
        self.plugin = plugin
        self.db = plugin.context.db
        self.service = plugin.context.service
        self.settings = plugin.context.settings
        self.setObjectName("Page")
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(16, 12, 16, 12)
        self.root.setSpacing(10)
        self._log_table: LogTable | None = None
        self._show_header = show_header
        if show_header:
            self.build_header()
        plugin.state_changed.connect(self._on_state)

    # ------------------------------------------------------------------ header
    def build_header(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(10)
        icon = PluginIcon(self.plugin.manifest.get("icon", ""), 44, self.plugin.name)
        row.addWidget(icon)
        box = QVBoxLayout()
        box.setSpacing(2)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        name = QLabel(self.plugin.name)
        name.setStyleSheet("font-size:18px; font-weight:700;")
        title_row.addWidget(name)
        title_row.addWidget(Pill("v" + self.plugin.version, "gray"))
        title_row.addStretch(1)
        box.addLayout(title_row)
        desc = QLabel(self.plugin.description)
        desc.setObjectName("Muted")
        desc.setWordWrap(True)
        box.addWidget(desc)
        row.addLayout(box, 1)

        self.state_label = QLabel()
        self.state_label.setObjectName("Small")
        row.addWidget(self.state_label)
        self.toggle_btn = QPushButton("启动")
        self.toggle_btn.setObjectName("Primary")
        self.toggle_btn.setFixedWidth(92)
        self.toggle_btn.clicked.connect(self._toggle)
        row.addWidget(self.toggle_btn)
        self.root.addLayout(row)
        self._refresh_state()

    def _toggle(self) -> None:
        self.plugin.context  # touch
        if self.plugin.is_running:
            self.plugin.stop()
        else:
            self.plugin.start()

    def _on_state(self, _plugin_id: str) -> None:
        self._refresh_state()

    def _refresh_state(self) -> None:
        if not hasattr(self, "state_label") or not hasattr(self, "toggle_btn"):
            return
        running = self.plugin.is_running
        self.state_label.setText("● 运行中" if running else "○ 未启动")
        self.state_label.setStyleSheet(f"color:{COLORS['success'] if running else COLORS['muted']};")
        self.toggle_btn.setText("停止" if running else "启动")
        self.toggle_btn.setObjectName("Danger" if running else "Primary")
        self.toggle_btn.style().unpolish(self.toggle_btn)
        self.toggle_btn.style().polish(self.toggle_btn)

    # -------------------------------------------------------------------- logs
    def add_log_card(self, title: str = "运行日志") -> LogTable:
        card = Card(title)
        table = LogTable()
        card.add(table)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        refresh = QPushButton("刷新")
        refresh.setObjectName("Secondary")
        refresh.clicked.connect(lambda: table.set_logs(self.plugin.recent_logs()))
        clear = QPushButton("清空")
        clear.setObjectName("Danger")
        clear.clicked.connect(self._clear_logs)
        buttons.addWidget(refresh)
        buttons.addWidget(clear)
        card.add_layout(buttons)
        self.root.addWidget(card)
        self._log_table = table
        table.set_logs(self.plugin.recent_logs())
        self.plugin.logged.connect(lambda *_: table.set_logs(self.plugin.recent_logs()))
        return table

    def _clear_logs(self) -> None:
        self.db.clear_logs(self.plugin.plugin_id)
        if self._log_table:
            self._log_table.set_logs([])

    def refresh_logs(self) -> None:
        if self._log_table:
            self._log_table.set_logs(self.plugin.recent_logs())
