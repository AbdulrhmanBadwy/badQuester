# badQuester v1.0

A **Neo-Brutalist desktop productivity center** built with **Python** and **Tkinter** that turns everyday tasks and recurring habits into structured quests with fixed XP rewards, linear leveling, and calendar-based streaks.

**Version:** 1.0 · **Data schema:** 1 · **Status:** Version 1 is implemented; future features below are proposals, not part of this release.

---

## Version 1 Features

- **Dashboard:** Player progress card (Level, Total XP, progress bar, XP to next level), Daily Streak card with a 7-day completion strip, Active Normal Quests summary, Daily Progress checklist, and Recent Activity feed.
- **Normal Quests:** Create, edit, inspect, filter (search, category, difficulty), delete, and complete one-time quests. Completing a normal quest archives an immutable snapshot in Completed History.
- **Daily Quests:** Create, edit, inspect, filter (including today's completion status), complete once per local calendar day, deactivate (preserving past completions), and reactivate recurring daily quests.
- **Completed History:** View completed normal quests and optionally hide items from visible history without deleting underlying XP, level, streak, or statistics records.
- **Fixed XP & Level Progression:**
  - `Easy` = **10 XP**, `Medium` = **25 XP**, `Hard` = **50 XP** (non-customizable).
  - Linear **100 XP per level** (`0–99` = Level 1, `100–199` = Level 2, etc.) with multi-level jump support and level-up notifications.
- **Streaks & Telemetry:**
  - Local calendar-day streaks counting both normal and daily quest completions (multiple completions on the same day count as 1 streak day; missing a full calendar day resets Current Streak to `0` while preserving Longest Streak).
  - Full **Statistics & Progress** screen showing KPI cards, XP breakdown, category & difficulty distributions, and recent completion timeline.
- **Settings & Safe JSON Persistence:**
  - Single-file UTF-8 JSON storage (`data.json`, schema version `1`) with atomic writes and strict corruption protection (corrupted files are never silently overwritten).
  - Edit player display name, export a validated JSON backup, or reset all progress with explicit confirmation.

## Next Feature

The next feature candidate is an **Achievements & Milestones** system, which is intentionally outside v1 scope. It could award badges for milestones such as reaching a level or maintaining a streak. This is a proposal for a future release, not functionality currently available.

Other ideas listed in the implementation plan include multiple player profiles, cloud sync, subtasks, deadlines, priorities, and notifications.

---

## Prerequisites

- **Python 3.10+** with **Tkinter** (included with standard Windows and macOS Python installers).
- **Zero third-party dependencies** — uses Python's standard library only (`tkinter`, `json`, `datetime`, `uuid`, `pathlib`, `unittest`).

## Technology

| Area | Technology |
|---|---|
| Language | Python 3.10+ |
| Desktop UI | Tkinter |
| Persistence | UTF-8 JSON (`data.json`, schema version 1) |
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

The Windows installer creates a Start Menu shortcut and can optionally create a desktop shortcut. It installs per-user and does not require administrator access. The app stores your save data at `%APPDATA%\badQuester\data.json`; uninstalling the app leaves that data in place.

To build the installer from the repository:

1. Install [Inno Setup](https://jrsoftware.org/isinfo.php).
2. Install the build dependency: `python -m pip install -r requirements-build.txt`.
3. Run `.\build_windows.ps1` from PowerShell in the repository directory.
4. Run `dist\installer\badQuester-setup-1.0.0.exe` and follow the setup prompts.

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
├── README.md                            # Project documentation & usage guide
├── assets/
│   └── icons/
├── src/
│   ├── models/
│   │   ├── player.py                    # Player profile model
│   │   ├── quest.py                     # Normal Quest & QuestHistoryRecord models
│   │   └── daily_quest.py               # DailyQuest & DailyCompletionRecord models
│   ├── services/
│   │   ├── quest_service.py             # Normal/daily quest lifecycle & profile helpers
│   │   ├── xp_service.py                # Centralized XP & level calculation service
│   │   ├── streak_service.py            # Centralized current & longest streak service
│   │   └── statistics_service.py        # Aggregated telemetry, breakdowns & recent activity
│   ├── storage/
│   │   └── json_manager.py              # Schema validation, atomic save, export & reset
│   └── ui/
│       ├── app.py                       # Single-window Tkinter shell & 6-screen router
│       ├── theme.py                     # Google Stitch Neo-Brutalist design tokens & fonts
│       ├── components/
│       │   ├── sidebar.py               # Persistent sidebar & live Operator Status card
│       │   ├── quest_card.py            # Reusable tactical quest card
│       │   └── widgets.py               # BrutalistCard, Button, Badge, Tabs, ProgressBar, ScrollableFrame
│       └── screens/
│           ├── dashboard.py             # Screen 01 — Dashboard
│           ├── quests.py                # Screen 02 — Quest Management & Completed History
│           ├── quest_form.py            # Screen 03 — Create / Edit Quest
│           ├── quest_details.py         # Screen 04 — Quest Details
│           ├── statistics.py            # Screen 05 — Statistics & Progress
│           └── settings.py              # Screen 06 — Settings & Data Management
├── tests/
│   ├── test_models_and_storage.py       # Models, validation, atomic save & corruption safety
│   ├── test_quest_service.py            # Normal & daily quest business rules
│   ├── test_xp_service.py               # XP rewards, level boundaries & multi-level jumps
│   ├── test_streak_and_statistics.py    # Streak rules, missed-day reset & statistics
│   ├── test_ui_navigation.py            # Single-window shell & 6-screen navigation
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
