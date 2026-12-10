"""积分统计 plugin (WPRoomPointStatistic)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import StatisticsPlugin


class RoomPointStatisticPlugin(StatisticsPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'sign_points': 1, 'speak_points': 1, 'invite_points': 5}}

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running:
            return
        group = event.get("group") or {}
        contact = event.get("contact") or {}
        if not group or not contact.get("id"):
            return
        if event.get("type") == "member_joined":
            points = int(self.config.get("settings", {}).get("invite_points", 5))
            self.context.db.add_points(group["id"], contact["id"], points)
            self.log("邀请积分", contact.get("nickname", ""), f"+{points}")
        elif event.get("type") == "group_message":
            content = str(event.get("content", ""))
            settings = self.config.get("settings", {})
            if "签到" in content:
                points = int(settings.get("sign_points", 1))
                self.context.db.add_points(group["id"], contact["id"], points)
                self.log("签到积分", contact.get("nickname", ""), f"+{points}")
            else:
                points = int(settings.get("speak_points", 1))
                if points:
                    self.context.db.add_points(group["id"], contact["id"], points)
                    self.log("发言积分", contact.get("nickname", ""), f"+{points}")
