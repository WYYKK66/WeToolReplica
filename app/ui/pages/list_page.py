"""Generic list/whitelist manager page."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from app.ui.pages.base import PageBase
from app.ui.widgets import Card, SearchBox


class ListPage(PageBase):
    def __init__(self, plugin, parent: QWidget | None = None):
        super().__init__(plugin, parent)
        self._items: list[dict] = []
        self._build()
        self.add_log_card()

    def _build(self) -> None:
        card = Card("名单管理", self.plugin.description)
        top = QHBoxLayout()
        self.search = SearchBox("搜索名称或 ID")
        self.search.textChanged.connect(self._filter)
        top.addWidget(self.search, 1)
        add_btn = QPushButton("添加")
        add_btn.setObjectName("Primary")
        add_btn.clicked.connect(self._add)
        top.addWidget(add_btn)
        if self.plugin.plugin_id in ("WPBlackUserManager", "WPWhiteUserManager"):
            all_btn = QPushButton("导入全部好友")
            all_btn.setObjectName("Secondary")
            all_btn.clicked.connect(self._import_all_contacts)
            top.addWidget(all_btn)
        card.add_layout(top)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["名称", "ID / wxid", "备注", "添加时间"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(self.table.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(self.table.EditTrigger.NoEditTriggers)
        card.add(self.table)

        row = QHBoxLayout()
        imp = QPushButton("导入 CSV")
        imp.setObjectName("Secondary")
        imp.clicked.connect(self._import_csv)
        exp = QPushButton("导出 CSV")
        exp.setObjectName("Secondary")
        exp.clicked.connect(self._export_csv)
        delete = QPushButton("删除选中")
        delete.setObjectName("Danger")
        delete.clicked.connect(self._delete)
        row.addWidget(imp)
        row.addWidget(exp)
        row.addStretch(1)
        row.addWidget(delete)
        card.add_layout(row)
        self.root.addWidget(card, 1)
        self.refresh()

    def refresh(self) -> None:
        self._items = self.plugin.items()
        self._filter()

    def _filter(self) -> None:
        q = self.search.text().strip().lower()
        rows = [it for it in self._items if not q or q in str(it.get("name", "")).lower() or q in str(it.get("wxid", "")).lower()]
        self.table.setRowCount(len(rows))
        self._rows = rows
        for i, item in enumerate(rows):
            for j, key in enumerate(["name", "wxid", "note", "created_at"]):
                self.table.setItem(i, j, QTableWidgetItem(str(item.get(key, ""))))

    def _add(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("添加到名单")
        form = QFormLayout(dialog)
        name_edit = QLineEdit()
        wxid_edit = QLineEdit()
        note_edit = QLineEdit()
        form.addRow("名称", name_edit)
        form.addRow("wxid", wxid_edit)
        form.addRow("备注", note_edit)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        item = {"name": name_edit.text().strip(), "wxid": wxid_edit.text().strip(), "note": note_edit.text(), "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")}
        items = self.plugin.items()
        items.append(item)
        self.plugin.save_items(items)
        self.refresh()

    def _import_all_contacts(self) -> None:
        items = self.plugin.items()
        existing = {str(i.get("wxid")) for i in items}
        for c in self.db.contacts():
            if c.wxid not in existing:
                items.append({"name": c.display_name, "wxid": c.wxid, "note": c.remark, "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")})
        self.plugin.save_items(items)
        self.refresh()

    def _import_all_groups(self) -> None:
        items = self.plugin.items()
        existing = {str(i.get("wxid")) for i in items}
        for g in self.db.groups():
            if g.id not in existing:
                items.append({"name": g.name, "wxid": g.id, "note": "", "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")})
        self.plugin.save_items(items)
        self.refresh()

    def _delete(self) -> None:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._rows):
            return
        target = self._rows[row]
        items = [i for i in self.plugin.items() if i != target]
        self.plugin.save_items(items)
        self.refresh()

    def _import_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "导入 CSV", "", "CSV (*.csv)")
        if not path:
            return
        items = self.plugin.items()
        with open(path, "r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                items.append({"name": row.get("name", ""), "wxid": row.get("wxid", ""),
                              "note": row.get("note", ""), "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")})
        self.plugin.save_items(items)
        self.refresh()

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "导出 CSV", f"{self.plugin.plugin_id}.csv", "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["name", "wxid", "note", "created_at"])
            writer.writeheader()
            writer.writerows(self.plugin.items())
