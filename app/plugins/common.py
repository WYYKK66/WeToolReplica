"""Shared plugin behaviors used by the built-in WeTool plugin set."""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject

from app.core.models import Task
from app.core.plugin_base import PluginBase
from app.core.rules import Rule, RuleEngine, render_template, split_keywords


def whitelisted(context, wxid: str) -> bool:
    cfg = context.settings.plugin_config("WPWhiteUserManager") or {}
    return any(str(i.get("wxid", "")) == wxid for i in cfg.get("settings", {}).get("list", []))


def add_blacklist(context, name: str, wxid: str, note: str = "") -> None:
    cfg = context.settings.plugin_config("WPBlackUserManager") or {"enabled": True, "running": False, "settings": {}}
    settings = cfg.setdefault("settings", {})
    items = list(settings.get("list", []))
    if not any(str(i.get("wxid", "")) == wxid for i in items):
        items.append({"name": name, "wxid": wxid, "note": note,
                      "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")})
        settings["list"] = items
        context.settings.set_plugin_config("WPBlackUserManager", cfg)


def rule(event: str, name: str, action: str, keywords: list[str] | None = None,
         mode: str = "contains", text: str = "", msg_types: list[str] | None = None,
         scope: list[str] | None = None, extra: dict | None = None) -> dict[str, Any]:
    r = Rule(name=name, event=event, action=action, keywords=keywords or [], match_mode=mode,
             action_text=text, msg_types=msg_types or [], scope=scope or [], extra=extra or {})
    return r.to_dict()


