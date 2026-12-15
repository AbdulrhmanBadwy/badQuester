# badQuester v3.1

A **Neo-Brutalist desktop productivity center** built with **Python** and **PySide6 (Qt 6)** that turns everyday tasks and recurring habits into structured quests with split-XP subtasks, deadlines, milestone achievements, tactile sound effects, linear leveling, and calendar-based streaks.

**Version:** 3.1.0 · **Data schema:** 2 (auto-upgrades v1 saves, zero data loss) · **Status:** PySide6 with Timeline & Calendar scheduling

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

### New in v3.1.0 (Interactive Timeline & Calendar)
- **Four Connected Schedule Views:** Plan quests in **Month**, **Week**, and **Day** calendar views or inspect multi-day schedules in **Gantt**. The calendar weeks start on Saturday, and views include category filters, date navigation, and quick access to quest details.
- **Interactive Scheduling:** Create scheduled quests directly from the calendar, preview scheduled and completed quests, drag quests to new dates, and resize their durations from either end of a Gantt bar.
- **Daily Quest and UI Refinements:** Archive inactive daily quests and benefit from improved responsive layouts, theme consistency, and interaction polish across the PySide6 screens.
- **Save Compatibility:** Timeline scheduling uses the existing quest dates and history; the data schema remains at version 2.

### New in v3.0.0 (PySide6 Desktop UI, Single-Instance & Neo-Brutalist Installer)
- **Native PySide6 (Qt 6) Neo-Brutalist Interface:** All 7 Google Stitch screens migrated to `src/ui_qt/` with bundled OFL Stitch typography (`Space Grotesk`, `Plus Jakarta Sans`, `JetBrains Mono`), direct `QPainter` 2px `#0A0A0A` borders and 4px/2px hard offset shadows, responsive zero-overflow `NeoFlowLayout` cards down to `820×600`, instant live **Archival Cream (`#FAF7F0`) / High-Contrast Paper (`#FFFFFF`)** switching via dynamic QSS, and progressive card streaming.
- **Preserved Zero-Lag WinMM Audio & Zero Schema Changes:** UI-agnostic design tokens, formatters, layout breakpoints, action orchestration, and the persistent WinMM `HWAVEOUT` audio engine live in `src/ui_shared/`, while `src/models/`, `src/services/`, `src/storage/`, and `data.json` schema v2 remain 100% unchanged and backward compatible.
- **Windows Desktop Polish & Single-Instance Handoff:** Explicit Windows `AppUserModelID` (`AbdulrhmanBadwy.badQuester`) set before `QApplication()` and stamped on Start Menu + Desktop shortcuts for native taskbar icon grouping, `QLocalServer` single-instance focus restoration, and live `QFileSystemWatcher` reload ready for external/MCP updates (never wiping unsaved Quest Form edits).
- **Fast `--onedir` Packaging & Neo-Brutalist Setup Wizard:** Trimmed PyInstaller `--onedir` bundle (zero unused Qt modules) packaged with a themed Archival Cream Inno Setup installer featuring crisp 24-bpp Neo-Brutalist BMP banners across 100%–250% DPI and branded Install/Update flows. Legacy Tkinter remains temporarily accessible via `--ui tk` during the v3.0.0 transition.

---

## Why We Migrated to PySide6 (v3.0.0)

`badQuester` outgrew Tkinter's architectural limits as the app expanded to 7 rich Google Stitch screens, custom vector graphics, responsive multi-column grids, and upcoming features like an interactive Calendar/Timeline view and a local MCP server:

