# Obsidian Dark verification on Windows

Native PySide6 / Qt 6.12.1, Windows platform plugin. All saves were synthetic. Baseline timings precede the performance fixes. These are individual local runs.

## Appearance

Ran scripts.audit_matrix with QT_QPA_PLATFORM=windows, BQ_SCHEME set to Light and Dark, and QT_SCALE_FACTOR at 1, 1.25 and 1.5. The host was in dark mode. Qt requested each Windows color scheme within the process. No desktop preference was changed.

Eight screens × two languages × two themes × seven sizes × two system schemes × three scales gave 1,344 page checks. Sizes were 820×600, 1024×720, 1280×800, 1366×768, 1440×900, 1600×900 and 1920×1080. Compact English quest dates initially exceeded available width by 10 px in both themes. After stacking them, the matrix reported zero page overflow.

The 63,760 label samples compare the Qt text color to the most common sampled background. Minimum ratio was 4.50555 to 1. Inputs and selections use palette pairs. Mixed-script tests check Palestine glyph runs, missing glyphs, spacing, direction and editor round trips. The matrix checks viewport color after switches and overlay geometry. These checks do not exhaustively measure every painted glyph, transient tooltip or popup.

The offscreen suite passed all 330 tests in 74.160 seconds, including both architecture checks and rollback after a rejected write. No failures, errors or skips.

## Performance protocol

Run python -B -m scripts.audit_native on Windows. Startup covers first storage load through initial window events, excluding imports and QApplication creation. With 50 active quests, each preference has a warmup round trip followed by 100 measured round trips. Timings include synchronous persistence and event draining. The final theme-repaint row ends at return from QWidget.repaint before saving, excluding compositor latency. File watching was off. The larger fixtures use --stress --cycles 2, four measured changes each. Their tail values are sample maxima.

The charts use 500 entries, a 1050×680 host, five warmups and 100 samples per operation. Left and right mean logical start and end resize. Frames include event processing and preview updates, excluding drop persistence.

Rows with four numbers after a sample count show median, p95, p99 and maximum milliseconds. Parenthesized checkpoints list window QObject descendants, global widget count, working set MiB and private MiB.

## before

~~~text
6.12.1 windows ms median p95 p99 max
fixture 50 0
startup ms loads 849.12 2
theme 0 (1839, 1319, 150.74, 92.16)
theme 10 (1839, 1319, 152.83, 94.23)
theme 25 (1839, 1319, 153.11, 94.55)
theme 50 (1839, 1319, 153.29, 94.55)
theme 75 (1839, 1319, 153.25, 94.38)
theme 100 (1839, 1319, 153.45, 94.5)
theme 200 36.67 39.85 44.2 48.44
language 0 (1839, 1319, 158.48, 99.61)
language 10 (1839, 1319, 159.39, 101.25)
language 25 (1839, 1319, 160.5, 102.46)
language 50 (1839, 1319, 157.75, 99.66)
language 75 (1839, 1319, 156.09, 99.54)
language 100 (1839, 1319, 138.47, 99.81)
language 200 762.46 1001.91 1177.98 1263.4
en CalendarGrid paint 100 5.62 9.58 12.39 13.89
en CalendarGrid move 100 1.22 2.18 2.51 2.57
en CalendarGrid left 100 1.4 2.33 3.09 3.35
en CalendarGrid right 100 1.4 2.33 3.44 3.55
en GanttChart paint 100 4.9 7.6 8.88 9.63
en GanttChart move 100 1.55 2.68 3.48 3.75
en GanttChart left 100 1.53 2.51 3.44 3.76
en GanttChart right 100 1.55 2.95 3.64 4.27
ar CalendarGrid paint 100 5.76 10.03 14.56 17.98
ar CalendarGrid move 100 1.47 2.4 2.95 2.98
ar CalendarGrid left 100 1.56 2.95 3.93 4.5
ar CalendarGrid right 100 1.53 2.5 3.14 3.73
ar GanttChart paint 100 5.36 9.19 11.63 14.49
ar GanttChart move 100 1.8 3.46 4.82 7.33
ar GanttChart left 100 1.73 3.24 3.96 3.97
ar GanttChart right 100 1.78 3.44 3.92 4.02
~~~

