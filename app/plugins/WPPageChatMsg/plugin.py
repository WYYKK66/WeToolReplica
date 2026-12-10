"""客服 plugin (WPPageChatMsg)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import ChatConsolePlugin


class PageChatMsgPlugin(ChatConsolePlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'alert_keywords': '投诉,退款,差评', 'important_customers': ''}}

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running:
            return
        content = str(event.get("content", ""))
        keywords = [k.strip() for k in str(self.config.get("settings", {}).get("alert_keywords", "")).split(",") if k.strip()]
        for keyword in keywords:
            if keyword in content:
                target = (event.get("contact") or {}).get("nickname", "")
                self.log("关键词提醒", target, f"命中：{keyword} / {content[:50]}")
                break
