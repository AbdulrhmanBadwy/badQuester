"""Regression tests exercising all 7 Qt screens via REAL widget clicks (never private handlers)."""

from __future__ import annotations

from datetime import date, timedelta
import unittest

from tests.qt.harness import HAS_PYSIDE6, QtAppTestCase
from src.ui_shared.i18n import quests_ar as qa
from src.ui_shared.i18n.overview_ar import template as overview_template

if HAS_PYSIDE6:
    from PySide6.QtCore import QCoreApplication, QEvent, QPoint, Qt
    from PySide6.QtGui import QMouseEvent
    from PySide6.QtWidgets import QWidget

    from src.ui_qt.components import NeoButton
    from src.ui_qt.screens import (
        DashboardScreen,
        QuestDetailsScreen,
        QuestFormScreen,
        QuestsScreen,
    )


def _find_buttons(root: QWidget, text: str) -> list[NeoButton]:
    # processEvents alone leaves retired controls in the parent tree until the next loop.
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    buttons = root.findChildren(NeoButton)
    if text == "X":
        return [b for b in buttons if b.objectName().startswith("remove_subtask_")]
    selector = {"SAVE QUEST ->": "save_quest", "SAVE CHANGES ->": "save_quest",
                "+ ADD SUBTASK": "add_subtask"}.get(text)
    if selector is None:
        selector = "quest_action_" + text.lower().replace(" ->", "").replace(" ", "_")
    stable = [b for b in buttons if b.objectName() == selector]
    if stable:
        return stable
    target = qa.text(text).upper()
    return [b for b in buttons if b.text() == target]


