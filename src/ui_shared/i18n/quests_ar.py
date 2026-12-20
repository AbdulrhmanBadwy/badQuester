"""Arabic display copy for quest screens; canonical domain values stay unchanged."""

from src.ui_shared.i18n.ar import label, number

COPY = {
    'settings_prefix': 'ملفك', 'settings_accent': 'وإعداداتك',
    'theme_active': 'مفعّل', 'theme_select': 'اختيار',
    'INSPECT ->': 'تفاصيل ←',
    'sound_files_hint': 'أصوات للنقر وإنجاز الخطوات والمهام، من ملفات .wav قابلة للتخصيص في \u2066assets/sounds/\u2069.',
    'QUEST DIRECTORY': 'دليل المهام', 'YOUR': 'مهامك', 'QUESTS': 'الشخصية',
    'Manage active missions, recurring daily habits, completed history, and archived quests in Grid or List view.': 'نظّم مهامك النشطة وعاداتك اليومية وسجل إنجازاتك وأرشيفك، بعرض شبكي أو قائمة.',
    '+ NEW QUEST': '+ مهمة جديدة', 'GRID': 'شبكة', 'LIST': 'قائمة', '+ NORMAL': '+ عادية', '+ DAILY': '+ يومية',
    'SEARCH': 'بحث', 'Search quests...': 'ابحث في المهام…', 'CATEGORY': 'الفئة', 'DIFFICULTY': 'الصعوبة', 'SORT BY': 'الترتيب حسب', "TODAY'S STATUS": 'حالة اليوم', 'RESET': 'إعادة ضبط',
    'All Categories': 'جميع الفئات', 'All Difficulties': 'جميع الصعوبات', 'All Statuses': 'جميع الحالات', 'Available Today': 'متاحة اليوم', 'Completed Today': 'مكتملة اليوم',
    'Newest': 'الأحدث', 'Difficulty': 'الصعوبة', 'Deadline': 'الموعد النهائي', 'XP Reward': 'مكافأة الخبرة',
    'ALL (0)': 'الكل (٠)', 'ACTIVE (0)': 'النشطة (٠)', 'DAILY (0)': 'اليومية (٠)', 'COMPLETED (0)': 'المكتملة (٠)', 'ARCHIVED (0)': 'المؤرشفة (٠)',
    'ARCHIVED': 'مؤرشفة', 'OVERDUE': 'متأخرة', 'DUE SOON': 'اقترب موعدها', 'ACTIVE': 'نشطة', 'TIME WINDOW': 'الفترة الزمنية', '0% COMPLETE': 'اكتمل ٠٪',
    'RESTORE': 'استعادة', 'OPEN ->': 'فتح ←', 'DEL': 'حذف', 'COMPLETE': 'إكمال', 'EDIT': 'تعديل', 'ARCHIVE': 'أرشفة', 'NORMAL': 'عادية', 'DAILY': 'يومية',
    'INACTIVE': 'غير نشطة', 'DEACTIVATED': 'متوقفة', 'REACTIVATE': 'إعادة تفعيل', 'COMPLETED': 'مكتملة', '100% DONE TODAY': 'اكتملت اليوم ١٠٠٪', 'DONE': 'تم', 'OFF': 'إيقاف', 'AVAILABLE': 'متاحة', '0% TODAY': '٠٪ اليوم', 'REVIEW ->': 'مراجعة ←', 'HIDE': 'إخفاء', '100% COMPLETE': 'اكتمل ١٠٠٪',
    'NO QUESTS FOUND.': 'لا توجد مهام', 'Every great achievement starts with a single quest. Create a normal quest or a daily quest to lock in your XP reward.': 'يبدأ كل إنجاز بمهمة. أنشئ مهمة عادية أو عادة يومية واكسب نقاط الخبرة.', '+ CREATE YOUR FIRST QUEST': '+ أنشئ مهمتك الأولى',
    'NO MATCHING ACTIVE QUESTS': 'لا توجد مهام نشطة مطابقة', 'Create a new one-time normal quest or clear your active filters to view the full roster.': 'أنشئ مهمة عادية جديدة أو أزل عوامل التصفية لعرض جميع المهام.', '+ CREATE NORMAL QUEST': '+ إنشاء مهمة عادية',
    'NO MATCHING DAILY QUESTS': 'لا توجد مهام يومية مطابقة', 'Daily quests repeat each local calendar day without duplicating tasks. Create a daily quest or reset your filters.': 'تتجدد المهام اليومية كل يوم بالتوقيت المحلي دون تكرارها. أنشئ مهمة يومية أو أعد ضبط التصفية.', '+ CREATE DAILY QUEST': '+ إنشاء مهمة يومية',
    'NO COMPLETED QUESTS IN VISIBLE HISTORY': 'لا توجد مهام مكتملة في السجل الظاهر', 'Completed normal quests are archived here as immutable snapshots. Complete an active normal quest to see it here.': 'تُحفظ المهام العادية المكتملة هنا كسجلات ثابتة. أكمل مهمة نشطة لتظهر هنا.', 'VIEW ALL QUESTS ->': 'عرض جميع المهام ←',
    'NO ARCHIVED QUESTS': 'لا توجد مهام مؤرشفة', 'Archived missions and deactivated daily habits appear here so your active command roster stays razor-sharp without losing progress.': 'تظهر هنا المهام المؤرشفة والعادات اليومية المتوقفة، لتنظيم قائمتك النشطة دون فقدان تقدمك.', 'RETURN TO ALL QUESTS ->': 'العودة إلى جميع المهام ←',
    'DELETE QUEST': 'حذف المهمة', 'DESTRUCTIVE ACTION': 'إجراء لا رجعة فيه', 'Quest deleted': 'حُذفت المهمة', 'Quest archived': 'أُرشفت المهمة', 'Quest restored': 'استُعيدت المهمة', 'DEACTIVATE': 'إيقاف', 'DAILY HABIT STATUS': 'حالة العادة اليومية', 'Daily quest paused': 'أُوقفت المهمة اليومية', 'Daily quest reactivated': 'أُعيد تفعيل المهمة اليومية',
    'Hide Completed Quest?': 'إخفاء المهمة المكتملة؟', 'HIDE RECORD': 'إخفاء السجل', 'HISTORY VISIBILITY': 'ظهور السجل', 'Hidden from history': 'أُخفيت من السجل',
    '<- BACK TO QUEST MANAGEMENT': '→ العودة إلى إدارة المهام', 'MISSION DOSSIER': 'ملف المهمة', 'QUEST': 'المهمة', 'DETAILS': 'تفاصيل', 'Select an active normal quest or daily quest from Quest Management to inspect it.': 'اختر مهمة عادية نشطة أو مهمة يومية من إدارة المهام لعرض تفاصيلها.',
    'NO ACTIVE QUEST SELECTED': 'لم تُحدّد مهمة نشطة', 'Choose any quest card on the Dashboard or Quest Management screen to inspect its full details.': 'اختر بطاقة مهمة من لوحة المتابعة أو إدارة المهام لعرض تفاصيلها كاملة.', 'OPEN QUEST MANAGEMENT ->': 'فتح إدارة المهام ←', 'PENDING': 'قيد الانتظار', 'NORMAL QUEST': 'مهمة عادية',
    'No description provided for this quest.': 'لم يُضف وصف لهذه المهمة.', 'NO DEADLINE': 'بلا موعد نهائي', 'SINGLE STEP': 'خطوة واحدة', 'CREATED': 'تاريخ الإنشاء', 'DEADLINE': 'الموعد النهائي', 'PROGRESS': 'التقدم', 'SUBTASKS': 'المهام الفرعية', 'MISSION ACTIONS': 'إجراءات المهمة',
    'RESTORE QUEST ->': 'استعادة المهمة ←', 'COMPLETE QUEST ->': 'إكمال المهمة ←', 'EDIT QUEST': 'تعديل المهمة', 'MISSION ACCOMPLISHED': 'أُنجزت المهمة', '100%': '١٠٠٪', 'SUBTASKS CHECKLIST': 'قائمة المهام الفرعية', 'CLICK TO TOGGLE': 'اضغط لتغيير الحالة',
    'COMPLETED TODAY': 'مكتملة اليوم', 'AVAILABLE TODAY': 'متاحة اليوم', 'DAILY QUEST': 'مهمة يومية', 'No description provided for this daily quest.': 'لم يُضف وصف لهذه المهمة اليومية.', 'QUEST ID': 'معرّف المهمة', 'QUEST TYPE': 'نوع المهمة', 'DAILY (RECURRING)': 'يومية (متكررة)', 'TOTAL CHECK-INS': 'إجمالي أيام الإنجاز', 'DAILY MISSION ACTIONS': 'إجراءات المهمة اليومية',
    'This daily quest is currently deactivated. Reactivate it to complete or edit it.': 'هذه المهمة اليومية متوقفة حاليًا. أعد تفعيلها لإكمالها أو تعديلها.', 'Completed for today! This daily quest will become available again tomorrow at local midnight.': 'اكتملت مهمة اليوم! ستتاح مجددًا غدًا عند منتصف الليل بالتوقيت المحلي.', 'COMPLETE TODAY ->': 'إكمال مهمة اليوم ←', 'DEACTIVATE QUEST': 'إيقاف المهمة', 'REACTIVATE QUEST': 'إعادة تفعيل المهمة',
    'Reactivate this daily quest to edit it.': 'أعد تفعيل هذه المهمة اليومية لتعديلها.', '<- BACK TO STATISTICS': '→ العودة إلى الإحصاءات', '<- CANCEL & RETURN': '→ إلغاء وعودة', 'EDIT': 'تعديل', 'Update mission identity, classification, timeline dates, or subtasks.': 'حدّث عنوان المهمة وتصنيفها وتواريخها أو مهامها الفرعية.', 'NEW MISSION BRIEF': 'مهمة جديدة', 'CREATE': 'إنشاء', 'NEW QUEST': 'مهمة جديدة', 'Define your next structured mission with optional timeline and subtasks, or create a recurring daily habit.': 'حدّد مهمتك التالية مع تواريخ ومهام فرعية اختيارية، أو أنشئ عادة يومية متكررة.',
    '01 · MISSION IDENTITY': '٠١ · تعريف المهمة', 'QUEST TYPE *': 'نوع المهمة *', 'NORMAL QUEST (ONE-TIME)': 'عادية (لمرة واحدة)', 'DAILY QUEST (RECURRING)': 'يومية (متكررة)', 'QUEST TITLE *': 'عنوان المهمة *', 'e.g. Ship API v2 Rate Limiter': 'مثلًا: قراءة الفصل الأول', 'Required. Keep mission titles clear and action-oriented.': 'مطلوب. اختر عنوانًا واضحًا يعبّر عن العمل المطلوب.', 'DESCRIPTION & ACCEPTANCE CRITERIA (OPTIONAL)': 'الوصف ومعايير الإنجاز (اختياري)',
    '02 · CLASSIFICATION & XP REWARD': '٠٢ · التصنيف ومكافأة الخبرة', 'CATEGORY *': 'الفئة *', 'DIFFICULTY *': 'الصعوبة *', 'XP REWARD (FIXED BY DIFFICULTY)': 'نقاط الخبرة (ثابتة حسب الصعوبة)', '+25 XP': '+٢٥ نقطة خبرة', 'Easy = +10 XP · Medium = +25 XP · Hard = +50 XP (assigned automatically).': 'سهلة: +١٠ · متوسطة: +٢٥ · صعبة: +٥٠ نقطة خبرة (تُحدّد تلقائيًا).',
    'CANCEL': 'إلغاء', 'CLEAR FORM': 'مسح الحقول', 'SAVE CHANGES ->': 'حفظ التعديلات ←', 'SAVE QUEST ->': 'حفظ المهمة ←', '03 · TIMELINE (OPTIONAL)': '٠٣ · التواريخ (اختياري)', 'START DATE (YYYY-MM-DD)': 'تاريخ البدء (سنة-شهر-يوم)', 'DEADLINE (YYYY-MM-DD)': 'الموعد النهائي (سنة-شهر-يوم)', 'TODAY': 'اليوم', 'CLEAR': 'مسح', '+3D': '+٣ أيام', '+7D': '+٧ أيام',
    '04 · SUBTASKS CHECKLIST (OPTIONAL)': '٠٤ · المهام الفرعية (اختياري)', '+ ADD SUBTASK': '+ إضافة خطوة', "Break complex missions into checkable steps. The quest's XP reward is automatically divided across subtasks. Press Enter to add a subtask · Shift+Enter for a new line.": 'قسّم المهمة إلى خطوات قابلة للإنجاز؛ تُوزّع نقاط الخبرة تلقائيًا بينها. اضغط Enter لإضافة خطوة، وShift+Enter لسطر جديد.', 'NO SUBTASKS ADDED — QUEST COMPLETES AS A SINGLE MISSION.': 'لا توجد مهام فرعية؛ تُنجز المهمة بخطوة واحدة.',
    'Give your quest a title, like “Read chapter 1”.': 'أدخل عنوانًا للمهمة، مثل «قراءة الفصل الأول».', 'start date': 'تاريخ البدء', 'deadline': 'الموعد النهائي', 'Daily quest created': 'أُنشئت المهمة اليومية', 'Quest created': 'أُنشئت المهمة', 'Daily quest updated': 'حُدّثت المهمة اليومية', 'Quest updated': 'حُدّثت المهمة',
    'SYSTEM CONFIGURATION': 'إعدادات النظام', 'OPERATOR': 'ملفك و', 'SETTINGS': 'الإعدادات', 'Manage your operator dossier, canvas theme, notification alerts, and JSON workspace data.': 'أدر ملفك الشخصي ومظهر الواجهة والتنبيهات وبيانات مساحة العمل.', '01 · USER PROFILE': '٠١ · الملف الشخصي', 'DISPLAY NAME *': 'الاسم الظاهر *', 'OPERATOR HANDLE': 'اسم المستخدم', 'ROLE / RANK TITLE': 'المسمّى / الرتبة', 'EMAIL': 'البريد الإلكتروني', 'Updating profile identity does not alter quest history, XP, level, or streaks.': 'تحديث ملفك الشخصي لا يغيّر سجل المهام أو نقاط الخبرة أو المستوى أو سلاسل المواظبة.', 'SAVE PROFILE ->': 'حفظ الملف ←',
    '02 · THEME PREFERENCE': '٠٢ · مظهر الواجهة', 'ARCHIVAL CREAM (DEFAULT)': 'كريمي أرشيفي (افتراضي)', 'Warm #FAF7F0 editorial canvas with #FFD400 focal accents.': 'خلفية كريمية دافئة مع لمسات صفراء بارزة.', 'HIGH-CONTRAST PAPER': 'ورقي عالي التباين', 'Pure #FFFFFF surfaces with maximum ink separation.': 'مساحات بيضاء نقية بأقصى تباين للنص.', 'SELECT': 'اختيار',
    '03 · AUDIO & NOTIFICATION PREFERENCES': '٠٣ · الصوت والتنبيهات', 'TACTILE SOUND EFFECTS': 'المؤثرات الصوتية', 'Play mechanical clicks, subtask latches, completion chimes, and fanfares from customizable .wav files in assets/sounds/.': 'أصوات للنقر وإنجاز الخطوات والمهام، من ملفات صوتية قابلة للتخصيص.', 'TEST SOUND': 'تجربة الصوت', 'Quest Complete': 'إكمال مهمة', 'Create Task / Quest': 'إنشاء مهمة', 'UI Click': 'نقرة الواجهة', 'Subtask Complete': 'إكمال خطوة', 'Level Up': 'ارتفاع المستوى', 'New Achievement': 'إنجاز جديد', 'Delete / Reset': 'حذف / إعادة ضبط', 'Validation / Error': 'تنبيه / خطأ',
    'DAILY MISSION BRIEFING': 'ملخّص المهام اليومي', 'Startup summary of active quests and due or overdue deadlines.': 'ملخّص عند بدء التشغيل للمهام النشطة ومواعيدها القريبة والمتأخرة.', 'STREAK EXPIRATION ALERT': 'تنبيه انقطاع المواظبة', 'Highlight header status 3 hours before midnight if no daily task is logged.': 'إبراز الحالة قبل منتصف الليل بثلاث ساعات إذا لم تُنجز مهمة يومية.', 'XP MILESTONE & LEVEL-UP ALERTS': 'تنبيهات الخبرة والمستوى', 'Show banner notifications when unlocking badges or leveling up.': 'إظهار تنبيهات عند نيل شارات أو ارتفاع المستوى.',
    '04 · Quest management': '٠٤ · إدارة المهام', 'Auto-Archive Monthly Quests': 'أرشفة المهام القديمة شهريًا', 'Each month, archive older normal quests. Daily quests and work scheduled for this month or later stay active.': 'أرشفة المهام العادية القديمة كل شهر. تبقى المهام اليومية والمجدولة لهذا الشهر أو بعده نشطة.', 'Never': 'لم تُنفّذ بعد', '05 · DATA MANAGEMENT': '٠٥ · إدارة البيانات', 'JSON SCHEMA v2': 'بنية JSON · الإصدار ٢', 'EXPORT WORKSPACE DATA': 'تصدير بيانات مساحة العمل', 'Download a validated JSON backup of all quests, subtasks, XP logs, streaks, and achievement history.': 'احفظ نسخة احتياطية موثّقة من المهام والخطوات وسجلات الخبرة والمواظبة والإنجازات بصيغة JSON.', 'EXPORT DATA': 'تصدير البيانات', 'RESET ALL PROGRESS': 'مسح كل التقدم', 'RESET PROGRESS': 'إعادة ضبط التقدم',
    '06 · ABOUT APPLICATION': '٠٦ · عن التطبيق', 'badQuester turns everyday tasks and long-term goals into structured quests with split-XP subtasks, deadlines, milestone achievements, linear 100-XP leveling, and local calendar streaks — built with Python, PySide6, and JSON persistence.': 'يحوّل المتخاذل أعمالك اليومية وأهدافك إلى مهام منظّمة، بخطوات تتوزّع عليها الخبرة ومواعيد نهائية وإنجازات. يرتفع المستوى كل ١٠٠ نقطة، وتُحسب المواظبة بالتوقيت المحلي. مبني باستخدام Python وPySide6 مع حفظ محلي بصيغة JSON.', 'PYTHON + PYSIDE6': 'Python وPySide6', 'JSON STORAGE v2': 'حفظ JSON · الإصدار ٢', 'STITCH PARITY': 'تصميم متناسق',
    'Profile saved': 'حُفظ الملف الشخصي', 'High-Contrast Paper': 'ورقي عالي التباين', 'Archival Cream': 'كريمي أرشيفي', 'Theme applied': 'طُبّق المظهر', 'On': 'مفعّل', 'Off': 'متوقف', 'Muted': 'مكتوم', 'Sound effects': 'المؤثرات الصوتية', 'Turn on sound effects to hear a preview.': 'فعّل المؤثرات الصوتية لسماع العينة.', 'Sound is muted': 'الصوت مكتوم', 'Sound preview': 'معاينة الصوت', 'Monthly archiving enabled.': 'فُعّلت الأرشفة الشهرية.', 'Monthly archiving disabled.': 'أُوقفت الأرشفة الشهرية.', 'Quest management': 'إدارة المهام', 'Daily briefing': 'الملخّص اليومي', 'Streak reminders': 'تذكيرات المواظبة', 'XP and level alerts': 'تنبيهات الخبرة والمستوى', 'Notifications updated': 'حُدّثت التنبيهات', 'Export badQuester Data Backup': 'تصدير نسخة احتياطية من المتخاذل', 'JSON Files (*.json);;All Files (*.*)': 'ملفات JSON (*.json);;جميع الملفات (*.*)', 'Data exported': 'صُدّرت البيانات', 'Export failed': 'تعذّر التصدير', 'Reset all QUEST progress?': 'مسح تقدمك بالكامل؟', 'CONFIRM RESET': 'تأكيد المسح', 'PERMANENT DATA WIPE': 'مسح نهائي للبيانات', 'Your data is back to its initial state.': 'أُعيدت بياناتك إلى حالتها الأولية.', 'Progress reset': 'أُعيد ضبط التقدم', 'Reset failed': 'تعذّرت إعادة الضبط',
}

