"""批量群邀请 plugin (WPRoomInviteBatch)."""
from __future__ import annotations

from app.plugins.common import TaskAutomationPlugin


class RoomInviteBatchPlugin(TaskAutomationPlugin):
    default_config = {
        "enabled": True,
        "running": False,
        "settings": {"max_invite": 40, "interval": 10, "skip_invited": True},
    }

    def execute_task(self, task) -> None:
        payload = task.payload or {}
        targets = payload.get("targets", [])
        group_id = str(payload.get("group_id", ""))
        if not group_id:
            group_id = next((tid for ttype, tid in targets if ttype == "group"), "")
        contacts = [tid for ttype, tid in targets if ttype == "contact"]
        if not group_id:
            self.log("批量邀请", task.name, "未选择目标群", "失败")
            return
        max_invite = max(1, int(self.config.get("settings", {}).get("max_invite", 40)))
        contacts = contacts[:max_invite]
        if not contacts:
            self.log("批量邀请", group_id, "未选择联系人", "跳过")
            return
        result = self.context.service.invite_members(group_id, contacts)
        self.log("批量邀请", group_id, result.get("message", ""), "成功" if result.get("ok") else "失败")