class RuleAutomationPlugin(PluginBase):
    """Declarative event-rule engine for moderation, welcome and reply plugins."""

    ui_type = "rule"
    default_config: dict[str, Any] = {"enabled": True, "running": False, "rules": [], "settings": {}}

    def __init__(self, context):
        super().__init__(context)
        self._warnings: dict[tuple[str, str], int] = {}

    # ------------------------------------------------------------------ events
    def on_event(self, event: dict[str, Any]) -> None:
        hits = RuleEngine.evaluate(event, self.rules)
        for r in hits:
            try:
                self.handle_rule(r, event)
            except Exception as exc:  # noqa: BLE001
                self.log("规则异常", r.name, f"{type(exc).__name__}: {exc}", "失败")

    def _ctx(self, event: dict[str, Any]) -> dict[str, Any]:
        contact = event.get("contact") or {}
        group = event.get("group") or {}
        return {
            "nickname": contact.get("nickname", ""),
            "remark": contact.get("remark", ""),
            "group": group.get("name", ""),
            "date": contact.get("friend_since", ""),
            "verify_msg": event.get("verify_msg", event.get("content", "")),
            "points": event.get("points", 0),
            "time": datetime.now().strftime("%H:%M"),
        }

    def handle_rule(self, r: Rule, event: dict[str, Any]) -> None:
        ctx = self._ctx(event)
        text = render_template(r.action_text, ctx)
        action = r.action
        contact = event.get("contact") or {}
        group = event.get("group") or {}
        target_name = contact.get("nickname", "")
        if group:
            target_name = f"{group.get('name', '')} / {target_name}"

        if action in ("通过好友", "接受好友"):
            result = self.context.service.accept_friend(contact.get("id", ""))
            self.log("通过好友", target_name, result.get("message", ""), "成功" if result.get("ok") else "失败")
        elif action == "拒绝好友":
            self.context.service.reject_friend(contact.get("id", ""))
            self.log("拒绝好友", target_name, r.name)
        elif action in ("回复消息", "发送消息", "发送欢迎语"):
            if event.get("type") in ("group_message", "member_joined") and group:
                result = self.context.service.send_text("group", group.get("id", ""), text)
            else:
                result = self.context.service.send_text("contact", contact.get("id", ""), text)
            self.log("发送消息", target_name, text[:80], "成功" if result.get("ok") else "失败")
        elif action in ("发送警告", "警告"):
            if group:
                self.context.service.send_text("group", group.get("id", ""), text)
            self.log("发送警告", target_name, text[:80])
        elif action in ("移出群聊", "移出群成员", "踢出群聊"):
            if group and not whitelisted(self.context, contact.get("wxid", "")):
                result = self.context.service.remove_member(group.get("id", ""), contact.get("id", ""))
                add_blacklist(self.context, target_name, contact.get("wxid", ""), "群管理移出")
                self.log("移出群聊", target_name, result.get("message", ""), "成功" if result.get("ok") else "失败")
        elif action in ("警告并移出", "警告后移出"):
            if whitelisted(self.context, contact.get("wxid", "")):
                return
            key = (group.get("id", ""), contact.get("id", ""))
            count = self._warnings.get(key, 0)
            required = max(1, int(r.extra.get("warning_count", 1)))
            if count < required and group:
                self.context.service.send_text("group", group.get("id", ""), text or "请遵守群规")
                self._warnings[key] = count + 1
                self.log("发送警告", target_name, f"警告 {count + 1}/{required}")
            elif group:
                result = self.context.service.remove_member(group.get("id", ""), contact.get("id", ""))
                add_blacklist(self.context, target_name, contact.get("wxid", ""), "警告后移出")
                self._warnings.pop(key, None)
                self.log("移出群聊", target_name, "警告后再次命中", "成功" if result.get("ok") else "失败")
        elif action == "打标签":
            tag = r.extra.get("tag") or text
            if contact.get("id"):
                c = self.context.db.contact(contact["id"])
                if c and tag and tag not in c.tags:
                    c.tags.append(tag)
                    self.context.db.upsert_contact(c)
                    self.log("打标签", target_name, tag)
        elif action == "邀请入群":
            group_id = r.extra.get("group_id", "")
            if group_id and contact.get("id"):
                result = self.context.service.invite_members(group_id, [contact["id"]])
                self.log("邀请入群", target_name, result.get("message", ""))
        elif action == "修改群名":
            if group:
                new_name = text or group.get("protected_name", "")
                if new_name:
                    self.context.service.set_group_name(group.get("id", ""), new_name)
                    self.log("修改群名", group.get("name", ""), new_name)
        elif action == "接受邀请":
            if group:
                self.context.service.accept_group_invite(group.get("id", ""))
                self.log("接受群邀请", group.get("name", ""), "已接受")
        elif action == "转发消息":
            targets = r.extra.get("targets", [])
            for target in targets:
                if isinstance(target, list) and len(target) == 2:
                    self.context.service.send_text(target[0], target[1], event.get("content", ""))
            self.log("转发消息", target_name, f"{len(targets)} 个目标")
        elif action == "积分+1":
            if group and contact.get("id"):
                self.context.db.add_points(group["id"], contact["id"], 1)
                self.log("积分变更", target_name, "+1")
        elif action == "加入黑名单":
            cfg = self.config
            black = cfg.setdefault("settings", {}).setdefault("blacklist", [])
            wxid = contact.get("wxid", "")
            if wxid and wxid not in black:
                black.append(wxid)
                self.save_config(cfg)
            self.log("加入黑名单", target_name, wxid)
        elif action == "记录日志":
            self.log("记录", target_name, text or event.get("content", "")[:100])
        else:
            self.log("执行动作", target_name, f"{action}: {text[:60]}")


class TaskAutomationPlugin(PluginBase):
    """Scheduled/bulk operation plugin: message pushes, invitations, scans."""

    ui_type = "task"
    default_config: dict[str, Any] = {"enabled": True, "running": False, "settings": {}}

    def create_task(self, name: str, payload: dict[str, Any], schedule: dict[str, Any]) -> int:
        task = Task(id=0, plugin_id=self.plugin_id, name=name, task_type=self.plugin_id,
                    payload={**payload, "schedule": schedule}, status="pending")
        task_id = self.context.db.add_task(task)
        self.context.scheduler.schedule(task_id, schedule)
        self.context.scheduler.start()
        self.log("创建任务", name, json.dumps(schedule, ensure_ascii=False))
        return task_id

    def on_task_due(self, task: Task) -> None:
        try:
            self.execute_task(task)
            self.context.scheduler.complete(task)
            self.log("执行任务", task.name, "完成")
        except Exception as exc:  # noqa: BLE001
            self.context.db.update_task(task.id, status="failed")
            self.log("任务异常", task.name, f"{type(exc).__name__}: {exc}", "失败")

    def execute_task(self, task: Task) -> None:
        payload = task.payload or {}
        message = payload.get("message", "")
        targets = payload.get("targets", [])
        for target_type, target_id in targets:
            self.context.service.send_text(target_type, target_id, message)
        self.log("批量发送", task.name, f"{len(targets)} 个目标")


