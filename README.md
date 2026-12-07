# badQuester

A **Neo-Brutalist desktop productivity center** built with **Python** and **Tkinter** that turns everyday tasks and recurring habits into structured quests with fixed XP rewards, linear leveling, and calendar-based streaks.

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

---

## Prerequisites

- **Python 3.10+** with **Tkinter** (included with standard Windows and macOS Python installers).
- **Zero third-party dependencies** — uses Python's standard library only (`tkinter`, `json`, `datetime`, `uuid`, `pathlib`, `unittest`).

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

---

## Project Architecture & Structure

`badQuester` uses a strict 3-layer architecture:
- **UI Layer (`src/ui/`)** — Tkinter screens and Neo-Brutalist components; communicates only with Services (never accesses `data.json` directly).
- **Business Logic Layer (`src/services/`)** — Pure Python services with zero Tkinter dependency.
- **Storage Layer (`src/storage/`)** — Sole owner of `data.json` reading, validation, and atomic writing.

```text
badQuester/
├── main.py                              # Application entry point & startup error guard
├── data.json                            # Local JSON persistence (auto-created on first run)
├── requirements.txt                     # Standard-library-only dependency note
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
