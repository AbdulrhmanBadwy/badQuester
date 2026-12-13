# badQuester v2.2

A **Neo-Brutalist desktop productivity center** built with **Python** and **Tkinter** that turns everyday tasks and recurring habits into structured quests with split-XP subtasks, deadlines, milestone achievements, tactile sound effects, linear leveling, and calendar-based streaks.

**Version:** 2.2.0 · **Data schema:** 2 (auto-upgrades v1 saves) · **Status:** Full Google Stitch 7-Screen & Tactical Audio Parity

---

## Implemented Features (v1.0 & v1.1)

### Core Productivity & Gamification (v1.0)
- **Dashboard:** Player progress card (Level, Total XP, progress bar, XP to next level), Daily Streak card with a 7-day completion strip, Active Normal Quests summary, Daily Progress checklist, and Recent Activity feed.
- **Normal Quests:** Create, edit, inspect, filter (search, category, difficulty), delete, and complete one-time quests. Completing a normal quest archives an immutable snapshot in Completed History.
- **Daily Quests:** Create, edit, inspect, filter (including today's completion status), complete once per local calendar day, deactivate (preserving past completions), and reactivate recurring daily quests.
- **Completed History:** View completed normal quests and optionally hide items from visible history without deleting underlying XP, level, streak, or statistics records.
- **Fixed XP & Level Progression:**
  - `Easy` = **10 XP**, `Medium` = **25 XP**, `Hard` = **50 XP** (non-customizable).
  - Linear **100 XP per level** (`0–99` = Level 1, `100–199` = Level 2, etc.) with multi-level jump support and level-up notifications.
- **Streaks:** Local calendar-day streaks counting both normal and daily quest completions (multiple completions on the same day count as 1 streak day; missing a full calendar day resets Current Streak to `0` while preserving Longest Streak).
- **Settings & Safe JSON Persistence:**
  - Single-file UTF-8 JSON storage (`data.json`, schema version `1`) with atomic writes and strict corruption protection (corrupted files are never silently overwritten).
  - Edit player display name, export a validated JSON backup, or reset all progress with explicit confirmation.

### New in v1.1.0
- **Redesigned Statistics & Progress Screen:** Modeled directly after the Google Stitch Neo-Brutalist layout — featuring a 6-card KPI strip (`TOTAL XP` with weekly delta, `LEVEL`, `COMPLETED`, `COMPLETION %`, `STREAK`, `BEST STREAK`), **Weekly Activity (Mon–Sun)** bar chart, **6-Week XP History** bar chart, sorted **Category Distribution** bars, and a vertical-rail **Activity Timeline** with quick link to history.
- **Adaptive / Responsive UI:** Dynamic text wrapping and responsive multi-column breakpoints across all 6 screens so layouts scale cleanly from compact windows (`820×600`) up to full-screen displays without clipping or overlapping controls.
- **Seamless In-Place Windows Upgrades & Automated Releases:** Installing a newer release automatically closes any running instance, updates in the same directory, and preserves `%APPDATA%\badQuester\data.json`. Tagged releases (`v*`) automatically build and publish Windows installers via GitHub Actions.

---

### New in v2.0.0 (Google Stitch 7-Screen & System Parity)
- **7-Screen Navigation & Achievements Screen (`06 — Achievements`):** Full 12-badge milestone system with geometric vector emblems, bonus XP rewards (`+25` to `+200 XP`), unlocked archive, and locked targets with live progress bars — surfaced across the Sidebar, Dashboard (`Recent Achievements`), and Statistics (`Achievement Timeline`).
- **Optional Subtasks with Deterministic Split XP & Auto-Completion:** Break normal quests into checkable subtasks in the 4-section Create/Edit form and toggle them live on Quest Details; the quest's difficulty XP (`10 / 25 / 50 XP`) divides cleanly across subtasks, and checking off the final subtask automatically completes the parent quest with zero double-counting.
- **Multi-Day Timelines, Deadlines & Urgency Highlighting:** Optional `Start Date` and `Deadline` fields with elapsed timeframe progress bars and red `OVERDUE` / `DUE SOON` highlighting on Dashboard, My Quests, and Quest Details.
- **Archived Tab, Sort & Grid / List View Toggle:** Archive/restore quests without losing history, sort by `Newest`, `Difficulty`, `Deadline`, or `XP Reward`, and switch between 2-column **Grid** cards and compact **List** rows.
- **Extended Settings, Live Theme Switcher & Custom Modals:** Extended Operator Profile (`Display Name`, `Handle`, `Role / Rank Title`, `Email`), live theme switching between **Archival Cream (`#FAF7F0`)** and **High-Contrast Paper (`#FFFFFF`)**, in-app Notification toggles, `MISSION ACCOMPLISHED` celebration banner, and in-window Neo-Brutalist confirmation modals (zero extra OS popup windows).
- **Seamless `v1 → v2` Schema Upgrade:** Existing `data.json` (`schema_version: 1`) files automatically load and upgrade cleanly to `schema_version: 2`.

### New in v2.1.0 (Tactile Audio System & Workflow Refinements)
- **8-Slot Custom Tactical Sound Effects (`assets/sounds/`):** Zero-dependency asynchronous `.wav` audio feedback (`click`, `create_task`, `subtask_complete`, `quest_complete`, `levelup`, `new_achievement_gain`, `delete`, `error`) with priority lock protection, persisted mute preference (`Player.sound_enabled`), an 8-slot preview selector in **Settings**, dedicated `delete.wav` feedback on **CLEAR FORM**, and drop-in `.wav` file customization.
- **Auto-Complete Quest on Final Subtask:** Checking off the last remaining uncompleted subtask automatically completes the parent Normal Quest into `quest_history` with zero XP double-counting, plays the completion chime, and transitions **Quest Details** directly to the `MISSION ACCOMPLISHED` banner.
- **Unified `My Quests → ALL` Roster:** View all non-archived tasks together in `ALL`—uncompleted Normal quests, Daily quests (pending & completed today), and completed Normal quests—with live search, filters, and sorting.
- **Adaptive Card Footers & Hero Baseline Alignment:** Overflow-proof multi-row action button wrapping on narrow `QuestCard` footers and pixel-aligned `PageHeaderBanner` headline baselines.

### New in v2.2.0 (Instant Navigation, Zero-Lag Audio & Multi-Line Input UX)
- **Instant Screen Transitions & Progressive Card Streaming:** Single-mapped-screen routing with O(1) `(mtime_ns, size)`-validated storage revision tokens, off-screen layout construction, flattened Win32 widget hierarchy, upfront card width sizing, and progressive above-the-fold card streaming—reducing repeat screen switches to **~3–4 ms** and accelerating cold large-roster renders by **5×**.
- **Zero-Lag Persistent WinMM In-Memory Audio Engine:** Warm persistent `44.1 kHz, 16-bit stereo` WinMM `HWAVEOUT` stream with preloaded, pre-roll-trimmed RAM buffers and instant `<ButtonPress-1>` tactile click triggers, eliminating ~500 ms WASAPI cold-start latency while keeping zero third-party dependencies.
- **Multi-Line Subtasks (`Enter` & `Shift+Enter`):** Subtask inputs in **Create / Edit Quest** now expand automatically across lines—press **`Enter`** to insert and focus a new subtask directly below, or **`Shift+Enter`** to add a new line inside the same subtask.
- **Universal Input Clipboard & Right-Click Context Menu:** Every input across the application (`Entry`, `Text`, `Combobox`) supports a Neo-Brutalist right-click **`CUT / COPY / PASTE / SELECT ALL`** menu plus keyboard-layout-independent `Ctrl+C / Ctrl+V / Ctrl+X / Ctrl+A` (and `Ctrl+Z / Ctrl+Y` undo/redo) shortcuts that work reliably across non-Latin keyboard layouts (e.g., Arabic) and Caps Lock.

---

## Roadmap (Upcoming Releases)

- [ ] **Timeline & Calendar:** Interactive calendar and visual timeline view for scheduling, tracking, and inspecting multi-day quests, upcoming deadlines, and daily check-in history.

---

## Customizing Sound Effects (`assets/sounds/`)

`badQuester` ships with 8 crisp 16-bit `44.1 kHz` PCM `.wav` sounds preloaded into memory and played over a persistent low-latency Windows WinMM audio stream (with automatic `winsound` / OS CLI fallback and zero third-party packages required). You can replace any of these files with your own `.wav` audio while keeping the same filename:

| File | Trigger |
|---|---|
| `assets/sounds/click.wav` | Buttons, sidebar navigation, tabs, toggles, links, dropdowns, and unchecking subtasks |
| `assets/sounds/create_task.wav` | Creating a new Normal Quest or Daily Quest |
| `assets/sounds/subtask_complete.wav` | Checking off an individual subtask (`+split XP`) |
| `assets/sounds/quest_complete.wav` | Completing a Normal Quest or Daily Quest check-in |
| `assets/sounds/levelup.wav` | Reaching a new Operator Level |
| `assets/sounds/new_achievement_gain.wav` | Unlocking a new Achievement badge |
| `assets/sounds/delete.wav` | Clearing the quest creation form, deleting a quest, deactivating a daily quest, or resetting progress |
| `assets/sounds/error.wav` | Form validation errors or service error notifications |

---

## Prerequisites

- **Python 3.10+** with **Tkinter** (included with standard Windows and macOS Python installers).
- **Zero third-party dependencies** — uses Python's standard library only (`tkinter`, `json`, `datetime`, `uuid`, `pathlib`, `unittest`).

## Technology

| Area | Technology |
|---|---|
| Language | Python 3.10+ |
| Desktop UI | Tkinter |
| Persistence | UTF-8 JSON (`data.json`, schema version 2, auto-upgrades v1) |
| Data models | Python dataclasses and type hints |
| Tests | `unittest` |
| Runtime dependencies | Python standard library only |

---

## Quick Start

### 1. Run the Application

```bash
python main.py
```

On first launch, `badQuester` automatically creates `data.json` in the project root with a default player profile (`Player`) and opens the **Dashboard**.

### 2. Run the Automated Test Suite

```bash
python -m unittest discover -s tests -v
```

## Install on Windows

Download the latest Windows setup installer (`badQuester-setup-2.2.0.exe`) directly from the [GitHub Releases](https://github.com/AbdulrhmanBadwy/badQuester/releases/latest) page.

The Windows installer creates a Start Menu shortcut and can optionally create a desktop shortcut. It installs per-user and does not require administrator access. The app stores your save data at `%APPDATA%\badQuester\data.json`; upgrading over an older version (e.g., `v1.0.0` / `v1.1.0` / `v2.0.0` / `v2.1.0` → `v2.2.0`) or uninstalling the app preserves and upgrades your saved data automatically.

To build the installer from the repository:

1. Install [Inno Setup](https://jrsoftware.org/isinfo.php).
2. Install the build dependency: `python -m pip install -r requirements-build.txt`.
3. Run `.\build_windows.ps1` from PowerShell in the repository directory.
4. Run `dist\installer\badQuester-setup-2.2.0.exe` and follow the setup prompts.

The script also creates `dist\badQuester.exe`. The installer and executable are local build outputs and are not checked into the repository.

## Contributing

Contributions to bug fixes, usability, documentation, and future features are welcome. Before opening a pull request:

1. Fork the repository and create a focused branch for your change.
2. Keep business rules in `src/services/`, JSON access in `src/storage/`, and Tkinter presentation in `src/ui/`. UI code should call services rather than access `data.json` directly.
3. Add or update focused `unittest` coverage for behavior changes.
4. Run the full test suite with `python -m unittest discover -s tests -v`.
5. Open a pull request describing the change and its test results. Do not include personal save data or unrelated generated files.

---

## Project Architecture & Structure

`badQuester` uses a strict 3-layer architecture:
- **UI Layer (`src/ui/`)** — Tkinter screens and Neo-Brutalist components; communicates only with Services (never accesses `data.json` directly).
- **Business Logic Layer (`src/services/`)** — Pure Python services with zero Tkinter dependency.
- **Storage Layer (`src/storage/`)** — Sole owner of `data.json` reading, validation, and atomic writing.

### Entity Relationships

The project’s [Excalidraw sketch](structure.excalidraw) contains early planning notes. The diagram below reflects the implemented v1 JSON model and clarifies places where the sketch is outdated:

```mermaid
erDiagram
    APP_DATA ||--|| PLAYER : contains
    APP_DATA ||--o{ ACTIVE_QUEST : contains
    APP_DATA ||--o{ QUEST_HISTORY : contains
    APP_DATA ||--o{ DAILY_QUEST : contains
    APP_DATA ||--o{ DAILY_COMPLETION : contains
    ACTIVE_QUEST ||--o| QUEST_HISTORY : "completed into snapshot"
    DAILY_QUEST ||--o{ DAILY_COMPLETION : "daily_quest_id"

    APP_DATA {
        int schema_version
    }
    PLAYER {
        string name
        datetime created_at
    }
    ACTIVE_QUEST {
        string id
        string title
        string category
        string difficulty
        int xp_reward
        datetime created_at
    }
    QUEST_HISTORY {
        string id
        string quest_id
        string title_snapshot
        string category_snapshot
        string difficulty_snapshot
        int xp_awarded
        datetime completed_at
        boolean is_hidden
    }
    DAILY_QUEST {
        string id
        string title
        string category
        string difficulty
        int xp_reward
        boolean is_active
        datetime created_at
    }
    DAILY_COMPLETION {
        string id
        string daily_quest_id
        date completed_date
        int xp_awarded
        datetime completed_at
    }
```

`APP_DATA` is the single JSON document, not a separately stored database table. It contains one `PLAYER` profile and the four quest/history collections; there are no per-player foreign keys in v1. Completing a normal quest removes it from `ACTIVE_QUEST` and records its details as a snapshot in `QUEST_HISTORY` (`quest_id` identifies the original quest, which is no longer active). A `DAILY_QUEST` remains in its collection when deactivated, so its completion records continue to reference it. A daily quest can have many completion records, but at most one for each local calendar date.

XP, level, and streak values are derived rather than stored on `PLAYER`: XP is summed from both history collections, level is calculated from total XP, and streak dates include completions from both normal and daily quests. Multiple completions on the same date count as one streak day. This corrects the early sketch’s implication that only daily completions maintain a streak. Hidden normal-quest history remains part of XP and statistics.

```text
badQuester/
├── main.py                              # Application entry point & startup error guard
├── data.json                            # Local JSON persistence (auto-created on first run)
├── requirements.txt                     # Standard-library-only dependency note
├── requirements-build.txt               # PyInstaller build dependency
├── build_windows.ps1                    # Build the Windows executable and installer
├── installer/
│   └── badQuester.iss                   # Inno Setup installer definition
├── .github/
│   └── workflows/
│       └── release.yml                  # Automated Windows build & GitHub Release workflow
├── README.md                            # Project documentation & usage guide
├── assets/
│   ├── icons/
│   └── sounds/                          # 8 drop-in customizable .wav sound effects
├── src/
│   ├── models/
│   │   ├── player.py                    # Player profile & preferences model
│   │   ├── quest.py                     # Normal Quest, Subtask & QuestHistoryRecord models
│   │   ├── daily_quest.py               # DailyQuest & DailyCompletionRecord models
│   │   └── achievement.py               # 12-badge Achievement catalog & unlock records
│   ├── services/
│   │   ├── quest_service.py             # Quest, subtask, timeline, archive & profile rules
│   │   ├── achievement_service.py       # Milestone evaluation, auto-unlocking & bonus XP
│   │   ├── xp_service.py                # Centralized XP & level calculation service
│   │   ├── streak_service.py            # Centralized current & longest streak service
│   │   └── statistics_service.py        # Aggregated telemetry, breakdowns & timelines
│   ├── storage/
│   │   └── json_manager.py              # Schema v1->v2 migration, validation & atomic save
│   └── ui/
│       ├── app.py                       # Single-window Tkinter shell & 7-screen router
│       ├── sound.py                     # Asynchronous .wav SoundManager & priority guard
│       ├── theme.py                     # Google Stitch Neo-Brutalist tokens & live theme switch
│       ├── components/
│       │   ├── sidebar.py               # Persistent 5-link sidebar & live Operator Status card
│       │   ├── quest_card.py            # Reusable Grid & List tactical quest card
│       │   └── widgets.py               # Card, Button, Badge, Tabs, Modal, Checkbox, Toggle
│       └── screens/
│           ├── dashboard.py             # Screen 01 — Dashboard
│           ├── quests.py                # Screen 02 — Quest Management (Active/Daily/Completed/Archived)
│           ├── quest_form.py            # Screen 03 — Create / Edit Quest (4-section form)
│           ├── quest_details.py         # Screen 04 — Quest Details & Subtasks Checklist
│           ├── statistics.py            # Screen 05 — Statistics & Progress
│           ├── achievements.py          # Screen 06 — Achievements Archive
│           └── settings.py              # Screen 07 — Settings, Themes, Alerts & Data
├── tests/
│   ├── test_models_and_storage.py       # Models, v1->v2 migration, atomic save & corruption safety
│   ├── test_quest_service.py            # Normal & daily quest business rules
│   ├── test_xp_service.py               # XP rewards, level boundaries & multi-level jumps
│   ├── test_sound_system.py             # 8-slot .wav validation, priority lock & UI audio triggers
│   ├── test_streak_and_statistics.py    # Streak rules, missed-day reset & statistics
│   ├── test_subtasks_deadlines_achievements.py # Subtasks, deadlines, archive, achievements & modals
│   ├── test_ui_navigation.py            # Single-window shell & 7-screen navigation
│   ├── test_ui_phase7_screens.py        # Dashboard, Quests, Form, Details & History UI
│   ├── test_ui_phase8_settings.py       # Settings profile, export & reset confirmation
│   └── test_phase9_e2e_and_recovery.py  # Architecture isolation, restart & backup recovery
└── docs/
    ├── 01_data_model.md
    ├── 02_business_rules.md
    ├── 03_ui_screens.md
    ├── 04_architecture.md
    └── 05_implementation.md
```

---

## Data Recovery & Backups

- Use **Settings → Export Data** at any time to save a validated JSON backup copy.
- If `data.json` is ever externally corrupted, `badQuester` displays a clear startup error and **refuses to overwrite** the file so you can repair it or replace it with an exported backup.
