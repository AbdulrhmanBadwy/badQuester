
# badQuester — UI Screens Specification

**Document:** UI Screens Specification  
**Project:** badQuester  
**Version:** 3.0  
**Status:** Implemented (PySide6 Default)  
**GUI Framework:** PySide6 (Qt 6, `PySide6-Essentials`; legacy Tkinter available via `--ui tk` in v3.0.0)  
**Storage:** JSON (schema v2, backward compatible with v1)  
**Design Reference:** Google Stitch — Quest Neo-Brutalist Productivity Center (`design-context/tokens.json`)

---

# 1. UI Overview

## 1.1 Purpose

This document defines the graphical user interface of badQuester.

It describes:
- Application navigation.
- Screen layouts and components.
- User interactions.
- Buttons and their behaviors.
- Validation and confirmation messages.
- Empty and error states.

The UI must follow the approved Data Model and Business Rules.

## 1.2 Design Direction

The application uses a Neo-Brutalist visual style.

Main characteristics:
- Bold black borders.
- High-contrast colors.
- Strong typography.
- Simple rectangular cards.
- Yellow accent elements.
- Clear visual hierarchy.
- Minimal unnecessary decoration.

The Google Stitch design is the visual reference, not a requirement to reproduce the original HTML/CSS implementation exactly.

## 1.3 Main Navigation

The application contains seven main screens:

1. Dashboard (`dashboard`)
2. Quest Management (`quests` — ALL, Active, Daily, Completed, Archived in Grid & List modes)
3. Create/Edit Quest (`quest_form` — 4-section form with timelines & multi-line subtasks)
4. Quest Details (`quest_details` — dossier, interactive split-XP subtasks checklist & actions)
5. Statistics & Progress (`statistics` — 6 KPIs, weekly/6-week `NeoBarChart`s, breakdowns & timeline)
6. Achievements (`achievements` — 12-badge milestone archive with bonus XP & progress bars)
7. Settings (`settings` — Operator profile, live Cream/Paper QSS theme switch, audio, alerts & data)

## 1.4 Global Layout

The application uses a persistent sidebar and a main content area.

### Sidebar

Components:
- Application logo and name: badQuester.
- Dashboard navigation item.
- Quests navigation item.
- Statistics navigation item.
- Settings navigation item.
- Player Level indicator.

### Main Content Area

Contains:
- Current screen title.
- Screen-specific content.
- Relevant action buttons.

### Global UI Rules

- Navigation must be consistent across screens.
- The current screen must be visually highlighted.
- Buttons must provide clear feedback.
- Destructive actions require confirmation.
- Data changes must be saved to JSON.
- The application must refresh relevant UI elements after data changes.

---

# 2. Screen 01 — Dashboard

## 2.1 Purpose

The Dashboard is the main screen displayed when the application starts.

It provides a quick overview of the player's current progress and available quests.

## 2.2 Components

### A. Welcome, Header

Displays:
- Player name.
- Welcome message.
- Current date.

### B. Player Progress Card

Displays:
- Current Level.
- Total XP.
- XP required for the next level.
- Level progress bar.
- Remaining XP to next level.

All values are calculated from stored completion history.

### C. Current Streak Card

Displays:
- Current Streak.
- Longest Streak.
- Streak indicator.

Streak values follow the Business Rules.

### D. Active Quests Summary

Displays:
- Number of active normal quests.
- A short list of active quests.
- A button to open Quest Management.

### E. Daily Quests Summary

Displays:
- Daily quests completed today.
- Total active daily quests.
- Daily completion progress.
- A short list of available daily quests.

### F. Recent Activity

Displays recent completion records.

Each item shows:
- Quest title.
- XP awarded.
- Completion date.

## 2.3 Interactions

| Element | Action |
|---|---|
| Quest card | Open Quest Details |
| View All Quests | Open Quest Management |
| Complete Daily Quest | Complete the selected daily quest |
| Statistics shortcut | Open Statistics & Progress |
| Player progress card | Display current progress information |

## 2.4 Empty States

If there are no active normal quests:

Display a message encouraging the player to create their first quest.

If there are no daily quests:

Display a message encouraging the player to create a daily quest.

If there is no recent activity:

Display a message indicating that no quests have been completed yet.

---

# 3. Screen 02 — Quest Management

## 3.1 Purpose

This screen allows the player to view, create, edit, complete, and delete quests.

## 3.2 Main Layout

The screen contains three sections:

1. Normal Quests
2. Daily Quests
3. Completed History

These sections can be displayed using tabs or clearly separated sections.