1. **Eliminating Win32 HWND & Reflow Bottlenecks:** In Tkinter, every frame and button allocates its own native Win32 HWND, requiring aggressive manual workarounds to avoid resize flicker and multi-pass `<Configure>` layout thrashing. Qt 6 (`PySide6-Essentials`) renders lightweight alien widgets inside a single native window handle with deterministic `QPainter` drawing and native high-DPI scaling.
2. **True Pixel-Exact Neo-Brutalist Visual Fidelity:** Bundling OFL Stitch fonts (`Space Grotesk`, `Plus Jakarta Sans`, `JetBrains Mono`) via `QFontDatabase` and painting crisp `0px`-radius `2px` `#0A0A0A` borders and `4px`/`2px` hard offset shadows directly inside `paintEvent()` removes OS font fallbacks and Tkinter canvas hacks while preserving 100% visual parity with `design-context/tokens.json`.
3. **First-Class Windows Desktop Integration & Packaging:** Switching to PySide6 + PyInstaller `--onedir` (`badQuester.spec`) removes `--onefile` temp-directory extraction lag on startup, fixes Windows taskbar grouping/icon identity via pre-`QApplication` `SetCurrentProcessExplicitAppUserModelID`, adds native `QLocalServer` single-instance focus handoff, and powers a zero-DLL Neo-Brutalist Inno Setup installer with high-DPI 24-bpp BMP banners.
4. **Zero-Risk Parallel Migration:** The backend (`src/models/`, `src/services/`, `src/storage/`) and `data.json` schema v2 were kept **100% untouched**, the zero-lag persistent WinMM audio engine was preserved in `src/ui_shared/sound.py` (no `QtMultimedia`), and `--ui tk` remains available as a safe fallback during v3.0.0.

---

## Performance Benchmarks (v3.0.0)

Measured head-to-head on Windows 11 (Python 3.14, `PySide6-Essentials 6.12.1`) against the exact same 200-quest fixture and packaged v3.0.0 build:

![Latency Benchmarks — Tkinter v2.2 vs PySide6 v3.0.0](docs/releases/v3.0.0/05_perf_latency_chart.png)

![Architecture, Widget/HWND & Packaging Efficiency](docs/releases/v3.0.0/06_perf_architecture_chart.png)

| Metric | Tkinter v2.2 | PySide6 v3.0.0 | Improvement / How It Is Achieved |
|---|---:|---:|---|
| **200-quest My Quests first synchronous paint** | `121.2 ms` | **`51.0 ms`** | **2.4× faster** (progressive streaming: `6` sync cards + async batches of `4`, `_render_generation` guard) |
| **Live Cream ↔ Paper theme switch** | `306.2 ms` | **`148.4 ms`** | **2.1× faster** (dynamic QSS repolish via `ThemeManager` with **0 screen rebuilds**) |
| **Clean repeat screen navigation** | `0.27 ms` | **`0.07 ms`** | **3.9× faster** (O(1) `(mtime_ns, size)` storage tokens + single-visible `QStackedWidget` routing) |
| **Widgets & Win32 HWNDs per `QuestCard`** | `35` widgets / `36` HWNDs | **`12` widgets / `0` child HWNDs** | **-66% widgets, 100% fewer child HWNDs** (direct `QPainter` + zero-widget `NeoFlowLayout`) |
| **Frozen warm launch + all 7 screens (`--smoke`)** | `--onefile` temp extract | **`468 ms`** (`--onedir`) | Eliminates `--onefile` extraction lag; lazy screen construction |
| **Tactile UI audio latency** | Persistent WinMM | **Persistent WinMM** | Preserved 44.1 kHz RAM-buffered `HWAVEOUT` stream (zero `QtMultimedia` bloat) |
| **Windows bundle & installer size** | — | **`85.22 MB` / `28.69 MB`** | `badQuester.spec` excludes unused Qt modules (`0` leaked `Qt6Qml`/`Quick`/`Pdf`/`Multimedia`/`WebEngine`/`opengl32sw.dll`) |
| **Automated test suite** | `57` tests | **`111` tests** (`~22.8 s`) | **+95% coverage** (pixel probes, design contract, multi-resolution overflow, single-instance, installer assets, E2E recovery) |

### Visual Showcase (v3.0.0)

![Archival Cream & High-Contrast Paper Themes](docs/releases/v3.0.0/01_dashboard_themes.png)

![Responsive My Quests LIST & Narrow View](docs/releases/v3.0.0/02_quests_responsive_list.png)

![Statistics & Achievements Screens](docs/releases/v3.0.0/03_statistics_and_achievements.png)

![Neo-Brutalist Inno Setup Installer Showcase](docs/releases/v3.0.0/04_themed_installer_showcase.png)

---

## Architectural Flexibility Gained

