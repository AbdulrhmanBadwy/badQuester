---
sessionId: session-261215-132217-1vtu
---

# Requirements

### Overview & Goals
Finish the badQuester v3.0.0 stability, performance and Google Stitch parity plan with zero regressions. Every phase is gated by the full `unittest` suite plus `tests/qt/test_qt_layout_geometry.py`. The 3-layer isolation must hold throughout: `ui_qt`/`ui_shared` never import `src.storage`, and `models`/`services`/`storage` never import PySide6 or the UI.

### Current State (verified in repo)
- **Phase 1 is done and committed** (`83cfdaf`):
  - `AutoGrowPlainTextEdit` height fix in `inputs.py`.
  - Grid vertical-stretch fixes: `list_container` set to `Maximum`, plus trailing stretches on all 7 screens.
  - 820px tab compact mode via `NeoTabs.set_compact_mode` and the `h_pad` 16/28 switch.
  - New `tests/qt/test_qt_layout_geometry.py`.
- **Phase 2 is partly done, uncommitted**, in `app.py`, `theme/manager.py`, `theme/qss.py`, `screens/settings.py`, `screens/base.py`, `theme/fonts.py`, `components/scroll.py` and `inputs.py`:
  - Palette-based theme switch with no `invalidate_all`.
  - Font fast path using `applicationFontFamilies`.
  - Hide-before-`deleteLater` teardown.
- **Phase 2 not started:**
  - `ASYNC_CARD_BATCH_SIZE` 4→12.
  - `_BadgeStrip` metrics/HFW memoization.
  - `NeoFlowLayout` HFW memo.
  - `NeoBarChart` cached fonts/colors.
- `data.json` has local changes. It must not be committed.

### Scope
**In scope**
- Finish, verify and commit Phase 2.
- Phase 3: all approved Stitch items **S1–S12**.
- Phase 4: `--seed-demo` snapshot matrix and final verification.

**Out of scope**
- Every row marked *Keep Current*:
  - The 5 tabs, GRID|LIST and `filter_card`.
  - Direct card action buttons.
  - The 3:2 Dashboard split and quick COMPLETE.
  - `NeoComboBox` and the branded `QMenu`.
  - `NeoToggle` and the sound previewer.
  - The persistent header and streak badge.
  - Fixed difficulty XP and the quick date chips.
  - The Statistics charts and KPIs.
  - The About card.

### Functional Requirements
- **Theme:** switching Cream/Paper causes zero `refresh()` calls on cached screens, takes under 50 ms, and paints the correct `#FAF7F0`/`#FFFFFF` canvas.
- **Startup:** `QtFonts.init_fonts()` does not call `QFontDatabase.families()` when the bundled families resolve.
- **210-quest stream:** finishes in about 17 batch ticks; `INITIAL_SYNC_CARDS` stays at 6.
- **Scrolling and resizing:** after card init, a scroll or resize triggers no `_badge_metrics` recomputation.
- **Stitch parity:**
  - S1: page header at 40px with a 2px rule, offset underline, and 4px CTA shadow.
  - S2: single 2px tab seams and `label_md` font.
  - S3: sidebar footer tray and a 32×32 avatar.
  - S4: `error_solid` OVERDUE badge and `ink_white` COMPLETED badge.
  - S5: 50% ink modal scrim, header rule and [X] button.
  - S6: floating bottom-right toast that keeps `.text`.
  - S7: max-width containers (960/1040/1360).
  - S8: Dashboard accents.
  - S9: 3 columns when viewport ≥1320px.
  - S10: overdue card surface tint.
  - S11: `.graph-grid` texture, empty state and achievement tiles.
  - S12: form and details micro-polish.
- **Layout:** no horizontal overflow on any of the 7 screens at the 4 test resolutions, and no card stretch regressions.

# Technical Design

### Key Decisions
- **Keep the in-progress Phase 2 code.** Review it and harden it; do not rewrite it. Cache coherence comes from syncing `_cache_tokens` / `_last_shell_token` after a theme apply, not from invalidating.
- **Theme-dependent painting reads `ThemePalette` at paint time,** never at construction. This keeps the no-rebuild theme switch valid when Phase 3 adds new surfaces (scrim, toast, footer tray, `.graph-grid`).
- **Shared painting helpers live in `src/ui_qt/painting/neo.py`:**
  - a `.graph-grid` painter (24px lines, `GRAPH_GRID_COLOR`)
  - single-seam tab borders
- **New badge variant:** `ink_white = (INK, ON_INK)` goes in `src/ui_shared/tokens.py`, so `ui_shared` stays Qt-free.
- **Max widths are layout constants in `src/ui_shared/layout.py`:** `FORM_MAX_WIDTH=960`, `DETAILS_MAX_WIDTH=1040`, `WORKSPACE_MAX_WIDTH=1360`. They are applied through a centered host widget in the `NeoScrollArea` content.
- **3-column quest grid at viewport ≥ 1320:** set by updating `QUEST_GRID_MAX_COLUMNS` and the column function in `layout.py`.

