# 05 — Implementation Plan

## 1. Project Overview

**Project Name:** badQuester  
**Language:** Python  
**GUI Framework:** Tkinter  
**Data Storage:** JSON  
**Estimated Development Time:** 40 Hours

The project will be implemented in small, testable stages.

The main goal is to build a functional desktop productivity application with a gamified quest system.

---

## 2. Time Distribution

| Phase | Description | Estimated Time |
|---|---|---:|
| 1 | Project Setup | 2 Hours |
| 2 | Data Models & JSON Storage | 5 Hours |
| 3 | Core Quest Management | 6 Hours |
| 4 | XP & Level System | 4 Hours |
| 5 | Streak & Statistics | 4 Hours |
| 6 | Main UI & Navigation | 4 Hours |
| 7 | Dashboard & Quest Screens | 7 Hours |
| 8 | Settings & Data Management | 2 Hours |
| 9 | Testing & Bug Fixing | 4 Hours |
| 10 | Final Polish & Documentation | 2 Hours |
| **Total** | | **40 Hours** |

---

## 3. Development Phases

### Phase 1 — Project Setup

**Estimated Time: 2 Hours**

Tasks:

- [x] Create the project folder.
- [x] Create the defined directory structure.
- [x] Create `main.py`.
- [x] Create `requirements.txt`.
- [x] Create `README.md`.
- [x] Verify Python and Tkinter installation.
- [x] Launch a basic Tkinter window.

Deliverables:

- Working project structure.
- Application launches successfully.

Acceptance Criteria:

- Running `main.py` opens a Tkinter window.
- No startup errors occur.

### Phase 2 — Data Models & JSON Storage

**Estimated Time: 5 Hours**

Tasks:

- [x] Implement the Player model.
- [x] Implement the Quest model.
- [x] Implement the DailyQuest model.
- [x] Define the initial JSON structure.
- [x] Implement JSON initialization.
- [x] Implement loading and saving.
- [x] Add basic data validation.
- [x] Handle missing and corrupted JSON files.

Deliverables:

- Working data models.
- Functional JSON storage layer.

Acceptance Criteria:

- The application creates `data.json` when it does not exist.
- Data can be saved and loaded.
- Existing data survives application restarts.
- Invalid data is handled safely.

### Phase 3 — Core Quest Management

**Estimated Time: 6 Hours**

Tasks:

- [x] Create normal quests.
- [x] Edit active normal quests.
- [x] Delete active normal quests.
- [x] Complete normal quests.
- [x] Move completed quests into history as snapshots.
- [x] Create daily quests.
- [x] Edit daily quests.
- [x] Deactivate and reactivate daily quests.
- [x] Complete daily quests.
- [x] Prevent duplicate daily completions on the same date.

Deliverables:

- Functional quest management services.

Acceptance Criteria:

- Normal quests can only be completed once.
- Daily quests can be completed once per local calendar day.
- Inactive daily quests cannot be completed.
- Completed quest records are preserved.
- Every successful operation is saved.

### Phase 4 — XP & Level System

**Estimated Time: 4 Hours**

Tasks:

- [x] Implement XP rewards by difficulty.
- [x] Calculate total XP from completion records.
- [x] Calculate the current level.
- [x] Calculate XP required for the next level.
- [x] Calculate level progress percentage.
- [x] Test level progression and multiple-level jumps.

Deliverables:

- Functional XP and level calculation service.

Acceptance Criteria:

- Easy = 10 XP.
- Medium = 25 XP.
- Hard = 50 XP.
- Level 1 starts at 0 XP.
- Each additional level requires another 100 total XP.
- XP is awarded only once per valid completion.

### Phase 5 — Streak & Statistics

**Estimated Time: 4 Hours**

Tasks:

- [x] Collect completion dates from normal and daily quest history.
- [x] Calculate unique completed calendar days.
- [x] Calculate current streak.
- [x] Reset current streak to zero when a full day is missed.
- [x] Calculate the longest streak.
- [x] Calculate completed quest counts.
- [x] Calculate daily completion counts.
- [x] Calculate category and difficulty statistics.

Deliverables:

- Functional streak and statistics services.

Acceptance Criteria:

- Normal and daily quest completions both count toward streaks.
- Multiple completions on the same day count as one streak day.
- A missed full calendar day resets the current streak to zero.
- Longest streak is never reduced.
- Streak calculations use the device's local calendar date.
- Statistics match the underlying completion records.

### Phase 6 — Main UI & Navigation

**Estimated Time: 4 Hours**

Tasks:

- [x] Create the main application window.
- [x] Implement the Neo-Brutalist visual foundation.
- [x] Create the sidebar.
- [x] Implement screen navigation.
- [x] Create reusable UI components.
- [x] Establish a consistent layout and typography system.

