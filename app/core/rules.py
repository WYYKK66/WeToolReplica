"""Rule model, keyword matching and template rendering for automation plugins."""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from typing import Any


def new_id(prefix: str = "r") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def split_keywords(raw: str | list[str]) -> list[str]:
    if isinstance(raw, list):
        return [str(x).strip() for x in raw if str(x).strip()]
    return [x.strip() for x in re.split(r"[,，;；\n]+", raw or "") if x.strip()]


@dataclass
class Rule:
    id: str = field(default_factory=new_id)
    name: str = ""
    enabled: bool = True
    event: str = ""              # message / friend_request / member_joined / group_invite ...
    scope: list[str] = field(default_factory=list)  # group or contact ids; empty = all
    match_mode: str = "contains"  # exact / contains / regex / prefix / none
    keywords: list[str] = field(default_factory=list)
    msg_types: list[str] = field(default_factory=list)
    action: str = ""
    action_text: str = ""
    extra: dict[str, Any] = field(default_factory=dict)
    schedule: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Rule":
        known = {k: d.get(k) for k in cls.__dataclass_fields__ if k in d}  # type: ignore[attr-defined]
        known.setdefault("id", new_id())
        return cls(**known)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "name": self.name, "enabled": self.enabled, "event": self.event,
            "scope": self.scope, "match_mode": self.match_mode, "keywords": self.keywords,
            "msg_types": self.msg_types, "action": self.action, "action_text": self.action_text,
            "extra": self.extra, "schedule": self.schedule,
        }


class RuleEngine:
    """Evaluates inbound events against declarative rules."""

    @staticmethod
    def matches_text(text: str, mode: str, keywords: list[str]) -> bool:
        if not keywords or mode == "none":
            return True
        text = text or ""
        for kw in keywords:
            if mode == "exact" and text.strip() == kw:
                return True
            if mode == "contains" and kw in text:
                return True
            if mode == "prefix" and text.strip().startswith(kw):
                return True
            if mode == "regex":
                try:
                    if re.search(kw, text):
                        return True
                except re.error:
                    continue
        return False

    @staticmethod
    def scope_matches(scope: list[str], event: dict[str, Any]) -> bool:
        if not scope:
            return True
        group = event.get("group") or {}
        contact = event.get("contact") or {}
        return (group.get("id") in scope) or (contact.get("id") in scope)

    @classmethod
    def evaluate(cls, event: dict[str, Any], rules: list[Rule]) -> list[Rule]:
        hits: list[Rule] = []
        for rule in rules:
            if not rule.enabled:
                continue
            if rule.event and rule.event != event.get("type"):
                continue
            if not cls.scope_matches(rule.scope, event):
                continue
            msg_type = event.get("msg_type", "text")
            if rule.msg_types and msg_type not in rule.msg_types:
                continue
            text = str(event.get("content", ""))
            if not cls.matches_text(text, rule.match_mode, rule.keywords):
                continue
            hits.append(rule)
        return hits


def render_template(template: str, ctx: dict[str, Any]) -> str:
    """Render supported placeholders while leaving unknown ones intact."""
    out = template or ""
    mapping = {
        "[@新人]": f"@{ctx.get('nickname', '')}",
        "{nickname}": str(ctx.get("nickname", "")),
        "{group}": str(ctx.get("group", "")),
        "{remark}": str(ctx.get("remark", "")),
        "{date}": str(ctx.get("date", "")),
        "{verify_msg}": str(ctx.get("verify_msg", "")),
        "{points}": str(ctx.get("points", 0)),
        "{days}": str(ctx.get("days", 0)),
        "[当前备注]": str(ctx.get("remark", "")),
        "[交友日期]": str(ctx.get("date", "")),
        "[对方的验证消息]": str(ctx.get("verify_msg", "")),
        "[共同群信息]": str(ctx.get("common_groups", "")),
        "[邀请积分值]": str(ctx.get("points", 0)),
        "[本群总积分]": str(ctx.get("total_points", 0)),
        "[连续签到天数]": str(ctx.get("days", 0)),
        "[月累计签到天数]": str(ctx.get("month_days", 0)),
        "{time}": str(ctx.get("time", "")),
    }
    for key, value in mapping.items():
        out = out.replace(key, value)
    return out
