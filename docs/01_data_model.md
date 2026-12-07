
# badQuester — Data Model Specification

**Version:** 1.0  
**Storage:** JSON  
**Database File:** `data.json`  
**Status:** Approved

---

## 1. Overview

The Data Model defines how badQuester stores and organizes player information, normal quests, daily quests, and completion records.

The application uses a JSON file (`data.json`) for data persistence.

### Main Entities

1. Player
2. Normal Quests
3. Quest History
4. Daily Quests
5. Daily Completion History

---

## 2. Player

Stores the player's basic profile information.

| Field | Type | Required | Description |
|---|---|---|---|
| name | String | Yes | Player's name |
| created_at | DateTime | Yes | Account creation date |

### Calculated Properties

The following properties are calculated from stored data instead of being stored directly.

| Property | Calculation |
|---|---|
| Total XP | Sum of all XP earned from completion records |
| Current Level | Calculated from Total XP |
| XP to Next Level | Difference between current XP and next level threshold |
| Current Streak | Calculated from consecutive completion dates |
| Longest Streak | Longest historical sequence of consecutive completion dates |
| Completed Quests | Number of normal quest completion records |
| Daily Completions | Number of daily completion records |

**Design Decision:** Calculated properties are not stored independently to prevent inconsistent data.

---

## 3. Normal Quests

Stores active quests created by the player.

| Field | Type | Required | Description |
|---|---|---|---|
| id | String | Yes | Unique quest identifier |
| title | String | Yes | Quest title |
| description | String | No | Quest description |
| category | String | Yes | Quest category |
| difficulty | String | Yes | Quest difficulty |
| xp_reward | Integer | Yes | XP reward based on difficulty |
| created_at | DateTime | Yes | Quest creation date |

### Available Categories

- Programming
- Education
- Health
- Reading
- Personal
- Other

### Available Difficulties

| Difficulty | XP Reward |
|---|---:|
| Easy | 10 |
| Medium | 25 |
| Hard | 50 |

### Design Decisions

- Only active quests are stored in this collection.
- Completing a quest creates a snapshot in Quest History.
- The original quest is removed from the active quests collection after completion.
- Completed quests cannot be edited.
- A normal quest can only be completed once.
- XP is awarded only once per normal quest.

---

## 4. Quest History

Stores snapshots of completed normal quests.

Each record represents one completed normal quest.

| Field | Type | Required | Description |
|---|---|---|---|
| id | String | Yes | Unique completion record identifier |
| quest_id | String | Yes | Original quest identifier |
| title | String | Yes | Snapshot of quest title |
| category | String | Yes | Snapshot of quest category |
| difficulty | String | Yes | Snapshot of quest difficulty |
| xp_awarded | Integer | Yes | XP earned from completion |
| created_at | DateTime | Yes | Original quest creation date |
| completed_at | DateTime | Yes | Quest completion date |

### Design Decisions

- A snapshot is created when a normal quest is completed.
- The original quest is removed from the active quest's collection.
- Historical records preserve the original quest information.
- Historical records remain available even if the user deletes a completed quest from the visible history.
- Historical records are used for statistics, XP calculations, and streak calculations.
- Historical records cannot be edited through normal application operations.

---

## 5. Daily Quests

Stores recurring daily quests.

Daily quests are separate from normal quests.

| Field | Type | Required | Description |
|---|---|---|---|
| id | String | Yes | Unique daily quest identifier |
| title | String | Yes | Daily quest title |
| description | String | No | Daily quest description |
| category | String | Yes | Quest category |
| difficulty | String | Yes | Quest difficulty |
| xp_reward | Integer | Yes | XP reward based on difficulty |
| is_active | Boolean | Yes | Indicates whether the quest is active |
| created_at | DateTime | Yes | Quest creation date |

### Design Decisions

- Daily quests are recurring tasks.
- A daily quest can be completed once per calendar day.
- The same daily quest can be completed again on subsequent days.
- Daily quests are not duplicated for each new day.
- Deleting a daily quest means deactivating it (`is_active = false`).
- Deactivated daily quests cannot be completed.
- Previous completion records are preserved.
- A deactivated daily quest can be reactivated.

---

## 6. Daily Completion History

Stores every successful daily quest completion.

Each record represents one completion on a specific date.

| Field | Type | Required | Description |
|---|---|---|---|
| id | String | Yes | Unique completion record identifier |
| daily_quest_id | String | Yes | Related daily quest identifier |
| completed_date | Date | Yes | Local calendar date of completion |
| xp_awarded | Integer | Yes | XP earned from completion |
| completed_at | DateTime | Yes | Exact local completion date and time |

### Design Decisions

- Each successful completion creates a separate record.
- The same daily quest can have multiple completion records across different dates.
- A daily quest cannot be completed more than once on the same local calendar date.
- Previous completion records are preserved when a daily quest is deactivated.
- Completion history is used for XP, statistics, and streak calculations.

---

## 7. XP and Level System

### XP Rewards

XP rewards are fixed according to quest difficulty.

| Difficulty | XP |
|---|---:|
| Easy | 10 |
| Medium | 25 |
| Hard | 50 |

