"""Screen 04 — Quest Details modeled after Google Stitch `04-quest-details.html`."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING
import tkinter as tk

from src.models import Quest, QuestHistoryRecord, Subtask
from src.services import QuestServiceError
from src.ui.components import (
    BrutalistBadge,
    BrutalistButton,
    BrutalistCard,
    BrutalistCheckbox,
    BrutalistProgressBar,
    PageHeaderBanner,
    ScrollableFrame,
    SectionEyebrow,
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
    SECONDARY_BG,
    SUCCESS_BG,
    SUCCESS_GREEN,
    ThemeFonts,
    difficulty_badge_variant,
    format_deadline_caption,
    format_editorial_date,
    format_xp,
    get_main_bg,
)

if TYPE_CHECKING:
    from src.ui.app import BadQuesterApp


class QuestDetailsScreen(tk.Frame):
    """Displays full dossier, interactive subtasks checklist, timeline, and mission actions."""

    def __init__(self, parent: tk.Widget, app: BadQuesterApp) -> None:
        bg = get_main_bg()
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)
        self.app = app

        self.quest_type: str = "Normal"  # "Normal", "Daily", or "History"
        self.quest_id: str | None = None
        self.return_to: str = "quests"
        self._celebration_xp: int | None = None

        self.scroll = ScrollableFrame(self, bg=bg, padding=28)
        self.scroll.pack(fill="both", expand=True)
        self._compact_meta: bool = False
        self.scroll.set_resize_callback(self._on_viewport_resize)

    def set_theme_bg(self, bg: str) -> None:
        self.configure(bg=bg)
        self.scroll.set_bg(bg)

    def _on_viewport_resize(self, width: int) -> None:
        new_compact = width < 780
        if new_compact != self._compact_meta and self.app.current_screen_name == "quest_details":
            self._compact_meta = new_compact
            self.refresh()

    def cache_key(self, **context: object) -> tuple[object, ...] | None:
        if self._celebration_xp is not None:
            return None
        q_type = self.quest_type
        if "quest_type" in context:
            raw_t = str(context["quest_type"]).lower()
            if raw_t == "daily":
                q_type = "Daily"
            elif raw_t == "history":
                q_type = "History"
            else:
                q_type = "Normal"
        q_id = self.quest_id
        if "quest_id" in context:
            raw_id = context["quest_id"]
            q_id = str(raw_id) if isinstance(raw_id, str) and raw_id else None
        ret = self.return_to
        if "return_to" in context:
            raw_ret = context["return_to"]
            if isinstance(raw_ret, str) and raw_ret in self.app.screens:
                ret = raw_ret
        return (q_type, q_id, ret, self.scroll.viewport_width() < 780)

    def on_show(self, **context: object) -> None:
        self._celebration_xp = None
        if "quest_type" in context:
            raw_t = str(context["quest_type"]).lower()
            if raw_t == "daily":
                self.quest_type = "Daily"
            elif raw_t == "history":
                self.quest_type = "History"
            else:
                self.quest_type = "Normal"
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
        bg = get_main_bg()
        self.set_theme_bg(bg)
        container = self.scroll.content
        for child in container.winfo_children():
            child.destroy()

        top_bar = tk.Frame(container, bg=bg)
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
            parent_bg=bg,
        ).pack(side="left")

        if self.quest_id is None:
            self._render_missing_selection(container, bg)
            return

        try:
            if self.quest_type == "Daily":
                self._render_daily_details(container, self.quest_id, bg)
            elif self.quest_type == "History":
                rec = self.app.quest_service.get_history_record(self.quest_id)
                self._render_history_details(container, rec, bg)
            else:
                try:
                    quest = self.app.quest_service.get_quest(self.quest_id)
                    self._render_normal_details(container, quest, bg)
                except QuestServiceError:
                    rec = self.app.quest_service.get_history_record(self.quest_id)
                    self._render_history_details(container, rec, bg)
        except QuestServiceError:
            self._render_missing_selection(container, bg)
        self.app.mark_screen_clean("quest_details")

    def _render_missing_selection(self, container: tk.Frame, bg: str) -> None:
        PageHeaderBanner(
            container,
            eyebrow="MISSION DOSSIER",
            title_prefix="QUEST",
            accent_word="DETAILS",
            subtitle="Select an active normal quest or daily quest from Quest Management to inspect it.",
            bg=bg,
        ).pack(fill="x", pady=(0, 20))

        card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=24)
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
    # Active / Archived Normal Quest Details
    # ------------------------------------------------------------------

    def _render_normal_details(self, container: tk.Frame, quest: Quest, bg: str) -> None:
        today_date = date.today()
        due_caption, urgency = format_deadline_caption(quest.deadline, today_date)

        if quest.is_archived:
            st_lbl, st_var = "ARCHIVED", "neutral"
        elif urgency == "overdue":
            st_lbl, st_var = "OVERDUE", "error"
        elif urgency == "due_soon":
            st_lbl, st_var = "DUE SOON", "yellow"
        else:
            st_lbl, st_var = "ACTIVE", "blue"

        # 1. Dossier Main Card
        dossier = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=24)
        dossier.pack(fill="x", pady=(0, 20))

        badges_row = tk.Frame(dossier.body, bg=CARD_BG)
        badges_row.pack(fill="x", pady=(0, 14))

        left_badges = tk.Frame(badges_row, bg=CARD_BG)
        left_badges.pack(side="left")
        BrutalistBadge(
            left_badges,
            text=f"{quest.difficulty} DIFFICULTY",
            variant=difficulty_badge_variant(quest.difficulty),
        ).pack(side="left", padx=(0, 8))
        BrutalistBadge(left_badges, text=quest.category, variant="neutral").pack(
            side="left", padx=(0, 8)
        )
        BrutalistBadge(left_badges, text="NORMAL QUEST", variant="white").pack(
            side="left", padx=(0, 8)
        )
        BrutalistBadge(left_badges, text=st_lbl, variant=st_var).pack(side="left")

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

        deadline_display = (
            format_editorial_date(quest.deadline) if quest.deadline else "NO DEADLINE"
        )
        subtask_display = (
            f"{quest.completed_subtasks_count} / {quest.total_subtasks_count} DONE"
            if quest.subtasks
            else "SINGLE STEP"
        )
        self._render_metadata_grid(
            dossier.body,
            items=[
                ("CREATED", format_editorial_date(quest.created_at)),
                ("DEADLINE", deadline_display),
                ("PROGRESS", f"{int(round(quest.progress_percentage))}%"),
                ("SUBTASKS", subtask_display),
            ],
            compact=self.scroll.viewport_width() < 780,
        )

        # Optional Timeline & Urgency Countdown Bar
        if quest.deadline is not None:
            elapsed = quest.timeline_elapsed_percentage(today_date) or 0.0
            is_urg = urgency in ("overdue", "due_soon")
            tl_wrap = tk.Frame(dossier.body, bg=CARD_BG)
            tl_wrap.pack(fill="x", pady=(14, 0))

            tl_hdr = tk.Frame(tl_wrap, bg=CARD_BG)
            tl_hdr.pack(fill="x", pady=(0, 4))
            start_lbl = (
                f"START {format_editorial_date(quest.start_date)}"
                if quest.start_date
                else f"CREATED {format_editorial_date(quest.created_at)}"
            )
            tk.Label(
                tl_hdr,
                text=f"TIMELINE · {start_lbl}",
                font=ThemeFonts.mono_sm(),
                bg=CARD_BG,
                fg=MUTED_INK,
            ).pack(side="left")
            tk.Label(
                tl_hdr,
                text=due_caption,
                font=ThemeFonts.mono_sm(),
                bg=CARD_BG,
                fg=ERROR_RED if is_urg else INK,
            ).pack(side="right")

            BrutalistProgressBar(
                tl_wrap,
                percentage=elapsed,
                height=10,
                fill_color=ERROR_RED if is_urg else PRIMARY_YELLOW,
                track_color=SECONDARY_BG,
            ).pack(fill="x")

        # 2. Interactive Subtasks Checklist Card (Stitch `04-quest-details.html`)
        if quest.subtasks:
            self._render_subtasks_card(
                container=container,
                subtasks=quest.subtasks,
                quest_id=quest.id,
                editable=not quest.is_archived,
                bg=bg,
            )

        # 3. Mission Actions Card
        actions_card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=20)
        actions_card.pack(fill="x")
        SectionEyebrow(actions_card.body, text="MISSION ACTIONS", bg=CARD_BG).pack(anchor="w")
        tk.Frame(actions_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 14))

        lp = self.app.xp_service.get_level_progress()
        rem_xp = quest.remaining_xp
        transition = self.app.xp_service.calculate_level_transition(lp.total_xp, rem_xp)
        if quest.subtasks and quest.earned_subtask_xp > 0:
            projection = (
                f"Earned +{quest.earned_subtask_xp} XP from subtasks so far. "
                f"Completing awards the remaining +{rem_xp} XP "
                f"(Total: {format_xp(transition.new_total_xp)} · Level {transition.new_level})."
            )
        else:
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

        if quest.is_archived:
            BrutalistButton(
                btn_row,
                text="RESTORE QUEST ->",
                command=lambda: self._unarchive_item(quest.id),
                variant="primary",
                padx=18,
                pady=9,
                parent_bg=CARD_BG,
            ).pack(side="left", padx=(0, 10))
        else:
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
                text="ARCHIVE",
                command=lambda: self._archive_item(quest.id),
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
    # Completed Normal Quest Snapshot + Stitch Celebration Banner
    # ------------------------------------------------------------------

    def _render_history_details(
        self,
        container: tk.Frame,
        rec: QuestHistoryRecord,
        bg: str,
    ) -> None:
        lp = self.app.xp_service.get_level_progress()

        # Stitch `MISSION ACCOMPLISHED` In-Page Celebration Banner
        banner = BrutalistCard(container, bg=SUCCESS_BG, parent_bg=bg, padding=20)
        banner.pack(fill="x", pady=(0, 20))

        b_top = tk.Frame(banner.body, bg=SUCCESS_BG)
        b_top.pack(fill="x", pady=(0, 6))
        SectionEyebrow(
            b_top,
            text="MISSION ACCOMPLISHED",
            bg=SUCCESS_BG,
            square_color=SUCCESS_GREEN,
        ).pack(side="left")
        BrutalistBadge(
            b_top,
            text=f"TOTAL: {format_xp(lp.total_xp)}",
            variant="white",
        ).pack(side="right")

        awarded = self._celebration_xp if self._celebration_xp is not None else rec.xp_awarded
        tk.Label(
            banner.body,
            text=f"QUEST COMPLETED · +{awarded} XP AWARDED",
            font=ThemeFonts.headline_lg(),
            bg=SUCCESS_BG,
            fg=INK,
            anchor="w",
        ).pack(fill="x")

        dossier = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=24)
        dossier.pack(fill="x", pady=(0, 20))

        badges_row = tk.Frame(dossier.body, bg=CARD_BG)
        badges_row.pack(fill="x", pady=(0, 14))
        left_badges = tk.Frame(badges_row, bg=CARD_BG)
        left_badges.pack(side="left")
        BrutalistBadge(
            left_badges,
            text=rec.difficulty,
            variant=difficulty_badge_variant(rec.difficulty),
        ).pack(side="left", padx=(0, 8))
        BrutalistBadge(left_badges, text=rec.category, variant="neutral").pack(
            side="left", padx=(0, 8)
        )
        BrutalistBadge(left_badges, text="COMPLETED", variant="success").pack(side="left")
        BrutalistBadge(
            badges_row,
            text=f"{format_xp(rec.xp_awarded, signed=True)} EARNED",
            variant="yellow",
            padx=10,
            pady=4,
        ).pack(side="right")

        title_lbl = tk.Label(
            dossier.body,
            text=rec.title.upper(),
            font=ThemeFonts.display_lg(),
            bg=CARD_BG,
            fg=INK,
            anchor="w",
            justify="left",
        )
        title_lbl.pack(fill="x", pady=(0, 10))
        bind_dynamic_wrap(title_lbl, dossier.body, margin=48, min_wrap=200)

        if rec.description:
            desc_lbl = tk.Label(
                dossier.body,
                text=rec.description,
                font=ThemeFonts.body_lg(),
                bg=CARD_BG,
                fg=INK,
                anchor="w",
                justify="left",
            )
            desc_lbl.pack(fill="x", pady=(0, 18))
            bind_dynamic_wrap(desc_lbl, dossier.body, margin=48, min_wrap=200)

        self._render_metadata_grid(
            dossier.body,
            items=[
                ("CREATED", format_editorial_date(rec.created_at)),
                ("COMPLETED", format_editorial_date(rec.completed_at)),
                ("PROGRESS", "100%"),
                (
                    "SUBTASKS",
                    f"{len(rec.subtasks)} / {len(rec.subtasks)} DONE"
                    if rec.subtasks
                    else "SINGLE STEP",
                ),
            ],
            compact=self.scroll.viewport_width() < 780,
        )

        if rec.subtasks:
            self._render_subtasks_card(
                container=container,
                subtasks=rec.subtasks,
                quest_id=rec.quest_id,
                editable=False,
                bg=bg,
            )

    def _render_subtasks_card(
        self,
        *,
        container: tk.Frame,
        subtasks: list[Subtask],
        quest_id: str,
        editable: bool,
        bg: str,
    ) -> None:
        st_card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=22)
        st_card.pack(fill="x", pady=(0, 20))

        hdr = tk.Frame(st_card.body, bg=CARD_BG)
        hdr.pack(fill="x")
        SectionEyebrow(hdr, text="SUBTASKS CHECKLIST", bg=CARD_BG).pack(side="left")
        done_count = sum(1 for s in subtasks if s.is_completed)
        right_hint = "CLICK TO TOGGLE" if editable else f"{done_count} / {len(subtasks)} COMPLETED"
        tk.Label(
            hdr,
            text=right_hint,
            font=ThemeFonts.mono_sm(),
            bg=CARD_BG,
            fg=MUTED_INK,
        ).pack(side="right")

        tk.Frame(st_card.body, bg=INK, height=BORDER_WIDTH).pack(fill="x", pady=(10, 12))

        pct = (done_count / len(subtasks) * 100.0) if subtasks else 0.0
        BrutalistProgressBar(
            st_card.body,
            percentage=pct,
            height=12,
            fill_color=SUCCESS_GREEN if done_count == len(subtasks) else PRIMARY_YELLOW,
        ).pack(fill="x", pady=(0, 14))

        for st in subtasks:
            st_id = st.id
            row_bg = SUCCESS_BG if st.is_completed else CARD_BG
            row = tk.Frame(
                st_card.body,
                bg=row_bg,
                highlightbackground=INK,
                highlightthickness=BORDER_WIDTH,
                padx=12,
                pady=10,
                cursor="hand2" if editable else "arrow",
            )
            row.pack(fill="x", pady=(0, 8))

            cb = BrutalistCheckbox(
                row,
                checked=st.is_completed,
                on_toggle=(
                    (lambda _val, q_id=quest_id, s_id=st_id: self._toggle_subtask(q_id, s_id))
                    if editable
                    else None
                ),
                enabled=editable,
            )
            cb.pack(side="left", padx=(0, 12))

            BrutalistBadge(
                row,
                text="DONE" if st.is_completed else "PENDING",
                variant="white" if st.is_completed else "neutral",
            ).pack(side="right", padx=(8, 0))

            BrutalistBadge(
                row,
                text=f"+{st.xp_share} XP",
                variant="white" if st.is_completed else "yellow",
            ).pack(side="right", padx=(8, 0))

            font = ThemeFonts.body_sm_strike() if st.is_completed else ThemeFonts.label_md()
            t_lbl = tk.Label(
                row,
                text=st.title,
                font=font,
                bg=row_bg,
                fg=INK,
                anchor="w",
                justify="left",
                cursor="hand2" if editable else "arrow",
            )
            t_lbl.pack(side="left", fill="x", expand=True)
            bind_dynamic_wrap(t_lbl, row, margin=170, min_wrap=140)

            if editable:
                for w in (row, t_lbl):
                    w.bind(
                        "<Button-1>",
                        lambda _e, q_id=quest_id, s_id=st_id: self._toggle_subtask(q_id, s_id),
                    )

    # ------------------------------------------------------------------
    # Daily Quest Details
    # ------------------------------------------------------------------

    def _render_daily_details(self, container: tk.Frame, daily_quest_id: str, bg: str) -> None:
        dq = self.app.quest_service.get_daily_quest(daily_quest_id)
        done_today = self.app.quest_service.is_daily_quest_completed_on(daily_quest_id)
        completions = self.app.quest_service.get_daily_completions(daily_quest_id=daily_quest_id)

        if not dq.is_active:
            status_text, status_variant = "INACTIVE", "neutral"
        elif done_today:
            status_text, status_variant = "COMPLETED TODAY", "success"
        else:
            status_text, status_variant = "AVAILABLE TODAY", "blue"

        dossier = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=24)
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

        actions_card = BrutalistCard(container, bg=CARD_BG, parent_bg=bg, padding=20)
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

    def _toggle_subtask(self, quest_id: str, subtask_id: str) -> None:
        if self.app.toggle_subtask_action(quest_id, subtask_id):
            try:
                self.app.quest_service.get_quest(quest_id)
            except QuestServiceError:
                try:
                    rec = self.app.quest_service.get_history_record(quest_id)
                    self._celebration_xp = rec.xp_awarded
                    self.quest_type = "History"
                    self.quest_id = quest_id
                except QuestServiceError:
                    pass
            self.refresh()

    def _complete_normal(self, quest_id: str) -> None:
        prev_xp = self.app.xp_service.get_total_xp()
        if self.app.complete_normal_quest_action(quest_id):
            gained = max(0, self.app.xp_service.get_total_xp() - prev_xp)
            self._celebration_xp = gained
            self.quest_type = "History"
            self.quest_id = quest_id
            self.refresh()

    def _archive_item(self, quest_id: str) -> None:
        try:
            item = self.app.quest_service.archive_quest(quest_id)
            self.app.refresh_shell_status()
            self.app.show_toast(f"'{item.title}' archived.", kind="success")
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _unarchive_item(self, quest_id: str) -> None:
        try:
            item = self.app.quest_service.unarchive_quest(quest_id)
            self.app.refresh_shell_status()
            self.app.show_toast(f"'{item.title}' restored.", kind="success")
            self.refresh()
        except QuestServiceError as exc:
            self.app.show_toast(str(exc), kind="error")

    def _delete_normal(self, quest_id: str, title: str) -> None:
        confirmed = self.app.confirm_action(
            f'Delete "{title}"?',
            f"Permanently delete active quest '{title}'?\n\n"
            "No history XP will be awarded.",
            confirm_text="DELETE QUEST",
            variant="destructive",
            eyebrow="DESTRUCTIVE ACTION",
        )
        if not confirmed:
            return
        try:
            self.app.quest_service.delete_quest(quest_id)
            self.quest_id = None
            play_ui_sound("delete")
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
            f'Deactivate "{title}"?',
            f"Deactivate daily quest '{title}'?\n\n"
            "Previous completion records and XP remain preserved.",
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
        elif self.quest_type == "History":
            self.app.navigate("quests", tab="history")
        else:
            tab = "daily" if self.quest_type == "Daily" else "normal"
            self.app.navigate("quests", tab=tab)