- **Framework-Agnostic UI Core (`src/ui_shared/`):** Design tokens (`tokens.json`-validated), palette, typography, formatters, layout breakpoints, cache tokens, `QuestActions` orchestration, chart builders, and the WinMM audio engine have zero `PySide6` or `tkinter` imports—enforced automatically by `test_strict_architecture_layer_isolation`.
- **Zero-Overflow Responsive Layouts Down to `820×600`:** Custom zero-widget `NeoFlowLayout`, height-for-width wrapping `_BadgeStrip`, and adaptive Grid/List cards + narrow filter layouts scale cleanly across any window width and Windows display scale (`100%–250%`) with zero right-edge clipping.
- **Instant Extensibility for Upcoming Screens (Calendar / Timeline):** Adding a new screen requires only registering a `BaseScreen` subclass in `SCREEN_REGISTRY` and `QtBadQuesterApp._register_screens()`, automatically inheriting lazy routing, O(1) caching, live QSS theming, `NeoModal`, `NeoToast`, and sound priority feedback.
- **MCP-Ready Live File Reload (`src/ui_qt/live_reload.py`):** `DataFileWatcher` monitors both `data.json` and its parent directory via `QFileSystemWatcher` (surviving atomic `os.replace` writes) with a 150 ms debounce and state-token comparison—automatically refreshing the desktop UI on external writes while protecting unsaved `QuestFormScreen` inputs with a non-destructive toast.
- **Clean Multi-Platform & Native Input Support:** Qt's native text engines provide full Unicode, Arabic/non-Latin clipboard shortcuts (`Ctrl+C/V/X/A/Z/Y`), and high-DPI rendering out of the box without platform-specific Tkinter keycode hacks.

---

## Roadmap (Upcoming Releases)

- [ ] **Local MCP Server Integration:** File-locked local MCP server for reading and managing quests from AI assistants with instant `QFileSystemWatcher` live reload in the desktop app.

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

- **Python 3.10+** (tested on Python 3.12 and Python 3.14 on Windows).
- **Runtime dependency:** `PySide6-Essentials>=6.8,<7` (installed via `requirements.txt`).

## Technology

| Area | Technology |
|---|---|
| Language | Python 3.10+ |
| Desktop UI | PySide6 (`PySide6-Essentials`, Qt 6) with bundled OFL Stitch fonts |
| Audio Engine | Persistent WinMM `HWAVEOUT` in-memory `.wav` player (`src/ui_shared/sound.py`) |
| Persistence | UTF-8 JSON (`data.json`, schema version 2, auto-upgrades v1) |
| Data models | Python dataclasses and type hints |
| Tests | `unittest` (headless Qt via `QT_QPA_PLATFORM=offscreen`) |
| Packaging | PyInstaller `--onedir` (`badQuester.spec`) + themed Inno Setup 6/7 wizard |

---

## Quick Start

### 1. Install Dependencies & Run the Application

```bash
python -m pip install -r requirements.txt
python main.py
```

On first launch, `badQuester` automatically creates `data.json` in the project root with a default player profile (`Player`) and opens the **Dashboard**. You can pass `--data-file <path>` to target a specific JSON file (or `--ui tk` as a temporary legacy fallback in v3.0.0).

