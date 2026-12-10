"""Task composer and queue page (group task / group mass message)."""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QDateTime, QTime, Qt
from PySide6.QtWidgets import (
    QComboBox, QDateTimeEdit, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QSpinBox, QTableWidget, QTableWidgetItem, QTextEdit, QTimeEdit, QVBoxLayout,
    QWidget,
)

from app.ui.forms import SettingsForm
from app.ui.pages.base import PageBase
from app.ui.widgets import Card, TargetPicker


class TaskPage(PageBase):
    def __init__(self, plugin, parent: QWidget | None = None):
        super().__init__(plugin, parent)
        self._build_settings()
        self._build_composer()
        self._build_queue()
        self.add_log_card()

    def _build_settings(self) -> None:
        schema = self.plugin.manifest.get("settings_schema", [])
        if not schema:
            return
        card = Card("发送设置", "任务创建时读取当前设置")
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
        QMessageBox.information(self, "已保存", "发送设置已保存")

    def _build_composer(self) -> None:
        card = Card("新建任务")
        row = QHBoxLayout()
        row.setSpacing(12)

        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(8)
        lv.addWidget(QLabel("任务内容"))
        self.message_edit = QTextEdit()
        self.message_edit.setPlaceholderText("输入要发送的文本；群发任务会按间隔逐条发送")
        self.message_edit.setMinimumHeight(120)
        settings = self.plugin.config.get("settings", {})
        if self.plugin.plugin_id == "WPPinDuoDuo":
            self.message_edit.setPlainText(str(settings.get("link", "")))
        elif self.plugin.plugin_id == "WPSOP":
            self.message_edit.setPlainText(str(settings.get("template", "")))
        elif self.plugin.plugin_id == "WPPromotionTool":
            self.message_edit.setPlainText(str(settings.get("poster") or settings.get("tiers", "")))
        elif self.plugin.plugin_id == "WPRoomInviteBatch":
            self.message_edit.setPlainText("邀请加入群聊")
        elif self.plugin.plugin_id == "WPPageZoombe":
            self.message_edit.setPlainText("僵尸粉检测")
        lv.addWidget(self.message_edit, 1)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("任务名称（可选）")
        lv.addWidget(self.name_edit)
        row.addWidget(left, 3)

        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(8)
        rv.addWidget(QLabel("发送对象"))
        self.picker = TargetPicker(self.db)
        rv.addWidget(self.picker, 1)
        row.addWidget(right, 2)
        card.add_layout(row)

        sched_row = QHBoxLayout()
        sched_row.setSpacing(8)
        self.schedule_combo = QComboBox()
        for key, label in [("immediate", "立即执行"), ("once", "定时一次"), ("daily", "每天"),
                           ("weekly", "每周"), ("monthly", "每月"), ("interval", "间隔发送")]:
            self.schedule_combo.addItem(label, key)
        self.schedule_combo.currentIndexChanged.connect(self._schedule_changed)
        sched_row.addWidget(QLabel("执行方式"))
        sched_row.addWidget(self.schedule_combo)

        self.once_edit = QDateTimeEdit(QDateTime.currentDateTime().addSecs(600))
        self.once_edit.setDisplayFormat("yyyy-MM-dd HH:mm")
        self.once_edit.setCalendarPopup(True)
        self.time_edit = QTimeEdit(QTime(9, 0))
        self.time_edit.setDisplayFormat("HH:mm")
        self.weekday_combo = QComboBox()
        for i, label in enumerate(["周一", "周二", "周三", "周四", "周五", "周六", "周日"]):
            self.weekday_combo.addItem(label, i)
        self.day_spin = QSpinBox()
        self.day_spin.setRange(1, 28)
        self.day_spin.setValue(1)
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(1, 1440)
        self.interval_spin.setValue(30)
        self.interval_spin.setSuffix(" 分钟")

        for w in (self.once_edit, self.time_edit, self.weekday_combo, self.day_spin, self.interval_spin):
            sched_row.addWidget(w)
        sched_row.addStretch(1)
        self.create_btn = QPushButton("创建任务")
        self.create_btn.setObjectName("Primary")
        self.create_btn.clicked.connect(self._create_task)
        sched_row.addWidget(self.create_btn)
        card.add_layout(sched_row)
        self.root.addWidget(card)
        self._schedule_changed()

    def _schedule_changed(self) -> None:
        kind = self.schedule_combo.currentData()
        self.once_edit.setVisible(kind == "once")
        self.time_edit.setVisible(kind in ("daily", "weekly", "monthly"))
        self.weekday_combo.setVisible(kind == "weekly")
        self.day_spin.setVisible(kind == "monthly")
        self.interval_spin.setVisible(kind == "interval")

    def _schedule_dict(self) -> dict:
        kind = self.schedule_combo.currentData()
        if kind == "once":
            return {"kind": "once", "at": self.once_edit.dateTime().toString("yyyy-MM-dd HH:mm:ss")}
        if kind in ("daily", "weekly", "monthly"):
            data = {"kind": kind, "time": self.time_edit.time().toString("HH:mm")}
            if kind == "weekly":
                data["weekday"] = self.weekday_combo.currentData()
            if kind == "monthly":
                data["day"] = self.day_spin.value()
            return data
        if kind == "interval":
            return {"kind": "interval", "minutes": self.interval_spin.value()}
        return {"kind": "immediate"}

    def _create_task(self) -> None:
        text = self.message_edit.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "内容为空", "请先输入任务内容")
            return
        targets = self.picker.selected()
        if not targets:
            QMessageBox.warning(self, "未选对象", "请至少选择一个群或好友")
            return
        name = self.name_edit.text().strip() or f"任务 {datetime.now():%m-%d %H:%M}"
        task = self.plugin.create_task(name, {"message": text, "targets": targets}, self._schedule_dict())
        if task:
            self.message_edit.clear()
            self.name_edit.clear()
            self.refresh_tasks()
            self.refresh_logs()

    def _build_queue(self) -> None:
        card = Card("任务队列")
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["任务名称", "状态", "下次执行", "创建时间", "对象数"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(self.table.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(self.table.EditTrigger.NoEditTriggers)
        card.add(self.table)
        row = QHBoxLayout()
        self.run_btn = QPushButton("立即执行")
        self.run_btn.setObjectName("Secondary")
        self.run_btn.clicked.connect(self._run_selected)
        self.pause_btn = QPushButton("暂停/恢复")
        self.pause_btn.setObjectName("Secondary")
        self.pause_btn.clicked.connect(self._toggle_selected)
        self.del_btn = QPushButton("删除")
        self.del_btn.setObjectName("Danger")
        self.del_btn.clicked.connect(self._delete_selected)
        refresh = QPushButton("刷新")
        refresh.setObjectName("Ghost")
        refresh.clicked.connect(self.refresh_tasks)
        for b in (self.run_btn, self.pause_btn, self.del_btn):
            row.addWidget(b)
        row.addStretch(1)
        row.addWidget(refresh)
        card.add_layout(row)
        self.root.addWidget(card, 1)
        self.refresh_tasks()

    def refresh_tasks(self) -> None:
        tasks = self.db.tasks(self.plugin.plugin_id)
        self.table.setRowCount(len(tasks))
        self._task_ids = []
        for i, task in enumerate(tasks):
            self._task_ids.append(task.id)
            payload = task.payload or {}
            values = [task.name, task.status, task.next_run or "-", task.created_at or "-",
                      str(len(payload.get("targets", [])))]
            for j, value in enumerate(values):
                item = QTableWidgetItem(value)
                if j == 1:
                    item.setText({"pending": "待执行", "running": "执行中", "paused": "已暂停",
                                  "done": "已完成", "cancelled": "已取消"}.get(value, value))
                self.table.setItem(i, j, item)

    def _selected_task(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self._task_ids):
            return None
        return next((t for t in self.db.tasks(self.plugin.plugin_id) if t.id == self._task_ids[row]), None)

    def _run_selected(self) -> None:
        task = self._selected_task()
        if task:
            self.plugin.execute_task(task)
            self.refresh_tasks()

    def _toggle_selected(self) -> None:
        task = self._selected_task()
        if not task:
            return
        status = "pending" if task.status == "paused" else "paused"
        self.db.update_task(task.id, status=status)
        self.refresh_tasks()

    def _delete_selected(self) -> None:
        task = self._selected_task()
        if not task:
            return
        self.db.update_task(task.id, status="cancelled")
        self.refresh_tasks()
