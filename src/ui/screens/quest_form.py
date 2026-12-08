"""Screen 03 — Create / Edit Quest modeled after Google Stitch `CreateEditQuest.html`."""

from __future__ import annotations

from typing import TYPE_CHECKING
import tkinter as tk
from tkinter import ttk

from src.models import DIFFICULTY_XP, QUEST_CATEGORIES
from src.services import QuestServiceError
from src.ui.components import (
    BrutalistBadge,
    BrutalistButton,
    BrutalistCard,
    BrutalistTabs,
    PageHeaderBanner,
    ScrollableFrame,
    SectionEyebrow,
)
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    ERROR_BG,
    INK,
    MAIN_BG,
    MUTED_INK,
    ON_ERROR_BG,
    ON_PRIMARY_YELLOW,
    PRIMARY_YELLOW,
    ThemeFonts,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class QuestFormScreen(tk.Frame):
    """Shared validated form for creating and editing Normal and Daily quests."""

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        super().__init__(parent, bg=MAIN_BG, bd=0, highlightthickness=0)
        self.app = app

        self.mode: str = "create"  # "create" or "edit"
        self.quest_type: str = "Normal"  # "Normal" or "Daily"
        self.quest_id: str | None = None
        self.return_to: str = "quests"

        self.title_var = tk.StringVar(value="")
        self.category_var = tk.StringVar(value=QUEST_CATEGORIES[0])
        self.difficulty_var = tk.StringVar(value="Medium")

        self.scroll = ScrollableFrame(self, bg=MAIN_BG, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self._compact_cls: bool = False
        self.scroll.set_resize_callback(self._on_viewport_resize)

        self.description_text: tk.Text | None = None
        self.xp_preview_label: tk.Label | None = None
        self.error_frame: tk.Frame | None = None
        self.error_label: tk.Label | None = None
        self._first_section: tk.Widget | None = None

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
        if self.mode == "edit" and self.quest_id is not None:
            try:
                if self.quest_type == "Normal":
                    quest = self.app.quest_service.get_quest(self.quest_id)
                    self.title_var.set(quest.title)
                    self.category_var.set(quest.category)
                    self.difficulty_var.set(quest.difficulty)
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
        desc = self._get_description_value()
        self._render_form(desc)

    def _render_form(self, description_value: str) -> None:
        container = self.scroll.content
        for child in container.winfo_children():
            child.destroy()

        # Contextual Back Bar
        back_bar = tk.Frame(container, bg=MAIN_BG)
        back_bar.pack(fill="x", pady=(0, 14))
        BrutalistButton(
            back_bar,
            text="<- CANCEL & RETURN",
            command=self._navigate_back,
            variant="secondary",
            padx=12,
            pady=5,
            parent_bg=MAIN_BG,
        ).pack(side="left")

        # Page Title Banner
        if self.mode == "edit":
            PageHeaderBanner(
                container,
                eyebrow=f"MISSION EDITOR · {self.quest_type.upper()} QUEST",
                title_prefix="EDIT",
                accent_word="QUEST",
                subtitle="Update mission details, category, or difficulty (XP updates automatically).",
            ).pack(fill="x", pady=(0, 20))
        else:
            PageHeaderBanner(
                container,
                eyebrow="NEW MISSION BRIEF",
                title_prefix="CREATE",
                accent_word="NEW QUEST",
                subtitle="Define your next normal mission or recurring daily habit.",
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
        sec1 = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=22)
        sec1.pack(fill="x", pady=(0, 20))
        self._first_section = sec1

        hdr1 = tk.Frame(sec1.body, bg=CARD_BG)
        hdr1.pack(fill="x")
        SectionEyebrow(hdr1, text="01 · MISSION IDENTITY", bg=CARD_BG).pack(side="left")
        if self.mode == "edit" and self.quest_id:
            BrutalistBadge(hdr1, text=f"ID: {self.quest_id}", variant="neutral").pack(side="right")
        tk.Frame(sec1.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 16))

        # Quest Type Field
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

        # Title Input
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
            bg=MAIN_BG,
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

        # Description Multiline Text
        tk.Label(
            sec1.body,
            text="DESCRIPTION (OPTIONAL)",
            font=ThemeFonts.label_eyebrow(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        self.description_text = tk.Text(
            sec1.body,
            height=4,
            font=ThemeFonts.body_md(),
            bg=MAIN_BG,
            fg=INK,
            relief="flat",
            wrap="word",
            padx=10,
            pady=8,
            highlightbackground=INK,
            highlightcolor=INK,
            highlightthickness=BORDER_WIDTH,
        )
        self.description_text.pack(fill="x")
        if description_value:
            self.description_text.insert("1.0", description_value)

        # ------------------------------------------------------------------
        # Section 02: Classification & Automatic Fixed XP Reward
        # ------------------------------------------------------------------
        sec2 = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=22)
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

        # Category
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

        # Difficulty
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
        diff_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_xp_preview())

        # Fixed Automatic XP Preview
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
        self._update_xp_preview()

        tk.Label(
            sec2.body,
            text="Easy = +10 XP · Medium = +25 XP · Hard = +50 XP (assigned automatically).",
            font=ThemeFonts.body_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(12, 0))

        # ------------------------------------------------------------------
        # Form Actions Bar
        # ------------------------------------------------------------------
        actions_row = tk.Frame(container, bg=MAIN_BG)
        actions_row.pack(fill="x", pady=(4, 0))

        save_text = "SAVE CHANGES ->" if self.mode == "edit" else "SAVE QUEST ->"
        BrutalistButton(
            actions_row,
            text=save_text,
            command=self._handle_save,
            variant="primary",
            padx=22,
            pady=10,
            parent_bg=MAIN_BG,
        ).pack(side="right")

        if self.mode == "create":
            BrutalistButton(
                actions_row,
                text="CLEAR FORM",
                command=self._handle_clear,
                variant="secondary",
                padx=16,
                pady=10,
                parent_bg=MAIN_BG,
            ).pack(side="right", padx=(0, 12))

        BrutalistButton(
            actions_row,
            text="CANCEL",
            command=self._navigate_back,
            variant="secondary",
            padx=16,
            pady=10,
            parent_bg=MAIN_BG,
        ).pack(side="right", padx=(0, 12))

    def _on_type_changed(self, new_type: str) -> None:
        self.quest_type = "Daily" if new_type == "Daily" else "Normal"

    def _update_xp_preview(self) -> None:
        if self.xp_preview_label is None:
            return
        xp = DIFFICULTY_XP.get(self.difficulty_var.get(), 10)
        self.xp_preview_label.configure(text=f"+{xp} XP")

    def _get_description_value(self) -> str:
        if self.description_text is None or not self.description_text.winfo_exists():
            return ""
        return self.description_text.get("1.0", "end-1c").strip()

    def _show_validation_error(self, message: str) -> None:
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
        if self.description_text is not None:
            self.description_text.delete("1.0", "end")
        if self.error_frame is not None:
            self.error_frame.pack_forget()
        self._update_xp_preview()

    def _handle_save(self) -> None:
        title = self.title_var.get()
        if not title or not title.strip():
            self._show_validation_error("Quest title cannot be empty or whitespace only.")
            return

        category = self.category_var.get()
        difficulty = self.difficulty_var.get()
        description = self._get_description_value()

        try:
            if self.mode == "create":
                if self.quest_type == "Daily":
                    dq = self.app.quest_service.create_daily_quest(
                        title=title,
                        category=category,
                        difficulty=difficulty,
                        description=description,
                    )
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
                    )
                    self.app.show_toast(
                        f"Quest '{quest.title}' created successfully.",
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
                        quest_id=self.quest_id,
                        title=title,
                        category=category,
                        difficulty=difficulty,
                        description=description,
                    )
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
