"""Screen 08 — connected calendar, agenda and rolling timeline."""
from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from PySide6.QtCore import QDate, Qt, QTimer
from PySide6.QtWidgets import QBoxLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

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
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import CARD_BG, GUTTER_MD, INK, PRIMARY_YELLOW

if TYPE_CHECKING:
    from src.ui_qt.app import QtBadQuesterApp


def _schedule_notice(quest: Quest, previous: TimelineEntry | None = None) -> tuple[str, str]:
    start = date.fromisoformat(quest.start_date) if quest.start_date else None
    due = date.fromisoformat(quest.deadline) if quest.deadline else None
    heading = "Quest scheduled"
    if start and due:
        days = (due - start).days + 1
        duration = f"{days} day{'s' if days != 1 else ''}"
        if previous:
            old_days = (previous.last - previous.first).days + 1
            heading = "Quest moved"
            if old_days != days:
                heading = "Duration updated"
                duration = f"{old_days} day{'s' if old_days != 1 else ''} → {duration}"
        dates = format_editorial_date(due)
        if start != due:
            left = format_short_month_day(start) if start.year == due.year else format_editorial_date(start)
            dates = f"{left} – {dates}"
        return heading, f"{quest.title}\n{dates} · {duration}"
    if start or due:
        if previous:
            heading = "Start date updated" if start else "Deadline updated"
        label = "Starts" if start else "Due"
        return heading, f"{quest.title} · {label} {format_editorial_date(start or due)}"
    return "Quest created", quest.title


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
        self.grid = self.chart = None
        self.scroll.content_layout.setSpacing(GUTTER_MD)

    def cache_key(self, **context: object) -> tuple[object, ...]:
        return self.view, self.selected, self.category, date.today()

    def on_show(self, **context: object) -> None:
        self.refresh()

    def select(self, view: str, day: date | None = None) -> None:
        target = day or self.selected
        if ((view == "Month" and target.year == 1 and target.month == 1)
                or (view == "Week" and target < date.min + 5 * DAY)):
            self.app.show_toast("This week starts before the first supported date.", kind="error")
            return
        if view in ("Month", "Gantt") and target > date.max - 14 * DAY:
            self.app.show_toast("This range extends beyond the last supported date.", kind="error")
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
            label = day.strftime("%B %Y")
        elif self.view == "Day":
            first = last = day
            groups = self.service.day_groups(self.entries, day, today)
            label = day.strftime("%A, %d %b %Y")
        else:
            first, last = self.service.week(day) if self.view == "Week" else (day, day + 14 * DAY)
            label = f"{first:%d %b} – {last:%d %b %Y}"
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
                layout.addWidget(NeoEyebrow("No quests scheduled for this day"))
            for heading, rows in groups.items():
                if rows:
                    layout.addWidget(NeoEyebrow(f"{heading}   /   {len(rows)}"))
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
                self.app.show_toast("Check the latest dates and drag again.", kind="error",
                                    title="Schedule changed elsewhere")
                return
            saved = quests.reschedule_quest(
                entry.source_id,
                start_date=start.isoformat() if start else None,
                deadline=due.isoformat() if due else None,
            )
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error", title="Couldn’t update the schedule")
            return
        self.app.refresh_current_screen()
        play_ui_sound("click")
        heading, detail = _schedule_notice(saved, entry)
        self.app.show_toast(detail, title=heading)

    def _toolbar(self, label: str) -> None:
        layout = self.scroll.content_layout
        header = NeoPageHeader(
            "Mission Schedule", "Timeline &", "Calendar",
            subtitle="Track quest deadlines, active schedules and overdue alerts.",
            cta_text="+ Schedule Quest", cta_command=self.schedule,
        )
        header.cta_button.setMinimumHeight(46)
        self.header = header
        layout.addWidget(header)
        controls = NeoCard(padding=(14, 12))
        panel = QVBoxLayout(controls)
        panel.setContentsMargins(0, 0, 0, 0)
        panel.setSpacing(12)
        self.toolbar = QHBoxLayout()
        tabs = NeoTabs([(v, v.upper()) for v in self.VIEWS], self.select,
                       initial_key=self.view, padx=15, pady=8)
        self.toolbar.addWidget(tabs)
        self.toolbar.addStretch()
        nav = QHBoxLayout()
        nav.setSpacing(8)
        pager = NeoCard(padding=0, border_width=0, shadow_offset=2, bg=INK)
        pager_row = QHBoxLayout(pager)
        pager_row.setContentsMargins(0, 0, 0, 0)
        pager_row.setSpacing(0)
        pager_row.addWidget(NeoButton("<", command=lambda: self.step(-1), variant="yellow_hover",
                                      shadow_offset=0, pady=8))
        date_label = QLabel(label.upper())
        date_label.setFont(QtFonts.mono_md())
        date_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        date_label.setStyleSheet(
            f"background: {CARD_BG}; padding: 0 12px; "
            f"border-top: 2px solid {INK}; border-bottom: 2px solid {INK}"
        )
        pager_row.addWidget(date_label)
        pager_row.addWidget(NeoButton(">", command=lambda: self.step(1), variant="yellow_hover",
                                      shadow_offset=0, pady=8))
        nav.addWidget(pager)
        nav.addWidget(NeoButton("Today", command=lambda: self.select(self.view, date.today()),
                                variant="yellow_hover", pady=8))
        self.toolbar.addLayout(nav)
        panel.addLayout(self.toolbar)
        categories = NeoFlowLayout(h_spacing=4, v_spacing=6)
        self.filters = []
        for category in (None, *QUEST_CATEGORIES):
            button = _CategoryButton(
                category or "All", command=lambda c=category: self.filter_category(c),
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
            legend.addWidget(NeoBadge(status, variant=variant))
        legend.addStretch()
        count = QLabel(f"{self.count} SCHEDULED QUEST{'S' if self.count != 1 else ''}")
        count.setFont(QtFonts.mono_sm())
        legend.addWidget(count)
        layout.addLayout(legend)

    def _on_viewport_resize(self, width: int) -> None:
        if hasattr(self, "toolbar"):
            compact = width < 680
            self.scroll.content_layout.setSpacing(10 if compact else GUTTER_MD)
            subtitle = self.header.subtitle_label
            subtitle.setText("Plan quests and track deadlines." if compact else
                             "Track quest deadlines, active schedules and overdue alerts.")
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
        meta = QLabel(f"{entry.category}   /   {entry.difficulty}   /   +{entry.xp} XP   /   {entry.progress}% complete\n"
                      f"Start  {entry.start or '—'}     Deadline  {entry.deadline or '—'}")
        meta.setFont(QtFonts.body_md())
        body.addWidget(meta)
        actions = QHBoxLayout()
        actions.addWidget(NeoButton("Open", command=lambda: self.act("Open", entry), variant="secondary"))
        if not entry.completed:
            actions.addWidget(NeoButton(
                "Complete", command=lambda: self.act("Complete", entry), variant="success",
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
            f'Delete "{entry.title}"?', "Permanently delete this quest? No XP will be awarded.",
            confirm_text="DELETE QUEST", eyebrow="DESTRUCTIVE ACTION",
        ):
            try:
                self.app.quest_service.delete_quest(entry.source_id)
                play_ui_sound("delete")
                self.app.refresh_current_screen()
                self.app.show_toast(entry.title, title="Quest deleted")
            except QuestServiceError as exc:
                self.app.show_toast(str(exc), kind="error")
