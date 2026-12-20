"""Read-only Arabic packaging contracts; no builds, GUI, save access or asset writes."""

from __future__ import annotations

import ast
import os
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from src.ui_shared.typography import (
    ARABIC_FALLBACKS, DEFAULT_BODY_FAMILY, DEFAULT_HEADLINE_FAMILY,
    DEFAULT_MONO_FAMILY, FONT_ROLES, normalize_family, resolve_families,
)

ROOT = Path(__file__).resolve().parents[1]


def source(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8-sig")


def execute_without_imports(name: str, namespace: dict) -> dict:
    """Exercise actual AST bodies with mocked packaging/Qt entry points."""
    tree = ast.parse(source(name), filename=name)
    tree.body = [node for node in tree.body
                 if not isinstance(node, (ast.Import, ast.ImportFrom))
                 or isinstance(node, ast.ImportFrom) and node.module == "__future__"]
    exec(compile(tree, name, "exec"), namespace)
    return namespace


class TestArabicSpec(unittest.TestCase):
    def load_spec(self, private=False, ci=False, missing=None):
        analysis = SimpleNamespace(
            pure=[], zipped_data=[], scripts=[], binaries=[
                ("Qt6Qml.dll", "Qt6Qml.dll", "BINARY"),
                ("Qt6Core.dll", "Qt6Core.dll", "BINARY"),
            ], datas=[
                ("PySide6/translations/qtbase_ar.qm", "ar", "DATA"),
                ("PySide6/translations/qtbase_fr.qm", "fr", "DATA"),
                ("elsewhere/qtbase_en.qm", "en", "DATA"),
                ("assets/fonts/obsolete.ttf", "old", "DATA"),
                ("assets/fonts/Palestine-Regular.otf", "private", "DATA"),
                ("assets/icons/badquester.ico", "icon", "DATA"),
            ],
        )
        namespace = {
            "os": os, "Path": Path, "SPECPATH": str(ROOT),
            "QLibraryInfo": SimpleNamespace(
                path=Mock(return_value="mock-qt/translations"),
                LibraryPath=SimpleNamespace(TranslationsPath="translations")),
            "Analysis": Mock(return_value=analysis), "PYZ": Mock(),
            "EXE": Mock(), "COLLECT": Mock(),
        }
        env = {"BADQUESTER_INCLUDE_LOCAL_PALESTINE": "1" if private else "0"}
        if ci:
            env[ci if isinstance(ci, str) else "CI"] = "true"
        with patch.dict(os.environ, env, clear=True), \
             patch.object(Path, "is_file", lambda path: path.name != missing):
            return execute_without_imports("badQuester.spec", namespace)

    def test_ast_uses_explicit_asset_allowlist_not_directory_sweep(self):
        spec = self.load_spec()
        call = spec["Analysis"].call_args.kwargs
        assets = [(Path(src).relative_to(ROOT / "assets").as_posix(), dest)
                  for src, dest in call["datas"] if Path(src).is_relative_to(ROOT / "assets")]
        self.assertEqual({name for name, _ in assets}, set(spec["ASSET_FILES"]))
        self.assertEqual(len(assets), 16)
        self.assertTrue(all(name.endswith((".ico", ".png", ".wav", ".ttf", ".txt")) for name, _ in assets))
        for font in ("SpaceGrotesk", "PlusJakartaSans", "JetBrainsMono"):
            name = f"fonts/{font}[wght].ttf"
            self.assertIn(name, spec["ASSET_FILES"])
            self.assertIn(f"fonts/OFL-{font}.txt", spec["ASSET_FILES"])
            self.assertFalse(spec["_should_drop_data"](("assets/" + name, name, "DATA")))
        self.assertNotIn((str(ROOT / "assets"), "assets"), call["datas"])
        self.assertIn((str(Path("mock-qt/translations/qtbase_ar.qm")), "PySide6/translations"), call["datas"])
        for token in ("tkinter", "_tkinter", "tcl", "tk", "PySide6.QtQml", "PySide6.QtQuick"):
            self.assertIn(token, call["excludes"])
        self.assertEqual(spec["a"].binaries, [("Qt6Core.dll", "Qt6Core.dll", "BINARY")])

    def test_only_arabic_translation_survives_hook_data(self):
        spec = self.load_spec()
        kept = [entry[0] for entry in spec["a"].datas]
        self.assertEqual(kept, ["PySide6/translations/qtbase_ar.qm", "assets/icons/badquester.ico"])
        drop = spec["_should_drop_data"]
        self.assertFalse(drop((r"PySide6\translations\qtbase_ar.qm", "ar", "DATA")))
        for name in ("qtbase_ar.qm", "PySide6/translations/qt_ar.qm",
                     "PySide6/translations/qtbase_de.qm", "assets/fonts/old.ttf",
                     "assets/fonts/unknown.otf", "assets/fonts/system.ttc"):
            with self.subTest(name=name):
                self.assertTrue(drop((name, name, "DATA")))

    def test_private_font_is_exact_and_explicit(self):
        spec = self.load_spec(private=True)
        self.assertIn((str(ROOT / "assets/fonts/Palestine-Regular.otf"), "assets/fonts"),
                      spec["Analysis"].call_args.kwargs["datas"])
        drop = spec["_should_drop_data"]
        self.assertFalse(drop(("assets/fonts/Palestine-Regular.otf", "font", "DATA")))
        self.assertTrue(drop(("assets/fonts/Arial.ttf", "font", "DATA")))
        self.assertTrue(drop(("other/Palestine-Regular.otf", "font", "DATA")))

    def test_missing_required_translation_or_opt_in_font_fails(self):
        with self.assertRaisesRegex(RuntimeError, "qtbase_ar.qm"):
            self.load_spec(missing="qtbase_ar.qm")
        with self.assertRaisesRegex(RuntimeError, "assets/fonts/Palestine-Regular.otf"):
            self.load_spec(private=True, missing="Palestine-Regular.otf")
        self.load_spec(missing="Palestine-Regular.otf")

    def test_ci_never_permits_private_binary(self):
        for variable in ("CI", "GITHUB_ACTIONS"):
            with self.subTest(variable=variable):
                with self.assertRaisesRegex(RuntimeError, "never permitted in CI"):
                    self.load_spec(private=True, ci=variable)
                self.load_spec(ci=variable)


class TestArabicBuildSafety(unittest.TestCase):
    def test_new_output_is_isolated_and_collisions_fail_before_build(self):
        script = source("build_windows.ps1")
        build = script.index("& $python -m PyInstaller")
        for guard in (
            "#requires -Version 7.0", "[string]$OutputRoot", "[switch]$IncludeLocalPalestine",
            "[IO.Path]::GetFullPath($OutputRoot, $repoRoot)",
            "OutputRoot must be a NEW dedicated folder", "OutputRoot collides with a protected path",
            "ReparsePoint", "Refusing to overwrite existing output", "[StringComparison]::OrdinalIgnoreCase",
        ):
            self.assertLess(script.index(guard), build)
        for value in (
            '$distRoot = Join-Path $repoRoot "dist"', '$workRoot = Join-Path $repoRoot "build"',
            '$distRoot = Join-Path $outputPath "dist"', '$workRoot = Join-Path $outputPath "work"',
            '(Join-Path $workRoot "badQuester")', '--distpath $distRoot --workpath $workRoot',
            '"/DBundleDir=$bundleDir"', '"/O$installerDir"',
        ):
            self.assertIn(value, script)
        self.assertNotIn("Remove-Item -Path $bundleDir", script)
        self.assertNotIn("Remove-Item -Path $workRoot", script)
        self.assertNotIn("Remove-Item -Recurse", script)

    def test_font_switch_is_guarded_and_overrides_inherited_opt_in(self):
        script = source("build_windows.ps1")
        build = script.index("& $python -m PyInstaller")
        self.assertLess(script.index('$IncludeLocalPalestine -and ($env:CI -or $env:GITHUB_ACTIONS)'), build)
        self.assertLess(script.index('Test-Path -LiteralPath $privateFont -PathType Leaf'), build)
        self.assertIn('$env:BADQUESTER_INCLUDE_LOCAL_PALESTINE = if ($IncludeLocalPalestine) { "1" } else { "0" }', script)
        self.assertIn('$env:BADQUESTER_INCLUDE_LOCAL_PALESTINE = $previousPrivateFont', script)
        self.assertIn('$isccArgs += "/DIncludeLocalPalestine=1"', script)
        self.assertIn('Unexpected font binaries in the bundle.', script)
        self.assertIn('(Get-FileHash -LiteralPath $expectedFont).Hash', script)

    def test_existing_forbidden_payload_checks_and_isolated_smoke_remain(self):
        script = source("build_windows.ps1")
        for token in ('"tkinter*"', '"_tkinter*"', '"tcl*"', '"tk[0-9]*"',
                      '"data.json"', '"data.json.*"', '"Qt6Qml*"', '"Qt6Quick*"'):
            self.assertIn(token, script)
        self.assertIn('ONLY _internal/PySide6/translations/qtbase_ar.qm', script)
        self.assertIn('$translations.Count -ne 1', script)
        self.assertIn('$smokeFile = Join-Path $env:TEMP ("bq-smoke-" + [Guid]::NewGuid()', script)
        self.assertIn('@("--smoke", "--data-file", "`"$smokeFile`"")', script)
        self.assertIn('if ($smokeProc.ExitCode -ne 0)', script)
        self.assertIn('"scripts\u005cgenerate_installer_assets.py" --check --check-icons', script)
        self.assertNotIn("--write-icons", script)
        self.assertIn('if (-not (Test-Path -LiteralPath (Join-Path $repoRoot "installer\\generated")))', script)
        self.assertLess(script.index('Test-Path -LiteralPath $arabicMessages -PathType Leaf'),
                        script.index('& $isccPath @isccArgs'))

    def test_installer_preserves_identity_and_excludes_fonts_unless_opted_in(self):
        iss = source("installer/badQuester.iss")
        for value in (
            '#define AppName "المتخاذل"', '#define AppGuid "{76E829A2-6FB4-4B3C-B8E7-B512D7D1E6C0}"',
            'AppMutex=AbdulrhmanBadwy.badQuester.Mutex',
            'DefaultDirName={localappdata}\\Programs\\badQuester',
            'OutputBaseFilename=badQuester-setup-{#AppVersion}',
            'MessagesFile: "compiler:Languages\\Arabic.isl"',
            'Source: "{#BundleDir}\\*"', 'GetEnv("CI")', 'GetEnv("GITHUB_ACTIONS")',
        ):
            self.assertIn(value, iss)
        self.assertEqual(iss.count('AppUserModelID: "AbdulrhmanBadwy.badQuester"'), 2)
        files = iss.split("[Files]", 1)[1].split("[Icons]", 1)[0]
        public, private = files.split("#ifdef IncludeLocalPalestine", 1)
        self.assertIn('Excludes: "Palestine-Regular.otf,*.otf,*.ttc,*.woff,*.woff2"', public)
        self.assertIn('Source: "..\\assets\\fonts\\Palestine-Regular.otf"', private.split("#endif")[0])
        self.assertNotIn("[InstallDelete]", iss)
        self.assertNotIn("[UninstallDelete]", iss)
        self.assertTrue((ROOT / "installer/badQuester.iss").read_bytes().startswith(b"\xef\xbb\xbf"))

    def test_public_workflow_does_not_opt_into_font_and_uses_arabic_title(self):
        workflow = source(".github/workflows/release.yml")
        self.assertIn('run: .\\build_windows.ps1', workflow)
        self.assertIn('--title "المتخاذل $tag"', workflow)
        self.assertNotIn("IncludeLocalPalestine", workflow)
        self.assertNotIn("BADQUESTER_INCLUDE_LOCAL_PALESTINE", workflow)

    def test_all_fourteen_existing_bmps_are_valid_24_bit_images(self):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}):
            from scripts.generate_installer_assets import expected_asset_map

            assets = expected_asset_map()
        wizard = ((164, 314), (192, 386), (246, 459), (273, 556), (328, 604), (355, 700), (410, 797))
        small = ((55, 55), (64, 68), (83, 80), (92, 97), (110, 106), (119, 123), (138, 140))
        names = []
        for kind, dimensions in (("wizard", wizard), ("small", small)):
            for scale, (width, height) in zip(range(100, 251, 25), dimensions):
                name = f"{kind}-{scale}.bmp"
                names.append(name)
                with self.subTest(name=name):
                    payload = assets[name]
                    self.assertEqual(payload[:2], b"BM")
                    self.assertEqual(struct.unpack_from("<I", payload, 2)[0], len(payload))
                    self.assertEqual(struct.unpack_from("<ii", payload, 18), (width, height))
                    self.assertEqual(struct.unpack_from("<HHI", payload, 26), (1, 24, 0))
                    offset = struct.unpack_from("<I", payload, 10)[0]
                    self.assertEqual(len(payload) - offset, ((width * 3 + 3) // 4 * 4) * height)
        self.assertEqual(set(assets), set(names))


class TestArabicRuntimeMocks(unittest.TestCase):
    def bootstrap(self, *, empty=False, rtl=True, error=None, frozen=True, smoke=True):
        app = Mock()
        app._arabic_translator.isEmpty.return_value = empty
        app.layoutDirection.return_value = "rtl" if rtl else "ltr"
        window = Mock()
        window.SCREEN_NAMES = ("dashboard", "quests")
        namespace = {
            "sys": SimpleNamespace(frozen=frozen),
            "QApplication": SimpleNamespace(instance=Mock(return_value=app)),
            "Qt": SimpleNamespace(LayoutDirection=SimpleNamespace(RightToLeft="rtl")),
            "configure_application": Mock(), "set_app_user_model_id": Mock(),
            "APP_USER_MODEL_ID": "AbdulrhmanBadwy.badQuester", "QtFonts": Mock(),
            "load_icon": Mock(), "release_app_mutex": Mock(),
            "QtBadQuesterApp": Mock(return_value=window),
        }
        namespace["QtBadQuesterApp"].SCREEN_NAMES = window.SCREEN_NAMES
        namespace["load_icon"].return_value.isNull.return_value = True
        execute_without_imports("src/ui_qt/bootstrap.py", namespace)
        loader = Mock(return_value=("ar", error))
        callback = Mock()
        result = namespace["run_qt"](
            load_startup=loader, error_title="المتخاذل — خطأ في البدء",
            quest_service=None, xp_service=None, streak_service=None,
            statistics_service=None, achievement_service=None,
            run_loop=False, smoke=smoke, single_instance=False, error_callback=callback,
        )
        return result, loader, callback, namespace

    def test_frozen_smoke_rejects_empty_translation_and_ltr_after_storage(self):
        for empty, rtl in ((True, True), (False, False)):
            with self.subTest(empty=empty, rtl=rtl):
                result, loader, _, _ = self.bootstrap(empty=empty, rtl=rtl)
                self.assertEqual(result, 1)
                loader.assert_called_once()

    def test_frozen_arabic_smoke_visits_screens(self):
        result, loader, _, namespace = self.bootstrap()
        self.assertEqual(result, 0)
        loader.assert_called_once()
        self.assertEqual(namespace["QtBadQuesterApp"].return_value.navigate.call_count, 2)

    def test_startup_error_preserves_callers_arabic_application_title(self):
        result, _, callback, _ = self.bootstrap(error="synthetic error", smoke=False)
        self.assertEqual(result, 1)
        callback.assert_called_once_with("المتخاذل — خطأ في البدء", "synthetic error")

    def test_translator_uses_qt_translation_path_and_is_retained(self):
        translator = Mock()
        app = SimpleNamespace(setLayoutDirection=Mock(), setApplicationName=Mock(), installTranslator=Mock())
        locale = Mock()
        namespace = {
            "QLocale": locale, "Qt": SimpleNamespace(LayoutDirection=SimpleNamespace(RightToLeft="rtl")),
            "QLibraryInfo": SimpleNamespace(path=Mock(return_value="qt-translation-path"),
                                             LibraryPath=SimpleNamespace(TranslationsPath="translations")),
            "QTranslator": Mock(return_value=translator), "QtFonts": Mock(),
            "i18n": SimpleNamespace(set_language=Mock(), core=SimpleNamespace(SHELL={"app_name": "المتخاذل"})),
        }
        execute_without_imports("src/ui_qt/localization.py", namespace)
        namespace["configure_arabic_application"](app)
        namespace["configure_arabic_application"](app)
        translator.load.assert_called_once_with("qtbase_ar", "qt-translation-path")
        self.assertIs(app._arabic_translator, translator)
        app.installTranslator.assert_called_once_with(translator)
        app.setApplicationName.assert_called_with("المتخاذل")

    def font_namespace(self, families, registered):
        database = Mock()
        database.families.return_value = families
        database.addApplicationFont.return_value = 17
        database.applicationFontFamilies.return_value = registered
        namespace = {
            "os": os, "Path": Path, "QFontDatabase": database, "QFont": Mock(), "QRawFont": Mock(),
            "resolve_asset_path": Mock(return_value=Path("mock-assets/Palestine-Regular.otf")),
            "ARABIC_FALLBACKS": ARABIC_FALLBACKS, "DEFAULT_BODY_FAMILY": DEFAULT_BODY_FAMILY,
            "DEFAULT_HEADLINE_FAMILY": DEFAULT_HEADLINE_FAMILY, "DEFAULT_MONO_FAMILY": DEFAULT_MONO_FAMILY,
            "FONT_ROLES": FONT_ROLES, "normalize_family": normalize_family, "resolve_families": resolve_families,
        }
        return execute_without_imports("src/ui_qt/theme/fonts.py", namespace)

    def test_offscreen_zero_or_unusable_families_register_installed_windows_font(self):
        for exposed in ([], ["Non Arabic Face"]):
            with self.subTest(exposed=exposed):
                namespace = self.font_namespace(exposed, ["Arial"])
                with patch.dict(os.environ, {"WINDIR": "mock-windows"}, clear=True), \
                     patch.object(Path, "is_file", lambda path: path.name == "arial.ttf"):
                    namespace["QtFonts"].set_language("ar")
                self.assertEqual(namespace["QtFonts"].body_family, "Arial")
                namespace["QFontDatabase"].addApplicationFont.assert_called_once_with(
                    str(Path("mock-windows/Fonts/arial.ttf")))

    def test_palestine_exact_family_avoids_system_enumeration(self):
        namespace = self.font_namespace([], ["Palestine "])
        with patch.dict(os.environ, {"WINDIR": "mock-windows"}, clear=True), \
             patch.object(Path, "is_file", return_value=True):
            namespace["QtFonts"].set_language("ar")
        self.assertEqual(namespace["QtFonts"].body_family, "Palestine ")
        namespace["QFontDatabase"].families.assert_not_called()
        calls = namespace["QFontDatabase"].addApplicationFont.call_args_list
        self.assertIn(str(Path("mock-windows/Fonts/verdana.ttf")), [call.args[0] for call in calls])
        self.assertIn(str(Path("mock-windows/Fonts/arial.ttf")), [call.args[0] for call in calls])


if __name__ == "__main__":
    unittest.main()
