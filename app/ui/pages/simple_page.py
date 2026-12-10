"""Fallback page for plugins without a dedicated UI."""
from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget

from app.ui.forms import SettingsForm
from app.ui.pages.base import PageBase
from app.ui.widgets import Card


class SimplePage(PageBase):
    def __init__(self, plugin, parent: QWidget | None = None):
        super().__init__(plugin, parent)
        card = Card(self.plugin.name, self.plugin.description)
        card.add(QLabel("该插件由通用配置驱动。修改参数后保存并启动插件即可。"))
        schema = self.plugin.manifest.get("settings_schema", [])
        if schema:
            self.form = SettingsForm(schema, self.plugin.config.get("settings", {}))
            card.add(self.form)
            row = QHBoxLayout()
            row.addStretch(1)
            save = QPushButton("保存设置")
            save.setObjectName("Primary")
            save.clicked.connect(self._save)
            row.addWidget(save)
            card.add_layout(row)
        self.root.addWidget(card)
        self.add_log_card()

    def _save(self) -> None:
        cfg = self.plugin.config
        cfg["settings"] = self.form.values_dict()
        self.plugin.save_config(cfg)
        QMessageBox.information(self, "已保存", "配置已保存")
