"""Screen 08 — connected calendar, agenda and rolling timeline."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from PySide6.QtCore import QDate, Qt, QTimer
from PySide6.QtWidgets import QBoxLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from src.ui_qt.theme.style import ThemeStyle
from src.models import QUEST_CATEGORIES, Quest
from src.services import QuestServiceError
from src.services.timeline_service import DAY, TimelineEntry, TimelineService
from src.ui_qt.components import NeoBadge, NeoButton, NeoCard, NeoEyebrow, NeoFlowLayout, NeoPageHeader, NeoTabs
from src.ui_qt.components.calendar_grid import CalendarGrid, Dates
from src.ui_qt.components.gantt_chart import GanttChart
from src.ui_qt.components.timeline_dialogs import QuestPreview, QuickSchedule, ScheduleDialog
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import format_editorial_date, format_short_month_day
from src.ui_shared import i18n
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import CARD_BG, GUTTER_MD, INK, PRIMARY_YELLOW

if TYPE_CHECKING:
    from src.ui_qt.app import QtBadQuesterApp


def _schedule_notice(quest: Quest, previous: TimelineEntry | None = None) -> tuple[str, str]:
    start = date.fromisoformat(quest.start_date) if quest.start_date else None
    due = date.fromisoformat(quest.deadline) if quest.deadline else None
    heading = i18n.timeline.text("scheduled")
    if start and due:
        days = (due - start).days + 1
        duration = i18n.timeline.duration(days)
        if previous:
            old_days = (previous.last - previous.first).days + 1
            heading = i18n.timeline.text("moved")
            if old_days != days:
                heading = i18n.timeline.text("duration_updated")
                arrow = "←" if i18n.language == "ar" else "→"
                duration = f"{i18n.timeline.duration(old_days)} {arrow} {duration}"
        dates = format_editorial_date(due)
        if start != due:
            left = format_short_month_day(start) if start.year == due.year else format_editorial_date(start)
            dates = f"{left} – {dates}"
        return heading, f"{quest.title}\n{dates} · {duration}"
    if start or due:
        if previous:
            heading = i18n.timeline.text("start_updated" if start else "due_updated")
        label = i18n.timeline.text("starts" if start else "due")
        return heading, f"{quest.title} · {label} {format_editorial_date(start or due)}"
    return i18n.timeline.text("created"), quest.title


class _CategoryButton(NeoButton):
    def set_compact(self, compact: bool) -> None:
        self._padx = 2 if compact else 10
        font = QtFonts.mono_sm()
        if compact:
            font.setPixelSize(11)
        self.setFont(font)
        self.updateGeometry()

    VARIANTS = {**NeoButton.VARIANTS, "selected": (INK, PRIMARY_YELLOW, INK, PRIMARY_YELLOW)}


class TimelineScreen(BaseScreen):
    SCREEN_KEY = "timeline"
    VIEWS = ("Month", "Week", "Day", "Gantt")

    def __init__(self, app: QtBadQuesterApp, parent: QWidget) -> None:
        super().__init__(app, parent, padding=20)
        self.service = TimelineService(app.quest_service)
        self.selected = date.today()
        self.view = "Month"
        self.category = None
        self.dialog = None
        self.revision: tuple[int, int, int] | None = None
        self.grid = self.chart = None
        self.scroll.content_layout.setSpacing(GUTTER_MD)

    def cache_key(self, **context: object) -> tuple[object, ...]:
        return self.view, self.selected, self.category, date.today()

    def on_show(self, **context: object) -> None:
        self.refresh()

    def promote_theme_revision(
        self, previous: tuple[object, ...] | None, current: tuple[int, int, int],
    ) -> None:
        """Keep drag validation aligned only with the exact snapshot we rendered."""
        if previous is not None and self.revision == previous:
            self.revision = current

    def select(self, view: str, day: date | None = None) -> None:
        target = day or self.selected
        if ((view == "Month" and target.year == 1 and target.month == 1)
                or (view == "Week" and target < date.min + 5 * DAY)):
            self.app.show_toast(i18n.timeline.text("before_range"), kind="error")
            return
        if view in ("Month", "Gantt") and target > date.max - 14 * DAY:
            self.app.show_toast(i18n.timeline.text("after_range"), kind="error")
            return
        self.view = view
        self.selected = target
        self.refresh()
        self.scroll.scroll_to_top()
        self.app.mark_screen_clean(self.SCREEN_KEY)

    def filter_category(self, category: str | None) -> None:
        self.category = category
        self.select(self.view)

    def step(self, direction: int) -> None:
        current = QDate(self.selected)
        if self.view == "Month":
            target = current.addMonths(direction)
        else:
            target = current.addDays(direction * {"Week": 7, "Day": 1, "Gantt": 15}[self.view])
        if 1 <= target.year() <= 9999:
            self.select(self.view, target.toPython())

    def retranslate(self) -> None:
        dialog = self.dialog
        if isinstance(dialog, QuickSchedule):
            values = dialog.title.text(), dialog.start.text(), dialog.deadline.text()
            category, difficulty = dialog.category.currentData(), dialog.difficulty.currentData()
            dialog.reject()
            self.refresh()
            self.schedule()
            draft = self.dialog
            draft.title.setText(values[0])
            draft.start.setText(values[1])
            draft.deadline.setText(values[2])
            draft.category.setCurrentIndex(draft.category.findData(category))
            draft.difficulty.setCurrentIndex(draft.difficulty.findData(difficulty))
        elif isinstance(dialog, QuestPreview):
            entry = dialog.entry
            dialog.reject()
            self.refresh()
            if entry in self.entries:
                self.preview(entry)
        else:
            self.refresh()

    def refresh(self) -> None:
        today = date.today()
        self.revision = self.app.quest_service.get_state_token()
        self.entries = self.service.entries(today, self.category)
        if isinstance(self.dialog, QuestPreview) and self.dialog.entry not in self.entries:
            self.dialog.reject()
        self.scroll.clear_content()
        self.grid = self.chart = None
        day = self.selected
        groups = {}
        if self.view == "Month":
            first, last = self.service.month(day)
            label = i18n.timeline.month_text(day)
        elif self.view == "Day":
            first = last = day
            groups = self.service.day_groups(self.entries, day, today)
            label = i18n.timeline.date_text(day, weekday=True)
        else:
            first, last = self.service.week(day) if self.view == "Week" else (day, day + 14 * DAY)
            label = i18n.timeline.date_range(first, last)
        self.visible_range = first, last
        self.count = (sum(map(len, groups.values())) if groups else
                      len({s.entry.source_id for s in self.service.spans(self.entries, first, last)}))
        self._toolbar(label)
        layout = self.scroll.content_layout
        if self.view in ("Month", "Week"):
            self.grid = CalendarGrid(self.entries, first, last, day, today)
            self.grid.day_opened.connect(lambda d: self.select("Day", d))
            self.grid.schedule.connect(self.schedule)
            self.grid.reschedule.connect(self.reschedule)
            self.grid.preview.connect(self.preview)
            layout.addWidget(self.grid)
        if self.view in ("Month", "Gantt"):
            self.chart = GanttChart(self.entries, day, today)
            self.chart.reschedule.connect(self.reschedule)
            self.chart.preview.connect(self.preview)
            layout.addWidget(self.chart)
        if groups:
            if not self.count:
                layout.addWidget(NeoEyebrow(i18n.timeline.text("empty_day")))
            for heading, rows in groups.items():
                if rows:
                    group_label = i18n.timeline.text(heading) if heading in i18n.timeline.COPY else i18n.core.label(heading)
                    layout.addWidget(NeoEyebrow(f"{group_label}   /   {i18n.core.number(len(rows))}"))
                    for entry in rows:
                        self._day_row(entry)

    def reschedule(self, entry: TimelineEntry, dates: Dates) -> None:
        quests = self.app.quest_service
        start, due = dates
        try:
            current = quests.get_quest(entry.source_id)
            if (current.is_archived or quests.get_state_token() != self.revision
                    or self.service.project(current, date.today()) != entry):
                self.app.refresh_current_screen()
                self.app.show_toast(i18n.timeline.text("stale"), kind="error", title=i18n.timeline.text("stale_title"))
                return
            saved = quests.reschedule_quest(
                entry.source_id,
                start_date=start.isoformat() if start else None,
                deadline=due.isoformat() if due else None,
            )
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error", title=i18n.timeline.text("update_failed"))
            return
        self.app.refresh_current_screen()
        play_ui_sound("click")
        heading, detail = _schedule_notice(saved, entry)
        self.app.show_toast(detail, title=heading)

    def _toolbar(self, label: str) -> None:
        layout = self.scroll.content_layout
        header = NeoPageHeader(
            i18n.timeline.text("mission"), i18n.timeline.text("timeline"), i18n.timeline.text("calendar"),
            subtitle=i18n.timeline.text("subtitle"),
            cta_text=i18n.timeline.text("schedule"), cta_command=self.schedule,
        )
        header.cta_button.setMinimumHeight(46)
        self.header = header
        layout.addWidget(header)
        controls = NeoCard(padding=(14, 12))
        panel = QVBoxLayout(controls)
        panel.setContentsMargins(0, 0, 0, 0)
        panel.setSpacing(12)
        self.toolbar = QHBoxLayout()
        tabs = NeoTabs([(v, i18n.timeline.text(v)) for v in self.VIEWS], self.select,
                       initial_key=self.view, padx=9, pady=8)
        self.toolbar.addWidget(tabs)
        self.toolbar.addStretch()
        nav = QHBoxLayout()
        nav.setSpacing(8)
        pager = NeoCard(padding=0, border_width=0, shadow_offset=2, bg=INK)
        pager_row = QHBoxLayout(pager)
        pager_row.setContentsMargins(0, 0, 0, 0)
        pager_row.setSpacing(0)
        previous = NeoButton(">" if self.isRightToLeft() else "<", command=lambda: self.step(-1), variant="yellow_hover", shadow_offset=0, pady=8)
        previous.setAccessibleName(i18n.timeline.text("previous"))
        pager_row.addWidget(previous)
        date_label = QLabel(label.upper())
        date_label.setFont(QtFonts.mono_md())
        date_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ThemeStyle(date_label, lambda c:
            f"background: {c.card}; color: {c.ink}; padding: 0 12px; "
            f"border-top: 2px solid {c.border}; border-bottom: 2px solid {c.border}"
        )
        pager_row.addWidget(date_label)
        following = NeoButton("<" if self.isRightToLeft() else ">", command=lambda: self.step(1), variant="yellow_hover", shadow_offset=0, pady=8)
        following.setAccessibleName(i18n.timeline.text("next"))
        pager_row.addWidget(following)
        nav.addWidget(pager)
        nav.addWidget(NeoButton(i18n.timeline.text("today"), command=lambda: self.select(self.view, date.today()),
                                variant="yellow_hover", pady=8))
        self.toolbar.addLayout(nav)
        panel.addLayout(self.toolbar)
        categories = NeoFlowLayout(h_spacing=4, v_spacing=6)
        self.filters = []
        for category in (None, *QUEST_CATEGORIES):
            button = _CategoryButton(
                i18n.core.label(category) if category else i18n.timeline.text("all"), command=lambda c=category: self.filter_category(c),
                variant="selected" if category == self.category else "yellow_hover",
                font=QtFonts.mono_sm(), padx=10, pady=5,
            )
            self.filters.append(button)
            categories.addWidget(button)
        panel.addLayout(categories)
        self._on_viewport_resize(self.scroll.viewport_width())
        layout.addWidget(controls)
        legend = QHBoxLayout()
        for status, variant in (("Overdue", "error_solid"), ("Active", "blue"), ("Completed", "success")):
            legend.addWidget(NeoBadge(i18n.core.label(status), variant=variant))
        legend.addStretch()
        count = QLabel(i18n.timeline.scheduled_count(self.count))
        count.setFont(QtFonts.mono_sm())
        legend.addWidget(count)
        layout.addLayout(legend)

    def _on_viewport_resize(self, width: int) -> None:
        if hasattr(self, "toolbar"):
            compact = width < 680
            self.scroll.content_layout.setSpacing(10 if compact else GUTTER_MD)
            subtitle = self.header.subtitle_label
            subtitle.setText(i18n.timeline.text("subtitle_short" if compact else "subtitle"))
            subtitle.setFont(QtFonts.body_md() if compact else QtFonts.body_lg())
            for button in self.filters:
                button.set_compact(compact)
            self.toolbar.setDirection(QBoxLayout.Direction.TopToBottom if width < 850
                                      else QBoxLayout.Direction.LeftToRight)

    def _day_row(self, entry: TimelineEntry) -> None:
        card = NeoCard(padding=12)
        body = QVBoxLayout(card)
        body.setContentsMargins(0, 0, 0, 0)
        title = QLabel(entry.title)
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setFont(QtFonts.headline_sm())
        title.setWordWrap(True)
        title.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        body.addWidget(title)
        meta = QLabel(f"{i18n.core.label(entry.category)} / {i18n.core.label(entry.difficulty)} / "
                      f"{i18n.timeline.xp(entry.xp)} / {i18n.timeline.progress(entry.progress)}\n"
                      f"{i18n.timeline.dates(entry.start, entry.deadline)}")
        meta.setWordWrap(True)
        meta.setFont(QtFonts.body_md())
        body.addWidget(meta)
        actions = QHBoxLayout()
        actions.addWidget(NeoButton(i18n.timeline.text("Open"), command=lambda: self.act("Open", entry), variant="secondary"))
        if not entry.completed:
            actions.addWidget(NeoButton(
                i18n.timeline.text("Complete"), command=lambda: self.act("Complete", entry), variant="success",
                click_sound=None,
            ))
        actions.addStretch()
        body.addLayout(actions)
        self.scroll.content_layout.addWidget(card)
        if getattr(self, "_reveal", None) == entry.source_id:
            self._reveal = None
            QTimer.singleShot(0, card, lambda: self.scroll.ensureWidgetVisible(card))

    def _open(self, dialog: ScheduleDialog) -> None:
        self.dialog = dialog
        dialog.finished.connect(self._closed)
        dialog.open()

    def _closed(self) -> None:
        self.dialog = None

    def schedule(self, day: date | None = None) -> None:
        dialog = QuickSchedule(self, self.app.quest_service, day or self.selected, self.category)
        dialog.created.connect(self._created)
        self._open(dialog)

    def _created(self, quest: Quest) -> None:
        play_ui_sound("create_task")
        heading, detail = _schedule_notice(quest)
        self.app.show_toast(detail, title=heading)
        if self.category and self.category != quest.category:
            self.category = None
        self._reveal = quest.id
        self.selected = date.fromisoformat(quest.deadline)
        self.view = "Day"
        self.app.refresh_current_screen()

    def preview(self, entry: TimelineEntry) -> None:
        dialog = QuestPreview(self, entry)
        dialog.chosen.connect(self.act)
        self._open(dialog)

    def act(self, action: str, entry: TimelineEntry) -> None:
        if action == "Open":
            self.app.navigate("quest_details", quest_type=entry.quest_type,
                              quest_id=entry.source_id, return_to="timeline")
        elif entry.completed:
            return
        elif action == "Edit":
            self.app.navigate("quest_form", mode="edit", quest_type="Normal",
                              quest_id=entry.source_id, return_to="timeline")
        elif action == "Complete":
            if self.app.complete_normal_quest_action(entry.source_id):
                self.refresh()
                self.app.mark_screen_clean("timeline")
        elif action == "Delete" and self.app.confirm_action(
            lambda: i18n.timeline.delete_title(entry.title), lambda: i18n.timeline.text("delete_body"),
            confirm_text=lambda: i18n.timeline.text("delete_confirm"), eyebrow=lambda: i18n.timeline.text("destructive"),
        ):
            try:
                self.app.quest_service.delete_quest(entry.source_id)
                play_ui_sound("delete")
                self.app.refresh_current_screen()
                self.app.show_toast(entry.title, title=i18n.timeline.text("deleted"))
            except QuestServiceError as exc:
                self.app.show_toast(i18n.core.error_text(exc), kind="error")
