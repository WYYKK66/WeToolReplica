"""社群裂变 plugin (WPPromotionTool)."""
from __future__ import annotations

from typing import Any

from app.plugins.common import TaskAutomationPlugin


class PromotionToolPlugin(TaskAutomationPlugin):
    default_config = {
        "enabled": True,
        "running": False,
        "settings": {"poster": "", "invite_reward": 10,
                     "tiers": "5人:资料包,10人:优惠券,20人:免费量房"},
    }

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running or event.get("type") != "member_joined":
            return
        group = event.get("group") or {}
        contact = event.get("contact") or {}
        if group and contact.get("id"):
            points = int(self.config.get("settings", {}).get("invite_reward", 10))
            self.context.db.add_points(group["id"], contact["id"], points)
            self.log("裂变积分", contact.get("nickname", ""), f"+{points}")

    def execute_task(self, task) -> None:
        payload = task.payload or {}
        message = str(payload.get("message", "")).strip()
        settings = self.config.get("settings", {})
        if not message:
            message = str(settings.get("poster") or settings.get("tiers", ""))
        targets = payload.get("targets", [])
        for target_type, target_id in targets:
            self.context.service.send_text(target_type, target_id, message)
        self.log("裂变推广", task.name, f"{len(targets)} 个目标")
