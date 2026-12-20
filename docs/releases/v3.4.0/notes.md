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
