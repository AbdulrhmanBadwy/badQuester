## Five-rank medal tracks, browsable award alerts and safer saves

Download **badQuester-setup-3.3.0.exe** from **Assets** below. Existing installations keep their schema 2 saves and unlocked badges, and backfill any newly earned track medals on first launch. For a backup, use **Settings → Export Workspace Data** before upgrading.

### Progress through eight five-rank medal tracks

Achievements now grow from 12 badges to 40 medals across eight tracks: **Iron Streak**, **Quest Hunter**, **Deep Worker**, **Deadline Master**, **Tactical Breakdown**, **XP Collector**, **System Architect** and the new **Daily Discipline** track for finishing three or more quests per day. Each track climbs from **Bronze** to **Silver**, **Gold**, **Diamond** and **Legendary** (+25 to +400 XP), with rank totals at the top, a featured **Next Milestone** card and filters for *All*, *In Progress*, *Completed* and *Near Unlock*.

![Achievements screen showing rank counts, Next Milestone and five-step medal tracks](https://raw.githubusercontent.com/AbdulrhmanBadwy/badQuester/v3.3.0/docs/releases/v3.3.0/achievements.png)

### Inspect every rank from Bronze to Legendary

Select any track card to review every milestone in one place: earned medals with unlock dates, the highlighted next target and locked upper tiers.

![Iron Streak track dialog showing earned Bronze, Silver and Gold dates alongside Diamond and Legendary goals](https://raw.githubusercontent.com/AbdulrhmanBadwy/badQuester/v3.3.0/docs/releases/v3.3.0/track_details.png)

### Track your closest medal from the Dashboard

The Dashboard now surfaces your **Next Achievement** above **Recent Achievements**, with painted medal artwork and a **View Track** shortcut that opens that track's detail dialog directly.

![Dashboard with the Next Achievement track card alongside daily progress and active quests](https://raw.githubusercontent.com/AbdulrhmanBadwy/badQuester/v3.3.0/docs/releases/v3.3.0/dashboard.png)

### Browse unlocked medals without losing critical alerts

When one finish unlocks multiple medals, a single celebration toast lets you step through each award (`>`). Errors now preempt celebrations and resume interrupted award banners afterward instead of overwriting them. Across quest grids, lists, details and notifications, long unbroken titles middle-elide cleanly with full-text tooltips so compact windows stay free of horizontal scrollbars.

![My Quests grid with a browsable multi-medal unlock notification in the corner](https://raw.githubusercontent.com/AbdulrhmanBadwy/badQuester/v3.3.0/docs/releases/v3.3.0/medal_toast.png)

### Storage, audio and lifecycle reliability

- **Serialized saves and three-way quest merges:** Cross-process file locking prevents overlapping JSON writes, retries reads during atomic file replacement and blocks stale overwrites. Saving an edited quest merges non-conflicting external changes and keeps subtask identity, completion timestamps and split XP intact across renames and reorders.
- **Atomic completion awards and leaner startup:** Quest finishes and newly unlocked medal bonus XP commit together in one save, and interactive startup shares a single loaded snapshot across maintenance and initial rendering.
- **Preserved Settings drafts:** Unsaved profile edits in Settings survive window resizes and live external preference reloads.
- **Background Windows audio and clean widget lifetimes:** WinMM sound effects run on a bounded background worker thread so slow audio hardware never stalls the UI thread, muting immediately purges queued sounds, and modal dialogs and context menus dispose event loops and actions cleanly.

[All changes since v3.2.1](https://github.com/AbdulrhmanBadwy/badQuester/compare/v3.2.1...v3.3.0) · [Project history](https://github.com/AbdulrhmanBadwy/badQuester/blob/v3.3.0/README.md#how-badquester-evolved)