## 3.3 Normal Quests Section

Displays all currently active normal quests.

Each quest card displays:
- Quest title.
- Description (if available).
- Category.
- Difficulty.
- XP reward.
- Creation date.

Available actions:
- View Details.
- Edit Quest.
- Complete Quest.
- Delete Quest.

### Completion Behavior

When the player completes a normal quest:
1. The application records the completion.
2. A snapshot is added to quest_history.
3. The original quest is removed from active quests.
4. XP is awarded.
5. Level and streak are recalculated.
6. Dashboard and Statistics are refreshed.

A normal quest can only be completed once.

## 3.4 Daily Quests Section

Displays active daily quests.

Each daily quest card displays:
- Quest title.
- Description (if available).
- Category.
- Difficulty.
- XP reward.
- Today's completion status.

Available actions:
- View Details.
- Edit Quest.
- Complete Today.
- Deactivate Quest.

### Completion Behavior

A daily quest can be completed once per local calendar day.

After completion:
- Its status changes to Completed Today.
- The completion record is saved.
- XP is awarded.
- The quest remains active.
- It becomes available again on the next calendar day.

### Deactivation Behavior

Deactivating a daily quest:
- Sets is_active to false.
- Prevents future completions.
- Preserves previous completion records.
- Allows the player to reactivate it later.

## 3.5 Completed History Section

Displays completed normal quests.

Each record displays:
- Quest title.
- Category.
- Difficulty.
- XP awarded.
- Completion date.

Available action:
- Remove from visible history.

Removing a record from visible history must not delete its underlying historical data or refund XP.

## 3.6 Interactions

| Element | Action |
|---|---|
| Add Normal Quest | Open Create/Edit Quest |
| Add Daily Quest | Open Create/Edit Quest |
| Quest card | Open Quest Details |
| Edit | Open Create/Edit Quest with existing data |
| Complete | Complete selected quest |
| Delete | Show confirmation and delete active normal quest |
| Deactivate | Show confirmation and deactivate daily quest |
| Reactivate | Reactivate inactive daily quest |
| History removal | Show confirmation before hiding the record |

## 3.7 Filters

Normal quests can be filtered by:
- Category.
- Difficulty.

Daily quests can be filtered by:
- Category.
- Difficulty.
- Today's completion status.

Filters are for display only and do not modify stored data.

---

# 4. Screen 03 — Create/Edit Quest

## 4.1 Purpose

This screen provides a shared form for creating and editing normal and daily quests.

## 4.2 Quest Type

The player selects one of two types:

- Normal Quest
- Daily Quest

The selected type determines which collection stores the quest.

## 4.3 Form Fields

| Field | Type | Required |
|---|---|---|
| Title | Text input | Yes |
| Description | Multiline text | No |
| Category | Dropdown | Yes |
| Difficulty | Dropdown | Yes |
| Quest Type | Selection | Yes |

### Available Categories

- Programming
- Education
- Health
- Reading
- Personal
- Other

### Available Difficulties

| Difficulty | XP Reward |
|---|---:|
| Easy | 10 XP |
| Medium | 25 XP |
| Hard | 50 XP |

XP reward is automatically assigned based on difficulty.

The player cannot manually customize XP.

## 4.4 Form Actions

| Button | Action |
|---|---|
| Save Quest | Validate and save the quest |
| Cancel | Return to previous screen |
| Clear Form | Clear entered information (creation mode only) |

## 4.5 Validation Rules

- Title cannot be empty.
- Title must contain non-whitespace characters.
- Category must be selected.
- Difficulty must be selected.
- Description is optional.
- XP must be assigned automatically.

## 4.6 Creation Behavior

When creating a normal quest:
- Generate a unique ID.
- Save it to quests.
- Set created_at.
- Assign XP based on difficulty.

When creating a daily quest:
- Generate a unique ID.
- Save it to daily_quests.
- Set is_active to true.
- Set created_at.
- Assign XP based on difficulty.

## 4.7 Editing Behavior

- Only active quests can be edited.
- Completed normal quests cannot be edited.
- Inactive daily quests must be reactivated before editing.
- Editing a daily quest must not modify previous completion records.

---

# 5. Screen 04 — Quest Details

## 5.1 Purpose

Displays complete information about a selected quest.

The screen supports both normal and daily quests.

## 5.2 Components

Displays:
- Quest title.
- Description.
- Quest type.
- Category.
- Difficulty.
- XP reward.
- Creation date.
- Current status.

## 5.3 Normal Quest Actions

