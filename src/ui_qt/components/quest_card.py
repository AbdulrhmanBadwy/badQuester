"""QuestCard — Neo-Brutalist Grid & List quest card (<= 14 child widgets per card)."""

from __future__ import annotations

from html import escape
import re
from typing import Callable

from src.ui_qt.theme.style import ThemeStyle
from src.ui_shared.palette import ThemePalette
from src.ui_qt.theme.manager import ThemeManager
from src.ui_shared.palette import DARK, ThemePalette
from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFontMetrics, QMouseEvent, QPainter, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from src.ui_qt.components.badge import NeoBadge
from src.ui_qt.components.button import NeoButton
from src.ui_qt.components.flow_layout import NeoFlowLayout
from src.ui_qt.components.neo_card import NeoCard
from src.ui_qt.components.progress import NeoProgressBar
from src.ui_qt.painting import paint_neo_box
from src.ui_qt.painting.text import draw_text, text_height, text_width
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import (
    difficulty_badge_variant,
    format_editorial_date,
    format_xp,
)
from src.ui_shared.sound import play_ui_sound
from src.ui_shared import i18n
from src.ui_shared.tokens import (
    BADGE_STYLES,
    BORDER_WIDTH,
    CARD_BG,
    CONTROL_SHADOW_OFFSET,
    ERROR_BG,
    ERROR_RED,
    INK,
    MUTED_INK,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SUCCESS_BG,
    SUCCESS_GREEN,
)


CardAction = tuple[str, str, Callable[[], None], bool] | tuple[str, str, Callable[[], None], bool, str | None]


class _BadgeStrip(QWidget):
    """Paints multiple 2px-bordered Stitch badges in a single leaf QWidget, wrapping when narrow."""

    GAP: int = 6
    ROW_GAP: int = 4
    PAD_X: int = 7
    PAD_Y: int = 2

    def __init__(
        self,
        badges: list[tuple[str, str]],
        parent: QWidget | None = None,
    ) -> None:
        self._badge_metrics_cache: tuple[list[tuple[str, str, int]], int, int, int] | None = None
        self._hfw_cache: dict[int, int] = {}
        super().__init__(parent)
        self._badges: list[tuple[str, str]] = [(i18n.quests.text(t), v) for t, v in badges]
        self.setAccessibleName(" · ".join(t for t, _v in self._badges))
        self.setFont(QtFonts.content("mono_sm"))
        self._badge_metrics()
        sp = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sp.setHeightForWidth(True)
        self.setSizePolicy(sp)

    def _compute_badge_metrics(self) -> tuple[list[tuple[str, str, int]], int, int, int]:
        fm = QFontMetrics(self.font())
        ink_h = max((text_height(self.font(), text) for text, _ in self._badges), default=fm.height())
        row_h = max(20, ink_h + 2 * self.PAD_Y + 2 * BORDER_WIDTH)
        items: list[tuple[str, str, int]] = []
        total_w = 0
        widest_w = 20
        for text, variant in self._badges:
            bw = text_width(self.font(), text) + 2 * self.PAD_X + 2 * BORDER_WIDTH + 2
            items.append((text, variant, bw))
            total_w += bw
            widest_w = max(widest_w, bw)
        if items:
            total_w += self.GAP * (len(items) - 1)
        return items, row_h, max(20, total_w), widest_w

    def _badge_metrics(self) -> tuple[list[tuple[str, str, int]], int, int, int]:
        if self._badge_metrics_cache is None:
            self._badge_metrics_cache = self._compute_badge_metrics()
        return self._badge_metrics_cache

    def _invalidate_badge_metrics(self) -> None:
        self._badge_metrics_cache = None
        self._hfw_cache.clear()
        if hasattr(self, "_badges"):
            self._badge_metrics()

    def _current_badge_metrics(self) -> tuple[list[tuple[str, str, int]], int, int, int]:
        if self._badge_metrics_cache is None:
            return self._badge_metrics()
        return self._badge_metrics_cache

    def set_badges(self, badges: list[tuple[str, str]]) -> None:
        normalized = [(i18n.quests.text(text), variant) for text, variant in badges]
        if normalized == self._badges:
            return
        self._badges = normalized
        self.setAccessibleName(" · ".join(t for t, _v in normalized))
        self._invalidate_badge_metrics()
        self.updateGeometry()
        self.update()

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:
            self._invalidate_badge_metrics()
            self.updateGeometry()

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        key = max(1, int(width))
        cached = self._hfw_cache.get(key)
        if cached is not None:
            return cached
        items, row_h, _total_w, _widest_w = self._current_badge_metrics()
        if not items:
            self._hfw_cache[key] = row_h
            return row_h
        max_w = key
        x = 0
        rows = 1
        for _text, _variant, bw in items:
            if x > 0 and x + bw > max_w:
                rows += 1
                x = 0
            x += bw + self.GAP
        height = rows * row_h + (rows - 1) * self.ROW_GAP
        self._hfw_cache[key] = height
        return height

    def sizeHint(self) -> QSize:  # noqa: N802
        _items, row_h, total_w, _widest_w = self._current_badge_metrics()
        return QSize(max(20, total_w), row_h)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        _items, row_h, _total_w, widest = self._current_badge_metrics()
        return QSize(max(20, widest), row_h)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        items, row_h, _total_w, _widest_w = self._current_badge_metrics()
        if not items:
            return
        painter = QPainter(self)
        painter.setFont(self.font())
        max_w = max(1, self.width())
        x = 0
        y = 0

        for text, variant, bw in items:
            if x > 0 and x + bw > max_w:
                x = 0
                y += row_h + self.ROW_GAP
            bg, fg = ThemePalette.badge(variant)
            rect = QRect(max_w - x - bw if self.isRightToLeft() else x, y, bw, row_h)
            inner = paint_neo_box(painter, rect, QColor(bg), shadow=0, border_width=BORDER_WIDTH)
            painter.setPen(QColor(fg))
            draw_text(painter, inner, Qt.AlignmentFlag.AlignCenter, text)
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
        self._left = i18n.quests.text(left_text)
        self._right = right_text
        self.setAccessibleName(" · ".join(t for t in (self._left, self._right) if t))
        self._right_urgent = right_urgent
        self.setFont(QtFonts.content("mono_sm"))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        return QSize(120, max(text_height(self.font(), self._left), text_height(self.font(), self._right), fm.height()) + 2)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        fm = QFontMetrics(self.font())
        return QSize(60, self.sizeHint().height())

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.setFont(self.font())
        fm = QFontMetrics(self.font())
        rect = self.rect()
        gap = 8
        right_w = min(fm.horizontalAdvance(self._right), rect.width() // 2) if self._right else 0
        left_max = max(0, rect.width() - (right_w + gap if self._right else 0))

        if self._left and left_max > 12:
            left_txt = fm.elidedText(self._left, Qt.TextElideMode.ElideRight, left_max)
            painter.setPen(QColor(ThemePalette.colors().ink))
            draw_text(painter,
                QRect(rect.right() - left_max + 1 if self.isRightToLeft() else rect.x(), rect.y(), left_max, rect.height()),
                Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignRight if self.isRightToLeft() else Qt.AlignmentFlag.AlignLeft),
                left_txt,
            )
        if self._right:
            right_txt = fm.elidedText(self._right, Qt.TextElideMode.ElideRight, right_w)
            colors = ThemePalette.colors()
            painter.setPen(QColor(colors.red if self._right_urgent else colors.muted))
            draw_text(painter, rect, Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignLeft if self.isRightToLeft() else Qt.AlignmentFlag.AlignRight), right_txt)
        painter.end()


