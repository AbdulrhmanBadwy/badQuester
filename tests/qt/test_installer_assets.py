"""Phase 8 tests: Neo-Brutalist Inno Setup 24-bpp BMP asset generator & installer manifest checks."""

from __future__ import annotations

from pathlib import Path
import struct
import tempfile
import unittest

from src.ui_shared.tokens import CARD_BG, CREAM_BG, INK, PRIMARY_YELLOW
from tests.qt.harness import HAS_PYSIDE6, ensure_qapplication

if HAS_PYSIDE6:
    from PySide6.QtGui import QColor, QImage
    from scripts.generate_installer_assets import (
        DPI_SCALES,
        SMALL_SIZES,
        WIZARD_SIZES,
        check_assets,
        generate_assets,
        main as generate_main,
    )

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _read_bmp_header(path: Path) -> tuple[int, int, int]:
    """Return `(width, height, bits_per_pixel)` from a Windows BMP file header."""
    raw = path.read_bytes()
    if raw[:2] != b"BM":
        raise AssertionError(f"{path.name} is not a BMP file (magic={raw[:2]!r})")
    width, height = struct.unpack_from("<ii", raw, 18)
    (bpp,) = struct.unpack_from("<H", raw, 28)
    return abs(width), abs(height), bpp


class TestInstallerAssetsAndManifest(unittest.TestCase):
    """Verifies all 14 24-bpp DPI BMPs, Neo-Brutalist palette probes, --check, and .iss contract."""

    def test_generate_all_14_24bpp_bmps_palette_probes_and_check_flag(self) -> None:
        if not HAS_PYSIDE6:
            self.skipTest("PySide6-Essentials is not installed")
        ensure_qapplication()

        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td)
            written = generate_assets(out_dir)
            self.assertEqual(len(written), len(DPI_SCALES) * 2)

            # Verify exact dimensions & 24-bpp format for all 14 BMPs
            for scale in DPI_SCALES:
                wiz_path = out_dir / f"wizard-{scale}.bmp"
                sml_path = out_dir / f"small-{scale}.bmp"
                self.assertTrue(wiz_path.is_file())
                self.assertTrue(sml_path.is_file())

                w, h, bpp = _read_bmp_header(wiz_path)
                self.assertEqual((w, h), WIZARD_SIZES[scale], f"Mismatch on {wiz_path.name}")
                self.assertEqual(bpp, 24, f"{wiz_path.name} must be 24-bpp BMP, got {bpp}")

                sw, sh, sbpp = _read_bmp_header(sml_path)
                self.assertEqual((sw, sh), SMALL_SIZES[scale], f"Mismatch on {sml_path.name}")
                self.assertEqual(sbpp, 24, f"{sml_path.name} must be 24-bpp BMP, got {sbpp}")

            # Pixel palette probes on wizard-100.bmp and wizard-200.bmp
            for scale in (100, 200):
                sc = scale / 100.0
                b = max(2, round(2 * sc))
                pad = max(11, round(13 * sc))
                wiz = QImage(str(out_dir / f"wizard-{scale}.bmp"))
                self.assertFalse(wiz.isNull())

                # Outer 2px frame is INK (#0A0A0A)
                self.assertEqual(wiz.pixelColor(0, 0).name().upper(), INK)
                # Outer field inside frame is Archival Cream (#FAF7F0)
                self.assertEqual(wiz.pixelColor(b + 3, b + 3).name().upper(), CREAM_BG)
                # Top hero tile interior corner is Primary Yellow (#FFD400)
                tile_inner_x = b + pad + b + 3
                tile_inner_y = b + pad + b + 3
                self.assertEqual(
                    wiz.pixelColor(tile_inner_x, tile_inner_y).name().upper(),
                    PRIMARY_YELLOW,
                )
                # Lower white card interior contains Pure White (#FFFFFF)
                white_hits = 0
                card_probe_y = round(wiz.height() * 0.80)
                for px in range(tile_inner_x, wiz.width() - tile_inner_x, 4):
                    if wiz.pixelColor(px, card_probe_y).name().upper() == CARD_BG:
                        white_hits += 1
                self.assertGreater(white_hits, 5, f"Expected white card surface in wizard-{scale}.bmp")

            # Pixel palette probes on small-100.bmp
            small = QImage(str(out_dir / "small-100.bmp"))
            self.assertEqual(small.pixelColor(0, 0).name().upper(), CARD_BG)
            self.assertEqual(small.pixelColor(6, 6).name().upper(), PRIMARY_YELLOW)
            self.assertEqual(
                small.pixelColor(small.width() - 3, small.height() - 3).name().upper(),
                INK,
            )

            # --check passes on clean directory and fails when a file becomes stale
            self.assertEqual(check_assets(out_dir), [])
            self.assertEqual(generate_main(["--out", str(out_dir), "--check"]), 0)

            stale = out_dir / "wizard-100.bmp"
            data = bytearray(stale.read_bytes())
            data[-1] ^= 0xFF
            stale.write_bytes(bytes(data))
            self.assertTrue(len(check_assets(out_dir)) > 0)
            self.assertNotEqual(generate_main(["--out", str(out_dir), "--check"]), 0)

    def test_inno_setup_manifest_enforces_aumid_on_both_shortcuts_and_theme(self) -> None:
        iss_text = (REPO_ROOT / "installer" / "badQuester.iss").read_text(encoding="utf-8")
        theme_text = (REPO_ROOT / "installer" / "neo_theme.iss").read_text(encoding="utf-8")

        self.assertIn('AppMutex=AbdulrhmanBadwy.badQuester.Mutex', iss_text)
        self.assertIn('WizardStyle=modern', iss_text)
        self.assertIn('#include "neo_theme.iss"', iss_text)
        self.assertNotIn('[InstallDelete]', iss_text)
        self.assertIn('MessagesFile: "compiler:Languages\\Arabic.isl"', iss_text)
        self.assertIn("ExpandFileName(Target)", theme_text)

        # Adjustment 1: AppUserModelID on BOTH {autoprograms} and {autodesktop}
        icon_lines = [
            line.strip()
            for line in iss_text.splitlines()
            if line.strip().startswith("Name:") and "badQuester.exe" in line
        ]
        self.assertEqual(len(icon_lines), 2)
        self.assertTrue(any("{autoprograms}" in ln for ln in icon_lines))
        self.assertTrue(any("{autodesktop}" in ln for ln in icon_lines))
        for ln in icon_lines:
            self.assertIn(
                'AppUserModelID: "AbdulrhmanBadwy.badQuester"',
                ln,
                f"Missing AppUserModelID on shortcut line: {ln}",
            )

        # Archival Cream BGR token ($00F0F7FA), proper header rule parenting, and badQuester casing
        self.assertIn("$00F0F7FA", theme_text)
        self.assertIn("تثبيت المتخاذل", iss_text)
        self.assertIn("تحديث المتخاذل", theme_text)
        self.assertIn("اكتمل التحديث", theme_text)
        self.assertIn("NeoRule(WizardForm.InnerPage, WizardForm.Bevel1.Top)", theme_text)
        self.assertIn("NeoRule(WizardForm, WizardForm.Bevel.Top)", theme_text)


if __name__ == "__main__":
    unittest.main()
