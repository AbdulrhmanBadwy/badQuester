"""Framework-free Arabic copy and date presentation for Timeline."""
from datetime import date

from src.ui_shared.i18n.ar import MONTHS, WEEKDAYS, digits, number

COPY = {
    "Month": "شهر", "Week": "أسبوع", "Day": "يوم", "Gantt": "مخطط زمني",
    "today": "اليوم", "all": "الكل", "schedule": "جدولة مهمة", "new": "جدولة مهمة جديدة",
    "title": "عنوان المهمة *", "title_hint": "عنوان المهمة", "category": "الفئة", "difficulty": "الصعوبة",
    "start": "تاريخ البدء", "deadline": "الموعد النهائي *", "reward": "مكافأة الخبرة",
    "cancel": "إلغاء", "close": "إغلاق", "preview": "معاينة المهمة", "empty_description": "لا يوجد وصف.",
    "Edit": "تعديل", "Complete": "إكمال", "Delete": "حذف", "Open": "فتح المهمة",
    "TODAY": "اليوم", "CLEAR": "مسح", "+3D": "+٣ أيام", "+7D": "+٧ أيام",
    "title_required": "أدخل عنوان المهمة قبل جدولتها.",
    "deadline_required": "أدخل الموعد النهائي بصيغة YYYY-MM-DD.",
    "date_overflow": "يتجاوز الموعد النهائي نطاق التواريخ المدعوم.",
    "before_range": "يبدأ هذا الأسبوع قبل أول تاريخ مدعوم.",
    "after_range": "يتجاوز هذا النطاق آخر تاريخ مدعوم.",
    "scheduled": "تمت جدولة المهمة", "moved": "تم نقل المهمة", "duration_updated": "تم تحديث المدة",
    "start_updated": "تم تحديث تاريخ البدء", "due_updated": "تم تحديث الموعد النهائي", "created": "تم إنشاء المهمة",
    "starts": "تبدأ في", "due": "تستحق في", "empty_day": "لا توجد مهام مجدولة لهذا اليوم",
    "Due Today": "تستحق اليوم", "In Progress / Scheduled": "قيد التنفيذ أو مجدولة",
    "stale": "راجع أحدث التواريخ ثم اسحب مرة أخرى.", "stale_title": "تغير الجدول في مكان آخر",
    "update_failed": "تعذر تحديث الجدول", "mission": "جدول المهام", "timeline": "الخط الزمني", "calendar": "والتقويم",
    "subtitle": "تابع المواعيد النهائية للمهام وجداولها وتنبيهات التأخير.",
    "subtitle_short": "خطط للمهام وتابع مواعيدها النهائية.",
    "quest_reward": "المهمة / المكافأة", "window": "نافذة من ١٥ يومًا", "empty_window": "لا توجد مهام في هذه الفترة",
    "delete_body": "هل تريد حذف هذه المهمة نهائيًا؟ لن تُمنح نقاط خبرة.",
    "delete_confirm": "حذف المهمة", "destructive": "إجراء لا يمكن التراجع عنه", "deleted": "تم حذف المهمة",
    "previous": "الفترة السابقة", "next": "الفترة التالية",
}


def text(key: str) -> str:
    return COPY[key]


def date_text(value: date | None, *, year: bool = True, weekday: bool = False) -> str:
    if value is None:
        return "—"
    result = f"{digits(value.day)} {MONTHS[value.month - 1]}"
    if year:
        result += f" {digits(value.year)}"
    return f"{WEEKDAYS[value.weekday()]}، {result}" if weekday else result


def month_text(value: date) -> str:
    return f"{MONTHS[value.month - 1]} {digits(value.year)}"


def date_range(first: date, last: date) -> str:
    return f"{date_text(first)} – {date_text(last)}"


def duration(days: int) -> str:
    if days == 1:
        value = "يوم واحد"
    elif days == 2:
        value = "يومان"
    else:
        unit = "أيام" if 3 <= days % 100 <= 10 else "يومًا" if 11 <= days % 100 <= 99 else "يوم"
        value = f"{number(days)} {unit}"
    return f"المدة: {value}"


def xp(value: int) -> str:
    unit = "نقاط خبرة" if 3 <= value % 100 <= 10 else "نقطة خبرة"
    return f"+{number(value)} {unit}"


def percent(value: int) -> str:
    return f"{digits(value)}٪"


def progress(value: int) -> str:
    return f"التقدم: {percent(value)}"


def more(value: int) -> str:
    return f"+{number(value)} أخرى"


def scheduled_count(value: int) -> str:
    return f"المهام المجدولة: {number(value)}"


def dates(start: date | None, deadline: date | None, completed: date | None = None) -> str:
    result = f"البدء: {date_text(start)}\nالموعد النهائي: {date_text(deadline)}"
    return result + (f"\nتاريخ الإكمال: {date_text(completed)}" if completed else "")


def week_title(first: date) -> str:
    return f"أسبوع {date_text(first)}"


def month_title(selected: date) -> str:
    return f"تقويم {month_text(selected)}"


def today_title(today: date) -> str:
    return f"اليوم: {date_text(today, year=False)}"


def window_title(first: date, last: date) -> str:
    return f"الجدول القادم ({date_range(first, last)})"


def delete_title(title: str) -> str:
    return f'حذف «{title}»؟'
