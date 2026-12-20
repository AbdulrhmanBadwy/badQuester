"""NeoPageHeader — Stitch hero/page title block with yellow-underlined accent word."""

from __future__ import annotations

from typing import Callable

from src.ui_qt.theme.manager import ThemeManager
from src.ui_shared.palette import ThemePalette
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QPainter, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QBoxLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from src.ui_qt.components.badge import NeoBadge
from src.ui_qt.components.button import NeoButton
from src.ui_qt.components.eyebrow import NeoEyebrow
from src.ui_qt.components.neo_card import NeoCard
from src.ui_qt.painting.text import ink_bounds, text_height
from src.ui_qt.theme.fonts import QtFonts
from src.ui_shared.tokens import BORDER_WIDTH, CONTROL_SHADOW_OFFSET, INK, PRIMARY_YELLOW


class _AccentHeadline(QWidget):
    """Draws `TITLE PREFIX ACCENT` with a solid 4px Primary Yellow underline under ACCENT."""

    def __init__(
        self,
        title_prefix: str,
        accent_word: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._prefix = title_prefix.strip()
        self._accent = accent_word.strip()
        self.setFont(QtFonts.display_lg())
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        full = f"{self._prefix} {self._accent}".strip() if self._accent else self._prefix
        return QSize(fm.horizontalAdvance(full) + 8, text_height(self.font(), full) + 8)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(120, text_height(self.font(), f"{self._prefix} {self._accent}") + 8)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setFont(self.font())
        fm = QFontMetrics(self.font())

        x = self.width() if self.isRightToLeft() else 0
        ink = ink_bounds(self.font(), f"{self._prefix} {self._accent}".strip())
        baseline_y = round((self.height() - ink.height() - 7) / 2 - ink.top())

        if self._prefix:
            painter.setPen(QColor(ThemePalette.colors().ink))
            prefix_w = fm.horizontalAdvance(self._prefix)
            painter.drawText(x - prefix_w if self.isRightToLeft() else x, baseline_y, self._prefix)
            x += (-1 if self.isRightToLeft() else 1) * fm.horizontalAdvance(f"{self._prefix} ")

        if self._accent:
            accent_w = fm.horizontalAdvance(self._accent)
            if self.isRightToLeft():
                x -= accent_w
            painter.fillRect(
                QRect(x, baseline_y + 3, accent_w, 4),
                QColor(PRIMARY_YELLOW),
            )
            painter.setPen(QColor(ThemePalette.colors().ink))
            painter.drawText(x, baseline_y, self._accent)

        painter.end()


class NeoPageHeader(QWidget):
    """Stitch page header banner with eyebrow, accented title, subtitle, and right slots."""

    def __init__(
        self,
        eyebrow: str,
        title_prefix: str,
        accent_word: str = "",
        parent: QWidget | None = None,
        *,
        subtitle: str = "",
        cta_text: str | None = None,
        cta_command: Callable[[], None] | None = None,
        right_badge_text: str | None = None,
        right_stats: list[tuple[str, str, str]] | None = None,
    ) -> None:
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 12 + BORDER_WIDTH)
        root.setSpacing(16)

        left = QVBoxLayout()
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(4)

        self.eyebrow_widget = NeoEyebrow(eyebrow, self)
        # AlignLeft is logical leading; Qt mirrors it to the right in RTL.
        left.addWidget(self.eyebrow_widget, 0, Qt.AlignmentFlag.AlignLeft)

        self.headline_widget = _AccentHeadline(title_prefix, accent_word, self)
        left.addWidget(self.headline_widget)

        self.subtitle_label: QLabel | None = None
        if subtitle:
            sub = QLabel(subtitle, self)
            sub.setTextFormat(Qt.TextFormat.PlainText)
            sub.setFont(QtFonts.body_md())
            ThemeManager.mute(sub)
            sub.setWordWrap(True)
            left.addWidget(sub)
            self.subtitle_label = sub

        root.addLayout(left, 1)

        right = QHBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(10)
        right.setAlignment((Qt.AlignmentFlag.AlignLeft if self.isRightToLeft() else Qt.AlignmentFlag.AlignRight) | Qt.AlignmentFlag.AlignVCenter)

        self.cta_button: NeoButton | None = None
        if right_stats:
            for stat_label, stat_val, stat_bg in right_stats:
                chip = NeoCard(
                    self,
                    bg=stat_bg,
                    padding=(12, 8),
                    shadow_offset=CONTROL_SHADOW_OFFSET,
                )
                chip_layout = QVBoxLayout(chip)
                chip_layout.setContentsMargins(0, 0, 0, 0)
                chip_layout.setSpacing(2)
                lbl_top = QLabel(stat_label, chip)
                lbl_top.setFont(QtFonts.label_eyebrow())
                lbl_val = QLabel(stat_val, chip)
                lbl_val.setFont(QtFonts.mono_md())
                if stat_bg == PRIMARY_YELLOW:
                    lbl_top.setStyleSheet(f"color: {INK};")
                    lbl_val.setStyleSheet(f"color: {INK};")
                chip_layout.addWidget(lbl_top)
                chip_layout.addWidget(lbl_val)
                right.addWidget(chip)

        if right_badge_text:
            right.addWidget(NeoBadge(right_badge_text, self, variant="white", padx=10, pady=5))

        if cta_text:
            self.cta_button = NeoButton(
                cta_text,
                self,
                command=cta_command,
                variant="primary",
                shadow_offset=4,
                padx=16,
                pady=8,
            )
            right.addWidget(self.cta_button)

        root.addLayout(right, 0)
        self._root = root
        self._right = right

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        font = QtFonts.headline_lg() if self.width() < 680 else QtFonts.display_lg()
        self.headline_widget.setFont(font)
        if not self._right.isEmpty():
            needed = self.headline_widget.sizeHint().width() + self._root.spacing() + self._right.sizeHint().width()
            self._root.setDirection(
                QBoxLayout.Direction.TopToBottom if self.width() < needed else QBoxLayout.Direction.LeftToRight
            )

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        super().paintEvent(event)
        painter = QPainter(self)
        painter.fillRect(0, self.height() - BORDER_WIDTH, self.width(), BORDER_WIDTH, QColor(ThemePalette.colors().ink))
        painter.end()
