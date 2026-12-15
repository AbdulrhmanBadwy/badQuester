"""Screen 06 — Achievements (PySide6) matching Google Stitch `06-achievements.html`."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from src.services.achievement_service import AchievementStatus
from src.ui_qt.components import (
    NeoBadge,
    NeoButton,
    NeoCard,
    NeoEyebrow,
    NeoPageHeader,
    NeoProgressBar,
)
from src.ui_qt.painting import draw_achievement_icon, paint_neo_box
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import format_editorial_date, format_xp
from src.ui_shared.layout import achievements_columns
from src.ui_shared.tokens import (
    BORDER_WIDTH,
    CARD_BG,
    INK,
    MUTED_INK,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    SECONDARY_BLUE,
)

if TYPE_CHECKING:
    from src.ui_qt.app import QtBadQuesterApp


class _AchievementIconBox(QWidget):
    """Single painted 44x44 Neo-Brutalist badge icon tile (0 child widgets)."""

    def __init__(
        self,
        icon_kind: str,
        bg_color: str,
        stroke_color: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._icon_kind = icon_kind
        self._bg = bg_color
        self._stroke = stroke_color
        self.setFixedSize(44, 44)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(44, 44)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        inner = paint_neo_box(painter, self.rect(), self._bg, shadow=0, border_width=BORDER_WIDTH)
        icon_rect = QRect(
            inner.x() + (inner.width() - 24) // 2,
            inner.y() + (inner.height() - 24) // 2,
            24,
            24,
        )
        draw_achievement_icon(painter, icon_rect, self._icon_kind, self._stroke)
        painter.end()


class _InkRule(QWidget):
    """Crisp 2px horizontal ink divider (single leaf widget)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(BORDER_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(INK))
        painter.end()


