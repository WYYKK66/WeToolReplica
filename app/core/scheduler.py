"""Task scheduler shared by every task-oriented plugin."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from PySide6.QtCore import QObject, QTimer, Signal

from .database import Database
from .models import Task


class TaskScheduler(QObject):
    task_due = Signal(object)  # Task

    def __init__(self, db: Database, parent: QObject | None = None):
        super().__init__(parent)
        self.db = db
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._poll)
        self._running = False

    def start(self) -> None:
        if not self._running:
            self._running = True
            self._timer.start()

    def stop(self) -> None:
        self._running = False
        self._timer.stop()

    def _poll(self) -> None:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for task in self.db.due_tasks(now):
            self.db.update_task(task.id, status="running")
            self.task_due.emit(task)

    # ------------------------------------------------------------- scheduling
    @staticmethod
    def compute_next(schedule: dict[str, Any], base: datetime | None = None) -> str:
        """Return the next run timestamp, or '' for one-shot/immediate tasks."""
        base = base or datetime.now()
        kind = schedule.get("kind", "immediate")
        if kind in ("immediate", "once"):
            if kind == "once" and schedule.get("at"):
                return str(schedule["at"])
            return (base + timedelta(seconds=1)).strftime("%Y-%m-%d %H:%M:%S")
        if kind == "interval":
            minutes = max(1, int(schedule.get("minutes", 30)))
            return (base + timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")
        time_str = schedule.get("time", "09:00")
        try:
            hour, minute = [int(x) for x in time_str.split(":")[:2]]
        except (ValueError, AttributeError):
            hour, minute = 9, 0
        if kind == "daily":
            target = base.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if target <= base:
                target += timedelta(days=1)
            return target.strftime("%Y-%m-%d %H:%M:%S")
        if kind == "weekly":
            weekday = int(schedule.get("weekday", 0))
            target = base.replace(hour=hour, minute=minute, second=0, microsecond=0)
            delta = (weekday - target.weekday()) % 7
            target += timedelta(days=delta)
            if target <= base:
                target += timedelta(days=7)
            return target.strftime("%Y-%m-%d %H:%M:%S")
        if kind == "monthly":
            day = max(1, min(28, int(schedule.get("day", 1))))
            target = base.replace(day=day, hour=hour, minute=minute, second=0, microsecond=0)
            if target <= base:
                month = target.month + 1
                year = target.year + (1 if month > 12 else 0)
                month = 1 if month > 12 else month
                target = target.replace(year=year, month=month)
            return target.strftime("%Y-%m-%d %H:%M:%S")
        return ""

    def schedule(self, task_id: int, schedule: dict[str, Any], payload: dict[str, Any] | None = None) -> None:
        task = self.db.task(task_id)
        merged = dict(task.payload) if task else {}
        if payload:
            merged.update(payload)
        merged["schedule"] = schedule
        self.db.update_task(task_id, next_run=self.compute_next(schedule), status="pending", payload=merged)

    def complete(self, task: Task) -> None:
        schedule = (task.payload or {}).get("schedule", {})
        kind = schedule.get("kind", "immediate")
        if kind in ("daily", "weekly", "monthly", "interval"):
            next_run = self.compute_next(schedule)
            self.db.update_task(task.id, status="pending", next_run=next_run)
        else:
            self.db.update_task(task.id, status="done", next_run="")

    def pending_count(self) -> int:
        return len([t for t in self.db.tasks() if t.status == "pending"])
