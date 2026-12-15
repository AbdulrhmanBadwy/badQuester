"""Unit tests for framework-agnostic `src/ui_shared` modules and `src/ui` shims."""

from __future__ import annotations

from datetime import date, datetime, timedelta
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from src.services import (
    AchievementService,
    QuestService,
    StatisticsService,
    XPService,
)
from src.storage import JsonManager
from src.storage.json_manager import SCHEMA_VERSION
import src.ui.sound as tk_sound
import src.ui.theme as tk_theme
from src.ui.screens import AchievementsScreen, DashboardScreen, StatisticsScreen
from src.ui_shared import (
    APP_MUTEX_NAME,
    APP_NAME,
    APP_USER_MODEL_ID,
    APP_VERSION,
    BORDER_RADIUS,
    BORDER_WIDTH,
    CARD_BG,
    CARD_SHADOW_OFFSET,
    CONTROL_SHADOW_OFFSET,
    CREAM_BG,
    ERROR_BG,
    ERROR_RED,
    FONT_ROLES,
    GUTTER_LG,
    GUTTER_MD,
    GUTTER_SM,
    GUTTER_XL,
    GUTTER_XS,
    INK,
    MAIN_BG,
    PAGE_MARGIN,
    PAPER_BG,
    PRIMARY_YELLOW,
    QuestActions,
    SCREEN_NAMES,
    SCREEN_TO_NAV_KEY,
    SECONDARY_BG,
    SECONDARY_BLUE,
    SECTION_GAP,
    SIDEBAR_NAV_SPECS,
    SINGLE_INSTANCE_KEY,
    SUCCESS_BG,
    SUCCESS_GREEN,
    ThemePalette,
    achievements_columns,
    build_screen_cache_token,
    build_shell_cache_token,
    build_weekly_activity_bars,
    build_xp_history_bars,
    dashboard_layout_mode,
    difficulty_badge_variant,
    format_deadline_caption,
    format_editorial_date,
    format_header_dateline,
    format_short_month_day,
    format_xp,
    get_input_bg,
    get_main_bg,
    greeting_for_time,
    is_compact_detail_layout,
    player_initials,
    quests_compact_controls,
    quests_compact_filters,
    quests_grid_columns,
    resolve_asset_path,
    resolve_families,
    show_header_online_badge,
    single_instance_key,
    statistics_layout_mode,
)
import src.ui_shared.sound as shared_sound

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestUISharedTokensAndDesignManifest(unittest.TestCase):
    """Verify `src/ui_shared/tokens.py` & `typography.py` match `design-context/tokens.json`."""

    def test_tokens_match_design_context_manifest(self) -> None:
        manifest_path = PROJECT_ROOT / "design-context" / "tokens.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

        colors_by_id = {entry["id"]: entry["value"] for entry in manifest["colors"]}
        self.assertEqual(CARD_BG, colors_by_id["card-bg"])
        self.assertEqual(ERROR_BG, colors_by_id["error-bg"])
        self.assertEqual(ERROR_RED, colors_by_id["error-red"])
        self.assertEqual(INK, colors_by_id["ink"])
        self.assertEqual(MAIN_BG, colors_by_id["main-bg"])
        self.assertEqual(CREAM_BG, colors_by_id["main-bg"])
        self.assertEqual(PRIMARY_YELLOW, colors_by_id["primary-yellow"])
        self.assertEqual(SECONDARY_BG, colors_by_id["secondary-bg"])
        self.assertEqual(SECONDARY_BLUE, colors_by_id["secondary-blue"])
        self.assertEqual(SUCCESS_BG, colors_by_id["success-bg"])
        self.assertEqual(SUCCESS_GREEN, colors_by_id["success-green"])

        for entry in manifest["radius"]:
            self.assertEqual(entry["value"], f"{BORDER_RADIUS}px")

        spacing_by_id = {entry["id"]: int(entry["value"].removesuffix("px")) for entry in manifest["spacing"]}
        self.assertEqual(GUTTER_XS, spacing_by_id["gutter-xs"])
        self.assertEqual(GUTTER_SM, spacing_by_id["gutter-sm"])
        self.assertEqual(GUTTER_MD, spacing_by_id["gutter-md"])
        self.assertEqual(GUTTER_LG, spacing_by_id["gutter-lg"])
        self.assertEqual(GUTTER_XL, spacing_by_id["gutter-xl"])
        self.assertEqual(PAGE_MARGIN, spacing_by_id["page-margin"])
        self.assertEqual(SECTION_GAP, spacing_by_id["section"])

        self.assertEqual(BORDER_WIDTH, 2)
        self.assertEqual(CARD_SHADOW_OFFSET, 4)
        self.assertEqual(CONTROL_SHADOW_OFFSET, 2)

        roles_by_id = {role.id: role for role in FONT_ROLES.values()}
        family_expected = {
            "headline": "Space Grotesk",
            "body": "Plus Jakarta Sans",
            "mono": "JetBrains Mono",
        }
        for entry in manifest["type"]:
            role = roles_by_id[entry["id"]]
            self.assertEqual(family_expected[role.family_group], entry["family"])
            self.assertEqual(role.px_size, int(entry["size"].removesuffix("px")))
            self.assertEqual(role.weight, int(entry["weight"]))
            self.assertEqual(role.line_height_px, int(entry["lineHeight"].removesuffix("px")))
            self.assertAlmostEqual(
                role.letter_spacing_px,
                float(entry["letterSpacing"].removesuffix("px")),
            )

    def test_identity_and_schema_constants(self) -> None:
        self.assertEqual(APP_NAME, "badQuester")
        self.assertEqual(APP_VERSION, "3.2.1")
        self.assertEqual(APP_USER_MODEL_ID, "AbdulrhmanBadwy.badQuester")
        self.assertEqual(APP_MUTEX_NAME, "AbdulrhmanBadwy.badQuester.Mutex")
        self.assertTrue(SINGLE_INSTANCE_KEY.startswith(f"{APP_USER_MODEL_ID}."))
        self.assertNotEqual(single_instance_key("alice"), single_instance_key("bob"))
        self.assertEqual(SCHEMA_VERSION, 2)


