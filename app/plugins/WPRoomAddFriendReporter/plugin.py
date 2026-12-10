"""监控加好友 plugin (WPRoomAddFriendReporter)."""
from __future__ import annotations

from typing import Any

from app.plugins.common import RuleAutomationPlugin


class RoomAddFriendReporterPlugin(RuleAutomationPlugin):
    default_config = {
        "enabled": True,
        "running": False,
        "settings": {"report_target": "", "monitor_keyword": "加我,私聊"},
        "rules": [
            {"event": "group_message", "name": "名片/加好友监测", "action": "记录日志",
             "match_mode": "contains", "keywords": ["加我", "私聊"],
             "msg_types": ["card", "text"], "action_text": ""}
        ],
    }

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running:
            return
        if event.get("type") == "friend_request":
            contact = event.get("contact") or {}
            text = (f"【加好友监控】{contact.get('nickname', '')} 请求添加好友，"
                    f"来源：{event.get('source', '')}，验证：{event.get('verify_msg', '')}")
            self.log("监控好友申请", contact.get("nickname", ""), event.get("verify_msg", ""))
            self._report(text)
            return
        super().on_event(event)

    def _report(self, text: str) -> None:
        target = str(self.config.get("settings", {}).get("report_target", "")).strip()
        groups = self.context.db.groups()
        gid = ""
        if target:
            gid = next((g.id for g in groups if target in (g.id, g.name)), "")
        elif groups:
            gid = groups[0].id
        if gid:
            result = self.context.service.send_text("group", gid, text)
            self.log("发送监控通知", gid, result.get("message", ""))
