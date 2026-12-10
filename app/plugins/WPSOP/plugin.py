"""SOP计划 plugin (WPSOP)."""
from __future__ import annotations

from typing import Any

from app.plugins.common import TaskAutomationPlugin


class SOPPlugin(TaskAutomationPlugin):
    default_config = {
        "enabled": True,
        "running": False,
        "settings": {"template": "第1天：欢迎语\n第2天：案例分享\n第3天：活动邀请",
                     "days": 3, "active_hours": "09:00-21:00",
                     "unsubscribe_keywords": "退订,别发了"},
    }

    def execute_task(self, task) -> None:
        payload = task.payload or {}
        message = str(payload.get("message", "")).strip()
        if not message:
            message = str(self.config.get("settings", {}).get("template", ""))
        day = int(payload.get("day", 1))
        lines = [line for line in message.splitlines() if line.strip()]
        selected = next((line for line in lines if line.startswith(f"第{day}天")), "")
        if selected:
            message = selected.split("：", 1)[-1].split(":", 1)[-1].strip()
        targets = payload.get("targets", [])
        for target_type, target_id in targets:
            self.context.service.send_text(target_type, target_id, message)
        self.log("SOP群发", task.name, f"第 {day} 天 / {len(targets)} 个目标")

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running or event.get("type") != "private_message":
            return
        content = str(event.get("content", ""))
        words = [x.strip() for x in str(self.config.get("settings", {}).get("unsubscribe_keywords", "")).split(",") if x.strip()]
        if any(word in content for word in words):
            contact = event.get("contact") or {}
            self.log("退订", contact.get("nickname", ""), content[:80])
