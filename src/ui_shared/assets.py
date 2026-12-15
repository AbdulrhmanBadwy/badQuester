"""Asset path resolution for source runs and PyInstaller onefile/onedir bundles."""

from __future__ import annotations

from pathlib import Path
import sys


def resolve_asset_path(*parts: str) -> Path:
    """Resolve a path inside `assets/` for source runs and PyInstaller bundles."""
    base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base_dir.joinpath("assets", *parts)


def resolve_font_paths() -> list[Path]:
    """Return sorted bundled TrueType/OpenType font files under `assets/fonts/`."""
    fonts_dir = resolve_asset_path("fonts")
    if not fonts_dir.is_dir():
        return []
    return sorted(
        path
        for path in fonts_dir.iterdir()
        if path.is_file() and path.suffix.lower() in (".ttf", ".otf")
    )