### Proposed Changes
**Phase 2 (remaining)**
- `quest_card.py` `_BadgeStrip`:
  - Cache `(items,row_h,total_w,widest_w)` and `_hfw_cache: dict[int,int]`.
  - Clear both on `QEvent.FontChange` and when badges change.
- `flow_layout.py` `NeoFlowLayout`: add a 1-entry `(width, height)` memo, cleared in `invalidate()`, `addItem()` and `takeAt()`.
- `bar_chart.py`: pre-build the mono/emphasis `QFont` and the grid/ink `QColor` in `__init__`, and rebuild them on FontChange.
- `ui_shared/layout.py`: set `ASYNC_CARD_BATCH_SIZE = 12`.
- Review the uncommitted theme/fonts/scroll diffs and confirm `test_qt_foundation.py`'s `#FFFFFF` QSS assertion still passes.

**Phase 3a: shared components (S1–S6)**
- S1 `page_header.py`:
  - Use `display_lg`, falling back to `headline_lg` below 680px.
  - Add a 2px bottom ink rule and draw the yellow underline below the baseline.
  - Pass `shadow_offset=4` to the primary hero, submit and complete CTAs.
- S2 `tabs.py`: inner buttons paint only their right and outer edges, giving a single 2px seam; switch to the `label_md` font while keeping compact mode.
- S3 `sidebar.py`: add a 2px top divider, a footer tray tinted `main_bg`, the `OPERATOR LVL N` label, and a yellow-bordered % chip. `header.py`: make the avatar 32×32.
- S4 `tokens.py` and the callers in `quests.py`, `quest_card.py` and `quest_details.py`: OVERDUE uses `error_solid`, COMPLETED uses `ink_white`.
- S5 `modal.py`: `#0A0A0A` scrim at 50% alpha, a header divider, and an [X] close button.
- S6 `toast.py` and `app.py`:
  - Remove the toast from the vertical layout.
  - Make it a child overlay of the central widget, placed bottom-right on `resizeEvent`, with a 4px shadow and a 12×12 status square.
  - Keep the `.text` property.

**Phase 3b: layout and screens (S7–S9)**
- S7: center content at the max widths:
  - `quest_form.py` and `settings.py`: 960
  - `quest_details.py`: 1040
  - `dashboard.py`, `statistics.py` and `achievements.py`: 1360
- S8 `dashboard.py`:
  - Underline the mono links and drop the duplicate date from the eyebrow.
  - Use `headline_md` for the rank title and the `blue` +X WK badge.
  - Use 36px achievement tiles with 2px borders.
- S9: 3 quest-grid columns when the viewport is at least 1320px.

**Phase 3c: cards and polish (S10–S12)**
- S10 `quest_card.py`: add an `overdue_surface` flag that sets an `ERROR_BG` surface with white top badges and track. `quests.py` passes it for overdue quests.
- S11:
  - `quests.py` `_render_empty_state`: a centered card with a 64×64 yellow icon box, 4px shadow and `.graph-grid` texture.
  - `achievements.py`: an ink eyebrow square, `.graph-grid` on locked cards, and 44px unlocked icon tiles in deterministic yellow, ink or blue.
- S12:
  - `quest_form.py`: add placeholders.
  - `quest_details.py`: pin the `mono_md` +XX XP REWARD chip to the right, add a 48×48 green check box, and give `_SubtaskRow` a cream hover.

**Phase 4**
- `scripts/capture_qt_screens.py`: add a `--seed-demo` flag that writes a deterministic temp `data.json`, pump the async batches, then capture 7 screens × 2 themes × 2 resolutions.

### Risks
- **Existing tests assert on exact visuals** (toast placement and text, badge variants, `current_cols`, tab widths). Update those assertions explicitly in the same stage.
- **Wider tabs (S2 `label_md`)** could bring back the 820px overflow. The geometry test catches it, and the compact mode stays.
- **Theme-baked colors in new widgets** would break the no-rebuild theme switch. Mitigate by reading the palette at paint time.
- **Toast overlay z-order:** call `raise_()` on show, and add `WA_TransparentForMouseEvents` except on the toast itself.

# Testing

### Validation Approach
After each stage, run `python -m unittest discover -s tests -p "test_*.py" -v` and `python -m unittest tests.qt.test_qt_layout_geometry -v` with `QT_QPA_PLATFORM=windows`.

### Test Changes
- **Extend `test_qt_layout_geometry.py`:**
  - **Theme switch:** zero `refresh()` calls on cached screens, under 50 ms, and canvas colors checked with a grab.
  - **Badge metrics:** a `_badge_metrics` counter stays flat while scrolling a seeded grid.
  - **3-column grid** at 1920×1080.
  - **Max-width clamps:** content no wider than the max width on 1920×1080.
  - **Toast overlay:** it doesn't shift the router's geometry.
- **Extend `test_qt_design_contract.py`:**
  - The import-isolation rules.
  - No `border-radius: [1-9]`, no `QGraphicsDropShadowEffect`, no `.winId()`.
- **Update existing assertions only where an S-item intentionally changes behavior:** toast placement, badge variants, column counts.

