"""Small form builder driven by plugin manifest `settings_schema`."""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QLabel, QLineEdit, QSpinBox, QTextEdit, QVBoxLayout, QWidget,
)


class SettingsForm(QWidget):
    def __init__(self, schema: list[dict[str, Any]], values: dict[str, Any] | None = None,
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.schema = schema or []
        self.values = values or {}
        self.widgets: dict[str, QWidget] = {}
        layout = QFormLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        for item in self.schema:
            key = item.get("key", "")
            label = item.get("label", key)
            kind = item.get("type", "str")
            value = self.values.get(key, item.get("default", ""))
            if kind == "bool":
                w = QCheckBox()
                w.setChecked(bool(value))
            elif kind == "int":
                w = QSpinBox()
                w.setRange(0, 1_000_000)
                w.setValue(int(value or 0))
            elif kind == "choice":
                w = QComboBox()
                w.addItems([str(o) for o in item.get("options", [])])
                if str(value) in [str(o) for o in item.get("options", [])]:
                    w.setCurrentText(str(value))
            elif kind == "text":
                w = QTextEdit()
                w.setPlainText(str(value or ""))
                w.setFixedHeight(68)
            else:
                w = QLineEdit(str(value or ""))
            w.setToolTip(item.get("help", ""))
            self.widgets[key] = w
            layout.addRow(QLabel(label), w)

    def values_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for item in self.schema:
            key = item.get("key", "")
            w = self.widgets.get(key)
            if isinstance(w, QCheckBox):
                out[key] = w.isChecked()
            elif isinstance(w, QSpinBox):
                out[key] = w.value()
            elif isinstance(w, QComboBox):
                out[key] = w.currentText()
            elif isinstance(w, QTextEdit):
                out[key] = w.toPlainText()
            elif isinstance(w, QLineEdit):
                out[key] = w.text()
        return out
