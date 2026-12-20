"""Framework-free Arabic overview copy built from structured progress facts."""

from src.ui_shared.i18n.ar import WEEKDAYS, label, number, plural_form, quest_count
from src.ui_shared.i18n.quests_ar import text as quest_text

COPY = {
    'MISSION BRIEFING': 'موجز المهام', 'READY FOR YOUR': 'هل أنت مستعد',
    'NEXT QUEST?': 'لمهمتك التالية؟', '+ CREATE NEW QUEST': '+ إنشاء مهمة جديدة',
    'YOUR PROGRESS': 'تقدمك', 'VIEW FULL TELEMETRY ->': 'عرض الإحصاءات كاملة ←',
    'CURRENT LEVEL': 'المستوى الحالي', 'OPERATOR': 'مغامر', 'DAILY STREAK': 'المواظبة اليومية',
    'ACTIVE TODAY': 'نشط اليوم', 'ACTIVE': 'نشطة', 'INACTIVE': 'غير نشطة',
    'LAST 7 DAYS': 'آخر ٧ أيام', 'TOTAL XP EARNED': 'إجمالي نقاط الخبرة',
    'ALL QUESTS ->': 'جميع المهام ←', 'NO ACTIVE NORMAL QUESTS YET': 'لا توجد مهام عادية نشطة بعد',
    'Every great achievement starts with a single quest. Create your first normal quest and claim your XP reward.': 'يبدأ كل إنجاز بمهمة. أنشئ مهمتك العادية الأولى واكسب نقاط الخبرة.',
    '+ CREATE FIRST QUEST': '+ إنشاء المهمة الأولى', 'OVERDUE': label('Overdue'),
    'DUE SOON': 'اقترب موعدها', 'TIME WINDOW': 'الفترة الزمنية', 'ACTIVE MISSION': 'مهمة نشطة',
    'COMPLETE': 'إكمال', 'INSPECT ->': 'تفاصيل ←', 'DAILY PROGRESS': 'التقدم اليومي',
    'No active daily quests yet. Add a recurring daily quest to build consistent habits.': 'لا توجد مهام يومية نشطة بعد. أضف مهمة متكررة لبناء عادات منتظمة.',
    '+ ADD DAILY QUEST': '+ إضافة مهمة يومية', 'MANAGE DAILY QUESTS ->': 'إدارة المهام اليومية ←',
    'RECENT ACHIEVEMENTS': 'أحدث الإنجازات', 'RECENT ACTIVITY': 'أحدث الأنشطة',
    '[ACTIVITY]': '[النشاط]', '[BADGES]': '[الشارات]', 'ALL ->': 'الكل ←',
    'Your latest medals will appear here.': 'ستظهر أحدث ميدالياتك هنا.',
    'No quests have been completed yet.': 'لم تُنجز أي مهمة بعد.',
    'DAILY REVIEW': 'المراجعة اليومية', 'STATISTICS &': 'الإحصاءات', 'PROGRESS': 'والتقدم',
    'Recent activity': 'النشاط الأخير', 'Normal quests  /  Finished and currently open': 'المهام العادية / المكتملة والمفتوحة حاليًا',
    'Lifetime totals': 'الإجماليات منذ البداية', 'TOTAL XP': 'إجمالي الخبرة', 'LEVEL': 'المستوى',
    'COMPLETED': 'المكتملة', 'DAILY WINS': 'الإنجازات اليومية', 'STREAK': 'المواظبة', 'BEST STREAK': 'أطول مواظبة',
    'ALL TIME': 'منذ البداية', 'QUESTS': 'مهام', 'CHECK-INS': 'مرات الإنجاز', 'CURRENT': 'الحالية',
    'Weekly history': 'السجل الأسبوعي', 'QUESTS THIS WEEK': 'مهام هذا الأسبوع',
    'XP HISTORY (6 WEEKS)': 'سجل الخبرة (٦ أسابيع)', 'Top strength': 'أبرز نقاط القوة',
    'Biggest bottleneck': 'أكبر عائق', 'Next quest': 'المهمة التالية',
    'No quests available today.': 'لا توجد مهام متاحة اليوم.', 'No active quests yet.': 'لا توجد مهام نشطة بعد.',
    'Open quest': 'فتح المهمة', '+ New quest': '+ مهمة جديدة', 'Last 28 days': 'آخر ٢٨ يومًا',
    'Subtask progress': 'تقدم في المهام الفرعية', 'No log': 'لا نشاط مسجّل', 'Active': 'نشط', '2+ quests': 'مهمتان فأكثر',
    'Last 7 days': 'آخر ٧ أيام', 'VS PREVIOUS 7': 'مقابل الأيام السبعة السابقة',
    'Active days': 'أيام النشاط', 'Quests finished': 'المهام المكتملة', 'XP earned': 'الخبرة المكتسبة',
    'Weekday rhythm': 'إيقاع أيام الأسبوع', '28 days': '٢٨ يومًا',
    'Equal finishes on every weekday.': 'عدد الإنجازات متساوٍ في جميع أيام الأسبوع.',
    'Not enough data yet to compare weekdays.': 'لا تتوفر بيانات كافية لمقارنة أيام الأسبوع بعد.',
    'Daily habits': 'العادات اليومية', 'Most reliable': 'الأكثر انتظامًا', 'Most missed': 'الأكثر تفويتًا',
    'No missed days': 'لا أيام فائتة', 'No completed habits in this period': 'لا عادات مكتملة خلال هذه الفترة',
    'Not enough data yet': 'لا تتوفر بيانات كافية بعد',
    'Active habits since creation. Past pauses are unknown. Today counts only once completed.': 'تُحسب العادات النشطة منذ إنشائها؛ فترات التوقف السابقة غير معروفة. لا يُحسب اليوم إلا بعد الإنجاز.',
    'Categories': 'الفئات', 'Difficulty': 'الصعوبة', 'Normal quests': 'المهام العادية',
    'Category': 'الفئة', 'Done': 'المكتمل', 'Rate': 'النسبة', 'Late': 'المتأخر', 'Stale': 'الراكد', 'Level': 'الصعوبة', 'Share': 'الحصة',
    'Late = overdue. Stale = open over 7 days. Counts can overlap.': 'المتأخر: تجاوز موعده. الراكد: مفتوح منذ أكثر من ٧ أيام. قد تتداخل الأعداد.',
    'Strongest': 'الأقوى', 'Most neglected': 'الأكثر إهمالًا', 'Backlog': 'المتراكم',
    'Share of all finished normal quests': 'الحصة من جميع المهام العادية المكتملة',
    'Not enough data yet to compare finishes.': 'لا تتوفر بيانات كافية لمقارنة الإنجازات بعد.',
    'Deadline discipline': 'الالتزام بالمواعيد',
    'Not enough data yet. No finished quests with deadlines.': 'لا تتوفر بيانات كافية؛ لا توجد مهام مكتملة ذات مواعيد نهائية.',
    'ACHIEVEMENT TIMELINE': 'سجل الإنجازات', 'ACTIVITY TIMELINE': 'سجل النشاط', '[QUEST LOG]': '[سجل المهام]',
    'VIEW ALL ->': 'عرض الكل ←', 'No badges unlocked yet — showing latest quest completions:': 'لم تُفتح شارات بعد؛ إليك أحدث المهام المكتملة:',
    'Unlock milestone badges or complete quests to populate your timeline.': 'افتح شارات أو أكمل مهامًا لتظهر في سجلك.',
    'No quests completed yet. Complete a quest to populate your timeline.': 'لا توجد مهام مكتملة بعد. أكمل مهمة لتظهر في سجلك.',
}

