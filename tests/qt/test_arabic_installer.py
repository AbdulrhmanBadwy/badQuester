"""Arabic installer/brand contract, exercising artwork entirely in memory."""

from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
import io
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from tests.qt.harness import HAS_PYSIDE6, ensure_qapplication

if HAS_PYSIDE6:
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QImage, QImageReader, QRawFont
    from scripts import generate_installer_assets as assets
    from src.ui_qt.theme.fonts import QtFonts
    from src.ui_shared.tokens import CREAM_BG, INK

ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(HAS_PYSIDE6, "PySide6-Essentials is not installed")
class TestArabicInstallerArtwork(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = ensure_qapplication()
        # A regression to disk-backed generation fails, even in a temp directory.
        with patch.object(Path, "write_bytes", side_effect=AssertionError("binary write")), \
             patch.object(Path, "mkdir", side_effect=AssertionError("directory write")):
            cls.banners = assets.expected_asset_map()
            cls.icons = {name: (assets.ICON_DIR / name).read_bytes() for name in assets.ICON_SHA256}

    def test_all_fourteen_bmps_have_original_dimensions_and_24bpp(self) -> None:
        self.assertEqual(assets.WIZARD_SIZES, {
            100: (164, 314), 125: (192, 386), 150: (246, 459),
            175: (273, 556), 200: (328, 604), 225: (355, 700), 250: (410, 797),
        })
        self.assertEqual(assets.SMALL_SIZES, {
            100: (55, 55), 125: (64, 68), 150: (83, 80),
            175: (92, 97), 200: (110, 106), 225: (119, 123), 250: (138, 140),
        })
        self.assertEqual(len(self.banners), 14)
        for scale in assets.DPI_SCALES:
            for kind, sizes in (("wizard", assets.WIZARD_SIZES), ("small", assets.SMALL_SIZES)):
                with self.subTest(kind=kind, scale=scale):
                    payload = self.banners[f"{kind}-{scale}.bmp"]
                    self.assertEqual(payload[:2], b"BM")
                    self.assertEqual(struct.unpack_from("<ii", payload, 18), sizes[scale])
                    self.assertEqual(struct.unpack_from("<H", payload, 28)[0], 24)
                    image = QImage.fromData(payload, "BMP")
                    self.assertFalse(image.isNull())
                    if kind == "wizard":
                        self.assertEqual(image.pixelColor(0, 0).name().upper(), INK)
                        self.assertEqual(image.pixelColor(8, 8).name().upper(), CREAM_BG)

    def test_png_and_all_windows_ico_frames_decode_at_exact_sizes(self) -> None:
        png = QImage.fromData(self.icons["badquester.png"], "PNG")
        self.assertEqual((png.width(), png.height()), (512, 512))
        sizes = (16, 16, 32, 48, 64, 128, 256)
        ico = self.icons["badquester.ico"]
        self.assertEqual(struct.unpack_from("<HHH", ico), (0, 1, len(sizes)))
        next_offset = 6 + len(sizes) * 16
        for index, size in enumerate(sizes):
            entry = struct.unpack_from("<BBBBHHII", ico, 6 + index * 16)
            self.assertEqual(entry[:6], (size % 256, size % 256, 0, 0, 0, 32))
            length, offset = entry[6:]
            self.assertEqual(offset, next_offset)
            frame = QImage.fromData(ico[offset:offset + length], "PNG")
            self.assertEqual((frame.width(), frame.height()), (size, size))
            next_offset += length
        self.assertEqual(next_offset, len(ico))
        # Validate the actual ICO container with Qt, not just our own directory parser.
        buffer = QBuffer()
        buffer.setData(QByteArray(ico))
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        reader = QImageReader(buffer, b"ico")
        self.assertEqual(reader.imageCount(), len(sizes))
        for index, size in enumerate(sizes):
            self.assertTrue(reader.jumpToImage(index))
            frame = reader.read()
            self.assertFalse(frame.isNull(), reader.errorString())
            self.assertEqual((frame.width(), frame.height()), (size, size))

    def test_banners_use_original_bq_png_and_windows_icon(self) -> None:
        self.assertEqual(assets.check_icons(), [])
        self.assertEqual(assets._load_brand_icon(), QImage.fromData(self.icons["badquester.png"]))
        with patch.object(assets, "_load_brand_icon", wraps=assets._load_brand_icon) as load:
            self.assertEqual(assets.expected_asset_map(), self.banners)
            load.assert_called_once_with()

    def test_windows_fallback_renders_without_local_font_copying(self) -> None:
        with patch.object(QtFonts, "headline_family", "Segoe UI"), \
             patch.object(QtFonts, "body_family", "Segoe UI"), \
             patch.object(Path, "write_bytes", side_effect=AssertionError("binary write")):
            icon = assets._load_brand_icon()
            self.assertFalse(icon.isNull())
            banner = assets.render_wizard_banner(100, icon)
            self.assertEqual((banner.width(), banner.height()), (164, 314))
            font = assets._make_pixel_font("Segoe UI", 32)
            self.assertTrue(QRawFont.fromFont(font).supportsCharacter(ord("م")))
        assets._ensure_qt_and_fonts()

    def test_rendering_is_deterministic_without_writes(self) -> None:
        with patch.object(Path, "write_bytes", side_effect=AssertionError("binary write")), \
             patch.object(Path, "mkdir", side_effect=AssertionError("directory write")):
            self.assertEqual(assets.expected_asset_map(), self.banners)
            self.assertEqual(assets.check_icons(), [])

    def test_cli_checks_are_read_only_and_preserve_bmp_check(self) -> None:
        with patch.object(assets, "check_assets", return_value=[]) as bmps, \
             patch.object(assets, "check_icons", return_value=[]) as icons, \
             patch.object(assets, "generate_assets", side_effect=AssertionError("write")), \
             redirect_stdout(io.StringIO()):
            self.assertEqual(assets.main(["--check"]), 0)
            icons.assert_not_called()
            self.assertEqual(assets.main(["--check-icons"]), 0)
            self.assertEqual(assets.main(["--check", "--check-icons"]), 0)
            self.assertEqual(bmps.call_count, 2)
            self.assertEqual(icons.call_count, 2)
        with patch.object(assets, "check_icons", return_value=["Stale/mismatched: icon"]), \
             redirect_stderr(io.StringIO()):
            self.assertEqual(assets.main(["--check-icons"]), 1)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            assets.main(["--write-icons"])

    def test_icon_checker_detects_missing_and_stale_without_writes(self) -> None:
        with patch.object(Path, "is_file", return_value=False):
            self.assertEqual(len(assets.check_icons()), 2)
        with patch.object(Path, "is_file", return_value=True), \
             patch.object(Path, "read_bytes", return_value=b"stale"):
            self.assertEqual(len(assets.check_icons()), 2)


class TestArabicInstallerCompatibility(unittest.TestCase):
    def test_arabic_ui_preserves_upgrade_and_save_identity(self) -> None:
        iss = (ROOT / "installer/badQuester.iss").read_text(encoding="utf-8-sig")
        theme = (ROOT / "installer/neo_theme.iss").read_text(encoding="utf-8-sig")
        for value in (
            '#define AppName "المتخاذل"',
            '#define AppGuid "{76E829A2-6FB4-4B3C-B8E7-B512D7D1E6C0}"',
            'AppId={#StringChange(AppGuid, "{", "{{")}',
            'DefaultDirName={localappdata}\\Programs\\badQuester',
            'AppMutex=AbdulrhmanBadwy.badQuester.Mutex',
            'UsePreviousAppDir=yes', 'UsePreviousTasks=yes',
            'MessagesFile: "compiler:Languages\\Arabic.isl"',
            'Name: "english"; MessagesFile: "compiler:Default.isl"',
            'Languages: english', 'Languages: arabic',
            'arabic.SetupWindowTitle=تثبيت المتخاذل', 'UninstallAppFullTitle=إزالة المتخاذل',
            'FinishedHeadingLabel=المتخاذل جاهز',
            'Description: "إنشاء اختصار على سطح المكتب"',
            'Description: "تشغيل المتخاذل"',
        ):
            self.assertIn(value, iss)
        self.assertIn('تحديث المتخاذل', theme)
        self.assertIn('اكتمل التحديث', theme)
        self.assertIn('%APPDATA%\\badQuester', theme)
        self.assertEqual(iss.count('AppUserModelID: "AbdulrhmanBadwy.badQuester"'), 2)
        self.assertIn('Name: "{autoprograms}\\{#AppName}"', iss)
        self.assertIn('Name: "{autodesktop}\\{#AppName}"', iss)
        self.assertNotIn('FlipControls', theme)
        self.assertNotIn('BiDiMode :=', theme)
        self.assertNotIn('fsBold', theme)
        self.assertIn('Excludes: "Palestine-Regular.otf,*.otf,*.ttc,*.woff,*.woff2"', iss)
        private_files = iss.split('[Files]', 1)[1].split('[Icons]', 1)[0]
        private_font = private_files.split('#ifdef IncludeLocalPalestine', 1)[1].split('#endif', 1)[0]
        self.assertIn('Source: "..\\assets\\fonts\\Palestine-Regular.otf"', private_font)
        self.assertTrue((ROOT / 'installer/badQuester.iss').read_bytes().startswith(b'\xef\xbb\xbf'))
        self.assertTrue((ROOT / 'installer/neo_theme.iss').read_bytes().startswith(b'\xef\xbb\xbf'))

    def test_legacy_cleanup_never_recursively_deletes_or_matches_wildcards(self) -> None:
        iss = (ROOT / "installer/badQuester.iss").read_text(encoding="utf-8-sig")
        theme = (ROOT / "installer/neo_theme.iss").read_text(encoding="utf-8-sig")
        self.assertNotIn('[InstallDelete]', iss)
        self.assertNotIn('[UninstallDelete]', iss)
        self.assertNotIn('DelTree', theme)
        self.assertNotIn('RemoveDir', theme)
        self.assertNotIn('FindFirst', theme)
        self.assertNotIn('*', theme)
        self.assertEqual(theme.count('DeleteFile('), 1)
        self.assertIn('Target := Link.TargetPath;', theme)
        self.assertIn('if CompareText(ExpandFileName(Target),', theme)
        self.assertIn("ExpandFileName(ExpandConstant('{app}\\badQuester.exe'))) = 0 then", theme)
        self.assertIn("RemoveLegacyShortcut(ExpandConstant('{autoprograms}\\badQuester.lnk'))", theme)
        self.assertIn("RemoveLegacyShortcut(ExpandConstant('{autodesktop}\\badQuester.lnk'))", theme)
        self.assertIn('CurStep = ssPostInstall', theme)


if __name__ == "__main__":
    unittest.main()
