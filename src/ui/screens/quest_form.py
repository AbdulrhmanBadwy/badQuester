"""Screen 03 — Create / Edit Quest modeled after Google Stitch `03-create-edit-quest.html`."""

from __future__ import annotations

from datetime import date, timedelta
from typing import TYPE_CHECKING, Callable
import tkinter as tk
from tkinter import ttk

from src.models import DIFFICULTY_XP, QUEST_CATEGORIES, allocate_subtask_xp
from src.services import QuestServiceError
from src.ui.components import (
    BrutalistBadge,
    BrutalistButton,
    BrutalistCard,
    BrutalistTabs,
    PageHeaderBanner,
    ScrollableFrame,
    SectionEyebrow,
    bind_dynamic_wrap,
)
from src.ui.sound import play_ui_sound
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    ERROR_BG,
    INK,
    MUTED_INK,
    ON_ERROR_BG,
    ON_PRIMARY_YELLOW,
    PRIMARY_YELLOW,
    SECONDARY_BG,
    ThemeFonts,
    get_input_bg,
    get_main_bg,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class QuestFormScreen(tk.Frame):
    """Shared validated 4-section form for creating/editing Normal and Daily quests."""

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        bg = get_main_bg()
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)
        self.app = app

        self.mode: str = "create"
        self.quest_type: str = "Normal"
        self.quest_id: str | None = None
        self.return_to: str = "quests"

        self.title_var = tk.StringVar(value="")
        self.category_var = tk.StringVar(value=QUEST_CATEGORIES[0])
        self.difficulty_var = tk.StringVar(value="Medium")
        self.start_date_var = tk.StringVar(value="")
        self.deadline_var = tk.StringVar(value="")
        self.subtask_vars: list[tk.StringVar] = []
        self._subtask_ids: list[str | None] = []

        self.scroll = ScrollableFrame(self, bg=bg, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self._compact_cls: bool = False
        self.scroll.set_resize_callback(self._on_viewport_resize)

        self.description_text: tk.Text | None = None
        self.xp_preview_label: tk.Label | None = None
        self.split_xp_hint_label: tk.Label | None = None
        self.subtasks_list_frame: tk.Frame | None = None
        self._subtask_xp_badges: list[BrutalistBadge] = []
        self._subtask_inputs: list[tk.Text] = []
        self._subtask_sync_fns: list[Callable[[], None]] = []
        self._subtask_var_traces: list[tuple[tk.StringVar, str]] = []
        self.error_frame: tk.Frame | None = None
        self.error_label: tk.Label | None = None
        self._first_section: tk.Widget | None = None

    def set_theme_bg(self, bg: str) -> None:
        self.configure(bg=bg)
        self.scroll.set_bg(bg)

    def _on_viewport_resize(self, width: int) -> None:
        new_compact = width < 780
        if new_compact != self._compact_cls and self.app.current_screen_name == "quest_form":
            self._compact_cls = new_compact
            self.refresh()

    def on_show(self, **context: object) -> None:
        mode = context.get("mode", "create")
        self.mode = mode if mode in ("create", "edit") else "create"

        q_type = context.get("quest_type", "Normal")
        self.quest_type = "Daily" if str(q_type).lower() == "daily" else "Normal"

        q_id = context.get("quest_id")
        self.quest_id = str(q_id) if isinstance(q_id, str) and q_id else None

        ret = context.get("return_to", "quests")
        self.return_to = str(ret) if isinstance(ret, str) and ret in self.app.screens else "quests"

        initial_description = ""
        self.start_date_var.set("")
        self.deadline_var.set("")
        self.subtask_vars = []
        self._subtask_ids = []
        self._original = None

        if self.mode == "edit" and self.quest_id is not None:
            try:
                if self.quest_type == "Normal":
                    quest = self.app.quest_service.get_quest(self.quest_id)
                    self.title_var.set(quest.title)
                    self.category_var.set(quest.category)
                    self.difficulty_var.set(quest.difficulty)
                    self.start_date_var.set(quest.start_date or "")
                    self.deadline_var.set(quest.deadline or "")
                    self.subtask_vars = [tk.StringVar(value=st.title) for st in quest.subtasks]
                    self._subtask_ids = [st.id for st in quest.subtasks]
                    self._original = quest
                    initial_description = quest.description
                else:
                    dq = self.app.quest_service.get_daily_quest(self.quest_id)
                    if not dq.is_active:
                        self.app.show_toast(
                            "Inactive daily quests must be reactivated before editing.",
                            kind="error",
                        )
                        self._navigate_back()
                        return
                    self.title_var.set(dq.title)
                    self.category_var.set(dq.category)
                    self.difficulty_var.set(dq.difficulty)
                    initial_description = dq.description
            except QuestServiceError as exc:
                self.app.show_toast(str(exc), kind="error")
                self._navigate_back()
                return
        else:
            self.mode = "create"
            self.quest_id = None
            self.title_var.set("")
            self.category_var.set(QUEST_CATEGORIES[0])
            self.difficulty_var.set("Medium")
            initial_description = ""

        self._render_form(initial_description)
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        self._sync_all_subtask_inputs()
        desc = self._get_description_value()
        self._render_form(desc)

    def _render_form(self, description_value: str) -> None:
        bg = get_main_bg()
        in_bg = get_input_bg()
        self.set_theme_bg(bg)

        container = self.scroll.content
        for child in container.winfo_children():
            child.destroy()

        # Contextual Back Bar
        back_bar = tk.Frame(container, bg=bg)
        back_bar.pack(fill="x", pady=(0, 14))
        BrutalistButton(
            back_bar,
            text="<- CANCEL & RETURN",
            command=self._navigate_back,
            variant="secondary",
            padx=12,
            pady=5,
            parent_bg=bg,
        ).pack(side="left")

        # Page Title Banner
        if self.mode == "edit":
            PageHeaderBanner(
                container,
                eyebrow=f"MISSION EDITOR · {self.quest_type.upper()} QUEST",
                title_prefix="EDIT",
                accent_word="QUEST",
                subtitle=(
                    "Update mission identity, classification, timeline dates, or subtasks."
                ),
                bg=bg,
            ).pack(fill="x", pady=(0, 20))
        else:
            PageHeaderBanner(
                container,
                eyebrow="NEW MISSION BRIEF",
                title_prefix="CREATE",
                accent_word="NEW QUEST",
                subtitle=(
                    "Define your next structured mission with optional timeline and subtasks, "
                    "or create a recurring daily habit."
                ),
                bg=bg,
            ).pack(fill="x", pady=(0, 20))

        # Validation Error Box (hidden until validation fails)
        self.error_frame = tk.Frame(
            container,
            bg=ERROR_BG,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=14,
            pady=10,
        )
        self.error_label = tk.Label(
            self.error_frame,
            text="",
            font=ThemeFonts.label_md(),
            bg=ERROR_BG,
            fg=ON_ERROR_BG,
            anchor="w",
        )
        self.error_label.pack(fill="x")

        # ------------------------------------------------------------------
        # Section 01: Quest Type & Mission Identity
        # ------------------------------------------------------------------
        sec1 = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
        sec1.pack(fill="x", pady=(0, 20))
        self._first_section = sec1

        hdr1 = tk.Frame(sec1.body, bg=CARD_BG)
        hdr1.pack(fill="x")
        SectionEyebrow(hdr1, text="01 · MISSION IDENTITY", bg=CARD_BG).pack(side="left")
        if self.mode == "edit" and self.quest_id:
            BrutalistBadge(hdr1, text=f"ID: {self.quest_id}", variant="neutral").pack(side="right")
        tk.Frame(sec1.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

        tk.Label(
            sec1.body,
            text="QUEST TYPE *",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        if self.mode == "create":
            type_row = tk.Frame(sec1.body, bg=CARD_BG)
            type_row.pack(fill="x", pady=(0, 16))
            type_tabs = BrutalistTabs(
                type_row,
                tabs=[
                    ("Normal", "NORMAL QUEST (ONE-TIME)"),
                    ("Daily", "DAILY QUEST (RECURRING)"),
                ],
                on_select=self._on_type_changed,
                initial_key=self.quest_type,
                parent_bg=CARD_BG,
            )
            type_tabs.pack(side="left")
        else:
            locked_row = tk.Frame(sec1.body, bg=CARD_BG)
            locked_row.pack(fill="x", pady=(0, 16))
            BrutalistBadge(
                locked_row,
                text=f"{self.quest_type.upper()} QUEST (LOCKED IN EDIT MODE)",
                variant="ink" if self.quest_type == "Daily" else "blue",
                padx=10,
                pady=4,
            ).pack(side="left")

        tk.Label(
            sec1.body,
            text="QUEST TITLE *",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        title_entry = tk.Entry(
            sec1.body,
            textvariable=self.title_var,
            font=ThemeFonts.body_lg(),
            bg=in_bg,
            fg=INK,
            relief="flat",
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        title_entry.pack(fill="x", ipady=7)
        tk.Label(
            sec1.body,
            text="Required. Keep mission titles clear and action-oriented.",
            font=ThemeFonts.body_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(4, 16))

        tk.Label(
            sec1.body,
            text="DESCRIPTION & ACCEPTANCE CRITERIA (OPTIONAL)",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.description_text = tk.Text(
            sec1.body,
            height=4,
            font=ThemeFonts.body_md(),
            bg=in_bg,
            fg=INK,
            relief="flat",
            wrap="word",
            undo=True,
            padx=10,
            pady=8,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        self.description_text.pack(fill="x")
        if description_value:
            self.description_text.insert("1.0", description_value)
            self.description_text.edit_reset()

        # ------------------------------------------------------------------
        # Section 02: Classification & Automatic Fixed XP Reward
        # ------------------------------------------------------------------
        sec2 = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
        sec2.pack(fill="x", pady=(0, 20))

        SectionEyebrow(sec2.body, text="02 · CLASSIFICATION & XP REWARD", bg=CARD_BG).pack(
            anchor="w"
        )
        tk.Frame(sec2.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

        self._compact_cls = self.scroll.viewport_width() < 780
        grid = tk.Frame(sec2.body, bg=CARD_BG)
        grid.pack(fill="x")
        if self._compact_cls:
            grid.columnconfigure(0, weight=1)
        else:
            for col in range(3):
                grid.columnconfigure(col, weight=1, uniform="cls")

        cat_col = tk.Frame(grid, bg=CARD_BG)
        if self._compact_cls:
            cat_col.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        else:
            cat_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Label(
            cat_col,
            text="CATEGORY *",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))
        cat_combo = ttk.Combobox(
            cat_col,
            textvariable=self.category_var,
            values=list(QUEST_CATEGORIES),
            state="readonly",
            font=ThemeFonts.body_md(),
        )
        cat_combo.pack(fill="x", ipady=5)
        cat_combo.bind("<<ComboboxSelected>>", lambda _e: play_ui_sound("click"))

        diff_col = tk.Frame(grid, bg=CARD_BG)
        if self._compact_cls:
            diff_col.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        else:
            diff_col.grid(row=0, column=1, sticky="nsew", padx=10)
        tk.Label(
            diff_col,
            text="DIFFICULTY *",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))
        diff_combo = ttk.Combobox(
            diff_col,
            textvariable=self.difficulty_var,
            values=list(DIFFICULTY_XP.keys()),
            state="readonly",
            font=ThemeFonts.body_md(),
        )
        diff_combo.pack(fill="x", ipady=5)
        diff_combo.bind(
            "<<ComboboxSelected>>",
            lambda _e: (play_ui_sound("click"), self._update_xp_preview()),
        )

        xp_col = tk.Frame(grid, bg=CARD_BG)
        if self._compact_cls:
            xp_col.grid(row=2, column=0, sticky="nsew")
        else:
            xp_col.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
        tk.Label(
            xp_col,
            text="XP REWARD (FIXED BY DIFFICULTY)",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        xp_box = tk.Frame(
            xp_col,
            bg=PRIMARY_YELLOW,
            highlightbackground=INK,
            highlightthickness=BORDER_WIDTH,
            padx=12,
            pady=6,
        )
        xp_box.pack(fill="x")
        self.xp_preview_label = tk.Label(
            xp_box,
            text="+25 XP",
            font=ThemeFonts.mono_md(),
            bg=PRIMARY_YELLOW,
            fg=ON_PRIMARY_YELLOW,
            anchor="w",
        )
        self.xp_preview_label.pack(fill="x")

        self.split_xp_hint_label = tk.Label(
            sec2.body,
            text="Easy = +10 XP · Medium = +25 XP · Hard = +50 XP (assigned automatically).",
            font=ThemeFonts.body_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        )
        self.split_xp_hint_label.pack(fill="x", pady=(12, 0))

        # ------------------------------------------------------------------
        # Sections 03 & 04: Timeline & Subtasks Checklist (Normal Quests)
        # ------------------------------------------------------------------
        if self.quest_type == "Normal":
            self._build_timeline_section(container, bg, in_bg)
            self._build_subtasks_section(container, bg, in_bg)
        else:
            self._clear_subtask_traces()
            self.subtasks_list_frame = None
            self._subtask_xp_badges = []
            self._subtask_inputs = []
            self._subtask_sync_fns = []

        self._update_xp_preview()

        # ------------------------------------------------------------------
        # Form Actions Bar
        # ------------------------------------------------------------------
        actions_row = tk.Frame(container, bg=bg)
        actions_row.pack(fill="x", pady=(4, 0))

        save_text = "SAVE CHANGES ->" if self.mode == "edit" else "SAVE QUEST ->"
        BrutalistButton(
            actions_row,
            text=save_text,
            command=self._handle_save,
            variant="primary",
            padx=22,
            pady=10,
            parent_bg=bg,
        ).pack(side="right")

        self.clear_button: BrutalistButton | None = None
        if self.mode == "create":
            self.clear_button = BrutalistButton(
                actions_row,
                text="CLEAR FORM",
                command=self._handle_clear,
                variant="secondary",
                padx=16,
                pady=10,
                parent_bg=bg,
                click_sound="delete",
            )
            self.clear_button.pack(side="right", padx=(0, 12))

        BrutalistButton(
            actions_row,
            text="CANCEL",
            command=self._navigate_back,
            variant="secondary",
            padx=16,
            pady=10,
            parent_bg=bg,
        ).pack(side="right", padx=(0, 12))

    def _build_timeline_section(self, container: tk.Frame, bg: str, in_bg: str) -> None:
        sec3 = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
        sec3.pack(fill="x", pady=(0, 20))

        SectionEyebrow(sec3.body, text="03 · TIMELINE (OPTIONAL)", bg=CARD_BG).pack(anchor="w")
        tk.Frame(sec3.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

        t_grid = tk.Frame(sec3.body, bg=CARD_BG)
        t_grid.pack(fill="x")
        if self._compact_cls:
            t_grid.columnconfigure(0, weight=1)
        else:
            t_grid.columnconfigure(0, weight=1, uniform="tl")
            t_grid.columnconfigure(1, weight=1, uniform="tl")

        # Start Date
        s_col = tk.Frame(t_grid, bg=CARD_BG)
        if self._compact_cls:
            s_col.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        else:
            s_col.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        tk.Label(
            s_col,
            text="START DATE (YYYY-MM-DD)",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))
        tk.Entry(
            s_col,
            textvariable=self.start_date_var,
            font=ThemeFonts.mono_md(),
            bg=in_bg,
            fg=INK,
            relief="flat",
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        ).pack(fill="x", ipady=6)

        s_btns = tk.Frame(s_col, bg=CARD_BG)
        s_btns.pack(anchor="w", pady=(6, 0))
        BrutalistButton(
            s_btns,
            text="TODAY",
            command=lambda: self.start_date_var.set(date.today().isoformat()),
            variant="secondary",
            padx=8,
            pady=2,
            parent_bg=CARD_BG,
        ).pack(side="left", padx=(0, 6))
        BrutalistButton(
            s_btns,
            text="CLEAR",
            command=lambda: self.start_date_var.set(""),
            variant="secondary",
            padx=8,
            pady=2,
            parent_bg=CARD_BG,
        ).pack(side="left")

        # Deadline
        d_col = tk.Frame(t_grid, bg=CARD_BG)
        if self._compact_cls:
            d_col.grid(row=1, column=0, sticky="nsew")
        else:
            d_col.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        tk.Label(
            d_col,
            text="DEADLINE (YYYY-MM-DD)",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))
        tk.Entry(
            d_col,
            textvariable=self.deadline_var,
            font=ThemeFonts.mono_md(),
            bg=in_bg,
            fg=INK,
            relief="flat",
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        ).pack(fill="x", ipady=6)

        d_btns = tk.Frame(d_col, bg=CARD_BG)
        d_btns.pack(anchor="w", pady=(6, 0))
        for lbl, delta_days in (("TODAY", 0), ("+3D", 3), ("+7D", 7)):
            BrutalistButton(
                d_btns,
                text=lbl,
                command=lambda dd=delta_days: self.deadline_var.set(
                    (date.today() + timedelta(days=dd)).isoformat()
                ),
                variant="secondary",
                padx=8,
                pady=2,
                parent_bg=CARD_BG,
            ).pack(side="left", padx=(0, 6))
        BrutalistButton(
            d_btns,
            text="CLEAR",
            command=lambda: self.deadline_var.set(""),
            variant="secondary",
            padx=8,
            pady=2,
            parent_bg=CARD_BG,
        ).pack(side="left")

    def _build_subtasks_section(self, container: tk.Frame, bg: str, _in_bg: str) -> None:
        sec4 = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
        sec4.pack(fill="x", pady=(0, 20))

        hdr4 = tk.Frame(sec4.body, bg=CARD_BG)
        hdr4.pack(fill="x")
        SectionEyebrow(hdr4, text="04 · SUBTASKS CHECKLIST (OPTIONAL)", bg=CARD_BG).pack(
            side="left"
        )
        BrutalistButton(
            hdr4,
            text="+ ADD SUBTASK",
            command=lambda: self.add_subtask_row("", focus=True),
            variant="yellow_hover",
            padx=12,
            pady=5,
            parent_bg=CARD_BG,
        ).pack(side="right")

        tk.Frame(sec4.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 12))

        hdr_help = tk.Label(
            sec4.body,
            text=(
                "Break complex missions into checkable steps. The quest's XP reward is "
                "automatically divided across subtasks. Press Enter to add a subtask · "
                "Shift+Enter for a new line."
            ),
            font=ThemeFonts.body_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
            justify="left",
        )
        hdr_help.pack(fill="x", pady=(0, 12))
        bind_dynamic_wrap(hdr_help, sec4.body, margin=44, min_wrap=180)

        self.subtasks_list_frame = tk.Frame(sec4.body, bg=CARD_BG)
        self.subtasks_list_frame.pack(fill="x")
        self._rebuild_subtask_rows()

    @staticmethod
    def _calc_subtask_height(text: str) -> int:
        """Compute visible line height (1..10) for a multi-line subtask input."""
        return max(1, min(10, text.count("\n") + 1))

    def _clear_subtask_traces(self) -> None:
        for var, trace_id in self._subtask_var_traces:
            try:
                var.trace_remove("write", trace_id)
            except tk.TclError:
                pass
        self._subtask_var_traces = []

    def _sync_all_subtask_inputs(self) -> None:
        """Synchronously flush any un-drained edits from live subtask Text widgets into StringVars."""
        for sync_fn in list(self._subtask_sync_fns):
            sync_fn()

    def add_subtask_row(
        self,
        title: str = "",
        index: int | None = None,
        focus: bool = False,
    ) -> tk.StringVar:
        """Insert or append a subtask input row, recalculate split-XP badges, and optionally focus it."""
        self._sync_all_subtask_inputs()
        var = tk.StringVar(value=title)
        if index is None or index >= len(self.subtask_vars):
            self.subtask_vars.append(var)
            target_idx = len(self.subtask_vars) - 1
        else:
            target_idx = max(0, index)
            self.subtask_vars.insert(target_idx, var)
        self._subtask_ids.insert(target_idx, None)
        self._rebuild_subtask_rows()
        self._update_xp_preview()
        if focus and 0 <= target_idx < len(self._subtask_inputs):
            target_widget = self._subtask_inputs[target_idx]
            if target_widget.winfo_exists():
                target_widget.focus_set()
        return var

    def remove_subtask_row(self, index: int) -> None:
        self._sync_all_subtask_inputs()
        if 0 <= index < len(self.subtask_vars):
            del self.subtask_vars[index]
            del self._subtask_ids[index]
            self._rebuild_subtask_rows()
            self._update_xp_preview()

    @staticmethod
    def _insert_subtask_newline(
        subtask_text: tk.Text,
        sync_fn: object,
    ) -> str:
        try:
            if subtask_text.tag_ranges("sel"):
                subtask_text.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        subtask_text.insert("insert", "\n")
        subtask_text.see("insert")
        if callable(sync_fn):
            sync_fn()
        return "break"

    def _on_subtask_return(
        self,
        event: tk.Event,  # type: ignore[type-arg]
        index: int,
        subtask_text: tk.Text,
        sync_fn: object,
    ) -> str:
        state = int(getattr(event, "state", 0) or 0)
        # Shift+Enter inserts a new line inside the current subtask.
        if state & 0x0001:
            return self._insert_subtask_newline(subtask_text, sync_fn)
        # Ignore Ctrl/Alt-modified Return combinations.
        if state & 0x2000C:
            return "break"
        if callable(sync_fn):
            sync_fn()
        self.add_subtask_row("", index=index + 1, focus=True)
        return "break"

    @staticmethod
    def _focus_adjacent_widget(widget: tk.Widget, forward: bool) -> str:
        target = widget.tk_focusNext() if forward else widget.tk_focusPrev()
        if target is not None:
            target.focus_set()
        return "break"

    def _rebuild_subtask_rows(self) -> None:
        self._clear_subtask_traces()
        self._subtask_xp_badges = []
        self._subtask_inputs = []
        self._subtask_sync_fns = []
        if self.subtasks_list_frame is None or not self.subtasks_list_frame.winfo_exists():
            return
        for child in self.subtasks_list_frame.winfo_children():
            child.destroy()

        if not self.subtask_vars:
            empty_box = tk.Frame(
                self.subtasks_list_frame,
                bg=SECONDARY_BG,
                highlightbackground=INK,
                highlightthickness=1,
                padx=12,
                pady=10,
            )
            empty_box.pack(fill="x")
            tk.Label(
                empty_box,
                text="NO SUBTASKS ADDED — QUEST COMPLETES AS A SINGLE MISSION.",
                font=ThemeFonts.mono_sm(),
                bg=SECONDARY_BG,
                fg=MUTED_INK,
                anchor="w",
            ).pack(fill="x")
            return

        in_bg = get_input_bg()
        total_xp = DIFFICULTY_XP.get(self.difficulty_var.get(), 25)
        shares = allocate_subtask_xp(total_xp, len(self.subtask_vars))

        for idx, var in enumerate(self.subtask_vars):
            row = tk.Frame(self.subtasks_list_frame, bg=CARD_BG)
            row.pack(fill="x", pady=(0, 8))

            tk.Label(
                row,
                text=f"{idx + 1:02d}",
                font=ThemeFonts.mono_sm(),
                bg=SECONDARY_BG,
                fg=INK,
                width=3,
                pady=6,
                highlightbackground=INK,
                highlightthickness=BORDER_WIDTH,
            ).pack(side="left", anchor="n", padx=(0, 8))

            BrutalistButton(
                row,
                text="X",
                command=lambda i=idx: self.remove_subtask_row(i),
                variant="destructive",
                padx=9,
                pady=5,
                parent_bg=CARD_BG,
            ).pack(side="right", anchor="n", padx=(8, 0))

            badge = BrutalistBadge(row, text=f"+{shares[idx]} XP", variant="yellow", padx=8, pady=5)
            badge.pack(side="right", anchor="n", padx=(8, 0))
            self._subtask_xp_badges.append(badge)

            initial_text = var.get()
            subtask_text = tk.Text(
                row,
                width=1,
                height=self._calc_subtask_height(initial_text),
                font=ThemeFonts.body_md(),
                bg=in_bg,
                fg=INK,
                relief="flat",
                wrap="word",
                undo=True,
                padx=8,
                pady=5,
                highlightbackground=INK,
                highlightcolor=INK,
                highlightthickness=BORDER_WIDTH,
            )
            subtask_text.pack(side="left", fill="x", expand=True)
            if initial_text:
                subtask_text.insert("1.0", initial_text)
                subtask_text.edit_reset()
            subtask_text.edit_modified(False)
            self._subtask_inputs.append(subtask_text)

            syncing = {"active": False}

            def _sync_from_text(
                _event: tk.Event | None = None,  # type: ignore[type-arg]
                tw: tk.Text = subtask_text,
                sv: tk.StringVar = var,
                guard: dict[str, bool] = syncing,
            ) -> None:
                if not tw.winfo_exists():
                    return
                try:
                    if tw.edit_modified():
                        tw.edit_modified(False)
                except tk.TclError:
                    return
                if guard["active"]:
                    return
                current_val = tw.get("1.0", "end-1c")
                target_h = self._calc_subtask_height(current_val)
                if int(tw.cget("height")) != target_h:
                    tw.configure(height=target_h)
                if sv.get() != current_val:
                    guard["active"] = True
                    try:
                        sv.set(current_val)
                    finally:
                        guard["active"] = False
                self._update_xp_preview()

            def _sync_from_var(
                *_args: object,
                tw: tk.Text = subtask_text,
                sv: tk.StringVar = var,
                guard: dict[str, bool] = syncing,
            ) -> None:
                if guard["active"] or not tw.winfo_exists():
                    return
                new_val = sv.get()
                curr_val = tw.get("1.0", "end-1c")
                if new_val != curr_val:
                    guard["active"] = True
                    try:
                        tw.delete("1.0", "end")
                        if new_val:
                            tw.insert("1.0", new_val)
                        tw.edit_modified(False)
                        target_h = self._calc_subtask_height(new_val)
                        if int(tw.cget("height")) != target_h:
                            tw.configure(height=target_h)
                    finally:
                        guard["active"] = False
                    self._update_xp_preview()

            trace_id = var.trace_add("write", _sync_from_var)
            self._subtask_var_traces.append((var, trace_id))
            self._subtask_sync_fns.append(_sync_from_text)
            setattr(subtask_text, "_bq_on_clipboard_edit", _sync_from_text)

            subtask_text.bind("<<Modified>>", _sync_from_text)
            subtask_text.bind("<KeyRelease>", _sync_from_text)
            subtask_text.bind(
                "<<Paste>>",
                lambda _e, sf=_sync_from_text: self.after_idle(sf),
                add="+",
            )
            subtask_text.bind(
                "<<Cut>>",
                lambda _e, sf=_sync_from_text: self.after_idle(sf),
                add="+",
            )
            subtask_text.bind(
                "<Shift-Return>",
                lambda _e, tw=subtask_text, sf=_sync_from_text: self._insert_subtask_newline(
                    tw, sf
                ),
            )
            subtask_text.bind(
                "<Shift-KP_Enter>",
                lambda _e, tw=subtask_text, sf=_sync_from_text: self._insert_subtask_newline(
                    tw, sf
                ),
            )
            subtask_text.bind(
                "<Return>",
                lambda e, i=idx, tw=subtask_text, sf=_sync_from_text: self._on_subtask_return(
                    e, i, tw, sf
                ),
            )
            subtask_text.bind(
                "<KP_Enter>",
                lambda e, i=idx, tw=subtask_text, sf=_sync_from_text: self._on_subtask_return(
                    e, i, tw, sf
                ),
            )
            subtask_text.bind(
                "<Tab>",
                lambda _e, tw=subtask_text: self._focus_adjacent_widget(tw, forward=True),
            )
            subtask_text.bind(
                "<Shift-Tab>",
                lambda _e, tw=subtask_text: self._focus_adjacent_widget(tw, forward=False),
            )

    def _on_type_changed(self, new_type: str) -> None:
        self.quest_type = "Daily" if new_type == "Daily" else "Normal"
        self.refresh()

    def _update_xp_preview(self) -> None:
        xp = DIFFICULTY_XP.get(self.difficulty_var.get(), 10)
        if self.xp_preview_label is not None and self.xp_preview_label.winfo_exists():
            self.xp_preview_label.configure(text=f"+{xp} XP")

        if self._subtask_xp_badges and len(self._subtask_xp_badges) == len(self.subtask_vars):
            shares = allocate_subtask_xp(xp, len(self.subtask_vars))
            for badge, share in zip(self._subtask_xp_badges, shares):
                if badge.winfo_exists():
                    badge.set_badge(f"+{share} XP")

        if self.split_xp_hint_label is not None and self.split_xp_hint_label.winfo_exists():
            non_empty = [v.get().strip() for v in self.subtask_vars if v.get().strip()]
            if self.quest_type == "Normal" and non_empty:
                shares = allocate_subtask_xp(xp, len(non_empty))
                splits = ", ".join(f"+{s}" for s in shares)
                self.split_xp_hint_label.configure(
                    text=(
                        f"Split XP active across {len(non_empty)} subtask(s): [{splits}] = +{xp} XP total."
                    )
                )
            else:
                self.split_xp_hint_label.configure(
                    text="Easy = +10 XP · Medium = +25 XP · Hard = +50 XP (assigned automatically)."
                )

    def _get_description_value(self) -> str:
        if self.description_text is None or not self.description_text.winfo_exists():
            return ""
        return self.description_text.get("1.0", "end-1c").strip()

    def _show_validation_error(self, message: str) -> None:
        play_ui_sound("error")
        if (
            self.error_frame is not None
            and self.error_label is not None
            and self._first_section is not None
        ):
            self.error_frame.pack_forget()
            self.error_label.configure(text=f"VALIDATION ERROR // {message}")
            self.error_frame.pack(fill="x", pady=(0, 16), before=self._first_section)

    def _handle_clear(self) -> None:
        self.title_var.set("")
        self.category_var.set(QUEST_CATEGORIES[0])
        self.difficulty_var.set("Medium")
        self.start_date_var.set("")
        self.deadline_var.set("")
        self.subtask_vars = []
        self._subtask_ids = []
        if self.description_text is not None:
            self.description_text.delete("1.0", "end")
        if self.error_frame is not None:
            self.error_frame.pack_forget()
        self._rebuild_subtask_rows()
        self._update_xp_preview()

    def _handle_save(self) -> None:
        self._sync_all_subtask_inputs()
        title = self.title_var.get()
        if not title or not title.strip():
            self._show_validation_error("Quest title cannot be empty or whitespace only.")
            return

        category = self.category_var.get()
        difficulty = self.difficulty_var.get()
        description = self._get_description_value()
        start_date = self.start_date_var.get().strip() or None
        deadline = self.deadline_var.get().strip() or None
        subtask_titles = [v.get().strip() for v in self.subtask_vars if v.get().strip()]

        try:
            if self.mode == "create":
                if self.quest_type == "Daily":
                    dq = self.app.quest_service.create_daily_quest(
                        title=title,
                        category=category,
                        difficulty=difficulty,
                        description=description,
                    )
                    play_ui_sound("create_task")
                    self.app.show_toast(
                        f"Daily quest '{dq.title}' created successfully.",
                        kind="success",
                    )
                    target_tab = "daily"
                else:
                    quest = self.app.quest_service.create_quest(
                        title=title,
                        category=category,
                        difficulty=difficulty,
                        description=description,
                        start_date=start_date,
                        deadline=deadline,
                        subtask_titles=subtask_titles,
                    )
                    play_ui_sound("create_task")
                    self.app.show_toast(
                        f"Quest '{quest.title}' saved to active roster.",
                        kind="success",
                    )
                    target_tab = "normal"

                if self.return_to == "dashboard":
                    self.app.navigate("dashboard")
                else:
                    self.app.navigate("quests", tab=target_tab)
            else:
                assert self.quest_id is not None
                if self.quest_type == "Daily":
                    dq = self.app.quest_service.edit_daily_quest(
                        daily_quest_id=self.quest_id,
                        title=title,
                        category=category,
                        difficulty=difficulty,
                        description=description,
                    )
                    self.app.show_toast(
                        f"Daily quest '{dq.title}' updated successfully.",
                        kind="success",
                    )
                else:
                    quest = self.app.quest_service.edit_quest(
                        original=self._original,
                        subtask_ids=[
                            key for key, value in zip(self._subtask_ids, self.subtask_vars)
                            if value.get().strip()
                        ],
                        quest_id=self.quest_id,
                        title=title,
                        category=category,
                        difficulty=difficulty,
                        description=description,
                        start_date=start_date,
                        deadline=deadline,
                        subtask_titles=subtask_titles,
                    )
                    self.app.refresh_shell_status()
                    self.app.show_toast(
                        f"Quest '{quest.title}' updated successfully.",
                        kind="success",
                    )
                self._navigate_back()
        except QuestServiceError as exc:
            self._show_validation_error(str(exc))

    def _navigate_back(self) -> None:
        if self.return_to == "quest_details" and self.quest_id is not None:
            self.app.navigate(
                "quest_details",
                quest_type=self.quest_type,
                quest_id=self.quest_id,
                return_to="quests",
            )
        elif self.return_to == "dashboard":
            self.app.navigate("dashboard")
        else:
            tab = "daily" if self.quest_type == "Daily" else "normal"
            self.app.navigate("quests", tab=tab)