TEMPLATES = {
    'welcome': 'مرحبًا بعودتك، {0}. حوّل أهدافك إلى مهام، ومهامك إلى تقدم.',
    'level': 'المستوى {0}', 'next_level': 'باقٍ {0} نقطة خبرة للمستوى {1}',
    'xp_progress': '{0} / {1} نقطة خبرة', 'percent': '{0}٪', 'best': 'الأفضل: {0}',
    'week_xp': '+{0} هذا الأسبوع', 'completion_rate': 'المكتمل: {0} · نسبة الإنجاز: {1}٪',
    'mission_xp': 'المهام: {0} نقطة خبرة', 'badge_xp': 'الشارات: +{0} نقطة خبرة',
    'active_quests': 'المهام النشطة ({0})', 'progress': 'التقدم: {0}٪', 'subtasks': 'الخطوات: {0} من {1}',
    'view_active': 'عرض جميع المهام النشطة ({0}) ←', 'done': 'المكتمل: {0} من {1}',
    'daily_done': 'تم · +{0} نقطة خبرة', 'daily_complete': 'إكمال +{0}',
    'to_level': '{0}٪ نحو المستوى {1}', 'total': 'الإجمالي: {0}', 'peak_xp': 'الذروة: {0} نقطة خبرة',
    'daily_quests': 'المهام اليومية: {0} من {1}', 'active_days': 'أيام النشاط: {0} من ٢٨',
    'day_info': '{0} / {1} / {2} نقطة خبرة', 'versus': '{0} مقابل {1}',
    'rhythm': 'أكثر الإنجازات · {0} ({1})\nالأقل · {2} ({3})',
    'habit': '{0} من {1} يوم · اكتمل {2}٪', 'missed_habit': 'أيام فائتة: {0} · اكتمل {1}٪',
    'ratio': '{0}/{1}', 'named': '{0} / {1}',
    'discipline': 'في الموعد · {0} ({1}٪)     متأخر · {2} ({3}٪)',
    'backlog': 'المتأخر حاليًا: {0} · المفتوح منذ أكثر من ٧ أيام: {1}',
    'activity': 'اكتملت مهمة {0} · الصعوبة: {1} · الفئة: {2}.',
    'hard_attention': 'مهام صعبة تحتاج انتباهك · المتأخر: {0}، المفتوح منذ أكثر من ٧ أيام: {1}.',
    'hard_open': 'المهام الصعبة المفتوحة: {0}. جميع الإنجازات حتى الآن سهلة أو متوسطة.',
    'no_hard': 'لا توجد مهام صعبة بين {0} من المهام المكتملة.',
    'strength_habit': '{0} · الأيام: {1} من {2}', 'strength_category': '{0} · المكتمل: {1} من {2}',
    'overdue': 'المهام المتأخرة: {0}', 'stale': 'مفتوحة منذ أكثر من ٧ أيام: {0}',
    'bottleneck_habit': '{0} · أيام فائتة: {1} من {2}', 'open_category': '{0} · لا تزال مفتوحة: {1}',
    'week': 'أسبوع {0}',
}