Available actions:
- Complete Quest.
- Edit Quest.
- Delete Quest.
- Back to Quest Management.

### Complete Quest

Completes the quest permanently and moves it to quest_history.

### Delete Quest

Permanently removes the active quest without awarding XP.

A confirmation dialog must appear before deletion.

## 5.4 Daily Quest Actions

Available actions:
- Complete Today.
- Edit Quest.
- Deactivate Quest.
- Reactivate Quest (if inactive).
- Back to Quest Management.

### Complete Today

Creates a daily completion record and awards XP.

If already completed today, the action must be disabled.

### Deactivate Quest

Changes is_active to false.

Previous completion records remain unchanged.

---

# 6. Screen 05 — Statistics & Progress

## 6.1 Purpose

Provides an overview of the player's historical performance and progression.

All statistics must be calculated from quest_history and daily_completions.

## 6.2 Components

### A. XP Overview

Displays:
- Total XP.
- Current Level.
- XP progress toward the next level.

### B. Quest Statistics

Displays:
- Total completed normal quests.
- Total daily completions.
- Total completions.

### C. Streak Statistics

Displays:
- Current Streak.
- Longest Streak.

### D. Category Statistics

Displays completed quest counts grouped by category.

Categories:
- Programming.
- Education.
- Health.
- Reading.
- Personal.
- Other.

### E. Difficulty Statistics

Displays completed quest counts grouped by difficulty.

- Easy.
- Medium.
- Hard.

### F. Recent Completion Activity

Displays recent completion records with:
- Quest title.
- Completion type.
- XP awarded.
- Completion date.

## 6.3 Display Rules

- Statistics must reflect actual stored data.
- Total XP must be calculated from historical XP awards.
- Daily completions must be counted separately from normal quest completions.
- Current and longest streaks must follow the Business Rules.
- Empty statistics must display zero values rather than errors.

Charts are optional for version 1. Simple labels, cards, and progress bars are sufficient.

---

# 7. Screen 06 — Settings

## 7.1 Purpose

Allows the player to manage basic application preferences and data.

## 7.2 Player Profile

Displays:
- Player name.
- Account creation date.

Available action:
- Edit Player Name.

Changing the player name must not affect quest history, XP, level, or streak.

## 7.3 Data Management

Available actions:

### Export Data

Allows the player to save a copy of the current JSON data file to a selected location.

### Reset Progress

Allows the player to reset application data.

Before resetting:
- Display a clear warning.
- Require confirmation.
- Explain that quests, completion history, XP, and streak statistics will be lost.

Resetting must restore a valid initial application state.

## 7.4 About

Displays:
- Application name.
- Version.
- Short application description.

---

# 8. Global Interaction Rules

## 8.1 Confirmation Dialogs

Confirmation is required before:
- Deleting a normal quest.
- Deactivating a daily quest.
- Removing a record from visible history.
- Resetting application data.

## 8.2 Success Feedback

After successful actions, display a clear message.

Examples:
- Quest created successfully.
- Quest updated successfully.
- Quest completed! XP awarded.
- Daily quest completed for today.
- Daily quest deactivated.

## 8.3 Error Feedback

If an operation fails:
- Display a readable error message.
- Do not silently ignore the failure.
- Preserve existing valid data.
- Avoid showing technical error details to ordinary users.

## 8.4 Duplicate Completion Prevention

The UI must prevent:
- Completing the same normal quest more than once.
- Completing the same daily quest more than once on the same local date.

The underlying business logic must enforce these restrictions even if the UI is bypassed.

## 8.5 Refresh Behavior

After any successful data-changing operation:
- Update the current screen.
- Refresh relevant dashboard information.
- Recalculate XP and Level.
- Recalculate Current Streak and Longest Streak when necessary.
- Update completion statistics.

---

# 9. Navigation Flow

Main navigation:

Dashboard
  ├── Quest Management
  │     ├── Create Normal Quest
  │     ├── Create Daily Quest
  │     ├── Quest Details
  │     └── Completed History
  │
  ├── Statistics & Progress
  │
  └── Settings

Create/Edit Quest and Quest Details are contextual screens.

They can be opened from Quest Management or relevant dashboard actions.

---

# 10. PySide6 Implementation Guidelines (v3.0.0)

## 10.1 Main Window & Shell

Use one main `QMainWindow` (`QtBadQuesterApp` in `src/ui_qt/app.py`) enforcing `SetCurrentProcessExplicitAppUserModelID` before `QApplication()`.