class TestUISharedPaletteCacheTypographyAndFormatting(unittest.TestCase):
    """Verify palette switching, cache-token theme invalidation, typography, and formatters."""

    def tearDown(self) -> None:
        ThemePalette.set_mode("cream")

    def test_palette_and_cache_tokens_invalidate_on_theme_change(self) -> None:
        ThemePalette.set_mode("cream")
        self.assertEqual(ThemePalette.mode(), "cream")
        self.assertEqual(get_main_bg(), CREAM_BG)
        self.assertEqual(get_input_bg(), CREAM_BG)

        fixed_now = datetime(2026, 12, 15, 14, 0, 0)
        fixed_day = date(2026, 12, 15)
        state = (1, 1000, 500)

        shell_cream = build_shell_cache_token(state, now=fixed_now)
        screen_cream = build_screen_cache_token(state, (3,), today=fixed_day)
        self.assertEqual(shell_cream[1], "cream")
        self.assertEqual(screen_cream[1], "cream")

        ThemePalette.set_mode("paper")
        self.assertEqual(ThemePalette.mode(), "paper")
        self.assertEqual(get_main_bg(), PAPER_BG)
        self.assertEqual(get_input_bg(), SECONDARY_BG)

        shell_paper = build_shell_cache_token(state, now=fixed_now)
        screen_paper = build_screen_cache_token(state, (3,), today=fixed_day)
        self.assertEqual(shell_paper[1], "paper")
        self.assertEqual(screen_paper[1], "paper")
        self.assertNotEqual(shell_cream, shell_paper)
        self.assertNotEqual(screen_cream, screen_paper)

    def test_typography_resolution(self) -> None:
        stitch = resolve_families(["Space Grotesk", "Plus Jakarta Sans", "JetBrains Mono", "Arial"])
        self.assertEqual(stitch.headline, "Space Grotesk")
        self.assertEqual(stitch.body, "Plus Jakarta Sans")
        self.assertEqual(stitch.mono, "JetBrains Mono")

        fallback = resolve_families(["Arial", "Courier New"])
        self.assertEqual(fallback.headline, "Arial")
        self.assertEqual(fallback.body, "Arial")
        self.assertEqual(fallback.mono, "Courier New")

    def test_formatting_helpers_and_assets(self) -> None:
        self.assertEqual(format_xp(12450), "12,450 XP")
        self.assertEqual(format_xp(25, signed=True), "+25 XP")
        self.assertEqual(format_editorial_date("2026-12-07"), "DEC 07, 2026")
        self.assertEqual(format_short_month_day("2026-12-06T12:00:00"), "DEC 06")
        self.assertEqual(
            format_deadline_caption("2026-12-06", today=date(2026, 12, 7)),
            ("OVERDUE · DEC 06", "overdue"),
        )
        self.assertEqual(
            format_deadline_caption("2026-12-07", today=date(2026, 12, 7)),
            ("DUE TODAY · DEC 07", "due_soon"),
        )
        self.assertEqual(
            format_deadline_caption("2026-12-08", today=date(2026, 12, 7)),
            ("1D LEFT · DEC 08", "due_soon"),
        )
        self.assertEqual(
            format_deadline_caption("2026-12-12", today=date(2026, 12, 7)),
            ("DUE DEC 12", "scheduled"),
        )
        self.assertEqual(
            format_header_dateline(datetime(2026, 12, 7, 10, 0)),
            "MON, DEC 07, 2026 · COMMAND CENTER",
        )
        self.assertEqual(
            greeting_for_time("Alex", datetime(2026, 12, 7, 9, 0)),
            "GOOD MORNING, ALEX",
        )
        self.assertEqual(
            greeting_for_time("Alex", datetime(2026, 12, 7, 14, 0)),
            "GOOD AFTERNOON, ALEX",
        )
        self.assertEqual(
            greeting_for_time("Alex", datetime(2026, 12, 7, 20, 0)),
            "GOOD EVENING, ALEX",
        )
        self.assertEqual(player_initials("Alex Mercer"), "AM")
        self.assertEqual(player_initials("Badwy"), "BA")
        self.assertEqual(player_initials("   "), "OP")
        self.assertEqual(difficulty_badge_variant("Hard"), "error")
        self.assertEqual(difficulty_badge_variant("Medium"), "yellow")
        self.assertEqual(difficulty_badge_variant("Easy"), "neutral")
        self.assertTrue(resolve_asset_path("icons", "badquester.png").is_file())


