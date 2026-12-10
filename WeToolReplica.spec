# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller onedir spec for WeTool Pro 复刻版."""
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH)
ICON = ROOT / "assets" / "app.ico"
BRIDGE = ROOT / "bridge" / "WeToolBridge.exe"

datas = [
    (str(ROOT / "assets"), "assets"),
    (str(ROOT / "app" / "plugins"), "app/plugins"),
]
binaries = [(str(BRIDGE), "bridge")] if BRIDGE.exists() else []
hiddenimports = collect_submodules("app")

a = Analysis(
    [str(ROOT / "run.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "unittest", "pytest"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="WeToolPro-Replica",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON) if ICON.exists() else None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="WeToolPro-Replica",
)
