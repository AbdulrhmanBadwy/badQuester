"""Screen 02 — Quest Management modeled after Google Stitch `QuestManagement.html`."""

from __future__ import annotations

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
)
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    INK,
    MAIN_BG,
    MUTED_INK,
    PRIMARY_YELLOW,
    ThemeFonts,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class QuestsScreen(tk.Frame):
    """Displays All Quests (Normal + Daily), Normal, Daily, and Completed History in a Stitch grid."""

    DAILY_STATUS_OPTIONS: tuple[str, ...] = (
        "All Statuses",
        "Available Today",
        "Completed Today",
        "Active Only",
        "Inactive Only",
    )

    GRID_COLUMNS: int = 2

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        super().__init__(parent, bg=MAIN_BG, bd=0, highlightthickness=0)
        self.app = app

        self.active_tab: str = "all"
        self.search_var = tk.StringVar(value="")
        self.category_var = tk.StringVar(value="All Categories")
        self.difficulty_var = tk.StringVar(value="All Difficulties")
        self.daily_status_var = tk.StringVar(value="All Statuses")

        self.scroll = ScrollableFrame(self, bg=MAIN_BG, padding=28)
        self.scroll.pack(fill="both", expand=True)

        self._build_static_chrome()

    def _build_static_chrome(self) -> None:
        container = self.scroll.content

        # 1. Stitch Header Banner
        self.header = PageHeaderBanner(
            container,
            eyebrow="QUEST DIRECTORY",
            title_prefix="YOUR",
            accent_word="QUESTS",
            subtitle="View all normal and daily quests together, filter by category or difficulty, and track history.",
            cta_text="+ NEW QUEST",
            cta_command=self._open_create_for_current_tab,
        )
        self.header.pack(fill="x", pady=(0, 18))

        # 2. Top Controls Row: Section Tabs (All / Normal / Daily / Completed) + Quick Create
        top_controls = tk.Frame(container, bg=MAIN_BG)
        top_controls.pack(fill="x", pady=(0, 14))

        self.tabs = BrutalistTabs(
            top_controls,
            tabs=[
                ("all", "ALL (0)"),
                ("normal", "NORMAL (0)"),
                ("daily", "DAILY (0)"),
                ("history", "COMPLETED (0)"),
            ],
            on_select=self._on_tab_selected,
            initial_key=self.active_tab,
            parent_bg=MAIN_BG,
        )
        self.tabs.pack(side="left")

        quick_btns = tk.Frame(top_controls, bg=MAIN_BG)
        quick_btns.pack(side="right")
        BrutalistButton(
            quick_btns,
            text="+ NORMAL",
            command=lambda: self.app.navigate(
                "quest_form", mode="create", quest_type="Normal", return_to="quests"
            ),
            variant="secondary",
            padx=10,
            pady=6,
            parent_bg=MAIN_BG,
        ).pack(side="left", padx=(0, 8))
        BrutalistButton(
            quick_btns,
            text="+ DAILY",
            command=lambda: self.app.navigate(
                "quest_form", mode="create", quest_type="Daily", return_to="quests"
            ),
            variant="secondary",
            padx=10,
            pady=6,
            parent_bg=MAIN_BG,
        ).pack(side="left")

        # 3. Filter Bar Card (Search + Category + Difficulty + Daily Status)
        self.filter_card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=14)
        self.filter_card.pack(fill="x", pady=(0, 18))

        f_row = tk.Frame(self.filter_card.body, bg=CARD_BG)
        f_row.pack(fill="x")

        # Search input
        search_box = tk.Frame(f_row, bg=CARD_BG)
        search_box.pack(side="left", padx=(0, 12))
        tk.Label(
            search_box,
            text="SEARCH",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(anchor="w", pady=(0, 3))
        search_entry = tk.Entry(
            search_box,
            textvariable=self.search_var,
            font=ThemeFonts.body_md(),
            bg=MAIN_BG,
            fg=INK,
            relief="flat",
            width=24,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        search_entry.pack(ipady=4)
        search_entry.bind("<KeyRelease>", lambda _e: self._render_list())

        # Category filter
        cat_box = tk.Frame(f_row, bg=CARD_BG)
        cat_box.pack(side="left", padx=(0, 12))
        tk.Label(
            cat_box,
            text="CATEGORY",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(anchor="w", pady=(0, 3))
        self.category_combo = ttk.Combobox(
            cat_box,
            textvariable=self.category_var,
            values=["All Categories", *QUEST_CATEGORIES],
            state="readonly",
            width=16,
            font=ThemeFonts.body_md(),
        )
        self.category_combo.pack(ipady=3)
        self.category_combo.bind("<<ComboboxSelected>>", lambda _e: self._render_list())

        # Difficulty filter
        diff_box = tk.Frame(f_row, bg=CARD_BG)
        diff_box.pack(side="left", padx=(0, 12))
        tk.Label(
            diff_box,
            text="DIFFICULTY",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
        ).pack(anchor="w", pady=(0, 3))
        self.difficulty_combo = ttk.Combobox(
            diff_box,
            textvariable=self.difficulty_var,
            values=["All Difficulties", *DIFFICULTY_XP.keys()],
            state="readonly",
            width=15,
            font=ThemeFonts.body_md(),
        )
        self.difficulty_combo.pack(ipady=3)
        self.difficulty_combo.bind("<<ComboboxSelected>>", lambda _e: self._render_list())

        # Daily completion status filter (shown when Daily Quests tab is active)
        self.daily_status_box = tk.Frame(f_row, bg=CARD_BG)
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
            width=17,
            font=ThemeFonts.body_md(),
        )
        self.daily_status_combo.pack(ipady=3)
        self.daily_status_combo.bind("<<ComboboxSelected>>", lambda _e: self._render_list())

        # Reset filters button
        BrutalistButton(
            f_row,
            text="RESET",
            command=self._reset_filters,
            variant="secondary",
            padx=10,
            pady=5,
            parent_bg=CARD_BG,
        ).pack(side="right", anchor="s")

        # 4. Dynamic Cards Grid Container
        self.list_container = tk.Frame(container, bg=MAIN_BG)
        self.list_container.pack(fill="x")

    def on_show(self, **context: object) -> None:
        tab = context.get("tab")
        if isinstance(tab, str) and tab in ("all", "normal", "daily", "history"):
            self.active_tab = tab
            self.tabs.select(tab, notify=False)
        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        self._update_tab_counts()
        self._sync_filter_controls()
        self._render_list()

    def _on_tab_selected(self, key: str) -> None:
        self.active_tab = key
        self._sync_filter_controls()
        self._render_list()

    def _open_create_for_current_tab(self) -> None:
        q_type = "Daily" if self.active_tab == "daily" else "Normal"
        self.app.navigate("quest_form", mode="create", quest_type=q_type, return_to="quests")

    def _reset_filters(self) -> None:
        self.search_var.set("")
        self.category_var.set("All Categories")
        self.difficulty_var.set("All Difficulties")
        self.daily_status_var.set("All Statuses")
        self._render_list()

    def _sync_filter_controls(self) -> None:
        if self.active_tab == "daily":
            self.daily_status_box.pack(side="left", padx=(0, 12))
        else:
            self.daily_status_box.pack_forget()

    def _update_tab_counts(self) -> None:
        normal_count = len(self.app.quest_service.get_active_quests())
        daily_count = len(self.app.quest_service.get_daily_quests(include_inactive=True))
        history_count = len(self.app.quest_service.get_quest_history(include_hidden=False))

        self.tabs.update_label("all", f"ALL ({normal_count + daily_count})")
        self.tabs.update_label("normal", f"NORMAL ({normal_count})")
        self.tabs.update_label("daily", f"DAILY ({daily_count})")
        self.tabs.update_label("history", f"COMPLETED ({history_count})")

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

    def _render_list(self) -> None:
        for child in self.list_container.winfo_children():
            child.destroy()

        if self.active_tab == "all":
            self._render_all_quests()
        elif self.active_tab == "normal":
            self._render_normal_quests()
        elif self.active_tab == "daily":
            self._render_daily_quests()
        else:
            self._render_history()

    # ------------------------------------------------------------------
    # Grid Layout Helper (Stitch Equal-Height Multi-Column Card Grid)
    # ------------------------------------------------------------------

    def _render_cards_grid(
        self,
        card_factories: list[Callable[[tk.Widget], QuestCard]],
    ) -> None:
        cols = self.GRID_COLUMNS
        for col in range(cols):
            self.list_container.columnconfigure(col, weight=1, uniform="quest_grid")

        for idx, factory in enumerate(card_factories):
            row = idx // cols
            col = idx % cols
            pad_l = 0 if col == 0 else 8
            pad_r = 0 if col == cols - 1 else 8
            card = factory(self.list_container)
            card.grid(
                row=row,
                column=col,
                sticky="nsew",
                padx=(pad_l, pad_r),
                pady=(0, 16),
            )

    # ------------------------------------------------------------------
    # Card Builders
    # ------------------------------------------------------------------

    def _make_normal_card(self, parent: tk.Widget, quest: Quest) -> QuestCard:
        qid = quest.id
        return QuestCard(
            parent,
            title=quest.title,
            category=quest.category,
            difficulty=quest.difficulty,
            xp_value=quest.xp_reward,
            status_label="ACTIVE",
            status_variant="blue",
            quest_type_label="NORMAL",
            description=quest.description,
            meta_text=QuestCard.created_meta(quest.created_at),
            progress_percentage=0.0,
            progress_label="0% COMPLETE",
            on_open=lambda q_id=qid: self.app.navigate(
                "quest_details",
                quest_type="Normal",
                quest_id=q_id,
                return_to="quests",
            ),
            actions=[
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
                    "DEL",
                    "destructive",
                    lambda q_id=qid, q_title=quest.title: self._handle_delete_normal(
                        q_id, q_title
                    ),
                    True,
                ),
            ],
            parent_bg=MAIN_BG,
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
            on_open=lambda d_id=dq_id: self.app.navigate(
                "quest_details",
                quest_type="Daily",
                quest_id=d_id,
                return_to="quests",
            ),
            actions=actions,
            parent_bg=MAIN_BG,
        )

    def _make_history_card(self, parent: tk.Widget, rec: QuestHistoryRecord) -> QuestCard:
        rid = rec.id
        return QuestCard(
            parent,
            title=rec.title,
            category=rec.category,
            difficulty=rec.difficulty,
            xp_value=rec.xp_awarded,
            status_label="COMPLETED",
            status_variant="ink",
            quest_type_label="NORMAL",
            meta_text=QuestCard.completed_meta(rec.completed_at),
            progress_percentage=100.0,
            progress_label="100% COMPLETE",
            completed_surface=True,
            actions=[
                (
                    "REMOVE FROM HISTORY",
                    "secondary",
                    lambda r_id=rid, r_title=rec.title: self._handle_hide_history(
                        r_id, r_title
                    ),
                    True,
                ),
            ],
            parent_bg=MAIN_BG,
        )

    # ------------------------------------------------------------------
    # Tab Renderers
    # ------------------------------------------------------------------

    def _render_all_quests(self) -> None:
        cat = self._selected_category()
        diff = self._selected_difficulty()

        normal_quests = [
            q
            for q in self.app.quest_service.get_active_quests(category=cat, difficulty=diff)
            if self._matches_search(q.title, q.description)
        ]
        daily_quests = [
            dq
            for dq in self.app.quest_service.get_daily_quests(
                include_inactive=True, category=cat, difficulty=diff
            )
            if self._matches_search(dq.title, dq.description)
        ]
        completed_today_ids = self.app.quest_service.get_completed_daily_quest_ids()
        daily_quests.sort(key=lambda item: (not item.is_active, item.id in completed_today_ids))

        factories: list[Callable[[tk.Widget], QuestCard]] = []
        for q in normal_quests:
            factories.append(lambda parent, quest=q: self._make_normal_card(parent, quest))
        for dq in daily_quests:
            factories.append(
                lambda parent, d=dq, done_ids=completed_today_ids: self._make_daily_card(
                    parent, d, done_ids
                )
            )

        if not factories:
            self._render_empty_state(
                headline="NO ACTIVE QUESTS YET.",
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
        quests = [
            q
            for q in self.app.quest_service.get_active_quests(
                category=self._selected_category(),
                difficulty=self._selected_difficulty(),
            )
            if self._matches_search(q.title, q.description)
        ]

        if not quests:
            self._render_empty_state(
                headline="NO MATCHING NORMAL QUESTS",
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

        filtered.sort(key=lambda item: (not item.is_active, item.id in completed_today_ids))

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
        records = list(reversed(self.app.quest_service.get_quest_history(include_hidden=False)))

        filtered = []
        for rec in records:
            if cat_filter is not None and rec.category != cat_filter:
                continue
            if diff_filter is not None and rec.difficulty != diff_filter:
                continue
            if not self._matches_search(rec.title):
                continue
            filtered.append(rec)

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

    def _render_empty_state(
        self,
        headline: str,
        body: str,
        cta_text: str,
        cta_cmd: object,
    ) -> None:
        empty = BrutalistCard(self.list_container, bg=CARD_BG, parent_bg=MAIN_BG, padding=28)
        empty.pack(fill="x")

        icon_box = tk.Frame(
            empty.body,
            width=44,
            height=44,
            bg=PRIMARY_YELLOW,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
        )
        icon_box.pack_propagate(False)
        icon_box.pack(anchor="center", pady=(0, 12))
        tk.Label(
            icon_box,
            text="//",
            font=ThemeFonts.mono_md(),
            bg=PRIMARY_YELLOW,
            fg=INK,
        ).place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            empty.body,
            text=headline,
            font=ThemeFonts.headline_md(),
            bg=CARD_BG,
            fg=INK,
        ).pack(anchor="center")
        tk.Label(
            empty.body,
            text=body,
            font=ThemeFonts.body_md(),
            bg=CARD_BG,
            fg=MUTED_INK,
            justify="center",
            wraplength=520,
        ).pack(anchor="center", pady=(6, 16))
        BrutalistButton(
            empty.body,
            text=cta_text,
            command=cta_cmd,  # type: ignore[arg-type]
            variant="primary",
            parent_bg=CARD_BG,
        ).pack(anchor="center")

    # ------------------------------------------------------------------
    # Action Handlers
    # ------------------------------------------------------------------

    def _handle_complete_normal(self, quest_id: str) -> None:
        if self.app.complete_normal_quest_action(quest_id):
            self.refresh()

    def _handle_delete_normal(self, quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            "Confirm Quest Deletion",
            f"Permanently delete active quest '{title}'?\n\n"
            "No XP will be awarded for an incomplete deleted quest.",
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.delete_quest(quest_id)
            self.app.refresh_shell_status()
            self.app.show_toast(f"Quest '{title}' deleted.", kind="success")
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _handle_complete_daily(self, daily_quest_id: str) -> None:
        if self.app.complete_daily_quest_action(daily_quest_id):
            self.refresh()

    def _handle_deactivate_daily(self, daily_quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            "Confirm Daily Quest Deactivation",
            f"Deactivate daily quest '{title}'?\n\n"
            "Previous completion records and earned XP will be preserved, "
            "and you can reactivate it at any time.",
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.deactivate_daily_quest(daily_quest_id)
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
            "Remove From Visible History",
            f"Hide '{title}' from the visible Completed History list?\n\n"
            "Your earned XP, level, streak, and telemetry statistics will NOT be affected.",
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.hide_history_record(record_id)
            self.app.show_toast(f"'{title}' hidden from visible history.", kind="success")
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")
