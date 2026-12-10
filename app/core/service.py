"""WeChat service abstractions.

`MockWeChatService` is the default runtime: it emits deterministic, realistic
events and persists every operation, so the whole application and all plugin
workflows can be exercised without the proprietary WeChat client.

`WeCoreAdapter` is the integration seam for the original WeCore.dll export set.
It is intentionally a thin ctypes binding: the original DLL and a licensed
WeChat 2.8.0.121 installation are required, neither of which ships here.
"""
from __future__ import annotations

import ctypes
import random
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, QTimer, Signal

from .database import Database
from .models import Contact
from .native_bridge import BridgeError, NativeBridge
from .paths import app_root, default_bridge_path, default_target_root


class ServiceError(RuntimeError):
    pass


class WeChatService(QObject):
    event_received = Signal(dict)
    action_performed = Signal(dict)
    connection_changed = Signal(dict)

    def status(self) -> dict[str, Any]:
        raise NotImplementedError

    def start(self) -> None:
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError

    def send_text(self, target_type: str, target_id: str, text: str, msg_type: str = "text") -> dict[str, Any]:
        raise NotImplementedError

    def accept_friend(self, contact_id: str) -> dict[str, Any]:
        raise NotImplementedError

    def add_friend_request(self, contact_id: str, message: str = "") -> dict[str, Any]:
        raise NotImplementedError

    def reject_friend(self, contact_id: str) -> dict[str, Any]:
        raise NotImplementedError

    def delete_friend(self, contact_id: str) -> dict[str, Any]:
        raise NotImplementedError

    def set_remark(self, contact_id: str, remark: str) -> dict[str, Any]:
        raise NotImplementedError

    def invite_members(self, group_id: str, contact_ids: list[str]) -> dict[str, Any]:
        raise NotImplementedError

    def remove_member(self, group_id: str, contact_id: str) -> dict[str, Any]:
        raise NotImplementedError

    def set_group_name(self, group_id: str, name: str) -> dict[str, Any]:
        raise NotImplementedError

    def set_group_announcement(self, group_id: str, text: str) -> dict[str, Any]:
        raise NotImplementedError

    def accept_group_invite(self, group_id: str) -> dict[str, Any]:
        raise NotImplementedError


