"""Interactive startup, day rollover and responsive Settings checks."""

from datetime import date, datetime, timedelta
from unittest.mock import patch

from src.storage import JsonManager, StorageError
from src.ui_shared.formatting import format_editorial_date
from src.ui_shared.tokens import CREAM_BG, PAPER_BG
from tests.qt.harness import QtAppTestCase, pump_until


class TestQtMonthlyArchive(QtAppTestCase):
    def test_startup_refresh_and_toast_precede_briefing(self) -> None:
        prior = date.today().replace(day=1) - timedelta(days=1)
        old = datetime.combine(prior, datetime.min.time())
        q = self.quest_service.create_quest("Previous", "Reading", "Easy", now=old,
                                            deadline=prior.isoformat())
        done = self.quest_service.create_quest("Finished", "Reading", "Easy", now=old)
        self.quest_service.complete_quest(done.id, now=old)
        self.app.show()
        for name in ("statistics", "quests", "timeline", "dashboard"):
            self.app.navigate(name)
        self.assertTrue(self.app.screens["timeline"].entries)
        self.app.start_interactive_session()
        self.assertEqual(
            self.app.toast.text,
            f"تنظيم الشهر · {format_editorial_date(date.today())}\n"
            "أُرشفت مهمتان · المكتملة ١، غير المكتملة ١. المهام اليومية لم تتغيّر.",
        )
        self.assertGreater(self.app._briefing_timer.remainingTime(), 4000)
        self.assertTrue(self.quest_service.get_quest(q.id).is_archived)
        self.app.navigate("timeline")
        self.assertFalse(self.app.screens["timeline"].entries)
        self.app.navigate("statistics")
        summary = self.app.screens["statistics"]._last_summary
        self.assertEqual(summary.active_normal_quests_count, 0)
        self.assertEqual(summary.total_completions, 1)
        self.app.navigate("quests", tab="archived")
        self.assertEqual(len(self.app.screens["quests"].rendered_cards), 2)

    def test_empty_startup_then_rollover_and_manual_restore(self) -> None:
        self.app.show()
        self.app.start_interactive_session()
        self.assertTrue(self.app.toast.isHidden())
        q = self.quest_service.create_quest("Current", "Reading", "Easy")
        next_month = (date.today().replace(day=28) + timedelta(days=4)).replace(day=1)
        with patch("src.ui_qt.app.datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime.combine(next_month, datetime.min.time())
            self.app._check_day()
            self.assertTrue(self.quest_service.get_quest(q.id).is_archived)
            self.assertEqual(
                self.app.toast.text,
                f"تنظيم الشهر · {format_editorial_date(next_month)}\n"
                "أُرشفت مهمة واحدة · المكتملة ٠، غير المكتملة ١. المهام اليومية لم تتغيّر.",
            )
            self.quest_service.unarchive_quest(q.id)
            clock.now.return_value += timedelta(days=1)
            self.app._check_day()
            self.assertFalse(self.quest_service.get_quest(q.id).is_archived)

    def test_failed_rollover_refreshes_and_retries_on_same_day_activation(self) -> None:
        from PySide6.QtCore import QEvent

        self.app.show()
        self.app.start_interactive_session()
        quest = self.quest_service.create_quest("Current", "Reading", "Easy")
        self.app.refresh_current_screen()
        next_month = (date.today().replace(day=28) + timedelta(days=4)).replace(day=1)
        with patch("src.ui_qt.app.datetime", wraps=datetime) as clock:
            clock.now.return_value = datetime.combine(next_month, datetime.min.time())
            router = self.app.router
            with (
                patch.object(self.storage, "_atomic_write", side_effect=StorageError("disk full")),
                patch.object(router, "invalidate_all", wraps=router.invalidate_all) as invalidate,
                patch.object(self.app, "refresh_current_screen", wraps=self.app.refresh_current_screen) as refresh,
            ):
                self.app._check_day()
                invalidate.assert_called_once()
                refresh.assert_called_once()
            self.assertEqual(self.app._local_day, next_month)
            self.assertEqual(
                self.app.toast.text,
                "تعذّر تحديث مهام الشهر\nتعذّر حفظ البيانات لأن القرص ممتلئ. حرّر مساحة ثم أعد المحاولة.",
            )
            self.assertFalse(self.quest_service.get_quest(quest.id).is_archived)

            service = self.quest_service
            with patch.object(service, "run_monthly_archive", wraps=service.run_monthly_archive) as run:
                self.qapp.sendEvent(self.app, QEvent(QEvent.Type.WindowActivate))
                self.assertTrue(service.get_quest(quest.id).is_archived)
                self.qapp.sendEvent(self.app, QEvent(QEvent.Type.WindowActivate))
                run.assert_called_once_with(next_month)

    def test_toggle_persists_disabled_and_rolls_back_on_error(self) -> None:
        self.app.show()
        self.app.navigate("settings")
        toggle = self.app.screens["settings"].monthly_archive_toggle
        self.assertTrue(toggle.value)
        toggle.click()
        self.assertFalse(JsonManager(self.data_path).load().settings["auto_archive_monthly_quests"])
        self.app.hide_toast()
        self.app.start_interactive_session()
        self.assertTrue(self.app.toast.isHidden())
        self.assertIsNone(self.quest_service.get_monthly_archive_settings().last_month)
        with patch.object(self.storage, "_atomic_write", side_effect=StorageError("disk full")):
            toggle.click()
        self.assertFalse(toggle.value)
        self.assertEqual(
            self.app.toast.text,
            "تعذّرت العملية\nتعذّر حفظ البيانات لأن القرص ممتلئ. حرّر مساحة ثم أعد المحاولة.",
        )
        toggle.click()
        self.assertTrue(self.quest_service.get_monthly_archive_settings().enabled)

    def test_settings_layout_and_live_themes(self) -> None:
        self.quest_service.run_monthly_archive()
        self.app.show()
        self.app.navigate("settings")
        screen = self.app.screens["settings"]
        for theme, color in (("paper", PAPER_BG), ("cream", CREAM_BG)):
            self.app.apply_theme_preference(theme)
            for width, height in ((820, 600), (866, 640), (1024, 720), (1045, 720),
                                  (1046, 720), (1047, 720), (1280, 800), (1366, 768),
                                  (1600, 900), (1920, 1080)):
                with self.subTest(theme=theme, width=width):
                    self.app.resize(width, height)
                    def settled() -> bool:
                        scroll = screen.scroll
                        return (not scroll._resize_timer.isActive()
                                and scroll._last_emitted_width == scroll.viewport_width()
                                and screen.monthly_archive_toggle.isVisible())

                    self.assertTrue(pump_until(settled))
                    self.qapp.processEvents()
                    view = screen.scroll.viewport()
                    content = screen.scroll.content
                    self.assertLessEqual(content.minimumSizeHint().width(), view.width())
                    self.assertLessEqual(content.width(), view.width())
                    self.assertEqual(screen.scroll.horizontalScrollBar().maximum(), 0)
                    def toggle_in_view() -> bool:
                        if not settled():
                            return False
                        current = screen.monthly_archive_toggle
                        screen.scroll.ensureWidgetVisible(current)
                        return view.rect().contains(current.mapTo(view, current.rect().center()))

                    self.assertTrue(pump_until(toggle_in_view))
                    toggle = screen.monthly_archive_toggle
                    self.assertTrue(toggle.isVisible())
                    self.assertTrue(view.rect().contains(toggle.mapTo(view, toggle.rect().center())))
                    self.assertTrue(toggle.parentWidget().contentsRect().contains(toggle.geometry()))
                    self.assertEqual(view.grab().toImage().pixelColor(2, 2).name().upper(), color)
