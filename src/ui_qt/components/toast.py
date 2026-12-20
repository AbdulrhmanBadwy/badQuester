"""NeoToast — floating Neo-Brutalist notification with auto-dismiss timer."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from html import escape
import re

from src.ui_qt.theme.style import ThemeStyle
from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QEasingCurve, QPoint, QRect, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen, QPolygon
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from src.models.achievement import ACHIEVEMENT_BY_ID
from src.ui_qt.painting.medals import draw_medal
from src.ui_qt.painting.neo import paint_neo_box
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.formatting import format_xp
from src.ui_shared import i18n
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BORDER_WIDTH, CARD_BG, CARD_SHADOW_OFFSET, ERROR_BG, ERROR_RED, INK,
    PRIMARY_YELLOW, SECONDARY_BLUE, SUCCESS_BG, SUCCESS_GREEN,
)


@dataclass(frozen=True)
class _Notice:
    message: str
    kind: str
    title: str
    medals: tuple[str, ...]
    duration_ms: int = field(compare=False)

    @property
    def priority(self) -> int:
        if self.kind == "error":
            return 3
        if self.medals:
            return 2
        return 1 if self.kind == "level_up" else 0


class NeoToast(QWidget):
    """Floating action summary with a keyboard-accessible dismiss button."""

    MAX_PENDING = 8
    dismissed = Signal()
    STYLES = {
        "success": ('done', SUCCESS_BG, SUCCESS_GREEN),
        "error": ('something_wrong', ERROR_BG, ERROR_RED),
        "level_up": ('level_up', PRIMARY_YELLOW, INK),
        "warning": ('warning', CARD_BG, PRIMARY_YELLOW),
        "info": ('update', CARD_BG, SECONDARY_BLUE),
    }

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current: _Notice | None = None
        self._pending: list[_Notice] = []
        self.kind = "success"
        self._message = ""
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide_toast)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12 + CARD_SHADOW_OFFSET, 14, 66, 14 + CARD_SHADOW_OFFSET)
        layout.setSpacing(12)
        self.copy_layout = QVBoxLayout()
        self.copy_layout.setSpacing(3)
        self.title_label = QLabel(self)
        self.title_label.setFont(QtFonts.content("label_md"))
        self.message_label = QLabel(self)
        self.message_label.setFont(QtFonts.body_md())
        for label in (self.title_label, self.message_label):
            ThemeStyle(label, lambda c: f"color: {c.ink}; background: transparent")
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
            policy = label.sizePolicy()
            policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
            label.setSizePolicy(policy)
            self.copy_layout.addWidget(label)
        layout.addLayout(self.copy_layout, 1)

        self._unlocks: tuple[str, ...] = ()
        self._index = 0
        self._pop = QVariantAnimation(self)
        self._pop.setStartValue(0.5)
        self._pop.setEndValue(1.0)
        self._pop.setDuration(480)
        self._pop.setEasingCurve(QEasingCurve.Type.OutBack)
        self._pop.valueChanged.connect(lambda _: self.update())
        self.next_button = QPushButton("<", self)
        self.next_button.setAccessibleName(i18n.core.SHELL['next_medal'])
        self.next_button.setFixedSize(28, 28)

        self.next_button.clicked.connect(self._advance)
        self.next_button.hide()
        layout.addWidget(self.next_button)
        self.dismiss_label = QPushButton("×", self)
        self.dismiss_label.setAccessibleName(i18n.core.SHELL['dismiss_notification'])
        self.dismiss_label.setToolTip(i18n.core.SHELL['dismiss_notification'])
        self.dismiss_label.setFixedSize(28, 28)
        self.dismiss_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dismiss_label.setFont(QtFonts.content("headline_sm"))
        for button in (self.next_button, self.dismiss_label):
            ThemeStyle(button, lambda c:
                f"QPushButton {{background: {c.card}; color: {c.ink}; border: 2px solid {c.border};"
                " border-radius: 0px; font-weight: 400; letter-spacing: 0px; padding: 0; }"
                f"QPushButton:hover, QPushButton:focus {{background: {c.yellow}; color: {c.on_bright};}}"
            )
        self.dismiss_label.clicked.connect(self._dismiss)
        layout.addWidget(self.dismiss_label, 0, Qt.AlignmentFlag.AlignTop)
        self.hide()

    def _dismiss(self) -> None:
        play_ui_sound("click")
        self.hide_toast()

    @property
    def text(self) -> str:
        return f"{self.title_label.text()}\n{self._message}"

    def retranslate(self) -> None:
        """Expire old status copy, retaining browsable rewards by canonical ID."""
        awards = [n for n in (self._current, *self._pending) if n and n.medals]
        self.clear()
        self.title_label.setFont(QtFonts.content("label_md"))
        self.message_label.setFont(QtFonts.body_md())
        self.next_button.setAccessibleName(i18n.core.SHELL["next_medal"])
        self.dismiss_label.setAccessibleName(i18n.core.SHELL["dismiss_notification"])
        self.dismiss_label.setToolTip(i18n.core.SHELL["dismiss_notification"])
        for notice in awards:
            self.show_toast("", kind=notice.kind, title=i18n.achievements.TEXT["unlocks"],
                            medals=notice.medals, duration_ms=notice.duration_ms)
        self.position_overlay()

    def position_overlay(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        margin = 24
        width = min(440, parent.width() - 2 * margin)
        layout = self.layout()
        margins = layout.contentsMargins()
        available = width - margins.left() - margins.right() - layout.spacing() - self.dismiss_label.width()
        if not self.next_button.isHidden():
            available -= self.next_button.width() + layout.spacing()
        # QLabel wraps at spaces. Keep long filenames and unbroken titles inside the card.
        metrics = self.message_label.fontMetrics()
        detail = re.sub(
            r"\S+", lambda match: metrics.elidedText(match[0], Qt.TextElideMode.ElideMiddle, available - 4),
            self._message,
        )
        self.message_label.setText(detail)
        if self.message_label.heightForWidth(available) > parent.height() // 2:
            detail = metrics.elidedText(" ".join(detail.split()), Qt.TextElideMode.ElideMiddle, available * 4)
            self.message_label.setText(detail)
        self.message_label.setToolTip(f"<p>{escape(self._message)}</p>" if detail != self._message else "")
        height = margins.top() + margins.bottom() + self.copy_layout.spacing()
        height += sum(label.heightForWidth(available) for label in (self.title_label, self.message_label))
        height = max(68, height)
        x = margin if self.isRightToLeft() else parent.width() - width - margin
        leading, trailing = 66, 12 + CARD_SHADOW_OFFSET
        if self.isRightToLeft():
            leading, trailing = trailing, leading
        layout.setContentsMargins(leading, 14, trailing, 14 + CARD_SHADOW_OFFSET)
        self.next_button.setText("<" if self.isRightToLeft() else ">")
        self.setGeometry(x, parent.height() - height - margin, width, height)

    def show_medals(self, ids: tuple[str, ...]) -> None:
        """Turn the current completion message into a single browsable award toast."""
        if self._current and ids:
            self._display(replace(self._current, medals=ids))

    def _advance(self) -> None:
        if not self._unlocks:
            return
        self._index = (self._index + 1) % len(self._unlocks)
        medal = ACHIEVEMENT_BY_ID[self._unlocks[self._index]]
        counter = i18n.core.digits(f" · {self._index + 1}/{len(self._unlocks)}") if len(self._unlocks) > 1 else ""
        self._message = (f"{self._base}\n{i18n.core.SHELL['badge_unlocked']} · {i18n.achievements.achievement_title(medal.id)}\n"
                          f"{i18n.achievements.RANKS[medal.tier]} · {format_xp(medal.xp_reward, signed=True)}{counter}").strip()
        self.setAccessibleName(self.text)
        self.position_overlay()
        self._pop.stop()
        self._pop.start()
        self._timer.start(7500 if len(self._unlocks) > 1 else 5000)

    def show_toast(
        self,
        message: str,
        *,
        kind: str = "success",
        duration_ms: int = 4500,
        title: str | None = None,
        medals: tuple[str, ...] = (),
    ) -> bool:
        """Protect errors and celebrations while allowing fresh routine status updates."""
        kind = kind if kind in self.STYLES else "success"
        notice = _Notice(message, kind, title or i18n.core.SHELL[self.STYLES[kind][0]], medals, duration_ms)
        current = self._current
        if notice == current or notice in self._pending:
            return False
        if current and current.priority:
            if notice.priority <= current.priority:
                return self._enqueue(notice)
            self._enqueue(current, resume=True)
        self._display(notice)
        return True

    def _enqueue(self, notice: _Notice, *, resume: bool = False) -> bool:
        # Stable order within each priority. Resume interrupted awards first.
        self._pending.insert(0 if resume else len(self._pending), notice)
        self._pending.sort(key=lambda item: -item.priority)
        if len(self._pending) > self.MAX_PENDING:
            return self._pending.pop() is not notice
        return True

    def _display(self, notice: _Notice) -> None:
        self._current = notice
        self._timer.stop()
        self._pop.stop()
        self._unlocks = notice.medals
        self._index = -1
        self.next_button.setVisible(len(notice.medals) > 1)
        self.kind = notice.kind
        self.title_label.setText(notice.title)
        self._base = self._message = notice.message
        self.setAccessibleName(self.text)
        self.show()
        if self._unlocks:
            self._advance()
        else:
            self.position_overlay()
            if notice.duration_ms > 0:
                self._timer.start(notice.duration_ms)
        self.raise_()
        self.update()

    def clear(self) -> None:
        self._pending.clear()
        self.hide_toast()

    def hide_toast(self) -> None:
        self._timer.stop()
        self._pop.stop()
        self._current = None
        was_visible = self.isVisible()
        self.setVisible(False)
        if was_visible:
            self.dismissed.emit()
        if self._pending and self._current is None:
            self._display(self._pending.pop(0))

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        colors = ThemePalette.colors()
        _, background, accent = self.STYLES[self.kind]
        border = colors.border
        if ThemePalette.mode() == "dark":
            background, accent = {
                "success": (colors.success_bg, colors.green),
                "error": (colors.error_bg, colors.red),
                "info": (colors.blue_bg, colors.blue),
                "warning": (colors.card, colors.yellow),
                "level_up": (colors.card, colors.yellow),
            }[self.kind]
            border = accent
            if self._unlocks:
                background = colors.card
                border = colors.tiers[ACHIEVEMENT_BY_ID[self._unlocks[self._index]].tier]
        with QPainter(self) as painter:
            paint_neo_box(painter, self.rect(), QColor(background), shadow=CARD_SHADOW_OFFSET, border_color=border)
            icon = QRect(self.width() - 52 if self.isRightToLeft() else 14, 14, 38, 38)
            if self._unlocks:
                medal = ACHIEVEMENT_BY_ID[self._unlocks[self._index]]
                size = round(43 * self._pop.currentValue())
                rect = QRect(0, 0, size, size)
                rect.moveCenter(icon.center())
                draw_medal(painter, rect, medal.tier, medal.icon_kind)
                painter.setPen(QPen(QColor(INK), 1))
                painter.setBrush(QColor(colors.tiers[medal.tier]))
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                for x, y in ((10, 16), (54, 10), (55, 52)):
                    painter.save()
                    painter.translate(self.width() - x if self.isRightToLeft() else x, y)
                    painter.scale(self._pop.currentValue(), self._pop.currentValue())
                    painter.drawPolygon(QPolygon([QPoint(a, b) for a, b in (
                        (0, -6), (2, -2), (6, 0), (2, 2), (0, 6), (-2, 2), (-6, 0), (-2, -2),
                    )]))
                    painter.restore()
                return
            paint_neo_box(painter, icon, QColor(accent), border_width=BORDER_WIDTH)
            painter.translate(icon.center())
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            color = QColor(colors.on_bright if accent == colors.yellow or ThemePalette.mode() == "dark"
                           else PRIMARY_YELLOW if self.kind == "level_up" else CARD_BG)
            painter.setPen(QPen(color, 3))
            if self.kind == "success":
                painter.drawPolyline(QPolygon([QPoint(-8, 0), QPoint(-2, 6), QPoint(9, -6)]))
            elif self.kind == "level_up":
                for y in (-2, 6):
                    painter.drawPolyline(QPolygon([QPoint(-7, y), QPoint(0, y - 5), QPoint(7, y)]))
            else:
                if self.kind == "info":
                    painter.rotate(180)
                painter.fillRect(-2, -9, 4, 12, color)
                painter.fillRect(-2, 6, 4, 4, color)