class AchievementsScreen(BaseScreen):
    """Displays unlocked milestone badges, bonus XP earned, and locked target progress."""

    SCREEN_KEY: str = "achievements"

    def __init__(self, app: QtBadQuesterApp, parent: QWidget | None = None) -> None:
        super().__init__(app, parent, padding=28)
        self._cols: int = 3
        self.unlocked_cards: list[NeoCard] = []
        self.locked_cards: list[NeoCard] = []

    @property
    def current_cols(self) -> int:
        return self._cols

    def _on_viewport_resize(self, width: int) -> None:
        new_cols = achievements_columns(width)
        if new_cols != self._cols:
            self._cols = new_cols
            self.refresh(viewport_width=width)
            self.app.mark_screen_clean(self.SCREEN_KEY)

    def cache_key(self, **_context: object) -> tuple[object, ...]:
        return (achievements_columns(self.scroll.viewport_width()),)

    def on_show(self, **_context: object) -> None:
        self._cols = achievements_columns(self.scroll.viewport_width())
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self, *, viewport_width: int | None = None) -> None:
        self.scroll.clear_content()
        self.unlocked_cards.clear()
        self.locked_cards.clear()

        container = self.scroll.content
        layout = self.scroll.content_layout
        layout.setSpacing(20)

        effective_width = (
            viewport_width if viewport_width is not None else self.scroll.viewport_width()
        )
        cols = achievements_columns(effective_width)
        self._cols = cols

        ach = self.app.achievement_service.get_achievement_summary()

        # 1. Stitch Header Banner + Top-Right UNLOCKED & BONUS XP Stat Chips
        layout.addWidget(
            NeoPageHeader(
                eyebrow="MILESTONE ARCHIVE",
                title_prefix="YOUR",
                accent_word="ACHIEVEMENTS",
                subtitle=(
                    "Unlock tactical badges for streak discipline, deadline execution, "
                    "hard missions, and total XP milestones."
                ),
                right_stats=[
                    ("UNLOCKED", f"{ach.unlocked_count} / {ach.total_count}", CARD_BG),
                    ("BONUS XP", format_xp(ach.bonus_xp_earned, signed=True), PRIMARY_YELLOW),
                ],
                parent=container,
            )
        )

        # 2. Section 1: UNLOCKED BADGES
        layout.addWidget(
            NeoEyebrow(
                f"UNLOCKED BADGES ({len(ach.unlocked_badges)} SHOWN)",
                parent=container,
                square_color=PRIMARY_YELLOW,
            ),
            0,
            Qt.AlignmentFlag.AlignLeft,
        )

        if not ach.unlocked_badges:
            empty_card = NeoCard(container, bg=CARD_BG, padding=22)
            ec_layout = QVBoxLayout(empty_card)
            ec_layout.setContentsMargins(0, 0, 0, 0)
            ec_layout.setSpacing(8)

            empty_title = QLabel("NO BADGES UNLOCKED YET", empty_card)
            empty_title.setFont(QtFonts.headline_sm())
            ec_layout.addWidget(empty_title)

            empty_desc = QLabel(
                "Complete missions, check off subtasks, hit your deadlines, and maintain "
                "consecutive streak days to claim your first milestone badge and bonus XP.",
                empty_card,
            )
            empty_desc.setFont(QtFonts.body_md())
            empty_desc.setProperty("role", "muted")
            empty_desc.setWordWrap(True)
            ec_layout.addWidget(empty_desc)

            open_btn = NeoButton(
                "OPEN MY QUESTS ->",
                empty_card,
                command=lambda: self.app.navigate("quests"),
                variant="primary",
            )
            ec_layout.addSpacing(4)
            ec_layout.addWidget(open_btn, 0, Qt.AlignmentFlag.AlignLeft)
            layout.addWidget(empty_card)
        else:
            unlocked_grid = QGridLayout()
            unlocked_grid.setContentsMargins(0, 0, 0, 6)
            unlocked_grid.setHorizontalSpacing(14)
            unlocked_grid.setVerticalSpacing(14)
            for c in range(cols):
                unlocked_grid.setColumnStretch(c, 1)
            for idx, status in enumerate(ach.unlocked_badges):
                r, c = divmod(idx, cols)
                card = self._build_unlocked_card(container, status, idx)
                self.unlocked_cards.append(card)
                unlocked_grid.addWidget(card, r, c)
            layout.addLayout(unlocked_grid)

        # 3. Section 2: LOCKED TARGETS (IN PROGRESS)
        layout.addWidget(
            NeoEyebrow(
                f"LOCKED TARGETS ({len(ach.locked_targets)} IN PROGRESS)",
                parent=container,
                square_color=INK,
            ),
            0,
            Qt.AlignmentFlag.AlignLeft,
        )

        if not ach.locked_targets:
            all_done = NeoCard(container, bg=PRIMARY_YELLOW, padding=22)
            ad_layout = QVBoxLayout(all_done)
            ad_layout.setContentsMargins(0, 0, 0, 0)
            done_lbl = QLabel(
                "ALL 12 MILESTONE BADGES UNLOCKED — MAXIMUM COMMAND RANK ACHIEVED.",
                all_done,
            )
            done_lbl.setFont(QtFonts.headline_sm())
            done_lbl.setWordWrap(True)
            ad_layout.addWidget(done_lbl)
            layout.addWidget(all_done)
        else:
            locked_grid = QGridLayout()
            locked_grid.setContentsMargins(0, 0, 0, 0)
            locked_grid.setHorizontalSpacing(14)
            locked_grid.setVerticalSpacing(14)
            for c in range(cols):
                locked_grid.setColumnStretch(c, 1)
            for idx, status in enumerate(ach.locked_targets):
                r, c = divmod(idx, cols)
                card = self._build_locked_card(container, status)
                self.locked_cards.append(card)
                locked_grid.addWidget(card, r, c)
            layout.addLayout(locked_grid)

        layout.addStretch(1)
        self.app.mark_screen_clean(self.SCREEN_KEY)

    @staticmethod
    def _build_unlocked_card(parent: QWidget, status: AchievementStatus, index: int) -> NeoCard:
        """Build an unlocked badge card (7 leaf child widgets, <= 10 budget)."""
        defn = status.definition
        card = NeoCard(parent, bg=CARD_BG, padding=18)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(10)

        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 2)
        colors = ((PRIMARY_YELLOW, INK), (INK, PRIMARY_YELLOW), (SECONDARY_BLUE, CARD_BG))
        hdr.addWidget(_AchievementIconBox(defn.icon_kind, *colors[index % len(colors)], card))
        hdr.addStretch(1)
        hdr.addWidget(NeoBadge("UNLOCKED", card, variant="success"), 0, Qt.AlignmentFlag.AlignTop)
        card_layout.addLayout(hdr)

        title_lbl = QLabel(defn.title, card)
        title_lbl.setFont(QtFonts.headline_sm())
        title_lbl.setWordWrap(True)
        card_layout.addWidget(title_lbl)

        desc_lbl = QLabel(defn.description, card)
        desc_lbl.setFont(QtFonts.body_md())
        desc_lbl.setProperty("role", "muted")
        desc_lbl.setWordWrap(True)
        card_layout.addWidget(desc_lbl)

        card_layout.addStretch(1)
        card_layout.addWidget(_InkRule(card))

        foot = QHBoxLayout()
        foot.setContentsMargins(0, 0, 0, 0)
        date_lbl = QLabel(format_editorial_date(status.unlocked_at), card)
        date_lbl.setFont(QtFonts.mono_sm())
        foot.addWidget(date_lbl)
        foot.addStretch(1)
        foot.addWidget(NeoBadge(format_xp(status.xp_awarded, signed=True), card, variant="yellow"))
        card_layout.addLayout(foot)

        return card

    @staticmethod
    def _build_locked_card(parent: QWidget, status: AchievementStatus) -> NeoCard:
        """Build a locked target progress card (10 leaf child widgets, <= 10 budget)."""
        defn = status.definition
        card = NeoCard(parent, bg=SECONDARY_BG, graph_grid=True, padding=18)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(8)

        hdr = QHBoxLayout()
        hdr.setContentsMargins(0, 0, 0, 4)
        hdr.addWidget(_AchievementIconBox(defn.icon_kind, CARD_BG, MUTED_INK, card))
        hdr.addStretch(1)
        hdr.addWidget(NeoBadge("LOCKED", card, variant="white"), 0, Qt.AlignmentFlag.AlignTop)
        card_layout.addLayout(hdr)

        title_lbl = QLabel(defn.title, card)
        title_lbl.setFont(QtFonts.headline_sm())
        title_lbl.setWordWrap(True)
        card_layout.addWidget(title_lbl)

        req_lbl = QLabel(f"Requirement: {defn.requirement_text}", card)
        req_lbl.setFont(QtFonts.body_md())
        req_lbl.setProperty("role", "muted")
        req_lbl.setWordWrap(True)
        card_layout.addWidget(req_lbl)

        card_layout.addStretch(1)

        meta = QHBoxLayout()
        meta.setContentsMargins(0, 4, 0, 0)
        val_lbl = QLabel(f"{status.current_value:,} / {status.target_value:,} {defn.unit_label}", card)
        val_lbl.setFont(QtFonts.mono_sm())
        pct_lbl = QLabel(f"{int(round(status.progress_percentage))}%", card)
        pct_lbl.setFont(QtFonts.mono_sm())
        pct_lbl.setProperty("role", "muted")
        meta.addWidget(val_lbl)
        meta.addStretch(1)
        meta.addWidget(pct_lbl)
        card_layout.addLayout(meta)

        card_layout.addWidget(
            NeoProgressBar(
                card,
                percentage=status.progress_percentage,
                height=10,
                fill_color=PRIMARY_YELLOW,
                track_color=CARD_BG,
            )
        )

        card_layout.addWidget(_InkRule(card))

        foot = QHBoxLayout()
        foot.setContentsMargins(0, 2, 0, 0)
        reward_lbl = QLabel("TARGET REWARD", card)
        reward_lbl.setFont(QtFonts.mono_sm())
        reward_lbl.setProperty("role", "muted")
        foot.addWidget(reward_lbl)
        foot.addStretch(1)
        foot.addWidget(NeoBadge(format_xp(status.xp_awarded, signed=True), card, variant="white"))
        card_layout.addLayout(foot)

        return card
