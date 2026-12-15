# 04 — System Architecture (v3.0.0)

## 1. Architecture Overview

badQuester enforces a strict layered architecture audited automatically by `tests/test_phase9_e2e_and_recovery.py::test_strict_architecture_layer_isolation`:

1. **PySide6 UI Layer (`src/ui_qt/`):** Default Qt 6 (`PySide6-Essentials`) desktop interface implementing all 7 Google Stitch Neo-Brutalist screens, custom `QPainter` primitives, dynamic QSS Cream/Paper theming, `QLocalServer` single-instance guard, and `QFileSystemWatcher` live reload.
2. **UI-Shared Core (`src/ui_shared/`):** Framework-agnostic design tokens (`tokens.json` parity), `ThemePalette`, typography, formatters, responsive layout breakpoints, O(1) screen cache tokens, `QuestActions` orchestration, chart specs, and the persistent WinMM `HWAVEOUT` sound player (`sound.py`). Zero `PySide6` or `tkinter` imports.
3. **Business Logic Layer (`src/services/` & `src/models/`):** Pure Python domain models and services handling quest lifecycle, split-XP subtasks, deadlines, achievements, XP/levels, streaks, and statistics. Zero UI framework dependencies.
4. **Storage Layer (`src/storage/`):** Sole owner of `data.json` reading, schema `v1 -> v2` migration, validation, corruption protection, and atomic writing.

*(During the v3.0.0 transition, the legacy Tkinter UI remains in `src/ui/` behind `--ui tk` and is scheduled for removal in v3.1.0.)*

## 2. Project Structure

```text
badQuester/
├── main.py                              # Entry point (DEFAULT_UI="qt", --ui tk, --data-file, --smoke)
├── badQuester.spec                      # PyInstaller --onedir build spec (trimmed PySide6-Essentials)
├── build_windows.ps1                    # Asset gen -> PyInstaller -> frozen smoke -> Inno Setup
├── requirements.txt                     # PySide6-Essentials>=6.8,<7
├── requirements-build.txt               # PyInstaller>=6.0,<7
├── assets/
│   ├── fonts/                           # Bundled OFL Stitch fonts (Space Grotesk, Plus Jakarta Sans, JetBrains Mono)
│   ├── icons/                           # badquester.png / badquester.ico
│   └── sounds/                          # 8 low-latency PCM .wav files
├── scripts/
│   ├── generate_installer_assets.py     # 14 crisp 24-bpp Neo-Brutalist BMP banners (100%-250% DPI)
│   └── capture_qt_screens.py            # Headless screenshot verification tool
├── installer/
│   ├── badQuester.iss                   # Inno Setup manifest (AppMutex, AUMID icons, onedir upgrade)
│   └── neo_theme.iss                    # Archival Cream [Code] theme & branded Update flow
├── src/
│   ├── models/                          # player.py, quest.py, daily_quest.py, achievement.py
│   ├── services/                        # quest_service, achievement_service, xp_service, streak_service, statistics_service
│   ├── storage/                         # json_manager.py
│   ├── ui_shared/                       # app_identity, tokens, palette, typography, formatting, assets, sound, layout, screen_cache, actions, charts, screens
│   ├── ui_qt/
│   │   ├── bootstrap.py                 # Strict startup order: AUMID -> QApplication -> SingleInstance -> Storage -> Window
│   │   ├── single_instance.py           # QLocalServer/QLocalSocket focus handoff + Win32 AppMutex
│   │   ├── live_reload.py               # QFileSystemWatcher external-edit reload (MCP-ready)
│   │   ├── app.py                       # QtBadQuesterApp single-window shell
│   │   ├── router.py                    # Lazy QStackedWidget ScreenRouter with O(1) cache tokens
│   │   ├── platform/windows.py          # Win32 AUMID, AllowSetForegroundWindow & AppMutex
│   │   ├── theme/                       # Bundled font loader, dynamic Cream/Paper QSS & ThemeManager
│   │   ├── painting/                    # Direct QPainter Neo-Brutalist box/shadow & vector icon helpers
│   │   ├── components/                  # NeoCard, NeoButton, NeoBadge, NeoTabs, NeoFlowLayout, QuestCard, NeoBarChart, NeoModal, NeoToast, Sidebar, TopHeader, inputs, scroll
│   │   └── screens/                     # base, dashboard, quests, quest_form, quest_details, statistics, achievements, settings
│   └── ui/                              # Legacy Tkinter fallback (--ui tk)
└── tests/
    ├── test_*.py                        # Backend, storage, ui_shared, switch & legacy Tk tests
    └── qt/                              # Headless PySide6 test suite
```

