"""Screen 02 — My Quests Management (PySide6) matching Stitch `02-quest-management.html`."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Callable

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QHideEvent, QPainter, QPaintEvent, QShowEvent
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.ui_qt.theme.manager import ThemeManager
from src.models import DIFFICULTY_XP, QUEST_CATEGORIES, DailyQuest, Quest, QuestHistoryRecord
from src.services import QuestServiceError
from src.ui_qt.components import (
    NeoButton,
    NeoCard,
    NeoComboBox,
    NeoLineEdit,
    NeoPageHeader,
    NeoTabs,
    QuestCard,
)
from src.ui_qt.painting import draw_nav_icon, paint_neo_box
from src.ui_qt.screens.base import BaseScreen
from src.ui_qt.theme import QtFonts
from src.ui_shared.formatting import format_deadline_caption
from src.ui_shared import i18n
from src.ui_shared.layout import (
    ASYNC_CARD_BATCH_SIZE,
    INITIAL_SYNC_CARDS,
    QUEST_GRID_MAX_COLUMNS,
    quests_compact_controls,
    quests_compact_filters,
    quests_grid_columns,
)
from src.ui_shared.sound import play_ui_sound
from src.ui_shared.tokens import CARD_BG, ERROR_RED, PRIMARY_YELLOW

if TYPE_CHECKING:
    from src.ui_qt.app import QtBadQuesterApp


class _EmptyQuestIcon(QWidget):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFixedSize(68, 68)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        inner = paint_neo_box(painter, self.rect(), PRIMARY_YELLOW, shadow=4)
        draw_nav_icon(painter, inner.adjusted(12, 12, -12, -12), "quests")
        painter.end()


class QuestsScreen(BaseScreen):
    """Displays All, Active (Normal), Daily, Completed, and Archived quests in Grid or List mode."""

    SCREEN_KEY: str = "quests"

    DAILY_STATUS_OPTIONS: tuple[str, ...] = (
        "All Statuses",
        "Available Today",
        "Completed Today",
    )

    SORT_OPTIONS: tuple[str, ...] = (
        "Newest",
        "Difficulty",
        "Deadline",
        "XP Reward",
    )

    DIFFICULTY_RANK: dict[str, int] = {"Hard": 0, "Medium": 1, "Easy": 2}
    INITIAL_SYNC_CARDS: int = INITIAL_SYNC_CARDS
    ASYNC_CARD_BATCH_SIZE: int = ASYNC_CARD_BATCH_SIZE

    def __init__(self, app: QtBadQuesterApp, parent: QWidget | None = None) -> None:
        super().__init__(app, parent, padding=28)
        self.active_tab: str = "all"
        self.view_mode: str = "grid"  # "grid" | "list"

        self._grid_columns: int = 2
        self._compact_controls: bool = False
        self._compact_filters: bool = False
        self._narrow_filters: bool = False
        self._render_generation: int = 0
        self._destroyed: bool = False

        self.rendered_cards: list[QuestCard] = []
        self._rendered_search = ""

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(150)
        self._search_timer.timeout.connect(self._on_search_debounced)

        self._batch_timer = QTimer(self)
        self._batch_timer.setSingleShot(True)
        self._batch_timer.setInterval(16)
        self._batch_timer.timeout.connect(self._on_batch_tick)
        self._pending_batch_state: tuple[
            int,
            list[Callable[[QWidget], QuestCard]],
            int,
            int,
        ] | None = None

        self.destroyed.connect(self._mark_destroyed)
        self._build_static_chrome()
        self._language = i18n.language

    def _translate_controls(self) -> None:
        if self._language == i18n.language:
            return
        names = ("category_combo", "difficulty_combo", "sort_combo", "daily_status_combo")
        selections = {name: getattr(self, name).currentData() for name in names}
        search = self.search_edit.text()
        self._search_timer.stop()
        self._cancel_pending_card_batches()
        self.scroll.clear_content()
        self.rendered_cards.clear()
        self._build_static_chrome()
        self.search_edit.blockSignals(True)
        self.search_edit.setText(search)
        self.search_edit.blockSignals(False)
        for name, value in selections.items():
            combo = getattr(self, name)
            combo.blockSignals(True)
            combo.setCurrentIndex(combo.findData(value))
            combo.blockSignals(False)
        self._language = i18n.language

    def _mark_destroyed(self) -> None:
        self._destroyed = True
        self._pending_batch_state = None
        self._render_generation += 1

    # ------------------------------------------------------------------
    # Static Chrome (Built Once, Styled Dynamically by QSS)
    # ------------------------------------------------------------------

    def _build_static_chrome(self) -> None:
        container = self.scroll.content
        layout = self.scroll.content_layout
        layout.setSpacing(16)

        # 1. Stitch Header Banner
        self.header = NeoPageHeader(
            eyebrow=i18n.quests.text("QUEST DIRECTORY"),
            title_prefix=i18n.quests.text("YOUR"),
            accent_word=i18n.quests.text("QUESTS"),
            subtitle=i18n.quests.text("Manage active missions, recurring daily habits, completed history, and archived quests in Grid or List view."),
            cta_text=i18n.quests.text("+ NEW QUEST"),
            cta_command=self._open_create_for_current_tab,
            parent=container,
        )
        layout.addWidget(self.header)

        # 2. Top Controls Row: Status Tabs + View Mode Toggle + Quick Create
        self._controls_host = QWidget(container)
        self._controls_layout = QGridLayout(self._controls_host)
        self._controls_layout.setContentsMargins(0, 0, 0, 0)
        self._controls_layout.setHorizontalSpacing(12)
        self._controls_layout.setVerticalSpacing(8)

        self.tabs = NeoTabs(
            [
                ("all", i18n.quests.template("all_count", 0)),
                ("normal", i18n.quests.template("active_count", 0)),
                ("daily", i18n.quests.template("daily_count", 0)),
                ("history", i18n.quests.template("completed_count", 0)),
                ("archived", i18n.quests.template("archived_count", 0)),
            ],
            on_select=self._on_tab_selected,
            parent=self._controls_host,
            initial_key=self.active_tab,
            padx=11,
            pady=7,
        )

        self._right_controls = QWidget(self._controls_host)
        rc_l = QHBoxLayout(self._right_controls)
        rc_l.setContentsMargins(0, 0, 0, 0)
        rc_l.setSpacing(8)

        self.view_tabs = NeoTabs(
            [
                ("grid", i18n.quests.text("GRID"), "grid"),
                ("list", i18n.quests.text("LIST"), "list"),
            ],
            on_select=self._on_view_mode_selected,
            parent=self._right_controls,
            initial_key=self.view_mode,
            padx=10,
            pady=7,
        )
        rc_l.addWidget(self.view_tabs)

        rc_l.addWidget(
            NeoButton(
                i18n.quests.text("+ NORMAL"),
                self._right_controls,
                command=lambda: self.app.navigate(
                    "quest_form", mode="create", quest_type="Normal", return_to="quests"
                ),
                variant="secondary",
                padx=10,
                pady=6,
            )
        )
        rc_l.addWidget(
            NeoButton(
                i18n.quests.text("+ DAILY"),
                self._right_controls,
                command=lambda: self.app.navigate(
                    "quest_form", mode="create", quest_type="Daily", return_to="quests"
                ),
                variant="secondary",
                padx=10,
                pady=6,
            )
        )

        layout.addWidget(self._controls_host)

        # 3. Filter & Sort Bar Card
        self.filter_card = NeoCard(container, bg=CARD_BG, padding=14)
        self._filter_grid = QGridLayout(self.filter_card)
        self._filter_grid.setContentsMargins(0, 0, 0, 0)
        self._filter_grid.setHorizontalSpacing(10)
        self._filter_grid.setVerticalSpacing(10)

        self._search_box = self._make_filter_cell(self.filter_card, "SEARCH")
        self.search_edit = NeoLineEdit("", self._search_box, placeholder=i18n.quests.text("Search quests..."))
        self.search_edit.setAccessibleName(i18n.quests.text("SEARCH"))
        self.search_edit.textChanged.connect(lambda _t: self._search_timer.start())
        self._search_box.layout().addWidget(self.search_edit)

        self._cat_box = self._make_filter_cell(self.filter_card, "CATEGORY")
        self.category_combo = NeoComboBox([], self._cat_box)
        i18n.quests.combo_items(self.category_combo, ["All Categories", *QUEST_CATEGORIES])
        self.category_combo.currentIndexChanged.connect(self._on_filter_combo_selected)
        self._cat_box.layout().addWidget(self.category_combo)

        self._diff_box = self._make_filter_cell(self.filter_card, "DIFFICULTY")
        self.difficulty_combo = NeoComboBox(
            [],
            self._diff_box,
        )
        i18n.quests.combo_items(self.difficulty_combo, ["All Difficulties", *DIFFICULTY_XP.keys()])
        self.difficulty_combo.currentIndexChanged.connect(self._on_filter_combo_selected)
        self._diff_box.layout().addWidget(self.difficulty_combo)

        self._sort_box = self._make_filter_cell(self.filter_card, "SORT BY")
        self.sort_combo = NeoComboBox([], self._sort_box)
        i18n.quests.combo_items(self.sort_combo, self.SORT_OPTIONS)
        self.sort_combo.currentIndexChanged.connect(self._on_filter_combo_selected)
        self._sort_box.layout().addWidget(self.sort_combo)

        self._daily_status_box = self._make_filter_cell(self.filter_card, "TODAY'S STATUS")
        self.daily_status_combo = NeoComboBox([], self._daily_status_box)
        i18n.quests.combo_items(self.daily_status_combo, self.DAILY_STATUS_OPTIONS)
        self.daily_status_combo.currentIndexChanged.connect(self._on_filter_combo_selected)
        self._daily_status_box.layout().addWidget(self.daily_status_combo)

        self._reset_btn = NeoButton(
            i18n.quests.text("RESET"),
            self.filter_card,
            command=self._reset_filters,
            variant="secondary",
            padx=10,
            pady=6,
        )

        layout.addWidget(self.filter_card)

        # 4. Dynamic Cards Grid / List Container
        self.list_container = QWidget(container)
        self.list_container.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Maximum,
        )
        self._list_grid = QGridLayout(self.list_container)
        self._list_grid.setContentsMargins(0, 0, 0, 0)
        self._list_grid.setHorizontalSpacing(16)
        self._list_grid.setVerticalSpacing(16)
        layout.addWidget(self.list_container)
        layout.addStretch(1)

        self._apply_responsive_chrome(self.scroll.viewport_width())

    @staticmethod
    def _make_filter_cell(parent: QWidget, label_text: str) -> QWidget:
        box = QWidget(parent)
        bl = QVBoxLayout(box)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(4)
        lbl = QLabel(i18n.quests.text(label_text), box)
        lbl.setFont(QtFonts.label_eyebrow())
        bl.addWidget(lbl)
        return box

    # ------------------------------------------------------------------
    # Responsive Chrome & Screen Cache
    # ------------------------------------------------------------------

    def _on_search_debounced(self) -> None:
        if self.app.current_screen_name != self.SCREEN_KEY or self._language != i18n.language:
            return
        self._render_list()
        self.app.mark_screen_clean(self.SCREEN_KEY)

    def _on_filter_combo_selected(self, _index: int) -> None:
        play_ui_sound("click")
        self._render_list()
        self.app.mark_screen_clean(self.SCREEN_KEY)

    def _on_viewport_resize(self, width: int) -> None:
        new_cols = quests_grid_columns(width, self.view_mode)
        new_compact_ctrl = quests_compact_controls(width)
        new_compact_filt = quests_compact_filters(width)
        new_narrow_filt = width < 660
        chrome_changed = (
            new_compact_ctrl != self._compact_controls
            or new_compact_filt != self._compact_filters
            or new_narrow_filt != self._narrow_filters
        )
        grid_changed = new_cols != self._grid_columns

        if chrome_changed:
            self._apply_responsive_chrome(width)
        if grid_changed:
            self._grid_columns = new_cols
            self._render_list()
        if chrome_changed or grid_changed:
            self.app.mark_screen_clean(self.SCREEN_KEY)

    def _apply_responsive_chrome(self, width: int) -> None:
        self._compact_controls = quests_compact_controls(width)
        self._compact_filters = quests_compact_filters(width)
        self._narrow_filters = width < 660
        self._grid_columns = quests_grid_columns(width, self.view_mode)
        h_pad = 16 if self._narrow_filters else 28
        self.scroll.content_layout.setContentsMargins(h_pad, 28, h_pad, 28)
        self.tabs.set_compact_mode(self._narrow_filters)
        self.tabs.set_horizontal_padding(4 if self._narrow_filters else 11)

        while self._controls_layout.count():
            self._controls_layout.takeAt(0)

        if self._compact_controls:
            self._controls_layout.addWidget(self.tabs, 0, 0, Qt.AlignmentFlag.AlignLeading)
            self._controls_layout.addWidget(self._right_controls, 1, 0, Qt.AlignmentFlag.AlignLeading)
            self._controls_layout.setColumnStretch(0, 1)
            self._controls_layout.setColumnStretch(1, 0)
        else:
            self._controls_layout.addWidget(self.tabs, 0, 0, Qt.AlignmentFlag.AlignLeading)
            self._controls_layout.addWidget(self._right_controls, 0, 1, Qt.AlignmentFlag.AlignTrailing)
            self._controls_layout.setColumnStretch(0, 1)
            self._controls_layout.setColumnStretch(1, 0)

        self._sync_filter_controls()

    def _sync_filter_controls(self) -> None:
        while self._filter_grid.count():
            self._filter_grid.takeAt(0)
        for col in range(6):
            self._filter_grid.setColumnStretch(col, 0)

        show_daily = self.active_tab == "daily"
        self._daily_status_box.setVisible(show_daily)

        if not self._compact_filters:
            self._filter_grid.setColumnStretch(0, 2)
            self._filter_grid.setColumnStretch(1, 1)
            self._filter_grid.setColumnStretch(2, 1)
            self._filter_grid.setColumnStretch(3, 1)
            self._filter_grid.addWidget(self._search_box, 0, 0)
            self._filter_grid.addWidget(self._cat_box, 0, 1)
            self._filter_grid.addWidget(self._diff_box, 0, 2)
            self._filter_grid.addWidget(self._sort_box, 0, 3)
            if show_daily:
                self._filter_grid.setColumnStretch(4, 1)
                self._filter_grid.addWidget(self._daily_status_box, 0, 4)
                self._filter_grid.addWidget(
                    self._reset_btn, 0, 5, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight
                )
            else:
                self._filter_grid.addWidget(
                    self._reset_btn, 0, 4, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight
                )
        elif self._narrow_filters:
            self._filter_grid.setColumnStretch(0, 1)
            self._filter_grid.setColumnStretch(1, 1)
            self._filter_grid.setColumnStretch(2, 0)
            self._filter_grid.addWidget(self._search_box, 0, 0, 1, 2)
            self._filter_grid.addWidget(
                self._reset_btn, 0, 2, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight
            )
            self._filter_grid.addWidget(self._cat_box, 1, 0, 1, 1)
            self._filter_grid.addWidget(self._diff_box, 1, 1, 1, 2)
            if show_daily:
                self._filter_grid.addWidget(self._sort_box, 2, 0, 1, 1)
                self._filter_grid.addWidget(self._daily_status_box, 2, 1, 1, 2)
            else:
                self._filter_grid.addWidget(self._sort_box, 2, 0, 1, 3)
        else:
            self._filter_grid.setColumnStretch(0, 1)
            self._filter_grid.setColumnStretch(1, 1)
            self._filter_grid.setColumnStretch(2, 1)
            self._filter_grid.setColumnStretch(3, 0)
            self._filter_grid.addWidget(self._search_box, 0, 0, 1, 3)
            self._filter_grid.addWidget(
                self._reset_btn, 0, 3, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight
            )
            self._filter_grid.addWidget(self._cat_box, 1, 0)
            self._filter_grid.addWidget(self._diff_box, 1, 1)
            self._filter_grid.addWidget(self._sort_box, 1, 2, 1, 2)
            if show_daily:
                self._filter_grid.addWidget(self._daily_status_box, 2, 0, 1, 4)

    @staticmethod
    def _resolve_tab_key(raw_tab: object, fallback: str) -> str:
        if isinstance(raw_tab, str):
            alias_map = {
                "active": "normal",
                "completed": "history",
            }
            resolved = alias_map.get(raw_tab.lower(), raw_tab.lower())
            if resolved in ("all", "normal", "daily", "history", "archived"):
                return resolved
        return fallback

    def cache_key(self, **context: object) -> tuple[object, ...] | None:
        if self._language != i18n.language or self.search_edit.text() != self._rendered_search:
            return None
        width = self.scroll.viewport_width()
        target_tab = self._resolve_tab_key(context.get("tab"), self.active_tab)
        cols = quests_grid_columns(width, self.view_mode)
        return (
            target_tab,
            self.view_mode,
            cols,
            quests_compact_controls(width),
            quests_compact_filters(width),
            width < 660,
            self.search_edit.text(),
            self.category_combo.currentData(),
            self.difficulty_combo.currentData(),
            self.daily_status_combo.currentData(),
            self.sort_combo.currentData(),
        )

    def on_show(self, **context: object) -> None:
        self._translate_controls()
        resolved = self._resolve_tab_key(context.get("tab"), self.active_tab)
        if resolved != self.active_tab:
            self.active_tab = resolved
            self.tabs.select(resolved, notify=False)
        self._apply_responsive_chrome(self.scroll.viewport_width())
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        self._translate_controls()
        self._update_tab_counts()
        self._sync_filter_controls()
        self._render_list()
        self.app.mark_screen_clean(self.SCREEN_KEY)

    def _on_tab_selected(self, key: str) -> None:
        if key == self.active_tab:
            return
        self.active_tab = key
        self._sync_filter_controls()
        self._render_list()
        self.app.mark_screen_clean(self.SCREEN_KEY)

    def _on_view_mode_selected(self, mode: str) -> None:
        target = "list" if mode == "list" else "grid"
        if target == self.view_mode:
            return
        self.view_mode = target
        self._grid_columns = quests_grid_columns(self.scroll.viewport_width(), self.view_mode)
        self._render_list()
        self.app.mark_screen_clean(self.SCREEN_KEY)

    def _open_create_for_current_tab(self) -> None:
        q_type = "Daily" if self.active_tab == "daily" else "Normal"
        self.app.navigate("quest_form", mode="create", quest_type=q_type, return_to="quests")

    def _reset_filters(self) -> None:
        self._search_timer.stop()
        self.search_edit.blockSignals(True)
        self.search_edit.setText("")
        self.search_edit.blockSignals(False)
        for combo in (
            self.category_combo,
            self.difficulty_combo,
            self.daily_status_combo,
            self.sort_combo,
        ):
            combo.blockSignals(True)
            combo.setCurrentIndex(0)
            combo.blockSignals(False)
        self._render_list()
        self.app.mark_screen_clean(self.SCREEN_KEY)

    def _update_tab_counts(self) -> None:
        normal_count = len(self.app.quest_service.get_active_quests(include_archived=False))
        all_daily = self.app.quest_service.get_daily_quests(include_inactive=True)
        active_daily = sum(dq.is_active for dq in all_daily)
        inactive_daily_count = len(all_daily) - active_daily
        history_count = len(
            self.app.quest_service.get_quest_history(include_hidden=False, include_archived=False)
        )
        archived_count = (
            len(self.app.quest_service.get_archived_quests())
            + len(self.app.quest_service.get_archived_history())
            + inactive_daily_count
        )

        all_count = normal_count + active_daily + history_count
        self.tabs.update_label("all", i18n.quests.template("all_count", all_count))
        self.tabs.update_label("normal", i18n.quests.template("active_count", normal_count))
        self.tabs.update_label("daily", i18n.quests.template("daily_count", active_daily))
        self.tabs.update_label("history", i18n.quests.template("completed_count", history_count))
        self.tabs.update_label("archived", i18n.quests.template("archived_count", archived_count))

    # ------------------------------------------------------------------
    # Filtering & Sorting Helpers
    # ------------------------------------------------------------------

    def _selected_category(self) -> str | None:
        val = self.category_combo.currentData()
        return None if val == "All Categories" else val

    def _selected_difficulty(self) -> str | None:
        val = self.difficulty_combo.currentData()
        return None if val == "All Difficulties" else val

    def _matches_search(self, title: str, description: str = "") -> bool:
        query = self.search_edit.text().strip().lower()
        if not query:
            return True
        return query in title.lower() or query in description.lower()

    def _sort_normal_quests(self, quests: list[Quest]) -> list[Quest]:
        mode = self.sort_combo.currentData()
        if mode == "Difficulty":
            return sorted(
                quests,
                key=lambda q: (self.DIFFICULTY_RANK.get(q.difficulty, 9), q.deadline or "9999"),
            )
        if mode == "Deadline":
            return sorted(
                quests,
                key=lambda q: (q.deadline is None, q.deadline or "9999-12-31", -q.xp_reward),
            )
        if mode == "XP Reward":
            return sorted(quests, key=lambda q: (-q.xp_reward, q.created_at))
        return sorted(quests, key=lambda q: q.created_at, reverse=True)

    def _sort_daily_quests(
        self,
        daily_quests: list[DailyQuest],
        completed_today_ids: set[str],
    ) -> list[DailyQuest]:
        mode = self.sort_combo.currentData()
        if mode == "Difficulty":
            return sorted(
                daily_quests,
                key=lambda d: (
                    self.DIFFICULTY_RANK.get(d.difficulty, 9),
                    d.id in completed_today_ids,
                ),
            )
        if mode == "XP Reward":
            return sorted(
                daily_quests,
                key=lambda d: (-d.xp_reward, d.id in completed_today_ids),
            )
        return sorted(
            daily_quests,
            key=lambda item: item.id in completed_today_ids,
        )

    # ------------------------------------------------------------------
    # Progressive Card Streaming (Above-the-Fold Sync + Async Batches)
    # ------------------------------------------------------------------

    def _cancel_pending_card_batches(self) -> None:
        self._render_generation += 1
        self._pending_batch_state = None
        if not self._destroyed:
            self._batch_timer.stop()

    def _clear_list_container(self) -> None:
        self.rendered_cards.clear()
        while self._list_grid.count():
            item = self._list_grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()

    def _render_list(self) -> None:
        self._search_timer.stop()
        self._rendered_search = self.search_edit.text()
        self._cancel_pending_card_batches()
        self._clear_list_container()

        if self.active_tab == "all":
            self._render_all_quests()
        elif self.active_tab == "normal":
            self._render_normal_quests()
        elif self.active_tab == "daily":
            self._render_daily_quests()
        elif self.active_tab == "archived":
            self._render_archived()
        else:
            self._render_history()

    def _place_card_slice(
        self,
        card_factories: list[Callable[[QWidget], QuestCard]],
        start_idx: int,
        end_idx: int,
        cols: int,
    ) -> None:
        self.list_container.setUpdatesEnabled(False)
        try:
            for idx in range(start_idx, min(end_idx, len(card_factories))):
                r, c = divmod(idx, cols)
                card = card_factories[idx](self.list_container)
                self.rendered_cards.append(card)
                self._list_grid.addWidget(card, r, c)
        finally:
            self.list_container.setUpdatesEnabled(True)

    def _render_cards_grid(
        self,
        card_factories: list[Callable[[QWidget], QuestCard]],
    ) -> None:
        cols = 1 if self.view_mode == "list" else self._grid_columns
        for col in range(QUEST_GRID_MAX_COLUMNS):
            self._list_grid.setColumnStretch(col, 1 if col < cols else 0)
        self._list_grid.setVerticalSpacing(10 if self.view_mode == "list" else 16)

        total = len(card_factories)
        initial_end = min(total, self.INITIAL_SYNC_CARDS)
        self._place_card_slice(card_factories, 0, initial_end, cols)

        if initial_end < total:
            self._pending_batch_state = (
                self._render_generation,
                card_factories,
                initial_end,
                cols,
            )
            self._batch_timer.start()

    def hideEvent(self, event: QHideEvent) -> None:
        self._search_timer.stop()
        self._batch_timer.stop()
        super().hideEvent(event)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self.search_edit.text() != self._rendered_search:
            self._search_timer.start()
        if self._pending_batch_state is not None:
            self._batch_timer.start()

    def _on_batch_tick(self) -> None:
        state = self._pending_batch_state
        if self._destroyed or state is None:
            return
        gen, card_factories, next_idx, cols = state
        if gen != self._render_generation:
            self._pending_batch_state = None
            return
        total = len(card_factories)
        batch_end = min(total, next_idx + self.ASYNC_CARD_BATCH_SIZE)
        self._place_card_slice(card_factories, next_idx, batch_end, cols)
        if batch_end < total and gen == self._render_generation:
            self._pending_batch_state = (gen, card_factories, batch_end, cols)
            self._batch_timer.start()
        else:
            self._pending_batch_state = None

    # ------------------------------------------------------------------
    # Card Factories
    # ------------------------------------------------------------------

    def _make_normal_card(self, parent: QWidget, quest: Quest) -> QuestCard:
        qid = quest.id
        today_date = date.today()
        due_caption, urgency = format_deadline_caption(quest.deadline, today_date)
        is_urgent = urgency in ("overdue", "due_soon")

        if quest.is_archived:
            status_lbl, status_var = "ARCHIVED", "neutral"
        elif urgency == "overdue":
            status_lbl, status_var = "OVERDUE", "error_solid"
        elif urgency == "due_soon":
            status_lbl, status_var = "DUE SOON", "yellow"
        else:
            status_lbl, status_var = "ACTIVE", "blue"

        meta_str = due_caption if due_caption else QuestCard.created_meta(quest.created_at)
        if quest.subtasks:
            prog_pct = quest.progress_percentage
            prog_lbl = i18n.quests.template("percent_complete", int(round(prog_pct)))
            sub_str = i18n.quests.template("subtasks", quest.completed_subtasks_count, quest.total_subtasks_count)
            fill_col = ERROR_RED if urgency == "overdue" else PRIMARY_YELLOW
        elif quest.deadline is not None and not quest.is_archived:
            prog_pct = quest.timeline_elapsed_percentage(today_date) or 0.0
            prog_lbl = "TIME WINDOW"
            sub_str = ""
            fill_col = ERROR_RED if is_urgent else PRIMARY_YELLOW
        else:
            prog_pct = 0.0
            prog_lbl = "ARCHIVED" if quest.is_archived else "0% COMPLETE"
            sub_str = ""
            fill_col = PRIMARY_YELLOW

        if quest.is_archived:
            actions = [
                ("RESTORE", "primary", lambda q_id=qid: self._handle_unarchive(q_id), True, None),
                (
                    "OPEN ->",
                    "secondary",
                    lambda q_id=qid: self.app.navigate(
                        "quest_details", quest_type="Normal", quest_id=q_id, return_to="quests"
                    ),
                    True,
                ),
                (
                    "DEL",
                    "destructive",
                    lambda q_id=qid, q_title=quest.title: self._handle_delete_normal(q_id, q_title),
                    True,
                    None,
                ),
            ]
        else:
            actions = [
                ("COMPLETE", "primary", lambda q_id=qid: self._handle_complete_normal(q_id), True, None),
                (
                    "OPEN ->",
                    "secondary",
                    lambda q_id=qid: self.app.navigate(
                        "quest_details", quest_type="Normal", quest_id=q_id, return_to="quests"
                    ),
                    True,
                ),
                (
                    "EDIT",
                    "secondary",
                    lambda q_id=qid: self.app.navigate(
                        "quest_form",
                        mode="edit",
                        quest_type="Normal",
                        quest_id=q_id,
                        return_to="quests",
                    ),
                    True,
                ),
                ("ARCHIVE", "secondary", lambda q_id=qid: self._handle_archive(q_id), True, None),
                (
                    "DEL",
                    "destructive",
                    lambda q_id=qid, q_title=quest.title: self._handle_delete_normal(q_id, q_title),
                    True,
                    None,
                ),
            ]

        return QuestCard(
            parent,
            title=quest.title,
            category=quest.category,
            difficulty=quest.difficulty,
            xp_value=quest.xp_reward,
            status_label=status_lbl,
            status_variant=status_var,
            quest_type_label="NORMAL",
            description=quest.description,
            meta_text=meta_str,
            meta_urgent=is_urgent and not quest.is_archived,
            subtask_summary=sub_str,
            progress_percentage=prog_pct,
            progress_label=prog_lbl,
            progress_fill_color=fill_col,
            archived_surface=quest.is_archived,
            layout_mode=self.view_mode,
            on_open=lambda q_id=qid: self.app.navigate(
                "quest_details", quest_type="Normal", quest_id=q_id, return_to="quests"
            ),
            actions=actions,
        )

    def _make_daily_card(
        self,
        parent: QWidget,
        dq: DailyQuest,
        completed_today_ids: set[str],
    ) -> QuestCard:
        dq_id = dq.id
        done_today = dq_id in completed_today_ids

        if not dq.is_active:
            status_lbl, status_var = "INACTIVE", "neutral"
            completed_bg = False
            prog_pct = 0.0
            prog_lbl = "DEACTIVATED"
            actions = [
                ("REACTIVATE", "primary", lambda d_id=dq_id: self._handle_reactivate_daily(d_id), True, None),
                (
                    "OPEN ->",
                    "secondary",
                    lambda d_id=dq_id: self.app.navigate(
                        "quest_details", quest_type="Daily", quest_id=d_id, return_to="quests"
                    ),
                    True,
                ),
            ]
        elif done_today:
            status_lbl, status_var = "COMPLETED", "ink_white"
            completed_bg = True
            prog_pct = 100.0
            prog_lbl = "100% DONE TODAY"
            actions = [
                ("DONE", "secondary", lambda: None, False),
                (
                    "OPEN ->",
                    "secondary",
                    lambda d_id=dq_id: self.app.navigate(
                        "quest_details", quest_type="Daily", quest_id=d_id, return_to="quests"
                    ),
                    True,
                ),
                (
                    "EDIT",
                    "secondary",
                    lambda d_id=dq_id: self.app.navigate(
                        "quest_form",
                        mode="edit",
                        quest_type="Daily",
                        quest_id=d_id,
                        return_to="quests",
                    ),
                    True,
                ),
                (
                    "OFF",
                    "destructive",
                    lambda d_id=dq_id, d_title=dq.title: self._handle_deactivate_daily(d_id, d_title),
                    True,
                    None,
                ),
            ]
        else:
            status_lbl, status_var = "AVAILABLE", "blue"
            completed_bg = False
            prog_pct = 0.0
            prog_lbl = "0% TODAY"
            actions = [
                ("COMPLETE", "primary", lambda d_id=dq_id: self._handle_complete_daily(d_id), True, None),
                (
                    "OPEN ->",
                    "secondary",
                    lambda d_id=dq_id: self.app.navigate(
                        "quest_details", quest_type="Daily", quest_id=d_id, return_to="quests"
                    ),
                    True,
                ),
                (
                    "EDIT",
                    "secondary",
                    lambda d_id=dq_id: self.app.navigate(
                        "quest_form",
                        mode="edit",
                        quest_type="Daily",
                        quest_id=d_id,
                        return_to="quests",
                    ),
                    True,
                ),
                (
                    "OFF",
                    "destructive",
                    lambda d_id=dq_id, d_title=dq.title: self._handle_deactivate_daily(d_id, d_title),
                    True,
                    None,
                ),
            ]

        return QuestCard(
            parent,
            title=dq.title,
            category=dq.category,
            difficulty=dq.difficulty,
            xp_value=dq.xp_reward,
            status_label=status_lbl,
            status_variant=status_var,
            quest_type_label="DAILY",
            description=dq.description,
            meta_text=QuestCard.created_meta(dq.created_at),
            progress_percentage=prog_pct,
            progress_label=prog_lbl,
            completed_surface=completed_bg,
            archived_surface=not dq.is_active,
            layout_mode=self.view_mode,
            on_open=lambda d_id=dq_id: self.app.navigate(
                "quest_details", quest_type="Daily", quest_id=d_id, return_to="quests"
            ),
            actions=actions,
        )

    def _make_history_card(self, parent: QWidget, rec: QuestHistoryRecord) -> QuestCard:
        rid = rec.id
        sub_str = i18n.quests.template("subtasks", len(rec.subtasks), len(rec.subtasks)) if rec.subtasks else ""
        if rec.is_archived:
            actions = [
                ("RESTORE", "primary", lambda r_id=rid: self._handle_unarchive(r_id), True, None),
                (
                    "REVIEW ->",
                    "secondary",
                    lambda r_id=rid: self.app.navigate(
                        "quest_details", quest_type="History", quest_id=r_id, return_to="quests"
                    ),
                    True,
                ),
            ]
        else:
            actions = [
                (
                    "REVIEW ->",
                    "secondary",
                    lambda r_id=rid: self.app.navigate(
                        "quest_details", quest_type="History", quest_id=r_id, return_to="quests"
                    ),
                    True,
                ),
                ("ARCHIVE", "secondary", lambda r_id=rid: self._handle_archive(r_id), True, None),
                (
                    "HIDE",
                    "secondary",
                    lambda r_id=rid, r_title=rec.title: self._handle_hide_history(r_id, r_title),
                    True,
                    None,
                ),
            ]
        return QuestCard(
            parent,
            title=rec.title,
            category=rec.category,
            difficulty=rec.difficulty,
            xp_value=rec.xp_awarded,
            status_label="ARCHIVED" if rec.is_archived else "COMPLETED",
            status_variant="neutral" if rec.is_archived else "ink_white",
            quest_type_label="NORMAL",
            description=rec.description,
            meta_text=QuestCard.completed_meta(rec.completed_at),
            subtask_summary=sub_str,
            progress_percentage=100.0,
            progress_label="100% COMPLETE",
            completed_surface=not rec.is_archived,
            archived_surface=rec.is_archived,
            layout_mode=self.view_mode,
            on_open=lambda r_id=rid: self.app.navigate(
                "quest_details", quest_type="History", quest_id=r_id, return_to="quests"
            ),
            actions=actions,
        )

    # ------------------------------------------------------------------
    # Tab Renderers
    # ------------------------------------------------------------------

    def _render_all_quests(self) -> None:
        cat = self._selected_category()
        diff = self._selected_difficulty()

        normal_quests = self._sort_normal_quests(
            [
                q
                for q in self.app.quest_service.get_active_quests(
                    category=cat, difficulty=diff, include_archived=False
                )
                if self._matches_search(q.title, q.description)
            ]
        )
        completed_today_ids = self.app.quest_service.get_completed_daily_quest_ids()
        daily_quests = self._sort_daily_quests(
            [
                dq
                for dq in self.app.quest_service.get_daily_quests(
                    include_inactive=False, category=cat, difficulty=diff
                )
                if self._matches_search(dq.title, dq.description)
            ],
            completed_today_ids,
        )
        pending_daily = [dq for dq in daily_quests if dq.id not in completed_today_ids]
        done_daily = [dq for dq in daily_quests if dq.id in completed_today_ids]

        history_records = [
            rec
            for rec in reversed(
                self.app.quest_service.get_quest_history(
                    include_hidden=False, include_archived=False
                )
            )
            if (cat is None or rec.category == cat)
            and (diff is None or rec.difficulty == diff)
            and self._matches_search(rec.title, rec.description)
        ]
        sort_mode = self.sort_combo.currentData()
        if sort_mode == "Difficulty":
            history_records.sort(key=lambda r: self.DIFFICULTY_RANK.get(r.difficulty, 9))
        elif sort_mode == "Deadline":
            history_records.sort(
                key=lambda r: (r.deadline is None, r.deadline or "9999-12-31", -r.xp_awarded)
            )
        elif sort_mode == "XP Reward":
            history_records.sort(key=lambda r: -r.xp_awarded)

        factories: list[Callable[[QWidget], QuestCard]] = []
        for q in normal_quests:
            factories.append(lambda p, quest=q: self._make_normal_card(p, quest))
        for dq in pending_daily:
            factories.append(
                lambda p, d=dq, done_ids=completed_today_ids: self._make_daily_card(p, d, done_ids)
            )
        for dq in done_daily:
            factories.append(
                lambda p, d=dq, done_ids=completed_today_ids: self._make_daily_card(p, d, done_ids)
            )
        for rec in history_records:
            factories.append(lambda p, r=rec: self._make_history_card(p, r))

        if not factories:
            self._render_empty_state(
                headline="NO QUESTS FOUND.",
                body=(
                    "Every great achievement starts with a single quest. "
                    "Create a normal quest or a daily quest to lock in your XP reward."
                ),
                cta_text="+ CREATE YOUR FIRST QUEST",
                cta_cmd=lambda: self.app.navigate(
                    "quest_form", mode="create", quest_type="Normal", return_to="quests"
                ),
            )
            return

        self._render_cards_grid(factories)

    def _render_normal_quests(self) -> None:
        quests = self._sort_normal_quests(
            [
                q
                for q in self.app.quest_service.get_active_quests(
                    category=self._selected_category(),
                    difficulty=self._selected_difficulty(),
                    include_archived=False,
                )
                if self._matches_search(q.title, q.description)
            ]
        )
        if not quests:
            self._render_empty_state(
                headline="NO MATCHING ACTIVE QUESTS",
                body=(
                    "Create a new one-time normal quest or clear your active filters "
                    "to view the full roster."
                ),
                cta_text="+ CREATE NORMAL QUEST",
                cta_cmd=lambda: self.app.navigate(
                    "quest_form", mode="create", quest_type="Normal", return_to="quests"
                ),
            )
            return
        self._render_cards_grid(
            [lambda p, quest=q: self._make_normal_card(p, quest) for q in quests]
        )

    def _render_daily_quests(self) -> None:
        status_mode = self.daily_status_combo.currentData()
        all_daily = self.app.quest_service.get_daily_quests(
            include_inactive=False,
            category=self._selected_category(),
            difficulty=self._selected_difficulty(),
        )
        completed_today_ids = self.app.quest_service.get_completed_daily_quest_ids()

        filtered: list[DailyQuest] = []
        for dq in all_daily:
            if not self._matches_search(dq.title, dq.description):
                continue
            done_today = dq.id in completed_today_ids
            if status_mode == "Available Today" and done_today:
                continue
            if status_mode == "Completed Today" and not done_today:
                continue
            filtered.append(dq)

        filtered = self._sort_daily_quests(filtered, completed_today_ids)
        if not filtered:
            self._render_empty_state(
                headline="NO MATCHING DAILY QUESTS",
                body=(
                    "Daily quests repeat each local calendar day without duplicating tasks. "
                    "Create a daily quest or reset your filters."
                ),
                cta_text="+ CREATE DAILY QUEST",
                cta_cmd=lambda: self.app.navigate(
                    "quest_form", mode="create", quest_type="Daily", return_to="quests"
                ),
            )
            return

        self._render_cards_grid(
            [
                lambda p, d=dq, done_ids=completed_today_ids: self._make_daily_card(p, d, done_ids)
                for dq in filtered
            ]
        )

    def _render_history(self) -> None:
        cat_filter = self._selected_category()
        diff_filter = self._selected_difficulty()
        records = list(
            reversed(
                self.app.quest_service.get_quest_history(
                    include_hidden=False, include_archived=False
                )
            )
        )
        filtered = [
            rec
            for rec in records
            if (cat_filter is None or rec.category == cat_filter)
            and (diff_filter is None or rec.difficulty == diff_filter)
            and self._matches_search(rec.title, rec.description)
        ]
        if self.sort_combo.currentData() == "Difficulty":
            filtered.sort(key=lambda r: self.DIFFICULTY_RANK.get(r.difficulty, 9))
        elif self.sort_combo.currentData() == "XP Reward":
            filtered.sort(key=lambda r: -r.xp_awarded)

        if not filtered:
            self._render_empty_state(
                headline="NO COMPLETED QUESTS IN VISIBLE HISTORY",
                body=(
                    "Completed normal quests are archived here as immutable snapshots. "
                    "Complete an active normal quest to see it here."
                ),
                cta_text="VIEW ALL QUESTS ->",
                cta_cmd=lambda: self.tabs.select("all"),
            )
            return

        self._render_cards_grid(
            [lambda p, r=rec: self._make_history_card(p, r) for rec in filtered]
        )

    def _render_archived(self) -> None:
        cat = self._selected_category()
        diff = self._selected_difficulty()

        archived_normal = [
            q
            for q in self.app.quest_service.get_archived_quests(category=cat, difficulty=diff)
            if self._matches_search(q.title, q.description)
        ]
        archived_history = [
            r
            for r in self.app.quest_service.get_archived_history()
            if (cat is None or r.category == cat)
            and (diff is None or r.difficulty == diff)
            and self._matches_search(r.title, r.description)
        ]
        inactive_daily = [
            dq
            for dq in self.app.quest_service.get_daily_quests(
                include_inactive=True, category=cat, difficulty=diff
            )
            if not dq.is_active and self._matches_search(dq.title, dq.description)
        ]
        completed_today_ids = self.app.quest_service.get_completed_daily_quest_ids()

        factories: list[Callable[[QWidget], QuestCard]] = []
        for q in archived_normal:
            factories.append(lambda p, quest=q: self._make_normal_card(p, quest))
        for r in archived_history:
            factories.append(lambda p, rec=r: self._make_history_card(p, rec))
        for dq in inactive_daily:
            factories.append(
                lambda p, d=dq, done_ids=completed_today_ids: self._make_daily_card(p, d, done_ids)
            )

        if not factories:
            self._render_empty_state(
                headline="NO ARCHIVED QUESTS",
                body=(
                    "Archived missions and deactivated daily habits appear here so your active "
                    "command roster stays razor-sharp without losing progress."
                ),
                cta_text="RETURN TO ALL QUESTS ->",
                cta_cmd=lambda: self.tabs.select("all"),
            )
            return

        self._render_cards_grid(factories)

    def _render_empty_state(
        self,
        *,
        headline: str,
        body: str,
        cta_text: str,
        cta_cmd: Callable[[], None],
    ) -> None:
        self._list_grid.setColumnStretch(0, 1)
        for col in range(1, QUEST_GRID_MAX_COLUMNS):
            self._list_grid.setColumnStretch(col, 0)

        card = NeoCard(self.list_container, bg=CARD_BG, padding=28, graph_grid=True)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(8)
        cl.addWidget(_EmptyQuestIcon(card), 0, Qt.AlignmentFlag.AlignHCenter)
        t = QLabel(i18n.quests.text(headline), card)
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        t.setWordWrap(True)
        t.setFont(QtFonts.headline_md())
        cl.addWidget(t)
        d = QLabel(i18n.quests.text(body), card)
        d.setAlignment(Qt.AlignmentFlag.AlignCenter)
        d.setFont(QtFonts.body_md())
        ThemeManager.mute(d)
        d.setWordWrap(True)
        cl.addWidget(d)
        cl.addSpacing(6)
        cl.addWidget(
            NeoButton(i18n.quests.text(cta_text), card, command=cta_cmd, variant="primary", shadow_offset=4),
            0,
            Qt.AlignmentFlag.AlignHCenter,
        )
        self._list_grid.addWidget(card, 0, 0)

    # ------------------------------------------------------------------
    # Action Handlers
    # ------------------------------------------------------------------

    def _handle_complete_normal(self, quest_id: str) -> None:
        if self.app.complete_normal_quest_action(quest_id):
            self.refresh()

    def _handle_delete_normal(self, quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            lambda: i18n.quests.template("delete_title", title),
            lambda: i18n.quests.template("delete_body", title),
            confirm_text=lambda: i18n.quests.text("DELETE QUEST"),
            variant="destructive",
            eyebrow=lambda: i18n.quests.text("DESTRUCTIVE ACTION"),
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.delete_quest(quest_id)
            play_ui_sound("delete")
            self.app.refresh_shell_status()
            self.app.show_toast(title, title=i18n.quests.text("Quest deleted"))
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _handle_archive(self, quest_or_record_id: str) -> None:
        try:
            item = self.app.quest_service.archive_quest(quest_or_record_id)
            play_ui_sound("delete")
            self.app.refresh_shell_status()
            self.app.show_toast(item.title, title=i18n.quests.text("Quest archived"))
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _handle_unarchive(self, quest_or_record_id: str) -> None:
        try:
            item = self.app.quest_service.unarchive_quest(quest_or_record_id)
            self.app.refresh_shell_status()
            play_ui_sound("click")
            self.app.show_toast(item.title, title=i18n.quests.text("Quest restored"))
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _handle_complete_daily(self, daily_quest_id: str) -> None:
        if self.app.complete_daily_quest_action(daily_quest_id):
            self.refresh()

    def _handle_deactivate_daily(self, daily_quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            lambda: i18n.quests.template("pause_title", title),
            lambda: i18n.quests.template("pause_body", title),
            confirm_text=lambda: i18n.quests.text("DEACTIVATE"),
            variant="destructive",
            eyebrow=lambda: i18n.quests.text("DAILY HABIT STATUS"),
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.deactivate_daily_quest(daily_quest_id)
            play_ui_sound("delete")
            self.app.refresh_shell_status()
            self.app.show_toast(title, title=i18n.quests.text("Daily quest paused"))
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _handle_reactivate_daily(self, daily_quest_id: str) -> None:
        try:
            dq = self.app.quest_service.reactivate_daily_quest(daily_quest_id)
            self.app.refresh_shell_status()
            play_ui_sound("click")
            self.app.show_toast(dq.title, title=i18n.quests.text("Daily quest reactivated"))
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")

    def _handle_hide_history(self, record_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            lambda: i18n.quests.text("Hide Completed Quest?"),
            lambda: i18n.quests.template("hide_body", title),
            confirm_text=lambda: i18n.quests.text("HIDE RECORD"),
            variant="primary",
            eyebrow=lambda: i18n.quests.text("HISTORY VISIBILITY"),
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.hide_history_record(record_id)
            play_ui_sound("delete")
            self.app.show_toast(
                i18n.quests.template("hidden", title), title=i18n.quests.text("Hidden from history"),
                kind="success",
            )
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(i18n.core.error_text(exc), kind="error")
