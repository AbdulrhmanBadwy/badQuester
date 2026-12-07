
# badQuester — Business Rules Specification

**Version:** 1.0  
**Status:** Approved  
**Project:** badQuester

---

## 1. Overview

This document defines the business logic and rules that control how badQuester operates.

It describes how quests are managed, how XP is awarded, how levels progress, and how streaks are calculated.

All application features must follow these rules.

---

## 2. Quest Management Rules

### 2.1 Creating Quests

- The user can create new normal quests.
- Every quest must have a title, category, and difficulty.
- Description is optional.
- XP reward is automatically determined by difficulty.
- Every quest receives a unique identifier.
- Quest creation date and time are recorded using the device's local clock.

### 2.2 Editing Quests

- Users can edit active normal quests.
- Completed quests cannot be edited.
- Quest IDs cannot be changed.
- XP reward is automatically recalculated if difficulty changes.

### 2.3 Completing Quests

- A normal quest can only be completed once.
- When a normal quest is completed, a snapshot is created in Quest History.
- The original quest is removed from the active quest's collection.
- The player receives the corresponding XP reward.
- The completion date and time are recorded.
- The operation must not award XP more than once.

### 2.4 Deleting Quests

- Users can delete active normal quests.
- Deleting an active quest permanently removes it from the active quest's collection.
- Completed quest records are preserved in historical records.
- Removing a completed quest from the visible history must not remove its historical completion record.
- Deleting a quest does not refund previously earned XP.

---

## 3. Daily Quest Rules

### 3.1 Creating Daily Quests

- Daily quests are separate from normal quests.
- Users can create recurring daily quests.
- Every daily quest must have a title, category, and difficulty.
- Description is optional.
- XP reward is determined automatically by difficulty.
- Every daily quest receives a unique identifier.

### 3.2 Completing Daily Quests

- A daily quest can be completed once per local calendar day.
- The same daily quest can be completed again on subsequent days.
- Each successful completion creates a separate completion record.
- Completing a daily quest awards its corresponding XP.
- Completing multiple different daily quests on the same day is allowed.
- Completing the same daily quest more than once on the same day is not allowed.

### 3.3 Editing Daily Quests

- Users can edit active daily quests.
- Deactivated daily quests cannot be edited unless reactivated.
- Changes to a daily quest do not modify its previous completion records.
- XP already awarded remains unchanged.

### 3.4 Deleting Daily Quests

- Deleting a daily quest means deactivating it.
- Deactivation changes `is_active` to `false`.
- Deactivated daily quests cannot be completed.
- Previous completion records remain preserved.
- Deactivated daily quests can be reactivated.
- Reactivation does not restore or modify previous completion records.

---

## 4. XP Rules

### 4.1 Fixed XP Rewards

XP rewards are fixed according to quest difficulty.

| Difficulty | XP Reward |
|---|---:|
| Easy | 10 |
| Medium | 25 |
| Hard | 50 |

- Users cannot customize XP rewards.
- XP rewards are automatically assigned.
- The XP reward is stored in the completion record at the time of completion.

### 4.2 Awarding XP

- Completing a normal quest awards XP once.
- Completing a daily quest awards XP once per quest per local calendar day.
- Multiple different quests can award XP on the same day.
- XP cannot be awarded for incomplete quests.
- Duplicate completion operations must not award duplicate XP.

### 4.3 Total XP Calculation

Total XP is calculated from all completion records.

```text
Total XP =
    Sum of Normal Quest History XP
    +
    Sum of Daily Completion History XP
```

- Total XP is not stored independently.
- Deleting or deactivating a quest does not remove previously earned XP.
- Total XP must always reflect all valid completion records.

---

## 5. Level Rules

### 5.1 Level Thresholds

| Total XP | Level |
|---|---:|
| 0–99 | 1 |
| 100–199 | 2 |
| 200–299 | 3 |
| 300–399 | 4 |
| 400–499 | 5 |
| 500–599 | 6 |

The same 100 XP progression continues for subsequent levels.

### 5.2 Level Calculation

- Current Level is calculated from Total XP.
- Current Level is not stored independently.
- XP to Next Level is calculated automatically.
- Level Progress Percentage is calculated automatically.

### 5.3 Level-Up Behavior

- Players can gain multiple levels from one quest completion.
- The application calculates the new level directly from updated Total XP.
- The player does not need to pass through each level individually.
- Level progression must never discard remaining XP.

Example:

```text
Previous XP: 90
Quest Reward: 250
New Total XP: 340

Previous Level: 1
New Level: 4
Levels Gained: 3
```

---

## 6. Streak Rules

### 6.1 What Counts as a Streak Day?

A streak day is counted when the player completes at least one quest during that local calendar day.

Both quest types count:

- Normal Quests.
- Daily Quests.

Rules:

- Completing one quest counts as one streak day.
- Completing multiple quests on the same day still counts as one streak day.
- Daily quests are not required to maintain a streak.
- Normal quests alone can maintain a streak.

### 6.2 Streak Initialization

- The first successful quest completion starts the Current Streak at 1.
- Each consecutive achievement day increases the Current Streak by 1.

### 6.3 Streak Increment

Example:

| Day | Completion | Current Streak |
|---|---|---:|
| Monday | Normal Quest | 1 |
| Tuesday | Daily Quest | 2 |
| Wednesday | Normal Quest | 3 |
| Thursday | Multiple Quests | 4 |

