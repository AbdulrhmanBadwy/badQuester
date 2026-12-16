"""In-window schedule overlays for the Timeline workspace."""
from __future__ import annotations

from datetime import date, timedelta
from html import escape

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QTextEdit, QVBoxLayout, QWidget,
)

from src.models import DIFFICULTY_XP, QUEST_CATEGORIES
from src.services import QuestService, QuestServiceError
from src.services.timeline_service import TimelineEntry
from src.ui_qt.components import (
    NeoBadge, NeoButton, NeoComboBox, NeoEyebrow, NeoLineEdit, NeoProgressBar,
)
from src.ui_qt.components.card_dialog import CardDialog as ScheduleDialog
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import difficulty_badge_variant
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    ERROR_RED, GUTTER_MD, GUTTER_SM, INK, ON_SECONDARY_BLUE, SECONDARY_BLUE,
)


class QuickSchedule(ScheduleDialog):
    created = Signal(object)

    def __init__(self, parent: QWidget, quests: QuestService, day: date, category: str | None) -> None:
        super().__init__(parent, "Schedule New Quest")
        self.quests = quests
        heading = NeoEyebrow("Schedule New Quest")
        heading.setFont(QtFonts.headline_md())
        self.header.insertWidget(0, heading)
        self.title = NeoLineEdit(placeholder="Quest title")
        self.initial_focus = self.title
        self.category = NeoComboBox(QUEST_CATEGORIES)
        if category:
            self.category.setCurrentText(category)
        self.difficulty = NeoComboBox(list(DIFFICULTY_XP))
        self.start = NeoLineEdit(day.isoformat(), placeholder="YYYY-MM-DD")
        self.deadline = NeoLineEdit(day.isoformat(), placeholder="YYYY-MM-DD")
        self.reward = NeoBadge("", padx=12, pady=5)
        self.reward.setFont(QtFonts.mono_md())
        self.difficulty.currentTextChanged.connect(self.update_reward)
        self.update_reward(self.difficulty.currentText())

        grid = QGridLayout()
        grid.setHorizontalSpacing(GUTTER_MD)
        grid.setVerticalSpacing(GUTTER_MD)
        self.body.addLayout(grid)
        for name, field, row, col, span in (
            ("Quest Title *", self.title, 0, 0, 2),
            ("Category", self.category, 1, 0, 1),
            ("Difficulty", self.difficulty, 1, 1, 1),
            ("Start Date", self.start, 2, 0, 1),
            ("Deadline *", self.deadline, 2, 1, 1),
        ):
            group = QVBoxLayout()
            group.setSpacing(GUTTER_SM)
            label = QLabel(name.upper())
            label.setFont(QtFonts.label_md())
            label.setBuddy(field)
            group.addWidget(label)
            group.addWidget(field)
            if field in (self.start, self.deadline):
                presets = QHBoxLayout()
                presets.setSpacing(4)
                options = ("TODAY", "CLEAR") if field is self.start else ("TODAY", "+3D", "+7D", "CLEAR")
                for option in options:
                    button = NeoButton(
                        option, variant="yellow_hover", padx=5, pady=4, font=QtFonts.mono_sm(),
                        command=lambda f=field, key=option: self._preset(f, key),
                    )
                    button.setAccessibleName(f"{name} {option}")
                    presets.addWidget(button)
                presets.addStretch()
                group.addLayout(presets)
            grid.addLayout(group, row, col, 1, span)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        reward_row = QHBoxLayout()
        reward_row.addWidget(NeoEyebrow("XP Reward"))
        reward_row.addStretch()
        reward_row.addWidget(self.reward)
        self.body.addLayout(reward_row)
        self.error = QLabel()
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        self.error.setWordWrap(True)
        self.error.setStyleSheet(f"color: {ERROR_RED}")
        self.error.hide()
        self.body.addWidget(self.error)
        self.actions.addWidget(NeoButton("Cancel", variant="secondary", command=self.reject))
        self.actions.addStretch()
        self.submit = NeoButton("Schedule Quest", command=self.save, click_sound=None)
        self.actions.addWidget(self.submit)
        self.body.addLayout(self.actions)

    def _preset(self, field: NeoLineEdit, option: str) -> None:
        self.error.hide()
        if option == "CLEAR":
            field.clear()
        elif option == "TODAY":
            field.setText(date.today().isoformat())
        else:
            raw = self.start.text().strip()
            try:
                start = date.fromisoformat(raw)
                if start.isoformat() != raw:
                    start = date.today()
            except ValueError:
                start = date.today()
            try:
                field.setText((start + timedelta(days=3 if option == "+3D" else 7)).isoformat())
            except OverflowError:
                self._show_error("The deadline exceeds the supported date range.")

    def update_reward(self, difficulty: str) -> None:
        self.reward.set_badge(f"+{DIFFICULTY_XP[difficulty]} XP")

    def _show_error(self, message: str) -> None:
        play_ui_sound("error")
        self.error.setText(message)
        self.error.show()

    def save(self) -> None:
        if not self.submit.isEnabled():
            return
        if not self.title.text().strip():
            self._show_error("Enter a quest title before scheduling.")
            self.title.setFocus()
            return
        deadline = self.deadline.text().strip()
        if not deadline:
            self._show_error("Enter a deadline in YYYY-MM-DD format.")
            self.deadline.setFocus()
            return
        self.submit.setEnabled(False)
        try:
            quest = self.quests.create_quest(
                self.title.text(), self.category.currentText(), self.difficulty.currentText(),
                start_date=self.start.text().strip() or None, deadline=deadline,
            )
        except QuestServiceError as exc:
            self._show_error(str(exc))
            self.submit.setEnabled(True)
            return
        self.close()
        self.created.emit(quest)


