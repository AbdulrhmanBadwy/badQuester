## Obsidian Dark, live English & Arabic (LTR/RTL + BiDi), and pure PySide6 runtime

Download **`badQuester-setup-3.4.0.exe`** from **Assets** below. Choose **English** or **العربية** in the installer or switch languages and themes live inside **Settings** at any time.

![badQuester Dashboard in Obsidian Dark](https://raw.githubusercontent.com/AbdulrhmanBadwy/badQuester/v3.4.0/docs/screenshots/dashboard_dark.png)

## What's New

- **Obsidian Dark & Light Themes:** Instantaneous live theme switching between Neo-Brutalist **Light** and **Obsidian Dark** across all eight screens, modals, charts, and notifications.
- **Bilingual English ("badQuester", LTR) & Arabic ("المتخاذل", RTL) Live Switching + BiDi:** Switch languages live without restarting. Full RTL layout mirroring, Arabic-Indic numeral formatting, mixed BiDi text shaping for Arabic + English identifiers (`API v2`, `GitHub`, `Python`), and optional local *Palestine* typeface support with automatic system Arabic fallback.
- **Screen 08 · Timeline & Calendar:** Plan deadlines and multi-day work across **Month**, **Week**, **Day**, and **15-Day Gantt** views with interactive drag-to-reschedule and edge-drag duration resizing (`Esc` cancels an active drag).
- **Achievement Evolution (40 Medals / 8 Tracks):** Five-rank progression (**Bronze**, **Silver**, **Gold**, **Diamond**, **Legendary**; +25 to +400 bonus XP) across eight tracks (*Iron Streak*, *Quest Hunter*, *Deep Worker*, *Deadline Master*, *Tactical Breakdown*, *XP Collector*, *System Architect*, and *Daily Discipline*), with Dashboard *Next Achievement* tracking and browsable multi-medal unlock alerts.
- **Self-Improvement Statistics & Progress Review:** 28-day activity map, 7-day vs. previous 7-day progress comparisons, category strength and overdue/stale bottleneck detection, and a one-click jump to your suggested next quest.
- **Automatic Monthly Quest Archiving:** Automatically moves eligible completed and unfinished quests from prior months to **My Quests → Archived** on month rollover while preserving recurring daily quests (configurable in **Settings**).
- **Bilingual Windows Installer:** Inno Setup wizard now supports both English and Arabic while preserving existing installation paths and shortcuts cleanly.

![Arabic RTL Dashboard of المتخاذل in Obsidian Dark](https://raw.githubusercontent.com/AbdulrhmanBadwy/badQuester/v3.4.0/docs/screenshots/ar/dashboard_dark.png)

## Performance & Stability Highlights

| Native Windows Benchmark | Median Latency |
| --- | ---: |
| Startup (storage load through initial window render) | **679.7 ms** |
| Live theme repaint (Light ↔ Obsidian Dark) | **20.7 ms** |
| Live language switch (English LTR ↔ Arabic RTL) | **88.4 ms** |
| GUI audio dispatch (background WinMM worker) | **0.22 ms** |

- **Verified Test Suite:** Built on the 334-test performance baseline and verified across the full release suite (341 passing unit and Qt tests with 0 failures, 0 errors, and 0 skips).
- **Non-Blocking WinMM Audio Worker:** Prewarmed background audio thread dispatches sound effects in **0.22 ms** on the GUI thread without blocking UI responsiveness and purges queued sounds immediately on mute.
- **Interprocess File Locking & 3-Way Merge Safety:** Cross-process file locks serialize writes, atomic file replacement prevents partial saves, and 3-way quest/subtask merging preserves independent concurrent edits and split-XP subtask progress.
- **Tkinter Fully Removed (Pure PySide6):** Legacy Tkinter screens and all Tcl/Tk runtime payloads have been completely removed from the codebase and frozen Windows bundle (`0` Tk/Tcl files in `dist/`).

## Upgrade Safety

Run **`badQuester-setup-3.4.0.exe`** directly over any previous installation. Your existing `%APPDATA%\badQuester\data.json` save file, active quests, history, XP, streaks, preferences, and unlocked medals are preserved automatically. As always, you can create an extra manual snapshot anytime via **Settings → Export Workspace Data**.

[All changes since v3.3.0](https://github.com/AbdulrhmanBadwy/badQuester/compare/v3.3.0...v3.4.0)
