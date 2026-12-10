"""机器人 plugin (WPPageChatBot)."""
from __future__ import annotations
from typing import Any
from app.core.rules import RuleEngine
from app.plugins.common import BotPlugin


class PageChatBotPlugin(BotPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'platform': '小竹子',
              'api_key': '',
              'secret': '',
              'default_reply': '您好，稍后人工为您回复。',
              'active_hours': '09:00-21:00',
              'reply_new_friend': True}}

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running:
            return
        if event.get("type") not in ("group_message", "private_message", "friend_added"):
            return
        contact = event.get("contact") or {}
        group = event.get("group") or {}
        hits = RuleEngine.evaluate(event, self.rules)
        for hit in hits:
            text = hit.action_text or self.config.get("settings", {}).get("default_reply", "")
            if group:
                self.context.service.send_text("group", group.get("id", ""), text)
            else:
                self.context.service.send_text("contact", contact.get("id", ""), text)
            self.log("机器人回复", contact.get("nickname", ""), text[:60])
            return
        if event.get("type") == "friend_added" and self.config.get("settings", {}).get("reply_new_friend"):
            text = self.config.get("settings", {}).get("default_reply", "")
            if text:
                self.context.service.send_text("contact", contact.get("id", ""), text)
                self.log("新好友回复", contact.get("nickname", ""), text[:60])