class QuestPreview(ScheduleDialog):
    chosen = Signal(str, object)

    def __init__(self, parent: QWidget, entry: TimelineEntry) -> None:
        super().__init__(parent, "Quest Preview")
        self.entry = entry
        status = {"Active": "blue", "Overdue": "error_solid", "Completed": "success"}
        self.header.insertWidget(0, NeoBadge(entry.status, variant=status[entry.status]))
        self.header.insertWidget(1, NeoBadge(entry.category, variant="neutral"))
        self.header.insertWidget(2, NeoBadge(entry.difficulty, variant=difficulty_badge_variant(entry.difficulty)))
        summary = QTextEdit()
        summary.setReadOnly(True)
        summary.setFrameShape(QFrame.Shape.NoFrame)
        summary.setStyleSheet(
            f"background: transparent; color: {INK};"
            f"selection-background-color: {SECONDARY_BLUE}; selection-color: {ON_SECONDARY_BLUE};"
        )
        summary.document().setDocumentMargin(0)
        summary.setFont(QtFonts.body_md())
        heading = QtFonts.headline_md()
        description = escape(entry.description or "No description.").replace("\n", "<br>")
        summary.setHtml(
            f'<div style="font: bold {heading.pixelSize()}px \'{heading.family()}\'">{escape(entry.title)}</div>'
            f'<p>{description}</p>'
        )
        summary.setFixedHeight(84)
        self.body.addWidget(summary)
        info = QHBoxLayout()
        dates = QLabel(
            f"START  {entry.start or '—'}      DUE  {entry.deadline or '—'}" +
            (f"\nCOMPLETED  {entry.completed}" if entry.completed else "")
        )
        dates.setFont(QtFonts.mono_sm())
        info.addWidget(dates)
        info.addStretch()
        info.addWidget(NeoBadge(f"+{entry.xp} XP", padx=12, pady=5))
        self.body.addLayout(info)
        progress = QHBoxLayout()
        progress.addWidget(NeoEyebrow(f"Progress   {entry.progress}%"))
        progress.addWidget(NeoProgressBar(percentage=entry.progress), 1)
        self.body.addLayout(progress)
        if not entry.completed:
            row = QHBoxLayout()
            for name, variant in (("Edit", "secondary"), ("Complete", "success"), ("Delete", "destructive")):
                row.addWidget(NeoButton(
                    name, command=lambda n=name: self.choose(n), variant=variant,
                    click_sound="click" if name == "Edit" else None,
                ))
            self.body.addLayout(row)
        self.actions.addWidget(NeoButton("Close", command=self.reject, variant="secondary"))
        self.actions.addStretch()
        self.actions.addWidget(NeoButton("Open Quest ->", command=lambda: self.choose("Open")))
        self.body.addLayout(self.actions)

    def choose(self, action: str) -> None:
        self.close()
        self.chosen.emit(action, self.entry)
