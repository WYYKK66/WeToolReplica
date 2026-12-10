"""JSON-backed application settings with per-plugin configuration namespaces."""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from .paths import data_dir


DEFAULTS: dict[str, Any] = {
    "general": {
        "auto_login": True,
        "startup": False,
        "group_msg_abnormal": False,
        "auto_clean": False,
        "clean_days": 7,
        "clean_types": ["图片", "视频", "文件", "语音"],
        "friend_dedupe": True,
        "theme": "light",
        "language": "zh_CN",
    },
    "wechat": {
        "version": "2.8.0.121",
        "auto_launch": True,
        "service_mode": "native",
        "target_root": "",
        "bridge_path": "",
        "bridge_timeout": 25,
    },
    "ui": {
        "geometry": "",
        "last_nav": "home",
        "recent_plugins": [],
    },
    "plugins": {},
}


class Settings:
    def __init__(self, path: Path | None = None):
        self.path = path or (data_dir() / "settings.json")
        self.data = copy.deepcopy(DEFAULTS)
        self.load()

    def load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    self._merge(self.data, raw)
            except (OSError, ValueError):
                pass

    def _merge(self, base: dict, incoming: dict) -> None:
        for k, v in incoming.items():
            if isinstance(v, dict) and isinstance(base.get(k), dict):
                self._merge(base[k], v)
            else:
                base[k] = v

    def save(self) -> None:
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")

    def get(self, key: str, default: Any = None) -> Any:
        node: Any = self.data
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    def set(self, key: str, value: Any) -> None:
        parts = key.split(".")
        node = self.data
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = value
        self.save()

    # ------------------------------------------------------------- plugin state
    def plugin_config(self, plugin_id: str) -> dict[str, Any]:
        return copy.deepcopy(self.data.setdefault("plugins", {}).get(plugin_id, {}))

    def set_plugin_config(self, plugin_id: str, config: dict[str, Any]) -> None:
        self.data.setdefault("plugins", {})[plugin_id] = copy.deepcopy(config)
        self.save()

    def plugin_enabled(self, plugin_id: str, default: bool = True) -> bool:
        state = self.data.setdefault("plugins", {}).setdefault(plugin_id, {})
        return bool(state.get("enabled", default))

    def set_plugin_enabled(self, plugin_id: str, enabled: bool) -> None:
        state = self.data.setdefault("plugins", {}).setdefault(plugin_id, {})
        state["enabled"] = bool(enabled)
        self.save()

    def plugin_running(self, plugin_id: str) -> bool:
        return bool(self.data.setdefault("plugins", {}).setdefault(plugin_id, {}).get("running", False))

    def set_plugin_running(self, plugin_id: str, running: bool) -> None:
        state = self.data.setdefault("plugins", {}).setdefault(plugin_id, {})
        state["running"] = bool(running)
        self.save()
