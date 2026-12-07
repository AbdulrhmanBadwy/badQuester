# 04 — System Architecture

## 1. Architecture Overview

The project uses a Simple Layered Architecture consisting of three main layers:

1. **UI Layer:** Handles the graphical interface using Tkinter.
2. **Business Logic Layer:** Handles quest operations, XP, levels, streaks, and statistics.
3. **Data Layer:** Handles reading and writing application data using JSON.

The goal is to keep the application simple, maintainable, and suitable for a 40-hour development project.

## 2. Project Structure

```text
badQuester/
│
├── main.py
├── data.json
├── requirements.txt
├── README.md
│
├── assets/
│   └── icons/
│
├── src/
│   ├── models/
│   │   ├── player.py
│   │   ├── quest.py
│   │   └── daily_quest.py
│   │
│   ├── services/
│   │   ├── quest_service.py
│   │   ├── xp_service.py
│   │   ├── streak_service.py
│   │   └── statistics_service.py
│   │
│   ├── storage/
│   │   └── json_manager.py
│   │
│   └── ui/
│       ├── app.py
│       ├── components/
│       │   ├── sidebar.py
│       │   └── quest_card.py
│       │
│       └── screens/
│           ├── dashboard.py
│           ├── quests.py
│           ├── quest_form.py
│           ├── quest_details.py
│           ├── statistics.py
│           └── settings.py
│
└── docs/
    ├── 01_data_model.md
    ├── 02_business_rules.md
    ├── 03_ui_screens.md
    ├── 04_architecture.md
    └── 05_implementation_plan.md
```

## 3. File Responsibilities

### Root Files

- `main.py`: Application entry point.
- `data.json`: Persistent application data.
- `requirements.txt`: External dependencies, if any.
- `README.md`: Project description and setup instructions.

### Models Layer

- `player.py`: Player data representation.
- `quest.py`: Normal quest data representation.
- `daily_quest.py`: Daily quest data representation.

Models represent data. They should not manage the UI or directly read and write JSON.

### Services Layer

- `quest_service.py`: Create, edit, delete, complete, and manage quests.
- `xp_service.py`: Calculate total XP, current level, and level progress.
- `streak_service.py`: Calculate current and longest streaks.
- `statistics_service.py`: Calculate statistics and progress summaries.

Services contain the business rules and should not depend on Tkinter.

### Storage Layer

- `json_manager.py`: Load, save, validate, and initialize JSON data.

Only this layer should directly access `data.json`.

### UI Layer

- `app.py`: Main application window and screen navigation.
- `components/sidebar.py`: Reusable navigation sidebar.
- `components/quest_card.py`: Reusable quest card.
- `screens/dashboard.py`: Dashboard screen.
- `screens/quests.py`: Quest management screen.
- `screens/quest_form.py`: Create and edit quest screen.
- `screens/quest_details.py`: Quest details screen.
- `screens/statistics.py`: Statistics and progress screen.
- `screens/settings.py`: Settings screen.

UI components display information and forward user actions to the appropriate services.

## 4. Data Flow

The application follows this general flow:

1. The user interacts with a Tkinter screen.
2. The screen calls the appropriate service.
3. The service applies the business rules.
4. The service requests data access through `json_manager.py`.
5. The storage layer reads or updates `data.json`.
6. The service returns the result.
7. The UI refreshes the displayed information.

**Important:** UI screens must never modify `data.json` directly.

## 5. Application Startup

When the application starts:

1. `main.py` launches the application.
2. `json_manager.py` checks whether `data.json` exists.
3. If it does not exist, initialize it with the default data structure.
4. Load and validate the saved data.
5. Initialize the services.
6. Create the main Tkinter application window.
7. Display the Dashboard.
8. Recalculate time-dependent values such as the current streak.

## 6. Data Persistence

- Use one JSON file for all application data.
- Save changes after every successful data operation.
- Use UTF-8 encoding.
- Keep `schema_version` in the JSON structure.
- Validate data before using it.
- Handle missing or corrupted files safely.
- Avoid overwriting valid data when a save operation fails.

## 7. Error Handling

The application should handle:

- Missing JSON file.
- Invalid JSON format.
- Missing required fields.
- Duplicate IDs.
- Invalid quest operations.
- Attempting to complete an inactive daily quest.
- Attempting to complete the same daily quest twice on the same date.
- File read/write errors.

Errors should be handled gracefully and communicated to the user through appropriate UI messages.

## 8. UI Architecture

- Use one main Tkinter window.
- Use separate Frame-based screens.
- Keep navigation centralized in `app.py`.
- Reuse components where appropriate.
- Keep business calculations outside UI classes.
- Refresh relevant screens after successful operations.

## 9. Dependencies

Use Python's standard library wherever possible.

Core technologies:

- Python
- Tkinter
- JSON
- `datetime`
- `uuid`
- `pathlib`

No database or additional GUI framework is required.

## 10. Architecture Rules

1. UI must not access JSON directly.
2. Services must not depend on Tkinter.
3. Storage must not contain business rules.
4. XP and level calculations must have one central implementation.
5. Streak calculations must have one central implementation.
6. Completed quest history must be preserved.
7. All data changes must be saved.
8. Keep the architecture simple and avoid unnecessary abstractions.

## 11. Definition of Done

The architecture is considered implemented when:

- The project follows the defined folder structure.
- The application starts through `main.py`.
- Data can be loaded and saved through the storage layer.
- UI screens communicate with services.
- Business logic works independently of Tkinter.
- The application can restart without losing saved progress.
