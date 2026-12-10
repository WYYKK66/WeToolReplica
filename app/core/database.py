"""SQLite persistence: contacts, groups, messages, tasks, logs and plugin state."""
from __future__ import annotations

import json
import random
import sqlite3
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

from .models import Contact, Group, LogEntry, Member, Message, Task
from .paths import data_dir


SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id TEXT PRIMARY KEY, wxid TEXT, nickname TEXT, status TEXT DEFAULT 'offline', avatar TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS contacts (
    id TEXT PRIMARY KEY, wxid TEXT UNIQUE, nickname TEXT, remark TEXT DEFAULT '',
    tags TEXT DEFAULT '[]', source TEXT DEFAULT '', friend_since TEXT DEFAULT '',
    is_zombie INTEGER DEFAULT 0, gender TEXT DEFAULT '', region TEXT DEFAULT '', avatar TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS groups (
    id TEXT PRIMARY KEY, name TEXT, owner_id TEXT, member_count INTEGER DEFAULT 0,
    announcement TEXT DEFAULT '', protected_name TEXT DEFAULT '', wxid TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS members (
    group_id TEXT, contact_id TEXT, role TEXT DEFAULT 'member', join_time TEXT DEFAULT '',
    points INTEGER DEFAULT 0, last_active TEXT DEFAULT '', PRIMARY KEY (group_id, contact_id)
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_type TEXT, conversation_id TEXT,
    sender_id TEXT, msg_type TEXT, content TEXT, created_at TEXT, direction TEXT DEFAULT 'in'
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT, plugin_id TEXT, name TEXT, task_type TEXT,
    payload TEXT DEFAULT '{}', status TEXT DEFAULT 'pending', next_run TEXT DEFAULT '',
    created_at TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT, plugin_id TEXT, action TEXT, target TEXT,
    detail TEXT, result TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT);
CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_type, conversation_id);
CREATE INDEX IF NOT EXISTS idx_logs_plugin ON logs(plugin_id);
"""


class Database:
    def __init__(self, path: Path | None = None):
        self.path = path or (data_dir() / "wetool.db")
        self.conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA)
        self._ensure_column("groups", "wxid", "TEXT DEFAULT ''")
        self.conn.commit()
        self.seed_if_empty()

    # ------------------------------------------------------------------ basics
    def close(self) -> None:
        self.conn.close()

    def _now(self) -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _ensure_column(self, table: str, column: str, decl: str) -> None:
        columns = [r[1] for r in self.conn.execute(f"PRAGMA table_info({table})")]
        if column not in columns:
            self.conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")

    def kv_get(self, key: str, default: str = "") -> str:
        row = self.conn.execute("SELECT value FROM kv WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def kv_set(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO kv(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )
        self.conn.commit()

    # ---------------------------------------------------------------- contacts
    def contacts(self, search: str = "") -> list[Contact]:
        sql = "SELECT * FROM contacts"
        args: list[Any] = []
        if search:
            sql += " WHERE nickname LIKE ? OR remark LIKE ? OR wxid LIKE ?"
            args = [f"%{search}%"] * 3
        sql += " ORDER BY nickname"
        rows = self.conn.execute(sql, args).fetchall()
        return [self._contact(r) for r in rows]

    def contact(self, contact_id: str) -> Contact | None:
        row = self.conn.execute("SELECT * FROM contacts WHERE id=?", (contact_id,)).fetchone()
        return self._contact(row) if row else None

    def contact_by_wxid(self, wxid: str) -> Contact | None:
        row = self.conn.execute("SELECT * FROM contacts WHERE wxid=?", (wxid,)).fetchone()
        return self._contact(row) if row else None

    def _contact(self, row: sqlite3.Row) -> Contact:
        return Contact(
            id=row["id"], wxid=row["wxid"], nickname=row["nickname"], remark=row["remark"],
            tags=json.loads(row["tags"] or "[]"), source=row["source"], friend_since=row["friend_since"],
            is_zombie=bool(row["is_zombie"]), gender=row["gender"], region=row["region"], avatar=row["avatar"],
        )

    def upsert_contact(self, c: Contact | None = None, **kwargs: Any) -> Contact:
        if c is None:
            wxid = str(kwargs.get("wxid", "")).strip()
            row = self.conn.execute("SELECT * FROM contacts WHERE wxid=?", (wxid,)).fetchone()
            c = Contact(
                id=row["id"] if row else "c" + uuid.uuid4().hex[:10],
                wxid=wxid,
                nickname=str(kwargs.get("nickname", "")),
                remark=str(kwargs.get("remark", "")),
                tags=list(kwargs.get("tags", [])),
                source=str(kwargs.get("source", "")),
                friend_since=str(kwargs.get("friend_since", "")),
                is_zombie=bool(kwargs.get("is_zombie", False)),
                gender=str(kwargs.get("gender", "")),
                region=str(kwargs.get("region", "")),
                avatar=str(kwargs.get("avatar", "")),
            )
        self.conn.execute(
            """INSERT INTO contacts(id,wxid,nickname,remark,tags,source,friend_since,is_zombie,gender,region,avatar)
               VALUES(?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET nickname=excluded.nickname, remark=excluded.remark,
               tags=excluded.tags, is_zombie=excluded.is_zombie, avatar=excluded.avatar""",
            (c.id, c.wxid, c.nickname, c.remark, json.dumps(c.tags, ensure_ascii=False),
             c.source, c.friend_since, int(c.is_zombie), c.gender, c.region, c.avatar),
        )
        self.conn.commit()
        return c

    def delete_contact(self, contact_id: str) -> None:
        self.conn.execute("DELETE FROM contacts WHERE id=?", (contact_id,))
        self.conn.execute("DELETE FROM members WHERE contact_id=?", (contact_id,))
        self.conn.commit()

    def set_contact_tags(self, contact_id: str, tags: Iterable[str]) -> None:
        self.conn.execute("UPDATE contacts SET tags=? WHERE id=?", (json.dumps(list(tags), ensure_ascii=False), contact_id))
        self.conn.commit()

    # ------------------------------------------------------------------ groups
    def groups(self) -> list[Group]:
        rows = self.conn.execute("SELECT * FROM groups ORDER BY name").fetchall()
        return [Group(id=r["id"], name=r["name"], owner_id=r["owner_id"], member_count=r["member_count"],
                      announcement=r["announcement"], protected_name=r["protected_name"],
                      wxid=r["wxid"] or "") for r in rows]

    def group(self, group_id: str) -> Group | None:
        r = self.conn.execute("SELECT * FROM groups WHERE id=?", (group_id,)).fetchone()
        if not r:
            return None
        return Group(id=r["id"], name=r["name"], owner_id=r["owner_id"], member_count=r["member_count"],
                     announcement=r["announcement"], protected_name=r["protected_name"],
                     wxid=r["wxid"] or "")

    def set_group_wxid(self, group_id: str, wxid: str) -> None:
        self.conn.execute("UPDATE groups SET wxid=? WHERE id=?", (wxid.strip(), group_id))
        self.conn.commit()

    def upsert_group(self, wxid: str, name: str = "", owner_id: str = "") -> Group:
        """Insert or update a real WeChat group keyed by its room wxid."""
        wxid = (wxid or "").strip()
        if not wxid:
            raise ValueError("group wxid empty")
        row = self.conn.execute("SELECT * FROM groups WHERE wxid=?", (wxid,)).fetchone()
        if row:
            if name and name != row["name"]:
                self.conn.execute("UPDATE groups SET name=?, protected_name=? WHERE id=?",
                                  (name, row["protected_name"] or name, row["id"]))
                self.conn.commit()
            return self.group(row["id"])  # type: ignore[return-value]
        group_id = "g" + uuid.uuid4().hex[:10]
        display = name or wxid
        self.conn.execute(
            "INSERT INTO groups(id,name,owner_id,member_count,announcement,protected_name,wxid) VALUES(?,?,?,?,?,?,?)",
            (group_id, display, owner_id or "me", 0, "", display, wxid),
        )
        self.conn.commit()
        return self.group(group_id)  # type: ignore[return-value]

    def group_members(self, group_id: str) -> list[tuple[Member, Contact]]:
        rows = self.conn.execute(
            """SELECT m.*, c.* FROM members m JOIN contacts c ON c.id=m.contact_id
               WHERE m.group_id=? ORDER BY m.role, c.nickname""", (group_id,)
        ).fetchall()
        out = []
        for r in rows:
            m = Member(group_id=r["group_id"], contact_id=r["contact_id"], role=r["role"],
                       join_time=r["join_time"], points=r["points"], last_active=r["last_active"])
            out.append((m, self._contact(r)))
        return out

    def set_member_role(self, group_id: str, contact_id: str, role: str) -> None:
        self.conn.execute("UPDATE members SET role=? WHERE group_id=? AND contact_id=?", (role, group_id, contact_id))
        self.conn.commit()

    def add_member(self, group_id: str, contact_id: str, role: str = "member") -> None:
        self.conn.execute(
            "INSERT OR IGNORE INTO members(group_id,contact_id,role,join_time) VALUES(?,?,?,?)",
            (group_id, contact_id, role, self._now()),
        )
        self._refresh_member_count(group_id)

    def remove_member(self, group_id: str, contact_id: str) -> None:
        self.conn.execute("DELETE FROM members WHERE group_id=? AND contact_id=?", (group_id, contact_id))
        self._refresh_member_count(group_id)

    def _refresh_member_count(self, group_id: str) -> None:
        count = self.conn.execute("SELECT COUNT(*) c FROM members WHERE group_id=?", (group_id,)).fetchone()["c"]
        self.conn.execute("UPDATE groups SET member_count=? WHERE id=?", (count, group_id))
        self.conn.commit()

    def add_points(self, group_id: str, contact_id: str, delta: int) -> None:
        self.conn.execute("UPDATE members SET points=points+? WHERE group_id=? AND contact_id=?",
                          (delta, group_id, contact_id))
        self.conn.commit()

    # ---------------------------------------------------------------- messages
    def add_message(self, conversation_type: str, conversation_id: str, sender_id: str, msg_type: str,
                    content: str, direction: str = "in") -> int:
        cur = self.conn.execute(
            "INSERT INTO messages(conversation_type,conversation_id,sender_id,msg_type,content,created_at,direction) VALUES(?,?,?,?,?,?,?)",
            (conversation_type, conversation_id, sender_id, msg_type, content, self._now(), direction),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def messages(self, conversation_type: str, conversation_id: str, limit: int = 100) -> list[Message]:
        rows = self.conn.execute(
            """SELECT * FROM (SELECT * FROM messages WHERE conversation_type=? AND conversation_id=?
               ORDER BY id DESC LIMIT ?) ORDER BY id ASC""",
            (conversation_type, conversation_id, limit),
        ).fetchall()
        return [Message(id=r["id"], conversation_type=r["conversation_type"], conversation_id=r["conversation_id"],
                        sender_id=r["sender_id"], msg_type=r["msg_type"], content=r["content"],
                        created_at=r["created_at"], direction=r["direction"]) for r in rows]

    def recent_conversations(self, limit: int = 30) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """SELECT conversation_type, conversation_id, MAX(id) AS last_id, COUNT(*) AS cnt
               FROM messages GROUP BY conversation_type, conversation_id
               ORDER BY last_id DESC LIMIT ?""", (limit,)
        ).fetchall()
        out = []
        for r in rows:
            last = self.conn.execute("SELECT * FROM messages WHERE id=?", (r["last_id"],)).fetchone()
            name = r["conversation_id"]
            if r["conversation_type"] == "group":
                g = self.group(r["conversation_id"])
                name = g.name if g else name
            else:
                c = self.contact(r["conversation_id"])
                name = c.display_name if c else name
            out.append({"type": r["conversation_type"], "id": r["conversation_id"], "name": name,
                        "count": r["cnt"], "last": last["content"] if last else "",
                        "time": last["created_at"] if last else ""})
        return out

    def message_count(self, since: str = "") -> int:
        sql = "SELECT COUNT(*) c FROM messages WHERE direction='in'"
        args: list[Any] = []
        if since:
            sql += " AND created_at>=?"
            args.append(since)
        return int(self.conn.execute(sql, args).fetchone()["c"])

    # ------------------------------------------------------------------- tasks
    def add_task(self, t: Task) -> int:
        now = self._now()
        cur = self.conn.execute(
            """INSERT INTO tasks(plugin_id,name,task_type,payload,status,next_run,created_at,updated_at)
               VALUES(?,?,?,?,?,?,?,?)""",
            (t.plugin_id, t.name, t.task_type, json.dumps(t.payload, ensure_ascii=False), t.status,
             t.next_run, now, now),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def update_task(self, task_id: int, **fields: Any) -> None:
        allowed = {"name", "task_type", "payload", "status", "next_run"}
        sets, args = [], []
        for k, v in fields.items():
            if k not in allowed:
                continue
            sets.append(f"{k}=?")
            args.append(json.dumps(v, ensure_ascii=False) if k == "payload" else v)
        if not sets:
            return
        sets.append("updated_at=?")
        args.extend([self._now(), task_id])
        self.conn.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE id=?", args)
        self.conn.commit()

    def task(self, task_id: int) -> Task | None:
        row = self.conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if not row:
            return None
        return Task(id=row["id"], plugin_id=row["plugin_id"], name=row["name"], task_type=row["task_type"],
                    payload=json.loads(row["payload"] or "{}"), status=row["status"], next_run=row["next_run"],
                    created_at=row["created_at"], updated_at=row["updated_at"])

    def tasks(self, plugin_id: str = "") -> list[Task]:
        sql = "SELECT * FROM tasks"
        args: list[Any] = []
        if plugin_id:
            sql += " WHERE plugin_id=?"
            args.append(plugin_id)
        sql += " ORDER BY id DESC"
        rows = self.conn.execute(sql, args).fetchall()
        return [Task(id=r["id"], plugin_id=r["plugin_id"], name=r["name"], task_type=r["task_type"],
                     payload=json.loads(r["payload"] or "{}"), status=r["status"], next_run=r["next_run"],
                     created_at=r["created_at"], updated_at=r["updated_at"]) for r in rows]

    def due_tasks(self, now: str) -> list[Task]:
        rows = self.conn.execute(
            "SELECT * FROM tasks WHERE status='pending' AND next_run!='' AND next_run<=? ORDER BY next_run", (now,)
        ).fetchall()
        return [Task(id=r["id"], plugin_id=r["plugin_id"], name=r["name"], task_type=r["task_type"],
                     payload=json.loads(r["payload"] or "{}"), status=r["status"], next_run=r["next_run"],
                     created_at=r["created_at"], updated_at=r["updated_at"]) for r in rows]

    # -------------------------------------------------------------------- logs
    def add_log(self, plugin_id: str, action: str, target: str, detail: str, result: str = "成功") -> None:
        self.conn.execute(
            "INSERT INTO logs(plugin_id,action,target,detail,result,created_at) VALUES(?,?,?,?,?,?)",
            (plugin_id, action, target, detail, result, self._now()),
        )
        self.conn.commit()

    def logs(self, plugin_id: str = "", limit: int = 500) -> list[LogEntry]:
        sql = "SELECT * FROM logs"
        args: list[Any] = []
        if plugin_id:
            sql += " WHERE plugin_id=?"
            args.append(plugin_id)
        sql += " ORDER BY id DESC LIMIT ?"
        args.append(limit)
        rows = self.conn.execute(sql, args).fetchall()
        return [LogEntry(id=r["id"], plugin_id=r["plugin_id"], action=r["action"], target=r["target"],
                         detail=r["detail"], result=r["result"], created_at=r["created_at"]) for r in rows]

    def clear_logs(self, plugin_id: str = "") -> None:
        if plugin_id:
            self.conn.execute("DELETE FROM logs WHERE plugin_id=?", (plugin_id,))
        else:
            self.conn.execute("DELETE FROM logs")
        self.conn.commit()

    # ---------------------------------------------------------------- seed data
    def purge_seed_data(self) -> None:
        """Remove the deterministic demo rows once real WeChat data exists."""
        self.conn.execute(
            "DELETE FROM members WHERE group_id IN "
            "(SELECT id FROM groups WHERE id GLOB 'g[0-9][0-9]' AND (wxid='' OR wxid IS NULL))"
        )
        self.conn.execute(
            "DELETE FROM groups WHERE id GLOB 'g[0-9][0-9]' AND (wxid='' OR wxid IS NULL)"
        )
        self.conn.execute("DELETE FROM contacts WHERE wxid GLOB 'wx_[0-9][0-9][0-9][0-9]'")
        self.conn.execute(
            "DELETE FROM messages WHERE conversation_id GLOB 'g[0-9][0-9]' "
            "OR conversation_id GLOB 'c[0-9][0-9][0-9]'"
        )
        self.conn.commit()

    def seed_if_empty(self) -> None:
        if self.conn.execute("SELECT COUNT(*) c FROM contacts").fetchone()["c"] > 0:
            return
        rng = random.Random(20261207)
        surnames = "王李张刘陈杨赵黄周吴徐孙胡朱高林何郭马罗梁宋郑谢韩唐冯于董萧程曹袁邓许傅沈曾彭吕"
        given = ["伟", "芳", "娜", "敏", "静", "丽", "强", "磊", "军", "洋", "勇", "艳", "杰", "娟", "涛",
                 "明", "超", "秀英", "霞", "平", "刚", "桂英", "文", "辉", "力", "娜娜", "小雨", "晨", "欣", "磊"]
        sources = ["扫一扫", "手机号", "微信号", "群聊", "名片分享", "朋友验证消息"]
        regions = ["北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "南京", "苏州", "西安"]
        contacts: list[Contact] = []
        for i in range(48):
            nickname = surnames[i % len(surnames)] + given[(i * 7) % len(given)]
            tags = rng.choice([[], ["客户"], ["意向客户"], ["老客户"], ["渠道"], ["学员"], ["客户", "高意向"]])
            contacts.append(Contact(
                id=f"c{i+1:03d}", wxid=f"wx_{i+1:04d}", nickname=nickname,
                remark=rng.choice(["", "", f"{nickname}-{rng.choice(['业主', '客户', '朋友'])}"]),
                tags=tags, source=rng.choice(sources),
                friend_since=(datetime.now() - timedelta(days=rng.randint(1, 900))).strftime("%Y-%m-%d"),
                is_zombie=rng.random() < 0.08, gender=rng.choice(["男", "女"]),
                region=rng.choice(regions),
            ))
        self.conn.executemany(
            """INSERT INTO contacts(id,wxid,nickname,remark,tags,source,friend_since,is_zombie,gender,region)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            [(c.id, c.wxid, c.nickname, c.remark, json.dumps(c.tags, ensure_ascii=False), c.source,
              c.friend_since, int(c.is_zombie), c.gender, c.region) for c in contacts],
        )
        group_names = ["装修业主交流1群", "装修业主交流2群", "高端设计咨询群", "材料供应商群", "老客户维护群",
                       "抖音粉丝群", "小红书客户群", "内部员工群", "活动秒杀群", "VIP客户群"]
        groups: list[Group] = []
        for i, name in enumerate(group_names):
            gid = f"g{i+1:02d}"
            owner = contacts[i].id
            groups.append(Group(id=gid, name=name, owner_id=owner, member_count=0))
            member_pool = [owner] + rng.sample([c.id for c in contacts if c.id != owner], rng.randint(12, 30))
            for j, cid in enumerate(member_pool):
                role = "owner" if cid == owner else ("admin" if j in (1, 2) else "member")
                self.conn.execute(
                    "INSERT INTO members(group_id,contact_id,role,join_time,points) VALUES(?,?,?,?,?)",
                    (gid, cid, role, (datetime.now() - timedelta(days=rng.randint(1, 300))).strftime("%Y-%m-%d"),
                     rng.randint(0, 260)),
                )
            count = len(member_pool)
            groups[-1].member_count = count
            self.conn.execute(
                "INSERT INTO groups(id,name,owner_id,member_count,announcement,protected_name) VALUES(?,?,?,?,?,?)",
                (gid, name, owner, count, rng.choice(["", "禁止广告，违者移出", "欢迎交流装修经验"]), name),
            )
        text_pool = ["大家好，新人报到", "请问半包多少钱一平？", "这个户型怎么设计比较好", "收到，谢谢",
                     "周末有空来量房吗", "最近有活动吗", "推荐一下你们家的板材", "已经加你了通过一下",
                     "广告：代开发票", "https://example.com/promo", "欢迎新朋友", "签到", "早上好"]
        for i in range(120):
            conv_type = "group" if i % 3 else "contact"
            if conv_type == "group":
                conv_id = rng.choice(groups).id
                sender = rng.choice(contacts).id
            else:
                conv_id = rng.choice(contacts).id
                sender = conv_id
            self.conn.execute(
                "INSERT INTO messages(conversation_type,conversation_id,sender_id,msg_type,content,created_at,direction) VALUES(?,?,?,?,?,?,?)",
                (conv_type, conv_id, sender, "text", rng.choice(text_pool),
                 (datetime.now() - timedelta(minutes=rng.randint(1, 5000))).strftime("%Y-%m-%d %H:%M:%S"), "in"),
            )
        self.conn.execute("INSERT OR REPLACE INTO kv(key,value) VALUES('seed_version','1')")
        self.conn.commit()