Deliverables:

- Main application interface.
- Functional navigation between screens.

Acceptance Criteria:

- The application has one main window.
- All main screens can be opened.
- Navigation works without opening duplicate application windows.
- The interface follows the selected design direction.

### Phase 7 — Dashboard & Quest Screens

**Estimated Time: 7 Hours**

Tasks:

- [ ] Build the Dashboard.
- [ ] Display player information and level progress.
- [ ] Display current streak.
- [ ] Display active normal quest summary.
- [ ] Display daily quest summary.
- [ ] Build Quest Management screen.
- [ ] Build Create/Edit Quest screen.
- [ ] Build Quest Details screen.
- [ ] Build Completed History section.
- [ ] Connect UI actions to the relevant services.
- [ ] Refresh displayed information after successful operations.

Deliverables:

- Functional Dashboard.
- Functional quest management interface.

Acceptance Criteria:

- Users can create, edit, complete, and delete eligible quests through the UI.
- Daily quest actions follow the business rules.
- XP and level information updates after completion.
- Dashboard information matches saved data.
- Users receive clear feedback after actions.

### Phase 8 — Settings & Data Management

**Estimated Time: 2 Hours**

Tasks:

- [ ] Build Settings screen.
- [ ] Allow player name editing.
- [ ] Implement JSON data export.
- [ ] Implement progress reset with confirmation.
- [ ] Add basic About information.

Deliverables:

- Functional Settings screen.

Acceptance Criteria:

- Player name changes are saved.
- Export produces a valid JSON file.
- Reset requires explicit confirmation.
- Reset does not happen accidentally.

### Phase 9 — Testing & Bug Fixing

**Estimated Time: 4 Hours**

Tasks:

- [ ] Test JSON initialization and persistence.
- [ ] Test normal quest operations.
- [ ] Test daily quest operations.
- [ ] Test XP and level calculations.
- [ ] Test streak calculations.
- [ ] Test invalid operations.
- [ ] Test application restart and data recovery.
- [ ] Fix discovered bugs.

Deliverables:

- Stable application.
- Verified core business rules.

Acceptance Criteria:

- No known critical bugs remain.
- Data is not lost during normal application use.
- Business rules behave as documented.
- The application can be restarted without losing progress.

### Phase 10 — Final Polish & Documentation

**Estimated Time: 2 Hours**

Tasks:

- [ ] Review visual consistency.
- [ ] Improve spacing and alignment.
- [ ] Review error and success messages.
- [ ] Remove unused code.
- [ ] Complete README instructions.
- [ ] Verify the final project structure.

Deliverables:

- Version 1 of badQuester.
- Complete project documentation.

Acceptance Criteria:

- The application is usable from startup to normal daily use.
- The project can be launched using the documented instructions.
- All required v1 features are implemented.

---

## 4. Implementation Order

The development order is important:

1. Project Setup.
2. Models.
3. JSON Storage.
4. Quest Services.
5. XP Service.
6. Streak Service.
7. Statistics Service.
8. Main Window and Navigation.
9. Dashboard.
10. Quest Management Screens.
11. Settings.
12. Testing and Polish.

**Important:** Business logic should be tested independently before connecting it to the GUI.

---

## 5. Testing Strategy

Testing will happen throughout development rather than only at the end.

### Unit Testing

Use Python's built-in `unittest` framework to test:

- XP calculations.
- Level calculations.
- Streak calculations.
- Quest completion rules.
- Daily duplicate prevention.
- Data validation.

### Integration Testing

Test interactions between:

- Services and JSON storage.
- Quest completion and XP updates.
- Quest completion and streak calculations.
- UI actions and services.

### Manual UI Testing

Verify:

- Navigation.
- Forms.
- Buttons.
- Confirmation dialogs.
- Screen refreshes.
- Visual consistency.

---

## 6. Scope Control

The following features are excluded from Version 1:

- Achievements.
- Custom XP rewards.
- Multiple player accounts.
- Cloud synchronization.
- Multiplayer.
- Subtasks.
- Deadlines.
- Start dates.
- Priority levels.
- Notifications.
- Advanced analytics.

These features may be considered for future versions.

---

## 7. Final Definition of Done

badQuester Version 1 is complete when:

- All required screens are implemented.
- Normal quest management works.
- Daily quest management works.
- XP and level calculations work.
- Current and longest streak calculations work.
- Statistics are accurate.
- JSON persistence works.
- The application handles invalid operations safely.
- The interface is usable and consistent.
- The application can restart without losing saved progress.

**Final Goal:** A functional, reliable, and visually consistent desktop productivity application built with Python and Tkinter within the 40-hour development budget.
