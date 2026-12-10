"""Native QWeBasic bridge tests.

These tests are opt-in because they load the target application's 32-bit Qt5
stack and may briefly open a WeChat process. Set ``WETOOL_RUN_NATIVE_TESTS=1``
to run them on a machine that has the target directory and bridge built.
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.database import Database  # noqa: E402
from app.core.native_bridge import BridgeError, NativeBridge  # noqa: E402
from app.core.paths import default_bridge_path, default_target_root  # noqa: E402
from app.core.service import NativeWeChatService  # noqa: E402
from app.core.settings import Settings  # noqa: E402


RUN_NATIVE = os.environ.get("WETOOL_RUN_NATIVE_TESTS") == "1"


class NativeBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bridge_path = default_bridge_path()
        cls.target_root = default_target_root()

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.db = Database(base / "test.db")
        self.db.seed_if_empty()
        self.settings = Settings(base / "settings.json")
        self.settings.set("wechat.target_root", str(self.target_root))
        self.settings.set("wechat.bridge_path", str(self.bridge_path))

    def tearDown(self) -> None:
        self.db.close()
        self.tmp.cleanup()

    @unittest.skipUnless(RUN_NATIVE, "set WETOOL_RUN_NATIVE_TESTS=1 to load the 32-bit target stack")
    def test_bridge_loads_qwebasic_and_reports_version(self) -> None:
        if not self.bridge_path.exists():
            self.skipTest(f"bridge not built: {self.bridge_path}")
        if not self.target_root.exists():
            self.skipTest(f"target root not found: {self.target_root}")
        bridge = NativeBridge(self.bridge_path, self.target_root)
        try:
            bridge.start()
            status = bridge.status()
            self.assertEqual(status.get("mode"), "native")
            self.assertEqual(status.get("wechat_version"), "2.8.0.121")
            self.assertIn("connected", status)
        finally:
            bridge.stop()

    @unittest.skipUnless(RUN_NATIVE, "set WETOOL_RUN_NATIVE_TESTS=1 to load the 32-bit target stack")
    def test_not_logged_in_fails_closed(self) -> None:
        if not self.bridge_path.exists() or not self.target_root.exists():
            self.skipTest("bridge or target root unavailable")
        bridge = NativeBridge(self.bridge_path, self.target_root)
        try:
            bridge.start()
            with self.assertRaises(BridgeError):
                bridge.send_text("filehelper", "probe")
        finally:
            bridge.stop()

    def test_native_service_status_without_bridge(self) -> None:
        service = NativeWeChatService(self.db, self.settings)
        status = service.status()
        self.assertEqual(status["mode"], "native")
        self.assertFalse(status["connected"])
        result = service.send_text("contact", self.db.contacts()[0].id, "hello")
        self.assertFalse(result["ok"])
        self.assertIn("未登录", result["message"])

    def test_status_requires_contacts_instead_of_cached_login(self) -> None:
        class FakeBridge:
            def status(self):
                return {
                    "connected": True, "has_contacts": False, "qwb_login": True,
                    "nickname": "tqc0097", "wxid": "wxid_test", "pid": 1234,
                    "wechat_version": "2.8.0.121", "detail": "QWeBasic 已加载，微信未登录",
                }

        service = NativeWeChatService(self.db, self.settings)
        service.bridge = FakeBridge()  # type: ignore[assignment]
        status = service.status()
        self.assertFalse(status["connected"])
        self.assertFalse(status["has_contacts"])

    def test_group_operations_fail_closed_without_login(self) -> None:
        service = NativeWeChatService(self.db, self.settings)
        group = self.db.groups()[0]
        contact = self.db.contacts()[0]
        for result in (
            service.sync_groups(),
            service.sync_group_members(group.id),
            service.invite_members(group.id, [contact.id]),
            service.accept_group_invite(group.id),
        ):
            self.assertFalse(result["ok"])
            self.assertIn("未登录", result["message"])


if __name__ == "__main__":
    unittest.main()
