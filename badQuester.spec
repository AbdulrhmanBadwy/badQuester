# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller --onedir build spec for badQuester (PySide6-Essentials, trimmed Qt)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(SPECPATH).resolve()

EXCLUDES = [
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuickWidgets",
    "PySide6.QtQuick3D",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebChannel",
    "PySide6.QtWebSockets",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "PySide6.QtSql",
    "PySide6.QtTest",
    "PySide6.QtCharts",
    "PySide6.QtDataVisualization",
    "PySide6.Qt3DCore",
    "PySide6.QtBluetooth",
    "PySide6.QtNfc",
    "PySide6.QtPositioning",
    "PySide6.QtSensors",
    "PySide6.QtSerialPort",
    "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets",
    "PySide6.QtSvg",
    "PySide6.QtSvgWidgets",
    "PySide6.QtDesigner",
    "PySide6.QtHelp",
    "PySide6.QtUiTools",
    "unittest",
    "pydoc",
]

# Binary substrings to strip so unused Qt runtimes never bloat dist\badQuester\
DROP_BINARY_TOKENS = (
    "opengl32sw.dll",
    "qt6pdf",
    "qt6qml",
    "qt6quick",
    "qt6virtualkeyboard",
    "qt6multimedia",
    "qt6webengine",
    "qt6svg",
    "qt6sql",
    "qt6test",
    "qpdf.dll",
    "qsvg.dll",
    "qsvgicon.dll",
)


def _should_drop_binary(entry: tuple[str, str, str]) -> bool:
    dest_name = entry[0].lower()
    src_name = entry[1].lower()
    return any(tok in dest_name or tok in src_name for tok in DROP_BINARY_TOKENS)


def _should_drop_data(entry: tuple[str, str, str]) -> bool:
    dest_norm = entry[0].replace("\\", "/").lower()
    return "pyside6/translations" in dest_norm


a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ROOT / "assets"), "assets")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
)

a.binaries = [b for b in a.binaries if not _should_drop_binary(b)]
a.datas = [d for d in a.datas if not _should_drop_data(d)]

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="badQuester",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(ROOT / "assets" / "icons" / "badquester.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="badQuester",
)
