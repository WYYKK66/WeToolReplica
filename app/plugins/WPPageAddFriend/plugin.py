"""加群好友 plugin (WPPageAddFriend)."""
from __future__ import annotations

from datetime import date
from typing import Any

from app.plugins.common import TaskAutomationPlugin


class PageAddFriendPlugin(TaskAutomationPlugin):
    default_config = {
        "enabled": True,
        "running": False,
        "settings": {"daily_limit": 50, "interval": 30, "skip_existing": True},
    }

    def __init__(self, context):
        super().__init__(context)
        self._day = ""
        self._sent = 0

    def execute_task(self, task) -> None:
        payload = task.payload or {}
        targets = payload.get("targets", [])
        message = payload.get("message", "您好，我是群里的设计顾问")
        settings = self.config.get("settings", {})
        limit = max(1, int(settings.get("daily_limit", 50)))
        today = date.today().isoformat()
        if self._day != today:
            self._day, self._sent = today, 0
        sent = 0
        for target_type, target_id in targets:
            if target_type == "group":
                members = self.context.db.group_members(target_id)
                contacts = [c for _, c in members if _.role == "member"]
            else:
                contact = self.context.db.contact(target_id)
                contacts = [contact] if contact else []
            for contact in contacts:
                if self._sent >= limit:
                    self.log("加好友限频", contact.nickname, f"达到每日 {limit} 个上限", "跳过")
                    continue
                result = self.context.service.add_friend_request(contact.id, message)
                self._sent += 1
                sent += 1
                self.log("发送好友请求", contact.nickname, result.get("message", ""),
                         "成功" if result.get("ok") else "失败")
        self.log("加群好友", task.name, f"本轮发送 {sent} 个请求")