def _mouse_click(widget: QWidget) -> None:
    center = QPoint(max(1, widget.width() // 2), max(1, widget.height() // 2))
    press = QMouseEvent(
        QMouseEvent.Type.MouseButtonPress,
        center,
        center,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    release = QMouseEvent(
        QMouseEvent.Type.MouseButtonRelease,
        center,
        center,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.mousePressEvent(press)
    widget.mouseReleaseEvent(release)


class TestQtWidgetInteractions(QtAppTestCase):
    """Clicks actual NeoButton / NeoCheckBox / dismiss widgets across all interactive flows."""

    def test_neo_button_never_overwrites_default_arg_lambda_with_clicked_bool(self) -> None:
        captured: list[object] = []
        btn = NeoButton(
            "PING",
            self.app,
            command=lambda payload="expected_id": captured.append(payload),
        )
        btn.resize(80, 34)
        btn.click()
        _mouse_click(btn)
        btn.invoke()
        self.assertEqual(captured, ["expected_id", "expected_id", "expected_id"])

    def test_daily_quest_complete_via_button_click_on_dashboard_quests_and_details(self) -> None:
        dq_dash = self.quest_service.create_daily_quest("Dash Habit", "Health", "Medium")
        dq_all = self.quest_service.create_daily_quest("All-Tab Habit", "Reading", "Easy")
        dq_daily = self.quest_service.create_daily_quest("Daily-Tab Habit", "Education", "Hard")
        dq_det = self.quest_service.create_daily_quest("Details Habit", "Personal", "Easy")

        # 1. Dashboard: click actual "COMPLETE +25" NeoButton
        self.app.navigate("dashboard")
        self.app.refresh_current_screen()
        self.qapp.processEvents()
        dash: DashboardScreen = self.app.screens["dashboard"]  # type: ignore[assignment]
        dash_btns = _find_buttons(dash, overview_template('daily_complete', 25))
        self.assertEqual(len(dash_btns), 1)
        dash_btns[0].click()
        self.qapp.processEvents()

        self.assertTrue(self.quest_service.is_daily_quest_completed_on(dq_dash.id))
        self.assertNotEqual(self.app.toast.kind, "error")
        self.assertIn("Dash Habit", self.app.toast.text)
        # Button is replaced by DONE badge after refresh
        self.assertEqual(_find_buttons(dash, overview_template('daily_complete', 25)), [])

        # 2. My Quests (ALL tab): click "COMPLETE" button on dq_all's QuestCard
        self.app.navigate("quests", tab="all")
        self.qapp.processEvents()
        qs: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]
        all_card = next(c for c in qs.rendered_cards if c.title_label.text() == "All-Tab Habit")
        complete_btn = _find_buttons(all_card, "COMPLETE")[0]
        complete_btn.click()
        self.qapp.processEvents()

        self.assertTrue(self.quest_service.is_daily_quest_completed_on(dq_all.id))
        self.assertNotEqual(self.app.toast.kind, "error")
        refreshed_all_card = next(
            c for c in qs.rendered_cards if c.title_label.text() == "All-Tab Habit"
        )
        done_btns = _find_buttons(refreshed_all_card, "DONE")
        self.assertEqual(len(done_btns), 1)
        self.assertFalse(done_btns[0].isEnabled())

        # 3. My Quests (DAILY tab): click "COMPLETE" button on dq_daily's QuestCard
        qs.tabs.select("daily")
        self.qapp.processEvents()
        daily_card = next(c for c in qs.rendered_cards if c.title_label.text() == "Daily-Tab Habit")
        _find_buttons(daily_card, "COMPLETE")[0].click()
        self.qapp.processEvents()

        self.assertTrue(self.quest_service.is_daily_quest_completed_on(dq_daily.id))
        self.assertNotEqual(self.app.toast.kind, "error")
        refreshed_daily_card = next(
            c for c in qs.rendered_cards if c.title_label.text() == "Daily-Tab Habit"
        )
        self.assertFalse(_find_buttons(refreshed_daily_card, "DONE")[0].isEnabled())

        # 4. Quest Details (Daily): click "COMPLETE TODAY ->" button
        self.app.navigate(
            "quest_details",
            quest_type="Daily",
            quest_id=dq_det.id,
            return_to="quests",
        )
        self.qapp.processEvents()
        details: QuestDetailsScreen = self.app.screens["quest_details"]  # type: ignore[assignment]
        _find_buttons(details, "COMPLETE TODAY ->")[0].click()
        self.qapp.processEvents()

        self.assertTrue(self.quest_service.is_daily_quest_completed_on(dq_det.id))
        self.assertNotEqual(self.app.toast.kind, "error")
        completed_today_btns = _find_buttons(details, "COMPLETED TODAY")
        self.assertEqual(len(completed_today_btns), 1)
        self.assertFalse(completed_today_btns[0].isEnabled())

    def test_quest_form_timeline_quick_buttons_subtask_remove_and_save_via_clicks(self) -> None:
        today = date.today()
        self.app.navigate("quest_form", mode="create", quest_type="Normal", return_to="quests")
        self.qapp.processEvents()
        form: QuestFormScreen = self.app.screens["quest_form"]  # type: ignore[assignment]
        assert form.title_edit is not None
        assert form.start_date_edit is not None
        assert form.deadline_edit is not None

        # Timeline buttons: 2 "TODAY" buttons (start_date, deadline), 2 "CLEAR" buttons, "+3D", "+7D"
        today_btns = _find_buttons(form, "TODAY")
        clear_btns = _find_buttons(form, "CLEAR")
        plus3_btns = _find_buttons(form, "+3D")
        plus7_btns = _find_buttons(form, "+7D")
        self.assertEqual(len(today_btns), 2)
        self.assertEqual(len(clear_btns), 2)
        self.assertEqual(len(plus3_btns), 1)
        self.assertEqual(len(plus7_btns), 1)

        # Start Date TODAY & CLEAR
        today_btns[0].click()
        self.assertEqual(form.start_date_edit.text(), today.isoformat())
        clear_btns[0].click()
        self.assertEqual(form.start_date_edit.text(), "")
        today_btns[0].click()
        self.assertEqual(form.start_date_edit.text(), today.isoformat())

        # Deadline TODAY, +3D, +7D, CLEAR, then +3D for save
        today_btns[1].click()
        self.assertEqual(form.deadline_edit.text(), today.isoformat())
        plus3_btns[0].click()
        self.assertEqual(form.deadline_edit.text(), (today + timedelta(days=3)).isoformat())
        plus7_btns[0].click()
        self.assertEqual(form.deadline_edit.text(), (today + timedelta(days=7)).isoformat())
        clear_btns[1].click()
        self.assertEqual(form.deadline_edit.text(), "")
        plus3_btns[0].click()
        self.assertEqual(form.deadline_edit.text(), (today + timedelta(days=3)).isoformat())

        # Add 3 subtasks and click the MIDDLE "X" button (must remove row 1, NOT row 0!)
        form.add_subtask_row("Keep First")
        form.add_subtask_row("Remove Middle")
        form.add_subtask_row("Keep Third")
        self.qapp.processEvents()
        remove_btns = _find_buttons(form, "X")
        self.assertEqual(len(remove_btns), 3)
        remove_btns[1].click()
        self.qapp.processEvents()
        self.assertEqual(
            [ed.toPlainText() for ed in form.subtask_inputs],
            ["Keep First", "Keep Third"],
        )

        # Fill title & click actual "SAVE QUEST ->" button
        form.title_edit.setText("Timeline Mission")
        _find_buttons(form, "SAVE QUEST ->")[0].click()
        self.qapp.processEvents()

        quests = self.quest_service.get_active_quests()
        self.assertEqual(len(quests), 1)
        saved = quests[0]
        self.assertEqual(saved.title, "Timeline Mission")
        self.assertEqual(saved.start_date, today.isoformat())
        self.assertEqual(saved.deadline, (today + timedelta(days=3)).isoformat())
        self.assertEqual([st.title for st in saved.subtasks], ["Keep First", "Keep Third"])

    def test_normal_card_actions_subtask_checkbox_and_toast_dismiss_via_clicks(self) -> None:
        q1 = self.quest_service.create_quest(
            "Click Flow Quest",
            "Programming",
            "Medium",
            subtask_titles=["Step One", "Step Two"],
        )
        q2 = self.quest_service.create_quest("Archive & Delete Me", "Other", "Easy")
        dq = self.quest_service.create_daily_quest("Toggle Active Habit", "Health", "Easy")

        # 1. Dashboard: click "INSPECT ->" on q1 -> navigates to quest_details for q1
        self.app.navigate("dashboard")
        self.app.refresh_current_screen()
        self.qapp.processEvents()
        dash: DashboardScreen = self.app.screens["dashboard"]  # type: ignore[assignment]
        q1_card = next(c for c in dash.active_quest_cards if c.title_label.text() == "Click Flow Quest")
        _find_buttons(q1_card, "INSPECT ->")[0].click()
        self.qapp.processEvents()
        self.assertEqual(self.app.current_screen_name, "quest_details")

        # 2. Quest Details: click actual NeoCheckBox for both subtasks -> auto-completes into History
        details: QuestDetailsScreen = self.app.screens["quest_details"]  # type: ignore[assignment]
        self.assertEqual(details.quest_id, q1.id)
        details.subtask_rows[0].checkbox.click()
        self.qapp.processEvents()
        self.assertEqual(details.rendered_view, "normal")
        self.assertGreater(self.xp_service.get_total_xp(), 0)

        details.subtask_rows[1].checkbox.click()
        self.qapp.processEvents()
        self.assertEqual(details.rendered_view, "history")
        self.assertEqual(self.xp_service.get_total_xp(), 25)

        # 3. My Quests: click ARCHIVE -> ARCHIVED tab -> click RESTORE -> click EDIT -> back -> click DEL
        self.app.navigate("quests", tab="normal")
        self.qapp.processEvents()
        qs: QuestsScreen = self.app.screens["quests"]  # type: ignore[assignment]
        q2_card = next(c for c in qs.rendered_cards if c.title_label.text() == "Archive & Delete Me")
        _find_buttons(q2_card, "ARCHIVE")[0].click()
        self.qapp.processEvents()
        self.assertTrue(self.quest_service.get_quest(q2.id).is_archived)

        qs.tabs.select("archived")
        self.qapp.processEvents()
        arch_card = next(c for c in qs.rendered_cards if c.title_label.text() == "Archive & Delete Me")
        _find_buttons(arch_card, "RESTORE")[0].click()
        self.qapp.processEvents()
        self.assertFalse(self.quest_service.get_quest(q2.id).is_archived)

        qs.tabs.select("normal")
        self.qapp.processEvents()
        q2_card = next(c for c in qs.rendered_cards if c.title_label.text() == "Archive & Delete Me")
        _find_buttons(q2_card, "EDIT")[0].click()
        self.qapp.processEvents()
        self.assertEqual(self.app.current_screen_name, "quest_form")
        form: QuestFormScreen = self.app.screens["quest_form"]  # type: ignore[assignment]
        self.assertEqual(form.mode, "edit")
        self.assertEqual(form.quest_id, q2.id)

        self.app.navigate("quests", tab="normal")
        self.qapp.processEvents()
        self.app.confirm_handler = lambda _t, _m: True
        q2_card = next(c for c in qs.rendered_cards if c.title_label.text() == "Archive & Delete Me")
        _find_buttons(q2_card, "DEL")[0].click()
        self.qapp.processEvents()
        self.assertEqual(self.quest_service.get_active_quests(), [])

        # 4. Daily OFF -> ARCHIVED -> REACTIVATE via button clicks
        qs.tabs.select("daily")
        self.qapp.processEvents()
        dq_card = next(c for c in qs.rendered_cards if c.title_label.text() == "Toggle Active Habit")
        _find_buttons(dq_card, "OFF")[0].click()
        self.qapp.processEvents()
        self.assertFalse(self.quest_service.get_daily_quest(dq.id).is_active)
        self.assertEqual(qs.tabs._buttons["daily"].text(), qa.template("daily_count", 0))
        for tab in ("daily", "all", "normal", "history"):
            qs.tabs.select(tab)
            self.assertNotIn(dq.title, [card.title_label.text() for card in qs.rendered_cards])

        qs.tabs.select("archived")
        self.qapp.processEvents()
        dq_arch = next(c for c in qs.rendered_cards if c.title_label.text() == "Toggle Active Habit")
        _find_buttons(dq_arch, "REACTIVATE")[0].click()
        self.qapp.processEvents()
        self.assertTrue(self.quest_service.get_daily_quest(dq.id).is_active)
        self.assertNotIn(dq.title, [card.title_label.text() for card in qs.rendered_cards])
        self.assertEqual(qs.tabs._buttons["archived"].text(), qa.template("archived_count", 0))
        self.assertEqual(qs.tabs._buttons["daily"].text(), qa.template("daily_count", 1))
        for tab in ("all", "daily"):
            qs.tabs.select(tab)
            self.assertIn(dq.title, [card.title_label.text() for card in qs.rendered_cards])

        # 5. History REVIEW -> & HIDE via button clicks
        qs.tabs.select("history")
        self.qapp.processEvents()
        hist_card = next(c for c in qs.rendered_cards if c.title_label.text() == "Click Flow Quest")
        _find_buttons(hist_card, "REVIEW ->")[0].click()
        self.qapp.processEvents()
        self.assertEqual(self.app.current_screen_name, "quest_details")
        self.assertEqual(details.rendered_view, "history")

        self.app.navigate("quests", tab="history")
        self.qapp.processEvents()
        hist_card = next(c for c in qs.rendered_cards if c.title_label.text() == "Click Flow Quest")
        _find_buttons(hist_card, "HIDE")[0].click()
        self.qapp.processEvents()
        self.assertEqual(len(qs.rendered_cards), 0)
        self.assertEqual(self.xp_service.get_total_xp(), 25)

        # 6. Toast [DISMISS] click hides both toast and wrapper container
        self.app.show()
        self.app.show_toast("Dismiss test", kind="success", duration_ms=0)
        self.qapp.processEvents()
        self.assertTrue(self.app._toast_wrap.isVisible())
        _mouse_click(self.app.toast.dismiss_label)
        self.qapp.processEvents()
        self.assertFalse(self.app.toast.isVisible())
        self.assertFalse(self.app._toast_wrap.isVisible())


if __name__ == "__main__":
    unittest.main()
