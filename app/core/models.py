"""Domain models shared by plugins, services and UI."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Contact:
    id: str
    wxid: str
    nickname: str
    remark: str = ""
    tags: list[str] = field(default_factory=list)
    source: str = ""
    friend_since: str = ""
    is_zombie: bool = False
    gender: str = ""
    region: str = ""
    avatar: str = ""

    @property
    def display_name(self) -> str:
        return self.remark or self.nickname


@dataclass
class Group:
    id: str
    name: str
    owner_id: str
    member_count: int = 0
    announcement: str = ""
    protected_name: str = ""
    wxid: str = ""


@dataclass
class Member:
    group_id: str
    contact_id: str
    role: str = "member"  # owner / admin / member
    join_time: str = ""
    points: int = 0
    last_active: str = ""


@dataclass
class Message:
    id: int
    conversation_type: str  # group / contact
    conversation_id: str
    sender_id: str
    msg_type: str  # text / image / link / card / file / video / miniprogram / system
    content: str
    created_at: str = ""
    direction: str = "in"  # in / out


@dataclass
class Task:
    id: int
    plugin_id: str
    name: str
    task_type: str
    payload: dict[str, Any] = field(default_factory=dict)
    status: str = "pending"  # pending / running / done / failed / paused
    next_run: str = ""
    created_at: str = ""
    updated_at: str = ""


@dataclass
class LogEntry:
    id: int
    plugin_id: str
    action: str
    target: str
    detail: str
    result: str
    created_at: str


@dataclass
class Account:
    id: str
    wxid: str
    nickname: str
    status: str = "offline"
    avatar: str = ""
