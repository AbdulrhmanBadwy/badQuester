# Repository Guidelines

## Project Structure & Module Organization

`main.py` launches badQuester with PySide6 by default. Keep screens and reusable widgets in `src/ui_qt/`. The legacy Tkinter interface lives in `src/ui/` and runs with `--ui tk`. Both interfaces share design tokens, formatters, and audio helpers in `src/ui_shared/`.

Define domain dataclasses in `src/models/` and business rules in `src/services/`. UI code calls services. Keep JSON access, schema migrations, validation, and atomic writes in `src/storage/`. Store fonts, icons, and sounds in `assets/`.

## Build, Test, and Development Commands

Use Python 3.10+ and run these commands from the repository root in PowerShell. Release CI uses Python 3.12.

- `python -m pip install -r requirements.txt` installs the Qt runtime.
- `python main.py --data-file "$env:TEMP\badquester-dev.json"` launches the app with a separate save file to protect the tracked `data.json`.
- `python -m pip install -r requirements-build.txt` adds PyInstaller to the runtime environment.
- `.\build_windows.ps1` builds and smoke-tests the Windows executable, then creates the installer in `dist/installer/`. Install Inno Setup 6 or 7 first.

## Coding Style & Naming Conventions

Use four-space indentation and type hints for function parameters and return values. Use `snake_case` for modules, functions, and variables, `PascalCase` for classes, and `UPPER_SNAKE_CASE` for constants. Reuse colors and spacing from `src/ui_shared/tokens.py`. Follow nearby code for formatting. The repository has no configured formatter or linter.

## Testing Guidelines

Add focused `unittest` cases for each behavior change. Place service and storage tests in `tests/` and Qt tests in `tests/qt/`. Name files `test_*.py` and methods `test_<behavior>`. Use `tests/qt/harness.py` for Qt application setup.

Run the full suite before opening a pull request.

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s tests -t . -v
```

## Commit & Pull Request Guidelines

Use short, imperative commit subjects such as `Fix quest list overflow at 820px`. Recent commits sometimes use a `Phase N:` prefix for staged work.

Fork the repository and create a focused branch. Describe the change and report test results in the pull request. Link relevant issues and include screenshots for visible UI changes when helpful. Exclude personal save data and unrelated generated files.
