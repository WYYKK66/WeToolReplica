"""客服工作台: original three-column conversation console."""
from __future__ import annotations

from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QFileDialog, QFrame, QHBoxLayout, QInputDialog, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMessageBox, QPushButton, QScrollArea,
    QSizePolicy, QSplitter, QStackedWidget, QTextEdit, QToolButton, QVBoxLayout, QWidget,
)

from app.ui.pages.base import PageBase
from app.ui.widgets import AvatarLabel, EmptyState, SearchBox, avatar_pixmap


class ChatEditor(QTextEdit):
    send_requested = Signal()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not (event.modifiers() & Qt.ShiftModifier):
            self.send_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)


class ChatPage(PageBase):
    def __init__(self, plugin, parent: QWidget | None = None):
        super().__init__(plugin, parent, show_header=False)
        self._current: tuple[str, str] | None = None
        self._build()
        self.service.event_received.connect(self._on_service_event)
        self.refresh()

    def _build(self) -> None:
        root = QHBoxLayout()
        root.setContentsMargins(10, 10, 10, 10)
        root.setSpacing(8)

        left = QFrame()
        left.setObjectName("ChatSidebar")
        left.setFixedWidth(262)
        self.chat_sidebar = left
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(0)
        self.summary_btn = QPushButton("≡  收起微信号列表")
        self.summary_btn.setObjectName("ChatSidebarHeader")
        self.summary_btn.setFixedHeight(40)
        self.summary_btn.setCursor(Qt.PointingHandCursor)
        self.summary_btn.clicked.connect(self._toggle_sidebar)
        ll.addWidget(self.summary_btn)
        self.chat_search_wrap = QWidget()
        sw = QHBoxLayout(self.chat_search_wrap)
        sw.setContentsMargins(10, 8, 10, 8)
        sw.setSpacing(5)
        self.search = SearchBox("查找用户 / 群")
        self.search.textChanged.connect(self.refresh)
        sw.addWidget(self.search, 1)
        clear = QPushButton("清空")
        clear.setObjectName("Ghost")
        clear.clicked.connect(lambda: self.search.clear())
        sw.addWidget(clear)
        ll.addWidget(self.chat_search_wrap)
        self.conv_list = QListWidget()
        self.conv_list.setIconSize(QSize(30, 30))
        self.conv_list.currentItemChanged.connect(self._conversation_changed)
        ll.addWidget(self.conv_list, 1)
        self.chat_foot = QLabel("真实微信会话 · 仅显示本地已缓存记录")
        self.chat_foot.setObjectName("Tiny")
        self.chat_foot.setContentsMargins(12, 4, 12, 8)
        ll.addWidget(self.chat_foot)
        root.addWidget(left)

        middle = QFrame()
        middle.setObjectName("ChatPanel")
        ml = QVBoxLayout(middle)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(0)
        top = QWidget()
        tl = QHBoxLayout(top)
        tl.setContentsMargins(14, 8, 10, 8)
        self.chat_title = QLabel("消息汇总")
        self.chat_title.setObjectName("PanelTitle")
        tl.addWidget(self.chat_title)
        self.chat_sub = QLabel("")
        self.chat_sub.setObjectName("Muted")
        tl.addWidget(self.chat_sub)
        tl.addStretch(1)
        for text, slot in [
            ("加好友", self._add_friend),
            ("移出群", self._remove_from_group),
            ("群公告", self._edit_announcement),
            ("名片", self._send_card),
        ]:
            btn = QPushButton(text)
            btn.setObjectName("Ghost")
            btn.clicked.connect(slot)
            tl.addWidget(btn)
        ml.addWidget(top)
        divider = QFrame()
        divider.setObjectName("Divider")
        divider.setFixedHeight(1)
        ml.addWidget(divider)
        self.message_scroll = QScrollArea()
        self.message_scroll.setWidgetResizable(True)
        self.message_host = QWidget()
        self.message_layout = QVBoxLayout(self.message_host)
        self.message_layout.setContentsMargins(18, 14, 18, 10)
        self.message_layout.setSpacing(9)
        self.message_layout.addStretch(1)
        self.message_scroll.setWidget(self.message_host)
        ml.addWidget(self.message_scroll, 1)
        composer = QFrame()
        composer.setStyleSheet("QFrame{background:#FFFFFF;border-top:1px solid #E5EAF2;}")
        cl = QVBoxLayout(composer)
        cl.setContentsMargins(10, 5, 10, 8)
        cl.setSpacing(4)
        tools = QHBoxLayout()
        tools.setSpacing(2)
        emoji = QToolButton()
        emoji.setText("☺")
        emoji.setObjectName("IconButton")
        pic = QToolButton()
        pic.setText("▧")
        pic.setObjectName("IconButton")
        tools.addWidget(emoji)
        tools.addWidget(pic)
        tools.addStretch(1)
        cl.addLayout(tools)
        input_row = QHBoxLayout()
        input_row.setSpacing(8)
        self.send_edit = ChatEditor()
        self.send_edit.setObjectName("MessageEditor")
        self.send_edit.setPlaceholderText("输入消息，Enter 发送，Shift+Enter 换行")
        self.send_edit.setFixedHeight(74)
        self.send_edit.send_requested.connect(self._send)
        input_row.addWidget(self.send_edit, 1)
        send = QPushButton("发送")
        send.setObjectName("Primary")
        send.setFixedSize(78, 36)
        send.clicked.connect(self._send)
        input_row.addWidget(send)
        cl.addLayout(input_row)
        ml.addWidget(composer)
        root.addWidget(middle, 1)

        right = QFrame()
        right.setObjectName("QuickPanel")
        right.setFixedWidth(356)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)
        tabs = QWidget()
        tab_lay = QHBoxLayout(tabs)
        tab_lay.setContentsMargins(12, 2, 12, 0)
        tab_lay.setSpacing(2)
        self.quick_group = QButtonGroup(self)
        self.quick_group.setExclusive(True)
        for i, text in enumerate(["快捷回复", "智能回复"]):
            btn = QPushButton(text)
            btn.setObjectName("QuickTab")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _=False, index=i: self._right_tab(index))
            self.quick_group.addButton(btn, i)
            tab_lay.addWidget(btn)
        tab_lay.addStretch(1)
        rl.addWidget(tabs)
        divider2 = QFrame()
        divider2.setObjectName("Divider")
        divider2.setFixedHeight(1)
        rl.addWidget(divider2)
        self.right_stack = QStackedWidget()
        self.right_stack.addWidget(self._build_quick_page())
        self.right_stack.addWidget(self._build_smart_page())
        rl.addWidget(self.right_stack, 1)
        self.quick_group.button(0).setChecked(True)
        root.addWidget(right)
        self.root.addLayout(root, 1)

    def _build_quick_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(7)
        head = QHBoxLayout()
        title = QLabel("快捷回复列表")
        title.setObjectName("SectionTitle")
        head.addWidget(title)
        count = QLabel("(0)")
        count.setObjectName("PanelCount")
        self.quick_count = count
        head.addWidget(count)
        head.addStretch(1)
        layout.addLayout(head)
        self.quick_search = SearchBox("搜索快捷回复")
        self.quick_search.textChanged.connect(self._filter_quick)
        layout.addWidget(self.quick_search)
        self.quick_list = QListWidget()
        self.quick_list.itemClicked.connect(self._use_quick)
        layout.addWidget(self.quick_list, 1)
        self.quick_edit = QLineEdit()
        self.quick_edit.setPlaceholderText("新增快捷回复")
        self.quick_edit.returnPressed.connect(self._add_quick)
        layout.addWidget(self.quick_edit)
        add = QPushButton("＋ 新建一条")
        add.setObjectName("OutlinePrimary")
        add.clicked.connect(self._add_quick)
        layout.addWidget(add)
        return page

    def _build_smart_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        title = QLabel("智能回复")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)
        hint = QLabel("配置关键词提醒和机器人回复；命中后将在客服消息中高亮。")
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addWidget(QLabel("提醒关键词"))
        self.alert_edit = QLineEdit("，".join(self._settings_list("alert_keywords")))
        self.alert_edit.setPlaceholderText("逗号分隔")
        layout.addWidget(self.alert_edit)
        save = QPushButton("保存关键词")
        save.setObjectName("Secondary")
        save.clicked.connect(self._save_alert)
        layout.addWidget(save)
        layout.addStretch(1)
        return page

    def _right_tab(self, index: int) -> None:
        self.right_stack.setCurrentIndex(index)

    # ------------------------------------------------------------------ data
    def refresh(self) -> None:
        selected = self.conv_list.currentItem().data(Qt.UserRole) if self.conv_list.currentItem() else None
        self.conv_list.blockSignals(True)
        self.conv_list.clear()
        conversations = self.db.recent_conversations()
        if not conversations:
            # 没有消息缓存时，用真实同步的群/联系人填充会话列，避免客服页空白。
            conversations = [
                {"type": "group", "id": group.wxid, "name": group.name, "count": 0}
                for group in self.db.groups()[:60] if group.wxid
            ]
            conversations += [
                {"type": "contact", "id": contact.wxid, "name": contact.display_name, "count": 0}
                for contact in self.db.contacts()[:60] if contact.wxid
            ]
        query = self.search.text().strip().lower()
        if query:
            conversations = [
                conv for conv in conversations
                if query in (conv["name"] or "").lower() or query in conv["id"].lower()
            ]
        if not conversations:
            empty_text = "没有匹配的会话" if query else "暂无会话\n同步微信后显示本地缓存会话"
            item = QListWidgetItem(empty_text)
            item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
            item.setSizeHint(QSize(0, 52))
            self.conv_list.addItem(item)
        else:
            for conv in conversations:
                label = conv["name"] or conv["id"]
                prefix = "群" if conv["type"] == "group" else "友"
                item = QListWidgetItem(f"{prefix} · {label}\n{conv['count']} 条消息")
                item.setData(Qt.UserRole, (conv["type"], conv["id"]))
                item.setIcon(QIcon(avatar_pixmap(label, 30)))
                item.setSizeHint(QSize(0, 52))
                self.conv_list.addItem(item)
        self.conv_list.blockSignals(False)
        if selected:
            for i in range(self.conv_list.count()):
                if self.conv_list.item(i).data(Qt.UserRole) == selected:
                    self.conv_list.setCurrentRow(i)
                    break
        elif conversations:
            self.conv_list.setCurrentRow(0)
        self._refresh_quick()

    def _on_service_event(self, event: dict) -> None:
        if event.get("type") == "native_event":
            self.refresh()

    def _toggle_sidebar(self) -> None:
        collapsed = self.chat_sidebar.width() <= 70
        if collapsed:
            self.chat_sidebar.setFixedWidth(262)
            self.chat_search_wrap.show()
            self.conv_list.show()
            self.chat_foot.show()
            self.summary_btn.setText("≡  收起微信号列表")
        else:
            self.chat_sidebar.setFixedWidth(58)
            self.chat_search_wrap.hide()
            self.conv_list.hide()
            self.chat_foot.hide()
            self.summary_btn.setText("≡")
        self.summary_btn.setToolTip("展开微信号列表" if not collapsed else "收起微信号列表")

    def _conversation_changed(self, current, _previous) -> None:
        if current:
            data = current.data(Qt.UserRole)
            if data:
                self._current = tuple(data)
                self.load_conversation(*self._current)

    def load_conversation(self, conv_type: str, conv_id: str) -> None:
        while self.message_layout.count():
            item = self.message_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        rows = list(reversed(self.db.messages(conv_type, conv_id, limit=200)))
        if not rows:
            self.message_layout.addWidget(
                EmptyState("暂无消息记录", "本地只展示已缓存的消息；真实发送仍会走微信桥接"),
                alignment=Qt.AlignCenter,
            )
        else:
            for message in rows:
                self._add_bubble(message)
        self.message_layout.addStretch(1)
        self.message_scroll.verticalScrollBar().setValue(self.message_scroll.verticalScrollBar().maximum())
        label = "群聊" if conv_type == "group" else "好友"
        name = ""
        if conv_type == "group":
            group = next((g for g in self.db.groups() if g.wxid == conv_id), None)
            name = group.name if group else ""
        else:
            contact = self.db.contact_by_wxid(conv_id)
            name = contact.display_name if contact else ""
        self.chat_title.setText(f"{label} · {name or conv_id}")
        self.chat_sub.setText(f"{len(rows)} 条缓存消息" if rows else "暂无缓存消息")

    def _add_bubble(self, message) -> None:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        out = message.direction == "out"
        bubble = QFrame()
        bubble.setObjectName("BubbleOut" if out else "BubbleIn")
        bubble.setMaximumWidth(620)
        bl = QVBoxLayout(bubble)
        bl.setContentsMargins(10, 7, 10, 5)
        bl.setSpacing(2)
        text = QLabel(message.content if message.msg_type == "text" else f"[{message.msg_type}] {message.content}")
        text.setObjectName("BubbleText")
        text.setWordWrap(True)
        text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        bl.addWidget(text)
        time = QLabel((message.created_at or "")[11:16])
        time.setObjectName("BubbleTime")
        time.setAlignment(Qt.AlignRight)
        bl.addWidget(time)
        if out:
            row.addStretch(1)
            row.addWidget(bubble)
        else:
            row.addWidget(bubble)
            row.addStretch(1)
        self.message_layout.addLayout(row)

    # ------------------------------------------------------------------ sending
    def _send(self) -> None:
        if not self._current:
            QMessageBox.information(self, "发送消息", "先在左侧选择一个会话")
            return
        text = self.send_edit.toPlainText().strip()
        if not text:
            return
        result = self.service.send_text(self._current[0], self._current[1], text, "text")
        if result.get("ok"):
            self.send_edit.clear()
            self.plugin.log("发送消息", self._current[1], text[:60])
            self.load_conversation(*self._current)
        else:
            QMessageBox.warning(self, "发送失败", str(result.get("message", "未知错误")))

    def _current_contact(self):
        if not self._current or self._current[0] != "contact":
            return None
        return self.db.contact(self._current[1])

    def _add_friend(self) -> None:
        contact = self._current_contact()
        if not contact:
            QMessageBox.information(self, "添加好友", "先选择一个好友会话")
            return
        result = self.service.add_friend_request(contact.id, "你好，我是通过群聊添加你的")
        self.plugin.log("添加好友", contact.display_name, result.get("message", ""))

    def _remove_from_group(self) -> None:
        if not self._current or self._current[0] != "group":
            QMessageBox.information(self, "移出群聊", "先选择一个群会话")
            return
        members = [c for _, c in self.db.group_members(self._current[1]) if c]
        if not members:
            QMessageBox.information(self, "移出群聊", "当前微信版本未返回该群成员数据")
            return
        names = [c.display_name for c in members]
        name, ok = QInputDialog.getItem(self, "移出群聊", "选择成员：", names, 0, False)
        if not ok:
            return
        contact = members[names.index(name)]
        result = self.service.remove_member(self._current[1], contact.id)
        self.plugin.log("移出群聊", contact.display_name, result.get("message", ""))

    def _edit_announcement(self) -> None:
        if not self._current or self._current[0] != "group":
            QMessageBox.information(self, "修改群公告", "先选择一个群会话")
            return
        group = self.db.group(self._current[1])
        if not group:
            return
        text, ok = QInputDialog.getMultiLineText(self, "修改群公告", "公告内容：", group.announcement)
        if not ok:
            return
        result = self.service.set_group_announcement(group.id, text)
        if result.get("ok"):
            self.plugin.log("修改群公告", group.name, text[:80])
        else:
            QMessageBox.warning(self, "修改公告失败", str(result.get("message", "未知错误")))

    def _send_card(self) -> None:
        if not self._current:
            return
        wxid, ok = QInputDialog.getText(self, "发送名片", "名片 wxid：")
        if not ok or not wxid.strip():
            return
        nickname, ok = QInputDialog.getText(self, "发送名片", "名片昵称（可留空）：")
        if not ok:
            return
        result = self.service.send_text(self._current[0], self._current[1],
                                       wxid.strip() + "|" + nickname.strip(), "card")
        if result.get("ok"):
            self.plugin.log("发送名片", self._current[1], wxid.strip())
        else:
            QMessageBox.warning(self, "发送名片失败", str(result.get("message", "未知错误")))

    # ------------------------------------------------------------------ quick replies
    def _settings(self) -> dict:
        return dict(self.plugin.config.get("settings", {}))

    def _quick_items(self) -> list:
        return list(self._settings().get("quick_replies", []))

    def _settings_list(self, key: str) -> list:
        value = self._settings().get(key, [])
        return value if isinstance(value, list) else str(value).split(",")

    def _refresh_quick(self) -> None:
        if not hasattr(self, "quick_list"):
            return
        self.quick_list.clear()
        items = self._quick_items()
        for quick in items:
            title = str(quick.get("title", "")) if isinstance(quick, dict) else "快捷"
            content = str(quick.get("content", "")) if isinstance(quick, dict) else str(quick)
            item = QListWidgetItem(f"{title}\n{content}")
            item.setData(Qt.UserRole, content)
            item.setToolTip(content)
            self.quick_list.addItem(item)
        if hasattr(self, "quick_count"):
            self.quick_count.setText(f"({len(items)})")

    def _filter_quick(self, text: str) -> None:
        q = text.strip().lower()
        for i in range(self.quick_list.count()):
            item = self.quick_list.item(i)
            item.setHidden(bool(q and q not in item.text().lower()))

    def _use_quick(self, item) -> None:
        self.send_edit.setPlainText(str(item.data(Qt.UserRole)))

    def _add_quick(self) -> None:
        text = self.quick_edit.text().strip()
        if not text:
            return
        cfg = self.plugin.config
        settings = cfg.setdefault("settings", {})
        settings.setdefault("quick_replies", []).append({"title": "快捷", "content": text})
        self.plugin.save_config(cfg)
        self.quick_edit.clear()
        self._refresh_quick()

    def _save_alert(self) -> None:
        from app.core.rules import split_keywords
        cfg = self.plugin.config
        cfg.setdefault("settings", {})["alert_keywords"] = split_keywords(self.alert_edit.text())
        self.plugin.save_config(cfg)
