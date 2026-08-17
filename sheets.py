"""
Обёртка над Google Sheets (gspread) для бота учёта расходов.

Структура листа (первая строка — заголовки):
  Date | Title | Category | Price | TotalDay

TotalDay — это накопительный итог трат за конкретный день, посчитанный
на момент добавления строки (т.е. сумма всех расходов за этот день,
включая только что добавленный).

Примечание: чтобы категория попала в статистику по разделам расходов
("на что уходит больше денег"), category — обязательная колонка, хотя
в исходном запросе явно перечислялись только title/price/date/total(day).
"""
from datetime import datetime, date
from typing import List, Dict
from zoneinfo import ZoneInfo

import gspread
from google.oauth2.service_account import Credentials

from config import GOOGLE_SERVICE_ACCOUNT_FILE, SPREADSHEET_ID, SHEET_NAME, TIMEZONE

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
HEADER = ["Date", "Title", "Category", "Price", "TotalDay"]

_tz = ZoneInfo(TIMEZONE)


def _client() -> gspread.Client:
    creds = Credentials.from_service_account_file(GOOGLE_SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    return gspread.authorize(creds)


def _worksheet():
    sh = _client().open_by_key(SPREADSHEET_ID)
    try:
        ws = sh.worksheet(SHEET_NAME)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(title=SHEET_NAME, rows=1000, cols=len(HEADER))
        ws.append_row(HEADER)
        return ws

    if ws.row_values(1) != HEADER:
        ws.update("A1", [HEADER])
    return ws


def today_str() -> str:
    return datetime.now(_tz).date().isoformat()


def append_expense(title: str, price: float, category: str, day: str = None) -> float:
    """Добавляет расход и возвращает накопительный итог за этот день."""
    ws = _worksheet()
    day = day or today_str()

    rows = ws.get_all_values()[1:]  # без заголовка
    day_total = price
    for row in rows:
        if len(row) >= 4 and row[0] == day:
            try:
                day_total += float(row[3])
            except ValueError:
                continue

    ws.append_row([day, title, category, price, round(day_total, 2)])
    return round(day_total, 2)


def get_all_expenses() -> List[Dict]:
    ws = _worksheet()
    rows = ws.get_all_values()[1:]
    result = []
    for row in rows:
        if len(row) < 5:
            continue
        try:
            result.append(
                {
                    "date": date.fromisoformat(row[0]),
                    "title": row[1],
                    "category": row[2],
                    "price": float(row[3]),
                    "total_day": float(row[4]),
                }
            )
        except ValueError:
            continue
    return result