class TestUISharedLayoutScreensAndShims(unittest.TestCase):
    """Verify responsive breakpoint parity with Tk screens, screen registry, and module aliases."""

    def test_layout_breakpoints_match_tk_screens(self) -> None:
        for width in range(300, 1600, 10):
            self.assertEqual(
                achievements_columns(width),
                AchievementsScreen._compute_cols(width),
                f"achievements mismatch at width={width}",
            )
            self.assertEqual(
                dashboard_layout_mode(width),
                DashboardScreen._compute_layout_mode(width),
                f"dashboard mismatch at width={width}",
            )
            self.assertEqual(
                statistics_layout_mode(width),
                StatisticsScreen._compute_layout_mode(width),
                f"statistics mismatch at width={width}",
            )
            self.assertEqual(quests_grid_columns(width, "list"), 1)
            self.assertEqual(quests_grid_columns(width, "grid"), 3 if width >= 1320 else 2 if width >= 860 else 1)
            self.assertEqual(quests_compact_controls(width), width < 980)
            self.assertEqual(quests_compact_filters(width), width < 1020)
            self.assertEqual(is_compact_detail_layout(width), width < 780)
            self.assertEqual(show_header_online_badge(width), width >= 680)

    def test_screen_registry_completeness(self) -> None:
        self.assertEqual(
            SCREEN_NAMES,
            (
                "dashboard",
                "quests",
                "quest_form",
                "quest_details",
                "statistics",
                "achievements",
                "settings",
            ),
        )
        self.assertEqual(
            tuple(spec.key for spec in SIDEBAR_NAV_SPECS),
            ("dashboard", "quests", "statistics", "achievements", "settings"),
        )
        self.assertEqual(SCREEN_TO_NAV_KEY["quest_form"], "quests")
        self.assertEqual(SCREEN_TO_NAV_KEY["quest_details"], "quests")

    def test_backward_compatible_shims_preserve_identity(self) -> None:
        self.assertIs(tk_sound, shared_sound)
        self.assertIs(tk_theme.ThemePalette, ThemePalette)
        self.assertEqual(tk_theme.CREAM_BG, CREAM_BG)
        self.assertIs(tk_theme.resolve_asset_path, resolve_asset_path)

    def test_ui_shared_imports_without_tkinter_or_pyside6(self) -> None:
        probe = (
            "import sys; "
            "import src.ui_shared; "
            "import src.ui_shared.actions; "
            "import src.ui_shared.charts; "
            "import src.ui_shared.layout; "
            "import src.ui_shared.screen_cache; "
            "import src.ui_shared.screens; "
            "import src.ui_shared.sound; "
            "forbidden = ('tkinter', 'PySide6', 'shiboken6', 'src.ui', 'src.ui_qt'); "
            "loaded = [m for m in sys.modules if any(m == f or m.startswith(f + '.') for f in forbidden)]; "
            "assert not loaded, f'Forbidden modules loaded: {loaded}'"
        )
        proc = subprocess.run(
            [sys.executable, "-c", probe],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)


