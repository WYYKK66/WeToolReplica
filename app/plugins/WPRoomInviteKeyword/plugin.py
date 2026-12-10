"""关键词拉群 plugin (WPRoomInviteKeyword)."""
from __future__ import annotations

from datetime import date
from typing import Any

from app.core.rules import RuleEngine
from app.plugins.common import RuleAutomationPlugin


class RoomInviteKeywordPlugin(RuleAutomationPlugin):
    default_config = {
        "enabled": True,
        "running": False,
        "settings": {"target_group": "", "daily_limit": 20},
        "rules": [
            {"event": "group_message", "name": "关键词拉群", "action": "邀请入群",
             "match_mode": "contains", "keywords": ["拉群", "进群", "想加入"], "action_text": ""}
        ],
    }

    def __init__(self, context):
        super().__init__(context)
        self._day = ""
        self._count = 0

    def on_event(self, event: dict[str, Any]) -> None:
        if not self.is_running or event.get("type") != "group_message":
            return
        target = str(self.config.get("settings", {}).get("target_group", "")).strip()
        if not target:
            return
        groups = self.context.db.groups()
        group_id = next((g.id for g in groups if target in (g.id, g.name)), "")
        if not group_id:
            self.log("关键词拉群", target, "目标群不存在", "失败")
            return
        today = date.today().isoformat()
        if self._day != today:
            self._day, self._count = today, 0
        limit = max(1, int(self.config.get("settings", {}).get("daily_limit", 20)))
        if self._count >= limit:
            return
        hits = RuleEngine.evaluate(event, self.rules)
        for rule in hits:
            rule.extra["group_id"] = group_id
            try:
                self.handle_rule(rule, event)
                self._count += 1
            except Exception as exc:  # noqa: BLE001
                self.log("规则异常", rule.name, f"{type(exc).__name__}: {exc}", "失败")
            break
