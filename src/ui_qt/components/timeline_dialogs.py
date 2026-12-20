"""In-window schedule overlays for the Timeline workspace."""
from __future__ import annotations

from datetime import date, timedelta
from html import escape

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QTextEdit, QVBoxLayout, QWidget,
)

from src.ui_qt.theme.style import ThemeStyle
from src.models import DIFFICULTY_XP, QUEST_CATEGORIES
from src.services import QuestService, QuestServiceError
from src.services.timeline_service import TimelineEntry
from src.ui_qt.components import (
    NeoBadge, NeoButton, NeoComboBox, NeoEyebrow, NeoLineEdit, NeoProgressBar,
)
from src.ui_qt.components.card_dialog import CardDialog as ScheduleDialog
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import difficulty_badge_variant
from src.ui_shared import i18n
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    ERROR_RED, GUTTER_MD, GUTTER_SM, INK, ON_SECONDARY_BLUE, SECONDARY_BLUE,
)


class QuickSchedule(ScheduleDialog):
    created = Signal(object)

    def __init__(self, parent: QWidget, quests: QuestService, day: date, category: str | None) -> None:
        super().__init__(parent, i18n.timeline.text("new"))
        self.close_button.setAccessibleName(i18n.timeline.text("close"))
        self.quests = quests
        heading = NeoEyebrow(i18n.timeline.text("new"))
        heading.setFont(QtFonts.content("headline_md"))
        self.header.insertWidget(0, heading)
        self.title = NeoLineEdit(placeholder=i18n.timeline.text("title_hint"))
        self.initial_focus = self.title
        self.category = NeoComboBox([])
        for key in QUEST_CATEGORIES:
            self.category.addItem(i18n.core.label(key), key)
        if category:
            self.category.setCurrentIndex(self.category.findData(category))
        self.difficulty = NeoComboBox([])
        for key in DIFFICULTY_XP:
            self.difficulty.addItem(i18n.core.label(key), key)
        self.start = NeoLineEdit(day.isoformat(), placeholder="YYYY-MM-DD")
        self.deadline = NeoLineEdit(day.isoformat(), placeholder="YYYY-MM-DD")
        for field in (self.start, self.deadline):
            field.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            field.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.reward = NeoBadge("", padx=12, pady=5)
        self.reward.setFont(QtFonts.mono_md())
        self.difficulty.currentIndexChanged.connect(self.update_reward)
        self.update_reward()

        grid = QGridLayout()
        grid.setHorizontalSpacing(GUTTER_MD)
        grid.setVerticalSpacing(GUTTER_MD)
        self.body.addLayout(grid)
        for name, field, row, col, span in (
            (i18n.timeline.text("title"), self.title, 0, 0, 2),
            (i18n.timeline.text("category"), self.category, 1, 0, 1),
            (i18n.timeline.text("difficulty"), self.difficulty, 1, 1, 1),
            (i18n.timeline.text("start"), self.start, 2, 0, 1),
            (i18n.timeline.text("deadline"), self.deadline, 2, 1, 1),
        ):
            group = QVBoxLayout()
            group.setSpacing(GUTTER_SM)
            field_label = QLabel(name)
            field_label.setFont(QtFonts.content("label_md"))
            field_label.setBuddy(field)
            group.addWidget(field_label)
            group.addWidget(field)
            if field in (self.start, self.deadline):
                presets = QHBoxLayout()
                presets.setSpacing(4)
                options = ("TODAY", "CLEAR") if field is self.start else ("TODAY", "+3D", "+7D", "CLEAR")
                for option in options:
                    button = NeoButton(
                        i18n.timeline.text(option), variant="yellow_hover", padx=5, pady=4, font=QtFonts.content("mono_sm"),
                        command=lambda f=field, key=option: self._preset(f, key),
                    )
                    button.setAccessibleName(f"{name} {i18n.timeline.text(option)}")
                    presets.addWidget(button)
                presets.addStretch()
                group.addLayout(presets)
            grid.addLayout(group, row, col, 1, span)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        reward_row = QHBoxLayout()
        reward_row.addWidget(NeoEyebrow(i18n.timeline.text("reward")))
        reward_row.addStretch()
        reward_row.addWidget(self.reward)
        self.body.addLayout(reward_row)
        self.error = QLabel()
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setWordWrap(True)
        ThemeStyle(self.error, lambda c: f"color: {c.red}")
        self.error.hide()
        self.body.addWidget(self.error)
        self.actions.addWidget(NeoButton(i18n.timeline.text("cancel"), variant="secondary", command=self.reject))
        self.actions.addStretch()
        self.submit = NeoButton(i18n.timeline.text("schedule"), command=self.save, click_sound=None)
        self.actions.addWidget(self.submit)
        self.body.addLayout(self.actions)

    def _preset(self, field: NeoLineEdit, option: str) -> None:
        self.error.hide()
        if option == "CLEAR":
            field.clear()
        elif option == "TODAY":
            field.setText(date.today().isoformat())
        else:
            raw = i18n.core.ascii_digits(self.start.text().strip())
            try:
                start = date.fromisoformat(raw)
                if start.isoformat() != raw:
                    start = date.today()
            except ValueError:
                start = date.today()
            try:
                field.setText((start + timedelta(days=3 if option == "+3D" else 7)).isoformat())
            except OverflowError:
                self._show_error(i18n.timeline.text("date_overflow"))

    def update_reward(self, _index: int = 0) -> None:
        self.reward.set_badge(i18n.timeline.xp(DIFFICULTY_XP[self.difficulty.currentData()]))

    def _show_error(self, message: str) -> None:
        play_ui_sound("error")
        self.error.setText(message)
        self.error.show()

    def save(self) -> None:
        if not self.submit.isEnabled():
            return
        if not self.title.text().strip():
            self._show_error(i18n.timeline.text("title_required"))
            self.title.setFocus()
            return
        deadline = i18n.core.ascii_digits(self.deadline.text().strip())
        if not deadline:
            self._show_error(i18n.timeline.text("deadline_required"))
            self.deadline.setFocus()
            return
        self.submit.setEnabled(False)
        try:
            quest = self.quests.create_quest(
                self.title.text(), self.category.currentData(), self.difficulty.currentData(),
                start_date=i18n.core.ascii_digits(self.start.text().strip()) or None, deadline=deadline,
            )
        except QuestServiceError as exc:
            self._show_error(i18n.core.error_text(exc))
            self.submit.setEnabled(True)
            return
        self.close()
        self.created.emit(quest)


