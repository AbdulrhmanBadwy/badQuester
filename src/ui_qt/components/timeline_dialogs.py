"""Compact scheduling and read-only schedule inspection dialogs."""
from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QDialog, QGridLayout, QHBoxLayout, QLabel, QTextEdit, QVBoxLayout, QWidget

from src.models import DIFFICULTY_XP, QUEST_CATEGORIES
from src.services import QuestService, QuestServiceError
from src.services.timeline_service import TimelineEntry
from src.ui_qt.components import NeoBadge, NeoButton, NeoCard, NeoComboBox, NeoEyebrow, NeoLineEdit
from src.ui_qt.theme import QtFonts
from src.ui_shared.tokens import ERROR_RED


class ScheduleDialog(QDialog):
    def __init__(self, parent: QWidget, heading: str) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"badQuester — {heading}")
        self.setMinimumWidth(456)
        root = QVBoxLayout(self)
        card = NeoCard(self)
        root.addWidget(card)
        self.body = QVBoxLayout(card)
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(12)
        self.body.addWidget(NeoEyebrow("MISSION SCHEDULE"), 0, Qt.AlignmentFlag.AlignLeft)
        title = QLabel(heading.upper())
        title.setFont(QtFonts.headline_md())
        self.body.addWidget(title)
        self.actions = QHBoxLayout()


class QuickSchedule(ScheduleDialog):
    created = Signal(object)

    def __init__(self, parent: QWidget, quests: QuestService, day: date, category: str | None) -> None:
        super().__init__(parent, "Schedule Quest")
        self.quests = quests
        self.title = NeoLineEdit(placeholder="Quest title")
        self.category = NeoComboBox(QUEST_CATEGORIES)
        if category:
            self.category.setCurrentText(category)
        self.difficulty = NeoComboBox(list(DIFFICULTY_XP))
        self.start = NeoLineEdit(placeholder="YYYY-MM-DD")
        self.deadline = NeoLineEdit(day.isoformat())
        self.reward = QLabel()
        self.reward.setFont(QtFonts.mono_md())
        self.difficulty.currentTextChanged.connect(self.update_reward)
        self.update_reward(self.difficulty.currentText())
        grid = QGridLayout()
        self.body.addLayout(grid)
        for i, (label, field) in enumerate((
            ("QUEST TITLE", self.title), ("CATEGORY", self.category),
            ("DIFFICULTY", self.difficulty), ("START (OPTIONAL)", self.start),
            ("DEADLINE", self.deadline), ("REWARD", self.reward),
        )):
            name = QLabel(label)
            name.setFont(QtFonts.label_md())
            grid.addWidget(name, i, 0)
            grid.addWidget(field, i, 1)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.setStyleSheet(f"color: {ERROR_RED}")
        self.body.addWidget(self.error)
        self.actions.addWidget(NeoButton("Cancel", variant="secondary", command=self.reject))
        self.actions.addStretch()
        self.submit = NeoButton("Schedule Quest", command=self.save)
        self.actions.addWidget(self.submit)
        self.body.addLayout(self.actions)
        self.title.setFocus()

    def update_reward(self, difficulty: str) -> None:
        self.reward.setText(f"+{DIFFICULTY_XP[difficulty]} XP")

    def save(self) -> None:
        if not self.submit.isEnabled():
            return
        deadline = self.deadline.text().strip()
        if not deadline:
            self.error.setText("Enter a deadline in YYYY-MM-DD format.")
            return
        self.submit.setEnabled(False)
        try:
            quest = self.quests.create_quest(
                self.title.text(), self.category.currentText(), self.difficulty.currentText(),
                start_date=self.start.text().strip() or None, deadline=deadline,
            )
        except QuestServiceError as exc:
            self.error.setText(str(exc))
            self.submit.setEnabled(True)
            return
        self.accept()
        self.created.emit(quest)


class QuestPreview(ScheduleDialog):
    chosen = Signal(str, object)

    def __init__(self, parent: QWidget, entry: TimelineEntry) -> None:
        super().__init__(parent, "Quest Preview")
        self.entry = entry
        self.body.addWidget(NeoBadge(entry.status, variant={
            "Active": "blue", "Overdue": "error", "Completed": "success",
        }[entry.status]))
        summary = QTextEdit()
        summary.setReadOnly(True)
        summary.setFont(QtFonts.body_md())
        summary.setPlainText(f"{entry.title}\n\n{entry.description or 'No description.'}")
        summary.setFixedHeight(112)
        self.body.addWidget(summary)
        info = QLabel(
            f"{entry.category}   /   {entry.difficulty}   /   +{entry.xp} XP\n"
            f"Start  {entry.start or '—'}     Deadline  {entry.deadline or '—'}\n"
            f"Progress  {entry.progress}%" +
            (f"     Completed  {entry.completed}" if entry.completed else "")
        )
        info.setFont(QtFonts.body_md())
        self.body.addWidget(info)
        if not entry.completed:
            row = QHBoxLayout()
            for name, variant in (("Edit", "secondary"), ("Complete", "success"), ("Delete", "destructive")):
                row.addWidget(NeoButton(name, command=lambda n=name: self.choose(n), variant=variant))
            self.body.addLayout(row)
        self.actions.addWidget(NeoButton("Close", command=self.reject, variant="secondary"))
        self.actions.addStretch()
        self.actions.addWidget(NeoButton("Open Quest", command=lambda: self.choose("Open")))
        self.body.addLayout(self.actions)

    def choose(self, action: str) -> None:
        self.accept()
        self.chosen.emit(action, self.entry)
