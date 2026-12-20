"""Framework-independent Arabic (Egypt) presentation vocabulary."""

from __future__ import annotations

_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
_ASCII = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def digits(value: object) -> str:
    """Replace decimal digits only, preserving words and user content."""
    return str(value).translate(_DIGITS)


def ascii_digits(text: str) -> str:
    return text.translate(_ASCII)


def number(value: int) -> str:
    return digits(f"{value:,}".replace(",", "٬"))


LABELS = {
    "Programming": "البرمجة", "Education": "التعلّم", "Health": "الصحة",
    "Reading": "القراءة", "Personal": "شخصي", "Other": "أخرى",
    "Easy": "سهل", "Medium": "متوسط", "Hard": "صعب",
    "active": "نشطة", "completed": "مكتملة", "pending": "قيد الانتظار",
    "overdue": "متأخرة", "archived": "مؤرشفة", "all": "الكل",
    "Active": "نشطة", "Completed": "مكتملة", "Pending": "قيد الانتظار",
    "Overdue": "متأخرة", "Archived": "مؤرشفة", "All": "الكل",
    "normal": "عادية", "daily": "يومية", "Normal": "عادية", "Daily": "يومية",
    "Cream": "كريمي", "Paper": "ورقي", "cream": "كريمي", "paper": "ورقي",
    "dashboard": "الرئيسية", "quests": "مهامي", "timeline": "الخط الزمني والتقويم",
    "quest_form": "تحرير مهمة", "quest_details": "تفاصيل المهمة",
    "statistics": "الإحصاءات", "achievements": "الإنجازات", "settings": "الإعدادات",
}


def label(key: str) -> str:
    return LABELS.get(key, key)


WEEKDAYS = ("الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد")
MONTHS = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
          "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر")
WEEKDAY_NAMES = WEEKDAYS
MONTH_NAMES = MONTHS


def plural_form(value: int, forms: tuple[str, str, str, str, str, str]) -> str:
    """Select Arabic zero, one, two, few, many or other form."""
    n = abs(value)
    index = 0 if n == 0 else 1 if n == 1 else 2 if n == 2 else 3 if 3 <= n % 100 <= 10 else 4 if 11 <= n % 100 <= 99 else 5
    return forms[index].format(n=number(value))


def quest_count(value: int) -> str:
    return plural_form(value, ("لا مهام", "مهمة واحدة", "مهمتان", "{n} مهام", "{n} مهمة", "{n} مهمة"))


COMMA = "،"
SHELL = {
    "resume_draft": "متابعة مسودة المهمة", "discard_draft": "تجاهل",
    "discard_title": "تجاهل مسودة المهمة؟", "discard_warning": "ستفقد التغييرات غير المحفوظة.",
    "language": "اللغة", "language_saved": "تم تغيير اللغة إلى العربية.",
    "monogram": "BQ",
    "cut": "قص", "copy": "نسخ", "paste": "لصق", "select_all": "تحديد الكل",
    "confirmation_required": "يلزم التأكيد", "operator_level": "المستوى {level}",
    "streak": "سلسلة {days} يوم", "system_online": "النظام جاهز",
    "streak_risk": "السلسلة في خطر ({days} يوم)", "player": "لاعب",
    "warning": "تنبيه",
    "done": "تمّ", "something_wrong": "تعذّرت العملية", "level_up": "ارتقاء مستوى", "update": "تحديث",
    "next_medal": "الميدالية التالية", "dismiss_notification": "إخفاء الإشعار",
    "monthly_error": "تعذّر تحديث مهام الشهر", "refresh_error": "تعذّر تحديث بياناتك",
    "reload_error": "تعذّرت إعادة تحميل بياناتك", "achievement_error": "تعذّر تحديث الإنجازات",
    "data_updated": "حُدّثت البيانات", "external_change": "تغيّر ملف الحفظ خارجيًا. تعديلاتك غير المحفوظة ما زالت هنا.",
    "monthly_cleanup": "تنظيم الشهر · {date}",
    "archive_summary": "أُرشفت {count} · المكتملة {completed}، غير المكتملة {unfinished}. المهام اليومية لم تتغيّر.",
    "startup_error": "تعذّر تحميل البيانات",
    "save_preserved": "لم يُستبدل ملف الحفظ الموجود. احتفظ بنسخة احتياطية سليمة قبل إعادة التشغيل.",
    "app_name": "المتخاذل", "command_center": "مركز القيادة",
    "close": "إغلاق", "cancel": "إلغاء", "confirm": "تأكيد", "save": "حفظ",
    "delete": "حذف", "back": "رجوع", "next": "التالي", "previous": "السابق",
    "notifications": "الإشعارات", "no_notifications": "لا توجد إشعارات جديدة",
    "archive": "الأرشيف", "restore": "استعادة", "new_quest": "مهمة جديدة",
    "level": "المستوى", "xp": "نقطة خبرة", "daily_briefing": "موجز اليوم",
    "due": "الموعد", "overdue": "متأخرة", "due_today": "موعدها اليوم",
    "one_day_left": "باقٍ يوم واحد", "morning": "صباح الخير",
    "afternoon": "طاب نهارك", "evening": "مساء الخير",
    "quest_completed": "اكتملت المهمة", "subtask_completed": "اكتملت المهمة الفرعية",
    "subtasks_completed": "اكتملت جميع المهام الفرعية", "subtask_reopened": "أُعيد فتح المهمة الفرعية",
    "daily_completed": "اكتملت المهمة اليومية", "badge_unlocked": "فُتحت شارة",
    "level_reached": "وصلت إلى المستوى {level}", "xp_total": "{xp} إجمالًا",
    "active_quests": "{count} نشطة", "overdue_quests": "{count} متأخرة",
    "due_within_day": "{count} موعدها خلال ٢٤ ساعة",
}


