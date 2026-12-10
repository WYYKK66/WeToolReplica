"""Core regression tests: database, rules, scheduler and plugin discovery."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication  # noqa: E402
from PySide6.QtCore import QCoreApplication, QEvent  # noqa: E402

from app.core.database import Database  # noqa: E402
from app.core.plugin_base import PluginContext  # noqa: E402
from app.core.plugin_manager import PluginManager  # noqa: E402
from app.core.rules import Rule, RuleEngine, render_template, split_keywords  # noqa: E402
from app.core.scheduler import TaskScheduler  # noqa: E402
from app.core.service import MockWeChatService  # noqa: E402
from app.core.settings import Settings  # noqa: E402


class CoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.db = Database(base / "test.db")
        self.db.seed_if_empty()
        self.settings = Settings(base / "settings.json")
        self.service = MockWeChatService(self.db)
        self.scheduler = TaskScheduler(self.db)
        self.context = PluginContext(self.db, self.settings, self.service, self.scheduler, ROOT)

    def tearDown(self) -> None:
        self.db.close()
        self.tmp.cleanup()

    def test_seed_has_contacts_and_groups(self) -> None:
        self.assertGreater(len(self.db.contacts()), 20)
        self.assertGreater(len(self.db.groups()), 3)
        self.assertGreater(self.db.message_count(), 0)

    def test_upsert_contact_accepts_keywords_and_updates(self) -> None:
        c = self.db.upsert_contact(wxid="wx_test_1", nickname="测试", remark="旧备注", tags=["A"])
        self.assertTrue(c.id)
        c2 = self.db.upsert_contact(wxid="wx_test_1", nickname="测试", remark="新备注", tags=["A", "B"])
        self.assertEqual(c.id, c2.id)
        stored = self.db.contact(c.id)
        self.assertEqual(stored.remark, "新备注")
        self.assertEqual(stored.tags, ["A", "B"])

    def test_rule_engine_modes(self) -> None:
        rules = [
            Rule(name="contains", event="message", match_mode="contains", keywords=["价格"]),
            Rule(name="regex", event="message", match_mode="regex", keywords=[r"^\d{6}$"]),
            Rule(name="off", event="message", enabled=False, keywords=["价格"]),
        ]
        hits = RuleEngine.evaluate({"type": "message", "content": "请问价格多少"}, rules)
        self.assertEqual([r.name for r in hits], ["contains"])
        hits = RuleEngine.evaluate({"type": "message", "content": "123456"}, rules)
        self.assertEqual([r.name for r in hits], ["regex"])

    def test_scope_filter(self) -> None:
        rule = Rule(name="scoped", event="message", scope=["g1"], keywords=[])
        self.assertTrue(RuleEngine.scope_matches(rule.scope, {"group": {"id": "g1"}}))
        self.assertFalse(RuleEngine.scope_matches(rule.scope, {"group": {"id": "g2"}}))

    def test_template_render(self) -> None:
        text = render_template("[@新人] 欢迎 {nickname} 加入 {group}", {
            "nickname": "小明", "group": "测试群"})
        self.assertEqual(text, "@小明 欢迎 小明 加入 测试群")

    def test_split_keywords(self) -> None:
        self.assertEqual(split_keywords("a，b; c\n d"), ["a", "b", "c", "d"])

    def test_scheduler_daily_is_future(self) -> None:
        base = datetime(2026, 12, 7, 10, 0, 0)
        next_run = TaskScheduler.compute_next({"kind": "daily", "time": "09:00"}, base)
        when = datetime.strptime(next_run, "%Y-%m-%d %H:%M:%S")
        self.assertEqual(when, datetime(2026, 12, 8, 9, 0, 0))

    def test_scheduler_interval(self) -> None:
        base = datetime(2026, 12, 7, 10, 0, 0)
        next_run = TaskScheduler.compute_next({"kind": "interval", "minutes": 15}, base)
        when = datetime.strptime(next_run, "%Y-%m-%d %H:%M:%S")
        self.assertEqual(when - base, timedelta(minutes=15))

    def test_mock_send_message_type(self) -> None:
        self.service.start()
        c = self.db.contacts()[0]
        result = self.service.send_text("contact", c.id, "hello", "card")
        self.assertTrue(result["ok"])
        messages = self.db.messages("contact", c.id, limit=5)
        self.assertEqual(messages[0].msg_type, "card")
        self.service.stop()

    def test_upsert_group_is_keyed_by_wxid(self) -> None:
        first = self.db.upsert_group("wxid_room_test", "测试群")
        second = self.db.upsert_group("wxid_room_test", "测试群改名")
        self.assertEqual(first.id, second.id)
        self.assertEqual(second.name, "测试群改名")
        self.assertEqual(second.wxid, "wxid_room_test")

    def test_purge_seed_data_keeps_real_rows(self) -> None:
        self.db.upsert_group("wxid_real_room", "真实群")
        self.db.upsert_contact(wxid="wxid_real_user", nickname="真实好友")
        self.db.purge_seed_data()
        self.assertIn("wxid_real_room", {g.wxid for g in self.db.groups()})
        self.assertIsNotNone(self.db.contact_by_wxid("wxid_real_user"))
        self.assertFalse(any(c.wxid.startswith("wx_0") for c in self.db.contacts()))

    def test_plugin_manager_loads_all(self) -> None:
        manager = PluginManager(self.context, ROOT / "app" / "plugins")
        manager.load_all()
        self.assertEqual(manager.errors, [])
        self.assertEqual(len(manager.plugins), 27)
        groups = {p.group for p in manager.plugins.values()}
        self.assertEqual(groups, {"通用功能", "消息", "好友", "群", "其它"})

    def test_plugin_page_recreates_after_qt_deletion(self) -> None:
        manager = PluginManager(self.context, ROOT / "app" / "plugins")
        manager.load_all()
        plugin = manager.get("WPPageChatBot")
        first = plugin.page()
        first.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        self.app.processEvents()
        second = plugin.page()
        self.assertIsNot(first, second)
        self.assertEqual(type(second).__name__, "BotPage")


if __name__ == "__main__":
    unittest.main()