## after

~~~text
6.12.1 windows ms median p95 p99 max
fixture 50 0
startup ms loads 679.74 2
theme 0 (1295, 903, 143.67, 85.64)
theme 10 (1295, 903, 145.71, 87.55)
theme 25 (1295, 903, 145.9, 87.68)
theme 50 (1295, 903, 145.93, 87.68)
theme 75 (1295, 903, 145.82, 87.5)
theme 100 (1295, 903, 145.87, 87.5)
theme 200 48.17 66.08 70.9 78.18
theme-repaint 200 20.68 30.85 34.8 38.29
language 0 (1295, 903, 149.95, 91.09)
language 10 (1295, 903, 150.75, 91.64)
language 25 (1295, 903, 151.33, 92.29)
language 50 (1295, 903, 152.2, 92.85)
language 75 (1295, 903, 152.4, 93.11)
language 100 (1295, 903, 152.63, 93.37)
language 200 88.38 100.06 106.73 116.49
en CalendarGrid paint 100 5.3 12.2 16.13 20.11
en CalendarGrid move 100 1.27 1.9 2.66 3.16
en CalendarGrid left 100 1.38 2.23 3.11 3.77
en CalendarGrid right 100 1.53 3.66 4.22 5.86
en GanttChart paint 100 5.41 9.51 10.39 10.44
en GanttChart move 100 1.64 4.15 5.23 5.47
en GanttChart left 100 1.62 3.79 4.74 5.41
en GanttChart right 100 1.6 3.61 5.14 5.26
ar CalendarGrid paint 100 5.98 10.77 13.75 15.65
ar CalendarGrid move 100 1.32 2.55 3.53 4.07
ar CalendarGrid left 100 1.47 2.22 2.37 4.35
ar CalendarGrid right 100 1.67 2.46 3.17 5.99
ar GanttChart paint 100 4.95 9.77 12.11 16.09
ar GanttChart move 100 2.13 5.3 6.14 8.25
ar GanttChart left 100 1.99 4.84 6.0 6.35
ar GanttChart right 100 2.24 4.87 6.08 8.86
~~~

## stress

~~~text
6.12.1 windows ms median p95 p99 max
fixture 500 5000
startup ms loads 1131.0 2
theme 0 (3583, 2645, 189.24, 131.67)
theme 2 (4807, 3581, 205.77, 147.19)
theme 4 202.05 215.89 215.89 215.89
language 0 (5827, 4361, 225.85, 170.59)
language 2 (7867, 5921, 251.02, 194.57)
language 4 3487.85 3796.57 3796.57 3796.57
fixture 2000 20000
startup ms loads 827.48 2
theme 0 (3175, 2333, 259.95, 203.48)
theme 2 (4399, 3269, 270.1, 212.75)
theme 4 669.85 734.72 734.72 734.72
language 0 (5623, 4205, 279.61, 223.22)
language 2 (7459, 5609, 302.99, 247.59)
language 4 4323.55 4575.93 4575.93 4575.93
~~~

## stress-after

~~~text
6.12.1 windows ms median p95 p99 max
fixture 500 5000
startup ms loads 815.12 2
theme 0 (1339, 929, 160.32, 101.52)
theme 2 (1339, 929, 160.86, 101.52)
theme 4 61.63 65.1 65.1 65.1
theme-repaint 4 19.33 20.06 20.06 20.06
language 0 (1339, 929, 167.45, 108.17)
language 2 (1339, 929, 167.88, 108.17)
language 4 173.06 194.81 194.81 194.81
fixture 2000 20000
startup ms loads 860.91 2
theme 0 (1339, 929, 209.41, 150.83)
theme 2 (1339, 929, 209.45, 150.83)
theme 4 123.62 124.49 124.49 124.49
theme-repaint 4 20.34 21.81 21.81 21.81
language 0 (1339, 929, 213.98, 155.26)
language 2 (1339, 929, 218.18, 158.83)
language 4 488.41 544.19 544.19 544.19
~~~
