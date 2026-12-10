"""Plugin SDK: manifest-driven plugins, shared context and lifecycle contract."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import QObject, Signal

from .database import Database
from .rules import Rule, RuleEngine, render_template
from .scheduler import TaskScheduler
from .service import WeChatService
from .settings import Settings


@dataclass
class PluginContext:
    db: Database
    settings: Settings
    service: WeChatService
    scheduler: TaskScheduler
    app_root: Path


class PluginBase(QObject):
    """Every plugin inherits this contract, mirroring IMainPageInterfacePro."""

    state_changed = Signal(str)  # plugin id
    logged = Signal(str, str, str)  # plugin id, action, detail

    manifest: dict[str, Any] = {}
    default_config: dict[str, Any] = {"enabled": True, "running": False}
    ui_type: str = "rule"

    def __init__(self, context: PluginContext):
        super().__init__()
        self.context = context
        self._page = None
        self._running = False

    # -------------------------------------------------------------- identity
    @property
    def plugin_id(self) -> str:
        return str(self.manifest.get("id", "unknown"))

    @property
    def name(self) -> str:
        return str(self.manifest.get("name", self.plugin_id))

    @property
    def version(self) -> str:
        return str(self.manifest.get("version", "1.0.0"))

    @property
    def group(self) -> str:
        return str(self.manifest.get("group", "其它"))

    @property
    def description(self) -> str:
        return str(self.manifest.get("description", ""))

    @property
    def is_basic(self) -> bool:
        return bool(self.manifest.get("basic", False))

    @property
    def is_running(self) -> bool:
        return self._running

    # --------------------------------------------------------------- config
    @property
    def config(self) -> dict[str, Any]:
        stored = self.context.settings.plugin_config(self.plugin_id)
        merged = json.loads(json.dumps(self.default_config, ensure_ascii=False))
        merged.update(stored)
        return merged

    def save_config(self, config: dict[str, Any]) -> None:
        self.context.settings.set_plugin_config(self.plugin_id, config)
        self.state_changed.emit(self.plugin_id)

    @property
    def rules(self) -> list[Rule]:
        return [Rule.from_dict(r) for r in self.config.get("rules", [])]

    def save_rules(self, rules: list[Rule]) -> None:
        cfg = self.config
        cfg["rules"] = [r.to_dict() for r in rules]
        self.save_config(cfg)

    # --------------------------------------------------------------- lifecycle
    def start(self) -> bool:
        if not self.context.settings.plugin_enabled(self.plugin_id, True):
            return False
        self._running = True
        self.context.settings.set_plugin_running(self.plugin_id, True)
        self.on_start()
        self.log("启动", self.name, "插件已启动")
        self.state_changed.emit(self.plugin_id)
        return True

    def stop(self) -> bool:
        self._running = False
        self.context.settings.set_plugin_running(self.plugin_id, False)
        self.on_stop()
        self.log("停止", self.name, "插件已停止")
        self.state_changed.emit(self.plugin_id)
        return True

    def on_start(self) -> None:
        pass

    def on_stop(self) -> None:
        pass

    # ------------------------------------------------------------ event hooks
    def on_event(self, event: dict[str, Any]) -> None:
        """Override in subclasses. Only invoked while running and enabled."""

    def apply_rules(self, event: dict[str, Any], handler: Callable[[Rule, dict], None]) -> int:
        hits = RuleEngine.evaluate(event, self.rules)
        for rule in hits:
            handler(rule, event)
        return len(hits)

    def render(self, text: str, ctx: dict[str, Any]) -> str:
        return render_template(text, ctx)

    # ------------------------------------------------------------------- page
    def page(self):
        if self._page is not None:
            try:
                import shiboken6
                if not shiboken6.isValid(self._page):
                    self._page = None
            except Exception:
                self._page = None
        if self._page is None:
            from app.ui.pages.factory import create_page
            self._page = create_page(self)
        return self._page

    def release_page(self) -> None:
        """Drop a page after its tab is closed; the Qt object is owned by the tab."""
        self._page = None

    def status_text(self) -> str:
        return "运行中" if self._running else "未启动"

    # -------------------------------------------------------------------- log
    def log(self, action: str, target: str, detail: str, result: str = "成功") -> None:
        self.context.db.add_log(self.plugin_id, action, target, detail, result)
        self.logged.emit(self.plugin_id, action, detail)

    def recent_logs(self, limit: int = 200):
        return self.context.db.logs(self.plugin_id, limit)
