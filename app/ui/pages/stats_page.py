"""Statistics, operation log and zombie-contact pages."""
from __future__ import annotations

import csv
from collections import Counter

from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QWidget,
)

from app.ui.pages.base import PageBase
from app.ui.widgets import Card, StatCard


class StatsPage(PageBase):
    def __init__(self, plugin, parent: QWidget | None = None):
        super().__init__(plugin, parent)
        self._build_filters()
        self._build_cards()
        self._build_table()
        self.add_log_card()

    def _build_filters(self) -> None:
        card = Card("筛选与导出")
        row = QHBoxLayout()
        self.group_combo = QComboBox()
        self.group_combo.addItem("全部群", "")
        for g in self.db.groups():
            self.group_combo.addItem(g.name, g.id)
        self.group_combo.currentIndexChanged.connect(self.refresh)
        self.range_combo = QComboBox()
        for key, label in [("today", "今天"), ("7d", "最近 7 天"), ("30d", "最近 30 天"), ("all", "全部")]:
            self.range_combo.addItem(label, key)
        self.range_combo.currentIndexChanged.connect(self.refresh)
        row.addWidget(QLabel("范围"))
        row.addWidget(self.group_combo)
        row.addWidget(self.range_combo)
        row.addStretch(1)
        refresh = QPushButton("刷新")
        refresh.setObjectName("Secondary")
        refresh.clicked.connect(self.refresh)
        export = QPushButton("导出 CSV")
        export.setObjectName("Secondary")
        export.clicked.connect(self._export)
        row.addWidget(refresh)
        row.addWidget(export)
        card.add_layout(row)
        self.root.addWidget(card)

    def _build_cards(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)
        self.card_groups = StatCard("群总数", "0", "已同步群聊")
        self.card_members = StatCard("群成员", "0", "去重后成员数")
        self.card_messages = StatCard("消息总数", "0", "当前筛选范围")
        self.card_contacts = StatCard("好友总数", "0", "通讯录联系人")
        for c in (self.card_groups, self.card_members, self.card_messages, self.card_contacts):
            row.addWidget(c, 1)
        self.root.addLayout(row)

    def _build_table(self) -> None:
        card = Card("明细")
        self.table = QTableWidget(0, 0)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(self.table.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(self.table.SelectionBehavior.SelectRows)
        card.add(self.table)
        self.root.addWidget(card, 1)
        self.refresh()

    def _range_start(self) -> str:
        from datetime import datetime, timedelta
        key = self.range_combo.currentData()
        if key == "today":
            return datetime.now().strftime("%Y-%m-%d 00:00:00")
        if key == "7d":
            return (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
        if key == "30d":
            return (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
        return ""

    def refresh(self) -> None:
        groups = self.db.groups()
        contacts = self.db.contacts()
        self.card_groups.set_value(str(len(groups)))
        self.card_contacts.set_value(str(len(contacts)))
        total_members = sum(g.member_count for g in groups)
        self.card_members.set_value(str(total_members))
        since = self._range_start()
        conn = self.db.conn
        rows = conn.execute("SELECT COUNT(*) c FROM messages WHERE created_at >= ?", (since or "1970-01-01",)).fetchone()["c"]
        self.card_messages.set_value(str(rows))

        pid = self.plugin.plugin_id
        if pid == "WPOperationLog":
            self._show_logs()
        elif pid == "WPRoomPointStatistic":
            self._show_points()
        elif pid == "WPPageZoombe":
            self._show_zombies()
        elif pid == "WPRoomStatistic":
            self._show_groups(since)
        else:
            self._show_messages(since)

    def _show_groups(self, since: str) -> None:
        groups = self.db.groups()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["群名称", "成员数", "消息数", "群主"])
        self.table.setRowCount(len(groups))
        for i, g in enumerate(groups):
            c = self.db.conn.execute("SELECT COUNT(*) c FROM messages WHERE conversation_type='group' AND conversation_id=? AND created_at>=?",
                                     (g.id, since or "1970-01-01")).fetchone()["c"]
            self.table.setItem(i, 0, QTableWidgetItem(g.name))
            self.table.setItem(i, 1, QTableWidgetItem(str(g.member_count)))
            self.table.setItem(i, 2, QTableWidgetItem(str(c)))
            self.table.setItem(i, 3, QTableWidgetItem(g.owner_id or "-"))

    def _show_points(self) -> None:
        gid = self.group_combo.currentData()
        groups = [g for g in self.db.groups() if not gid or g.id == gid]
        rows = []
        for g in groups:
            for m, contact in self.db.group_members(g.id):
                rows.append((g.name, contact.display_name if contact else m.contact_id, m.role, m.points))
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["群名称", "成员", "角色", "积分"])
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                self.table.setItem(i, j, QTableWidgetItem(str(value)))

    def _show_zombies(self) -> None:
        contacts = self.db.contacts()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["昵称", "备注", "wxid", "状态"])
        self.table.setRowCount(len(contacts))
        for i, c in enumerate(contacts):
            for j, value in enumerate([c.nickname, c.remark, c.wxid, "疑似僵尸粉" if c.is_zombie else "正常"]):
                self.table.setItem(i, j, QTableWidgetItem(str(value)))

    def _show_logs(self) -> None:
        logs = self.db.logs(limit=500)
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["时间", "插件", "动作", "对象", "结果"])
        self.table.setRowCount(len(logs))
        for i, log in enumerate(logs):
            for j, value in enumerate([log.created_at, log.plugin_id, log.action, log.target, log.result]):
                self.table.setItem(i, j, QTableWidgetItem(str(value)))

    def _show_messages(self, since: str) -> None:
        msgs = self.db.conn.execute(
            "SELECT * FROM messages WHERE created_at>=? ORDER BY created_at DESC LIMIT 500",
            (since or "1970-01-01",)).fetchall()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["时间", "会话", "发送者", "内容"])
        self.table.setRowCount(len(msgs))
        for i, m in enumerate(msgs):
            for j, value in enumerate([m["created_at"], m["conversation_id"], m["sender_id"], m["content"]]):
                self.table.setItem(i, j, QTableWidgetItem(str(value)))

    def _export(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "导出 CSV", f"{self.plugin.plugin_id}.csv", "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            headers = [self.table.horizontalHeaderItem(i).text() for i in range(self.table.columnCount())]
            writer.writerow(headers)
            for r in range(self.table.rowCount()):
                writer.writerow([self.table.item(r, c).text() if self.table.item(r, c) else "" for c in range(self.table.columnCount())])
