"""通讯录 plugin (WPContactManager)."""
from __future__ import annotations

from typing import Any

from app.core.rules import RuleEngine
from app.plugins.common import ContactManagerPlugin, rule


class ContactBookPlugin(ContactManagerPlugin):
    default_config = {
        "enabled": True,
        "running": False,
        "settings": {"auto_tag": True, "remark_template": "[当前备注]", "auto_tag_rules": []},
    }

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running:
            return
        contact = event.get("contact") or {}
        if not contact.get("id"):
            return
        settings = self.config.get("settings", {})
        if event.get("type") == "friend_added" and settings.get("remark_template"):
            self._apply_remark(contact, str(settings["remark_template"]))
        if not settings.get("auto_tag", True):
            return
        rules = []
        for item in settings.get("auto_tag_rules", []):
            keywords = item.get("keywords") or [item.get("keyword", "")]
            rules.append(rule(event.get("type", "group_message"), f"自动标签:{item.get('tag', '')}",
                              "添加标签", list(keywords), mode=item.get("match_mode", "contains"),
                              msg_types=item.get("msg_types", []),
                              extra={"tag": item.get("tag", "")}))
        for hit in RuleEngine.evaluate(event, rules):
            c = self.context.db.contact(contact["id"])
            tag = hit.extra.get("tag", "")
            if c and tag and tag not in c.tags:
                c.tags.append(tag)
                self.context.db.upsert_contact(c)
                self.log("自动打标签", c.nickname, tag)

    def _apply_remark(self, contact: dict, template: str) -> None:
        c = self.context.db.contact(contact["id"])
        if not c:
            return
        text = (template.replace("[当前备注]", c.remark or "")
                .replace("[昵称]", c.nickname or "")
                .replace("[来源]", c.source or "")).strip()
        if text:
            c.remark = text
            self.context.db.upsert_contact(c)
            self.log("应用备注模板", c.nickname, text)