def error_text(exc: Exception) -> str:
    """Never expose raw exception details, paths or English implementation errors."""
    text = str(exc).lower()
    if ("disk full" in text or "no space left" in text or "not enough space" in text
            or getattr(exc, "errno", None) == 28 or getattr(exc, "winerror", None) == 112):
        return "تعذّر حفظ البيانات لأن القرص ممتلئ. حرّر مساحة ثم أعد المحاولة."
    if isinstance(exc, PermissionError) or "permission" in text or "access denied" in text:
        return "تعذّر الوصول إلى الملف. تحقّق من صلاحيات المجلد ثم أعد المحاولة."
    if isinstance(exc, FileNotFoundError) or "not found" in text or "does not exist" in text:
        return "العنصر المطلوب غير موجود. حدّث الصفحة ثم أعد المحاولة."
    if "already" in text and "complet" in text:
        return "هذه المهمة مكتملة بالفعل."
    if ("changed elsewhere" in text or "archive status changed" in text
            or "quest was replaced" in text):
        if "archive status changed" in text:
            reason = "تغيّرت حالة أرشفة المهمة في مكان آخر."
        elif "quest was replaced" in text:
            reason = "استُبدلت هذه المهمة بنسخة أخرى."
        else:
            fields = {
                "subtasks": "تغيّرت المهام الفرعية في مكان آخر.",
                "title": "تغيّر عنوان المهمة في مكان آخر.",
                "start date": "تغيّر تاريخ البدء في مكان آخر.",
                "deadline": "تغيّر الموعد النهائي في مكان آخر.",
                "description": "تغيّر وصف المهمة في مكان آخر.",
                "category": "تغيّرت فئة المهمة في مكان آخر.",
                "difficulty": "تغيّرت صعوبة المهمة في مكان آخر.",
            }
            reason = next((message for field, message in fields.items()
                           if f"{field} changed elsewhere" in text),
                          "تغيّرت بيانات المهمة في مكان آخر.")
        return reason + " لم تُحفظ تعديلاتك المتعارضة؛ ما زالت مسودتك هنا. انسخها ثم أعد فتح المهمة لمراجعة أحدث نسخة."
    if "json" in text or "corrupt" in text or "schema" in text:
        return "تعذّرت قراءة بيانات الحفظ. استخدم نسخة احتياطية سليمة."
    if "title" in text or "non-empty" in text:
        return "أدخل عنوانًا غير فارغ."
    if "date" in text or "deadline" in text:
        return "تحقّق من التاريخ والموعد المحدد."
    if isinstance(exc, OSError) or "save" in text or "write" in text:
        return "تعذّر حفظ البيانات. تحقّق من المساحة المتاحة وإمكانية الكتابة."
    if isinstance(exc, ValueError):
        return "بعض القيم غير صالحة. راجع البيانات ثم أعد المحاولة."
    return "تعذّر إتمام العملية. أعد المحاولة."


def storage_error_text(exc: Exception) -> str:
    return f"{error_text(exc)}\n\n{SHELL['save_preserved']}"
