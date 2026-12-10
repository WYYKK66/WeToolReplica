"""Configurable auto-reply bot page."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QTextEdit, QWidget,
)

from app.core.rules import split_keywords
from app.ui.forms import SettingsForm
from app.ui.pages.base import PageBase
from app.ui.widgets import Card


class BotPage(PageBase):
    def __init__(self, plugin, parent: QWidget | None = None):
        super().__init__(plugin, parent)
        self._build_settings()
        self._build_rules()
        self._build_test()
        self.add_log_card()

    def _build_settings(self) -> None:
        schema = self.plugin.manifest.get("settings_schema", [])
        if not schema:
            return
        card = Card("机器人设置")
        self.form = SettingsForm(schema, self.plugin.config.get("settings", {}))
        card.add(self.form)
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
        cfg["settings"] = self.form.values_dict()
        self.plugin.save_config(cfg)

    def _rules(self) -> list[dict]:
        return list(self.plugin.config.get("rules", []))

    def _build_rules(self) -> None:
        card = Card("关键词回复", "按顺序匹配，命中第一条即回复")
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["关键词", "回复内容"])
        self.table.horizontalHeader().setStretchLastSection(True)
        card.add(self.table)
        row = QHBoxLayout()
        self.kw = QLineEdit()
        self.kw.setPlaceholderText("关键词，逗号分隔")
        self.reply = QLineEdit()
        self.reply.setPlaceholderText("回复内容")
        add = QPushButton("添加")
        add.setObjectName("Primary")
        add.clicked.connect(self._add_rule)
        delete = QPushButton("删除选中")
        delete.setObjectName("Danger")
        delete.clicked.connect(self._delete_rule)
        row.addWidget(self.kw, 1)
        row.addWidget(self.reply, 2)
        row.addWidget(add)
        row.addWidget(delete)
        card.add_layout(row)
        self.root.addWidget(card)
        self._refresh_rules()

    def _refresh_rules(self) -> None:
        rules = self._rules()
        self.table.setRowCount(len(rules))
        for i, rule in enumerate(rules):
            self.table.setItem(i, 0, QTableWidgetItem("，".join(rule.get("keywords", []))))
            self.table.setItem(i, 1, QTableWidgetItem(rule.get("action_text", "")))

    def _add_rule(self) -> None:
        kws = split_keywords(self.kw.text())
        reply = self.reply.text().strip()
        if not kws or not reply:
            return
        from app.plugins.common import rule
        cfg = self.plugin.config
        cfg.setdefault("rules", []).append(
            rule("private_message", "关键词回复", "回复消息", kws, text=reply)
        )
        self.plugin.save_config(cfg)
        self.kw.clear()
        self.reply.clear()
        self._refresh_rules()

    def _delete_rule(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            return
        cfg = self.plugin.config
        rules = list(cfg.get("rules", []))
        if 0 <= row < len(rules):
            rules.pop(row)
            cfg["rules"] = rules
            self.plugin.save_config(cfg)
            self._refresh_rules()

    def _build_test(self) -> None:
        card = Card("测试控制台")
        row = QHBoxLayout()
        self.test_input = QLineEdit()
        self.test_input.setPlaceholderText("输入一条消息测试匹配")
        test = QPushButton("测试")
        test.setObjectName("Secondary")
        test.clicked.connect(self._test)
        row.addWidget(self.test_input, 1)
        row.addWidget(test)
        card.add_layout(row)
        self.test_output = QTextEdit()
        self.test_output.setReadOnly(True)
        self.test_output.setFixedHeight(64)
        card.add(self.test_output)
        self.root.addWidget(card)

    def _test(self) -> None:
        text = self.test_input.text()
        for rule in self._rules():
            if any(k and k in text for k in rule.get("keywords", [])):
                self.test_output.setPlainText(f"命中关键词：{rule.get('keywords')}\n回复：{rule.get('action_text')}")
                return
        self.test_output.setPlainText("未命中关键词，使用默认回复：" + str(self.plugin.config.get("settings", {}).get("default_reply", "")))