### 2. Run the Automated Test Suite

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s tests -t . -v
```

## Install on Windows

Download the latest Windows setup installer (`badQuester-setup-3.1.0.exe`) directly from the [GitHub Releases](https://github.com/AbdulrhmanBadwy/badQuester/releases/latest) page.

The Neo-Brutalist Windows installer creates a Start Menu shortcut (and optional desktop shortcut) with the `AbdulrhmanBadwy.badQuester` AppUserModelID for native Windows taskbar grouping. It installs per-user without requiring administrator privileges. Your save data lives at `%APPDATA%\badQuester\data.json`; upgrading in place over `v1.x` or `v2.x` automatically closes any running instance, migrates cleanly from `--onefile` to `--onedir`, and preserves all quests, XP, streaks, and achievements.

To build the installer from the repository:

1. Install [Inno Setup 6 or 7](https://jrsoftware.org/isinfo.php).
2. Install runtime and build dependencies: `python -m pip install -r requirements.txt -r requirements-build.txt`.
3. Run `.\build_windows.ps1` from PowerShell in the repository directory.
4. Run `dist\installer\badQuester-setup-3.1.0.exe` and follow the setup prompts.

The script generates the 14 high-DPI BMP banners, builds `dist\badQuester\badQuester.exe`, runs an automated frozen `--ui qt --smoke` check, verifies zero unused Qt DLLs leaked into the bundle, and compiles the setup installer. Local build outputs are git-ignored.

## Contributing

Contributions to bug fixes, usability, documentation, and future features are welcome. Before opening a pull request:

1. Fork the repository and create a focused branch for your change.
2. Keep business rules in `src/services/`, JSON access in `src/storage/`, UI-agnostic tokens/helpers in `src/ui_shared/`, and PySide6 presentation in `src/ui_qt/`. UI code must call services rather than access `data.json` directly.
3. Add or update focused `unittest` coverage for behavior changes.
4. Run the full test suite with `QT_QPA_PLATFORM=offscreen` and `python -m unittest discover -s tests -t . -v`.
5. Open a pull request describing the change and its test results. Do not include personal save data or unrelated generated files.

---

## Project Architecture & Structure

`badQuester` enforces strict layered isolation (verified automatically by `test_strict_architecture_layer_isolation`):
- **PySide6 UI Layer (`src/ui_qt/`)** — Qt 6 screens, `QPainter` Neo-Brutalist components, dynamic QSS theming, single-instance guard, and `QFileSystemWatcher` live reload; communicates only with Services and `ui_shared` (never imports `src.storage`, `json`, `tkinter`, or `QtMultimedia`).
- **UI-Shared Core (`src/ui_shared/`)** — Framework-agnostic Stitch tokens, palette, typography, formatting, layout breakpoints, screen cache tokens, action orchestration, chart specs, and WinMM audio player (zero `PySide6` or `tkinter` imports).
- **Business Logic Layer (`src/services/` & `src/models/`)** — Pure Python domain models and services with zero UI framework dependencies.
- **Storage Layer (`src/storage/`)** — Sole owner of `data.json` reading, v1->v2 migration, validation, and atomic writing.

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
├── main.py                              # Entry point (default Qt, --ui tk fallback, --data-file, --smoke)
├── badQuester.spec                      # PyInstaller --onedir build spec (trimmed PySide6-Essentials)
├── data.json                            # Local JSON persistence (schema v2, auto-created on first run)
├── requirements.txt                     # PySide6-Essentials>=6.8,<7
├── requirements-build.txt               # PyInstaller>=6.0,<7
├── build_windows.ps1                    # Assets -> PyInstaller -> frozen smoke -> Inno Setup build
├── scripts/
│   ├── generate_installer_assets.py     # Renders 14 high-DPI 24-bpp Neo-Brutalist BMP banners
│   └── capture_qt_screens.py            # Headless screenshot capture utility
├── installer/
│   ├── badQuester.iss                   # Inno Setup manifest (AppMutex, AUMID icons, onedir upgrade)
│   └── neo_theme.iss                    # Archival Cream [Code] theme & branded Update copy
├── .github/
│   └── workflows/
│       └── release.yml                  # Automated headless tests, Windows build & GitHub Release
├── assets/
│   ├── fonts/                           # Bundled OFL Stitch fonts (Space Grotesk, Plus Jakarta Sans, JetBrains Mono)
│   ├── icons/                           # App icon PNG & ICO
│   └── sounds/                          # 8 drop-in customizable .wav sound effects
├── src/
│   ├── models/                          # Pure Python domain dataclasses (Player, Quest, DailyQuest, Achievement)
│   ├── services/                        # Pure Python business logic (Quest, Achievement, XP, Streak, Statistics)
│   ├── storage/                         # JsonManager (v1->v2 migration, validation & atomic save)
│   ├── ui_shared/                       # Framework-agnostic tokens, palette, formatting, layout, actions & WinMM audio
│   ├── ui_qt/                           # Default PySide6 (Qt 6) UI: bootstrap, single_instance, live_reload, theme, painting, components, 7 screens
│   └── ui/                              # Legacy Tkinter fallback (--ui tk, scheduled for removal in v3.1.0)
├── tests/
│   ├── test_*.py                        # Backend, storage, ui_shared, switch & legacy Tk test suites
│   └── qt/                              # Headless PySide6 test suite (foundation, primitives, design contract, 7 screens, interactions, single-instance, installer assets, E2E recovery)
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
