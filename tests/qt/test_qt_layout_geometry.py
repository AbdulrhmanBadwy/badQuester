"""Permanent geometric, DPI-clipping, vertical-stretch, overflow & 3-layer isolation guards."""

from __future__ import annotations

import ast
from pathlib import Path
import time
import unittest
from unittest.mock import Mock, patch

from src.models import DIFFICULTY_XP, QUEST_CATEGORIES
from src.ui_shared.i18n import quests_ar as qa
from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase, pump_until

if HAS_PYSIDE6:
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QFont, QFontDatabase
    from PySide6.QtWidgets import QLabel, QStyle, QVBoxLayout, QWidget

    from src.ui_qt.components import AutoGrowPlainTextEdit, NeoCard
    from src.ui_qt.screens import DashboardScreen, QuestFormScreen, QuestsScreen

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class TestQtLayoutGeometry(QtAppTestCase):
    """Prevents layout regressions across text clipping, grid stretching, and narrow viewports."""

    def test_notification_wraps_and_replaces_in_both_themes(self) -> None:
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest

        self.app.resize(820, 600)
        self.app.show()
        toast = self.app.toast
        for theme in ("paper", "cream"):
            self.app.apply_theme_preference(theme)
            self.app.show_toast("Saved", duration_ms=50)
            self.qapp.processEvents()
            short = toast.height()
            detail = "<b>Research</b> " + "long quest name " * 8 + "\nDEC 31, 2026 – JAN 02, 2027 · 3 days"
            self.app.show_toast(detail, title="Quest moved", duration_ms=0)
            self.qapp.processEvents()
            self.assertFalse(toast._timer.isActive())
            self.assertGreater(toast.height(), short)
            self.assertTrue(self.app.centralWidget().rect().contains(toast.geometry()))
            self.assertEqual(toast.message_label.textFormat(), Qt.TextFormat.PlainText)
            self.assertEqual(toast.message_label.text(), detail)
            for label in (toast.title_label, toast.message_label):
                self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()))
                self.assertFalse(label.geometry().intersects(toast.dismiss_label.geometry()))
            QTest.keyClick(toast.dismiss_label, Qt.Key.Key_Space)
            self.assertFalse(toast.isVisible())

    def test_toast_stays_bottom_left_without_shifting_router(self) -> None:
        self.app.resize(1280, 800)
        self.app.show()
        self.qapp.processEvents()
        before = self.app.router.geometry()
        self.app.show_toast("Quest done!", duration_ms=0)
        self.qapp.processEvents()
        self.assertEqual(self.app.router.geometry(), before)
        toast = self.app.toast
        central = self.app.centralWidget()
        self.assertIs(toast.parentWidget(), central)
        self.assertEqual(toast.text, "تمّ\nQuest done!")
        for width, height in ((1280, 800), (820, 600)):
            self.app.resize(width, height)
            self.qapp.processEvents()
            self.assertTrue(toast.isVisible())
            self.assertTrue(central.rect().contains(toast.geometry()))
            self.assertEqual(toast.geometry().left() - central.rect().left(), 24)
            self.assertEqual(central.rect().bottom() - toast.geometry().bottom(), 24)

        before = self.app.router.geometry()
        self.app.hide_toast()
        self.qapp.processEvents()
        self.assertEqual(self.app.router.geometry(), before)

    def test_theme_switch_preserves_cached_screens_and_updates_canvas_in_place(self) -> None:
        self.app.resize(1280, 800)
        self.app.show()
        self.qapp.processEvents()

        screen_names = ("dashboard", "quests", "achievements", "settings")
        screens = {}
        for name in screen_names:
            self.app.navigate(name)
            self.qapp.processEvents()
            screens[name] = self.app.screens[name]

        refresh_calls: dict[str, int] = {name: 0 for name in screen_names}
        for name, screen in screens.items():
            original_refresh = screen.refresh

            def tracked_refresh(
                *args: object,
                _name: str = name,
                _refresh=original_refresh,
                **kwargs: object,
            ) -> None:
                refresh_calls[_name] += 1
                _refresh(*args, **kwargs)

            screen.refresh = tracked_refresh  # type: ignore[method-assign]

        settings = screens["settings"]
        original_theme_cards = dict(settings.theme_cards)
        router_geometry = self.app.router.geometry()

        for mode, expected_color in (("paper", "#FFFFFF"), ("cream", "#FAF7F0")):
            self.quest_service.update_preferences(theme_preference=mode)
            started = time.perf_counter()
            self.app.apply_theme_preference(mode)
            self.qapp.processEvents()
            elapsed_ms = (time.perf_counter() - started) * 1000

            self.assertLess(elapsed_ms, 50.0, f"{mode} theme switch took {elapsed_ms:.1f} ms")
            self.assertEqual(self.app.theme_manager.mode, mode)
            self.assertEqual(self.app.router.geometry(), router_geometry)
            for name, screen in screens.items():
                self.assertIs(self.app.screens[name], screen)
                self.assertEqual(refresh_calls[name], 0, f"{name} refreshed during theme switch")

            settings = screens["settings"]
            self.assertIs(settings.theme_cards["cream"], original_theme_cards["cream"])
            self.assertIs(settings.theme_cards["paper"], original_theme_cards["paper"])
            selected = settings.theme_cards[mode]
            self.assertEqual(selected._status_badge.text, qa.text("theme_active"))

            page = self.app.router.currentWidget()
            probe = QStyle.visualPos(page.layoutDirection(), page.rect(), QPoint(2, 2))
            viewport = page.scroll.viewport()
            self.assertTrue(viewport.rect().contains(viewport.mapFrom(page, probe)))
            page_image = page.grab().toImage()
            self.assertEqual(page_image.pixelColor(probe).name().upper(), expected_color)

            for name in screen_names:
                self.app.navigate(name)
                self.qapp.processEvents()
                self.assertIs(self.app.screens[name], screens[name])
                self.assertEqual(refresh_calls[name], 0, f"{name} cache invalidated after {mode}")

    def test_theme_updates_visible_inputs_and_defers_hidden_controls(self) -> None:
        from src.ui_shared.tokens import CREAM_BG, SECONDARY_BG

        self.app.show()
        self.app.navigate("quests")
        self.qapp.processEvents()
        search = self.app.screens["quests"].search_edit
        self.app.navigate("settings")
        self.qapp.processEvents()
        settings = self.app.screens["settings"]
        settings.name_edit.setText("Unsaved")
        with patch.object(
            self.quest_service, "get_state_token", wraps=self.quest_service.get_state_token
        ) as state:
            self.app.apply_theme_preference("paper")
            state.assert_called_once()
        self.qapp.processEvents()
        self.assertIn(CREAM_BG, search.styleSheet())
        self.assertEqual(settings.name_edit.text(), "Unsaved")
        for control in (settings.name_edit, settings.test_sound_combo):
            self.assertIn(SECONDARY_BG, control.styleSheet())
        self.app.navigate("quests")
        self.qapp.processEvents()
        self.assertIs(search, self.app.screens["quests"].search_edit)
        self.assertIn(SECONDARY_BG, search.styleSheet())
        self.app.navigate("quest_form")
        form = self.app.screens["quest_form"]
        self.app.apply_theme_preference("cream")
        self.qapp.processEvents()
        self.assertIn(CREAM_BG, form.description_edit.styleSheet())

    def test_bundled_font_fast_path_does_not_enumerate_system_families(self) -> None:
        from src.ui_qt.theme.fonts import QtFonts

        for present in (True, False):
            with self.subTest(palestine_asset=present):
                class IsolatedFonts(QtFonts):
                    _arabic = None
                    _initialized = False
                    _loaded_font_ids = []
                    _role_cache = {}

                asset = Mock()
                asset.is_file.return_value = present
                with (
                    patch("src.ui_qt.theme.fonts.resolve_asset_path", return_value=asset) as resolver,
                    patch("src.ui_qt.theme.fonts.os.environ", {}),
                    patch.object(QFontDatabase, "addApplicationFont", return_value=42) as register,
                    patch.object(QFontDatabase, "applicationFontFamilies", return_value=["Palestine "]),
                    patch.object(QFontDatabase, "families", return_value=["Arial", "Noto Sans Arabic"]) as families,
                ):
                    IsolatedFonts.set_language("ar")
                    expected = "Palestine " if present else "Noto Sans Arabic"
                    self.assertEqual(IsolatedFonts.headline_family, expected)
                    self.assertEqual(IsolatedFonts.body_family, expected)
                    self.assertEqual(IsolatedFonts.mono_family, expected)
                    resolver.assert_called_once_with("fonts", "Palestine-Regular.otf")
                    if present:
                        families.assert_not_called()
                        register.assert_called_once_with(str(asset))
                        self.assertEqual(IsolatedFonts._loaded_font_ids, [42])
                    else:
                        register.assert_not_called()
                        families.assert_called_once_with()
                        self.assertEqual(IsolatedFonts._loaded_font_ids, [])

    def test_badge_metrics_are_not_recomputed_while_scrolling_or_resizing(self) -> None:
        from src.ui_qt.components.quest_card import _BadgeStrip

        badge_metrics_recomputations = 0
        original_metrics = _BadgeStrip._badge_metrics

        def counted_metrics(badge_strip: _BadgeStrip):
            nonlocal badge_metrics_recomputations
            badge_metrics_recomputations += 1
            return original_metrics(badge_strip)

        with patch.object(_BadgeStrip, "_badge_metrics", counted_metrics):
            for idx in range(32):
                self.quest_service.create_quest(
                    title=f"Badge Cache Quest {idx + 1}",
                    category="Programming",
                    difficulty="Medium",
                )

            self.app.resize(1280, 800)
            self.app.show()
            self.app.navigate("quests", tab="normal")
            quests = self.app.screens["quests"]
            completed = pump_until(lambda: len(quests.rendered_cards) == 32, timeout_s=5.0)
            self.assertTrue(completed, f"Expected 32 cards, got {len(quests.rendered_cards)}")
            self.qapp.processEvents()

            stable_count = badge_metrics_recomputations
            self.assertGreater(stable_count, 0)
            scrollbar = quests.scroll.verticalScrollBar()
            self.assertGreater(scrollbar.maximum(), 0)
            positions = {
                0,
                scrollbar.maximum() // 4,
                scrollbar.maximum() // 2,
                (scrollbar.maximum() * 3) // 4,
                scrollbar.maximum(),
            }
            for position in sorted(positions):
                scrollbar.setValue(position)
                self.qapp.processEvents()
            self.assertEqual(badge_metrics_recomputations, stable_count)

            self.app.resize(1220, 800)
            self.qapp.processEvents()
            self.assertEqual(badge_metrics_recomputations, stable_count)

    def test_badge_metrics_invalidate_when_badges_or_font_change(self) -> None:
        from src.ui_qt.components.quest_card import _BadgeStrip

        strip = _BadgeStrip([("ACTIVE", "neutral")])
        initial_metrics = strip._badge_metrics_cache
        strip.heightForWidth(120)
        self.assertTrue(strip._hfw_cache)

        strip.set_badges([("COMPLETED MISSION", "success")])
        self.assertNotEqual(strip._badge_metrics_cache, initial_metrics)
        self.assertFalse(strip._hfw_cache)

        badge_metrics = strip._badge_metrics_cache
        strip.heightForWidth(120)
        font = QFont(strip.font())
        font.setPixelSize(max(1, font.pixelSize()) + 2)
        strip.setFont(font)
        self.qapp.processEvents()

        self.assertNotEqual(strip._badge_metrics_cache, badge_metrics)
        self.assertFalse(strip._hfw_cache)

    def test_flow_layout_height_for_width_memo_invalidates_on_mutation(self) -> None:
        from src.ui_qt.components.flow_layout import NeoFlowLayout

        host = QWidget()
        layout = NeoFlowLayout(host)
        layout_calls = 0
        original_layout = NeoFlowLayout._do_layout

        def counted_layout(
            flow_layout: NeoFlowLayout,
            rect,
            *,
            test_only: bool,
        ) -> int:
            nonlocal layout_calls
            layout_calls += 1
            return original_layout(flow_layout, rect, test_only=test_only)

        with patch.object(NeoFlowLayout, "_do_layout", counted_layout):
            first_height = layout.heightForWidth(160)
            self.assertEqual(layout.heightForWidth(160), first_height)
            self.assertEqual(layout_calls, 1)

            layout.heightForWidth(161)
            self.assertEqual(layout_calls, 2)

            layout.addWidget(QLabel("Flow cache item", host))
            layout.heightForWidth(160)
            self.assertEqual(layout_calls, 3)

            layout.takeAt(0)
            layout.heightForWidth(160)
            self.assertEqual(layout_calls, 4)

            layout.invalidate()
            layout.heightForWidth(160)
            self.assertEqual(layout_calls, 5)

    def test_autogrow_subtask_never_clips_across_lines_wraps_and_dpi_font_scales(self) -> None:
        self.app.resize(1280, 800)
        self.app.show()
        self.app.navigate("quest_form", mode="create", quest_type="Normal")
        self.qapp.processEvents()

        form: QuestFormScreen = self.app.screens["quest_form"]  # type: ignore[assignment]
        form.add_subtask_row("Study the Research (gypqj)")
        form.add_subtask_row("Line 1 descenders gypqj\nLine 2 Study the code")
        form.add_subtask_row("\n".join(f"Step {idx + 1} verify gypqj" for idx in range(5)))
        form.add_subtask_row(
            "Single-paragraph long subtask text that must wrap cleanly onto multiple visual "
            "lines inside narrow editors without clipping a single bottom pixel (gypqj)."
        )
        self.qapp.processEvents()

        # Verify inside live QuestFormScreen across narrow (820) and standard (1280) widths
        for win_w, win_h in ((1280, 800), (820, 600)):
            self.app.resize(win_w, win_h)
            form._on_viewport_resize(form.scroll.viewport_width())
            self.qapp.processEvents()

            self.assertGreaterEqual(len(form.subtask_inputs), 4)
            for editor in form.subtask_inputs:
                doc = editor.document()
                vp_h = editor.viewport().height()
                last_block = doc.lastBlock()
                rendered_bottom = (
                    editor.blockBoundingGeometry(last_block)
                    .translated(editor.contentOffset())
                    .bottom()
                )
                self.assertGreaterEqual(
                    vp_h + 0.5,
                    rendered_bottom,
                    f"Clipped subtask text at {win_w}x{win_h}: vp_h={vp_h}, bottom={rendered_bottom}",
                )
                cm = editor.contentsMargins()
                min_expected_h = (
                    editor.fontMetrics().lineSpacing()
                    + cm.top()
                    + cm.bottom()
                    + int(round(doc.documentMargin() * 2.0))
                )
                self.assertGreaterEqual(editor.height(), min_expected_h)

        # Verify simulated 100% (14px), 125% (18px), and 150% (21px) DPI font pixel sizes
        # across 1..10 lines in a standalone host
        host = QWidget()
        host_layout = QVBoxLayout(host)
        host.resize(360, 600)
        editors: list[AutoGrowPlainTextEdit] = []
        for n_lines in (1, 2, 5, 10):
            txt = "\n".join(f"DPI check line {i + 1} gypqj" for i in range(n_lines))
            ed = AutoGrowPlainTextEdit(txt, host)
            host_layout.addWidget(ed)
            editors.append(ed)
        host.show()
        self.qapp.processEvents()

        try:
            for px_size in (14, 18, 21):
                for n_lines, ed in zip((1, 2, 5, 10), editors):
                    scaled_font = QFont(ed.font())
                    scaled_font.setPixelSize(px_size)
                    ed.setFont(scaled_font)
                    self.qapp.processEvents()

                    doc = ed.document()
                    vp_h = ed.viewport().height()
                    rendered_bottom = (
                        ed.blockBoundingGeometry(doc.lastBlock())
                        .translated(ed.contentOffset())
                        .bottom()
                    )
                    self.assertGreaterEqual(
                        vp_h + 0.5,
                        rendered_bottom,
                        f"DPI scale {px_size}px ({n_lines} lines) clipped: vp_h={vp_h}, bottom={rendered_bottom}",
                    )
        finally:
            host.close()
            host.deleteLater()
            self.qapp.processEvents()

    def test_wrapped_subtask_reflows_in_both_directions(self) -> None:
        editor = AutoGrowPlainTextEdit("Study the code gypqj " * 8)
        self.addCleanup(editor.close)
        editor.show()
        for px in (14, 18, 21):
            font = editor.font()
            font.setPixelSize(px)
            editor.setFont(font)
            heights = []
            for width in (320, 640, 320):
                editor.setFixedWidth(width)
                self.qapp.processEvents()
                block = editor.document().firstBlock()
                self.assertGreater(block.layout().lineCount(), 1)
                bottom = editor.blockBoundingGeometry(block).translated(editor.contentOffset()).bottom()
                self.assertGreaterEqual(editor.viewport().height() + 0.5, bottom)
                heights.append(editor.height())
            self.assertGreater(heights[0], heights[1])
            self.assertEqual(heights[0], heights[2])

    def test_grid_cards_stay_compact_with_single_item_and_match_row_siblings(self) -> None:
        q1 = self.quest_service.create_quest("Solo Active Mission", "Programming", "Medium")
        self.app.show()

        for win_w, win_h in ((1280, 800), (1920, 1080)):
            self.app.resize(win_w, win_h)
            self.qapp.processEvents()

            # 1. My Quests (GRID mode) with a single card must stay compact (< 55% of viewport)
            self.app.navigate("quests", tab="normal")
            quests_scr: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]
            quests_scr._on_viewport_resize(quests_scr.scroll.viewport_width())
            self.qapp.processEvents()

            self.assertEqual(len(quests_scr.rendered_cards), 1)
            solo_card = quests_scr.rendered_cards[0]
            vp_h = quests_scr.scroll.viewport().height()
            self.assertLess(
                solo_card.height(),
                int(vp_h * 0.55),
                f"Single QuestCard stretched vertically at {win_w}x{win_h}: "
                f"card_h={solo_card.height()} vs vp_h={vp_h}",
            )

            # 2. Dashboard KPI cards and single active quest card must NOT over-stretch at 1080p
            self.app.navigate("dashboard")
            dash_scr: DashboardScreen = self.app.screens["dashboard"]  # type: ignore[assignment]
            dash_scr._on_viewport_resize(dash_scr.scroll.viewport_width())
            self.qapp.processEvents()

            dash_vp_h = dash_scr.scroll.viewport().height()
            for q_card in dash_scr.active_quest_cards:
                self.assertLess(q_card.height(), int(dash_vp_h * 0.55))
            for neo_card in dash_scr.scroll.content.findChildren(NeoCard):
                if neo_card.isVisible():
                    self.assertLessEqual(
                        neo_card.height(),
                        neo_card.sizeHint().height() + 24,
                        f"Dashboard card over-stretched at {win_w}x{win_h}: "
                        f"h={neo_card.height()} vs hint={neo_card.sizeHint().height()}",
                    )

        # 3. Adding a taller 2nd sibling in the same 2-column row aligns both cards equally
        self.quest_service.create_quest(
            "Taller Sibling Mission",
            "Education",
            "Hard",
            description=(
                "Multi-line tactical description ensuring this sibling has a taller natural "
                "height than Solo Active Mission within row 0 of the 2-column grid."
            ),
            subtask_titles=["Subtask Alpha", "Subtask Beta"],
        )
        self.app.resize(1280, 800)
        self.app.navigate("quests", tab="normal")
        quests_scr = self.app.screens["quests"]  # type: ignore[assignment]
        quests_scr._on_viewport_resize(quests_scr.scroll.viewport_width())
        self.qapp.processEvents()

        self.assertEqual(len(quests_scr.rendered_cards), 2)
        c0, c1 = quests_scr.rendered_cards[0], quests_scr.rendered_cards[1]
        self.assertEqual(c0.height(), c1.height())
        self.assertLess(c0.height(), int(quests_scr.scroll.viewport().height() * 0.55))
        self.assertIsNotNone(q1.id)

    def test_statistics_and_achievement_rows_do_not_grow_with_spare_height(self) -> None:
        self.quest_service.create_quest("Solo mission", "Education", "Easy")
        self.app.show()
        for name in ("statistics", "achievements"):
            # Both heights fit all rows so a disappearing scrollbar cannot change wrapping.
            self.app.resize(1920, 1600)
            self.app.navigate(name)
            screen = self.app.screens[name]
            self.assertTrue(pump_until(lambda: not screen.scroll._resize_timer.isActive()))
            cards = screen.track_cards if name == "achievements" else [screen.timeline_card]
            before = [card.size() for card in cards]
            self.assertTrue(before)
            self.app.resize(1920, 2100)
            self.assertTrue(pump_until(lambda: not screen.scroll._resize_timer.isActive()))
            self.assertEqual([card.size() for card in cards], before, name)

    def test_hidden_details_uses_new_width_before_debounced_resize(self) -> None:
        quest = self.quest_service.create_quest(
            "Refactor Core Pipeline Module", "Programming", "Medium",
            subtask_titles=["Verify metrics"],
        )
        self.app.show()
        for width, compact in ((1280, False), (820, True), (1280, False)):
            self.app.navigate("dashboard")
            self.app.resize(width, 800)
            self.qapp.processEvents()
            self.app.navigate("quest_details", quest_type="Normal", quest_id=quest.id)
            details = self.app.screens["quest_details"]
            self.assertEqual(details._compact_meta, compact)
            self.assertLessEqual(
                details.scroll.content.minimumSizeHint().width(), details.scroll.viewport().width()
            )

    def test_timeline_views_fit_long_overlapping_quests(self) -> None:
        from datetime import date
        from PySide6.QtWidgets import QBoxLayout
        from PySide6.QtTest import QTest

        for i in range(6):
            self.quest_service.create_quest(
                f"Task {i} " + "LongTitle" * 24, "Education", "Medium",
                start_date="2026-12-01", deadline=f"2026-12-{i + 4:02}",
            )
        self.app.show()
        self.app.navigate("timeline")
        screen = self.app.screens["timeline"]
        for width, height in ((820, 600), (1024, 720), (1280, 800), (1920, 1080)):
            self.app.resize(width, height)
            for view in screen.VIEWS:
                with self.subTest(width=width, view=view):
                    screen.select(view, date(2026, 12, 1))
                    QTest.qWait(80)
                    scroll = screen.scroll
                    self.assertEqual(self.app.width(), width)
                    self.assertLessEqual(scroll.content.minimumSizeHint().width(), scroll.viewport().width())
                    self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                    self.assertEqual(screen.toolbar.direction() == QBoxLayout.Direction.TopToBottom,
                                     width <= 1024)
                    if screen.grid:
                        self.assertEqual(len(screen.grid.cells), 35 if view == "Month" else 7)
                        if view == "Month":
                            self.assertEqual(screen.grid.overflow[screen.selected], 3)
                    if screen.chart:
                        chart = screen.chart
                        self.assertEqual(chart.x_for(0), chart.width() - chart.label_width - 4)
                        self.assertEqual(chart.x_for(15), 2)
                        for index in range(15):
                            self.assertGreater(chart.x_for(index), chart.x_for(index + 1))
                        self.assertEqual(len(screen.chart.bars), 6)
                    for surface in (screen.grid, screen.chart):
                        if surface:
                            self.assertLessEqual(surface.width(), min(1360, scroll.viewport().width()))
                            for box, span in surface.bars:
                                self.assertTrue(surface.rect().contains(box))
                                self.assertEqual(surface.hit(box.center())[1], span)

    def test_zero_horizontal_overflow_across_all_8_screens_at_4_resolutions(self) -> None:
        # Seed >100 items so status tabs render 3-digit counts: ALL (120), ACTIVE (107), etc.
        cats = list(QUEST_CATEGORIES)
        diffs = list(DIFFICULTY_XP.keys())
        sample_qid: str | None = None
        for idx in range(107):
            q = self.quest_service.create_quest(
                f"Overflow Guard Quest #{idx + 1:03d}",
                cats[idx % len(cats)],
                diffs[idx % len(diffs)],
            )
            if sample_qid is None:
                sample_qid = q.id
        for idx in range(5):
            self.quest_service.create_daily_quest(f"Daily Guard #{idx + 1}", "Health", "Easy")
        for idx in range(8):
            qd = self.quest_service.create_quest(f"Done Guard #{idx + 1}", "Reading", "Medium")
            self.quest_service.complete_quest(qd.id)

        self.app.show()
        nav_targets: list[tuple[str, dict[str, object]]] = [
            ("dashboard", {}),
            ("timeline", {}),
            ("quests", {"tab": "all"}),
            ("quest_details", {"quest_id": sample_qid, "quest_type": "Normal"}),
            ("quest_form", {"mode": "edit", "quest_id": sample_qid, "quest_type": "Normal"}),
            ("statistics", {}),
            ("achievements", {}),
            ("settings", {}),
        ]

        for win_w, win_h in ((820, 600), (1024, 720), (1280, 800), (1920, 1080)):
            self.app.resize(win_w, win_h)
            self.qapp.processEvents()

            for screen_name, ctx in nav_targets:
                self.app.navigate(screen_name, **ctx)
                scr = self.app.screens[screen_name]
                scr._on_viewport_resize(scr.scroll.viewport_width())
                self.qapp.processEvents()
                if screen_name == "quests":
                    pump_until(lambda s=scr: len(s.rendered_cards) >= 10, timeout_s=0.5)

                vp_w = scr.scroll.viewport().width()
                content_w = scr.scroll.content.width()
                min_hint_w = scr.scroll.content.minimumSizeHint().width()
                if win_w == 1920:
                    if screen_name == "quests":
                        self.assertEqual(scr._grid_columns, 3)
                        cards = scr.rendered_cards
                        self.assertEqual(cards[0].y(), cards[2].y())
                        self.assertGreater(cards[3].y(), cards[0].y())
                    else:
                        margins = scr.scroll.content_layout.contentsMargins()
                        self.assertEqual(margins.left(), margins.right())
                        limit = {"quest_details": 1040, "quest_form": 960, "settings": 960}
                        self.assertAlmostEqual(
                            content_w - 2 * margins.left(), limit.get(screen_name, 1360), delta=1
                        )

                self.assertLessEqual(
                    content_w,
                    vp_w,
                    f"Horizontal content overflow on {screen_name!r} at {win_w}x{win_h}: "
                    f"content_w={content_w} > vp_w={vp_w}",
                )
                self.assertLessEqual(
                    min_hint_w,
                    vp_w,
                    f"Minimum-width overflow on {screen_name!r} at {win_w}x{win_h}: "
                    f"min_hint_w={min_hint_w} > vp_w={vp_w}",
                )


