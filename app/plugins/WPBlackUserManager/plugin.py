"""黑名单 plugin (WPBlackUserManager)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import ListManagerPlugin


class BlackUserManagerPlugin(ListManagerPlugin):
    default_config = {'enabled': True, 'running': False, 'settings': {}}

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running:
            return
        contact = event.get("contact") or {}
        wxid = contact.get("wxid", "")
        if not wxid or not any(i.get("wxid") == wxid for i in self.items()):
            return
        if event.get("type") in ("member_joined", "group_message") and event.get("group"):
            self.context.service.remove_member(event["group"]["id"], contact.get("id", ""))
            self.log("黑名单移出", contact.get("nickname", ""), wxid)
        elif event.get("type") == "friend_added":
            self.context.service.delete_friend(contact.get("id", ""))
            self.log("黑名单删除好友", contact.get("nickname", ""), wxid)
