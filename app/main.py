"""Application entry point for WeTool Pro 复刻版."""
from __future__ import annotations

import ctypes
import faulthandler
import os
import sys
import traceback
from pathlib import Path

from PySide6.QtCore import QLockFile, Qt
from PySide6.QtGui import QFont, QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from app.core.database import Database
from app.core.paths import app_root, bundle_root, data_dir
from app.core.plugin_base import PluginContext
from app.core.plugin_manager import PluginManager
from app.core.scheduler import TaskScheduler
from app.core.service import MockWeChatService, NativeWeChatService, WeChatService, WeCoreAdapter
from app.core.settings import Settings
from app.ui.main_window import MainWindow
from app.ui.theme import QSS


def build_context(service_mode: str = "native") -> PluginContext:
    root = app_root()
    settings = Settings(data_dir() / "settings.json")
    db = Database(data_dir() / "wetool.db")
    db.seed_if_empty()
    scheduler = TaskScheduler(db)
    service: WeChatService
    if service_mode == "native":
        service = NativeWeChatService(db, settings)
    elif service_mode == "wecore":
        try:
            service = WeCoreAdapter(db)
        except Exception:
            service = MockWeChatService(db)
    else:
        service = MockWeChatService(db)
    return PluginContext(db=db, settings=settings, service=service, scheduler=scheduler, app_root=root)


def _install_crash_log():
    """Persist uncaught errors and native faults for the packaged build."""
    path = data_dir() / "crash.log"
    stream = open(path, "a", encoding="utf-8", buffering=1)
    faulthandler.enable(file=stream, all_threads=True)
    previous = sys.excepthook

    def hook(exc_type, exc, tb):
        traceback.print_exception(exc_type, exc, tb)
        stream.write("".join(traceback.format_exception(exc_type, exc, tb)))
        stream.flush()
        previous(exc_type, exc, tb)

    sys.excepthook = hook
    return stream


def _install_ui_font(app: QApplication) -> None:
    """Load the Windows UI font explicitly so packaged and offscreen runs match."""
    for name in ("msyh.ttc", "msyhbd.ttc", "simhei.ttf"):
        path = Path("C:/Windows/Fonts") / name
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))
            break
    app.setFont(QFont("Microsoft YaHei UI", 9))


def _instance_lock_path() -> Path:
    """One lock for every copy, regardless of which folder it runs from."""
    local_appdata = os.environ.get("LOCALAPPDATA", "").strip()
    base = Path(local_appdata) if local_appdata else Path.home() / "AppData" / "Local"
    folder = base / "WeToolProReplica"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "app.lock"


def main() -> int:
    crash_stream = _install_crash_log()
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("WeToolPro.Replica.3.5")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName("WeTool Pro 复刻版")
    app.setApplicationDisplayName("WeTool Pro 复刻版")
    app.setOrganizationName("WeToolReplica")
    app.setStyle("Fusion")
    _install_ui_font(app)
    app.setStyleSheet(QSS)
    icon_path = bundle_root() / "assets" / "logo.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    # One process owns one bridge.  A second copy used to spawn a second
    # WeToolBridge.exe; only one Windows debugger can attach to WeChat, and the
    # loser silently sat at inner4C=0 with a false "connected" status.
    instance_lock = QLockFile(str(_instance_lock_path()))
    instance_lock.setStaleLockTime(30_000)
    if not instance_lock.tryLock(200):
        QMessageBox.warning(None, "WeTool Pro 复刻版", "程序已经在运行，请关闭已打开的窗口后再试。")
        return 0
    app._instance_lock = instance_lock  # type: ignore[attr-defined]

    settings_probe = Settings(data_dir() / "settings.json")
    mode = str(settings_probe.get("wechat", {}).get("service_mode", "native"))
    context = build_context(mode)
    manager = PluginManager(context, bundle_root() / "app" / "plugins")
    manager.load_all()
    if manager.errors:
        print("plugin load errors:", manager.errors)

    context.service.event_received.connect(manager.dispatch)
    context.scheduler.task_due.connect(lambda task: _dispatch_task(context, manager, task))
    context.scheduler.start()
    try:
        context.service.start()
    except Exception as exc:  # noqa: BLE001 - keep the shell usable without WeCore
        print(f"service start failed, shell stays offline: {exc}")

    window = MainWindow(context, manager)
    window.show()
    code = app.exec()
    context.scheduler.stop()
    context.service.stop()
    crash_stream.close()
    return code


def _dispatch_task(context: PluginContext, manager: PluginManager, task) -> None:
    plugin = manager.get(task.plugin_id)
    if plugin and hasattr(plugin, "on_task_due"):
        try:
            plugin.on_task_due(task)
        except Exception as exc:  # noqa: BLE001
            plugin.log("任务异常", task.name, f"{type(exc).__name__}: {exc}", "失败")


if __name__ == "__main__":
    raise SystemExit(main())
