"""Generic rule-automation page used by moderation, welcome and reply plugins."""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
    QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget,
)

from app.core.rules import Rule, split_keywords
from app.ui.forms import SettingsForm
from app.ui.pages.base import PageBase
from app.ui.widgets import Card, RuleTable


EVENTS = [
    ("group_message", "群消息"), ("private_message", "好友消息"), ("friend_request", "好友请求"),
    ("friend_added", "新好友"), ("member_joined", "新人入群"), ("member_left", "成员退群"),
    ("group_invite", "群邀请"), ("room_name_changed", "群名变更"),
]
MODES = [("contains", "包含关键词"), ("exact", "精确匹配"), ("prefix", "前缀匹配"),
         ("regex", "正则表达式"), ("none", "不限")]


class RulePage(PageBase):
    def __init__(self, plugin, parent: QWidget | None = None):
        self._editing_id: str | None = None
        super().__init__(plugin, parent)
        self._build_settings()
        self._build_rules()
        self.add_log_card()

    # ----------------------------------------------------------------- settings
    def _build_settings(self) -> None:
        schema = self.plugin.manifest.get("settings_schema", [])
        if not schema:
            return
        card = Card("插件设置", "参数保存后立即生效")
        self.settings_form = SettingsForm(schema, self.plugin.config.get("settings", {}))
        card.add(self.settings_form)
        row = QHBoxLayout()
        row.addStretch(1)
        save = QPushButton("保存设置")
        save.setObjectName("Secondary")
        save.clicked.connect(self._save_settings)
        row.addWidget(save)
        card.add_layout(row)
        self.root.addWidget(card)

    def _save_settings(self) -> None:
        cfg = self.plugin.config
        cfg["settings"] = self.settings_form.values_dict()
        self.plugin.save_config(cfg)
        QMessageBox.information(self, "已保存", "插件设置已保存")

    # -------------------------------------------------------------------- rules
    def _build_rules(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(12)

        left = Card("自动化规则", "命中条件后按顺序执行动作")
        self.table = RuleTable()
        self.table.itemSelectionChanged.connect(self._load_selected)
        left.add(self.table)
        btns = QHBoxLayout()
        new_btn = QPushButton("新建规则")
        new_btn.setObjectName("Primary")
        new_btn.clicked.connect(self._new_rule)
        del_btn = QPushButton("删除")
        del_btn.setObjectName("Danger")
        del_btn.clicked.connect(self._delete_rule)
        btns.addWidget(new_btn)
        btns.addWidget(del_btn)
        btns.addStretch(1)
        left.add_layout(btns)
        row.addWidget(left, 3)

        right = Card("规则编辑")
        form = QFormLayout()
        form.setSpacing(8)
        self.name_edit = QLineEdit()
        self.event_combo = QComboBox()
        for key, label in EVENTS:
            self.event_combo.addItem(label, key)
        self.mode_combo = QComboBox()
        for key, label in MODES:
            self.mode_combo.addItem(label, key)
        self.keywords_edit = QLineEdit()
        self.keywords_edit.setPlaceholderText("多个关键词用逗号分隔")
        self.msg_types_edit = QLineEdit()
        self.msg_types_edit.setPlaceholderText("text,link,card,miniprogram,video,file，留空=全部")
        self.action_combo = QComboBox()
        actions = self.plugin.manifest.get("actions") or ["记录日志"]
        for action in actions:
            self.action_combo.addItem(action)
        self.scope_edit = QLineEdit()
        self.scope_edit.setPlaceholderText("群/好友名称或ID，逗号分隔，留空=全部")
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("回复/警告内容，支持 [@新人]、{nickname}、{group}、[当前备注] 等变量")
        self.text_edit.setFixedHeight(86)
        form.addRow("规则名称", self.name_edit)
        form.addRow("触发事件", self.event_combo)
        form.addRow("匹配方式", self.mode_combo)
        form.addRow("关键词", self.keywords_edit)
        form.addRow("消息类型", self.msg_types_edit)
        form.addRow("执行动作", self.action_combo)
        form.addRow("生效范围", self.scope_edit)
        form.addRow("动作内容", self.text_edit)
        right.add_layout(form)
        save = QPushButton("保存规则")
        save.setObjectName("Primary")
        save.clicked.connect(self._save_rule)
        right.add(save)
        row.addWidget(right, 2)
        self.root.addLayout(row, 1)
        self.refresh_rules()

    def _resolve_scope(self, text: str) -> list[str]:
        if not text.strip():
            return []
        groups = {g.name: g.id for g in self.db.groups()} | {g.id: g.id for g in self.db.groups()}
        contacts = {c.display_name: c.id for c in self.db.contacts()} | {c.id: c.id for c in self.db.contacts()}
        out = []
        for token in split_keywords(text):
            if token in groups:
                out.append(groups[token])
            elif token in contacts:
                out.append(contacts[token])
            else:
                out.append(token)
        return out

    def refresh_rules(self) -> None:
        self.table.set_rules(self.plugin.rules)

    def _new_rule(self) -> None:
        self._editing_id = None
        self.table.clearSelection()
        self.name_edit.clear()
        self.keywords_edit.clear()
        self.msg_types_edit.clear()
        self.scope_edit.clear()
        self.text_edit.clear()
        if self.event_combo.count():
            self.event_combo.setCurrentIndex(0)
        self.mode_combo.setCurrentIndex(0)
        self.action_combo.setCurrentIndex(0)

    def _load_selected(self) -> None:
        rid = self.table.selected_rule_id()
        if not rid:
            return
        rule = next((r for r in self.plugin.rules if r.id == rid), None)
        if not rule:
            return
        self._editing_id = rule.id
        self.name_edit.setText(rule.name)
        idx = self.event_combo.findData(rule.event)
        self.event_combo.setCurrentIndex(idx if idx >= 0 else 0)
        idx = self.mode_combo.findData(rule.match_mode)
        self.mode_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.keywords_edit.setText("，".join(rule.keywords))
        self.msg_types_edit.setText(",".join(rule.msg_types))
        idx = self.action_combo.findText(rule.action)
        self.action_combo.setCurrentIndex(idx if idx >= 0 else 0)
        groups = {g.id: g.name for g in self.db.groups()}
        contacts = {c.id: c.display_name for c in self.db.contacts()}
        self.scope_edit.setText("，".join(groups.get(x, contacts.get(x, x)) for x in rule.scope))
        self.text_edit.setPlainText(rule.action_text)

    def _save_rule(self) -> None:
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "缺少名称", "请填写规则名称")
            return
        rule = Rule(
            id=self._editing_id or Rule().id,
            name=self.name_edit.text().strip(),
            enabled=True,
            event=self.event_combo.currentData(),
            match_mode=self.mode_combo.currentData(),
            keywords=split_keywords(self.keywords_edit.text()),
            msg_types=split_keywords(self.msg_types_edit.text()),
            action=self.action_combo.currentText(),
            action_text=self.text_edit.toPlainText(),
            scope=self._resolve_scope(self.scope_edit.text()),
        )
        rules = self.plugin.rules
        if self._editing_id:
            rules = [rule if r.id == self._editing_id else r for r in rules]
        else:
            rules.append(rule)
        self.plugin.save_rules(rules)
        self._editing_id = rule.id
        self.refresh_rules()
        self.plugin.log("保存规则", rule.name, rule.action)

    def _delete_rule(self) -> None:
        rid = self.table.selected_rule_id()
        if not rid:
            return
        self.plugin.save_rules([r for r in self.plugin.rules if r.id != rid])
        self._new_rule()
        self.refresh_rules()
