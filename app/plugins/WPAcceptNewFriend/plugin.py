"""接受新好友 plugin (WPAcceptNewFriend)."""
from __future__ import annotations

import time
from typing import Any

from app.plugins.common import RuleAutomationPlugin, rule


class AcceptNewFriendPlugin(RuleAutomationPlugin):
    default_config = {
        "enabled": True,
        "running": False,
        "settings": {
            "auto_accept": True,
            "max_per_minute": 10,
            "sources": "微信号,手机号,QQ号,名片分享,扫一扫,群聊",
            "verify_keywords": "",
            "nickname_block": "",
        },
        "rules": [
            {"event": "friend_request", "name": "默认通过好友", "action": "通过好友",
             "match_mode": "none", "keywords": [], "action_text": ""}
        ],
    }

    def __init__(self, context):
        super().__init__(context)
        self._accepted_at: list[float] = []

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running or event.get("type") != "friend_request":
            return
        settings = self.config.get("settings", {})
        contact = event.get("contact") or {}
        source = str(event.get("source") or contact.get("source") or "")
        allowed = [x.strip() for x in str(settings.get("sources", "")).split(",") if x.strip()]
        if allowed and source and source not in allowed:
            self.log("跳过好友", contact.get("nickname", ""), f"来源不在允许列表：{source}")
            return
        verify = str(event.get("verify_msg", ""))
        keywords = [x.strip() for x in str(settings.get("verify_keywords", "")).split(",") if x.strip()]
        if keywords and not any(k in verify for k in keywords):
            self.log("跳过好友", contact.get("nickname", ""), "验证消息未命中关键词")
            return
        blocked = [x.strip() for x in str(settings.get("nickname_block", "")).split(",") if x.strip()]
        if blocked and any(k in str(contact.get("nickname", "")) for k in blocked):
            self.log("跳过好友", contact.get("nickname", ""), "昵称命中屏蔽词")
            return
        if not bool(settings.get("auto_accept", True)):
            self.log("待处理好友", contact.get("nickname", ""), "自动通过已关闭")
            return
        now = time.time()
        self._accepted_at = [t for t in self._accepted_at if now - t < 60]
        limit = max(1, int(settings.get("max_per_minute", 10)))
        if len(self._accepted_at) >= limit:
            self.log("限频", contact.get("nickname", ""), f"超过每分钟 {limit} 个")
            return
        self._accepted_at.append(now)
        super().on_event(event)
