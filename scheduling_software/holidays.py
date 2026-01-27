# -*- coding: utf-8 -*-
"""
节假日处理模块
处理中国法定节假日，计算工作日
"""

from datetime import date, timedelta
from typing import List, Set

# 2025年中国法定节假日（放假日期）
HOLIDAYS_2025 = {
    # 元旦
    date(2025, 1, 1),
    # 春节
    date(2025, 1, 28), date(2025, 1, 29), date(2025, 1, 30), date(2025, 1, 31),
    date(2025, 2, 1), date(2025, 2, 2), date(2025, 2, 3), date(2025, 2, 4),
    # 清明节
    date(2025, 4, 4), date(2025, 4, 5), date(2025, 4, 6),
    # 劳动节
    date(2025, 5, 1), date(2025, 5, 2), date(2025, 5, 3), date(2025, 5, 4), date(2025, 5, 5),
    # 端午节
    date(2025, 5, 31), date(2025, 6, 1), date(2025, 6, 2),
    # 中秋节+国庆节
    date(2025, 10, 1), date(2025, 10, 2), date(2025, 10, 3), date(2025, 10, 4),
    date(2025, 10, 5), date(2025, 10, 6), date(2025, 10, 7), date(2025, 10, 8),
}

# 2025年调休上班日（周末需要上班的日子）
WORKDAYS_2025 = {
    date(2025, 1, 26),  # 春节调休
    date(2025, 2, 8),   # 春节调休
    date(2025, 4, 27),  # 劳动节调休
    date(2025, 9, 28),  # 国庆调休
    date(2025, 10, 11), # 国庆调休
}

# 2026年中国法定节假日（放假日期）
HOLIDAYS_2026 = {
    # 元旦
    date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3),
    # 春节（预计）
    date(2026, 2, 16), date(2026, 2, 17), date(2026, 2, 18), date(2026, 2, 19),
    date(2026, 2, 20), date(2026, 2, 21), date(2026, 2, 22),
    # 清明节（预计）
    date(2026, 4, 4), date(2026, 4, 5), date(2026, 4, 6),
    # 劳动节（预计）
    date(2026, 5, 1), date(2026, 5, 2), date(2026, 5, 3), date(2026, 5, 4), date(2026, 5, 5),
    # 端午节（预计）
    date(2026, 6, 19), date(2026, 6, 20), date(2026, 6, 21),
    # 中秋节（预计）
    date(2026, 9, 25), date(2026, 9, 26), date(2026, 9, 27),
    # 国庆节（预计）
    date(2026, 10, 1), date(2026, 10, 2), date(2026, 10, 3), date(2026, 10, 4),
    date(2026, 10, 5), date(2026, 10, 6), date(2026, 10, 7),
}

# 2026年调休上班日（预计）
WORKDAYS_2026 = {
    date(2026, 2, 14),  # 春节调休
    date(2026, 2, 15),  # 春节调休
    date(2026, 4, 26),  # 劳动节调休
    date(2026, 9, 27),  # 中秋调休
    date(2026, 10, 10), # 国庆调休
}

# 合并所有节假日和调休日
ALL_HOLIDAYS = HOLIDAYS_2025 | HOLIDAYS_2026
ALL_WORKDAYS = WORKDAYS_2025 | WORKDAYS_2026


def is_holiday(d: date) -> bool:
    """
    判断某天是否是法定节假日（放假）
    """
    # 首先检查是否在调休上班日列表中
    if d in ALL_WORKDAYS:
        return False

    # 检查是否在节假日列表中
    if d in ALL_HOLIDAYS:
        return True

    # 尝试使用chinese_calendar库
    try:
        import chinese_calendar
        return chinese_calendar.is_holiday(d)
    except (ImportError, Exception):
        pass

    # 默认周末为休息日
    return d.weekday() >= 5


def is_workday(d: date) -> bool:
    """
    判断某天是否是工作日
    """
    return not is_holiday(d)


def get_workdays_in_range(start_date: date, end_date: date) -> List[date]:
    """
    获取日期范围内的所有工作日
    """
    workdays = []
    current = start_date
    while current <= end_date:
        if is_workday(current):
            workdays.append(current)
        current += timedelta(days=1)
    return workdays


def count_workdays(start_date: date, end_date: date) -> int:
    """
    计算日期范围内的工作日数量
    """
    return len(get_workdays_in_range(start_date, end_date))


def get_all_days_in_range(start_date: date, end_date: date) -> List[date]:
    """
    获取日期范围内的所有日期
    """
    days = []
    current = start_date
    while current <= end_date:
        days.append(current)
        current += timedelta(days=1)
    return days


def get_holiday_name(d: date) -> str:
    """
    获取节假日名称（如果是节假日的话）
    """
    # 简单的节假日名称映射
    if d.month == 1 and d.day == 1:
        return "元旦"
    if d.month == 1 and 28 <= d.day <= 31:
        return "春节"
    if d.month == 2 and 1 <= d.day <= 4:
        return "春节"
    if d.month == 2 and 16 <= d.day <= 22:
        return "春节"
    if d.month == 4 and 4 <= d.day <= 6:
        return "清明节"
    if d.month == 5 and 1 <= d.day <= 5:
        return "劳动节"
    if d.month == 5 and d.day == 31:
        return "端午节"
    if d.month == 6 and 1 <= d.day <= 2:
        return "端午节"
    if d.month == 6 and 19 <= d.day <= 21:
        return "端午节"
    if d.month == 9 and 25 <= d.day <= 27:
        return "中秋节"
    if d.month == 10 and 1 <= d.day <= 8:
        return "国庆节"
    return ""


if __name__ == "__main__":
    # 测试
    from datetime import date

    # 测试2026.1.26 - 2026.2.1
    start = date(2026, 1, 26)
    end = date(2026, 2, 1)

    print(f"测试日期范围: {start} 到 {end}")
    print(f"工作日数量: {count_workdays(start, end)}")

    workdays = get_workdays_in_range(start, end)
    print(f"工作日列表: {[d.strftime('%Y-%m-%d') for d in workdays]}")

    all_days = get_all_days_in_range(start, end)
    for d in all_days:
        status = "工作日" if is_workday(d) else "休息日"
        holiday_name = get_holiday_name(d)
        if holiday_name:
            status += f" ({holiday_name})"
        print(f"  {d.strftime('%Y-%m-%d')} ({['周一','周二','周三','周四','周五','周六','周日'][d.weekday()]}): {status}")