### 6.4 Missed Day Handling

- A calendar day without any successful quest completion breaks the streak.
- When a missed day is detected, Current Streak becomes 0 immediately.
- The first successful completion after a broken streak starts a new streak at 1.
- Previous streak values are not preserved as the Current Streak.
- Longest Streak remains unchanged.

Example:

| Day | Completion | Current Streak |
|---|---|---:|
| Monday | Yes | 1 |
| Tuesday | Yes | 2 |
| Wednesday | No | 0 |
| Thursday | No | 0 |
| Friday | Yes | 1 |
| Saturday | Yes | 2 |

### 6.5 Current Streak Calculation

The application must:

1. Collect completion dates from Normal Quest History.
2. Collect completion dates from Daily Completion History.
3. Combine both collections.
4. Remove duplicate dates.
5. Sort the unique dates.
6. Calculate consecutive achievement days.

Additional rules:

- If the player completed a quest today, today is the starting point for calculating Current Streak.
- If the player has not completed a quest today but completed one yesterday, the existing streak remains active during the current day.
- If the last completion date is older than yesterday, Current Streak becomes 0.
- A day is not considered missed until that entire local calendar day has passed without a completion.

### 6.6 Longest Streak

- Longest Streak represents the highest number of consecutive achievement days in the player's entire completion history.
- It includes both normal and daily quest completions.
- Multiple completions on the same day count as one day.
- Missing a day does not delete or reduce Longest Streak.
- Longest Streak is calculated from historical completion dates.

---

## 7. Date and Time Rules

### 7.1 Local System Time

The application uses the device's local date and time.

- Quest creation timestamps use local system time.
- Quest completion timestamps use local system time.
- Daily completion dates use the local calendar date.
- Streak calculations use local calendar dates.
- Daily Quest availability is based on the local calendar date.

### 7.2 Daily Boundaries

- A new day starts at local midnight.
- A daily quest becomes available for a new completion when the local calendar date changes.
- The streak is calculated using calendar days, not elapsed hours.

### 7.3 Application Restart

- The application recalculates Current Streak when it starts.
- Missing days must be detected even if the application was closed.
- Previous completion records must remain unchanged.

---

## 8. Completion and History Rules

- Every successful quest completion creates a completion record.
- Normal quests produce one completion record.
- Daily quests can produce one completion record per local calendar day.
- Completion records preserve the quest information at the time of completion.
- Historical completion records cannot be edited through normal application operations.
- Historical completion records must be preserved when quests are deleted or deactivated.
- Historical records are the source of truth for XP and streak calculations.

---

## 9. Dashboard Calculation Rules

The Dashboard displays calculated information based on stored records.

| Property | Calculation Source |
|---|---|
| Total XP | All completion records |
| Current Level | Total XP |
| XP to Next Level | Current XP and next level threshold |
| Level Progress | Current level XP progress |
| Current Streak | Consecutive completion dates |
| Longest Streak | Longest historical consecutive sequence |
| Completed Quests | Normal quest history count |
| Daily Completions | Daily completion history count |

All calculated properties must reflect the latest stored data.

---

## 10. Data Integrity Rules

The application must maintain the following conditions:

1. Every quest must have a unique ID.
2. Every completion record must have a unique ID.
3. Normal quests cannot be completed more than once.
4. Daily quests cannot be completed more than once per local calendar day.
5. Deactivated daily quests cannot receive new completions.
6. XP rewards must match the difficulty at completion time.
7. Historical completion records must be preserved.
8. Total XP must equal the sum of all earned XP records.
9. Streak calculations must use unique local completion dates.
10. Invalid or duplicate completion operations must be rejected.
11. Completion records must reference valid original quest identifiers.

---

## 11. Error Handling Rules

The application must handle the following situations safely:

- Missing JSON data file.
- Invalid or corrupted JSON data.
- Invalid quest information.
- Duplicate quest identifiers.
- Duplicate completion attempts.
- Attempts to complete inactive daily quests.
- Attempts to edit completed normal quests.
- Attempts to edit deactivated daily quests.
- Invalid XP reward values.
- Missing or invalid completion records.

The application must not silently overwrite corrupted data or award XP for failed operations.

---

## 12. Version 1 Scope

The following features are included:

- Player Profile.
- Normal Quest Management.
- Daily Quest Management.
- Quest Completion History.
- Daily Completion History.
- XP System.
- Level System.
- Current Streak.
- Longest Streak.
- Dashboard Statistics.
- JSON Data Persistence.

### Excluded Features

- Achievements System.
- Custom XP Rewards.
- Multiple Player Accounts.
- Cloud Synchronization.
- Multiplayer Features.

---

## 13. Important Business Decisions

| Topic | Decision |
|---|---|
| Normal Quest Completion | Once only |
| Daily Quest Completion | Once per day |
| Daily Quest Deletion | Deactivation |
| Completed Quest Editing | Not Allowed |
| XP Rewards | Fixed by difficulty |
| Total XP | Calculated from history |
| Level Progression | Multiple levels can be gained at once |
| Streak Sources | Normal and Daily Quests |
| First Streak | Starts at 1 |
| Multiple Completions Per Day | Count as one streak day |
| Missed Day | Current Streak resets to 0 |
| Longest Streak | Preserved historically |
| Date and Time | Device Local Date and Time |
| Achievements | Excluded from Version 1 |

---

**End of Business Rules Specification**
