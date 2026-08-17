"""
Статистика по расходам: траты за прошлый месяц, средние траты в день/неделю,
и категория, на которую уходит больше всего денег.
"""
from collections import defaultdict
from datetime import date
from typing import Dict, List


def _prev_month_range(today: date):
    first_of_this_month = today.replace(day=1)
    last_day_prev_month = first_of_this_month.fromordinal(first_of_this_month.toordinal() - 1)
    first_day_prev_month = last_day_prev_month.replace(day=1)
    return first_day_prev_month, last_day_prev_month


def last_month_total(expenses: List[Dict], today: date = None) -> float:
    today = today or date.today()
    start, end = _prev_month_range(today)
    return round(sum(e["price"] for e in expenses if start <= e["date"] <= end), 2)


def avg_per_day(expenses: List[Dict]) -> float:
    if not expenses:
        return 0.0
    days = {e["date"] for e in expenses}
    total = sum(e["price"] for e in expenses)
    return round(total / len(days), 2)


def avg_per_week(expenses: List[Dict]) -> float:
    if not expenses:
        return 0.0
    weeks = {e["date"].isocalendar()[:2] for e in expenses}  # (год, номер недели)
    total = sum(e["price"] for e in expenses)
    return round(total / len(weeks), 2)


def top_category(expenses: List[Dict]) -> Dict:
    """Возвращает {"category": ..., "total": ...} для категории с наибольшими тратами."""
    if not expenses:
        return {"category": None, "total": 0.0}
    totals = defaultdict(float)
    for e in expenses:
        totals[e["category"]] += e["price"]
    cat = max(totals, key=totals.get)
    return {"category": cat, "total": round(totals[cat], 2)}


def expenses_for_date(expenses: List[Dict], day: date) -> List[Dict]:
    return [e for e in expenses if e["date"] == day]


def category_breakdown(expenses: List[Dict]) -> List[Dict]:
    """Полная разбивка по категориям, отсортированная по убыванию суммы."""
    totals = defaultdict(float)
    for e in expenses:
        totals[e["category"]] += e["price"]
    return [
        {"category": cat, "total": round(total, 2)}
        for cat, total in sorted(totals.items(), key=lambda kv: -kv[1])
    ]
