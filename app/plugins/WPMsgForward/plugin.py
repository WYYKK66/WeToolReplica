"""多群转发 plugin (WPMsgForward)."""
from __future__ import annotations
from typing import Any
from app.plugins.common import TaskAutomationPlugin


class MsgForwardPlugin(TaskAutomationPlugin):
    default_config = {'enabled': True,
 'running': False,
 'settings': {'source_groups': '',
              'speakers': '',
              'target_groups': '',
              'msg_types': 'text,link,video,image,file'}}

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running or event.get("type") != "group_message":
            return
        group = event.get("group") or {}
        contact = event.get("contact") or {}
        settings = self.config.get("settings", {})
        sources = [x.strip() for x in str(settings.get("source_groups", "")).split(",") if x.strip()]
        speakers = [x.strip() for x in str(settings.get("speakers", "")).split(",") if x.strip()]
        if sources and group.get("name") not in sources and group.get("id") not in sources:
            return
        if speakers and contact.get("nickname") not in speakers:
            return
        msg_type = event.get("msg_type", "text")
        allowed = [x.strip() for x in str(settings.get("msg_types", "")).split(",") if x.strip()]
        if allowed and msg_type not in allowed:
            return
        targets = [x.strip() for x in str(settings.get("target_groups", "")).split(",") if x.strip()][:9]
        groups = {g.name: g.id for g in self.context.db.groups()} | {g.id: g.id for g in self.context.db.groups()}
        for target in targets:
            gid = groups.get(target)
            if gid and gid != group.get("id"):
                self.context.service.send_text("group", gid, event.get("content", ""))
        if targets:
            self.log("多群转发", group.get("name", ""), f"转发到 {len(targets)} 个群")
