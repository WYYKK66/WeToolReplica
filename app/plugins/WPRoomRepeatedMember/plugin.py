"""群成员去重 plugin (WPRoomRepeatedMember)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import RuleAutomationPlugin, rule


class RoomRepeatedMemberPlugin(RuleAutomationPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'duplicate_threshold': 2, 'interval_hours': 24},
 'rules': [{'event': 'member_joined',
            'name': '重复成员移出',
            'action': '移出群聊',
            'match_mode': 'none',
            'keywords': [],
            'action_text': ''}]}

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running or event.get("type") != "member_joined":
            return
        contact = event.get("contact") or {}
        group = event.get("group") or {}
        if not contact.get("id") or not group.get("id"):
            return
        count = 0
        for g in self.context.db.groups():
            if any(c.id == contact["id"] for _, c in self.context.db.group_members(g.id)):
                count += 1
        threshold = int(self.config.get("settings", {}).get("duplicate_threshold", 2))
        if count >= threshold:
            self.context.service.remove_member(group["id"], contact["id"])
            self.log("重复成员移出", contact.get("nickname", ""), f"出现在 {count} 个群")