class _InkRule(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(BORDER_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(ThemePalette.colors().ink))
        painter.end()


class QuestTitle(QLabel):
    """Wrap normal text and elide only tokens that cannot fit the available width."""

    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self._full_title = text
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setAccessibleName(text)
        self.setWordWrap(True)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        width = max(1, self.contentsRect().width() - 2)
        metrics = self.fontMetrics()
        text = re.sub(
            r"\S+", lambda m: metrics.elidedText(m[0], Qt.TextElideMode.ElideMiddle, width),
            self._full_title,
        )
        if text != self.text():
            self.setText(text)
            self.setToolTip(f"<p>{escape(self._full_title)}</p>" if text != self._full_title else "")


class ClickableTitle(QuestTitle):
    def __init__(
        self,
        text: str,
        on_open: Callable[[], None] | None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(text, parent)
        self._on_open = on_open
        self.setFont(QtFonts.content("headline_sm"))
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
        actions: list[CardAction] | None = None,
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
        elif status_variant == "error_solid":
            surface_bg = ERROR_BG
        else:
            surface_bg = CARD_BG

        pad = (16, 12) if layout_mode == "list" else 16
        super().__init__(parent, bg=surface_bg, padding=pad,
                         dark_bg=DARK.card if surface_bg == ERROR_BG else None,
                         dark_border=DARK.red if surface_bg == ERROR_BG else None)
        self._white_accents = surface_bg in (SUCCESS_BG, ERROR_BG)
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
        actions: list[CardAction] | None,
        on_open: Callable[[], None] | None,
    ) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        # 1. Top Badge Row: [DIFFICULTY] [CATEGORY] [OPTIONAL TYPE] ... [+XX XP]
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 2)
        top_row.setSpacing(6)

        diff_var = "white" if self._white_accents else difficulty_badge_variant(difficulty)
        cat_var = "white" if self._white_accents else "neutral"
        left_tags: list[tuple[str, str]] = [(difficulty, diff_var), (category, cat_var)]
        if quest_type_label:
            type_var = "ink" if quest_type_label.upper() == "DAILY" else "white"
            left_tags.append((quest_type_label, type_var))
        top_row.addWidget(_BadgeStrip(left_tags, self), 1)

        xp_var = "white" if self._white_accents else "yellow"
        top_row.addWidget(
            NeoBadge(format_xp(xp_value, signed=True), self, variant=xp_var),
            0,
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight,
        )
        root.addLayout(top_row)

        # 2. Title & Optional Description
        self.title_label = ClickableTitle(title, on_open, self)
        root.addWidget(self.title_label)

        desc_copy = description.strip() if description and description.strip() else ""
        if desc_copy:
            if len(desc_copy) > 130:
                desc_copy = desc_copy[:127] + "..."
            desc_lbl = QLabel(desc_copy, self)
            desc_lbl.setFont(QtFonts.body_md())
            ThemeManager.mute(desc_lbl)
            desc_lbl.setWordWrap(True)
            root.addWidget(desc_lbl)

        root.addStretch(1)

        # 3. Progress / Deadline Strip
        if progress_percentage is not None or meta_text:
            left_caption = (
                progress_label
                if progress_label
                else (
                    i18n.quests.template("card_progress", int(round(progress_percentage)))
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
                track_bg = CARD_BG if self._white_accents else SECONDARY_BG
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
        status_row.addWidget(NeoBadge(i18n.quests.text(status_label), self, variant=status_variant))
        if subtask_summary:
            sub_lbl = QLabel(subtask_summary.upper(), self)
            sub_lbl.setFont(QtFonts.content("mono_sm"))
            sub_lbl.setWordWrap(True)
            status_row.addWidget(sub_lbl, 1)
        else:
            status_row.addStretch(1)

        if actions and len(actions) <= 2 and not subtask_summary:
            # Inline buttons when compact (matches Stitch Grid card footer)
            for action in actions:
                status_row.addWidget(self._action_button(action))
            root.addLayout(status_row)
        else:
            root.addLayout(status_row)
            if actions:
                btn_row = NeoFlowLayout(h_spacing=6, v_spacing=6, margins=(0, 2, 0, 0))
                for action in actions:
                    btn_row.addWidget(self._action_button(action))
                root.addLayout(btn_row)

    def _action_button(
        self, action: CardAction, *, compact: bool = False
    ) -> NeoButton:
        text, variant, callback, enabled = action[:4]
        btn = NeoButton(
            i18n.quests.text(text),
            self,
            command=callback,
            click_sound=action[4] if len(action) == 5 else "click",
            variant=variant,
            shadow_offset=4 if text == "COMPLETE" else CONTROL_SHADOW_OFFSET,
            padx=8 if compact else 9,
            pady=3 if compact else 4,
            enabled=enabled,
        )
        self.action_buttons.append(btn)
        btn.setObjectName("quest_action_" + text.lower().replace(" ->", "").replace(" ", "_"))
        btn.setAccessibleName(i18n.quests.text(text))
        return btn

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
        actions: list[CardAction] | None,
        on_open: Callable[[], None] | None,
    ) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(6)

        # Row 1: Responsive badge strip on left, +XX XP badge pinned top-right
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)

        diff_var = "white" if self._white_accents else difficulty_badge_variant(difficulty)
        cat_var = "white" if self._white_accents else "neutral"
        tags: list[tuple[str, str]] = [
            (status_label, status_variant),
            (difficulty, diff_var),
            (category, cat_var),
        ]
        if quest_type_label:
            tags.append((quest_type_label, "ink" if quest_type_label.upper() == "DAILY" else "white"))
        top_row.addWidget(_BadgeStrip(tags, self), 1)

        xp_var = "white" if self._white_accents else "yellow"
        top_row.addWidget(
            NeoBadge(format_xp(xp_value, signed=True), self, variant=xp_var),
            0,
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight,
        )
        root.addLayout(top_row)

        # Row 2: Title + optional metadata caption
        self.title_label = ClickableTitle(title, on_open, self)
        root.addWidget(self.title_label)

        meta_parts: list[str] = []
        if subtask_summary:
            meta_parts.append(subtask_summary.upper())
        if meta_text:
            meta_parts.append(meta_text.upper())
        if meta_parts:
            meta_lbl = QLabel(" · ".join(meta_parts), self)
            meta_lbl.setFont(QtFonts.content("mono_sm"))
            meta_lbl.setWordWrap(True)
            if meta_urgent:
                ThemeStyle(meta_lbl, lambda c: f"color: {c.red}; background: transparent;")
            else:
                ThemeManager.mute(meta_lbl)
            root.addWidget(meta_lbl)

        # Optional Row 3: Slim progress bar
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
            root.addWidget(
                NeoProgressBar(
                    self,
                    percentage=progress_percentage,
                    height=8,
                    fill_color=bar_fill,
                    track_color=CARD_BG if self._white_accents else SECONDARY_BG,
                )
            )

        # Row 4: Wrapping Neo-Brutalist action strip (zero horizontal overflow down to 820px)
        if actions:
            btn_row = NeoFlowLayout(h_spacing=6, v_spacing=6, margins=(0, 2, 0, 0))
            for action in actions:
                btn_row.addWidget(self._action_button(action, compact=True))
            root.addLayout(btn_row)

    @staticmethod
    def created_meta(created_at: str) -> str:
        """Format creation date metadata for card footer."""
        return i18n.quests.template("created", format_editorial_date(created_at))

    @staticmethod
    def completed_meta(completed_at: str) -> str:
        """Format completion date metadata for card footer."""
        return i18n.quests.template("completed", format_editorial_date(completed_at))