class ListManagerPlugin(PluginBase):
    ui_type = "list"
    default_config: dict[str, Any] = {"enabled": True, "running": False, "settings": {"list": []}}

    def items(self) -> list[dict[str, Any]]:
        return list(self.config.get("settings", {}).get("list", []))

    def save_items(self, items: list[dict[str, Any]]) -> None:
        cfg = self.config
        cfg.setdefault("settings", {})["list"] = items
        self.save_config(cfg)

    def add_item(self, name: str, wxid: str, note: str = "") -> None:
        items = self.items()
        if any(i.get("wxid") == wxid for i in items):
            return
        items.append({"name": name, "wxid": wxid, "note": note,
                      "added_at": datetime.now().strftime("%Y-%m-%d %H:%M")})
        self.save_items(items)

    def remove_item(self, wxid: str) -> None:
        self.save_items([i for i in self.items() if i.get("wxid") != wxid])

    def export_csv(self, path: Path) -> None:
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh)
            writer.writerow(["昵称", "wxid", "备注", "添加时间"])
            for item in self.items():
                writer.writerow([item.get("name", ""), item.get("wxid", ""), item.get("note", ""), item.get("added_at", "")])


class StatisticsPlugin(PluginBase):
    ui_type = "stats"
    default_config: dict[str, Any] = {"enabled": True, "running": False, "settings": {}}


class ContactManagerPlugin(PluginBase):
    ui_type = "contacts"
    default_config: dict[str, Any] = {
        "enabled": True, "running": False,
        "settings": {"auto_tag_rules": [], "remark_template": "[当前备注]"},
    }


class MaterialPlugin(PluginBase):
    ui_type = "material"
    default_config: dict[str, Any] = {
        "enabled": True, "running": False,
        "settings": {"materials": [
            {"id": "m1", "category": "欢迎语", "title": "新客户欢迎", "type": "text",
             "content": "您好，我是黑猫设计顾问，很高兴为您服务。请问您家准备装修的面积和风格偏好？", "keywords": "你好,咨询"},
            {"id": "m2", "category": "报价", "title": "量房预约", "type": "text",
             "content": "我们可以免费上门量房，您方便提供小区名称和期望时间吗？", "keywords": "量房,报价"},
            {"id": "m3", "category": "活动", "title": "本月活动", "type": "text",
             "content": "本月签约赠送全屋保洁与甲醛检测，名额有限。", "keywords": "活动,优惠"},
        ]},
    }

    def materials(self) -> list[dict[str, Any]]:
        return list(self.config.get("settings", {}).get("materials", []))

    def save_materials(self, items: list[dict[str, Any]]) -> None:
        cfg = self.config
        cfg.setdefault("settings", {})["materials"] = items
        self.save_config(cfg)


class ChatConsolePlugin(PluginBase):
    ui_type = "chat"
    default_config: dict[str, Any] = {
        "enabled": True, "running": False,
        "settings": {"quick_replies": [
            {"title": "问候", "content": "您好，请问有什么可以帮您？"},
            {"title": "报价", "content": "方便说一下小区和面积吗？我给您做一个初步预算。"},
            {"title": "结束语", "content": "感谢您的咨询，随时联系我。"},
        ], "alert_keywords": ["投诉", "退款", "差评"]},
    }


class BotPlugin(PluginBase):
    ui_type = "bot"
    default_config: dict[str, Any] = {
        "enabled": True, "running": False,
        "settings": {"platform": "小竹子", "api_key": "", "secret": "", "default_reply": "您好，稍后人工为您回复。",
                     "active_hours": "09:00-21:00", "reply_new_friend": True},
        "rules": [
            rule("group_message", "问候回复", "回复消息", ["你好", "在吗"], text="您好，请问需要咨询装修吗？"),
            rule("private_message", "报价关键词", "回复消息", ["报价", "多少钱"], text="方便发一下小区和面积吗？"),
        ],
    }