def text(key: str) -> str:
    return COPY.get(key, quest_text(key))


def template(key: str, *values: object) -> str:
    return TEMPLATES[key].format(*(number(v) if isinstance(v, int) else v for v in values))


def days(value: int) -> str:
    return plural_form(value, ('لا أيام', 'يوم واحد', 'يومان', '{n} أيام', '{n} يومًا', '{n} يوم'))


def weekday(key: str) -> str:
    return dict(zip(('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'), WEEKDAYS)).get(key.title(), key)


def short_weekday(name: str) -> str:
    """Compact strip glyphs; full names remain in hover and accessibility text."""
    return dict(zip(WEEKDAYS, ('ن', 'ث', 'ر', 'خ', 'ج', 'س', 'ح'))).get(name, name)


def focus_reason(focus: object) -> str:
    return {
        'due_today': 'موعدها اليوم', 'due_tomorrow': 'موعدها غدًا', 'overdue': label('Overdue'),
        'stale': 'مفتوحة منذ أكثر من ٧ أيام', 'daily': 'الروتين اليومي', 'open': 'مهمة مفتوحة',
        'category': label(focus.reason),
    }.get(focus.reason_key, 'مهمة مقترحة')


def strength(review: object) -> str:
    best, strongest = review.best_habit, review.strongest
    if best and (not strongest or (best.rate, best.done) > (strongest.rate, strongest.finished)):
        return template('strength_habit', best.title, best.done, best.opportunities)
    if strongest:
        return template('strength_category', label(strongest.name), strongest.finished,
                        strongest.finished + strongest.open_count)
    return text('Not enough data yet')


def bottleneck(review: object) -> str:
    stats, missed = review.discipline, review.missed_habit
    if stats.overdue:
        return template('overdue', stats.overdue)
    if stats.stale:
        return template('stale', stats.stale)
    if missed:
        return template('bottleneck_habit', missed.title, missed.misses, missed.opportunities)
    if review.neglected and review.strongest and review.neglected.rate < review.strongest.rate:
        return template('open_category', label(review.neglected.name), review.neglected.open_count)
    if any(p.finished or p.open_count for p in review.categories) or review.best_habit:
        return 'لا توجد مهام متأخرة أو راكدة'
    return text('Not enough data yet')


def hard_note(review: object) -> str:
    hard = next(p for p in review.difficulties if p.name == 'Hard')
    finished = sum(p.finished for p in review.difficulties)
    if hard.stale or hard.overdue:
        return template('hard_attention', hard.overdue, hard.stale)
    if hard.open_count and not hard.finished and finished:
        return template('hard_open', hard.open_count)
    if not hard.open_count and not hard.finished and finished >= 3:
        return template('no_hard', finished)
    return ''


def activity_description(item: object) -> str:
    return template('activity', label(item.quest_type), label(item.difficulty), label(item.category))
