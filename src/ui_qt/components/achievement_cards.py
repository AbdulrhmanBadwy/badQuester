"""Compact achievement tracks and the shared next-milestone card."""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QEasingCurve, QPoint, QRect, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from src.models.achievement import AchievementDefinition, RANKS
from src.services.achievement_service import AchievementSummary, AchievementTrackStatus
from src.ui_qt.components import NeoButton, NeoCard, NeoProgressBar
from src.ui_qt.components.card_dialog import CardDialog
from src.ui_qt.painting.medals import METALS, draw_medal
from src.ui_qt.theme import QtFonts
from src.ui_shared.tokens import CARD_BG, INK, MUTED_INK, PRIMARY_YELLOW, SECONDARY_BG, SECONDARY_BLUE


def caption(text: str, font: QFont, *, muted: bool = False) -> QLabel:
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setStyleSheet(f"color: {MUTED_INK if muted else INK}; background: transparent")
    label.setFont(font)
    label.setWordWrap(True)
    return label


def encouragement(track: AchievementTrackStatus) -> str:
    target = track.next_rank
    if not target:
        return "All five medals earned!"
    if not track.remaining:
        return "Goal reached! Medal pending."
    if track.today_remaining is not None:
        if not track.today_remaining:
            return "Today’s goal is done. Come back tomorrow!"
        if track.metric == "best_streak":
            return "Finish a quest or subtask today to keep going."
        count = track.today_remaining
        return f"Finish {count} more quest{'s' if count != 1 else ''} today."
    unit = {
        "on_time_deadlines": "on-time quests", "hard_completions": "Hard quests",
        "mission_xp": "mission XP", "level": "levels",
    }.get(track.metric, target.definition.unit_label.lower())
    if track.remaining == 1:
        unit = unit.removesuffix("s")
    lead = next(text for threshold, text in (
        (90, "Just"), (75, "So close!"), (50, "Halfway there!"), (25, "Keep going!"), (0, "Earn"),
    ) if track.percentage >= threshold)
    if lead == "Earn" and track.metric != "mission_xp":
        lead = "Go for"
    return f"{lead} {track.remaining:,} more {unit} to {target.definition.rank}."


class MedalIcon(QWidget):
    def __init__(self, definition: AchievementDefinition, size: int) -> None:
        super().__init__()
        self.definition = definition
        self.setAccessibleName(f"{definition.rank} · {definition.title}")
        self.setFixedSize(size, size)

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            draw_medal(painter, self.rect(), self.definition.tier, self.definition.icon_kind)


