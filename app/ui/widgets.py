"""Reusable UI primitives used across the shell and plugin pages."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPixmap, QPen
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QPushButton, QSizePolicy, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout,
    QWidget, QHeaderView, QAbstractItemView,
)

from app.core.paths import assets_dir
from app.ui.theme import COLORS


# --------------------------------------------------------------------- switch
class SwitchButton(QWidget):
    toggled = Signal(bool)

    def __init__(self, checked: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self._checked = checked
        self.setFixedSize(40, 22)
        self.setCursor(Qt.PointingHandCursor)

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, value: bool) -> None:
        if self._checked != value:
            self._checked = value
            self.update()
            self.toggled.emit(value)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.setChecked(not self._checked)
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        track = QColor(COLORS["primary"] if self._checked else "#CBD5E1")
        p.setPen(Qt.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(0, 1, 40, 20, 10, 10)
        p.setBrush(QColor("#FFFFFF"))
        x = 21 if self._checked else 2
        p.drawEllipse(x, 2, 18, 18)
        p.end()


# ----------------------------------------------------------------------- card
class Card(QFrame):
    def __init__(self, title: str = "", subtitle: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.outer = QVBoxLayout(self)
        self.outer.setContentsMargins(18, 16, 18, 16)
        self.outer.setSpacing(10)
        self.header = QHBoxLayout()
        self.header.setSpacing(8)
        if title:
            box = QVBoxLayout()
            box.setSpacing(2)
            label = QLabel(title)
            label.setObjectName("CardTitle")
            box.addWidget(label)
            if subtitle:
                sub = QLabel(subtitle)
                sub.setObjectName("CardSubtitle")
                box.addWidget(sub)
            self.header.addLayout(box)
            self.header.addStretch(1)
            self.outer.addLayout(self.header)
        self.body = QVBoxLayout()
        self.body.setSpacing(8)
        self.outer.addLayout(self.body)

    def add(self, widget: QWidget) -> None:
        self.body.addWidget(widget)

    def add_layout(self, layout) -> None:
        self.body.addLayout(layout)

    def add_header_widget(self, widget: QWidget) -> None:
        self.header.addWidget(widget)


class StatCard(Card):
    def __init__(self, title: str, value: str, hint: str = "", accent: str = COLORS["primary"],
                 parent: QWidget | None = None):
        super().__init__(parent=parent)
        self.setMinimumHeight(112)
        row = QHBoxLayout()
        bar = QFrame()
        bar.setFixedWidth(4)
        bar.setStyleSheet(f"background:{accent}; border-radius:2px;")
        row.addWidget(bar)
        col = QVBoxLayout()
        col.setSpacing(3)
        self.title = QLabel(title)
        self.title.setObjectName("StatTitle")
        self.value = QLabel(value)
        self.value.setObjectName("StatValue")
        self.value.setStyleSheet(f"color:{accent};")
        self.hint = QLabel(hint)
        self.hint.setObjectName("StatHint")
        for label in (self.title, self.value, self.hint):
            label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            label.setMinimumWidth(0)
        col.addWidget(self.title)
        col.addWidget(self.value)
        col.addWidget(self.hint)
        row.addLayout(col, 1)
        self.body.addLayout(row)

    def set_value(self, value: str, hint: str | None = None) -> None:
        self.value.setText(value)
        if hint is not None:
            self.hint.setText(hint)


# ---------------------------------------------------------------------- icon
class PluginIcon(QLabel):
    def __init__(self, icon_path: str = "", size: int = 40, fallback: str = "W",
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignCenter)
        pix = self._load(icon_path)
        if pix is not None:
            # Original plugin assets are white glyphs; give each one the
            # colored rounded tile the original launcher uses.
            palette = ["#4C7DFF", "#18A058", "#E58B25", "#8B5CF6", "#0EA5A4",
                       "#E05B72", "#3B82F6", "#F59E0B", "#6366F1", "#10B981"]
            color = QColor(palette[sum(ord(c) for c in icon_path) % len(palette)])
            canvas = QPixmap(size, size)
            canvas.fill(Qt.transparent)
            painter = QPainter(canvas)
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(Qt.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(0, 0, size, size, max(6, size // 4), max(6, size // 4))
            glyph = pix.scaled(int(size * 0.58), int(size * 0.58), Qt.KeepAspectRatio,
                               Qt.SmoothTransformation)
            painter.drawPixmap((size - glyph.width()) // 2, (size - glyph.height()) // 2, glyph)
            painter.end()
            self.setPixmap(canvas)
        else:
            self.setText(fallback[:1])
            self.setStyleSheet(
                f"background:{COLORS['primary_soft']}; color:{COLORS['primary']};"
                f"border-radius:{size // 4}px; font-size:{max(12, size // 2)}px; font-weight:700;"
            )

    @staticmethod
    def _load(icon_path: str) -> QPixmap | None:
        if not icon_path:
            return None
        path = Path(icon_path)
        if not path.exists():
            candidate = assets_dir() / icon_path
            if candidate.exists():
                path = candidate
            else:
                return None
        pix = QPixmap(str(path))
        return pix if not pix.isNull() else None


# --------------------------------------------------------------------- pills
class Pill(QLabel):
    def __init__(self, text: str, kind: str = "info", parent: QWidget | None = None):
        super().__init__(text, parent)
        names = {"info": "Pill", "success": "PillSuccess", "warning": "PillWarning",
                 "danger": "PillDanger", "gray": "PillGray"}
        self.setObjectName(names.get(kind, "Pill"))
        self.setAlignment(Qt.AlignCenter)


class StatusDot(QWidget):
    def __init__(self, color: str = COLORS["success"], parent: QWidget | None = None):
        super().__init__(parent)
        self._color = color
        self.setFixedSize(8, 8)

    def set_color(self, color: str) -> None:
        self._color = color
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self._color))
        p.drawEllipse(0, 0, 8, 8)
        p.end()


# ------------------------------------------------------------------- search
class SearchBox(QLineEdit):
    def __init__(self, placeholder: str = "搜索", parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("SearchBox")
        self.setPlaceholderText(placeholder)
        self.setClearButtonEnabled(True)
        self.setMinimumWidth(220)


# ------------------------------------------------------------------- plugin
class PluginCard(QFrame):
    open_requested = Signal(str)
    toggle_requested = Signal(str)
    enabled_changed = Signal(str, bool)

    def __init__(self, plugin, enabled: bool, parent: QWidget | None = None):
        super().__init__(parent)
        self.plugin = plugin
        self.setObjectName("Card")
        self.setMinimumHeight(148)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 14, 16, 12)
        outer.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(10)
        icon = PluginIcon(plugin.manifest.get("icon", ""), 42, plugin.name)
        top.addWidget(icon)
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        name_row = QHBoxLayout()
        name = QLabel(plugin.name)
        name.setStyleSheet("font-size:14px; font-weight:600;")
        name_row.addWidget(name)
        name_row.addWidget(Pill("v" + plugin.version, "gray"))
        name_row.addStretch(1)
        title_box.addLayout(name_row)
        desc = QLabel((plugin.description or "暂无描述")[:54])
        desc.setObjectName("Muted")
        desc.setWordWrap(True)
        title_box.addWidget(desc)
        top.addLayout(title_box, 1)
        outer.addLayout(top)

        footer = QHBoxLayout()
        footer.setSpacing(6)
        self.dot = StatusDot(COLORS["success"] if plugin.is_running else "#C2CAD8")
        footer.addWidget(self.dot)
        self.status = QLabel("运行中" if plugin.is_running else ("已启用" if enabled else "已停用"))
        self.status.setObjectName("Small")
        footer.addWidget(self.status)
        footer.addStretch(1)
        self.switch = SwitchButton(enabled)
        self.switch.toggled.connect(self._on_switch)
        footer.addWidget(self.switch)
        open_btn = QPushButton("打开")
        open_btn.setObjectName("Secondary")
        open_btn.setFixedHeight(30)
        open_btn.clicked.connect(lambda: self.open_requested.emit(plugin.plugin_id))
        footer.addWidget(open_btn)
        outer.addLayout(footer)

    def _on_switch(self, checked: bool) -> None:
        self.enabled_changed.emit(self.plugin.plugin_id, checked)


# ------------------------------------------------------------------- avatar
_AVATAR_COLORS = [
    "#4C7DFF", "#18A058", "#E58B25", "#8B5CF6", "#0EA5A4",
    "#E05B72", "#3B82F6", "#F59E0B", "#6366F1", "#10B981",
]


def avatar_pixmap(name: str, size: int = 36, image_path: str = "") -> QPixmap:
    """Round avatar. Uses the supplied image when valid, otherwise a colored initial."""
    if image_path:
        candidate = Path(image_path)
        if not candidate.exists():
            candidate = assets_dir() / image_path
        if candidate.exists():
            src = QPixmap(str(candidate))
            if not src.isNull():
                src = src.scaled(size, size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                out = QPixmap(size, size)
                out.fill(Qt.transparent)
                painter = QPainter(out)
                painter.setRenderHint(QPainter.Antialiasing)
                path = QPainterPath()
                path.addEllipse(0, 0, size, size)
                painter.setClipPath(path)
                painter.drawPixmap(0, 0, src)
                painter.end()
                return out
    seed = sum(ord(ch) for ch in (name or "W"))
    color = QColor(_AVATAR_COLORS[seed % len(_AVATAR_COLORS)])
    out = QPixmap(size, size)
    out.fill(Qt.transparent)
    painter = QPainter(out)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(Qt.NoPen)
    painter.setBrush(color)
    painter.drawEllipse(0, 0, size, size)
    painter.setPen(QColor("#FFFFFF"))
    font = QFont("Microsoft YaHei UI", max(9, int(size * 0.36)))
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(out.rect(), Qt.AlignCenter, (name or "?")[:1].upper())
    painter.end()
    return out


class AvatarLabel(QLabel):
    def __init__(self, name: str = "", size: int = 36, image_path: str = "",
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignCenter)
        self.setPixmap(avatar_pixmap(name, size, image_path))

    def set_person(self, name: str, image_path: str = "") -> None:
        self.setPixmap(avatar_pixmap(name, self.width(), image_path))


# --------------------------------------------------------------- plugin tile
class PluginTile(QFrame):
    """Compact launcher tile matching the original 功能大全 grid."""
    open_requested = Signal(str)

    def __init__(self, plugin, enabled: bool = True, parent: QWidget | None = None):
        super().__init__(parent)
        self.plugin = plugin
        self.setObjectName("PluginTile")
        self.setFixedSize(116, 100)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(plugin.description or plugin.name)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 8, 6, 6)
        outer.setSpacing(3)
        icon = PluginIcon(plugin.manifest.get("icon", ""), 40, plugin.name)
        outer.addWidget(icon, 0, Qt.AlignHCenter)
        name = QLabel(plugin.name)
        name.setObjectName("TileName")
        name.setAlignment(Qt.AlignCenter)
        name.setWordWrap(True)
        name.setMaximumHeight(32)
        outer.addWidget(name)
        self.state = QLabel("")
        self.state.setObjectName("TileState")
        self.state.setAlignment(Qt.AlignCenter)
        outer.addWidget(self.state)
        if not enabled:
            self.state.setText("已停用")
        elif plugin.is_running:
            self.state.setText("运行中")
        else:
            self.state.setText(" ")

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.open_requested.emit(self.plugin.plugin_id)
        super().mouseReleaseEvent(event)


# --------------------------------------------------------------- empty state
class EmptyState(QWidget):
    def __init__(self, title: str = "暂无数据", hint: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        icon = QLabel("○")
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("font-size:34px; color:#C2CAD8;")
        layout.addWidget(icon)
        label = QLabel(title)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("color:#7A869A; font-size:13px;")
        layout.addWidget(label)
        if hint:
            sub = QLabel(hint)
            sub.setAlignment(Qt.AlignCenter)
            sub.setObjectName("Small")
            layout.addWidget(sub)


# --------------------------------------------------------------------- tables
class LogTable(QTableWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(0, 5, parent)
        self.setHorizontalHeaderLabels(["时间", "动作", "对象", "详情", "结果"])
        self.verticalHeader().setVisible(False)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setShowGrid(False)
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.setMinimumHeight(180)

    def set_logs(self, logs: Iterable[Any]) -> None:
        rows = list(logs)
        self.setRowCount(len(rows))
        for i, log in enumerate(rows):
            self.setItem(i, 0, QTableWidgetItem(log.created_at))
            self.setItem(i, 1, QTableWidgetItem(log.action))
            self.setItem(i, 2, QTableWidgetItem(log.target))
            self.setItem(i, 3, QTableWidgetItem(log.detail))
            item = QTableWidgetItem(log.result)
            item.setForeground(QColor(COLORS["success"] if log.result == "成功" else COLORS["danger"]))
            self.setItem(i, 4, item)


class RuleTable(QTableWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(0, 5, parent)
        self.setHorizontalHeaderLabels(["规则名称", "触发事件", "匹配方式", "执行动作", "状态"])
        self.verticalHeader().setVisible(False)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setShowGrid(False)
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for i in range(1, 5):
            header.setSectionResizeMode(i, QHeaderView.ResizeToContents)
        self.setMinimumHeight(200)

    def set_rules(self, rules: Iterable[Any]) -> None:
        rows = list(rules)
        self.setRowCount(len(rows))
        for i, rule in enumerate(rows):
            name = QTableWidgetItem(rule.name or "未命名规则")
            name.setData(Qt.UserRole, rule.id)
            self.setItem(i, 0, name)
            self.setItem(i, 1, QTableWidgetItem(self._event_label(rule.event)))
            self.setItem(i, 2, QTableWidgetItem({"exact": "精确", "contains": "包含", "regex": "正则",
                                                 "prefix": "前缀", "none": "不限"}.get(rule.match_mode, rule.match_mode)))
            self.setItem(i, 3, QTableWidgetItem(rule.action))
            status = QTableWidgetItem("启用" if rule.enabled else "停用")
            status.setForeground(QColor(COLORS["success"] if rule.enabled else COLORS["muted"]))
            self.setItem(i, 4, status)

    @staticmethod
    def _event_label(event: str) -> str:
        return {"group_message": "群消息", "private_message": "好友消息", "friend_request": "好友请求",
                "friend_added": "新好友", "member_joined": "新人入群", "member_left": "成员退群",
                "group_invite": "群邀请", "room_name_changed": "群名变更", "keyword": "关键词"}.get(event, event or "任意")

    def selected_rule_id(self) -> str | None:
        row = self.currentRow()
        if row < 0:
            return None
        item = self.item(row, 0)
        return item.data(Qt.UserRole) if item else None


# ---------------------------------------------------------------- list picker
class CheckList(QListWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setSelectionMode(QAbstractItemView.NoSelection)

    def add_check_item(self, text: str, data: Any, checked: bool = False) -> QListWidgetItem:
        item = QListWidgetItem(text)
        item.setData(Qt.UserRole, data)
        item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
        item.setCheckState(Qt.Checked if checked else Qt.Unchecked)
        self.addItem(item)
        return item

    def checked_data(self) -> list[Any]:
        return [self.item(i).data(Qt.UserRole) for i in range(self.count())
                if self.item(i).checkState() == Qt.Checked]

    def set_all(self, checked: bool = True) -> None:
        for i in range(self.count()):
            self.item(i).setCheckState(Qt.Checked if checked else Qt.Unchecked)


class TargetPicker(QTabWidget):
    """Group + contact checkbox picker."""

    def __init__(self, db, parent: QWidget | None = None):
        super().__init__(parent)
        self.db = db
        self.group_list = CheckList()
        self.contact_list = CheckList()
        self.addTab(self.group_list, "按群聊")
        self.addTab(self.contact_list, "按好友")
        self.refresh()

    def refresh(self) -> None:
        self.group_list.clear()
        for g in self.db.groups():
            self.group_list.add_check_item(f"{g.name}（{g.member_count}人）", g.id)
        self.contact_list.clear()
        for c in self.db.contacts():
            self.contact_list.add_check_item(f"{c.display_name}  [{','.join(c.tags) or '无标签'}]", c.id)

    def selected(self) -> list[tuple[str, str]]:
        out = [("group", gid) for gid in self.group_list.checked_data()]
        out += [("contact", cid) for cid in self.contact_list.checked_data()]
        return out


def hbox(*widgets, spacing: int = 8, stretch: bool = False) -> QHBoxLayout:
    layout = QHBoxLayout()
    layout.setSpacing(spacing)
    for widget in widgets:
        if widget is None:
            layout.addStretch(1)
        elif isinstance(widget, QWidget):
            layout.addWidget(widget)
        else:
            layout.addLayout(widget)
    if stretch:
        layout.addStretch(1)
    return layout


def titled(label: str, widget: QWidget) -> QWidget:
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(4)
    lab = QLabel(label)
    lab.setObjectName("SectionLabel")
    layout.addWidget(lab)
    layout.addWidget(widget)
    return box