Structure:
- Persistent `Sidebar` (`252px`, 5 primary nav links + Operator Status card).
- Persistent `TopHeader` (greeting, system badge, Operator profile chip).
- Inline `NeoToast` bar and in-window `NeoModal` confirmation dialog (`QEventLoop`, cleanly cancelled on `closeEvent`).
- Lazy `ScreenRouter` (`QStackedWidget`) keeping only the active screen visible and reusing clean screens via O(1) storage revision tokens (`src/ui_shared/screen_cache.py`).

## 10.2 Screen Modules (`src/ui_qt/screens/`)

Each screen subclasses `BaseScreen` (wrapping `NeoScrollArea`):

- `dashboard.py`
- `quests.py` (with progressive card streaming: `INITIAL_SYNC_CARDS = 6`, async batch size `4`, `_render_generation` guard)
- `quest_form.py` (`AutoGrowPlainTextEdit` subtasks: `Enter` inserts row below, `Shift+Enter` newline)
- `quest_details.py`
- `statistics.py`
- `achievements.py`
- `settings.py`

## 10.3 Reusable Neo-Brutalist Components (`src/ui_qt/components/`)

All custom surfaces paint `0px` corners, `2px` `#0A0A0A` borders, and `4px`/`2px` hard offset shadows directly inside `paintEvent()` via `QPainter` (never `QGraphicsDropShadowEffect`):

- `NeoCard`, `NeoButton`, `NeoBadge`, `NeoTabs`, `NeoProgressBar`, `NeoCheckBox`, `NeoToggle`, `NeoEyebrow`, `NeoPageHeader`
- `QuestCard` (responsive Grid & List modes, `<= 14` child widgets per card)
- `NeoFlowLayout` (zero-widget wrapping `QLayout` preventing horizontal overflow down to `820×600`)
- `NeoBarChart`, `NeoLineEdit`, `NeoPlainTextEdit`, `AutoGrowPlainTextEdit`, `NeoComboBox`, `NeoScrollArea`, `NeoModal`, `NeoToast`

## 10.4 UI and Business Logic Separation

Strict layer isolation (enforced by `test_strict_architecture_layer_isolation`):
- `src/ui_qt/` never imports `src.storage`, `json`, `tkinter`, or `PySide6.QtMultimedia`.
- `src/ui_shared/` holds UI-agnostic tokens, palette, typography, formatting, layout breakpoints, actions, chart specs, and the WinMM audio engine (`_WinMMPersistentPlayer`).
- `src/models/`, `src/services/`, and `src/storage/` never import `PySide6`, `shiboken6`, or `tkinter`.

## 10.5 Design Consistency & Live Theming

Colors, borders, shadows, and typography derive from `design-context/tokens.json` via `src/ui_shared/tokens.py`, with OFL Stitch fonts bundled under `assets/fonts/`. `ThemeManager` switches live between **Archival Cream (`#FAF7F0`)** and **High-Contrast Paper (`#FFFFFF`)** via dynamic QSS without rebuilding screens.

---

# 11. Version 1 Scope

## Included

- Dashboard.
- Normal Quest Management.
- Daily Quest Management.
- Quest Creation and Editing.
- Quest Completion.
- Quest History.
- XP and Level Display.
- Current and Longest Streak.
- Basic Statistics.
- Basic Settings.
- JSON Data Export.
- Progress Reset.

## Excluded

- Achievements.
- Subtasks.
- Deadlines.
- Start Dates.
- Custom XP Rewards.
- Custom Priority.
- Multiple Player Accounts.
- Cloud Synchronization.
- Multiplayer.
- Notifications.
- Advanced Analytics.

---

# 12. Acceptance Criteria

The UI specification is considered implemented when:

- [ ] All six main screens are accessible.
- [ ] Navigation works correctly.
- [ ] The Dashboard displays accurate player progress.
- [ ] Normal quests can be created, edited, completed, and deleted.
- [ ] Daily quests can be created, edited, completed, deactivated, and reactivated.
- [ ] Daily quests cannot be completed twice on the same day.
- [ ] Completed normal quests appear in history.
- [ ] Statistics reflect actual completion records.
- [ ] XP and Level update after completion.
- [ ] Streak values follow the approved Business Rules.
- [ ] Settings allow editing the player name.
- [ ] Data can be exported.
- [ ] Reset requires confirmation.
- [ ] Invalid operations display clear feedback.
- [ ] The UI follows the approved Neo-Brutalist design direction.
- [ ] All operations preserve JSON data integrity.

---

**End of Document**

**Document Version:** 1.0
**Project:** badQuester
