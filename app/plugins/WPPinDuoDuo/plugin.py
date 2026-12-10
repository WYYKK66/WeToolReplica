"""拼多多发单 plugin (WPPinDuoDuo)."""
from __future__ import annotations

from app.plugins.common import TaskAutomationPlugin


class PinDuoDuoPlugin(TaskAutomationPlugin):
    default_config = {
        "enabled": True,
        "running": False,
        "settings": {"link": "https://mobile.yangkeduo.com/", "loop_interval": 60, "max_rounds": 10},
    }

    def execute_task(self, task) -> None:
        payload = task.payload or {}
        message = str(payload.get("message", "")).strip()
        if not message or not message.startswith("http"):
            message = str(self.config.get("settings", {}).get("link", ""))
        rounds = max(1, min(100, int(self.config.get("settings", {}).get("max_rounds", 10))))
        targets = payload.get("targets", [])
        sent = 0
        for _ in range(rounds):
            for target_type, target_id in targets:
                self.context.service.send_text(target_type, target_id, message)
                sent += 1
        self.log("拼多多发单", task.name, f"{rounds} 轮 / {len(targets)} 个目标 / 共 {sent} 条")