TEMPLATES = {
    'all_count': 'الكل ({0})', 'active_count': 'النشطة ({0})', 'daily_count': 'اليومية ({0})', 'completed_count': 'المكتملة ({0})', 'archived_count': 'المؤرشفة ({0})',
    'percent_complete': 'اكتمل {0}٪', 'subtasks': 'الخطوات: {0} من {1}', 'done_count': 'المكتمل: {0} من {1}', 'xp': '+{0} نقطة خبرة', 'percent': '{0}٪',
    'delete_title': 'حذف «{0}»؟', 'delete_body': 'هل تريد حذف المهمة «{0}» نهائيًا؟\n\nلن تُمنح نقاط خبرة عن المهمة المحذوفة.',
    'pause_title': 'إيقاف «{0}»؟', 'pause_body': 'هل تريد إيقاف المهمة اليومية «{0}»؟\n\nتبقى سجلات الإنجاز والمواظبة ونقاط الخبرة محفوظة.',
    'hide_body': 'إخفاء «{0}» من سجل المهام المكتملة الظاهر؟\n\nتبقى نقاط الخبرة والمستوى والمواظبة والإحصاءات محفوظة بالكامل.', 'hidden': '{0} · لم تتغير نقاط خبرتك.',
    'back': '→ العودة إلى {0}', 'difficulty': 'الصعوبة: {0}', 'reward': 'المكافأة: {0}', 'start': 'البدء: {0}', 'created': 'أُنشئت: {0}', 'timeline': 'الفترة الزمنية · {0}',
    'projection_split': 'كسبت +{0} نقطة خبرة من الخطوات. يمنحك الإكمال +{1} نقطة متبقية (الإجمالي: {2} · المستوى {3}).', 'projection': 'يمنحك إكمال المهمة +{0} نقطة خبرة (الإجمالي: {1} · المستوى {2}).',
    'awarded': 'اكتملت المهمة · مُنحت +{0} نقطة خبرة', 'total': 'الإجمالي: {0}', 'earned': 'المكتسب: {0}', 'per_day': '{0} / يوم', 'available': 'متاحة اليوم؛ يمنحك الإكمال +{0} نقطة خبرة ويُسجّل مواظبتك.', 'days': 'عدد الأيام: {0}',
    'editor': 'تعديل مهمة · {0}', 'locked': 'مهمة {0} (النوع ثابت أثناء التعديل)', 'id': 'المعرّف: {0}', 'split': 'عدد الخطوات: {0} · توزيع الخبرة: [{1}] = +{2} نقطة إجمالًا.',
    'save_error': 'تعذّر حفظ المهمة. ما زالت مدخلاتك محفوظة هنا.\n{0}', 'date_order': 'اختر موعدًا نهائيًا في {0} أو بعده، أو غيّر تاريخ البدء.', 'invalid_date': 'أدخل {0} صحيحًا بصيغة سنة-شهر-يوم، مثل ٢٠٢٦-١٢-١٥.',
    'account_created': 'إنشاء الحساب: {0} ({1})', 'processed': 'آخر معالجة: {0}', 'reset_summary': 'مسح نهائي لـ{0} والمواظبة (عدد الأيام: {1}) والإنجازات وجميع المهام النشطة والمكتملة. لا يمكن التراجع.', 'release': 'الإصدار {0}', 'level': 'المستوى {0}', 'notification': '{0} · {1}',
    'reset_warning': 'تحذير: سيُمسح كل تقدمك في المتخاذل نهائيًا!\n\n• {0} (المستوى {1})\n• أيام المواظبة الحالية: {2} / أطول مواظبة: {3}\n• المهام النشطة: {4}، مرات الإنجاز: {5}، الشارات المكتسبة: {6}\n\nصدّر نسخة احتياطية أولًا للاحتفاظ بسجلاتك.\nهل تريد مسح كل التقدم؟',
    'card_progress': 'التقدم: {0}٪', 'completed': 'أُنجزت: {0}',
    'subtask_name': 'الخطوة {0}', 'remove_subtask': 'حذف الخطوة {0}',
    'backup_name': 'المتخاذل_نسخة_احتياطية_{0}.json',
}


def text(key: str) -> str:
    """Translate known interface copy only, never user-authored content."""
    return COPY.get(key, label(key))


def template(key: str, *values: object) -> str:
    # Numeric formatting is deliberately limited to numeric values, not user text.
    return TEMPLATES[key].format(*(number(v) if isinstance(v, int) else v for v in values))


def ltr(value: str) -> str:
    """Isolate identifiers, paths and ISO strings without changing their contents."""
    return "\u2066" + value + "\u2069"


def combo_items(combo: object, values: object) -> None:
    """Populate a Qt-compatible combo without importing Qt here."""
    for value in values:
        combo.addItem(text(value), value)