class TestThreeLayerArchitectureIsolation(unittest.TestCase):
    """Enforces strict 3-layer import boundaries across UI, services, models, and storage."""

    @staticmethod
    def _imported_modules(py_file: Path) -> set[str]:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        mods: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    mods.add(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                mods.add(node.module)
        return mods

    def test_ui_never_imports_storage_and_backend_never_imports_ui_or_qt(self) -> None:
        for ui_dir_name in ("ui_qt", "ui_shared"):
            ui_dir = PROJECT_ROOT / "src" / ui_dir_name
            for py_file in ui_dir.rglob("*.py"):
                for mod in self._imported_modules(py_file):
                    self.assertFalse(
                        mod == "src.storage" or mod.startswith("src.storage."),
                        f"UI layer violation in {py_file}: forbidden import {mod!r}",
                    )

        forbidden_backend_prefixes = (
            "PySide6",
            "tkinter",
            "src.ui",
            "src.ui_qt",
            "src.ui_shared",
        )
        for backend_dir_name in ("models", "services", "storage"):
            b_dir = PROJECT_ROOT / "src" / backend_dir_name
            for py_file in b_dir.rglob("*.py"):
                for mod in self._imported_modules(py_file):
                    for prefix in forbidden_backend_prefixes:
                        self.assertFalse(
                            mod == prefix or mod.startswith(prefix + "."),
                            f"Backend isolation violation in {py_file}: forbidden import {mod!r}",
                        )


if __name__ == "__main__":
    unittest.main()
