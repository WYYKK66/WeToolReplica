"""自动踢人 plugin (WPRoomRemoveMember)."""
from __future__ import annotations

from typing import Any

from app.plugins.common import RuleAutomationPlugin


class RoomRemoveMemberPlugin(RuleAutomationPlugin):
    default_config = {
        "enabled": True,
        "running": False,
        "settings": {"warning_count": 1, "protect_admin": True,
                     "link_whitelist": "weixin.qq.com,qq.com"},
        "rules": [
            {"event": "group_message", "name": "广告/链接清理", "action": "警告并移出",
             "match_mode": "none", "keywords": [],
             "msg_types": ["link", "card", "miniprogram", "video", "file"],
             "action_text": "请勿在群内发布广告或外部链接，否则将被移出群聊。",
             "extra": {"warning_count": 1}}
        ],
    }

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running or event.get("type") != "group_message":
            return
        settings = self.config.get("settings", {})
        contact = event.get("contact") or {}
        if settings.get("protect_admin", True) and contact.get("role") in ("owner", "admin"):
            return
        if event.get("msg_type") == "link":
            allowed = [x.strip() for x in str(settings.get("link_whitelist", "")).split(",") if x.strip()]
            content = str(event.get("content", ""))
            if any(domain in content for domain in allowed):
                return
        super().on_event(event)

    def handle_rule(self, r, event: dict[str, Any]) -> None:
        r.extra.setdefault("warning_count", int(self.config.get("settings", {}).get("warning_count", 1)))
        super().handle_rule(r, event)