class MockWeChatService(WeChatService):
    """Local simulation with a live event stream and full persistence."""

    def __init__(self, db: Database, seed: int = 20261207):
        super().__init__()
        self.db = db
        self.rng = random.Random(seed)
        self._connected = False
        self._timer = QTimer(self)
        self._timer.setInterval(3200)
        self._timer.timeout.connect(self._tick)
        self._counter = 0
        self._pending = 0

    # ------------------------------------------------------------------ status
    def status(self) -> dict[str, Any]:
        return {
            "connected": self._connected,
            "mode": "mock",
            "nickname": "黑猫企业版（演示）",
            "wxid": "wx_demo_001",
            "wechat_version": "2.8.0.121",
            "detail": "Mock 服务：本地事件流，所有操作写入 SQLite",
        }

    def start(self) -> None:
        self._connected = True
        self._timer.start()
        self.connection_changed.emit(self.status())

    def stop(self) -> None:
        self._connected = False
        self._timer.stop()
        self.connection_changed.emit(self.status())

    # ------------------------------------------------------------------ events
    def _tick(self) -> None:
        if not self._connected:
            return
        self._counter += 1
        kind = self.rng.choices(
            ["group_message", "private_message", "friend_request", "member_joined", "member_left",
             "group_invite", "room_name_changed"],
            weights=[46, 22, 9, 8, 5, 4, 6],
        )[0]
        event = self._build_event(kind)
        if event:
            self.event_received.emit(event)

    def _new_contact(self, prefix: str = "新朋友") -> Contact:
        self._pending += 1
        cid = f"p{self._pending:04d}"
        name = f"{prefix}{self._pending:02d}"
        c = Contact(id=cid, wxid=f"wx_new_{self._pending:04d}", nickname=name,
                    source=self.rng.choice(["扫一扫", "手机号", "群聊", "名片分享"]),
                    friend_since=datetime.now().strftime("%Y-%m-%d"))
        self.db.upsert_contact(c)
        return c

    def _contact_dict(self, c: Contact, role: str = "") -> dict[str, Any]:
        data = {"id": c.id, "wxid": c.wxid, "nickname": c.nickname, "remark": c.remark,
                "tags": c.tags, "source": c.source, "is_zombie": c.is_zombie}
        if role:
            data["role"] = role
        return data

    def _group_dict(self, g) -> dict[str, Any]:
        return {"id": g.id, "name": g.name, "owner_id": g.owner_id, "member_count": g.member_count,
                "protected_name": g.protected_name}

    def _build_event(self, kind: str) -> dict[str, Any] | None:
        groups = self.db.groups()
        contacts = self.db.contacts()
        if not groups or not contacts:
            return None
        g = self.rng.choice(groups)
        members = self.db.group_members(g.id)
        if kind in ("group_message", "member_left", "room_name_changed") and not members:
            return None
        text_pool = [
            "新人报到，请多关照", "请问这个户型半包大概多少", "收到，谢谢老板", "周末能安排量房吗",
            "这个材料环保等级是多少", "最近有什么优惠活动", "已经通过一下好友", "签到",
            "https://example.com/activity", "老板发个定位", "我家 120 平，想了解一下全包",
        ]
        if kind == "group_message":
            msg_type = self.rng.choices(["text", "link", "card", "miniprogram", "video", "file"],
                                        weights=[72, 10, 6, 5, 4, 3])[0]
            content = {"text": self.rng.choice(text_pool), "link": "https://example.com/article/2026",
                       "card": "名片：" + self.rng.choice(contacts).nickname,
                       "miniprogram": "小程序：装修报价计算器", "video": "视频：工地实拍.mp4",
                       "file": "文件：报价单.pdf"}[msg_type]
            m, c = self.rng.choice(members)
            return {"type": "group_message", "group": self._group_dict(g),
                    "contact": self._contact_dict(c, m.role),
                    "msg_type": msg_type, "content": content, "ts": datetime.now().isoformat()}
        if kind == "private_message":
            c = self.rng.choice(contacts)
            return {"type": "private_message", "contact": self._contact_dict(c), "msg_type": "text",
                    "content": self.rng.choice(text_pool), "ts": datetime.now().isoformat()}
        if kind == "friend_request":
            c = self._new_contact("意向客户")
            return {"type": "friend_request", "contact": self._contact_dict(c),
                    "verify_msg": self.rng.choice(["我是业主，想咨询装修", "朋友推荐", "看到你的视频",
                                                   "想了解一下报价", "你好"]),
                    "source": c.source, "ts": datetime.now().isoformat()}
        if kind == "member_joined":
            existing = [c for c in contacts if c.id not in {m.contact_id for m, _ in members}]
            if existing and self.rng.random() < 0.45:
                c = self.rng.choice(existing)
            else:
                c = self._new_contact("新群友")
            self.db.add_member(g.id, c.id)
            return {"type": "member_joined", "group": self._group_dict(g),
                    "contact": self._contact_dict(c, "member"),
                    "inviter": self.rng.choice(members)[1].nickname, "ts": datetime.now().isoformat()}
        if kind == "member_left":
            m, c = self.rng.choice(members)
            if m.role == "owner":
                return None
            return {"type": "member_left", "group": self._group_dict(g), "contact": self._contact_dict(c),
                    "ts": datetime.now().isoformat()}
        if kind == "group_invite":
            return {"type": "group_invite", "group": self._group_dict(g),
                    "inviter": self.rng.choice(contacts).nickname, "ts": datetime.now().isoformat()}
        if kind == "room_name_changed":
            old = g.name
            return {"type": "room_name_changed", "group": self._group_dict(g), "old_name": old,
                    "new_name": old + "（新）", "ts": datetime.now().isoformat()}
        return None

    # -------------------------------------------------------------- operations
    def send_text(self, target_type: str, target_id: str, text: str, msg_type: str = "text") -> dict[str, Any]:
        if not self._connected:
            return {"ok": False, "message": "微信未连接"}
        if not text.strip():
            return {"ok": False, "message": "消息内容为空"}
        msg_id = self.db.add_message(target_type, target_id, "me", msg_type, text, "out")
        result = {"ok": True, "message": f"已发送到 {target_id}", "msg_id": msg_id}
        self.action_performed.emit({"action": "send_text", "target_type": target_type,
                                    "target_id": target_id, "text": text})
        return result

    def accept_friend(self, contact_id: str) -> dict[str, Any]:
        c = self.db.contact(contact_id)
        if not c:
            return {"ok": False, "message": "联系人不存在"}
        c.source = c.source or "好友请求"
        self.db.upsert_contact(c)
        self.action_performed.emit({"action": "accept_friend", "contact_id": contact_id})
        self.event_received.emit({"type": "friend_added", "contact": self._contact_dict(c),
                                  "ts": datetime.now().isoformat()})
        return {"ok": True, "message": f"已通过 {c.display_name} 的好友请求"}

    def add_friend_request(self, contact_id: str, message: str = "") -> dict[str, Any]:
        c = self.db.contact(contact_id)
        if not c:
            return {"ok": False, "message": "联系人不存在"}
        self.db.add_log("service", "发送好友申请", c.display_name, message or "请求添加好友", "成功")
        self.action_performed.emit({"action": "add_friend", "contact_id": contact_id, "message": message})
        return {"ok": True, "message": f"已向 {c.display_name} 发送好友申请"}

    def reject_friend(self, contact_id: str) -> dict[str, Any]:
        return {"ok": True, "message": "已忽略好友请求"}

    def delete_friend(self, contact_id: str) -> dict[str, Any]:
        self.db.delete_contact(contact_id)
        self.action_performed.emit({"action": "delete_friend", "contact_id": contact_id})
        return {"ok": True, "message": "已删除好友"}

    def set_remark(self, contact_id: str, remark: str) -> dict[str, Any]:
        c = self.db.contact(contact_id)
        if not c:
            return {"ok": False, "message": "联系人不存在"}
        c.remark = remark
        self.db.upsert_contact(c)
        return {"ok": True, "message": "备注已更新"}

    def invite_members(self, group_id: str, contact_ids: list[str]) -> dict[str, Any]:
        g = self.db.group(group_id)
        if not g:
            return {"ok": False, "message": "群不存在"}
        for cid in contact_ids:
            self.db.add_member(group_id, cid)
        self.db.add_log("service", "邀请入群", g.name, f"邀请 {len(contact_ids)} 人", "成功")
        self.action_performed.emit({"action": "invite", "group_id": group_id, "count": len(contact_ids)})
        return {"ok": True, "message": f"已向 {len(contact_ids)} 人发送群邀请"}

    def remove_member(self, group_id: str, contact_id: str) -> dict[str, Any]:
        g = self.db.group(group_id)
        c = self.db.contact(contact_id)
        if not g or not c:
            return {"ok": False, "message": "群或成员不存在"}
        self.db.remove_member(group_id, contact_id)
        self.db.add_log("service", "移出群成员", g.name, c.display_name, "成功")
        self.action_performed.emit({"action": "remove_member", "group_id": group_id, "contact_id": contact_id})
        return {"ok": True, "message": f"已将 {c.display_name} 移出群聊"}

    def set_group_name(self, group_id: str, name: str) -> dict[str, Any]:
        g = self.db.group(group_id)
        if not g:
            return {"ok": False, "message": "群不存在"}
        self.db.conn.execute("UPDATE groups SET name=? WHERE id=?", (name, group_id))
        self.db.conn.commit()
        return {"ok": True, "message": "群名称已修改"}

    def set_group_announcement(self, group_id: str, text: str) -> dict[str, Any]:
        g = self.db.group(group_id)
        if not g:
            return {"ok": False, "message": "群不存在"}
        self.db.conn.execute("UPDATE groups SET announcement=? WHERE id=?", (text, group_id))
        self.db.conn.commit()
        return {"ok": True, "message": "群公告已更新"}

    def accept_group_invite(self, group_id: str) -> dict[str, Any]:
        return {"ok": True, "message": "已接受群邀请"}

    def create_group(self, name: str, member_ids: list[str]) -> dict[str, Any]:
        gid = "g" + uuid.uuid4().hex[:6]
        self.db.conn.execute("INSERT INTO groups(id,name,owner_id,member_count,announcement,protected_name) VALUES(?,?,?,?,?,?)",
                             (gid, name, "me", 0, "", name))
        for cid in member_ids:
            self.db.add_member(gid, cid)
        self.db.conn.commit()
        return {"ok": True, "message": "群聊已创建", "group_id": gid}