Users cannot customize XP rewards.

### Total XP Calculation

Total XP is calculated using both completion history collections.

```text
Total XP =
    Sum of Quest History XP
    +
    Sum of Daily Completion History XP
```

### Level System

| Total XP | Level |
|---|---:|
| 0–99 | 1 |
| 100–199 | 2 |
| 200–299 | 3 |
| 300–399 | 4 |
| 400–499 | 5 |
| 500–599 | 6 |

The same 100 XP progression continues for subsequent levels.

### Calculated Properties

- Current Level
- XP to Next Level
- Level Progress Percentage

These values are calculated from Total XP.

### Level-Up Behavior

- The player can gain multiple levels from a single quest completion.
- The new level is calculated directly from the updated Total XP.
- The player does not need to level up one level at a time.

---

## 8. Streak Data

Streak values are calculated from completion records.

### Completion Date Sources

- Normal Quest: `completed_at` from Quest History.
- Daily Quest: `completed_date` from Daily Completion History.

### Unique Completion Dates

All completion dates are combined into a set of unique local calendar dates.

Multiple quest completions on the same date count as one streak day.

### Calculated Properties

| Property | Description |
|---|---|
| Current Streak | Current consecutive achievement days |
| Longest Streak | Longest historical sequence of consecutive achievement days |

Streak calculation details are defined in the Business Rules document.

---

## 9. Data Relationships

### Player

- One player owns all quests and completion records.
- Version 1 supports a single player profile.

### Normal Quests

- One normal quest can produce one completion record.
- The completion record stores a snapshot of the original quest.
- The original quest can be removed without affecting its history.

### Daily Quests

- One daily quest can have multiple completion records.
- Each completion record belongs to one daily quest.
- Multiple completion records for the same daily quest must have different completion dates.

---

## 10. JSON Storage Structure

All application data is stored in one JSON file named `data.json`.

```json
{
  "schema_version": 1,

  "player": {
    "name": "Player",
    "created_at": "2026-12-07T10:00:00"
  },

  "quests": [
    {
      "id": "q_001",
      "title": "Study Python",
      "description": "Study for one hour",
      "category": "Programming",
      "difficulty": "Medium",
      "xp_reward": 25,
      "created_at": "2026-12-07T10:00:00"
    }
  ],

  "quest_history": [
    {
      "id": "qh_001",
      "quest_id": "q_002",
      "title": "Finish Python Course",
      "category": "Programming",
      "difficulty": "Hard",
      "xp_awarded": 50,
      "created_at": "2026-12-05T10:00:00",
      "completed_at": "2026-12-07T11:00:00"
    }
  ],

  "daily_quests": [
    {
      "id": "dq_001",
      "title": "Read 10 Pages",
      "description": "Read a book",
      "category": "Reading",
      "difficulty": "Easy",
      "xp_reward": 10,
      "is_active": true,
      "created_at": "2026-12-05T10:00:00"
    }
  ],

  "daily_completions": [
    {
      "id": "dc_001",
      "daily_quest_id": "dq_001",
      "completed_date": "2026-12-07",
      "xp_awarded": 10,
      "completed_at": "2026-12-07T12:00:00"
    }
  ]
}
```

---

## 11. Data Integrity Rules

The application must maintain the following conditions:

1. Every entity must have a unique identifier.
2. Quest IDs must not be duplicated.
3. Completion records must reference valid original quest identifiers.
4. XP rewards must match the difficulty at completion time.
5. Normal quests can only be completed once.
6. Daily quests can only be completed once per local calendar day.
7. Deactivated daily quests cannot be completed.
8. Historical completion records must be preserved.
9. Total XP must equal the sum of all earned XP records.
10. Calculated player properties must always reflect the latest stored data.
11. Completion dates must use the device's local calendar date.

---

## 12. Data Persistence

The application must:

- Load `data.json` when starting.
- Create an initial data file if one does not exist.
- Save changes after important operations.
- Handle missing or invalid JSON files safely.
- Avoid silently overwriting corrupted data.
- Preserve existing records when updating application data.
- Maintain the JSON structure according to the current schema version.

---

## 13. Important Design Decisions

| Decision | Selected Approach |
|---|---|
| Storage System | JSON |
| Database File | data.json |
| Normal and Daily Quests | Separate collections |
| Completed Normal Quests | Snapshot History |
| Daily Quest Deletion | Deactivation |
| XP Rewards | Fixed by difficulty |
| Total XP | Calculated from completion records |
| Current Level | Calculated from Total XP |
| Current Streak | Calculated from all completion dates |
| Longest Streak | Calculated from historical completion dates |
| Date and Time | Device Local Date and Time |
| Achievements System | Excluded from Version 1 |

---

## 14. Scope and Future Considerations

This document defines the Data Model for badQuester Version 1.

The following aspects are specified in the Business Rules document:

- Daily streak calculation.
- Missed-day handling.
- Level-up behavior.
- Daily quest completion rules.
- Date and time handling.
- Quest deletion behavior.
- Data validation and error handling.

Implementation details and Python classes will be defined later in the Project Architecture document.

---

**End of Data Model Specification**
