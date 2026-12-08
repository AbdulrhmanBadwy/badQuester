"""Screen 04 — Quest Details modeled after Google Stitch `QuestDetails.html`."""

from __future__ import annotations

from typing import TYPE_CHECKING
import tkinter as tk

from src.services import QuestServiceError
from src.ui.components import (
    BrutalistBadge,
    BrutalistButton,
    BrutalistCard,
    PageHeaderBanner,
    ScrollableFrame,
    SectionEyebrow,
    bind_dynamic_wrap,
)
from src.ui.theme import (
    BORDER_WIDTH,
    CARD_BG,
    INK,
    MAIN_BG,
    MUTED_INK,
    ThemeFonts,
    difficulty_badge_variant,
    format_editorial_date,
    format_xp,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class QuestDetailsScreen(tk.Frame):
    """Displays complete information and contextual actions for a selected Normal or Daily quest."""

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        super().__init__(parent, bg=MAIN_BG, bd=0, highlightthickness=0)
        self.app = app

        self.quest_type: str = "Normal"
        self.quest_id: str | None = None
        self.return_to: str = "quests"

        self.scroll = ScrollableFrame(self, bg=MAIN_BG, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self._compact_meta: bool = False
        self.scroll.set_resize_callback(self._on_viewport_resize)

    def _on_viewport_resize(self, width: int) -> None:
        new_compact = width < 780
        if new_compact != self._compact_meta and self.app.current_screen_name == "quest_details":
            self._compact_meta = new_compact
            self.refresh()

    def on_show(self, **context: object) -> None:
        if "quest_type" in context:
            self.quest_type = (
                "Daily" if str(context["quest_type"]).lower() == "daily" else "Normal"
            )
        if "quest_id" in context:
            q_id = context["quest_id"]
            self.quest_id = str(q_id) if isinstance(q_id, str) and q_id else None
        if "return_to" in context:
            ret = context["return_to"]
            if isinstance(ret, str) and ret in self.app.screens:
                self.return_to = ret

        self.refresh()
        self.scroll.scroll_to_top()

    def refresh(self) -> None:
        container = self.scroll.content
        for child in container.winfo_children():
            child.destroy()

        # Top Back Navigation Bar
        top_bar = tk.Frame(container, bg=MAIN_BG)
        top_bar.pack(fill="x", pady=(0, 14))
        back_label = (
            "<- BACK TO DASHBOARD"
            if self.return_to == "dashboard"
            else "<- BACK TO QUEST MANAGEMENT"
        )
        BrutalistButton(
            top_bar,
            text=back_label,
            command=self._go_back,
            variant="secondary",
            padx=12,
            pady=5,
            parent_bg=MAIN_BG,
        ).pack(side="left")

        if self.quest_id is None:
            self._render_missing_selection(container)
            return

        try:
            if self.quest_type == "Daily":
                self._render_daily_details(container, self.quest_id)
            else:
                self._render_normal_details(container, self.quest_id)
        except QuestServiceError:
            self._render_missing_selection(container)

    def _render_missing_selection(self, container: tk.Frame) -> None:
        PageHeaderBanner(
            container,
            eyebrow="MISSION DOSSIER",
            title_prefix="QUEST",
            accent_word="DETAILS",
            subtitle="Select an active normal quest or daily quest from Quest Management to inspect it.",
        ).pack(fill="x", pady=(0, 20))

        card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=24)
        card.pack(fill="x")
        tk.Label(
            card.body,
            text="NO ACTIVE QUEST SELECTED",
            font=ThemeFonts.headline_sm(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            card.body,
            text="Choose any quest card on the Dashboard or Quest Management screen to inspect its full details.",
            font=ThemeFonts.body_md(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(6, 14))
        BrutalistButton(
            card.body,
            text="OPEN QUEST MANAGEMENT ->",
            command=lambda: self.app.navigate("quests"),
            variant="primary",
            parent_bg=CARD_BG,
        ).pack(anchor="w")

    # ------------------------------------------------------------------
    # Normal Quest Details
    # ------------------------------------------------------------------

    def _render_normal_details(self, container: tk.Frame, quest_id: str) -> None:
        quest = self.app.quest_service.get_quest(quest_id)

        # Dossier Main Card
        dossier = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=24)
        dossier.pack(fill="x", pady=(0, 20))

        badges_row = tk.Frame(dossier.body, bg=CARD_BG)
        badges_row.pack(fill="x", pady=(0, 14))

        left_badges = tk.Frame(badges_row, bg=CARD_BG)
        left_badges.pack(side="left")
        BrutalistBadge(
            left_badges,
            text=quest.difficulty,
            variant=difficulty_badge_variant(quest.difficulty),
        ).pack(side="left", padx=(0, 8))
        BrutalistBadge(left_badges, text=quest.category, variant="neutral").pack(
            side="left", padx=(0, 8)
        )
        BrutalistBadge(left_badges, text="NORMAL QUEST", variant="white").pack(
            side="left", padx=(0, 8)
        )
        BrutalistBadge(left_badges, text="ACTIVE", variant="blue").pack(side="left")

        BrutalistBadge(
            badges_row,
            text=f"{format_xp(quest.xp_reward, signed=True)} REWARD",
            variant="yellow",
            padx=10,
            pady=4,
        ).pack(side="right")

        title_lbl = tk.Label(
            dossier.body,
            text=quest.title.upper(),
            font=ThemeFonts.display_lg(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            justify="left",
        )
        title_lbl.pack(fill="x", pady=(0, 10))
        bind_dynamic_wrap(title_lbl, dossier.body, margin=48, min_wrap=200)

        desc_copy = (
            quest.description.strip()
            if quest.description and quest.description.strip()
            else "No description provided for this quest."
        )
        desc_lbl = tk.Label(
            dossier.body,
            text=desc_copy,
            font=ThemeFonts.body_lg(),
            bg=CARD_BG,
            fg=INK if (quest.description and quest.description.strip()) else MUTED_INK,
            anchor="w",
            justify="left",
        )
        desc_lbl.pack(fill="x", pady=(0, 18))
        bind_dynamic_wrap(desc_lbl, dossier.body, margin=48, min_wrap=200)

        self._render_metadata_grid(
            dossier.body,
            items=[
                ("QUEST ID", quest.id),
                ("QUEST TYPE", "NORMAL (ONE-TIME)"),
                ("CREATED", format_editorial_date(quest.created_at)),
                ("CURRENT STATUS", "ACTIVE"),
            ],
            compact=self.scroll.viewport_width() < 780,
        )

        # Actions Card
        actions_card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=20)
        actions_card.pack(fill="x")
        SectionEyebrow(actions_card.body, text="MISSION ACTIONS", bg=CARD_BG).pack(anchor="w")
        tk.Frame(actions_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 14))

        lp = self.app.xp_service.get_level_progress()
        transition = self.app.xp_service.calculate_level_transition(lp.total_xp, quest.xp_reward)
        projection = (
            f"Completing this quest awards +{quest.xp_reward} XP "
            f"(Total: {format_xp(transition.new_total_xp)} · Level {transition.new_level})."
        )
        tk.Label(
            actions_card.body,
            text=projection,
            font=ThemeFonts.body_md(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 14))

        btn_row = tk.Frame(actions_card.body, bg=CARD_BG)
        btn_row.pack(fill="x")

        BrutalistButton(
            btn_row,
            text="COMPLETE QUEST ->",
            command=lambda: self._complete_normal(quest.id),
            variant="primary",
            padx=18,
            pady=9,
            parent_bg=CARD_BG,
        ).pack(side="left", padx=(0, 10))

        BrutalistButton(
            btn_row,
            text="EDIT QUEST",
            command=lambda: self.app.navigate(
                "quest_form",
                mode="edit",
                quest_type="Normal",
                quest_id=quest.id,
                return_to="quest_details",
            ),
            variant="secondary",
            padx=14,
            pady=9,
            parent_bg=CARD_BG,
        ).pack(side="left", padx=(0, 10))

        BrutalistButton(
            btn_row,
            text="DELETE QUEST",
            command=lambda: self._delete_normal(quest.id, quest.title),
            variant="destructive",
            padx=14,
            pady=9,
            parent_bg=CARD_BG,
        ).pack(side="right")

    # ------------------------------------------------------------------
    # Daily Quest Details
    # ------------------------------------------------------------------

    def _render_daily_details(self, container: tk.Frame, daily_quest_id: str) -> None:
        dq = self.app.quest_service.get_daily_quest(daily_quest_id)
        done_today = self.app.quest_service.is_daily_quest_completed_on(daily_quest_id)
        completions = self.app.quest_service.get_daily_completions(daily_quest_id=daily_quest_id)

        if not dq.is_active:
            status_text, status_variant = "INACTIVE", "neutral"
        elif done_today:
            status_text, status_variant = "COMPLETED TODAY", "success"
        else:
            status_text, status_variant = "AVAILABLE TODAY", "blue"

        dossier = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=24)
        dossier.pack(fill="x", pady=(0, 20))

        badges_row = tk.Frame(dossier.body, bg=CARD_BG)
        badges_row.pack(fill="x", pady=(0, 14))

        left_badges = tk.Frame(badges_row, bg=CARD_BG)
        left_badges.pack(side="left")
        BrutalistBadge(
            left_badges,
            text=dq.difficulty,
            variant=difficulty_badge_variant(dq.difficulty),
        ).pack(side="left", padx=(0, 8))
        BrutalistBadge(left_badges, text=dq.category, variant="neutral").pack(
            side="left", padx=(0, 8)
        )
        BrutalistBadge(left_badges, text="DAILY QUEST", variant="ink").pack(
            side="left", padx=(0, 8)
        )
        BrutalistBadge(left_badges, text=status_text, variant=status_variant).pack(side="left")

        BrutalistBadge(
            badges_row,
            text=f"{format_xp(dq.xp_reward, signed=True)} / DAY",
            variant="yellow",
            padx=10,
            pady=4,
        ).pack(side="right")

        title_lbl = tk.Label(
            dossier.body,
            text=dq.title.upper(),
            font=ThemeFonts.display_lg(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            justify="left",
        )
        title_lbl.pack(fill="x", pady=(0, 10))
        bind_dynamic_wrap(title_lbl, dossier.body, margin=48, min_wrap=200)

        desc_copy = (
            dq.description.strip()
            if dq.description and dq.description.strip()
            else "No description provided for this daily quest."
        )
        desc_lbl = tk.Label(
            dossier.body,
            text=desc_copy,
            font=ThemeFonts.body_lg(),
            bg=CARD_BG,
            fg=INK if (dq.description and dq.description.strip()) else MUTED_INK,
            anchor="w",
            justify="left",
        )
        desc_lbl.pack(fill="x", pady=(0, 18))
        bind_dynamic_wrap(desc_lbl, dossier.body, margin=48, min_wrap=200)

        self._render_metadata_grid(
            dossier.body,
            items=[
                ("QUEST ID", dq.id),
                ("QUEST TYPE", "DAILY (RECURRING)"),
                ("CREATED", format_editorial_date(dq.created_at)),
                ("TOTAL CHECK-INS", f"{len(completions)} DAYS"),
            ],
            compact=self.scroll.viewport_width() < 780,
        )

        # Actions Card
        actions_card = BrutalistCard(container, bg=CARD_BG, parent_bg=MAIN_BG, padding=20)
        actions_card.pack(fill="x")
        SectionEyebrow(actions_card.body, text="DAILY MISSION ACTIONS", bg=CARD_BG).pack(
            anchor="w"
        )
        tk.Frame(actions_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 14))

        if not dq.is_active:
            helper = "This daily quest is currently deactivated. Reactivate it to complete or edit it."
        elif done_today:
            helper = "Completed for today! This daily quest will become available again tomorrow at local midnight."
        else:
            helper = f"Available today — completing awards +{dq.xp_reward} XP and logs today's streak."

        tk.Label(
            actions_card.body,
            text=helper,
            font=ThemeFonts.body_md(),
            bg=CARD_BG,
            fg=MUTED_INK,
            anchor="w",
        ).pack(fill="x", pady=(0, 14))

        btn_row = tk.Frame(actions_card.body, bg=CARD_BG)
        btn_row.pack(fill="x")

        can_complete = dq.is_active and not done_today
        complete_text = "COMPLETED TODAY" if done_today else "COMPLETE TODAY ->"
        BrutalistButton(
            btn_row,
            text=complete_text,
            command=lambda: self._complete_daily(dq.id),
            variant="primary",
            padx=18,
            pady=9,
            enabled=can_complete,
            parent_bg=CARD_BG,
        ).pack(side="left", padx=(0, 10))

        BrutalistButton(
            btn_row,
            text="EDIT QUEST",
            command=lambda: self.app.navigate(
                "quest_form",
                mode="edit",
                quest_type="Daily",
                quest_id=dq.id,
                return_to="quest_details",
            ),
            variant="secondary",
            padx=14,
            pady=9,
            enabled=dq.is_active,
            parent_bg=CARD_BG,
        ).pack(side="left", padx=(0, 10))

        if dq.is_active:
            BrutalistButton(
                btn_row,
                text="DEACTIVATE QUEST",
                command=lambda: self._deactivate_daily(dq.id, dq.title),
                variant="destructive",
                padx=14,
                pady=9,
                parent_bg=CARD_BG,
            ).pack(side="right")
        else:
            BrutalistButton(
                btn_row,
                text="REACTIVATE QUEST",
                command=lambda: self._reactivate_daily(dq.id),
                variant="primary",
                padx=14,
                pady=9,
                parent_bg=CARD_BG,
            ).pack(side="right")

    @staticmethod
    def _render_metadata_grid(
        parent: tk.Frame,
        items: list[tuple[str, str]],
        compact: bool = False,
    ) -> None:
        tk.Frame(parent, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(0, 14))
        grid = tk.Frame(parent, bg=CARD_BG)
        grid.pack(fill="x")
        cols = 2 if compact else len(items)
        for c in range(cols):
            grid.columnconfigure(c, weight=1, uniform="meta")
        for idx, (label, value) in enumerate(items):
            r = idx // cols
            c = idx % cols
            cell = tk.Frame(grid, bg=CARD_BG)
            cell.grid(row=r, column=c, sticky="w", pady=(0, 10 if compact and r == 0 else 0))
            tk.Label(
                cell,
                text=label,
                font=ThemeFonts.label_eyebrow(),
                bg=CARD_BG,
                fg=MUTED_INK,
                anchor="w",
            ).pack(anchor="w")
            tk.Label(
                cell,
                text=value.upper(),
                font=ThemeFonts.mono_md(),
                bg=CARD_BG,
                fg=INK,
                anchor="w",
            ).pack(anchor="w", pady=(2, 0))

    # ------------------------------------------------------------------
    # Action Callbacks
    # ------------------------------------------------------------------

    def _complete_normal(self, quest_id: str) -> None:
        if self.app.complete_normal_quest_action(quest_id):
            self.quest_id = None
            if self.return_to == "dashboard":
                self.app.navigate("dashboard")
            else:
                self.app.navigate("quests", tab="history")

    def _delete_normal(self, quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            "Confirm Quest Deletion",
            f"Permanently delete active quest '{title}'?\n\n"
            "No XP will be awarded.",
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.delete_quest(quest_id)
            self.quest_id = None
            self.app.refresh_shell_status()
            self.app.show_toast(f"Quest '{title}' deleted.", kind="success")
            self._go_back()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _complete_daily(self, daily_quest_id: str) -> None:
        if self.app.complete_daily_quest_action(daily_quest_id):
            self.refresh()

    def _deactivate_daily(self, daily_quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            "Confirm Daily Quest Deactivation",
            f"Deactivate daily quest '{title}'?\n\n"
            "Previous completion records and XP remain preserved.",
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

    def _reactivate_daily(self, daily_quest_id: str) -> None:
        try:
            dq = self.app.quest_service.reactivate_daily_quest(daily_quest_id)
            self.app.refresh_shell_status()
            self.app.show_toast(f"Daily quest '{dq.title}' reactivated.", kind="success")
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _go_back(self) -> None:
        if self.return_to == "dashboard":
            self.app.navigate("dashboard")
        else:
            tab = "daily" if self.quest_type == "Daily" else "normal"
            self.app.navigate("quests", tab=tab)
