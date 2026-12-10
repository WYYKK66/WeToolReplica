"""功能大全: the original 9.9.9 plugin launcher grid."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)

from app.ui.widgets import PluginTile, SearchBox


_CATEGORY_MAP = {
    "通用功能": "基础功能",
    "好友": "好友管理",
    "群": "群聊管理",
    "消息": "消息处理",
    "营销": "运营助手",
    "其它": "运营助手",
}

_CATEGORIES = ["全部功能", "运营助手", "群聊管理", "好友管理", "消息处理", "基础功能"]


class HomePage(QWidget):
    def __init__(self, context, manager, open_plugin, open_center=None, parent: QWidget | None = None):
        super().__init__(parent)
        self.context = context
        self.manager = manager
        self.open_plugin = open_plugin
        self.open_center = open_center
        self.setObjectName("Page")
        self._cards: list[PluginTile] = []
        self._category = "全部功能"
        self._query = ""

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        subnav = QFrame()
        subnav.setObjectName("PageHeader")
        subnav.setFixedHeight(52)
        subnav.setStyleSheet("QFrame#PageHeader { border-left: none; border-right: none; border-top: none; border-radius: 0; }")
        sn = QHBoxLayout(subnav)
        sn.setContentsMargins(20, 0, 20, 0)
        sn.setSpacing(2)
        self._tabs = QButtonGroup(self)
        self._tabs.setExclusive(True)
        for i, label in enumerate(_CATEGORIES):
            btn = QPushButton(label)
            btn.setObjectName("SubTab")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setProperty("category", label)
            btn.clicked.connect(lambda _=False, value=label: self._set_category(value))
            self._tabs.addButton(btn, i)
            sn.addWidget(btn)
        sn.addStretch(1)
        self.search = SearchBox("搜索功能")
        self.search.setFixedWidth(240)
        self.search.textChanged.connect(self._search_changed)
        sn.addWidget(self.search)
        root.addWidget(subnav)

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(18, 14, 18, 16)
        body_layout.setSpacing(10)
        summary = QHBoxLayout()
        self.summary = QLabel("")
        self.summary.setObjectName("Muted")
        summary.addWidget(self.summary)
        summary.addStretch(1)
        self.status = QLabel("")
        self.status.setObjectName("Small")
        summary.addWidget(self.status)
        body_layout.addLayout(summary)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.container = QWidget()
        self.grid = QGridLayout(self.container)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(8)
        self.grid.setVerticalSpacing(8)
        self.scroll.setWidget(self.container)
        body_layout.addWidget(self.scroll, 1)
        root.addWidget(body, 1)

        self._tabs.button(0).setChecked(True)
        self._refresh_summary()
        self.refresh()

    # ------------------------------------------------------------------ state
    def _set_category(self, category: str) -> None:
        self._category = category
        self.refresh()

    def _search_changed(self, text: str) -> None:
        self._query = text.strip().lower()
        self.refresh()

    def _refresh_summary(self) -> None:
        try:
            groups = len(self.context.db.groups())
            contacts = len(self.context.db.contacts())
            status = self.context.service.status()
            connected = "已连接" if status.get("connected") else "未连接"
            nickname = status.get("nickname") or status.get("mode") or "微信"
            self.status.setText(f"{nickname} · {connected} · {groups} 个群聊 · {contacts} 位联系人")
        except Exception:
            self.status.setText("微信状态读取中")

    def _matches(self, plugin) -> bool:
        if self._query:
            haystack = f"{plugin.name} {plugin.description} {plugin.plugin_id}".lower()
            if self._query not in haystack:
                return False
        if self._category == "全部功能":
            return True
        return _CATEGORY_MAP.get(plugin.group, "运营助手") == self._category

    # ------------------------------------------------------------------ grid
    def refresh(self) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        self._cards.clear()
        plugins = [p for p in self.manager.ordered() if self._matches(p)]
        self.summary.setText(f"共 {len(plugins)} 个功能 · 点击图标打开")
        for plugin in plugins:
            tile = PluginTile(plugin, self.manager.is_enabled(plugin.plugin_id))
            tile.open_requested.connect(self.open_plugin)
            self._cards.append(tile)
        self._reflow()
        self._refresh_summary()

    def _columns(self) -> int:
        width = self.scroll.viewport().width() if self.scroll else 0
        return max(1, (max(width, 300) - 4) // 124)

    def _reflow(self) -> None:
        while self.grid.count():
            self.grid.takeAt(0)
        cols = self._columns()
        for i, tile in enumerate(self._cards):
            self.grid.addWidget(tile, i // cols, i % cols)
        for c in range(max(cols, 1)):
            self.grid.setColumnStretch(c, 0)
        self.grid.setColumnStretch(cols, 1)
        self.grid.setRowStretch((len(self._cards) + cols - 1) // cols, 1)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._reflow()
