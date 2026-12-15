"""QuestCard — Neo-Brutalist Grid & List quest card (<= 14 child widgets per card)."""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from src.ui_qt.components.badge import NeoBadge
from src.ui_qt.components.button import NeoButton
from src.ui_qt.components.neo_card import NeoCard
from src.ui_qt.components.progress import NeoProgressBar
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import (
    difficulty_badge_variant,
    format_editorial_date,
    format_xp,
)
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import (
    BADGE_STYLES,
    BORDER_WIDTH,
    CARD_BG,
    ERROR_RED,
    INK,
    MUTED_INK,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SUCCESS_BG,
    SUCCESS_GREEN,
)


class _BadgeStrip(QWidget):
    """Paints multiple 2px-bordered Stitch badges in a single leaf QWidget."""

    GAP: int = 6
    PAD_X: int = 7
    PAD_Y: int = 2

    def __init__(
        self,
        badges: list[tuple[str, str]],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._badges: list[tuple[str, str]] = [(t.upper(), v) for t, v in badges]
        self.setFont(QtFonts.mono_sm())
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        h = fm.height() + 2 * self.PAD_Y + 2 * BORDER_WIDTH
        total_w = 0
        for idx, (text, _var) in enumerate(self._badges):
            if idx > 0:
                total_w += self.GAP
            total_w += fm.horizontalAdvance(text) + 2 * self.PAD_X + 2 * BORDER_WIDTH + 2
        return QSize(max(20, total_w), max(20, h))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setFont(self.font())
        fm = QFontMetrics(self.font())
        bh = min(self.height(), fm.height() + 2 * self.PAD_Y + 2 * BORDER_WIDTH)
        y = (self.height() - bh) // 2
        x = 0

        for text, variant in self._badges:
            bg, fg = BADGE_STYLES.get(variant, BADGE_STYLES["neutral"])
            bw = fm.horizontalAdvance(text) + 2 * self.PAD_X + 2 * BORDER_WIDTH + 2
            rect = QRect(x, y, bw, bh)
            inner = paint_neo_box(painter, rect, bg, shadow=0, border_width=BORDER_WIDTH)
            painter.setPen(QColor(fg))
            painter.drawText(inner, Qt.AlignmentFlag.AlignCenter, text)
            x += bw + self.GAP

        painter.end()


class _ProgressMetaRow(QWidget):
    """Single painted row displaying left progress caption and right due/meta text."""

    def __init__(
        self,
        left_text: str,
        right_text: str,
        right_urgent: bool,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._left = left_text.upper()
        self._right = right_text.upper()
        self._right_color = QColor(ERROR_RED if right_urgent else MUTED_INK)
        self.setFont(QtFonts.mono_sm())
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        return QSize(120, fm.height() + 2)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setFont(self.font())
        rect = self.rect()
        if self._left:
            painter.setPen(QColor(INK))
            painter.drawText(rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._left)
        if self._right:
            painter.setPen(self._right_color)
            painter.drawText(rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, self._right)
        painter.end()


class _InkRule(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(BORDER_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(INK))
        painter.end()


class _ClickableTitle(QLabel):
    def __init__(
        self,
        text: str,
        on_open: Callable[[], None] | None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(text, parent)
        self._on_open = on_open
        self.setFont(QtFonts.headline_sm())
        self.setWordWrap(True)
        if on_open is not None:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._on_open is not None and event.button() == Qt.MouseButton.LeftButton:
            play_ui_sound("click")
            self._on_open()
            return
        super().mousePressEvent(event)


class QuestCard(NeoCard):
    """Tactical quest card matching Stitch Grid and List layouts (<= 14 child widgets)."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        title: str,
        category: str,
        difficulty: str,
        xp_value: int,
        status_label: str = "ACTIVE",
        status_variant: str = "blue",
        quest_type_label: str | None = None,
        description: str = "",
        meta_text: str = "",
        meta_urgent: bool = False,
        subtask_summary: str = "",
        progress_percentage: float | None = None,
        progress_label: str = "",
        progress_fill_color: str | None = None,
        completed_surface: bool = False,
        archived_surface: bool = False,
        layout_mode: str = "grid",
        actions: list[tuple[str, str, Callable[[], None], bool]] | None = None,
        on_open: Callable[[], None] | None = None,
        wraplength: int = 380,
        estimated_width: int | None = None,
        parent_bg: str | None = None,
    ) -> None:
        del wraplength, estimated_width, parent_bg  # Unused in Qt (native word-wrap & transparency)
        if completed_surface:
            surface_bg = SUCCESS_BG
        elif archived_surface:
            surface_bg = SECONDARY_BG
        else:
            surface_bg = CARD_BG

        pad = (16, 12) if layout_mode == "list" else 16
        super().__init__(parent, bg=surface_bg, padding=pad)
        self._on_open = on_open
        self.action_buttons: list[NeoButton] = []

        if layout_mode == "list":
            self._build_list_layout(
                title=title,
                category=category,
                difficulty=difficulty,
                xp_value=xp_value,
                status_label=status_label,
                status_variant=status_variant,
                quest_type_label=quest_type_label,
                meta_text=meta_text,
                meta_urgent=meta_urgent,
                subtask_summary=subtask_summary,
                progress_percentage=progress_percentage,
                progress_fill_color=progress_fill_color,
                completed_surface=completed_surface,
                actions=actions,
                on_open=on_open,
            )
        else:
            self._build_grid_layout(
                title=title,
                category=category,
                difficulty=difficulty,
                xp_value=xp_value,
                status_label=status_label,
                status_variant=status_variant,
                quest_type_label=quest_type_label,
                description=description,
                meta_text=meta_text,
                meta_urgent=meta_urgent,
                subtask_summary=subtask_summary,
                progress_percentage=progress_percentage,
                progress_label=progress_label,
                progress_fill_color=progress_fill_color,
                completed_surface=completed_surface,
                actions=actions,
                on_open=on_open,
            )

    def _build_grid_layout(
        self,
        *,
        title: str,
        category: str,
        difficulty: str,
        xp_value: int,
        status_label: str,
        status_variant: str,
        quest_type_label: str | None,
        description: str,
        meta_text: str,
        meta_urgent: bool,
        subtask_summary: str,
        progress_percentage: float | None,
        progress_label: str,
        progress_fill_color: str | None,
        completed_surface: bool,
        actions: list[tuple[str, str, Callable[[], None], bool]] | None,
        on_open: Callable[[], None] | None,
    ) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        # 1. Top Badge Row: [DIFFICULTY] [CATEGORY] [OPTIONAL TYPE] ... [+XX XP]
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 2)
        top_row.setSpacing(6)

        diff_var = "white" if completed_surface else difficulty_badge_variant(difficulty)
        cat_var = "white" if completed_surface else "neutral"
        left_tags: list[tuple[str, str]] = [(difficulty, diff_var), (category, cat_var)]
        if quest_type_label:
            type_var = "ink" if quest_type_label.upper() == "DAILY" else "white"
            left_tags.append((quest_type_label, type_var))
        top_row.addWidget(_BadgeStrip(left_tags, self))
        top_row.addStretch(1)

        xp_var = "white" if completed_surface else "yellow"
        top_row.addWidget(NeoBadge(format_xp(xp_value, signed=True), self, variant=xp_var))
        root.addLayout(top_row)

        # 2. Title & Optional Description
        self.title_label = _ClickableTitle(title, on_open, self)
        root.addWidget(self.title_label)

        desc_copy = description.strip() if description and description.strip() else ""
        if desc_copy:
            if len(desc_copy) > 130:
                desc_copy = desc_copy[:127] + "..."
            desc_lbl = QLabel(desc_copy, self)
            desc_lbl.setFont(QtFonts.body_md())
            desc_lbl.setProperty("role", "muted")
            desc_lbl.setWordWrap(True)
            root.addWidget(desc_lbl)

        root.addStretch(1)

        # 3. Progress / Deadline Strip
        if progress_percentage is not None or meta_text:
            left_caption = (
                progress_label
                if progress_label
                else (
                    f"PROGRESS: {int(round(progress_percentage))}%"
                    if progress_percentage is not None
                    else ""
                )
            )
            root.addWidget(_ProgressMetaRow(left_caption, meta_text, meta_urgent, self))
            if progress_percentage is not None:
                bar_fill = (
                    progress_fill_color
                    if progress_fill_color is not None
                    else (
                        SUCCESS_GREEN
                        if completed_surface
                        else (ERROR_RED if meta_urgent else PRIMARY_YELLOW)
                    )
                )
                track_bg = CARD_BG if completed_surface else SECONDARY_BG
                root.addWidget(
                    NeoProgressBar(
                        self,
                        percentage=progress_percentage,
                        height=10,
                        fill_color=bar_fill,
                        track_color=track_bg,
                    )
                )

        # 4. Divider + Footer (Status/Subtasks + Action Buttons)
        root.addWidget(_InkRule(self))

        status_row = QHBoxLayout()
        status_row.setContentsMargins(0, 2, 0, 0)
        status_row.setSpacing(8)
        status_row.addWidget(NeoBadge(status_label, self, variant=status_variant))
        if subtask_summary:
            sub_lbl = QLabel(subtask_summary.upper(), self)
            sub_lbl.setFont(QtFonts.mono_sm())
            status_row.addWidget(sub_lbl)
        status_row.addStretch(1)

        if actions and len(actions) <= 2 and not subtask_summary:
            # Inline buttons when compact (matches Stitch Grid card footer)
            for btn_text, btn_variant, callback, is_enabled in actions:
                btn = NeoButton(
                    btn_text,
                    self,
                    command=callback,
                    variant=btn_variant,
                    padx=9,
                    pady=4,
                    enabled=is_enabled,
                )
                self.action_buttons.append(btn)
                status_row.addWidget(btn)
            root.addLayout(status_row)
        else:
            root.addLayout(status_row)
            if actions:
                btn_row = QHBoxLayout()
                btn_row.setContentsMargins(0, 2, 0, 0)
                btn_row.setSpacing(6)
                for btn_text, btn_variant, callback, is_enabled in actions:
                    btn = NeoButton(
                        btn_text,
                        self,
                        command=callback,
                        variant=btn_variant,
                        padx=9,
                        pady=4,
                        enabled=is_enabled,
                    )
                    self.action_buttons.append(btn)
                    btn_row.addWidget(btn)
                btn_row.addStretch(1)
                root.addLayout(btn_row)

    def _build_list_layout(
        self,
        *,
        title: str,
        category: str,
        difficulty: str,
        xp_value: int,
        status_label: str,
        status_variant: str,
        quest_type_label: str | None,
        meta_text: str,
        meta_urgent: bool,
        subtask_summary: str,
        progress_percentage: float | None,
        progress_fill_color: str | None,
        completed_surface: bool,
        actions: list[tuple[str, str, Callable[[], None], bool]] | None,
        on_open: Callable[[], None] | None,
    ) -> None:
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)

        left = QVBoxLayout()
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(4)

        badges_row = QHBoxLayout()
        badges_row.setContentsMargins(0, 0, 0, 0)
        badges_row.setSpacing(6)

        diff_var = "white" if completed_surface else difficulty_badge_variant(difficulty)
        cat_var = "white" if completed_surface else "neutral"
        tags: list[tuple[str, str]] = [
            (status_label, status_variant),
            (difficulty, diff_var),
            (category, cat_var),
        ]
        if quest_type_label:
            tags.append((quest_type_label, "ink" if quest_type_label.upper() == "DAILY" else "white"))
        badges_row.addWidget(_BadgeStrip(tags, self))

        meta_parts: list[str] = []
        if subtask_summary:
            meta_parts.append(subtask_summary.upper())
        if meta_text:
            meta_parts.append(meta_text.upper())
        if meta_parts:
            meta_lbl = QLabel(" · ".join(meta_parts), self)
            meta_lbl.setFont(QtFonts.mono_sm())
            if meta_urgent:
                meta_lbl.setStyleSheet(f"color: {ERROR_RED}; background: transparent;")
            else:
                meta_lbl.setProperty("role", "muted")
            badges_row.addWidget(meta_lbl)
        badges_row.addStretch(1)
        left.addLayout(badges_row)

        self.title_label = _ClickableTitle(title, on_open, self)
        left.addWidget(self.title_label)

        if progress_percentage is not None:
            bar_fill = (
                progress_fill_color
                if progress_fill_color is not None
                else (
                    SUCCESS_GREEN
                    if completed_surface
                    else (ERROR_RED if meta_urgent else PRIMARY_YELLOW)
                )
            )
            left.addWidget(
                NeoProgressBar(
                    self,
                    percentage=progress_percentage,
                    height=8,
                    fill_color=bar_fill,
                    track_color=CARD_BG if completed_surface else SECONDARY_BG,
                )
            )

        row.addLayout(left, 1)

        right = QHBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(6)
        right.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        if actions:
            for btn_text, btn_variant, callback, is_enabled in actions:
                btn = NeoButton(
                    btn_text,
                    self,
                    command=callback,
                    variant=btn_variant,
                    padx=8,
                    pady=3,
                    enabled=is_enabled,
                )
                self.action_buttons.append(btn)
                right.addWidget(btn)

        xp_var = "white" if completed_surface else "yellow"
        right.addWidget(NeoBadge(format_xp(xp_value, signed=True), self, variant=xp_var))
        row.addLayout(right, 0)

    @staticmethod
    def created_meta(created_at: str) -> str:
        """Format creation date metadata for card footer."""
        return f"CREATED {format_editorial_date(created_at)}"

    @staticmethod
    def completed_meta(completed_at: str) -> str:
        """Format completion date metadata for card footer."""
        return f"DONE {format_editorial_date(completed_at)}"
