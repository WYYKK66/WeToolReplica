"""Portable path resolution for source and PyInstaller builds."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def app_root() -> Path:
    """Return the writable application root.

    Source mode: the project directory (parent of app/).
    Frozen mode: the directory containing the executable.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def bundle_root() -> Path:
    """Return the read-only resource root (PyInstaller _MEIPASS in frozen mode)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return app_root()


def data_dir() -> Path:
    d = app_root() / "data"
    d.mkdir(parents=True, exist_ok=True)
    return d


def plugins_dir() -> Path:
    d = app_root() / "plugins"
    d.mkdir(parents=True, exist_ok=True)
    return d


def assets_dir() -> Path:
    return bundle_root() / "assets"


def resource_path(relative: str) -> str:
    return str(assets_dir() / relative)


def _target_candidates() -> list[Path]:
    """Return candidate target bundles from nearest to farthest.

    The replica is normally next to the original bundle:

        <workspace>/目标任务/防封企业版
        <workspace>/复刻任务/WeToolReplica

    In a frozen build the executable sits under dist/ or an extracted
    release directory, so every ancestor is checked as well.
    """
    here = app_root()
    roots = [here, *here.parents]
    seen: set[Path] = set()
    candidates: list[Path] = []
    for base in roots:
        for name in ("目标任务", "目标应用"):
            candidate = base / name / "防封企业版"
            key = candidate.resolve(strict=False)
            if key not in seen:
                seen.add(key)
                candidates.append(candidate)
    # The exact layout used by this workspace; kept as a last-resort fallback.
    candidates.append(Path(r"D:\大肥鱼的任务栏\完整复刻2\目标任务\防封企业版"))
    return candidates


def default_target_root() -> Path:
    """Locate the original application bundle used by the real bridge."""
    env = os.environ.get("WETOOL_TARGET_ROOT", "").strip()
    if env:
        return Path(env)
    candidates = _target_candidates()
    for candidate in candidates:
        if (candidate / "WeCore.dll").exists() or (candidate / "WeChat" / "WeChat.exe").exists():
            return candidate
    return candidates[0]


def default_bridge_path() -> Path:
    env = os.environ.get("WETOOL_BRIDGE_PATH", "").strip()
    if env:
        return Path(env)
    here = app_root()
    candidates: list[Path] = [
        bundle_root() / "bridge" / "WeToolBridge.exe",
        here / "_internal" / "bridge" / "WeToolBridge.exe",
        here / "bridge" / "WeToolBridge.exe",
        Path(__file__).resolve().parents[2] / "bridge" / "WeToolBridge.exe",
    ]
    seen: set[Path] = set()
    for candidate in candidates:
        key = candidate.resolve(strict=False)
        if key in seen:
            continue
        seen.add(key)
        if candidate.exists():
            return candidate
    return candidates[0]
