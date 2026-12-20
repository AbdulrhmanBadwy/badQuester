"""Generate crisp 24-bpp Neo-Brutalist Inno Setup BMP banners across 100%-250% DPI.

Uses PySide6 QImage + QPainter on the offscreen platform (no Pillow dependency).
Outputs 14 deterministic 24-bpp BMP files into `installer/generated/`:
  - wizard-{100,125,150,175,200,225,250}.bmp
  - small-{100,125,150,175,200,225,250}.bmp

Usage:
  python scripts/generate_installer_assets.py [--out installer/generated] [--check]
  python scripts/generate_installer_assets.py --check --check-icons

Checks compare exact bytes using the current Qt/font environment. Generate and
check with the same fonts; the optional local Palestine face is never copied.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import hashlib
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from PySide6.QtCore import QBuffer, QIODevice, QRect, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter, QPainterPath, QTransform
from PySide6.QtWidgets import QApplication

from src.ui_shared.app_identity import APP_VERSION
from src.ui_shared.tokens import CARD_BG, CREAM_BG, INK, MUTED_INK, PRIMARY_YELLOW
from src.ui_qt.theme.fonts import QtFonts

DPI_SCALES: tuple[int, ...] = (100, 125, 150, 175, 200, 225, 250)

# Documented Inno Setup WizardImageFile & WizardSmallImageFile pixel dimensions
WIZARD_SIZES: dict[int, tuple[int, int]] = {
    100: (164, 314),
    125: (192, 386),
    150: (246, 459),
    175: (273, 556),
    200: (328, 604),
    225: (355, 700),
    250: (410, 797),
}

SMALL_SIZES: dict[int, tuple[int, int]] = {
    100: (55, 55),
    125: (64, 68),
    150: (83, 80),
    175: (92, 97),
    200: (110, 106),
    225: (119, 123),
    250: (138, 140),
}

ICON_DIR = REPO_ROOT / "assets" / "icons"
# The original files are source assets. Never recreate them from a font.
ICON_SHA256 = {
    "badquester.png": "6b923b0a5a587b1c27fd8829f89c468cf7d727f6e17d9395f3257db201993b4d",
    "badquester.ico": "80edd88e775f68f26310f0fe7f19583e556dff320ef0129b9d78169faa003258",
}
BRAND_NAME = "المتخاذل"
_DISPLAY_FAMILY: str = "Segoe UI"
_MONO_FAMILY: str = "Segoe UI"


def _ensure_qt_and_fonts() -> QApplication:
    global _DISPLAY_FAMILY, _MONO_FAMILY
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    # Optional, locally licensed Palestine-Regular.otf; never copy or bundle it.
    # QtFonts preserves the actual family spelling ("Palestine ") and supplies
    # an Arabic-capable system fallback on release machines without the face.
    QtFonts.set_language("ar")
    _DISPLAY_FAMILY = QtFonts.headline_family
    _MONO_FAMILY = QtFonts.body_family
    return app  # type: ignore[return-value]


def _load_brand_icon() -> QImage:
    image = QImage(str(ICON_DIR / "badquester.png"))
    if image.isNull():
        raise RuntimeError("Missing or invalid BQ icon in assets/icons/badquester.png")
    return image


def _draw_bordered_box(
    painter: QPainter,
    rect: QRect,
    *,
    fill: str,
    border: int,
    shadow: int = 0,
) -> QRect:
    """Paint a crisp 0px-radius Neo-Brutalist box with hard offset shadow."""
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    if shadow > 0:
        painter.fillRect(
            QRect(rect.x() + shadow, rect.y() + shadow, rect.width(), rect.height()),
            QColor(INK),
        )
    painter.fillRect(rect, QColor(INK))
    inner = rect.adjusted(border, border, -border, -border)
    painter.fillRect(inner, QColor(fill))
    return inner


def _make_pixel_font(family: str, px: int) -> QFont:
    font = QFont()
    font.setFamilies(QtFonts.families_for_group())
    font.setPixelSize(max(7, int(px)))
    font.setWeight(QFont.Weight.Normal)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 0.0)
    return font


def check_icons() -> list[str]:
    errors = []
    for name, expected in ICON_SHA256.items():
        target = ICON_DIR / name
        if not target.is_file():
            errors.append(f"Missing: {target}")
        elif hashlib.sha256(target.read_bytes()).hexdigest() != expected:
            errors.append(f"Stale/mismatched: {target}")
    return errors


def render_wizard_banner(scale_pct: int, icon: QImage) -> QImage:
    """Render the vertical Welcome/Finish Neo-Brutalist banner at `scale_pct`% DPI."""
    _ensure_qt_and_fonts()
    w, h = WIZARD_SIZES[scale_pct]
    scale = scale_pct / 100.0
    b = max(2, round(2 * scale))
    sh = max(4, round(4 * scale))
    pad = max(11, round(13 * scale))

    img = QImage(w, h, QImage.Format.Format_RGB888)
    img.fill(QColor(CREAM_BG))

    painter = QPainter(img)
    painter.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

    # Full crisp outer ink frame
    ink = QColor(INK)
    painter.fillRect(QRect(0, 0, w, b), ink)
    painter.fillRect(QRect(0, h - b, w, b), ink)
    painter.fillRect(QRect(0, 0, b, h), ink)
    painter.fillRect(QRect(w - b, 0, b, h), ink)

    # 1. Top Primary Yellow hero tile holding the badQuester emblem
    tile_x = b + pad
    tile_y = b + pad
    tile_w = w - 2 * (b + pad) - sh
    tile_h = round(h * 0.32)
    tile_inner = _draw_bordered_box(
        painter,
        QRect(tile_x, tile_y, tile_w, tile_h),
        fill=PRIMARY_YELLOW,
        border=b,
        shadow=sh,
    )

    icon_side = max(24, round(min(tile_inner.width(), tile_inner.height()) * 0.70))
    scaled_icon = icon.scaled(
        icon_side,
        icon_side,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    ix = tile_inner.x() + (tile_inner.width() - scaled_icon.width()) // 2
    iy = tile_inner.y() + (tile_inner.height() - scaled_icon.height()) // 2
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    painter.drawImage(ix, iy, scaled_icon)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)

    # 2. Pure White wordmark card below hero tile
    gap_y = max(9, round(10 * scale))
    footer_reserve = max(14, round(16 * scale))
    card_x = tile_x
    card_y = tile_y + tile_h + sh + gap_y
    card_w = tile_w
    card_h = h - card_y - (b + pad + sh + footer_reserve)
    card_inner = _draw_bordered_box(
        painter,
        QRect(card_x, card_y, card_w, card_h),
        fill=CARD_BG,
        border=b,
        shadow=sh,
    )

    c_pad = max(7, round(8 * scale))
    cx = card_inner.x() + c_pad
    cw = card_inner.width() - 2 * c_pad
    cy = card_inner.y() + c_pad

    # RTL Arabic eyebrow: shape in logical order; never reverse/mirror glyphs.
    sq = max(5, round(6 * scale))
    square_x = cx + cw - sq
    painter.fillRect(QRect(square_x, cy + max(1, round(1 * scale)), sq, sq), ink)
    if sq >= 4:
        painter.fillRect(
            QRect(square_x + 1, cy + max(1, round(1 * scale)) + 1, sq - 2, sq - 2),
            QColor(PRIMARY_YELLOW),
        )

    eyebrow_font = _make_pixel_font(_MONO_FAMILY, round(10 * scale))
    painter.setFont(eyebrow_font)
    efm = QFontMetrics(eyebrow_font)
    painter.setPen(ink)
    painter.drawText(
        QRect(cx, cy - 1, cw - sq - max(4, round(4 * scale)), efm.height() + 2),
        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
        "مركز المهام",
    )
    cy += efm.height() + max(5, round(6 * scale))

    # Real Arabic wordmark, regular weight with zero tracking and centered ink.
    word_px = round(27 * scale)
    word_font = _make_pixel_font(_DISPLAY_FAMILY, word_px)
    wfm = QFontMetrics(word_font)
    word_path = QPainterPath()
    word_path.addText(0, 0, word_font, BRAND_NAME)
    while word_path.boundingRect().width() > cw and word_px > 9:
        word_px -= 1
        word_font = _make_pixel_font(_DISPLAY_FAMILY, word_px)
        wfm = QFontMetrics(word_font)
        word_path = QPainterPath()
        word_path.addText(0, 0, word_font, BRAND_NAME)

    cy += max(4, round(6 * scale))
    word_bounds = word_path.boundingRect()
    q_w = min(cw, round(word_bounds.width()))
    ul_h = max(4, round(5 * scale))
    ul_y = round(cy + (wfm.height() + word_bounds.height()) / 2) - max(2, round(2 * scale))
    painter.fillRect(QRect(cx + (cw - q_w) // 2, ul_y, q_w, ul_h), QColor(PRIMARY_YELLOW))
    # Align the shaped ink bounds, not the advance width or Latin baseline.
    word_transform = QTransform()
    word_transform.translate(cx + cw / 2 - word_bounds.center().x(),
                             cy + wfm.height() / 2 - word_bounds.center().y())
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.fillPath(word_transform.map(word_path), ink)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    cy += wfm.height() + max(8, round(10 * scale))

    # Ink divider rule
    rule_h = max(2, round(2 * scale))
    painter.fillRect(QRect(cx, cy, cw, rule_h), ink)
    cy += rule_h + max(6, round(7 * scale))

    # Version badge pill: v3.0.0
    ver_text = f"v{APP_VERSION}"
    ver_font = _make_pixel_font(_MONO_FAMILY, round(8.5 * scale))
    vfm = QFontMetrics(ver_font)
    vb_border = max(1, round(1.5 * scale))
    vb_pad_x = max(5, round(6 * scale))
    vb_pad_y = max(2, round(3 * scale))
    vb_w = min(cw, vfm.horizontalAdvance(ver_text) + 2 * vb_pad_x + 2 * vb_border)
    vb_h = min(
        max(12, card_inner.bottom() - cy - c_pad + 3),
        vfm.height() + 2 * vb_pad_y + 2 * vb_border,
    )
    vb_inner = _draw_bordered_box(
        painter,
        QRect(cx + cw - vb_w, cy, vb_w, vb_h),
        fill=PRIMARY_YELLOW,
        border=vb_border,
        shadow=0,
    )
    painter.setFont(ver_font)
    painter.setPen(ink)
    painter.drawText(vb_inner, Qt.AlignmentFlag.AlignCenter, ver_text)

    # 3. Footer tactical tag on bottom cream field
    foot_font = _make_pixel_font(_MONO_FAMILY, round(8 * scale))
    ffm = QFontMetrics(foot_font)
    painter.setFont(foot_font)
    painter.setPen(QColor(MUTED_INK))
    foot_y = card_y + card_h + sh + max(4, round(5 * scale))
    painter.drawText(
        QRect(b + 4, foot_y, w - 2 * b - 8, max(ffm.height() + 2, h - b - foot_y - 2)),
        Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
        "محلي · بلا سحابة",
    )

    painter.end()
    return img


def render_small_banner(scale_pct: int, icon: QImage) -> QImage:
    """Render the top-right Inno Setup small header tile at `scale_pct`% DPI."""
    w, h = SMALL_SIZES[scale_pct]
    scale = scale_pct / 100.0
    b = max(2, round(2 * scale))
    sh = max(3, round(3.5 * scale))
    margin = max(2, round(2 * scale))

    img = QImage(w, h, QImage.Format.Format_RGB888)
    img.fill(QColor(CARD_BG))

    painter = QPainter(img)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

    tile_rect = QRect(
        margin,
        margin,
        w - 2 * margin - sh,
        h - 2 * margin - sh,
    )
    inner = _draw_bordered_box(
        painter,
        tile_rect,
        fill=PRIMARY_YELLOW,
        border=b,
        shadow=sh,
    )

    icon_side = max(18, round(min(inner.width(), inner.height()) * 0.70))
    scaled_icon = icon.scaled(
        icon_side,
        icon_side,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    ix = inner.x() + (inner.width() - scaled_icon.width()) // 2
    iy = inner.y() + (inner.height() - scaled_icon.height()) // 2
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    painter.drawImage(ix, iy, scaled_icon)
    painter.end()
    return img


def _encode_bmp_bytes(image: QImage) -> bytes:
    """Encode a `QImage` as deterministic 24-bpp BMP bytes."""
    rgb = image.convertToFormat(QImage.Format.Format_RGB888)
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    ok = rgb.save(buf, "BMP")
    buf.close()
    if not ok:
        raise RuntimeError("Failed to encode QImage to 24-bpp BMP")
    return bytes(buf.data())


def expected_asset_map() -> dict[str, bytes]:
    """Render all 14 Neo-Brutalist Inno Setup BMPs and return `{filename: bmp_bytes}`."""
    _ensure_qt_and_fonts()
    icon = _load_brand_icon()
    out: dict[str, bytes] = {}
    for scale in DPI_SCALES:
        out[f"wizard-{scale}.bmp"] = _encode_bmp_bytes(render_wizard_banner(scale, icon))
        out[f"small-{scale}.bmp"] = _encode_bmp_bytes(render_small_banner(scale, icon))
    return out


def generate_assets(out_dir: Path) -> list[Path]:
    """Write all 14 Neo-Brutalist BMPs into `out_dir`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    assets = expected_asset_map()
    written: list[Path] = []
    for name, payload in assets.items():
        target = out_dir / name
        target.write_bytes(payload)
        written.append(target)
    return written