class TestUISharedActionsAndCharts(unittest.TestCase):
    """Verify QuestActions outcomes and chart builders against real services."""

    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.storage = JsonManager(Path(self._tmp_dir.name) / "data.json")
        self.quest_service = QuestService(self.storage)
        self.xp_service = XPService(self.storage)
        self.achievement_service = AchievementService(self.storage)
        self.statistics_service = StatisticsService(self.storage)
        self.actions = QuestActions(
            quest_service=self.quest_service,
            xp_service=self.xp_service,
            achievement_service=self.achievement_service,
            statistics_service=self.statistics_service,
        )

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_complete_normal_daily_subtask_and_error_outcomes(self) -> None:
        # 1st completion (50 XP): normal quest_complete sound & success toast
        q1 = self.quest_service.create_quest("First Mission", "Programming", "Hard")
        out1 = self.actions.complete_normal(q1.id)
        self.assertTrue(out1.ok)
        self.assertEqual(out1.sound, "quest_complete")
        self.assertEqual(out1.toast_kind, "success")
        self.assertIn("First Mission", out1.toast or "")

        # 2nd hard completion (100 XP total -> Level 2): level_up wins over quest_complete
        q2 = self.quest_service.create_quest("Second Mission", "Programming", "Hard")
        out2 = self.actions.complete_normal(q2.id)
        self.assertTrue(out2.ok)
        self.assertEqual(out2.sound, "level_up")
        self.assertEqual(out2.toast_kind, "level_up")
        self.assertIn("Reached LEVEL 2!", out2.toast or "")

        # Missing quest produces clean error outcome with sound=None (handled by show_toast)
        err = self.actions.complete_normal("q_missing")
        self.assertFalse(err.ok)
        self.assertEqual(err.toast_kind, "error")
        self.assertIsNone(err.sound)

        # Subtask check -> uncheck -> auto-complete (3rd total completion)
        q_sub = self.quest_service.create_quest(
            "Subtask Quest",
            "Programming",
            "Easy",
            subtask_titles=["Step 1", "Step 2"],
        )
        s1 = self.actions.toggle_subtask(q_sub.id, q_sub.subtasks[0].id)
        self.assertTrue(s1.ok)
        self.assertEqual(s1.sound, "subtask_complete")
        self.assertIn("Step 1", s1.toast or "")
        self.assertIn("checked off", s1.toast or "")

        s1_undo = self.actions.toggle_subtask(q_sub.id, q_sub.subtasks[0].id)
        self.assertTrue(s1_undo.ok)
        self.assertEqual(s1_undo.sound, "click")
        self.assertIn("marked pending", s1_undo.toast or "")

        self.actions.toggle_subtask(q_sub.id, q_sub.subtasks[0].id)
        s2 = self.actions.toggle_subtask(q_sub.id, q_sub.subtasks[1].id)
        self.assertTrue(s2.ok)
        self.assertIn("All subtasks complete", s2.toast or "")

        # Daily completion (4th total completion)
        dq = self.quest_service.create_daily_quest("Daily Stretch", "Health", "Medium")
        d_out = self.actions.complete_daily(dq.id)
        self.assertTrue(d_out.ok)
        self.assertIn("Daily quest 'Daily Stretch' completed for today!", d_out.toast or "")

        # 5th total completion unlocks FIELD OPERATIVE -> achievement_unlock wins priority
        q5 = self.quest_service.create_quest("Fifth Mission", "Education", "Easy")
        out5 = self.actions.complete_normal(q5.id)
        self.assertTrue(out5.ok)
        self.assertEqual(out5.sound, "achievement_unlock")
        self.assertEqual(out5.toast_kind, "level_up")
        self.assertIn("BADGE UNLOCKED", out5.toast or "")
        self.assertIn("FIELD OPERATIVE", out5.toast or "")

    def test_startup_briefing_and_chart_builders(self) -> None:
        self.assertIsNone(self.actions.startup_briefing())

        yesterday = (date.today() - timedelta(days=1)).isoformat()
        self.quest_service.create_quest(
            "Overdue Mission",
            "Programming",
            "Medium",
            deadline=yesterday,
        )
        briefing = self.actions.startup_briefing()
        self.assertIsNotNone(briefing)
        assert briefing is not None
        self.assertEqual(briefing.toast_kind, "error")
        self.assertIn("OVERDUE!", briefing.toast or "")

        summary = self.statistics_service.get_statistics_summary()
        weekly_bars = build_weekly_activity_bars(summary)
        xp_bars = build_xp_history_bars(summary)
        self.assertEqual(len(weekly_bars), 7)
        self.assertEqual(len(xp_bars), 6)

        today_bars = [
            bar for point, bar in zip(summary.weekly_activity, weekly_bars) if point.is_today
        ]
        self.assertEqual(len(today_bars), 1)
        self.assertEqual(today_bars[0].fill_color, INK)
        self.assertTrue(today_bars[0].emphasize_label)

        current_week_bars = [
            bar for point, bar in zip(summary.xp_history_6_weeks, xp_bars) if point.is_current_week
        ]
        self.assertEqual(len(current_week_bars), 1)
        self.assertEqual(current_week_bars[0].fill_color, INK)
        self.assertTrue(current_week_bars[0].emphasize_label)


if __name__ == "__main__":
    unittest.main()