## 3. Strict Application Startup Order (`src/ui_qt/bootstrap.py`)

1. `main.py` resolves CLI/env flags (`--ui`, `BADQUESTER_UI`, `--data-file`, `--smoke`) with lazy framework imports (Qt path never imports `tkinter`; Tk path never imports `PySide6`).
2. `set_app_user_model_id("AbdulrhmanBadwy.badQuester")` runs **before** constructing `QApplication()` so Windows groups taskbar icons cleanly.
3. High-DPI `PassThrough` policy is configured, `QApplication` is created, bundled OFL Stitch fonts are registered, and the app icon is set.
4. `SingleInstanceGuard` checks for an already-running per-user instance (`QLocalSocket`); if found, calls `AllowSetForegroundWindow`, sends `activate\n`, and exits cleanly (`0`). Otherwise it creates the Win32 `AppMutex` and starts listening on `QLocalServer`.
5. `JsonManager.load()` validates or initializes `data.json` safely — corrupted files are **never** overwritten and show a clear error dialog before exiting with code `1`.
6. `QtBadQuesterApp` builds the persistent shell, attaches `DataFileWatcher` (external file-change live reload that preserves unsaved `quest_form` edits), connects `guard.activated -> window.bring_to_front`, and opens the Dashboard.

## 4. Data Flow & Live Reload

1. User interacts with a PySide6 screen in `src/ui_qt/screens/`.
2. Screen invokes a service in `src/services/` (or shared `QuestActions` in `src/ui_shared/actions.py`).
3. Service validates business rules and persists via `JsonManager` (atomic write via `.tmp` + `os.replace`).
4. `QtBadQuesterApp` updates shell status, toasts, sound priority feedback, and dirty screen caches using O(1) `(mtime_ns, size)` state tokens.
5. External edits to `data.json` (e.g., from a future local MCP server) are detected by `DataFileWatcher` (`QFileSystemWatcher` watching both `data.json` and its parent directory, debounced 150 ms) and refresh the UI safely without clobbering unsaved form inputs.

## 5. Architecture Isolation Rules

| Layer | Forbidden Imports |
|---|---|
| `src/models`, `src/services`, `src/storage` | `tkinter`, `PySide6`, `shiboken6`, `src.ui`, `src.ui_qt`, `src.ui_shared` |
| `src/ui_shared` | `tkinter`, `PySide6`, `shiboken6`, `src.ui`, `src.ui_qt`, `src.storage`, `json` |
| `src/ui_qt` | `tkinter`, `src.ui`, `src.storage`, `json`, `PySide6.QtMultimedia`, `PySide6.QtMultimediaWidgets` |
| `src/ui` (legacy fallback) | `PySide6`, `shiboken6`, `src.ui_qt`, `src.storage`, `json` |

## 6. Performance & Design Standards

- **Zero drop-shadow effects:** All 4px card shadows and 2px control shadows are painted directly in `paintEvent()` with `QPainter` (`0px` border radius, `2px` `#0A0A0A` borders).
- **Low widget/HWND overhead:** No widget calls `.winId()`, inactive screens stay hidden in `QStackedWidget`, clean screens are reused without rebuilding, `QuestCard <= 14` child widgets, achievement cards `<= 10` child widgets, and My Quests streams large rosters progressively (`INITIAL_SYNC_CARDS = 6`, batch size `4`).
- **Low-latency WinMM audio:** Reuses `_WinMMPersistentPlayer` from `src/ui_shared/sound.py` rather than `QtMultimedia`.