class MedalStrip(QWidget):
    """One paint surface for all five steps, including rank counts in overview mode."""

    def __init__(self, data: AchievementTrackStatus | AchievementSummary) -> None:
        super().__init__()
        self.data = data
        self.setFixedHeight(66)
        self.counts = [sum(s.definition.tier == i for s in data.unlocked_badges)
                       for i in range(len(RANKS))] if isinstance(data, AchievementSummary) else []
        self.setAccessibleName(", ".join(
            f"{name}: {self.counts[i]}" if self.counts else
            f"{name}: {'earned' if data.ranks[i].is_unlocked else 'locked'}"
            for i, name in enumerate(RANKS)
        ))

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as p:
            track = self.data if isinstance(self.data, AchievementTrackStatus) else None
            step = self.width() / len(RANKS)
            size = min(44, int(step) - 6)
            p.setFont(QtFonts.mono_sm())
            if track:
                for i, rank in enumerate(track.ranks[:-1]):
                    p.setPen(QPen(QColor(INK if rank.is_unlocked else MUTED_INK), 2,
                                  Qt.PenStyle.SolidLine if rank.is_unlocked else Qt.PenStyle.DotLine))
                    p.drawLine(round(step * (i + .5)) + size // 2, 24,
                               round(step * (i + 1.5)) - size // 2, 24)
            for i, name in enumerate(RANKS):
                x = round(step * (i + .5))
                rect = QRect(0, 0, size, size)
                rect.moveCenter(QPoint(x, 24))
                if track:
                    rank = track.ranks[i]
                    active = rank is track.next_rank
                    if active:
                        p.setPen(QPen(QColor(SECONDARY_BLUE), 2))
                        p.drawRect(rect.adjusted(-1, -1, 1, 1))
                    progress = 100 if rank.is_unlocked else track.percentage if active else 0
                    draw_medal(p, rect, i, rank.definition.icon_kind, progress)
                    text = "DONE" if rank.is_unlocked else "NEXT" if active else ""
                    if not text:
                        p.setPen(QPen(QColor(MUTED_INK), 2))
                        p.drawRoundedRect(x - 3, 52, 6, 8, 3, 3)
                        p.fillRect(x - 5, 56, 11, 8, QColor(MUTED_INK))
                else:
                    draw_medal(p, rect, i, "star")
                    text = f"{name.upper()} {self.counts[i]}"
                p.setPen(QColor(INK))
                p.drawText(QRect(round(i * step), 49, int(step), 17), Qt.AlignmentFlag.AlignCenter, text)


class TrackCard(NeoCard):
    def __init__(
        self, track: AchievementTrackStatus, command: Callable[[], None],
        previous: dict[str, float], *, parent: QWidget, featured: str = "", action: str = "DETAILS",
    ) -> None:
        super().__init__(parent, padding=14, bg=CARD_BG)
        self.track = track
        self.command = command
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        target = track.next_rank
        rank = target or track.ranks[-1]
        definition = rank.definition
        earned = sum(s.is_unlocked for s in track.ranks)
        if featured:
            layout.addWidget(caption(featured, QtFonts.mono_sm(), muted=True))
            row = QHBoxLayout()
            row.addWidget(MedalIcon(definition, 54))
            row.addWidget(caption(f"{track.name.upper()} · {definition.rank.upper()}\n"
                                  f"{definition.title}   +{definition.xp_reward} XP", QtFonts.label_md()), 1)
            layout.addLayout(row)
        else:
            layout.addWidget(caption(f"{track.name.upper()}   {earned}/5", QtFonts.label_md()))
            layout.addWidget(MedalStrip(track))
            title = (f"{definition.rank.upper()} · {definition.title}   +{definition.xp_reward} XP"
                     if target else "LEGENDARY · COMPLETE")
            layout.addWidget(caption(title, QtFonts.mono_sm()))
        value = min(track.current, rank.target_value) if target else rank.target_value
        numbers = (f"LEVEL {value:,} / {rank.target_value:,}" if track.metric == "level"
                   else f"{value:,} / {rank.target_value:,} {definition.unit_label}")
        if track.today_remaining is not None:
            numbers += f"    BEST {track.best:,}"
        layout.addWidget(caption(numbers, QtFonts.mono_sm(), muted=True))
        percent = track.percentage
        start = previous.get(definition.id, percent)
        previous[definition.id] = percent
        self.bar = NeoProgressBar(percentage=min(start, percent), height=12, fill_color=METALS[definition.tier])
        layout.addWidget(self.bar)
        if start < percent:
            animation = QVariantAnimation(self.bar)
            animation.setDuration(360)
            animation.setEasingCurve(QEasingCurve.Type.OutCubic)
            animation.setStartValue(start)
            animation.setEndValue(percent)
            animation.valueChanged.connect(self.bar.set_progress)
            animation.start(QVariantAnimation.DeletionPolicy.DeleteWhenStopped)
        footer = QHBoxLayout()
        footer.addWidget(caption(encouragement(track), QtFonts.body_sm()), 1)
        self.button = NeoButton(action, variant="primary" if featured else "secondary",
                                command=command, padx=7, pady=4, font=QtFonts.mono_sm())
        self.button.setAccessibleName(f"{action} · {track.name}")
        footer.addWidget(self.button)
        layout.addLayout(footer)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.command()
        else:
            super().mouseReleaseEvent(event)


class TrackDialog(CardDialog):
    def __init__(self, parent: QWidget, track: AchievementTrackStatus) -> None:
        super().__init__(parent, track.name)
        self.track = track
        self.body.setSpacing(10)
        self.header.insertWidget(0, caption(track.name.upper(), QtFonts.headline_md()))
        self.body.addWidget(MedalStrip(track))
        for rank in track.ranks:
            definition = rank.definition
            state = (f"Earned {rank.unlocked_at[:10]}" if rank.unlocked_at else
                     "Next" if rank is track.next_rank else "Locked")
            row = NeoCard(bg=CARD_BG if rank.is_unlocked else SECONDARY_BG, padding=8,
                          border_color=PRIMARY_YELLOW if rank is track.next_rank else INK, shadow_offset=0)
            layout = QVBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(3)
            layout.addWidget(caption(f"{definition.rank.upper()} · {definition.title}   "
                                     f"+{definition.xp_reward} XP   {state}", QtFonts.mono_sm()))
            layout.addWidget(caption(definition.requirement_text, QtFonts.body_sm(), muted=True))
            self.body.addWidget(row)
