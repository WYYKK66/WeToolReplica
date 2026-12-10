"""Plugin discovery, loading and event fan-out."""
from __future__ import annotations

import importlib.util
import inspect
import json
import shutil
import sys
import zipfile
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal

from .plugin_base import PluginBase, PluginContext


class PluginManager(QObject):
    plugins_loaded = Signal()
    plugin_state_changed = Signal(str)
    plugin_logged = Signal(str, str, str)

    def __init__(self, context: PluginContext, builtin_dir: Path):
        super().__init__()
        self.context = context
        self.builtin_dir = builtin_dir
        self.plugins: dict[str, PluginBase] = {}
        self.manifests: dict[str, dict[str, Any]] = {}
        self.errors: list[dict[str, str]] = []

    # ---------------------------------------------------------------- discovery
    def load_all(self) -> None:
        self.plugins.clear()
        self.manifests.clear()
        self.errors.clear()
        for directory in sorted(self.builtin_dir.iterdir()):
            if directory.is_dir() and (directory / "manifest.json").exists():
                self._load_builtin(directory)
        external = self.context.app_root / "plugins"
        if external.exists():
            for directory in sorted(external.iterdir()):
                if directory.is_dir() and (directory / "manifest.json").exists():
                    self._load_external(directory)
        self.plugins_loaded.emit()

    def _load_builtin(self, directory: Path) -> None:
        manifest = self._read_manifest(directory)
        if not manifest:
            return
        plugin_id = manifest["id"]
        module_name = f"app.plugins.{directory.name}.plugin"
        try:
            module = importlib.import_module(module_name)
            cls = self._find_class(module)
            plugin = cls(self.context)
            plugin.manifest = manifest
            plugin.ui_type = str(manifest.get("ui", plugin.ui_type))
            plugin.state_changed.connect(self.plugin_state_changed)
            plugin.logged.connect(self.plugin_logged)
            self.plugins[plugin_id] = plugin
            self.manifests[plugin_id] = manifest
        except Exception as exc:  # noqa: BLE001 - loader must not die on one plugin
            self.errors.append({"id": plugin_id, "error": f"{type(exc).__name__}: {exc}"})

    def _load_external(self, directory: Path) -> None:
        manifest = self._read_manifest(directory)
        if not manifest:
            return
        plugin_id = manifest["id"]
        if plugin_id in self.plugins:
            self.errors.append({"id": plugin_id, "error": "插件 ID 与内置插件冲突"})
            return
        try:
            spec = importlib.util.spec_from_file_location(
                f"wetool_external_{plugin_id}", directory / "plugin.py")
            if spec is None or spec.loader is None:
                raise ImportError("无法加载 plugin.py")
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            cls = self._find_class(module)
            plugin = cls(self.context)
            plugin.manifest = manifest
            plugin.ui_type = str(manifest.get("ui", plugin.ui_type))
            plugin.state_changed.connect(self.plugin_state_changed)
            plugin.logged.connect(self.plugin_logged)
            self.plugins[plugin_id] = plugin
            self.manifests[plugin_id] = manifest
        except Exception as exc:  # noqa: BLE001
            self.errors.append({"id": plugin_id, "error": f"{type(exc).__name__}: {exc}"})

    @staticmethod
    def _read_manifest(directory: Path) -> dict[str, Any] | None:
        try:
            data = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
            if "id" in data and "name" in data:
                return data
        except (OSError, ValueError):
            return None
        return None

    @staticmethod
    def _find_class(module) -> type[PluginBase]:
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, PluginBase) and obj is not PluginBase and obj.__module__ == module.__name__:
                return obj
        raise ImportError("plugin.py 中没有 PluginBase 子类")

    # ------------------------------------------------------------------ access
    def get(self, plugin_id: str) -> PluginBase | None:
        return self.plugins.get(plugin_id)

    def ordered(self) -> list[PluginBase]:
        order = {"通用功能": 0, "消息": 1, "好友": 2, "群": 3, "其它": 4}
        return sorted(self.plugins.values(), key=lambda p: (order.get(p.group, 9), p.name))

    def by_group(self) -> dict[str, list[PluginBase]]:
        groups: dict[str, list[PluginBase]] = {}
        for plugin in self.ordered():
            groups.setdefault(plugin.group, []).append(plugin)
        return groups

    def is_enabled(self, plugin_id: str) -> bool:
        plugin = self.plugins.get(plugin_id)
        if plugin and plugin.is_basic:
            return True
        return self.context.settings.plugin_enabled(plugin_id, True)

    def set_enabled(self, plugin_id: str, enabled: bool) -> None:
        plugin = self.plugins.get(plugin_id)
        if plugin and plugin.is_basic:
            return
        self.context.settings.set_plugin_enabled(plugin_id, enabled)
        if not enabled and plugin and plugin.is_running:
            plugin.stop()
        self.plugin_state_changed.emit(plugin_id)

    # --------------------------------------------------------------- lifecycle
    def start_plugin(self, plugin_id: str) -> bool:
        plugin = self.plugins.get(plugin_id)
        if not plugin or not self.is_enabled(plugin_id):
            return False
        return plugin.start()

    def stop_plugin(self, plugin_id: str) -> bool:
        plugin = self.plugins.get(plugin_id)
        return plugin.stop() if plugin else False

    def toggle_plugin(self, plugin_id: str) -> bool:
        plugin = self.plugins.get(plugin_id)
        if not plugin:
            return False
        return plugin.stop() if plugin.is_running else plugin.start()

    def start_all(self) -> int:
        count = 0
        for plugin in self.plugins.values():
            if self.is_enabled(plugin.plugin_id) and not plugin.is_running:
                if plugin.start():
                    count += 1
        return count

    def stop_all(self) -> int:
        count = 0
        for plugin in self.plugins.values():
            if plugin.is_running:
                plugin.stop()
                count += 1
        return count

    def running_count(self) -> int:
        return len([p for p in self.plugins.values() if p.is_running])

    # ------------------------------------------------------------------ events
    def dispatch(self, event: dict[str, Any]) -> None:
        for plugin in self.plugins.values():
            if plugin.is_running and self.is_enabled(plugin.plugin_id):
                try:
                    plugin.on_event(event)
                except Exception as exc:  # noqa: BLE001 - isolate plugin failures
                    plugin.log("异常", event.get("type", ""), f"{type(exc).__name__}: {exc}", "失败")

    # ----------------------------------------------------------------- install
    def install_package(self, zip_path: Path) -> dict[str, Any]:
        """Install an external plugin package: <id>/manifest.json + plugin.py."""
        try:
            with zipfile.ZipFile(zip_path) as zf:
                names = zf.namelist()
                manifest_name = next((n for n in names if n.endswith("manifest.json")), None)
                if not manifest_name:
                    return {"ok": False, "message": "压缩包内缺少 manifest.json"}
                manifest = json.loads(zf.read(manifest_name).decode("utf-8"))
                plugin_id = manifest.get("id")
                if not plugin_id:
                    return {"ok": False, "message": "manifest.json 缺少 id"}
                target = self.context.app_root / "plugins" / plugin_id
                if target.exists():
                    return {"ok": False, "message": f"插件 {plugin_id} 已安装"}
                target.mkdir(parents=True)
                prefix = manifest_name[: -len("manifest.json")]
                for name in names:
                    if name.endswith("/") or not name.startswith(prefix):
                        continue
                    rel = name[len(prefix):]
                    if not rel or ".." in rel:
                        continue
                    dest = target / rel
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(name) as src, open(dest, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                self._load_external(target)
                return {"ok": True, "message": f"插件 {manifest.get('name', plugin_id)} 已安装"}
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            return {"ok": False, "message": f"安装失败：{exc}"}
