"""Plugin marketplace page: enable/disable and open plugins."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from app.ui.widgets import Card, PluginCard, SearchBox


class PluginCenterPage(QWidget):
    changed = Signal()

    def __init__(self, context, manager, open_plugin, parent: QWidget | None = None):
        super().__init__(parent)
        self.context = context
        self.manager = manager
        self.open_plugin = open_plugin
        self.setObjectName("Page")
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        head = QHBoxLayout()
        box = QVBoxLayout()
        title = QLabel("插件中心")
        title.setStyleSheet("font-size:20px; font-weight:700;")
        sub = QLabel("27 个插件 · 开关即时生效 · 点击卡片进入插件页面")
        sub.setObjectName("Muted")
        box.addWidget(title)
        box.addWidget(sub)
        head.addLayout(box)
        head.addStretch(1)
        self.search = SearchBox("搜索插件")
        self.search.textChanged.connect(self.refresh)
        self.group_combo = QComboBox()
        self.group_combo.addItem("全部分组", "")
        self.group_combo.currentIndexChanged.connect(self.refresh)
        head.addWidget(self.search)
        head.addWidget(self.group_combo)
        root.addLayout(head)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.container = QWidget()
        self.grid = QGridLayout(self.container)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(12)
        self.scroll.setWidget(self.container)
        root.addWidget(self.scroll, 1)
        self._init_groups()
        self.refresh()

    def _init_groups(self) -> None:
        groups = sorted({p.group for p in self.manager.ordered()})
        for g in groups:
            self.group_combo.addItem(g, g)

    def refresh(self) -> None:
        q = self.search.text().strip().lower()
        group = self.group_combo.currentData() or ""
        plugins = [p for p in self.manager.ordered()
                   if (not group or p.group == group)
                   and (not q or q in p.name.lower() or q in p.description.lower() or q in p.plugin_id.lower())]
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        for i, plugin in enumerate(plugins):
            card = PluginCard(plugin, self.manager.is_enabled(plugin.plugin_id))
            card.open_requested.connect(self.open_plugin)
            card.toggle_requested.connect(self._toggle)
            card.enabled_changed.connect(self._enabled)
            self.grid.addWidget(card, i // 3, i % 3)
        for c in range(3):
            self.grid.setColumnStretch(c, 1)
        self.grid.setRowStretch((len(plugins) + 2) // 3, 1)

    def _toggle(self, plugin_id: str) -> None:
        self.manager.toggle_plugin(plugin_id)
        self.refresh()
        self.changed.emit()

    def _enabled(self, plugin_id: str, enabled: bool) -> None:
        self.manager.set_enabled(plugin_id, enabled)
        self.refresh()
        self.changed.emit()
