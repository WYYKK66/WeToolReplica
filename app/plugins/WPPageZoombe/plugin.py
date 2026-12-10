"""僵尸粉 plugin (WPPageZoombe)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import TaskAutomationPlugin


class PageZoombePlugin(TaskAutomationPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'scan_scope': '全部好友', 'auto_delete': False, 'delete_limit': 50}}

    def execute_task(self, task) -> None:
        payload = task.payload or {}
        contacts = self.context.db.contacts()
        zombies = [c for c in contacts if c.is_zombie]
        limit = int(self.config.get("settings", {}).get("delete_limit", 50))
        for c in zombies[:limit]:
            if self.config.get("settings", {}).get("auto_delete"):
                self.context.service.delete_friend(c.id)
                self.log("删除僵尸粉", c.display_name, c.wxid)
            else:
                self.log("发现僵尸粉", c.display_name, c.wxid)