class NativeWeChatService(WeChatService):
    """Real WeChat service over the 32-bit QWeBasic bridge.

    The original application is a 32-bit Qt5 client; this process is 64-bit.
    `NativeBridge` owns the x86 helper process and this class translates the
    application's service contract into bridge commands.  Only operations that
    have a verified QWeBasic entry point are exposed; the rest fail closed with
    an explicit message rather than pretending to have run.
    """

    def __init__(self, db: Database, settings):
        super().__init__()
        self.db = db
        self.settings = settings
        self.bridge: NativeBridge | None = None
        self._connected = False
        self._last_status: dict[str, Any] = {}
        self._event_timer = QTimer(self)
        self._event_timer.setInterval(1200)
        self._event_timer.timeout.connect(self._poll_native_events)

    # ------------------------------------------------------------------ config
    def _target_root(self) -> Path:
        text = str(self.settings.get("wechat.target_root", "") or "").strip()
        candidate = Path(text) if text else default_target_root()
        if not candidate.exists():
            candidate = default_target_root()
        return candidate

    def _bridge_path(self) -> Path:
        text = str(self.settings.get("wechat.bridge_path", "") or "").strip()
        candidate = Path(text) if text else default_bridge_path()
        if not candidate.exists():
            candidate = default_bridge_path()
        return candidate

    # ------------------------------------------------------------------ status
    def status(self) -> dict[str, Any]:
        if self.bridge is None:
            return {
                "connected": False, "mode": "native", "nickname": "", "wxid": "",
                "wechat_version": str(self.settings.get("wechat.version", "2.8.0.121")),
                "pid": -1, "detail": f"真实桥接未启动；目标目录：{self._target_root()}",
            }
        try:
            data = self.bridge.status()
        except BridgeError as exc:
            return {"connected": False, "mode": "native", "nickname": "", "wxid": "",
                    "wechat_version": "", "pid": -1, "detail": f"桥接状态读取失败：{exc}"}
        self._last_status = data
        # New bridges report has_contacts.  The contact tree is the reliable
        # login proof; qwb_login alone can be true from a bare debug attach.
        self._connected = bool(data.get("has_contacts", data.get("connected")))
        return {
            "connected": self._connected, "mode": "native",
            "nickname": str(data.get("nickname", "") or ""),
            "wxid": str(data.get("wxid", "") or ""),
            "wechat_version": str(data.get("wechat_version", "") or ""),
            "pid": int(data.get("pid", -1) or -1),
            "has_contacts": bool(data.get("has_contacts", False)),
            "debug_attached": bool(data.get("debug_attached", False)),
            "detail": str(data.get("detail", "QWeBasic 已加载")),
        }

    def start(self) -> None:
        if self.bridge is not None:
            return
        bridge_path = self._bridge_path()
        target_root = self._target_root()
        if not bridge_path.exists():
            raise ServiceError(f"真实桥接程序不存在：{bridge_path}（请先运行 bridge\\build_bridge.ps1）")
        if not target_root.exists():
            raise ServiceError(f"目标应用目录不存在：{target_root}")
        self.bridge = NativeBridge(bridge_path, target_root)
        try:
            self.bridge.start()
            self.bridge.start_work()
            self._connected = bool(self.status().get("connected"))
        except BridgeError as exc:
            self.bridge.stop()
            self.bridge = None
            raise ServiceError(f"真实微信桥接启动失败：{exc}") from exc
        if self._connected:
            try:
                self.sync_groups()
            except Exception:
                pass
            try:
                self.sync_contacts()
            except Exception:
                pass
        self._event_timer.start()
        self.connection_changed.emit(self.status())

    def stop(self) -> None:
        self._event_timer.stop()
        if self.bridge is not None:
            # Do not stop_work() or kill the bridge here.  The helper owns the
            # only DebugActiveProcess session on WeChat; killing it on window
            # close makes WeChat restart and forces a new QR scan.  Keep the
            # shared helper alive and let the next app instance reuse its port.
            self.bridge.detach()
            self.bridge = None
        self._connected = False
        self.connection_changed.emit(self.status())

    # -------------------------------------------------------------- resolution
    def _target_wxid(self, target_type: str, target_id: str) -> tuple[str, str]:
        if target_type == "contact":
            contact = self.db.contact(target_id)
            if not contact:
                return "", "联系人不存在"
            return contact.wxid or target_id, ""
        if target_type == "group":
            group = self.db.group(target_id)
            if not group:
                return "", "群不存在"
            return group.wxid or group.id, ""
        return target_id, ""

    # -------------------------------------------------------------- native sync
    def _poll_native_events(self) -> None:
        if self.bridge is None:
            return
        try:
            current = self.bridge.status()
        except BridgeError:
            return
        connected = bool(current.get("has_contacts", current.get("connected")))
        if connected != self._connected:
            self._connected = connected
            self._last_status = current
            self.connection_changed.emit(self.status())
            if connected:
                # The user may have scanned the QR code after the app opened.
                # Pull the real contact tree once the login becomes visible.
                try:
                    self.sync_groups()
                except Exception:  # noqa: BLE001
                    pass
                try:
                    self.sync_contacts()
                except Exception:  # noqa: BLE001
                    pass
        if not connected:
            return
        try:
            data = self.bridge.poll_events()
        except BridgeError:
            return
        for raw in data.get("events", []) or []:
            event = {
                "type": "native_event",
                "event_type": int(raw.get("type", 0) or 0),
                "param2": int(raw.get("param2", 0) or 0),
                "param3": int(raw.get("param3", 0) or 0),
                "ts": datetime.now().isoformat(),
            }
            self.event_received.emit(event)

    def sync_groups(self) -> dict[str, Any]:
        """Pull the real room id list and upsert group rows by wxid."""
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录：请在微信窗口扫码登录后重试"}
        try:
            data = self.bridge.get_rooms()  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        parsed: list[tuple[str, str]] = []
        for item in data.get("rooms") or []:
            if isinstance(item, dict):
                wxid = str(item.get("wxid", "")).strip()
                name = str(item.get("name") or item.get("nickname") or wxid).strip()
            else:
                wxid = str(item).strip()
                name = wxid
            if wxid:
                parsed.append((wxid, name or wxid))
        for wxid, name in parsed:
            self.db.upsert_group(wxid=wxid, name=name)
        self.action_performed.emit({"action": "sync_groups", "count": len(parsed), "mode": "native"})
        return {"ok": True, "message": f"已同步 {len(parsed)} 个真实微信群", "count": len(parsed)}

    def sync_group_members(self, group_id: str) -> dict[str, Any]:
        """Pull members for one group and upsert contacts/members locally."""
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录：请在微信窗口扫码登录后重试"}
        group = self.db.group(group_id)
        if not group:
            return {"ok": False, "message": "群不存在"}
        target = group.wxid or ""
        if not target:
            return {"ok": False, "message": "群缺少真实微信群 wxid"}
        try:
            data = self.bridge.get_members(target)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        members = [str(item) for item in (data.get("members") or []) if str(item).strip()]
        if not members:
            return {"ok": False, "message": "当前微信版本未返回该群成员数据（群列表与通讯录同步不受影响）", "count": 0}
        for wxid in members:
            contact = self.db.contact_by_wxid(wxid)
            if contact is None:
                contact = self.db.upsert_contact(wxid=wxid, nickname=wxid, source="真实微信群同步")
            self.db.add_member(group.id, contact.id)
        self.action_performed.emit({"action": "sync_group_members", "group_id": group.id,
                                    "count": len(members), "mode": "native"})
        return {"ok": True, "message": f"已同步 {len(members)} 位群成员", "count": len(members)}

    def sync_contacts(self) -> dict[str, Any]:
        """Pull the real WeChat contact tree into the local contact book."""
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录：请在微信窗口扫码登录后重试"}
        try:
            data = self.bridge.get_contacts()  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        total = 0
        for raw in data.get("contacts") or []:
            if not isinstance(raw, dict):
                continue
            wxid = str(raw.get("wxid", "")).strip()
            if not wxid or wxid.endswith("@chatroom"):
                continue
            nickname = str(raw.get("nickname", "")).strip()
            remark = str(raw.get("remark", "")).strip()
            existing = self.db.contact_by_wxid(wxid)
            self.db.upsert_contact(
                wxid=wxid,
                nickname=nickname or (existing.nickname if existing else wxid),
                remark=remark or (existing.remark if existing else ""),
                tags=existing.tags if existing else [],
                source=(existing.source if existing else "真实微信通讯录"),
                friend_since=existing.friend_since if existing else "",
            )
            total += 1
        if total:
            self.db.purge_seed_data()
        self.action_performed.emit({"action": "sync_contacts", "count": total, "mode": "native"})
        return {"ok": True, "message": f"已同步 {total} 位真实微信联系人", "count": total}

    # -------------------------------------------------------------- operations
    def send_text(self, target_type: str, target_id: str, text: str, msg_type: str = "text") -> dict[str, Any]:
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录：请在微信窗口扫码登录后重试"}
        if not text.strip():
            return {"ok": False, "message": "消息内容为空"}
        target, error = self._target_wxid(target_type, target_id)
        if error:
            return {"ok": False, "message": error}
        if not target or (target.startswith(("g", "c")) and not target.startswith("wxid_")):
            return {"ok": False, "message": f"目标 {target_id} 缺少真实微信 wxid；请在群/联系人中填写真实 wxid"}
        try:
            if msg_type == "text":
                result = self.bridge.send_text(target, text)  # type: ignore[union-attr]
            elif msg_type == "card":
                wxid, _, nickname = text.partition("|")
                result = self.bridge.send_msg(target, wxid.strip(), "card",
                                              card_wxid=wxid.strip(),
                                              card_nickname=nickname.strip() or wxid.strip())  # type: ignore[union-attr]
            elif msg_type == "link":
                url, _, title = text.partition("|")
                result = self.bridge.send_msg(target, url.strip(), "link", title=title.strip())  # type: ignore[union-attr]
            elif msg_type == "miniprogram":
                parts = text.split("|")
                url = parts[0].strip()
                title = parts[1].strip() if len(parts) > 1 else "小程序"
                page = parts[2].strip() if len(parts) > 2 else "pages/index/index"
                appid = parts[3].strip() if len(parts) > 3 else ""
                username = parts[4].strip() if len(parts) > 4 else ""
                result = self.bridge.send_msg(target, url, "miniprogram", title=title,
                                              page=page, appid=appid, username=username)  # type: ignore[union-attr]
            else:
                result = self.bridge.send_msg(target, text, msg_type)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        if not result.get("ok", True):
            return {"ok": False, "message": str(result.get("message", "发送失败"))}
        msg_id = self.db.add_message(target_type, target_id, "me", msg_type, text, "out")
        self.action_performed.emit({"action": "send_text", "target_type": target_type,
                                    "target_id": target_id, "text": text, "msg_type": msg_type,
                                    "mode": "native"})
        return {"ok": True, "message": f"已通过真实微信发送到 {target}", "msg_id": msg_id}

    def set_group_announcement(self, group_id: str, text: str) -> dict[str, Any]:
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录：请在微信窗口扫码登录后重试"}
        group = self.db.group(group_id)
        if not group:
            return {"ok": False, "message": "群不存在"}
        target = group.wxid or group.id
        if not target or (target.startswith("g") and not target.startswith("wxid_")):
            return {"ok": False, "message": f"群 {group.name} 缺少真实微信群 wxid；请先在群设置中填写"}
        try:
            result = self.bridge.set_room_announcement(target, text)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        if not result.get("ok", True):
            return {"ok": False, "message": str(result.get("message", "群公告发送失败"))}
        self.db.conn.execute("UPDATE groups SET announcement=? WHERE id=?", (text, group_id))
        self.db.conn.commit()
        return {"ok": True, "message": "群公告已通过真实微信更新"}

    def accept_friend(self, contact_id: str) -> dict[str, Any]:
        contact = self.db.contact(contact_id)
        if not contact:
            return {"ok": False, "message": "联系人不存在"}
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录"}
        try:
            result = self.bridge.accept_friend(contact.wxid)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        return {"ok": bool(result.get("ok", True)), "message": str(result.get("message", "已通过好友验证"))}

    def add_friend_request(self, contact_id: str, message: str = "") -> dict[str, Any]:
        contact = self.db.contact(contact_id)
        if not contact:
            return {"ok": False, "message": "联系人不存在"}
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录"}
        try:
            result = self.bridge.add_friend(contact.wxid, message)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        return {"ok": bool(result.get("ok", True)), "message": str(result.get("message", "已提交好友申请"))}

    def reject_friend(self, contact_id: str) -> dict[str, Any]:
        return {"ok": False, "message": "真实桥接尚未接入忽略好友请求"}

    def delete_friend(self, contact_id: str) -> dict[str, Any]:
        contact = self.db.contact(contact_id)
        if not contact:
            return {"ok": False, "message": "联系人不存在"}
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录"}
        try:
            result = self.bridge.delete_friend(contact.wxid)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        return {"ok": bool(result.get("ok", True)), "message": str(result.get("message", "已删除好友"))}

    def set_remark(self, contact_id: str, remark: str) -> dict[str, Any]:
        contact = self.db.contact(contact_id)
        if not contact:
            return {"ok": False, "message": "联系人不存在"}
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录"}
        try:
            result = self.bridge.set_remark(contact.wxid, remark)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        if result.get("ok", True):
            contact.remark = remark
            self.db.upsert_contact(contact)
        return {"ok": bool(result.get("ok", True)), "message": str(result.get("message", "备注已更新"))}

    def invite_members(self, group_id: str, contact_ids: list[str]) -> dict[str, Any]:
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录：请在微信窗口扫码登录后重试"}
        group = self.db.group(group_id)
        if not group:
            return {"ok": False, "message": "群不存在"}
        target_group = group.wxid or ""
        if not target_group:
            return {"ok": False, "message": "群缺少真实微信群 wxid"}
        members: list[str] = []
        missing: list[str] = []
        for contact_id in contact_ids:
            contact = self.db.contact(contact_id)
            if not contact or not contact.wxid:
                missing.append(contact_id)
                continue
            members.append(contact.wxid)
        if not members:
            return {"ok": False, "message": "没有可用的真实微信 wxid"}
        try:
            result = self.bridge.invite_members(target_group, members)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        if not result.get("ok", True):
            return {"ok": False, "message": str(result.get("message", "邀请入群失败"))}
        for contact_id in contact_ids:
            if contact_id not in missing:
                self.db.add_member(group_id, contact_id)
        invited = int(result.get("invited", len(members)) or 0)
        self.action_performed.emit({"action": "invite_members", "group_id": group_id,
                                    "count": invited, "mode": "native"})
        message = f"已通过真实微信提交 {invited} 人入群邀请"
        if missing:
            message += f"；{len(missing)} 个联系人缺少 wxid 已跳过"
        return {"ok": True, "message": message, "count": invited}

    def remove_member(self, group_id: str, contact_id: str) -> dict[str, Any]:
        group = self.db.group(group_id)
        contact = self.db.contact(contact_id)
        if not group or not contact:
            return {"ok": False, "message": "群或成员不存在"}
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录"}
        target_group = group.wxid or group.id
        if not target_group or target_group.startswith("g"):
            return {"ok": False, "message": "群缺少真实微信群 wxid"}
        try:
            result = self.bridge.remove_member(target_group, contact.wxid)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        if result.get("ok", True):
            self.db.remove_member(group_id, contact_id)
        return {"ok": bool(result.get("ok", True)), "message": str(result.get("message", "已移出群成员"))}

    def set_group_name(self, group_id: str, name: str) -> dict[str, Any]:
        group = self.db.group(group_id)
        if not group:
            return {"ok": False, "message": "群不存在"}
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录"}
        target_group = group.wxid or group.id
        if not target_group or target_group.startswith("g"):
            return {"ok": False, "message": "群缺少真实微信群 wxid"}
        try:
            result = self.bridge.set_room_name(target_group, name)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        if result.get("ok", True):
            self.db.conn.execute("UPDATE groups SET name=? WHERE id=?", (name, group_id))
            self.db.conn.commit()
        return {"ok": bool(result.get("ok", True)), "message": str(result.get("message", "群名称已修改"))}

    def accept_group_invite(self, group_id: str) -> dict[str, Any]:
        if not self._connected:
            return {"ok": False, "message": "真实微信未登录：请在微信窗口扫码登录后重试"}
        group = self.db.group(group_id)
        if not group or not group.wxid:
            return {"ok": False, "message": "群不存在或缺少真实微信群 wxid"}
        try:
            result = self.bridge.accept_group_invite(group.wxid)  # type: ignore[union-attr]
        except BridgeError as exc:
            return {"ok": False, "message": str(exc)}
        return {"ok": bool(result.get("ok", True)), "message": str(result.get("message", "已提交接受群邀请"))}


