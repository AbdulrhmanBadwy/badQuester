# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller --onedir build spec for badQuester (PySide6-Essentials, trimmed Qt)."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QLibraryInfo

ROOT = Path(SPECPATH).resolve()
INCLUDE_LOCAL_PALESTINE = os.environ.get("BADQUESTER_INCLUDE_LOCAL_PALESTINE") == "1"
if INCLUDE_LOCAL_PALESTINE and (os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS")):
    raise RuntimeError("Private Palestine font bundles are never permitted in CI.")

STITCH_FILES = (
    "fonts/SpaceGrotesk[wght].ttf", "fonts/PlusJakartaSans[wght].ttf",
    "fonts/JetBrainsMono[wght].ttf", "fonts/OFL-SpaceGrotesk.txt",
    "fonts/OFL-PlusJakartaSans.txt", "fonts/OFL-JetBrainsMono.txt",
)
ASSET_FILES = (
    *STITCH_FILES,
    "icons/badquester.ico", "icons/badquester.png",
    "sounds/click.wav", "sounds/subtask_complete.wav", "sounds/quest_complete.wav",
    "sounds/levelup.wav", "sounds/new_achievement_gain.wav", "sounds/delete.wav",
    "sounds/error.wav", "sounds/create_task.wav",
)
ARABIC_TRANSLATION_DEST = "PySide6/translations/qtbase_ar.qm"
arabic_translation = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)) / "qtbase_ar.qm"
if not arabic_translation.is_file():
    raise RuntimeError("PySide6 Arabic translation qtbase_ar.qm is missing.")
datas = [(str(ROOT / "assets" / name), str(Path("assets") / Path(name).parent))
         for name in ASSET_FILES]
datas.append((str(arabic_translation), "PySide6/translations"))
if INCLUDE_LOCAL_PALESTINE:
    private_font = ROOT / "assets/fonts/Palestine-Regular.otf"
    if not private_font.is_file():
        raise RuntimeError("Private build requires assets/fonts/Palestine-Regular.otf.")
    datas.append((str(private_font), "assets/fonts"))

EXCLUDES = [
    "tkinter",
    "_tkinter",
    "tcl",
    "tk",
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
    if dest_norm.endswith(".qm") or "pyside6/translations/" in dest_norm:
        return dest_norm != ARABIC_TRANSLATION_DEST.lower()
    if dest_norm.endswith((".ttf", ".otf", ".ttc", ".woff", ".woff2")):
        if dest_norm in {f"assets/{name}".lower() for name in STITCH_FILES}:
            return False
        return not (INCLUDE_LOCAL_PALESTINE and dest_norm == "assets/fonts/palestine-regular.otf")
    return False


a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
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