### Key Scenarios
- The 7 screens × 4 resolutions overflow matrix stays at 0px with 120 seeded quests.
- The 1-card grid stays compact, and sibling cards in a row have equal heights.
- No subtask text is clipped at any line count or font size.
- The 210-quest stream completes and the test asserting 6 initial cards still passes.

### Visual Check
Capture the 28 PNGs via `capture_qt_screens.py --seed-demo` into the scratch directory. Inspect them for:
- clipping
- the 2px seams and rules
- the scrim and toast
- overdue tint
- `.graph-grid` texture
- Cream/Paper contrast

# Delivery Steps

### ✓ Step 1: Finalize and verify in-progress Phase 2 (theme, fonts, teardown)
The working-tree Phase 2 changes pass every test and are committed as their own change, without `data.json`.
- Review the diffs in `app.py`, `theme/manager.py`, `theme/qss.py`, `screens/settings.py`, `screens/base.py`, `theme/fonts.py`, `components/scroll.py` and `inputs.py`.
- Make sure `_cache_tokens` / `_last_shell_token` are synced after a theme apply and that `SettingsScreen` theme cards update in place.
- Add geometry tests:
  - theme switch makes zero `refresh()` calls, takes under 50 ms, and paints the right canvas color
  - the font fast path does not call `families()`
- Run the full suite. Leave `data.json` out of the commit.

### ✓ Step 2: Complete remaining Phase 2 optimizations
Badge and flow-layout measurements are memoized, streaming uses batches of 12, and `NeoBarChart` caches its paint resources.
- `quest_card.py` `_BadgeStrip`: cached metrics plus `_hfw_cache`, cleared on FontChange.
- `flow_layout.py`: 1-entry HFW memo, cleared in invalidate/addItem/takeAt.
- `bar_chart.py`: pre-built fonts and colors, rebuilt on FontChange.
- `ui_shared/layout.py`: set `ASYNC_CARD_BATCH_SIZE = 12`; keep `INITIAL_SYNC_CARDS = 6`.
- Add a test that the badge-metrics counter stays flat on scroll.
- Re-run the benchmark and record before/after numbers.

### * Step 3: Phase 3a: Shared shell and primitives (S1–S6)
The page header, tabs, sidebar/header, badges, modal and toast match Stitch.
- S1 `page_header.py`: `display_lg` title with responsive fallback, 2px bottom rule, offset underline, and 4px CTA shadows.
- S2 `tabs.py`: single 2px seams via a helper in `painting/neo.py`; `label_md` font that still works in compact mode.
- S3 `sidebar.py` footer tray (2px divider, main_bg tint, OPERATOR LVL N, yellow % chip) and a 32×32 avatar in `header.py`.
- S4: `ink_white` variant in `tokens.py`; OVERDUE uses `error_solid`, COMPLETED uses `ink_white`.
- S5 `modal.py`: 50% ink scrim, header divider and [X] close button.
- S6 `toast.py` / `app.py`: floating bottom-right overlay that keeps `.text`.
- Update the affected test assertions and run the full suite plus the geometry tests (especially 820px).

###   Step 4: Phase 3b: Max-width containers, Dashboard accents, 3-column grid (S7–S9)
Wide screens use centered editorial widths, the Dashboard has the Stitch accents, and My Quests shows 3 columns at viewport ≥1320px.
- Add max-width constants in `ui_shared/layout.py`.
- Apply centered hosts: `quest_form.py` and `settings.py` at 960, `quest_details.py` at 1040, `dashboard.py`/`statistics.py`/`achievements.py` at 1360.
- S8 `dashboard.py`: underlined links, no duplicate date in the eyebrow, `headline_md` rank title, blue WK badge, and 36px achievement tiles with 2px borders.
- S9: column function returns 3 when viewport ≥1320.
- Add tests for the 3-column grid at 1080p and the max-width clamp.

###   Step 5: Phase 3c: Card, texture and micro-polish (S10–S12)
Overdue cards, empty and achievement states, and the form/details screens get the final Stitch polish.
- S10: `QuestCard` `overdue_surface` flag (ERROR_BG surface, white inner badges and track), wired in `quests.py`.
- S11:
  - `.graph-grid` painter in `painting/neo.py`.
  - Centered empty state with a 64×64 yellow icon box in `quests.py`.
  - `achievements.py`: ink eyebrow square, textured locked cards, and 44px unlocked tiles in yellow/ink/blue.
- S12:
  - `quest_form.py` placeholders.
  - `quest_details.py`: right-pinned `mono_md` XP chip, 48×48 green check box, and cream hover on `_SubtaskRow`.
- Run the full suite and the geometry tests.

###   Step 6: Phase 4: Snapshot matrix and final verification
28 deterministic screenshots have been reviewed and the full suite passes.
- `scripts/capture_qt_screens.py`: add a `--seed-demo` flag that writes a temp `data.json` (active, overdue, daily, completed, multi-line subtask quests) and pump async batches before grabbing.
- Capture 7 screens × 2 themes (cream, paper) × 2 sizes (1280×800, 820×600) into the scratch directory and inspect them visually.
- Run the full `unittest` discovery and summarize before/after benchmarks.