class WeCoreAdapter(WeChatService):
    """ctypes boundary over the original WeCore.dll export surface.

    The export list is reproduced from the shipped `WeCore.dll`; the DLL itself
    is not distributed with this replica. Every call fails closed until
    `connect()` succeeds against a real WeChat installation.
    """

    REQUIRED_EXPORTS = [
        "IsWeChatLogin", "LaunchWeChat", "WeChatLoginWnd", "WeChatPid", "Logout", "QueryQRCode",
        "SendMsg", "ForwardMsg", "RevokeMsg", "GetChatRoomMsg", "GetFavItemMsg",
        "AcceptFriend", "AddFriend", "DeleteFriend", "ModifyAddFriendMsg", "SetRemark", "RequestUserDetail",
        "AddNewRoom", "InviteToRoom", "DelRoomMember", "SetRoomName", "SetRoomAnnouncement", "GetRoomInfo",
        "Append", "Do", "Next", "SetDelayTime", "SetSendMsgInterval",
    ]

    def __init__(self, dll_path: Path | None = None, db: Database | None = None):
        super().__init__()
        self.db = db
        self.dll_path = dll_path or (app_root() / "WeCore" / "WeCore.dll")
        self.dll: Any = None

    def status(self) -> dict[str, Any]:
        available = self.dll is not None
        return {"connected": available, "mode": "wecore", "nickname": "", "wxid": "",
                "wechat_version": "2.8.0.121",
                "detail": "WeCore 已加载" if available else f"未找到 {self.dll_path}"}

    def connect(self) -> None:
        if not self.dll_path.exists():
            raise ServiceError(f"WeCore.dll 不存在：{self.dll_path}")
        self.dll = ctypes.WinDLL(str(self.dll_path))  # type: ignore[attr-defined]
        missing = [name for name in self.REQUIRED_EXPORTS if not hasattr(self.dll, name)]
        if missing:
            raise ServiceError("WeCore 导出缺失：" + ", ".join(missing))

    def start(self) -> None:
        raise ServiceError("WeCoreAdapter 需要真实微信 2.8.0.121 与授权环境")

    def stop(self) -> None:
        self.dll = None

    def _guard(self) -> None:
        if self.dll is None:
            raise ServiceError("WeCore 未连接")

    def send_text(self, target_type: str, target_id: str, text: str, msg_type: str = "text") -> dict[str, Any]:
        self._guard()
        self.dll.SendMsg(target_id.encode("utf-8"), text.encode("utf-8"))  # type: ignore[attr-defined]
        return {"ok": True, "message": "已提交 WeCore.SendMsg"}
