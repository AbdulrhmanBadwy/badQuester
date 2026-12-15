<div align="center">

<img src="assets/icons/badquester.png" width="84" alt="badQuester icon">

# badQuester

**Turn projects into quests, build daily habits, and see what changed this week.**

[Download for Windows](https://github.com/AbdulrhmanBadwy/badQuester/releases/latest) · [What's new in v3.2](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.2.0) · [Version history](#how-badquester-evolved) · [Run from source](#run-from-source)

</div>

![Daily review with a suggested quest, 28 days of activity and a week-to-week comparison](docs/releases/v3.2.0/statistics.png)

## Your first week

1. **Choose one project.** Create a normal quest such as *Edit the field guide*. Add a deadline and split it into *Check captions* and *Proofread the text*. The subtasks share the quest's XP. Checking the last one finishes the quest.
2. **Add one habit.** Create a daily quest such as *Read 20 pages*. Check it off once per local day. A completed quest or subtask keeps your streak going.
3. **Plan around real dates.** Open **Timeline & Calendar**. Drag a bar to move the whole quest, or drag an end to change its duration. Press **Esc** to cancel the drag.
4. **Review the week.** In **Statistics**, compare active days, finishes and XP with the previous seven days. Pick a date for the details, or open the suggested quest directly.

| Plan the month | Adjust a deadline |
| --- | --- |
| ![Saturday-start calendar with multi-day quests](docs/releases/v3.2.0/timeline.png) | ![Gantt resize preview with proposed dates and duration](docs/releases/v3.2.0/gantt.png) |

**Scoring** · Easy earns 10 XP, Medium earns 25 XP and Hard earns 50 XP. Every 100 XP adds a level. Unlocking achievements earns bonus XP.

## What's new in v3.2

| Change | Where to find it |
| --- | --- |
| A 28-day activity calendar, weekly comparisons, habit consistency and overdue work | **Statistics** |
| Monthly cleanup with a count of finished and unfinished quests | **Settings → Quest Management** |
| Matching drag controls, date previews and clearer confirmation messages | **Timeline & Calendar** |
| Inline title and date errors, preserved edits after a failed save, and distinct sounds for quest actions | **Create / Edit Quest** |

> **Upgrading from an earlier version?** Monthly archiving starts enabled. At the first interactive launch of a new month or a day change, eligible older normal quests move to **My Quests → Archived**. You can restore them there. Daily quests and work scheduled for this month or later stay active. Turn off **Auto-Archive Monthly Quests** in Settings to manage the archive yourself.

[See the illustrated release notes](docs/releases/v3.2.0/notes.md)

## How badQuester evolved

The screenshots below show the features in today's app. The [v3.0 gallery](docs/releases/v3.0.0/) preserves the original Qt redesign and performance charts.

### 01 · From tasks to daily progress

[1.0](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v1.0.0) introduced one-time quests, daily check-ins, XP, streaks and local saves. [1.1](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v1.1.0) added weekly activity, XP history, responsive layouts and Windows upgrades.

![Dashboard showing the player's level, daily streak, active quests and daily check-ins](docs/releases/v3.2.0/dashboard.png)

### 02 · From checklists to milestones

[2.0](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v2.0.0) added split-XP subtasks, deadlines, archiving and 12 achievements. [2.1](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v2.1.0) brought sound effects and a unified quest list. [2.2](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v2.2.0) sped up navigation and added multiline subtasks and clipboard shortcuts.

![Seven unlocked achievement badges with XP rewards](docs/releases/v3.2.0/achievements.png)

### 03 · A new desktop interface

[3.0](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.0.0) moved the desktop interface from Tkinter to PySide6, added single-instance launch and refreshed the Windows installer. [3.1](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.1.0) connected Month, Week, Day and Gantt views. [3.2](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.2.0) brings the schedule and daily review together so you can decide what to do next.

| The original Qt themes · 3.0 | Calendar planning · 3.1 | Daily review · 3.2 |
| --- | --- | --- |
| ![Cream and paper themes](docs/releases/v3.0.0/01_dashboard_themes.png) | ![Calendar](docs/releases/v3.2.0/timeline.png) | ![Daily review](docs/releases/v3.2.0/statistics.png) |

## Install and back up

Download the **setup executable** from the [latest release](https://github.com/AbdulrhmanBadwy/badQuester/releases/latest) and run it. The Windows installer includes Python and Qt. Installed copies keep progress in `%APPDATA%\badQuester\data.json`.

Use **Settings → Export Workspace Data** for a backup before upgrading. Version 3.2 keeps schema 2. If a save becomes unreadable, close the app, keep a copy of the damaged file and restore a validated backup in its place.

## Run from source

Use Python 3.10+ in PowerShell. The example uses a separate development save.

```powershell
git clone https://github.com/AbdulrhmanBadwy/badQuester.git
Set-Location badQuester
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --data-file "$env:TEMP\badquester-dev.json"
```

<details>
<summary>Testing, packaging and project structure</summary>

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
```

For a Windows installer, install Inno Setup 6 or 7, activate the virtual environment, install `requirements-build.txt` with pip and run `.\build_windows.ps1`. The script smoke-tests the executable and writes the installer to `dist/installer/`.

| Directory | Responsibility |
| --- | --- |
| [src/models](src/models) and [src/services](src/services) | Quest data, XP, achievements, scheduling and progress |
| [src/storage](src/storage) | JSON validation, migration and atomic writes |
| [src/ui_qt](src/ui_qt) | Default PySide6 screens and widgets |
| [src/ui_shared](src/ui_shared) | Design tokens, formatting, actions and audio |
| [src/ui](src/ui) | Legacy Tkinter interface available with `--ui tk` |

For contributions, add a focused regression test and run the full suite before opening a pull request. See the [architecture notes](docs/04_architecture.md).

</details>
