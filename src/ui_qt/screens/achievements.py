"""Achievement overview, next goal and filterable medal tracks."""
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QGridLayout, QWidget

from src.services.achievement_service import AchievementTrackStatus
from src.ui_qt.components import NeoPageHeader, NeoProgressBar, NeoTabs
from src.ui_qt.components.achievement_cards import MedalStrip, TrackCard, TrackDialog, caption
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import format_xp
from src.ui_shared import i18n
from src.ui_shared.layout import achievements_columns
from src.ui_shared.tokens import CARD_BG, PRIMARY_YELLOW

if TYPE_CHECKING:
    from src.ui_qt.app import QtBadQuesterApp


class AchievementsScreen(BaseScreen):
    SCREEN_KEY = "achievements"

    def __init__(self, app: QtBadQuesterApp, parent: QWidget | None = None) -> None:
        super().__init__(app, parent, padding=28)
        self._cols = 3
        self.filter = "all"
        self.track_cards: list[TrackCard] = []
        self.dialog: TrackDialog | None = None
        self._progress: dict[str, float] = {}
        self._featured_progress: dict[str, float] = {}

    @property
    def current_cols(self) -> int:
        return self._cols

    def resizeEvent(self, event: QResizeEvent) -> None:
        # Collapse before the scroll area's debounced resize can leave wide rows clipped.
        width = event.size().width()
        if (self.track_cards and self.app.current_screen_name == self.SCREEN_KEY
                and achievements_columns(width) < self._cols):
            self._on_viewport_resize(width)
            content = self.scroll.content
            viewport_width = self.scroll.viewport().width()
            if content.width() > viewport_width:
                content.resize(viewport_width, content.height())
        super().resizeEvent(event)

    def _on_viewport_resize(self, width: int) -> None:
        cols = achievements_columns(width)
        if cols != self._cols and self.track_cards:
            self._cols = cols
            self.apply_filter(self.filter)
            self.app.mark_screen_clean(self.SCREEN_KEY)

    def cache_key(self, **context: object) -> tuple[object, ...]:
        return (achievements_columns(self.scroll.viewport_width()),)

    def open_track(self, track: AchievementTrackStatus) -> None:
        if self.dialog:
            self.dialog.reject()
        self.dialog = TrackDialog(self, track)
        self.dialog.finished.connect(self._dialog_closed)
        self.dialog.open()

    def _dialog_closed(self) -> None:
        self.dialog = None

    def apply_filter(self, key: str) -> None:
        self.filter = key
        for card in self.track_cards:
            self.grid.removeWidget(card)
        for col in range(3):
            self.grid.setColumnStretch(col, int(col < self._cols))
        count = 0
        for card in self.track_cards:
            track = card.track
            visible = {
                "all": True,
                "progress": track.next_rank is not None,
                "completed": track.next_rank is None,
                "near": track.next_rank is not None and track.percentage >= 75,
            }[key]
            # Keep hidden cards owned by the grid so a data refresh disposes them too.
            self.grid.addWidget(card, *divmod(count, self._cols), Qt.AlignmentFlag.AlignTop)
            card.setVisible(visible)
            if visible:
                count += 1
        self.empty.setVisible(count == 0)

    def retranslate(self) -> None:
        metric = self.dialog.track.metric if self.dialog else None
        self.refresh()
        if metric:
            self.open_track(next(card.track for card in self.track_cards if card.track.metric == metric))

    def refresh(self) -> None:
        if self.dialog:
            self.dialog.reject()
        self.scroll.clear_content()
        self.track_cards.clear()
        layout = self.scroll.content_layout
        layout.setSpacing(14)
        self._cols = achievements_columns(self.scroll.viewport_width())
        summary = self.app.achievement_service.get_achievement_summary()
        layout.addWidget(NeoPageHeader(
            i18n.achievements.TEXT['archive'], i18n.achievements.TEXT['your'], i18n.achievements.TEXT['achievements'],
            right_stats=[
                (i18n.achievements.TEXT['unlocked'], f"{i18n.core.number(summary.unlocked_count)} / {i18n.core.number(summary.total_count)}", CARD_BG),
                (i18n.achievements.TEXT['bonus'], format_xp(summary.bonus_xp_earned, signed=True), PRIMARY_YELLOW),
            ],
        ))
        layout.addWidget(MedalStrip(summary))
        layout.addWidget(NeoProgressBar(percentage=100 * summary.unlocked_count / summary.total_count))
        closest = summary.closest
        if closest:
            layout.addWidget(TrackCard(
                closest, lambda: self.app.navigate("quests"), self._featured_progress,
                parent=self.scroll.content, featured=i18n.achievements.TEXT['next_milestone'], action=i18n.achievements.TEXT['view_quests'],
            ))
        else:
            layout.addWidget(caption(i18n.achievements.TEXT['complete'], QtFonts.headline_md()))
        self.tabs = NeoTabs(
            [(key, i18n.achievements.TEXT[key]) for key in ('all', 'progress', 'completed', 'near')],
            self.apply_filter, initial_key=self.filter, padx=8,
        )
        layout.addWidget(self.tabs, 0, Qt.AlignmentFlag.AlignRight)
        self.empty = caption(i18n.achievements.TEXT['empty'], QtFonts.body_md(), muted=True)
        layout.addWidget(self.empty)
        self.grid = QGridLayout()
        self.grid.setSpacing(14)
        layout.addLayout(self.grid)
        for track in summary.tracks:
            card = TrackCard(track, lambda t=track: self.open_track(t), self._progress,
                             parent=self.scroll.content)
            self.track_cards.append(card)
        self.apply_filter(self.filter)
        layout.addStretch(1)
