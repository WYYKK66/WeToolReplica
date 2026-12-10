"""UI shell regression tests for the original 9.9.9-inspired layout."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel, QListWidget  # noqa: E402

from app.core.database import Database  # noqa: E402
from app.core.plugin_base import PluginContext  # noqa: E402
from app.core.plugin_manager import PluginManager  # noqa: E402
from app.core.scheduler import TaskScheduler  # noqa: E402
from app.core.service import MockWeChatService  # noqa: E402
from app.core.settings import Settings  # noqa: E402
from app.ui.main_window import MainWindow  # noqa: E402
from app.ui.theme import QSS  # noqa: E402


class UIShellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        cls.app.setStyleSheet(QSS)

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.db = Database(base / "ui.db")
        self.db.seed_if_empty()
        self.settings = Settings(base / "settings.json")
        self.service = MockWeChatService(self.db)
        self.scheduler = TaskScheduler(self.db)
        self.context = PluginContext(self.db, self.settings, self.service, self.scheduler, ROOT)
        self.manager = PluginManager(self.context, ROOT / "app" / "plugins")
        self.manager.load_all()
        self.window = MainWindow(self.context, self.manager)
        self.window.resize(1280, 800)
        self.app.processEvents()

    def tearDown(self) -> None:
        self.window.close()
        self.db.close()
        self.tmp.cleanup()

    def test_rail_buttons_have_labels_and_navigate(self) -> None:
        expected = {"home", "chat", "contacts", "send", "add_friend", "zombie", "fission", "material", "settings"}
        self.assertEqual(set(self.window.rail_buttons), expected)
        for key, button in self.window.rail_buttons.items():
            self.assertTrue(button.text(), key)
            button.click()
            self.app.processEvents()
            self.assertIsNotNone(self.window.stack.currentWidget(), key)

    def test_brand_and_account_are_visible(self) -> None:
        labels = [label.text() for label in self.window.findChildren(QLabel)]
        self.assertIn("WeTool 企业版", labels)
        self.assertIn("专业的微信辅助工具管理平台", labels)

    def test_chat_sidebar_collapses_and_restores(self) -> None:
        self.window.open_side("chat")
        self.app.processEvents()
        page = self.window.stack.currentWidget()
        self.assertEqual(page.chat_sidebar.width(), 262)
        page._toggle_sidebar()
        self.assertEqual(page.chat_sidebar.width(), 58)
        page._toggle_sidebar()
        self.assertEqual(page.chat_sidebar.width(), 262)

    def test_contacts_search_filters(self) -> None:
        self.window.open_side("contacts")
        self.app.processEvents()
        page = self.window.stack.currentWidget()
        initial = page.list.count()
        self.assertGreater(initial, 0)
        first_name = self.db.groups()[0].name
        page.search.setText(first_name)
        self.app.processEvents()
        self.assertLessEqual(page.list.count(), initial)
        self.assertGreaterEqual(page.list.count(), 1)

    def test_chat_search_filters_conversations(self) -> None:
        self.db.add_message("group", "room_alpha", "s1", "text", "alpha")
        self.db.add_message("group", "room_beta", "s2", "text", "beta")
        self.window.open_side("chat")
        self.app.processEvents()
        page = self.window.stack.currentWidget()
        page.search.setText("room_alpha")
        self.app.processEvents()
        self.assertEqual(page.conv_list.count(), 1)
        self.assertEqual(page.conv_list.item(0).data(Qt.UserRole), ("group", "room_alpha"))
        page.search.clear()
        self.app.processEvents()
        self.assertGreaterEqual(page.conv_list.count(), 2)


if __name__ == "__main__":
    unittest.main()