class QuestPreview(ScheduleDialog):
    chosen = Signal(str, object)

    def __init__(self, parent: QWidget, entry: TimelineEntry) -> None:
        super().__init__(parent, i18n.timeline.text("preview"))
        self.close_button.setAccessibleName(i18n.timeline.text("close"))
        self.entry = entry
        status = {"Active": "blue", "Overdue": "error_solid", "Completed": "success"}
        self.header.insertWidget(0, NeoBadge(i18n.core.label(entry.status), variant=status[entry.status]))
        self.header.insertWidget(1, NeoBadge(i18n.core.label(entry.category), variant="neutral"))
        self.header.insertWidget(2, NeoBadge(i18n.core.label(entry.difficulty), variant=difficulty_badge_variant(entry.difficulty)))
        summary = QTextEdit()
        summary.setReadOnly(True)
        summary.setFrameShape(QFrame.Shape.NoFrame)
        ThemeStyle(summary, lambda c:
            f"background: transparent; color: {c.ink};"
            f"selection-background-color: {c.blue if c.ink == INK else c.yellow}; "
            f"selection-color: {c.on_blue if c.ink == INK else c.on_bright};"
        )
        summary.document().setDocumentMargin(0)
        summary.setFont(QtFonts.body_md())
        heading = QtFonts.content("headline_md")
        heading_families = escape("'" + "', '".join(heading.families()) + "'")
        description = escape(entry.description or i18n.timeline.text("empty_description")).replace("\n", "<br>")
        from src.ui_shared.formatting import paragraph_direction
        direction = paragraph_direction(entry.title, self.isRightToLeft())
        body_direction = paragraph_direction(entry.description or "", self.isRightToLeft())
        summary.setHtml(
            f'<div dir="{direction}" style="font-family: {heading_families}; font-size: {heading.pixelSize()}px; '
            f'font-weight: {int(heading.weight())}; letter-spacing: {heading.letterSpacing()}px">{escape(entry.title)}</div>'
            f'<p dir="{body_direction}" style="letter-spacing: 0px">{description}</p>'
        )
        summary.setFixedHeight(84)
        self.body.addWidget(summary)
        info = QHBoxLayout()
        dates = QLabel(i18n.timeline.dates(entry.start, entry.deadline, entry.completed))
        dates.setWordWrap(True)
        dates.setFont(QtFonts.content("mono_sm"))
        info.addWidget(dates)
        info.addStretch()
        info.addWidget(NeoBadge(i18n.timeline.xp(entry.xp), padx=12, pady=5))
        self.body.addLayout(info)
        progress = QHBoxLayout()
        progress.addWidget(NeoEyebrow(i18n.timeline.progress(entry.progress)))
        progress.addWidget(NeoProgressBar(percentage=entry.progress), 1)
        self.body.addLayout(progress)
        if not entry.completed:
            row = QHBoxLayout()
            for name, variant in (("Edit", "secondary"), ("Complete", "success"), ("Delete", "destructive")):
                row.addWidget(NeoButton(
                    i18n.timeline.text(name), command=lambda n=name: self.choose(n), variant=variant,
                    click_sound="click" if name == "Edit" else None,
                ))
            self.body.addLayout(row)
        self.actions.addWidget(NeoButton(i18n.timeline.text("close"), command=self.reject, variant="secondary"))
        self.actions.addStretch()
        self.actions.addWidget(NeoButton(i18n.timeline.text("Open"), command=lambda: self.choose("Open")))
        self.body.addLayout(self.actions)

    def choose(self, action: str) -> None:
        self.close()
        self.chosen.emit(action, self.entry)
