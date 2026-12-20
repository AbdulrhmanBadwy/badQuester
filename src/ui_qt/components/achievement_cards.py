"""Compact achievement tracks and the shared next-milestone card."""
from __future__ import annotations

from typing import Callable

from src.ui_qt.theme.manager import ThemeManager
from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEasingCurve, QEvent, QPoint, QRect, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QMouseEvent, QPainter, QPaintEvent, QPen, QResizeEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from src.models.achievement import AchievementDefinition, RANKS
from src.services.achievement_service import AchievementSummary, AchievementTrackStatus
from src.ui_qt.components import NeoButton, NeoCard, NeoProgressBar
from src.ui_qt.components.card_dialog import CardDialog
from src.ui_qt.painting.medals import METALS, draw_medal
from src.ui_qt.painting.text import draw_text
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import format_editorial_date, format_xp
from src.ui_shared import i18n
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import CARD_BG, INK, MUTED_INK, PRIMARY_YELLOW, SECONDARY_BG, SECONDARY_BLUE


class _CaptionLabel(QLabel):
    """Keep compact card and dialog headers tall enough at their actual width."""

    def _sync_wrapped_minimum(self) -> None:
        if self.wordWrap():
            # QLabel.heightForWidth includes its explicit minimum. Clear the
            # previous width's minimum first so widening can reduce the height.
            self.setMinimumHeight(0)
            self.setMinimumHeight(max(0, self.heightForWidth(self.width())))

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._sync_wrapped_minimum()

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        sizing = event.type() in (QEvent.Type.FontChange, QEvent.Type.StyleChange)
        super().changeEvent(event)
        if sizing:
            self._sync_wrapped_minimum()


def caption(text: str, font: QFont, *, muted: bool = False) -> QLabel:
    label = _CaptionLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    if muted:
        ThemeManager.mute(label)
    label.setFont(font)
    label.setWordWrap(True)
    # A compact row may shrink Preferred labels below their wrapped height by
    # a pixel. Captions must retain their full height-for-width, not be squeezed.
    policy = label.sizePolicy()
    policy.setVerticalPolicy(QSizePolicy.Policy.Minimum)
    label.setSizePolicy(policy)  # Preserve the height-for-width flag set by wordWrap.
    return label


def encouragement(track: AchievementTrackStatus) -> str:
    return i18n.achievements.encouragement_text(track.metric, track.remaining, track.percentage,
                              track.next_rank.definition.tier if track.next_rank else 4,
                              track.today_remaining, track.next_rank is not None)


class MedalIcon(QWidget):
    def __init__(self, definition: AchievementDefinition, size: int) -> None:
        super().__init__()
        self.definition = definition
        self.setAccessibleName(f"{i18n.achievements.RANKS[definition.tier]} · {i18n.achievements.achievement_title(definition.id)}")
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
        self.setAccessibleName((i18n.core.COMMA + " ").join(
            f"{name}: {i18n.core.number(self.counts[i])}" if self.counts else
            f"{name}: {i18n.achievements.TEXT['earned'] if data.ranks[i].is_unlocked else i18n.achievements.TEXT['locked']}"
            for i, name in enumerate(i18n.achievements.RANKS)
        ))

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as p:
            track = self.data if isinstance(self.data, AchievementTrackStatus) else None
            step = self.width() / len(RANKS)
            size = min(44, int(step) - 6)
            p.setFont(QtFonts.mono_sm())
            if track:
                for i, rank in enumerate(track.ranks[:-1]):
                    p.setPen(QPen(QColor(ThemePalette.colors().ink if rank.is_unlocked else ThemePalette.colors().muted), 2,
                                  Qt.PenStyle.SolidLine if rank.is_unlocked else Qt.PenStyle.DotLine))
                    start = round(step * (i + .5)) + size // 2
                    end = round(step * (i + 1.5)) - size // 2
                    if self.isRightToLeft():
                        start, end = self.width() - start, self.width() - end
                    p.drawLine(start, 24, end, 24)
            for i, name in enumerate(i18n.achievements.RANKS):
                visual_index = len(RANKS) - 1 - i if self.isRightToLeft() else i
                x = round(step * (visual_index + .5))
                rect = QRect(0, 0, size, size)
                rect.moveCenter(QPoint(x, 24))
                if track:
                    rank = track.ranks[i]
                    active = rank is track.next_rank
                    if active:
                        p.setPen(QPen(QColor(ThemePalette.colors().blue), 2))
                        p.drawRect(rect.adjusted(-1, -1, 1, 1))
                    progress = 100 if rank.is_unlocked else track.percentage if active else 0
                    draw_medal(p, rect, i, rank.definition.icon_kind, progress)
                    text = i18n.achievements.TEXT['done'] if rank.is_unlocked else i18n.achievements.TEXT['next'] if active else ""
                    if not text:
                        p.setPen(QPen(QColor(ThemePalette.colors().muted), 2))
                        p.drawRoundedRect(x - 3, 52, 6, 8, 3, 3)
                        p.fillRect(x - 5, 56, 11, 8, QColor(ThemePalette.colors().muted))
                else:
                    draw_medal(p, rect, i, "star")
                    text = f"{name} {i18n.core.number(self.counts[i])}"
                p.setPen(QColor(ThemePalette.colors().ink))
                draw_text(p, QRect(round(visual_index * step), 49, int(step), 17), Qt.AlignmentFlag.AlignCenter, text)


