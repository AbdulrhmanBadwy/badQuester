<div align="center">

<img src="assets/icons/badquester.png" width="84" alt="badQuester icon">

# badQuester

**Turn projects into quests, build daily habits, and see what changed this week.**

[Download for Windows](https://github.com/AbdulrhmanBadwy/badQuester/releases/latest) · [v3.4.0 release notes](docs/releases/v3.4.0/notes.md) · [Run from source](#run-from-source)

</div>

![English dashboard in Obsidian Dark with a daily check-in and an overdue quest](docs/screenshots/dashboard_dark.png)

## Your first week

1. **Choose one project.** Create a normal quest such as *Edit the field guide*. Add a deadline and split it into *Check captions* and *Proofread the text*. The subtasks share the quest's XP. Checking the last one finishes the quest.
2. **Add one habit.** Create a daily quest such as *Read 20 pages*. Check it off once per local day. A completed quest or subtask keeps your streak going.
3. **Plan around real dates.** Open **Timeline & Calendar**. Drag a bar to move the whole quest, or drag an end to change its duration. Press **Esc** to cancel the drag.
4. **Review the week.** In **Statistics**, compare active days, finishes and XP with the previous seven days. Pick a date for the details, or open the suggested quest directly.

**Scoring** · Easy earns 10 XP, Medium earns 25 XP and Hard earns 50 XP. Every 100 XP adds a level. Eight five-rank medal tracks award +25 to +400 bonus XP per milestone.

## What's new

- Switch live between **badQuester** in English (LTR) and **المتخاذل** in Arabic (RTL). Mixed BiDi text keeps Arabic, English identifiers and numbers readable together. Choose Light or Obsidian Dark in either language.
- Plan work on **Screen 08 · Timeline & Calendar**. Switch between Month, Week, Day and a 15-day Gantt chart. Drag a bar to move a quest or resize it to change its dates.
- Follow **40 medals across eight achievement tracks**. Each track has five ranks and shows the next milestone.
- Use **Statistics & Progress** for a self-improvement review. Compare the last seven days with the previous week, spot overdue work and open the suggested next quest.
- Automatic monthly archiving moves eligible older quests to **My Quests → Archived**. You can turn it off in Settings.

## Performance and stability

| Native Windows measurement | Time |
| --- | ---: |
| Startup | 679.7 ms |
| Live theme repaint | 20.7 ms |
| Live language switch | 88.4 ms |
| GUI audio dispatch | 0.22 ms |

The benchmark baseline had 334 passing tests. The v3.4.0 release suite passed all 340 tests with zero skips. WinMM audio runs on a worker so playback does not block the interface. The desktop app now uses PySide6 exclusively. Tkinter and its Tcl/Tk runtime have been removed.

Interprocess file locking serializes writes. A three-way merge compares quest and subtask edits with their common starting point so independent changes can be saved together.

## Upgrade safety

Run the English or Arabic Windows installer over your existing installation. Your existing `data.json`, quests, XP, streaks and medals are preserved automatically. For an extra backup, use **Settings → Export Workspace Data** before upgrading. The Arabic screenshot uses a locally installed Palestine font. The public package uses a fallback where Palestine is unavailable.

## A tour of v3.4.0

### Timeline & Calendar

![A 15-day Gantt window spanning December and January](docs/screenshots/timeline_dark.png)

### Achievement evolution

![Medal totals, the next Iron Streak milestone and five-rank tracks](docs/screenshots/achievements_dark.png)

### Statistics & progress review

![Daily review with a 28-day activity map and weekly comparisons](docs/screenshots/statistics_dark.png)

### المتخاذل

![لوحة التحكم بالوضع الداكن وخط فلسطين واتجاه من اليمين إلى اليسار](docs/screenshots/ar/dashboard_dark.png)

## How badQuester evolved

The screenshots below show the features in today's app. The [v3.0 gallery](docs/releases/v3.0.0/) preserves the original Qt redesign and performance charts.

### 01 · From tasks to daily progress

[1.0](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v1.0.0) introduced one-time quests, daily check-ins, XP, streaks and local saves. [1.1](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v1.1.0) added weekly activity, XP history, responsive layouts and Windows upgrades.


### 02 · From checklists to milestones

[2.0](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v2.0.0) added split-XP subtasks, deadlines, archiving and 12 achievements. [2.1](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v2.1.0) brought sound effects and a unified quest list. [2.2](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v2.2.0) sped up navigation and added multiline subtasks and clipboard shortcuts.


### 03 · A new desktop interface

[3.0](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.0.0) moved the desktop interface from Tkinter to PySide6, added single-instance launch and refreshed the Windows installer. [3.1](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.1.0) connected Month, Week, Day and Gantt views. [3.2](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.2.1) brought the schedule and daily review together. [3.3](https://github.com/AbdulrhmanBadwy/badQuester/releases/tag/v3.3.0) expands achievements into eight five-rank medal tracks, adds browsable award alerts and hardens concurrent saves and Windows audio.

## Install and back up

Download the **setup executable** from the [latest release](https://github.com/AbdulrhmanBadwy/badQuester/releases/latest) and run it. The Windows installer includes Python and Qt. Installed copies keep progress in `%APPDATA%\badQuester\data.json`.

Use **Settings → Export Workspace Data** for a backup before upgrading. If a save becomes unreadable, close the app, keep a copy of the damaged file and restore a validated backup in its place.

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
| [src/ui_qt](src/ui_qt) | PySide6 screens and widgets |
| [src/ui_shared](src/ui_shared) | Design tokens, formatting, actions and audio |

For contributions, add a focused regression test and run the full suite before opening a pull request. See the [architecture notes](docs/04_architecture.md).

</details>
