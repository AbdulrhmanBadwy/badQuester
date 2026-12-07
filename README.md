# badQuester

A Neo-Brutalist desktop productivity application built with **Python** and **Tkinter** that turns everyday tasks into gamified quests with XP, levels, and daily streaks.

## Features (Version 1 Scope)

- **Normal Quests:** One-time quests categorized by topic and difficulty (`Easy`: 10 XP, `Medium`: 25 XP, `Hard`: 50 XP).
- **Daily Quests:** Recurring quests completable once per local calendar day.
- **XP & Level System:** Automatic XP calculation from completion history with 100 XP per level.
- **Streaks & Statistics:** Consecutive completion day tracking (Current & Longest Streak) and completion breakdowns.
- **Local JSON Persistence:** Single-file storage (`data.json`) using Python's standard library.

## Prerequisites

- **Python 3.10+** with **Tkinter** (included with standard Windows/macOS Python installers).
- No third-party packages required (`requirements.txt` uses standard library only).

## Running the Application

```bash
python main.py
```

## Project Structure

```text
badQuester/
├── main.py
├── requirements.txt
├── README.md
├── assets/
│   └── icons/
├── src/
│   ├── models/
│   ├── services/
│   ├── storage/
│   └── ui/
│       ├── components/
│       └── screens/
└── docs/
```