def check_assets(out_dir: Path) -> list[str]:
    """Return a list of error strings for any missing or stale generated BMPs."""
    assets = expected_asset_map()
    errors: list[str] = []
    for name, expected_bytes in assets.items():
        target = out_dir / name
        if not target.is_file():
            errors.append(f"Missing: {target}")
            continue
        actual_bytes = target.read_bytes()
        if actual_bytes != expected_bytes:
            errors.append(f"Stale/mismatched: {target}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "installer" / "generated",
        help="Output directory for generated BMP banners (default: installer/generated)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify generated BMPs exist and are up to date; exit non-zero if stale.",
    )
    parser.add_argument("--check-icons", action="store_true",
                        help="Validate icon bytes without writing; combine with --check for BMPs.")
    args = parser.parse_args(argv)

    if args.check or args.check_icons:
        errors = check_assets(args.out) if args.check else []
        if args.check_icons:
            errors.extend(check_icons())
        if errors:
            for err in errors:
                print(err, file=sys.stderr)
            return 1
        if args.check:
            print(f"OK: all {len(DPI_SCALES) * 2} Neo-Brutalist installer BMPs in {args.out} are up to date.")
        if args.check_icons:
            print("OK: PNG and Windows ICO brand assets are up to date.")
        return 0

    written = generate_assets(args.out)
    print(f"Generated {len(written)} Neo-Brutalist 24-bpp BMP installer assets in {args.out}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