class TrackCard(NeoCard):
    def __init__(
        self, track: AchievementTrackStatus, command: Callable[[], None],
        previous: dict[str, float], *, parent: QWidget, featured: str = "", action: str = "",
    ) -> None:
        super().__init__(parent, padding=14, bg=CARD_BG, dark_border=PRIMARY_YELLOW if featured else None)
        self.track = track
        self.command = command
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        target = track.next_rank
        rank = target or track.ranks[-1]
        definition = rank.definition
        earned = sum(s.is_unlocked for s in track.ranks)
        if featured:
            layout.addWidget(caption(i18n.achievements.LEGACY_LABELS.get(featured, featured), QtFonts.mono_sm(), muted=True))
            row = QHBoxLayout()
            row.addWidget(MedalIcon(definition, 54))
            row.addWidget(caption(f"{i18n.achievements.TRACKS[track.metric]} · {i18n.achievements.RANKS[definition.tier]}\n"
                                  f"{i18n.achievements.achievement_title(definition.id)}   {format_xp(definition.xp_reward, signed=True)}", QtFonts.label_md()), 1)
            layout.addLayout(row)
        else:
            layout.addWidget(caption(f"{i18n.achievements.TRACKS[track.metric]}   {i18n.core.digits(earned)}/{i18n.core.digits(5)}", QtFonts.label_md()))
            layout.addWidget(MedalStrip(track))
            title = (f"{i18n.achievements.RANKS[definition.tier]} · {i18n.achievements.achievement_title(definition.id)}   {format_xp(definition.xp_reward, signed=True)}"
                     if target else i18n.achievements.TEXT['legendary_complete'])
            layout.addWidget(caption(title, QtFonts.mono_sm()))
        value = min(track.current, rank.target_value) if target else rank.target_value
        numbers = (f"{i18n.achievements.TEXT['level']} {i18n.core.number(value)} / {i18n.core.number(rank.target_value)}" if track.metric == "level"
                   else f"{i18n.core.number(value)} / {i18n.core.number(rank.target_value)} {i18n.achievements.UNITS[track.metric]}")
        if track.today_remaining is not None:
            numbers += f"    {i18n.achievements.TEXT['best']} {i18n.core.number(track.best)}"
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
        action = i18n.achievements.LEGACY_LABELS.get(action, action) or i18n.achievements.TEXT["details"]
        self.button = NeoButton(action, variant="primary" if featured else "secondary",
                                command=command, padx=7, pady=4, font=QtFonts.mono_sm())
        self.button.setAccessibleName(f"{action} · {i18n.achievements.TRACKS[track.metric]}")
        footer.addWidget(self.button)
        layout.addLayout(footer)

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        # QWidget's layout-derived height can be smaller than its minimum hint
        # when a caption's wrapped height is below its non-shrinkable size hint.
        # Include the NeoCard border/padding/shadow exactly once and preserve
        # both that minimum and the height needed at the actual content width.
        minimum = self.minimumSizeHint().height()
        layout = self.layout()
        if layout is None:
            return minimum
        margins = self.contentsMargins()
        content_width = max(1, width - margins.left() - margins.right())
        wrapped = layout.heightForWidth(content_width)
        return max(minimum, wrapped + margins.top() + margins.bottom())

    def event(self, event: QEvent) -> bool:
        if event.type() not in (
            QEvent.Type.Resize, QEvent.Type.LayoutRequest,
            QEvent.Type.FontChange, QEvent.Type.StyleChange,
        ):
            # DeferredDelete can destroy the C++ widget inside super().event().
            # Never access self (or the event) afterwards for non-sizing events.
            return super().event(event)
        handled = super().event(event)
        if self.layout() is not None:
            # Nested dashboard stacks can retain an older size hint after Qt
            # polishes/wraps the labels. Make the current requirement a real
            # minimum so the scroll canvas grows instead of squeezing the card.
            required = self.heightForWidth(self.width())
            if self.minimumHeight() != required:
                self.setMinimumHeight(required)
        return handled

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            play_ui_sound("click")
            self.command()
        else:
            super().mouseReleaseEvent(event)


class TrackDialog(CardDialog):
    def __init__(self, parent: QWidget, track: AchievementTrackStatus) -> None:
        super().__init__(parent, i18n.achievements.TRACKS[track.metric])
        self.track = track
        self.body.setSpacing(10)
        self.header.insertWidget(0, caption(i18n.achievements.TRACKS[track.metric], QtFonts.headline_md()))
        self.body.addWidget(MedalStrip(track))
        for rank in track.ranks:
            definition = rank.definition
            state = (i18n.achievements.TEXT['earned_date'].format(date=format_editorial_date(rank.unlocked_at)) if rank.unlocked_at else
                     i18n.achievements.TEXT['next'] if rank is track.next_rank else i18n.achievements.TEXT['locked'])
            row = NeoCard(bg=CARD_BG if rank.is_unlocked else SECONDARY_BG, padding=8,
                          border_color=PRIMARY_YELLOW if rank is track.next_rank else INK, shadow_offset=0)
            layout = QVBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(3)
            layout.addWidget(caption(f"{i18n.achievements.RANKS[definition.tier]} · {i18n.achievements.achievement_title(definition.id)}   "
                                     f"{format_xp(definition.xp_reward, signed=True)}   {state}", QtFonts.mono_sm()))
            layout.addWidget(caption(i18n.achievements.achievement_requirement(definition.id), QtFonts.body_sm(), muted=True))
            self.body.addWidget(row)
