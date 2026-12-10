"""通讯录: original three-pane group / friend / tag workspace."""
from __future__ import annotations

import csv
from datetime import datetime

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFrame, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QScrollArea, QSpinBox, QStackedWidget,
    QTableWidget, QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget,
)

from app.ui.pages.base import PageBase
from app.ui.widgets import AvatarLabel, EmptyState, Pill, SearchBox, avatar_pixmap


class ContactsPage(PageBase):
    def __init__(self, plugin, parent: QWidget | None = None):
        super().__init__(plugin, parent, show_header=False)
        self._groups = []
        self._contacts = []
        self._tags: dict[str, int] = {}
        self._view = "groups"
        self._rows: list = []
        self._current_group = None
        self._current_contact = None
        self._build()
        self.refresh()

    # ------------------------------------------------------------------ shell
    def _build(self) -> None:
        root = QHBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        left = QFrame()
        left.setObjectName("FilterPanel")
        left.setFixedWidth(198)
        ll = QVBoxLayout(left)
        ll.setContentsMargins(12, 12, 12, 4)
        ll.setSpacing(5)
        title_row = QHBoxLayout()
        title = QLabel("通讯录")
        title.setObjectName("PanelTitle")
        title_row.addWidget(title)
        title_row.addStretch(1)
        self.total_label = QLabel("")
        self.total_label.setObjectName("PanelCount")
        title_row.addWidget(self.total_label)
        ll.addLayout(title_row)

        self.nav_group = self._nav_button("群聊", "groups")
        self.nav_contact = self._nav_button("好友", "contacts")
        self.nav_tag = self._nav_button("标签", "tags")
        ll.addWidget(self.nav_group)
        ll.addWidget(self.nav_contact)
        ll.addWidget(self.nav_tag)

        line = QFrame()
        line.setObjectName("Divider")
        line.setFixedHeight(1)
        ll.addWidget(line)
        ll.addSpacing(2)
        filter_title = QLabel("筛选条件")
        filter_title.setObjectName("SectionTitle")
        ll.addWidget(filter_title)
        self.search = SearchBox("搜索群聊 / 好友")
        self.search.textChanged.connect(self._populate_list)
        ll.addWidget(self.search)
        ll.addWidget(QLabel("标签"))
        self.tag_combo = QComboBox()
        self.tag_combo.addItem("全部标签", "")
        self.tag_combo.currentIndexChanged.connect(self._populate_list)
        ll.addWidget(self.tag_combo)
        ll.addWidget(QLabel("群人数不少于"))
        self.min_members = QSpinBox()
        self.min_members.setRange(0, 9999)
        self.min_members.setSpecialValueText("不限")
        self.min_members.valueChanged.connect(self._populate_list)
        ll.addWidget(self.min_members)
        self.only_members = QCheckBox("只看有成员数据的群")
        self.only_members.toggled.connect(self._populate_list)
        ll.addWidget(self.only_members)
        clear = QPushButton("清空筛选")
        clear.setObjectName("Ghost")
        clear.clicked.connect(self._clear_filters)
        ll.addWidget(clear)
        ll.addStretch(1)

        self.sync_groups_btn = QPushButton("同步群列表")
        self.sync_groups_btn.setObjectName("Secondary")
        self.sync_groups_btn.clicked.connect(self._sync_groups)
        ll.addWidget(self.sync_groups_btn)
        self.sync_contacts_btn = QPushButton("同步通讯录")
        self.sync_contacts_btn.setObjectName("Secondary")
        self.sync_contacts_btn.clicked.connect(self._sync_contacts)
        ll.addWidget(self.sync_contacts_btn)
        self.manage_btn = QPushButton("管理群")
        self.manage_btn.setObjectName("OutlinePrimary")
        self.manage_btn.clicked.connect(self._manage_group)
        ll.addWidget(self.manage_btn)
        self.auto_tag_btn = QPushButton("自动标签规则")
        self.auto_tag_btn.setObjectName("Ghost")
        self.auto_tag_btn.clicked.connect(self._open_auto_tag_dialog)
        ll.addWidget(self.auto_tag_btn)
        filter_scroll = QScrollArea()
        filter_scroll.setObjectName("FilterScroll")
        filter_scroll.setWidgetResizable(True)
        filter_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        filter_scroll.setFrameShape(QFrame.Shape.NoFrame)
        filter_scroll.setFixedWidth(198)
        filter_scroll.setWidget(left)
        root.addWidget(filter_scroll)

        middle = QFrame()
        middle.setObjectName("ListPanel")
        middle.setFixedWidth(286)
        ml = QVBoxLayout(middle)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(0)
        header = QWidget()
        hl = QHBoxLayout(header)
        hl.setContentsMargins(12, 9, 8, 8)
        hl.setSpacing(6)
        self.list_title = QLabel("群聊")
        self.list_title.setObjectName("PanelTitle")
        hl.addWidget(self.list_title)
        self.list_count = QLabel("")
        self.list_count.setObjectName("PanelCount")
        hl.addWidget(self.list_count)
        hl.addStretch(1)
        self.select_all = QCheckBox("全选")
        self.select_all.setVisible(False)
        self.select_all.toggled.connect(self._select_all)
        hl.addWidget(self.select_all)
        ml.addWidget(header)
        search_wrap = QWidget()
        sw = QHBoxLayout(search_wrap)
        sw.setContentsMargins(10, 0, 10, 8)
        sw.setSpacing(5)
        self.quick_search = SearchBox("搜索当前列表")
        self.quick_search.textChanged.connect(self._populate_list)
        sw.addWidget(self.quick_search, 1)
        ml.addWidget(search_wrap)
        self.list = QListWidget()
        self.list.setUniformItemSizes(True)
        self.list.setIconSize(QSize(30, 30))
        self.list.setWordWrap(True)
        self.list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.list.currentItemChanged.connect(self._selection_changed)
        ml.addWidget(self.list, 1)
        self.list_footer = QLabel("")
        self.list_footer.setObjectName("Tiny")
        self.list_footer.setContentsMargins(12, 5, 12, 7)
        ml.addWidget(self.list_footer)
        root.addWidget(middle)

        right = QFrame()
        right.setObjectName("DetailPanel")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        self.detail_stack = QStackedWidget()
        self.detail_stack.addWidget(self._build_group_detail())
        self.detail_stack.addWidget(self._build_contact_detail())
        self.detail_stack.addWidget(self._build_tag_detail())
        self.detail_stack.addWidget(self._empty_detail())
        rl.addWidget(self.detail_stack, 1)
        self.batch_bar = self._build_batch_bar()
        self.batch_bar.setVisible(False)
        rl.addWidget(self.batch_bar)
        root.addWidget(right, 1)
        self.root.addLayout(root, 1)

    def _nav_button(self, text: str, key: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setCheckable(True)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet(
            "QPushButton{text-align:left;background:transparent;border:none;"
            "border-left:3px solid transparent;padding:8px 10px;color:#4B5A70;font-size:13px;}"
            "QPushButton:hover{background:#F3F6FC;color:#2F6BFF;}"
            "QPushButton:checked{background:#EAF2FF;color:#2F6BFF;font-weight:600;"
            "border-left:3px solid #2F6BFF;}"
        )
        btn.clicked.connect(lambda _=False, value=key: self._set_view(value))
        setattr(self, f"_nav_{key}", btn)
        return btn

    # ------------------------------------------------------------------ details
    def _build_group_detail(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(11)
        head = QHBoxLayout()
        head.setSpacing(12)
        self.group_avatar = AvatarLabel("群", 58)
        head.addWidget(self.group_avatar)
        box = QVBoxLayout()
        box.setSpacing(3)
        self.group_name = QLabel("选择一个群聊")
        self.group_name.setStyleSheet("font-size:19px;font-weight:700;color:#25324A;")
        box.addWidget(self.group_name)
        self.group_wxid = QLabel("群 wxid")
        self.group_wxid.setObjectName("Muted")
        box.addWidget(self.group_wxid)
        head.addLayout(box, 1)
        self.group_pill = Pill("群聊", "info")
        head.addWidget(self.group_pill)
        layout.addLayout(head)
        self.group_summary = QLabel("")
        self.group_summary.setObjectName("Muted")
        self.group_summary.setWordWrap(True)
        layout.addWidget(self.group_summary)
        self.group_announcement = QLabel("")
        self.group_announcement.setObjectName("Muted")
        self.group_announcement.setWordWrap(True)
        layout.addWidget(self.group_announcement)

        actions = QHBoxLayout()
        actions.setSpacing(6)
        for text, slot in [
            ("同步群成员", self._sync_group_members),
            ("修改群公告", self._edit_group_announcement),
            ("修改群名", self._rename_group),
            ("批量邀请", self._invite_members),
            ("接受群邀请", self._accept_group_invite),
        ]:
            btn = QPushButton(text)
            btn.setObjectName("Secondary")
            btn.clicked.connect(slot)
            actions.addWidget(btn)
        actions.addStretch(1)
        layout.addLayout(actions)

        sep = QFrame()
        sep.setObjectName("Divider")
        sep.setFixedHeight(1)
        layout.addWidget(sep)
        member_head = QHBoxLayout()
        member_title = QLabel("群成员")
        member_title.setObjectName("SectionTitle")
        member_head.addWidget(member_title)
        self.group_member_count = QLabel("")
        self.group_member_count.setObjectName("PanelCount")
        member_head.addWidget(self.group_member_count)
        member_head.addStretch(1)
        layout.addLayout(member_head)
        self.member_scroll = QScrollArea()
        self.member_scroll.setWidgetResizable(True)
        self.member_container = QWidget()
        self.member_grid = QGridLayout(self.member_container)
        self.member_grid.setContentsMargins(0, 0, 0, 0)
        self.member_grid.setSpacing(7)
        self.member_scroll.setWidget(self.member_container)
        layout.addWidget(self.member_scroll, 1)
        return page

    def _build_contact_detail(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(10)
        head = QHBoxLayout()
        head.setSpacing(12)
        self.contact_avatar = AvatarLabel("友", 64)
        head.addWidget(self.contact_avatar)
        box = QVBoxLayout()
        box.setSpacing(3)
        self.contact_name = QLabel("选择一位好友")
        self.contact_name.setStyleSheet("font-size:19px;font-weight:700;color:#25324A;")
        box.addWidget(self.contact_name)
        self.contact_sub = QLabel("")
        self.contact_sub.setObjectName("Muted")
        box.addWidget(self.contact_sub)
        head.addLayout(box, 1)
        self.contact_status = Pill("正常", "success")
        head.addWidget(self.contact_status)
        layout.addLayout(head)
        self.contact_tags = QLabel("")
        self.contact_tags.setWordWrap(True)
        layout.addWidget(self.contact_tags)
        fields = QGridLayout()
        fields.setHorizontalSpacing(10)
        fields.setVerticalSpacing(7)
        self.contact_values: dict[str, QLabel] = {}
        for row, (label, key) in enumerate([
            ("wxid", "wxid"), ("备注", "remark"), ("标签", "tags"),
            ("来源", "source"), ("成为好友", "friend_since"), ("状态", "status"),
        ]):
            lab = QLabel(label)
            lab.setObjectName("Muted")
            value = QLabel("—")
            value.setTextInteractionFlags(Qt.TextSelectableByMouse)
            value.setWordWrap(True)
            fields.addWidget(lab, row, 0)
            fields.addWidget(value, row, 1)
            self.contact_values[key] = value
        fields.setColumnStretch(1, 1)
        layout.addLayout(fields)
        actions = QHBoxLayout()
        edit = QPushButton("编辑资料")
        edit.setObjectName("Primary")
        edit.clicked.connect(self._edit_contact)
        message = QPushButton("发消息")
        message.setObjectName("Secondary")
        message.clicked.connect(self._send_contact_message)
        copy = QPushButton("复制 wxid")
        copy.setObjectName("Secondary")
        copy.clicked.connect(self._copy_wxid)
        actions.addWidget(edit)
        actions.addWidget(message)
        actions.addWidget(copy)
        actions.addStretch(1)
        layout.addLayout(actions)
        layout.addStretch(1)
        return page

    def _build_tag_detail(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(10)
        title = QLabel("标签")
        title.setStyleSheet("font-size:19px;font-weight:700;color:#25324A;")
        layout.addWidget(title)
        self.tag_detail_name = QLabel("选择一个标签")
        self.tag_detail_name.setStyleSheet("font-size:16px;font-weight:600;")
        layout.addWidget(self.tag_detail_name)
        self.tag_detail_count = QLabel("")
        self.tag_detail_count.setObjectName("Muted")
        layout.addWidget(self.tag_detail_count)
        view = QPushButton("查看该标签联系人")
        view.setObjectName("OutlinePrimary")
        view.clicked.connect(self._view_tag_contacts)
        layout.addWidget(view, 0, Qt.AlignLeft)
        layout.addStretch(1)
        return page

    def _build_batch_bar(self) -> QFrame:
        bar = QFrame()
        bar.setStyleSheet("QFrame{background:#FFFFFF;border-top:1px solid #E5EAF2;}")
        row = QHBoxLayout(bar)
        row.setContentsMargins(14, 8, 14, 8)
        row.setSpacing(6)
        self.selection_label = QLabel("已选 0 人")
        self.selection_label.setObjectName("Muted")
        row.addWidget(self.selection_label)
        row.addStretch(1)
        for text, slot in [
            ("批量备注", self._batch_remark),
            ("批量加标签", self._batch_tag),
            ("导出 CSV", self._export_csv),
        ]:
            btn = QPushButton(text)
            btn.setObjectName("Secondary")
            btn.clicked.connect(slot)
            row.addWidget(btn)
        return bar

    def _empty_detail(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.addWidget(EmptyState("请选择左侧的群聊或好友", "群列表和通讯录来自真实微信读取与本地数据库"),
                               alignment=Qt.AlignCenter)
        return widget

    # ------------------------------------------------------------------ data
    def refresh(self) -> None:
        self._groups = self.db.groups()
        self._contacts = self.db.contacts()
        counts: dict[str, int] = {}
        for contact in self._contacts:
            for tag in contact.tags:
                counts[tag] = counts.get(tag, 0) + 1
        self._tags = counts
        self.total_label.setText(f"{len(self._groups)} / {len(self._contacts)}")
        self.tag_combo.blockSignals(True)
        current_tag = self.tag_combo.currentData()
        self.tag_combo.clear()
        self.tag_combo.addItem("全部标签", "")
        for tag in sorted(counts):
            self.tag_combo.addItem(f"{tag} ({counts[tag]})", tag)
        idx = self.tag_combo.findData(current_tag)
        self.tag_combo.setCurrentIndex(max(0, idx))
        self.tag_combo.blockSignals(False)
        self._populate_list()

    def _set_view(self, view: str) -> None:
        self._view = view
        for key, btn in [("groups", self.nav_group), ("contacts", self.nav_contact), ("tags", self.nav_tag)]:
            btn.setChecked(key == view)
        self.select_all.setVisible(view == "contacts")
        self.batch_bar.setVisible(view == "contacts")
        self.manage_btn.setVisible(view == "groups")
        self.auto_tag_btn.setVisible(view == "tags")
        self.only_members.setVisible(view == "groups")
        self.min_members.setVisible(view == "groups")
        self.tag_combo.setVisible(view == "contacts")
        self.list_title.setText({"groups": "群聊", "contacts": "好友", "tags": "标签"}[view])
        self.quick_search.setPlaceholderText({"groups": "搜索群名称 / wxid", "contacts": "搜索昵称 / 备注 / wxid", "tags": "搜索标签"}[view])
        self._populate_list()

    def _filtered_rows(self) -> list:
        q1 = self.search.text().strip().lower()
        q2 = self.quick_search.text().strip().lower()
        if self._view == "tags":
            rows = [{"tag": tag, "count": count} for tag, count in sorted(self._tags.items())]
            return [r for r in rows if not q1 and not q2 or q1 in r["tag"].lower() or q2 in r["tag"].lower()]
        if self._view == "groups":
            min_members = self.min_members.value()
            rows = []
            for group in self._groups:
                text = f"{group.name} {group.wxid}".lower()
                if any(q and q not in text for q in (q1, q2)):
                    continue
                if min_members and group.member_count < min_members:
                    continue
                if self.only_members.isChecked() and not group.member_count:
                    continue
                rows.append(group)
            return rows
        rows = []
        tag = self.tag_combo.currentData() or ""
        for contact in self._contacts:
            text = f"{contact.nickname} {contact.remark} {contact.wxid}".lower()
            if any(q and q not in text for q in (q1, q2)):
                continue
            if tag and tag not in contact.tags:
                continue
            rows.append(contact)
        return rows

    def _populate_list(self) -> None:
        if not hasattr(self, "list"):
            return
        selected = self.list.currentItem().data(Qt.UserRole) if self.list.currentItem() else None
        rows = self._filtered_rows()
        self._rows = rows
        self.list.blockSignals(True)
        self.list.clear()
        for row in rows:
            if self._view == "tags":
                item = QListWidgetItem(f"{row['tag']}\n{row['count']} 位联系人")
                item.setData(Qt.UserRole, ("tag", row["tag"]))
                item.setIcon(QIcon(avatar_pixmap("#", 28)))
            elif self._view == "groups":
                short_wxid = (row.wxid or "").removesuffix("@chatroom")
                sub = f"群号 {short_wxid}" if short_wxid else "未绑定群号"
                if row.member_count:
                    sub = f"{row.member_count} 人 · {sub}"
                item = QListWidgetItem(f"{row.name}\n{sub}")
                item.setData(Qt.UserRole, ("group", row.id))
                item.setIcon(QIcon(avatar_pixmap(row.name, 30)))
                item.setToolTip(f"{row.name}\n{row.wxid}\n群成员：{row.member_count}")
            else:
                tags = "  ·  " + "、".join(row.tags) if row.tags else ""
                item = QListWidgetItem(f"{row.display_name}\n{row.wxid}{tags}")
                item.setData(Qt.UserRole, ("contact", row.id))
                item.setIcon(QIcon(avatar_pixmap(row.display_name, 30, row.avatar)))
                item.setToolTip(f"{row.display_name}\n{row.wxid}\n{row.remark}")
            item.setSizeHint(QSize(0, 52))
            self.list.addItem(item)
        self.list.blockSignals(False)
        self.list_count.setText(f"({len(rows)})")
        label = {"groups": "个群聊", "contacts": "位好友", "tags": "个标签"}[self._view]
        self.list_footer.setText(f"共 {len(rows)} {label}")
        self.select_all.blockSignals(True)
        self.select_all.setChecked(False)
        self.select_all.blockSignals(False)
        if rows:
            target = 0
            if selected:
                for i, row in enumerate(rows):
                    if isinstance(row, dict):
                        candidate = ("tag", row.get("tag", ""))
                    else:
                        candidate = ("group" if self._view == "groups" else "contact", row.id)
                    if candidate == selected:
                        target = i
                        break
            self.list.setCurrentRow(target)
        else:
            self.detail_stack.setCurrentIndex(3)
            self.batch_bar.setEnabled(False)

    def _selection_changed(self, current, _previous) -> None:
        if not current:
            self.detail_stack.setCurrentIndex(3)
            return
        data = current.data(Qt.UserRole)
        if not data:
            return
        kind, ident = data
        if kind == "group":
            group = next((g for g in self._groups if g.id == ident), None)
            if group:
                self._show_group(group)
        elif kind == "contact":
            contact = next((c for c in self._contacts if c.id == ident), None)
            if contact:
                self._show_contact(contact)
        elif kind == "tag":
            self._show_tag(ident)

    # ------------------------------------------------------------------ group detail
    def _show_group(self, group) -> None:
        self._current_group = group
        self.group_name.setText(group.name)
        self.group_wxid.setText(f"群 wxid：{group.wxid or '未绑定'}")
        self.group_avatar.set_person(group.name)
        members = self.db.group_members(group.id)
        self.group_summary.setText(
            f"本地群成员记录：{len(members)} 人"
            + (f"  ·  微信缓存人数：{group.member_count}" if group.member_count else "  ·  微信缓存未返回成员人数")
        )
        self.group_announcement.setText("群公告：" + (group.announcement or "未设置"))
        self.detail_stack.setCurrentIndex(0)
        self._refresh_member_grid(members)

    def _refresh_member_grid(self, members) -> None:
        while self.member_grid.count():
            item = self.member_grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self.group_member_count.setText(f"({len(members)})" if members else "")
        if not members:
            self.member_grid.addWidget(
                EmptyState("当前微信版本未返回该群成员数据", "群列表与通讯录同步不受影响；可点击“同步群成员”重试"),
                0, 0, 1, 4,
            )
            return
        for i, (member, contact) in enumerate(members):
            card = QFrame()
            card.setStyleSheet("QFrame{background:#F8FAFD;border:1px solid #E8EDF5;border-radius:4px;}")
            card.setFixedSize(180, 58)
            lay = QHBoxLayout(card)
            lay.setContentsMargins(7, 6, 7, 6)
            lay.setSpacing(7)
            lay.addWidget(AvatarLabel(contact.display_name if contact else "?", 32, contact.avatar if contact else ""))
            col = QVBoxLayout()
            col.setSpacing(1)
            n = QLabel(contact.display_name if contact else member.contact_id)
            n.setStyleSheet("font-size:12px;font-weight:600;")
            n.setMaximumWidth(125)
            n.setToolTip(n.text())
            col.addWidget(n)
            sub = QLabel(contact.wxid if contact else member.role)
            sub.setObjectName("Tiny")
            sub.setMaximumWidth(125)
            sub.setToolTip(sub.text())
            col.addWidget(sub)
            lay.addLayout(col, 1)
            self.member_grid.addWidget(card, i // 3, i % 3)
        self.member_grid.setRowStretch((len(members) + 2) // 3, 1)

    def _sync_group_members(self) -> None:
        group = self._current_group
        if not group:
            return
        sync = getattr(self.service, "sync_group_members", None)
        if not callable(sync):
            QMessageBox.information(self, "同步群成员", "当前服务不支持真实群成员同步")
            return
        result = sync(group.id)
        self.plugin.log("同步群成员", group.name, result.get("message", ""), "成功" if result.get("ok") else "失败")
        if result.get("ok"):
            self._show_group(group)
        else:
            QMessageBox.information(self, "同步结果", str(result.get("message", "未返回群成员数据")))
        self.refresh()

    def _edit_group_announcement(self) -> None:
        group = self._current_group
        if not group:
            return
        text, ok = QInputDialog.getMultiLineText(self, "修改群公告", "公告内容：", group.announcement)
        if not ok:
            return
        result = self.service.set_group_announcement(group.id, text)
        self.plugin.log("修改群公告", group.name, result.get("message", ""), "成功" if result.get("ok") else "失败")
        if result.get("ok"):
            self.refresh()
        else:
            QMessageBox.warning(self, "修改失败", str(result.get("message", "未知错误")))

    def _rename_group(self) -> None:
        group = self._current_group
        if not group:
            return
        name, ok = QInputDialog.getText(self, "修改群名", "新群名：", QLineEdit.EchoMode.Normal, group.name)
        if not ok or not name.strip():
            return
        result = self.service.set_group_name(group.id, name.strip())
        self.plugin.log("修改群名", group.name, result.get("message", ""), "成功" if result.get("ok") else "失败")
        if result.get("ok"):
            self.refresh()
        else:
            QMessageBox.warning(self, "修改失败", str(result.get("message", "未知错误")))

    def _invite_members(self) -> None:
        group = self._current_group
        if not group:
            return
        selected = ContactPickerDialog(self._contacts, self).selected_contacts()
        if not selected:
            return
        if QMessageBox.question(self, "批量邀请", f"邀请 {len(selected)} 人加入「{group.name}」？") != QMessageBox.StandardButton.Yes:
            return
        result = self.service.invite_members(group.id, [c.id for c in selected])
        self.plugin.log("批量邀请", group.name, result.get("message", ""), "成功" if result.get("ok") else "失败")
        if not result.get("ok"):
            QMessageBox.warning(self, "邀请失败", str(result.get("message", "未知错误")))
        self.refresh()

    def _accept_group_invite(self) -> None:
        group = self._current_group
        if not group:
            return
        result = self.service.accept_group_invite(group.id)
        self.plugin.log("接受群邀请", group.name, result.get("message", ""), "成功" if result.get("ok") else "失败")
        if not result.get("ok"):
            QMessageBox.warning(self, "接受失败", str(result.get("message", "未知错误")))
        self.refresh()

    def _manage_group(self) -> None:
        QMessageBox.information(self, "管理群", "在左侧选择群聊后，可在右侧同步群成员、修改群公告、改群名或批量邀请。")

    # ------------------------------------------------------------------ contact detail
    def _show_contact(self, contact) -> None:
        self._current_contact = contact
        self.contact_name.setText(contact.display_name)
        self.contact_sub.setText(contact.nickname if contact.remark else contact.wxid)
        self.contact_avatar.set_person(contact.display_name, contact.avatar)
        self.contact_tags.setText("标签：" + ("、".join(contact.tags) if contact.tags else "无"))
        values = {
            "wxid": contact.wxid, "remark": contact.remark or "—",
            "tags": "、".join(contact.tags) if contact.tags else "—",
            "source": contact.source or "—", "friend_since": contact.friend_since or "—",
            "status": "僵尸粉" if contact.is_zombie else "正常",
        }
        for key, value in values.items():
            self.contact_values[key].setText(str(value))
        self.contact_status.setText("僵尸粉" if contact.is_zombie else "正常")
        self.contact_status.setObjectName("PillDanger" if contact.is_zombie else "PillSuccess")
        self.contact_status.style().unpolish(self.contact_status)
        self.contact_status.style().polish(self.contact_status)
        self.detail_stack.setCurrentIndex(1)
        self._refresh_selection_label()

    def _edit_contact(self) -> None:
        contact = self._current_contact
        if not contact:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("编辑好友")
        form = QVBoxLayout(dialog)
        form.setSpacing(8)
        form.addWidget(QLabel("昵称：" + contact.nickname))
        remark = QLineEdit(contact.remark)
        remark.setPlaceholderText("备注")
        tags = QLineEdit("，".join(contact.tags))
        tags.setPlaceholderText("标签，逗号分隔")
        form.addWidget(QLabel("备注"))
        form.addWidget(remark)
        form.addWidget(QLabel("标签"))
        form.addWidget(tags)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        from app.core.rules import split_keywords
        self.db.upsert_contact(wxid=contact.wxid, nickname=contact.nickname, remark=remark.text().strip(),
                               tags=split_keywords(tags.text()), source=contact.source,
                               friend_since=contact.friend_since)
        self.plugin.log("编辑好友", contact.display_name, "备注/标签更新")
        self.refresh()

    def _send_contact_message(self) -> None:
        contact = self._current_contact
        if not contact:
            return
        text, ok = QInputDialog.getMultiLineText(self, "发消息", f"发送给 {contact.display_name}：")
        if not ok or not text.strip():
            return
        result = self.service.send_text("contact", contact.id, text.strip())
        self.plugin.log("发送消息", contact.display_name, result.get("message", ""), "成功" if result.get("ok") else "失败")
        if not result.get("ok"):
            QMessageBox.warning(self, "发送失败", str(result.get("message", "未知错误")))

    def _copy_wxid(self) -> None:
        if self._current_contact:
            QApplication.clipboard().setText(self._current_contact.wxid)

    # ------------------------------------------------------------------ tag detail
    def _show_tag(self, tag: str) -> None:
        self._current_tag = tag
        self.tag_detail_name.setText(tag)
        self.tag_detail_count.setText(f"{self._tags.get(tag, 0)} 位联系人使用此标签")
        self.detail_stack.setCurrentIndex(2)

    def _view_tag_contacts(self) -> None:
        tag = getattr(self, "_current_tag", "")
        self._set_view("contacts")
        idx = self.tag_combo.findData(tag)
        if idx >= 0:
            self.tag_combo.setCurrentIndex(idx)

    # ------------------------------------------------------------------ sync / batch
    def _sync_groups(self) -> None:
        sync = getattr(self.service, "sync_groups", None)
        if not callable(sync):
            QMessageBox.information(self, "同步群列表", "当前为模拟服务，真实群同步仅在 native 模式可用")
            return
        result = sync()
        self.plugin.log("同步群列表", result.get("message", ""), "成功" if result.get("ok") else "失败")
        if result.get("ok"):
            self.refresh()
        else:
            QMessageBox.warning(self, "同步失败", str(result.get("message", "未知错误")))

    def _sync_contacts(self) -> None:
        sync = getattr(self.service, "sync_contacts", None)
        if not callable(sync):
            QMessageBox.information(self, "同步通讯录", "当前服务不支持真实通讯录同步")
            return
        result = sync()
        self.plugin.log("同步通讯录", f"{result.get('count', 0)} 条", result.get("message", ""), "成功" if result.get("ok") else "失败")
        if result.get("ok"):
            self.refresh()
            QMessageBox.information(self, "同步完成", str(result.get("message", "已同步")))
        else:
            QMessageBox.warning(self, "同步失败", str(result.get("message", "未知错误")))

    def _clear_filters(self) -> None:
        self.search.clear()
        self.quick_search.clear()
        self.min_members.setValue(0)
        self.only_members.setChecked(False)
        self.tag_combo.setCurrentIndex(0)

    def _select_all(self, checked: bool) -> None:
        if self._view != "contacts":
            return
        self.list.clearSelection()
        if checked:
            self.list.selectAll()

    def _selected_contacts(self) -> list:
        out = []
        for item in self.list.selectedItems():
            data = item.data(Qt.UserRole)
            if data and data[0] == "contact":
                contact = next((c for c in self._contacts if c.id == data[1]), None)
                if contact:
                    out.append(contact)
        if not out and self._current_contact:
            out = [self._current_contact]
        return out

    def _refresh_selection_label(self) -> None:
        if hasattr(self, "selection_label"):
            self.selection_label.setText(f"已选 {len(self._selected_contacts())} 人")

    def _batch_remark(self) -> None:
        selected = self._selected_contacts()
        if not selected:
            QMessageBox.information(self, "批量备注", "先在右侧列表选择联系人")
            return
        from app.core.rules import render_template
        template, ok = QInputDialog.getText(self, "批量备注", "备注模板（支持 [当前备注] {nickname} {remark}）：",
                                            QLineEdit.EchoMode.Normal, "[当前备注]")
        if not ok or not template.strip():
            return
        changed = 0
        for contact in selected:
            remark = render_template(template, {"nickname": contact.nickname, "remark": contact.remark})
            if self.service.set_remark(contact.id, remark).get("ok"):
                changed += 1
        self.plugin.log("批量备注", f"{changed} 人", template)
        self.refresh()

    def _batch_tag(self) -> None:
        selected = self._selected_contacts()
        if not selected:
            QMessageBox.information(self, "批量加标签", "先在右侧列表选择联系人")
            return
        tag, ok = QInputDialog.getText(self, "批量加标签", "标签名：")
        if not ok or not tag.strip():
            return
        tag = tag.strip()
        for contact in selected:
            tags = list(dict.fromkeys([*contact.tags, tag]))
            self.db.upsert_contact(wxid=contact.wxid, nickname=contact.nickname, remark=contact.remark,
                                   tags=tags, source=contact.source, friend_since=contact.friend_since)
        self.plugin.log("批量加标签", f"{len(selected)} 人", tag)
        self.refresh()

    def _export_csv(self) -> None:
        rows = self._selected_contacts() or [c for c in self._contacts if c in self._rows]
        path, _ = QFileDialog.getSaveFileName(self, "导出通讯录", "contacts.csv", "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle)
            writer.writerow(["昵称", "备注", "wxid", "标签", "来源", "成为好友", "状态"])
            for contact in rows:
                writer.writerow([contact.nickname, contact.remark, contact.wxid, "、".join(contact.tags),
                                 contact.source, contact.friend_since, "僵尸粉" if contact.is_zombie else "正常"])
        self.plugin.log("导出通讯录", f"{len(rows)} 行", path)

    # ------------------------------------------------------------------ auto tags
    def _open_auto_tag_dialog(self) -> None:
        dialog = AutoTagDialog(self.plugin, self)
        dialog.exec()
        self.refresh()


class ContactPickerDialog(QDialog):
    def __init__(self, contacts, parent=None):
        super().__init__(parent)
        self.setWindowTitle("选择联系人")
        self.resize(520, 620)
        self._contacts = contacts
        layout = QVBoxLayout(self)
        search = SearchBox("搜索昵称 / 备注 / wxid")
        search.textChanged.connect(self._filter)
        layout.addWidget(search)
        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        layout.addWidget(self.list, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._populate(contacts)
        self._search = search
        search.textChanged.connect(self._filter)

    def _populate(self, contacts) -> None:
        self.list.clear()
        for contact in contacts:
            item = QListWidgetItem(f"{contact.display_name}  [{contact.wxid}]")
            item.setData(Qt.UserRole, contact)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Unchecked)
            self.list.addItem(item)

    def _filter(self, text: str) -> None:
        q = text.strip().lower()
        self._populate([c for c in self._contacts if not q or q in f"{c.nickname} {c.remark} {c.wxid}".lower()])

    def selected_contacts(self) -> list:
        out = []
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item.checkState() == Qt.Checked:
                out.append(item.data(Qt.UserRole))
        return out


class AutoTagDialog(QDialog):
    def __init__(self, plugin, parent=None):
        super().__init__(parent)
        self.plugin = plugin
        self.setWindowTitle("自动标签规则")
        self.resize(650, 520)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        settings = plugin.config.setdefault("settings", {})
        self.enabled = QCheckBox("启用自动打标签")
        self.enabled.setChecked(bool(settings.get("auto_tag", True)))
        layout.addWidget(self.enabled)
        form = QHBoxLayout()
        form.addWidget(QLabel("备注模板"))
        self.template = QLineEdit(str(settings.get("remark_template", "[当前备注]")))
        form.addWidget(self.template, 1)
        layout.addLayout(form)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["关键词", "标签"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        add_row = QHBoxLayout()
        self.kw = QLineEdit()
        self.kw.setPlaceholderText("关键词，逗号分隔")
        self.tag = QLineEdit()
        self.tag.setPlaceholderText("标签名")
        add = QPushButton("添加规则")
        add.setObjectName("Primary")
        add.clicked.connect(self._add)
        delete = QPushButton("删除规则")
        delete.setObjectName("Danger")
        delete.clicked.connect(self._delete)
        add_row.addWidget(self.kw, 1)
        add_row.addWidget(self.tag)
        add_row.addWidget(add)
        add_row.addWidget(delete)
        layout.addLayout(add_row)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._refresh()

    def _rules(self) -> list[dict]:
        return list(self.plugin.config.get("settings", {}).get("auto_tag_rules", []))

    def _refresh(self) -> None:
        rules = self._rules()
        self.table.setRowCount(len(rules))
        for i, rule in enumerate(rules):
            keywords = rule.get("keywords") or [rule.get("keyword", "")]
            self.table.setItem(i, 0, QTableWidgetItem("，".join(str(x) for x in keywords if x)))
            self.table.setItem(i, 1, QTableWidgetItem(rule.get("tag", "")))

    def _add(self) -> None:
        from app.core.rules import split_keywords
        keywords = split_keywords(self.kw.text())
        tag = self.tag.text().strip()
        if not keywords or not tag:
            return
        rules = self._rules()
        rules.append({"keywords": keywords, "tag": tag, "match_mode": "contains"})
        self.plugin.config.setdefault("settings", {})["auto_tag_rules"] = rules
        self.plugin.save_config(self.plugin.config)
        self.kw.clear()
        self.tag.clear()
        self._refresh()

    def _delete(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            return
        rules = self._rules()
        if 0 <= row < len(rules):
            rules.pop(row)
        self.plugin.config.setdefault("settings", {})["auto_tag_rules"] = rules
        self.plugin.save_config(self.plugin.config)
        self._refresh()

    def _save(self) -> None:
        settings = self.plugin.config.setdefault("settings", {})
        settings["auto_tag"] = self.enabled.isChecked()
        settings["remark_template"] = self.template.text().strip()
        self.plugin.save_config(self.plugin.config)
        self.accept()
