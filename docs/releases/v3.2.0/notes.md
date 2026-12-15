## Progress reviews and monthly archiving

Download **badQuester-setup-3.2.0.exe** from **Assets** below. Existing installations keep their schema 2 saves. For a backup, use **Settings → Export Workspace Data** before upgrading.

### Start with today's next quest

Statistics now suggests a quest and highlights a strength and a bottleneck. Select any day in the last four weeks to see finishes and XP. Compare the last seven days with the previous seven, then explore weekday patterns, daily habits, deadlines and open work by category or difficulty.

![Statistics showing a suggested quest, activity calendar and weekly comparison](https://raw.githubusercontent.com/AbdulrhmanBadwy/badQuester/v3.2.0/docs/releases/v3.2.0/statistics.png)

### Move a quest or change its duration

Calendar and Gantt now use the same controls. Grab the middle to move a quest while keeping the day you grabbed under the pointer. Drag an edge to resize it. The preview shows the dates and duration before you release.

![Resizing a field guide project in Gantt with a live date preview](https://raw.githubusercontent.com/AbdulrhmanBadwy/badQuester/v3.2.0/docs/releases/v3.2.0/gantt.png)

### Keep older quests out of the active list

**Monthly archiving is on by default**, including for existing saves. On first launch in a new month or at day rollover, badQuester archives older completed and unfinished normal quests. Daily quests and work scheduled for this month or later stay active. Restore items in **My Quests → Archived**, or turn off **Auto-Archive Monthly Quests** in Settings.

![Monthly archive switch and last processed month above the export controls](https://raw.githubusercontent.com/AbdulrhmanBadwy/badQuester/v3.2.0/docs/releases/v3.2.0/settings.png)

### Fix a form without starting over

Title and date errors appear beside the fields. If saving fails, your edits stay in the form. Notifications now have headings, wrap long text and support keyboard dismissal. Sounds distinguish actions such as creating, completing and deleting quests.

![A deadline error beside the field while the quest title and start date remain intact](https://raw.githubusercontent.com/AbdulrhmanBadwy/badQuester/v3.2.0/docs/releases/v3.2.0/quest_form.png)

### Reliability fixes

- A failed archive write no longer blocks the daily refresh. Maintenance retries on the next window activation or rollover.
- Opening a quest from Statistics and going back returns to Statistics. Creating or cancelling a quest there also returns to the review.

[All changes since v3.1.0](https://github.com/AbdulrhmanBadwy/badQuester/compare/v3.1.0...v3.2.0) · [Project history](https://github.com/AbdulrhmanBadwy/badQuester/blob/v3.2.0/README.md#how-badquester-evolved)
