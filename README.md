<div align="center">

<img src="assets/icons/badquester.png" width="84" alt="badQuester icon">

# badQuester · المتخاذل

**Turn projects into quests, build daily habits, and see what changed this week.**

[Download for Windows](https://github.com/AbdulrhmanBadwy/badQuester/releases/latest) · [v3.4.0 release notes](docs/releases/v3.4.0/notes.md) · [Version history](#how-badquester-evolved) · [Run from source](#run-from-source)

</div>

![badQuester Dashboard in Obsidian Dark showing Level 15 progress, a 14-day active streak, daily habits, and active quests](docs/screenshots/dashboard_dark.png)

## Your first week

1. **Choose one project.** Create a normal quest such as *Ship API v2 rate limiter*. Add a deadline and split it into subtasks. The subtasks share the quest's XP, and checking the last one finishes the quest automatically.
2. **Add one habit.** Create a daily quest such as *Read 20 pages*. Check it off once per local day. Completing a quest or subtask keeps your daily streak alive.
3. **Plan around real dates.** Open **Screen 08 · Timeline & Calendar**. Drag a bar horizontally to move the whole quest, or drag either edge to resize its duration. Press **Esc** to cancel an active drag.
4. **Review the week.** In **Statistics**, compare active days, finished quests, and XP earned against the previous seven days, inspect any day on the 28-day map, or jump straight into the suggested next quest.

**Scoring** · Easy earns 10 XP, Medium earns 25 XP, and Hard earns 50 XP. Every 100 XP advances your level. Eight five-rank medal tracks award +25 to +400 bonus XP per milestone.

## What's new in v3.4

- **Bilingual English & Arabic Experience (Live LTR/RTL + Mixed BiDi):** Switch live between **badQuester** in English (LTR) and **المتخاذل** in Arabic (RTL, supporting the Palestine display typeface with automatic system Arabic fallback) without restarting. Mixed BiDi shaping keeps Arabic prose, English technical terms (`API v2`, `GitHub`, `Python`), dates, and Arabic-Indic numerals readable side by side.
- **Light & Obsidian Dark Themes:** Toggle instantaneously between the Neo-Brutalist **Light** theme and **Obsidian Dark** in either language, plus a bilingual English/Arabic Windows installer.
- **Screen 08 · Timeline & Calendar:** Plan schedules across **Month**, **Week**, **Day**, and a **15-Day Gantt** chart with interactive drag-to-move and edge-drag resize previews.
- **Achievement Evolution (8 Tracks / 40 Medals):** Climb from **Bronze** to **Silver**, **Gold**, **Diamond**, and **Legendary** across eight five-rank tracks (*Iron Streak*, *Quest Hunter*, *Deep Worker*, *Deadline Master*, *Tactical Breakdown*, *XP Collector*, *System Architect*, and *Daily Discipline*), with Dashboard *Next Achievement* tracking and browsable multi-medal unlock alerts.
- **Upgraded Statistics & Self-Improvement Review:** Inspect a 28-day activity map, week-over-week progress deltas, category strengths, overdue/stale bottlenecks, weekday rhythm, and a direct action to open your highest-priority next quest.
- **Automatic Monthly Quest Archiving:** Automatically moves eligible completed and unfinished quests from previous months into **My Quests → Archived** at month rollover while leaving daily habits untouched (toggleable in **Settings**).
- **Interprocess File Locking & 3-Way Merge Data Safety:** Cross-process lock files serialize concurrent writes, atomic temp-file replacement protects `data.json`, and 3-way quest/subtask merging preserves independent edits and subtask XP splits.
- **PySide6-Only Architecture:** The desktop application now runs exclusively on PySide6 (Qt 6). The legacy Tkinter UI and all Tcl/Tk runtime files have been completely removed.

## Performance and stability

| Native Windows measurement | Median time |
| --- | ---: |
| Startup (first load through initial window render) | 679.7 ms |
| Live theme repaint (Light ↔ Obsidian Dark) | 20.7 ms |
| Live language switch (English LTR ↔ Arabic RTL) | 88.4 ms |
| GUI audio dispatch (non-blocking WinMM worker) | 0.22 ms |

Measured on native Windows (PySide6 / Qt 6) across the 334-test performance baseline, with the full release test suite passing 100% of unit and Qt integration tests (zero failures, errors, or skips). Sound effects run on a prewarmed background WinMM worker thread so audio hardware never blocks the GUI thread.

Interprocess file locking and 3-way merge resolution compare quest and subtask edits against their common base snapshot so non-conflicting concurrent updates save cleanly without data loss.

## Upgrade safety

Run the bilingual (English / Arabic) Windows installer directly over your existing installation. Your existing `%APPDATA%\badQuester\data.json`, quests, subtasks, XP, streaks, and unlocked medals are preserved automatically. For an extra snapshot at any time, use **Settings → Export Workspace Data** before upgrading.

> Note: The Arabic showcase screenshot below uses a locally installed *Palestine* font; public release builds automatically fall back to system Arabic fonts where *Palestine* is not installed.

## A tour of v3.4.0

### Screen 08 · Timeline & Calendar (15-Day Gantt)

![Timeline & Calendar screen in Obsidian Dark showing a 15-day Gantt schedule across December 2026 and January 2027](docs/screenshots/timeline_dark.png)

### Achievements Evolution · 8 Tracks / 40 Medals

![Achievements screen in Obsidian Dark showing 11 of 40 unlocked medals across Bronze, Silver, and Gold tiers and five-rank tracks](docs/screenshots/achievements_dark.png)

### Statistics & Self-Improvement Progress Review

![Statistics & Progress screen in Obsidian Dark showing top strength, overdue bottleneck, 28-day activity map, and 7-day comparisons](docs/screenshots/statistics_dark.png)

### المتخاذل · Arabic RTL View (Obsidian Dark + Palestine Font)

![Arabic RTL Dashboard of المتخاذل in Obsidian Dark with Palestine typography and mixed BiDi quest cards](docs/screenshots/ar/dashboard_dark.png)

## How badQuester evolved

The screenshots above reflect today's PySide6 desktop app. Earlier visual milestones are preserved in the [v3.0 gallery](docs/releases/v3.0.0/).

### 01 · From tasks to daily progress

[1.0](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v1.0.0) introduced one-time quests, daily check-ins, XP, streaks, and local JSON saves. [1.1](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v1.1.0) added weekly activity, XP history, responsive layouts, and seamless Windows upgrades.

### 02 · From checklists to milestones

[2.0](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v2.0.0) added split-XP subtasks, deadlines, archiving, and 12 achievements. [2.1](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v2.1.0) brought tactical sound effects and a unified quest list. [2.2](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v2.2.0) sped up navigation and added multiline subtasks and clipboard shortcuts.

### 03 · A native PySide6 bilingual desktop interface

[3.0](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.0.0) rebuilt the desktop interface on PySide6 with single-instance launch and a Neo-Brutalist Windows installer. [3.1](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.1.0) connected Month, Week, Day, and Gantt scheduling views. [3.2](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.2.1) introduced self-improvement daily reviews and monthly auto-archiving. [3.3](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.3.0) expanded achievements into eight five-rank medal tracks (40 medals) and hardened concurrent saves and background WinMM audio. [3.4](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.4.0) adds **Obsidian Dark**, live **English (badQuester, LTR) & Arabic (المتخاذل, RTL + BiDi)** switching, a bilingual setup wizard, and completes the transition to a pure PySide6 runtime with Tkinter removed.

## Install and back up

Download **`badQuester-setup-3.4.0.exe`** from the [latest release](https://github.com/AbdulrhmanBadwy/badQuester/releases/latest) and run it. The Windows installer bundles Python and PySide6 with zero external prerequisites. Installed copies store workspace data locally in `%APPDATA%\badQuester\data.json`.

Use **Settings → Export Workspace Data** to save a backup snapshot before upgrading. If a save file ever becomes damaged, close the app, preserve a copy of the damaged file, and restore a validated backup in its place.

## Run from source

Use Python 3.10+ in PowerShell. Always pass an isolated `--data-file` during development to protect personal save data:

```powershell
git clone https://github.com/AbdulrhmanBadwy/badQuester.git
Set-Location badQuester
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --data-file "$env:TEMP\badquester-dev.json"
```

<details>
<summary>Testing, packaging, and project structure</summary>

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

To build the Windows executable bundle and bilingual Inno Setup installer, install Inno Setup 6.3+ or 7 (with `Arabic.isl`), install `requirements-build.txt`, and run `.\build_windows.ps1`. The build script verifies zero Tcl/Tk or excluded Qt runtimes, smoke-tests the frozen executable, and outputs the installer to `dist/installer/`.

| Directory | Responsibility |
| --- | --- |
| [src/models](src/models) and [src/services](src/services) | Domain dataclasses, XP, streaks, 40-medal achievements, scheduling, and analytics |
| [src/storage](src/storage) | JSON schema validation, migrations, interprocess locking, 3-way merges, and atomic writes |
| [src/ui_qt](src/ui_qt) | PySide6 screens, custom painted Neo-Brutalist components, themes, and LTR/RTL localization |
| [src/ui_shared](src/ui_shared) | Shared palettes, design tokens, bilingual `i18n` catalogs, formatters, and WinMM audio worker |

For contributions, add focused `unittest` regression coverage and run the full test suite before opening a pull request. See the [architecture notes](docs/04_architecture.md).

</details>
