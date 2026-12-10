"""素材库: original list-first material library layout."""
from __future__ import annotations

import uuid

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
    QMessageBox, QPushButton, QStackedWidget, QTableWidget, QTableWidgetItem, QTextEdit,
    QVBoxLayout, QWidget,
)

from app.core.rules import split_keywords
from app.ui.pages.base import PageBase
from app.ui.widgets import EmptyState, SearchBox


class MaterialPage(PageBase):
    PAGE_SIZE = 50

    def __init__(self, plugin, parent: QWidget | None = None):
        super().__init__(plugin, parent, show_header=False)
        self._items: list[dict] = []
        self._rows: list[dict] = []
        self._page = 0
        self._build()
        self.refresh()

    def _build(self) -> None:
        root = QVBoxLayout()
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(9)
        head = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel("素材库")
        title.setStyleSheet("font-size:19px;font-weight:700;color:#25324A;")
        self.subtitle = QLabel("")
        self.subtitle.setObjectName("Muted")
        title_box.addWidget(title)
        title_box.addWidget(self.subtitle)
        head.addLayout(title_box)
        head.addStretch(1)
        new = QPushButton("新建素材")
        new.setObjectName("Primary")
        new.clicked.connect(self._new)
        head.addWidget(new)
        new_cat = QPushButton("新建分类")
        new_cat.setObjectName("Secondary")
        new_cat.clicked.connect(self._add_category)
        head.addWidget(new_cat)
        refresh = QPushButton("刷新")
        refresh.setObjectName("Ghost")
        refresh.clicked.connect(self.refresh)
        head.addWidget(refresh)
        root.addLayout(head)

        filters = QFrame()
        filters.setObjectName("Card")
        fl = QHBoxLayout(filters)
        fl.setContentsMargins(10, 8, 10, 8)
        fl.setSpacing(8)
        self.search = SearchBox("搜索标题 / 关键词")
        self.search.setFixedWidth(260)
        self.search.textChanged.connect(self._filter)
        fl.addWidget(self.search)
        self.category = QComboBox()
        self.category.addItem("全部类别", "")
        self.category.currentIndexChanged.connect(self._filter)
        fl.addWidget(self.category)
        self.type_combo = QComboBox()
        self.type_combo.addItems(["全部类型", "文本", "图片", "文件", "链接"])
        self.type_combo.currentIndexChanged.connect(self._filter)
        fl.addWidget(self.type_combo)
        fl.addStretch(1)
        self.count_label = QLabel("")
        self.count_label.setObjectName("Muted")
        fl.addWidget(self.count_label)
        root.addWidget(filters)

        body = QFrame()
        body.setObjectName("Card")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(0)
        self.stack = QStackedWidget()
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["标题", "类型", "分类", "关键词"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.doubleClicked.connect(lambda *_: self._edit_selected())
        self.stack.addWidget(self.table)
        self.empty = EmptyState("没有搜索到相关记录", "点击“新建素材”添加文本、图片或文件素材")
        self.stack.addWidget(self.empty)
        bl.addWidget(self.stack, 1)
        bottom = QFrame()
        bottom.setStyleSheet("QFrame{border-top:1px solid #E5EAF2;}")
        bottom_l = QHBoxLayout(bottom)
        bottom_l.setContentsMargins(10, 7, 10, 7)
        self.page_label = QLabel("")
        self.page_label.setObjectName("Muted")
        bottom_l.addWidget(self.page_label)
        bottom_l.addStretch(1)
        edit = QPushButton("编辑选中")
        edit.setObjectName("Secondary")
        edit.clicked.connect(self._edit_selected)
        delete = QPushButton("删除")
        delete.setObjectName("Danger")
        delete.clicked.connect(self._delete)
        prev = QPushButton("上一页")
        prev.setObjectName("Ghost")
        prev.clicked.connect(lambda: self._change_page(-1))
        next_btn = QPushButton("下一页")
        next_btn.setObjectName("Ghost")
        next_btn.clicked.connect(lambda: self._change_page(1))
        bottom_l.addWidget(edit)
        bottom_l.addWidget(delete)
        bottom_l.addWidget(prev)
        bottom_l.addWidget(next_btn)
        bl.addWidget(bottom)
        root.addWidget(body, 1)
        self.root.addLayout(root, 1)

    def refresh(self) -> None:
        self._items = self.plugin.materials()
        cats = sorted({str(i.get("category", "未分类")) for i in self._items})
        current = self.category.currentData()
        self.category.blockSignals(True)
        self.category.clear()
        self.category.addItem("全部类别", "")
        for cat in cats:
            self.category.addItem(cat, cat)
        idx = self.category.findData(current)
        self.category.setCurrentIndex(max(0, idx))
        self.category.blockSignals(False)
        self._filter()

    def _filter(self) -> None:
        q = self.search.text().strip().lower()
        cat = self.category.currentData() or ""
        kind = self.type_combo.currentText()
        rows = []
        for item in self._items:
            text = f"{item.get('title', '')} {self._kw_text(item.get('keywords', ''))}".lower()
            if q and q not in text:
                continue
            if cat and item.get("category", "未分类") != cat:
                continue
            if kind != "全部类型" and item.get("type", "文本") != kind:
                continue
            rows.append(item)
        self._rows = rows
        self.count_label.setText(f"共 {len(rows)} 条")
        pages = max(1, (len(rows) + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        self._page = min(self._page, pages - 1)
        start = self._page * self.PAGE_SIZE
        page_rows = rows[start:start + self.PAGE_SIZE]
        self.table.setRowCount(len(page_rows))
        for i, item in enumerate(page_rows):
            values = [item.get("title", ""), item.get("type", "文本"),
                      item.get("category", "未分类"), self._kw_text(item.get("keywords", ""))]
            for j, value in enumerate(values):
                cell = QTableWidgetItem(str(value))
                if j == 0:
                    cell.setData(Qt.UserRole, item.get("id"))
                self.table.setItem(i, j, cell)
        self.stack.setCurrentIndex(0 if page_rows else 1)
        self.page_label.setText(f"第 {self._page + 1} / {pages} 页 · 每页 {self.PAGE_SIZE} 条")

    def _change_page(self, delta: int) -> None:
        pages = max(1, (len(self._rows) + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        self._page = max(0, min(pages - 1, self._page + delta))
        self._filter()

    @staticmethod
    def _kw_text(value) -> str:
        if isinstance(value, str):
            return value
        return "，".join(str(x) for x in value or [])

    def _selected_item(self) -> dict | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        cell = self.table.item(row, 0)
        item_id = cell.data(Qt.UserRole) if cell else None
        return next((item for item in self._items if item.get("id") == item_id), None)

    def _new(self) -> None:
        dialog = MaterialEditorDialog(None, self.plugin, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _edit_selected(self) -> None:
        item = self._selected_item()
        if not item:
            QMessageBox.information(self, "编辑素材", "先在列表中选择一条素材")
            return
        dialog = MaterialEditorDialog(item, self.plugin, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _delete(self) -> None:
        item = self._selected_item()
        if not item:
            return
        if QMessageBox.question(self, "删除素材", f"删除「{item.get('title', '')}」？") != QMessageBox.StandardButton.Yes:
            return
        self.plugin.save_materials([i for i in self.plugin.materials() if i.get("id") != item.get("id")])
        self.refresh()

    def _add_category(self) -> None:
        name, ok = QInputDialog.getText(self, "新建分类", "分类名称：")
        if not ok or not name.strip():
            return
        if not self.plugin.materials():
            self.plugin.save_materials([])
        QMessageBox.information(self, "已创建分类", f"分类「{name.strip()}」已准备好，新建素材时可直接选择。")


class MaterialEditorDialog(QDialog):
    def __init__(self, item: dict | None, plugin, parent=None):
        super().__init__(parent)
        self.plugin = plugin
        self.item = item or {}
        self.setWindowTitle("编辑素材" if item else "新建素材")
        self.resize(620, 560)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        form = QVBoxLayout()
        form.setSpacing(7)
        form.addWidget(QLabel("标题"))
        self.title = QLineEdit(str(self.item.get("title", "")))
        form.addWidget(self.title)
        row = QHBoxLayout()
        self.type_combo = QComboBox()
        self.type_combo.addItems(["文本", "图片", "文件", "链接"])
        if self.item.get("type") in ["文本", "图片", "文件", "链接"]:
            self.type_combo.setCurrentText(self.item.get("type"))
        self.category = QComboBox()
        cats = sorted({str(i.get("category", "未分类")) for i in self.plugin.materials()}) or ["未分类"]
        self.category.addItems(cats)
        if self.item.get("category") in cats:
            self.category.setCurrentText(self.item.get("category"))
        row.addWidget(QLabel("类型"))
        row.addWidget(self.type_combo)
        row.addWidget(QLabel("分类"))
        row.addWidget(self.category, 1)
        form.addLayout(row)
        form.addWidget(QLabel("关键词（逗号分隔）"))
        self.keywords = QLineEdit("，".join(self.item.get("keywords", []) if isinstance(self.item.get("keywords", []), list) else []))
        form.addWidget(self.keywords)
        form.addWidget(QLabel("内容"))
        self.content = QTextEdit()
        self.content.setPlainText(str(self.item.get("content", "")))
        form.addWidget(self.content, 1)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _save(self) -> None:
        if not self.title.text().strip():
            QMessageBox.warning(self, "缺少标题", "请填写素材标题")
            return
        items = self.plugin.materials()
        item = {
            "id": self.item.get("id") or uuid.uuid4().hex[:12],
            "title": self.title.text().strip(),
            "type": self.type_combo.currentText(),
            "category": self.category.currentText() or "未分类",
            "keywords": split_keywords(self.keywords.text()),
            "content": self.content.toPlainText(),
        }
        items = [item if i.get("id") == item["id"] else i for i in items]
        if not any(i.get("id") == item["id"] for i in items):
            items.append(item)
        self.plugin.save_materials(items)
        self.plugin.log("保存素材", item["title"], item["category"])
        self.accept()
