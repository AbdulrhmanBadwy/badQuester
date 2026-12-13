"""Screen 02 — Quest Management modeled after Google Stitch `02-quest-management.html`."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Callable
import tkinter as tk
from tkinter import ttk

from src.models import DIFFICULTY_XP, QUEST_CATEGORIES, DailyQuest, Quest, QuestHistoryRecord
from src.services import QuestServiceError
from src.ui.components import (
    BrutalistButton,
    BrutalistCard,
    BrutalistTabs,
    PageHeaderBanner,
    QuestCard,
    ScrollableFrame,
    bind_dynamic_wrap,
)
from src.ui.sound import play_ui_sound
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    ERROR_RED,
    INK,
    MUTED_INK,
    PRIMARY_YELLOW,
    ThemeFonts,
    format_deadline_caption,
    get_input_bg,
    get_main_bg,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class QuestsScreen(tk.Frame):
    """Displays All, Active (Normal), Daily, Completed, and Archived quests in Grid or List mode."""

    DAILY_STATUS_OPTIONS: tuple[str, ...] = (
        "All Statuses",
        "Available Today",
        "Completed Today",
        "Active Only",
        "Inactive Only",
    )

    SORT_OPTIONS: tuple[str, ...] = (
        "Newest",
        "Difficulty",
        "Deadline",
        "XP Reward",
    )

    DIFFICULTY_RANK: dict[str, int] = {"Hard": 0, "Medium": 1, "Easy": 2}
    GRID_COLUMNS: int = 2
    INITIAL_SYNC_CARDS: int = 6
    ASYNC_CARD_BATCH_SIZE: int = 4

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        bg = get_main_bg()
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)
        self.app = app

        self.active_tab: str = "all"
        self.view_mode: str = "grid"  # "grid" or "list"
        self.search_var = tk.StringVar(value="")
        self.category_var = tk.StringVar(value="All Categories")
        self.difficulty_var = tk.StringVar(value="All Difficulties")
        self.daily_status_var = tk.StringVar(value="All Statuses")
        self.sort_var = tk.StringVar(value="Newest")

        self._grid_columns: int = self.GRID_COLUMNS
        self._compact_controls: bool = False
        self._compact_filters: bool = False
        self._batch_after_id: str | None = None
        self._render_generation: int = 0

        self.scroll = ScrollableFrame(self, bg=bg, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self.scroll.set_resize_callback(self._on_viewport_resize)

        self._build_static_chrome()

    def set_theme_bg(self, bg: str) -> None:
        self.configure(bg=bg)
        self.scroll.set_bg(bg)
        self._rebuild_static_chrome()

    def _rebuild_static_chrome(self) -> None:
        self._cancel_pending_card_batches()
        for child in self.scroll.content.winfo_children():
            child.destroy()
        self._build_static_chrome()
        self.refresh()

    def _build_static_chrome(self) -> None:
        bg = get_main_bg()
        in_bg = get_input_bg()
        container = self.scroll.content

        # 1. Stitch Header Banner
        self.header = PageHeaderBanner(
            container,
            eyebrow="QUEST DIRECTORY",
            title_prefix="YOUR",
            accent_word="QUESTS",
            subtitle=(
                "Manage active missions, recurring daily habits, completed history, "
                "and archived quests in Grid or List view."
            ),
            cta_text="+ NEW QUEST",
            cta_command=self._open_create_for_current_tab,
            bg=bg,
        )
        self.header.pack(fill="x", pady=(0, 18))

        # 2. Top Controls Row: Status Tabs + View Mode Toggle (Grid/List) + Quick Create
        self.top_controls = tk.Frame(container, bg=bg)
        self.top_controls.pack(fill="x", pady=(0, 14))

        self.tabs = BrutalistTabs(
            self.top_controls,
            tabs=[
                ("all", "ALL (0)"),
                ("normal", "ACTIVE (0)"),
                ("daily", "DAILY (0)"),
                ("history", "COMPLETED (0)"),
                ("archived", "ARCHIVED (0)"),
            ],
            on_select=self._on_tab_selected,
            initial_key=self.active_tab,
            parent_bg=bg,
            padx=11,
            pady=7,
        )

        self.right_controls = tk.Frame(self.top_controls, bg=bg)
        self.view_tabs = BrutalistTabs(
            self.right_controls,
            tabs=[
                ("grid", "GRID", "grid"),
                ("list", "LIST", "list"),
            ],
            on_select=self._on_view_mode_selected,
            initial_key=self.view_mode,
            parent_bg=bg,
            padx=10,
            pady=7,
        )
        self.view_tabs.pack(side="left", padx=(0, 10))

        BrutalistButton(
            self.right_controls,
            text="+ NORMAL",
            command=lambda: self.app.navigate(
                "quest_form", mode="create", quest_type="Normal", return_to="quests"
            ),
            variant="secondary",
            padx=10,
            pady=6,
            parent_bg=bg,
        ).pack(side="left", padx=(0, 6))
        BrutalistButton(
            self.right_controls,
            text="+ DAILY",
            command=lambda: self.app.navigate(
                "quest_form", mode="create", quest_type="Daily", return_to="quests"
            ),
            variant="secondary",
            padx=10,
            pady=6,
            parent_bg=bg,
        ).pack(side="left")

        # 3. Filter & Sort Bar Card
        self.filter_card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=14)
        self.filter_card.pack(fill="x", pady=(0, 18))

        self.filter_grid = tk.Frame(self.filter_card.body, bg=CARD_BG)
        self.filter_grid.pack(fill="x")

        # Search input
        self.search_box = tk.Frame(self.filter_grid, bg=CARD_BG)
        tk.Label(
            self.search_box,
            text="SEARCH",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(anchor="w", pady=(0, 3))
        self.search_entry = tk.Entry(
            self.search_box,
            textvariable=self.search_var,
            font=ThemeFonts.body_md(),
            bg=in_bg,
            fg=INK,
            relief="flat",
            width=18,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        self.search_entry.pack(fill="x", ipady=4)
        setattr(self.search_entry, "_bq_on_clipboard_edit", self._render_list)
        self.search_entry.bind("<KeyRelease>", lambda _e: self._render_list())
        self.search_entry.bind(
            "<<Paste>>",
            lambda _e: self.after_idle(self._render_list),
            add="+",
        )
        self.search_entry.bind(
            "<<Cut>>",
            lambda _e: self.after_idle(self._render_list),
            add="+",
        )

        # Category filter
        self.cat_box = tk.Frame(self.filter_grid, bg=CARD_BG)
        tk.Label(
            self.cat_box,
            text="CATEGORY",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(anchor="w", pady=(0, 3))
        self.category_combo = ttk.Combobox(
            self.cat_box,
            textvariable=self.category_var,
            values=["All Categories", *QUEST_CATEGORIES],
            state="readonly",
            width=14,
            font=ThemeFonts.body_md(),
        )
        self.category_combo.pack(fill="x", ipady=3)
        self.category_combo.bind("<<ComboboxSelected>>", self._on_filter_combo_selected)

        # Difficulty filter
        self.diff_box = tk.Frame(self.filter_grid, bg=CARD_BG)
        tk.Label(
            self.diff_box,
            text="DIFFICULTY",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(anchor="w", pady=(0, 3))
        self.difficulty_combo = ttk.Combobox(
            self.diff_box,
            textvariable=self.difficulty_var,
            values=["All Difficulties", *DIFFICULTY_XP.keys()],
            state="readonly",
            width=13,
            font=ThemeFonts.body_md(),
        )
        self.difficulty_combo.pack(fill="x", ipady=3)
        self.difficulty_combo.bind("<<ComboboxSelected>>", self._on_filter_combo_selected)

        # Sort selector (Stitch `SORT: Priority | Deadline | XP Reward`)
        self.sort_box = tk.Frame(self.filter_grid, bg=CARD_BG)
        tk.Label(
            self.sort_box,
            text="SORT BY",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(anchor="w", pady=(0, 3))
        self.sort_combo = ttk.Combobox(
            self.sort_box,
            textvariable=self.sort_var,
            values=list(self.SORT_OPTIONS),
            state="readonly",
            width=12,
            font=ThemeFonts.body_md(),
        )
        self.sort_combo.pack(fill="x", ipady=3)
        self.sort_combo.bind("<<ComboboxSelected>>", self._on_filter_combo_selected)

        # Daily completion status filter (shown when Daily tab is active)
        self.daily_status_box = tk.Frame(self.filter_grid, bg=CARD_BG)
        tk.Label(
            self.daily_status_box,
            text="TODAY'S STATUS",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(anchor="w", pady=(0, 3))
        self.daily_status_combo = ttk.Combobox(
            self.daily_status_box,
            textvariable=self.daily_status_var,
            values=list(self.DAILY_STATUS_OPTIONS),
            state="readonly",
            width=15,
            font=ThemeFonts.body_md(),
        )
        self.daily_status_combo.pack(fill="x", ipady=3)
        self.daily_status_combo.bind("<<ComboboxSelected>>", self._on_filter_combo_selected)

        # Reset filters button
        self.reset_btn_wrap = tk.Frame(self.filter_grid, bg=CARD_BG)
        BrutalistButton(
            self.reset_btn_wrap,
            text="RESET",
            command=self._reset_filters,
            variant="secondary",
            padx=10,
            pady=5,
            parent_bg=CARD_BG,
        ).pack(anchor="e")

        # 4. Dynamic Cards Grid/List Container
        self.list_container = tk.Frame(container, bg=bg)
        self.list_container.pack(fill="x")

        self._apply_responsive_chrome(self.scroll.viewport_width())

    def _on_filter_combo_selected(self, _event: tk.Event | None = None) -> None:  # type: ignore[type-arg]
        play_ui_sound("click")
        self._render_list()

    def _on_viewport_resize(self, width: int) -> None:
        if self.app.current_screen_name != "quests":
            return
        new_cols = 1 if self.view_mode == "list" else (2 if width >= 860 else 1)
        new_compact_ctrl = width < 980
        new_compact_filt = width < 1020
        chrome_changed = (
            new_compact_ctrl != self._compact_controls
            or new_compact_filt != self._compact_filters
        )
        grid_changed = new_cols != self._grid_columns

        if chrome_changed:
            self._apply_responsive_chrome(width)
        if grid_changed:
            self._grid_columns = new_cols
            self._render_list()
        if chrome_changed or grid_changed:
            self.app.mark_screen_clean("quests")

    def _apply_responsive_chrome(self, width: int) -> None:
        self._compact_controls = width < 980
        self._compact_filters = width < 1020
        self._grid_columns = 1 if self.view_mode == "list" else (2 if width >= 860 else 1)

        self.tabs.pack_forget()
        self.right_controls.pack_forget()
        if self._compact_controls:
            self.tabs.pack(anchor="w", pady=(0, 8))
            self.right_controls.pack(anchor="w")
        else:
            self.right_controls.pack(side="right")
            self.tabs.pack(side="left")

        self._sync_filter_controls()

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

    def cache_key(self, **context: object) -> tuple[object, ...]:
        width = self.scroll.viewport_width()
        target_tab = self._resolve_tab_key(context.get("tab"), self.active_tab)
        cols = 1 if self.view_mode == "list" else (2 if width >= 860 else 1)
        return (
            target_tab,
            self.view_mode,
            cols,
            width < 980,
            width < 1020,
            self.search_var.get(),
            self.category_var.get(),
            self.difficulty_var.get(),
            self.daily_status_var.get(),
            self.sort_var.get(),
        )

    def on_show(self, **context: object) -> None:
        resolved = self._resolve_tab_key(context.get("tab"), self.active_tab)
        if resolved != self.active_tab:
            self.active_tab = resolved
            self.tabs.select(resolved, notify=False)
        self._apply_responsive_chrome(self.scroll.viewport_width())
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        bg = get_main_bg()
        if str(self.cget("bg")) != bg:
            self.set_theme_bg(bg)
            return
        self._update_tab_counts()
        self._sync_filter_controls()
        self._render_list()
        self.app.mark_screen_clean("quests")

    def _on_tab_selected(self, key: str) -> None:
        self.active_tab = key
        self._sync_filter_controls()
        self._render_list()
        self.app.mark_screen_clean("quests")

    def _on_view_mode_selected(self, mode: str) -> None:
        self.view_mode = "list" if mode == "list" else "grid"
        self._grid_columns = (
            1 if self.view_mode == "list" else (2 if self.scroll.viewport_width() >= 860 else 1)
        )
        self._render_list()
        self.app.mark_screen_clean("quests")

    def _open_create_for_current_tab(self) -> None:
        q_type = "Daily" if self.active_tab == "daily" else "Normal"
        self.app.navigate("quest_form", mode="create", quest_type=q_type, return_to="quests")

    def _reset_filters(self) -> None:
        self.search_var.set("")
        self.category_var.set("All Categories")
        self.difficulty_var.set("All Difficulties")
        self.daily_status_var.set("All Statuses")
        self.sort_var.set("Newest")
        self._render_list()

    def _sync_filter_controls(self) -> None:
        for w in (
            self.search_box,
            self.cat_box,
            self.diff_box,
            self.sort_box,
            self.daily_status_box,
            self.reset_btn_wrap,
        ):
            w.grid_forget()

        for col in range(6):
            self.filter_grid.columnconfigure(col, weight=0)

        show_daily = self.active_tab == "daily"
        if not self._compact_filters:
            self.filter_grid.columnconfigure(0, weight=2)
            self.filter_grid.columnconfigure(1, weight=1)
            self.filter_grid.columnconfigure(2, weight=1)
            self.filter_grid.columnconfigure(3, weight=1)
            self.search_box.grid(row=0, column=0, sticky="ew", padx=(0, 10))
            self.cat_box.grid(row=0, column=1, sticky="ew", padx=(0, 10))
            self.diff_box.grid(row=0, column=2, sticky="ew", padx=(0, 10))
            self.sort_box.grid(row=0, column=3, sticky="ew", padx=(0, 10))
            if show_daily:
                self.filter_grid.columnconfigure(4, weight=1)
                self.daily_status_box.grid(row=0, column=4, sticky="ew", padx=(0, 10))
                self.reset_btn_wrap.grid(row=0, column=5, sticky="se")
            else:
                self.reset_btn_wrap.grid(row=0, column=4, sticky="se")
        else:
            self.filter_grid.columnconfigure(0, weight=1)
            self.filter_grid.columnconfigure(1, weight=1)
            self.filter_grid.columnconfigure(2, weight=1)
            self.filter_grid.columnconfigure(3, weight=0)
            self.search_box.grid(
                row=0, column=0, columnspan=3, sticky="ew", padx=(0, 10), pady=(0, 10)
            )
            self.reset_btn_wrap.grid(row=0, column=3, sticky="se", pady=(0, 10))
            self.cat_box.grid(row=1, column=0, sticky="ew", padx=(0, 10))
            self.diff_box.grid(row=1, column=1, sticky="ew", padx=(0, 10))
            self.sort_box.grid(row=1, column=2, columnspan=2, sticky="ew")
            if show_daily:
                self.daily_status_box.grid(
                    row=2, column=0, columnspan=4, sticky="ew", pady=(10, 0)
                )

    def _update_tab_counts(self) -> None:
        normal_count = len(self.app.quest_service.get_active_quests(include_archived=False))
        active_daily = len(self.app.quest_service.get_daily_quests(include_inactive=False))
        all_daily = self.app.quest_service.get_daily_quests(include_inactive=True)
        inactive_daily_count = sum(1 for dq in all_daily if not dq.is_active)
        history_count = len(
            self.app.quest_service.get_quest_history(include_hidden=False, include_archived=False)
        )
        archived_count = (
            len(self.app.quest_service.get_archived_quests())
            + len(self.app.quest_service.get_archived_history())
            + inactive_daily_count
        )

        all_count = normal_count + active_daily + history_count
        self.tabs.update_label("all", f"ALL ({all_count})")
        self.tabs.update_label("normal", f"ACTIVE ({normal_count})")
        self.tabs.update_label("daily", f"DAILY ({active_daily if active_daily else len(all_daily)})")
        self.tabs.update_label("history", f"COMPLETED ({history_count})")
        self.tabs.update_label("archived", f"ARCHIVED ({archived_count})")

    def _selected_category(self) -> str | None:
        val = self.category_var.get()
        return None if val == "All Categories" else val

    def _selected_difficulty(self) -> str | None:
        val = self.difficulty_var.get()
        return None if val == "All Difficulties" else val

    def _matches_search(self, title: str, description: str = "") -> bool:
        query = self.search_var.get().strip().lower()
        if not query:
            return True
        return query in title.lower() or query in description.lower()

    def _sort_normal_quests(self, quests: list[Quest]) -> list[Quest]:
        mode = self.sort_var.get()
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
        mode = self.sort_var.get()
        if mode == "Difficulty":
            return sorted(
                daily_quests,
                key=lambda d: (
                    not d.is_active,
                    self.DIFFICULTY_RANK.get(d.difficulty, 9),
                    d.id in completed_today_ids,
                ),
            )
        if mode == "XP Reward":
            return sorted(
                daily_quests,
                key=lambda d: (not d.is_active, -d.xp_reward, d.id in completed_today_ids),
            )
        return sorted(
            daily_quests,
            key=lambda item: (not item.is_active, item.id in completed_today_ids),
        )

    def _cancel_pending_card_batches(self) -> None:
        self._render_generation += 1
        if self._batch_after_id is not None:
            try:
                self.after_cancel(self._batch_after_id)
            except tk.TclError:
                pass
            self._batch_after_id = None

    def destroy(self) -> None:
        self._cancel_pending_card_batches()
        super().destroy()

    def _estimated_card_width(self) -> int:
        vp_w = self.scroll.viewport_width()
        pad = 16 if vp_w < 720 else 28
        inner_w = max(320, vp_w - 2 * pad)
        cols = 1 if self.view_mode == "list" else self._grid_columns
        if cols <= 1:
            return inner_w
        return max(260, (inner_w - 16) // 2)

    def _render_list(self) -> None:
        self._cancel_pending_card_batches()
        for child in self.list_container.winfo_children():
            child.destroy()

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

    # ------------------------------------------------------------------
    # Grid / List Layout Helper (Above-the-Fold Sync + Async Streaming)
    # ------------------------------------------------------------------

    def _place_card_slice(
        self,
        card_factories: list[Callable[[tk.Widget], QuestCard]],
        start_idx: int,
        end_idx: int,
        cols: int,
        row_gap: int,
    ) -> None:
        for idx in range(start_idx, min(end_idx, len(card_factories))):
            row = idx // cols
            col = idx % cols
            pad_l = 0 if col == 0 else 8
            pad_r = 0 if col == cols - 1 else 8
            card = card_factories[idx](self.list_container)
            card.grid(
                row=row,
                column=col,
                sticky="nsew",
                padx=(pad_l, pad_r),
                pady=(0, row_gap),
            )

    def _render_cards_grid(
        self,
        card_factories: list[Callable[[tk.Widget], QuestCard]],
    ) -> None:
        cols = 1 if self.view_mode == "list" else self._grid_columns
        for col in range(2):
            if col < cols:
                self.list_container.columnconfigure(col, weight=1, uniform="quest_grid")
            else:
                self.list_container.columnconfigure(col, weight=0, uniform="")

        row_gap = 10 if self.view_mode == "list" else 16
        total = len(card_factories)
        initial_end = min(total, self.INITIAL_SYNC_CARDS)
        self._place_card_slice(card_factories, 0, initial_end, cols, row_gap)

        if initial_end < total:
            gen = self._render_generation

            def _schedule_after_paint(next_idx: int) -> None:
                if gen != self._render_generation or not self.list_container.winfo_exists():
                    return
                self.list_container.update_idletasks()
                if gen != self._render_generation or not self.list_container.winfo_exists():
                    return
                self._batch_after_id = self.after(
                    20,
                    lambda ni=next_idx: _stream_next(ni),
                )

            def _stream_next(next_idx: int) -> None:
                self._batch_after_id = None
                if gen != self._render_generation or not self.list_container.winfo_exists():
                    return
                batch_end = min(total, next_idx + self.ASYNC_CARD_BATCH_SIZE)
                self._place_card_slice(card_factories, next_idx, batch_end, cols, row_gap)
                if batch_end < total:
                    _schedule_after_paint(batch_end)

            self._batch_after_id = self.after_idle(
                lambda ni=initial_end: _schedule_after_paint(ni)
            )

    # ------------------------------------------------------------------
    # Card Builders
    # ------------------------------------------------------------------

    def _make_normal_card(self, parent: tk.Widget, quest: Quest) -> QuestCard:
        qid = quest.id
        today_date = date.today()
        due_caption, urgency = format_deadline_caption(quest.deadline, today_date)
        is_urgent = urgency in ("overdue", "due_soon")

        if quest.is_archived:
            status_lbl, status_var = "ARCHIVED", "neutral"
        elif urgency == "overdue":
            status_lbl, status_var = "OVERDUE", "error"
        elif urgency == "due_soon":
            status_lbl, status_var = "DUE SOON", "yellow"
        else:
            status_lbl, status_var = "ACTIVE", "blue"

        meta_str = due_caption if due_caption else QuestCard.created_meta(quest.created_at)
        if quest.subtasks:
            prog_pct = quest.progress_percentage
            prog_lbl = f"{int(round(prog_pct))}% COMPLETE"
            sub_str = f"{quest.completed_subtasks_count}/{quest.total_subtasks_count} SUBTASKS"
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
                (
                    "RESTORE",
                    "primary",
                    lambda q_id=qid: self._handle_unarchive(q_id),
                    True,
                ),
                (
                    "OPEN ->",
                    "secondary",
                    lambda q_id=qid: self.app.navigate(
                        "quest_details",
                        quest_type="Normal",
                        quest_id=q_id,
                        return_to="quests",
                    ),
                    True,
                ),
                (
                    "DEL",
                    "destructive",
                    lambda q_id=qid, q_title=quest.title: self._handle_delete_normal(
                        q_id, q_title
                    ),
                    True,
                ),
            ]
        else:
            actions = [
                (
                    "COMPLETE",
                    "primary",
                    lambda q_id=qid: self._handle_complete_normal(q_id),
                    True,
                ),
                (
                    "OPEN ->",
                    "secondary",
                    lambda q_id=qid: self.app.navigate(
                        "quest_details",
                        quest_type="Normal",
                        quest_id=q_id,
                        return_to="quests",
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
                (
                    "ARCHIVE",
                    "secondary",
                    lambda q_id=qid: self._handle_archive(q_id),
                    True,
                ),
                (
                    "DEL",
                    "destructive",
                    lambda q_id=qid, q_title=quest.title: self._handle_delete_normal(
                        q_id, q_title
                    ),
                    True,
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
            estimated_width=self._estimated_card_width(),
            on_open=lambda q_id=qid: self.app.navigate(
                "quest_details",
                quest_type="Normal",
                quest_id=q_id,
                return_to="quests",
            ),
            actions=actions,
            parent_bg=get_main_bg(),
        )

    def _make_daily_card(
        self,
        parent: tk.Widget,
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
                (
                    "REACTIVATE",
                    "primary",
                    lambda d_id=dq_id: self._handle_reactivate_daily(d_id),
                    True,
                ),
                (
                    "OPEN ->",
                    "secondary",
                    lambda d_id=dq_id: self.app.navigate(
                        "quest_details",
                        quest_type="Daily",
                        quest_id=d_id,
                        return_to="quests",
                    ),
                    True,
                ),
            ]
        elif done_today:
            status_lbl, status_var = "COMPLETED", "ink"
            completed_bg = True
            prog_pct = 100.0
            prog_lbl = "100% DONE TODAY"
            actions = [
                ("DONE", "secondary", lambda: None, False),
                (
                    "OPEN ->",
                    "secondary",
                    lambda d_id=dq_id: self.app.navigate(
                        "quest_details",
                        quest_type="Daily",
                        quest_id=d_id,
                        return_to="quests",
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
                    lambda d_id=dq_id, d_title=dq.title: self._handle_deactivate_daily(
                        d_id, d_title
                    ),
                    True,
                ),
            ]
        else:
            status_lbl, status_var = "AVAILABLE", "blue"
            completed_bg = False
            prog_pct = 0.0
            prog_lbl = "0% TODAY"
            actions = [
                (
                    "COMPLETE",
                    "primary",
                    lambda d_id=dq_id: self._handle_complete_daily(d_id),
                    True,
                ),
                (
                    "OPEN ->",
                    "secondary",
                    lambda d_id=dq_id: self.app.navigate(
                        "quest_details",
                        quest_type="Daily",
                        quest_id=d_id,
                        return_to="quests",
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
                    lambda d_id=dq_id, d_title=dq.title: self._handle_deactivate_daily(
                        d_id, d_title
                    ),
                    True,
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
            estimated_width=self._estimated_card_width(),
            on_open=lambda d_id=dq_id: self.app.navigate(
                "quest_details",
                quest_type="Daily",
                quest_id=d_id,
                return_to="quests",
            ),
            actions=actions,
            parent_bg=get_main_bg(),
        )

    def _make_history_card(self, parent: tk.Widget, rec: QuestHistoryRecord) -> QuestCard:
        rid = rec.id
        sub_str = f"{len(rec.subtasks)}/{len(rec.subtasks)} SUBTASKS" if rec.subtasks else ""
        if rec.is_archived:
            actions = [
                (
                    "RESTORE",
                    "primary",
                    lambda r_id=rid: self._handle_unarchive(r_id),
                    True,
                ),
                (
                    "REVIEW ->",
                    "secondary",
                    lambda r_id=rid: self.app.navigate(
                        "quest_details",
                        quest_type="History",
                        quest_id=r_id,
                        return_to="quests",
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
                        "quest_details",
                        quest_type="History",
                        quest_id=r_id,
                        return_to="quests",
                    ),
                    True,
                ),
                (
                    "ARCHIVE",
                    "secondary",
                    lambda r_id=rid: self._handle_archive(r_id),
                    True,
                ),
                (
                    "HIDE",
                    "secondary",
                    lambda r_id=rid, r_title=rec.title: self._handle_hide_history(
                        r_id, r_title
                    ),
                    True,
                ),
            ]
        return QuestCard(
            parent,
            title=rec.title,
            category=rec.category,
            difficulty=rec.difficulty,
            xp_value=rec.xp_awarded,
            status_label="ARCHIVED" if rec.is_archived else "COMPLETED",
            status_variant="neutral" if rec.is_archived else "ink",
            quest_type_label="NORMAL",
            description=rec.description,
            meta_text=QuestCard.completed_meta(rec.completed_at),
            subtask_summary=sub_str,
            progress_percentage=100.0,
            progress_label="100% COMPLETE",
            completed_surface=not rec.is_archived,
            archived_surface=rec.is_archived,
            layout_mode=self.view_mode,
            estimated_width=self._estimated_card_width(),
            on_open=lambda r_id=rid: self.app.navigate(
                "quest_details",
                quest_type="History",
                quest_id=r_id,
                return_to="quests",
            ),
            actions=actions,
            parent_bg=get_main_bg(),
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
                    include_hidden=False,
                    include_archived=False,
                )
            )
            if (cat is None or rec.category == cat)
            and (diff is None or rec.difficulty == diff)
            and self._matches_search(rec.title, rec.description)
        ]
        sort_mode = self.sort_var.get()
        if sort_mode == "Difficulty":
            history_records.sort(key=lambda r: self.DIFFICULTY_RANK.get(r.difficulty, 9))
        elif sort_mode == "Deadline":
            history_records.sort(
                key=lambda r: (r.deadline is None, r.deadline or "9999-12-31", -r.xp_awarded)
            )
        elif sort_mode == "XP Reward":
            history_records.sort(key=lambda r: -r.xp_awarded)

        factories: list[Callable[[tk.Widget], QuestCard]] = []
        for q in normal_quests:
            factories.append(lambda parent, quest=q: self._make_normal_card(parent, quest))
        for dq in pending_daily:
            factories.append(
                lambda parent, d=dq, done_ids=completed_today_ids: self._make_daily_card(
                    parent, d, done_ids
                )
            )
        for dq in done_daily:
            factories.append(
                lambda parent, d=dq, done_ids=completed_today_ids: self._make_daily_card(
                    parent, d, done_ids
                )
            )
        for rec in history_records:
            factories.append(lambda parent, r=rec: self._make_history_card(parent, r))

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
            [lambda parent, quest=q: self._make_normal_card(parent, quest) for q in quests]
        )

    def _render_daily_quests(self) -> None:
        status_mode = self.daily_status_var.get()
        all_daily = self.app.quest_service.get_daily_quests(
            include_inactive=True,
            category=self._selected_category(),
            difficulty=self._selected_difficulty(),
        )
        completed_today_ids = self.app.quest_service.get_completed_daily_quest_ids()

        filtered = []
        for dq in all_daily:
            if not self._matches_search(dq.title, dq.description):
                continue
            done_today = dq.id in completed_today_ids
            if status_mode == "Available Today" and (not dq.is_active or done_today):
                continue
            if status_mode == "Completed Today" and (not dq.is_active or not done_today):
                continue
            if status_mode == "Active Only" and not dq.is_active:
                continue
            if status_mode == "Inactive Only" and dq.is_active:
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
                lambda parent, d=dq, done_ids=completed_today_ids: self._make_daily_card(
                    parent, d, done_ids
                )
                for dq in filtered
            ]
        )

    def _render_history(self) -> None:
        cat_filter = self._selected_category()
        diff_filter = self._selected_difficulty()
        records = list(
            reversed(
                self.app.quest_service.get_quest_history(
                    include_hidden=False,
                    include_archived=False,
                )
            )
        )

        filtered = []
        for rec in records:
            if cat_filter is not None and rec.category != cat_filter:
                continue
            if diff_filter is not None and rec.difficulty != diff_filter:
                continue
            if not self._matches_search(rec.title, rec.description):
                continue
            filtered.append(rec)

        if self.sort_var.get() == "Difficulty":
            filtered.sort(key=lambda r: self.DIFFICULTY_RANK.get(r.difficulty, 9))
        elif self.sort_var.get() == "XP Reward":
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
            [lambda parent, r=rec: self._make_history_card(parent, r) for rec in filtered]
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

        factories: list[Callable[[tk.Widget], QuestCard]] = []
        for q in archived_normal:
            factories.append(lambda parent, quest=q: self._make_normal_card(parent, quest))
        for r in archived_history:
            factories.append(lambda parent, rec=r: self._make_history_card(parent, rec))
        for dq in inactive_daily:
            factories.append(
                lambda parent, d=dq, done_ids=completed_today_ids: self._make_daily_card(
                    parent, d, done_ids
                )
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
        headline: str,
        body: str,
        cta_text: str,
        cta_cmd: Callable[[], None],
    ) -> None:
        bg = get_main_bg()
        self.list_container.columnconfigure(0, weight=1, uniform="")
        self.list_container.columnconfigure(1, weight=0, uniform="")

        card = BrutalistCard(self.list_container, bg=CARD_BG, parent_bg=bg, padding=28)
        card.grid(row=0, column=0, sticky="ew")

        tk.Label(
            card.body,
            text=headline.upper(),
            font=ThemeFonts.headline_md(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")
        desc = tk.Label(
            card.body,
            text=body,
            font=ThemeFonts.body_md(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
            justify="left",
        )
        desc.pack(fill="x", pady=(8, 16))
        bind_dynamic_wrap(desc, card.body, margin=48, min_wrap=180)
        BrutalistButton(
            card.body,
            text=cta_text,
            command=cta_cmd,
            variant="primary",
            parent_bg=CARD_BG,
        ).pack(anchor="w")

    # ------------------------------------------------------------------
    # Action Handlers
    # ------------------------------------------------------------------

    def _handle_complete_normal(self, quest_id: str) -> None:
        if self.app.complete_normal_quest_action(quest_id):
            self.refresh()

    def _handle_delete_normal(self, quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            f'Delete "{title}"?',
            f"Permanently delete active quest '{title}'?\n\n"
            "No history XP will be awarded for deleted quests.",
            confirm_text="DELETE QUEST",
            variant="destructive",
            eyebrow="DESTRUCTIVE ACTION",
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.delete_quest(quest_id)
            play_ui_sound("delete")
            self.app.refresh_shell_status()
            self.app.show_toast(f"Quest '{title}' deleted.", kind="success")
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_archive(self, quest_or_record_id: str) -> None:
        try:
            item = self.app.quest_service.archive_quest(quest_or_record_id)
            self.app.refresh_shell_status()
            self.app.show_toast(f"'{item.title}' moved to Archived.", kind="success")
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_unarchive(self, quest_or_record_id: str) -> None:
        try:
            item = self.app.quest_service.unarchive_quest(quest_or_record_id)
            self.app.refresh_shell_status()
            self.app.show_toast(f"'{item.title}' restored from Archived.", kind="success")
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_complete_daily(self, daily_quest_id: str) -> None:
        if self.app.complete_daily_quest_action(daily_quest_id):
            self.refresh()

    def _handle_deactivate_daily(self, daily_quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            f'Deactivate "{title}"?',
            f"Deactivate daily quest '{title}'?\n\n"
            "Previous completion records, streaks, and XP remain preserved.",
            confirm_text="DEACTIVATE",
            variant="destructive",
            eyebrow="DAILY HABIT STATUS",
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.deactivate_daily_quest(daily_quest_id)
            play_ui_sound("delete")
            self.app.refresh_shell_status()
            self.app.show_toast(f"Daily quest '{title}' deactivated.", kind="success")
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_reactivate_daily(self, daily_quest_id: str) -> None:
        try:
            dq = self.app.quest_service.reactivate_daily_quest(daily_quest_id)
            self.app.refresh_shell_status()
            self.app.show_toast(f"Daily quest '{dq.title}' reactivated.", kind="success")
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_hide_history(self, record_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            "Hide Completed Quest?",
            f"Hide '{title}' from visible Completed History?\n\n"
            "Your earned XP, level, streak, and statistics remain 100% preserved.",
            confirm_text="HIDE RECORD",
            variant="primary",
            eyebrow="HISTORY VISIBILITY",
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.hide_history_record(record_id)
            self.app.show_toast(
                f"'{title}' hidden from visible history (XP preserved).",
                kind="success",
            )
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")
