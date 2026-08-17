"""
Конфигурация бота учёта расходов.

Обязательные переменные окружения:
  TELEGRAM_BOT_TOKEN         — токен бота от @BotFather
  GOOGLE_SERVICE_ACCOUNT_FILE — путь к JSON-ключу сервисного аккаунта Google
                                 (с доступом к нужной таблице как Editor)
  SPREADSHEET_ID             — ID гугл-таблицы (из её URL)

Опциональные:
  SHEET_NAME   — название листа с расходами (по умолчанию "Expenses")
  CURRENCY     — валюта для отображения сумм (по умолчанию UZS)
  TIMEZONE     — таймзона для расчёта "дня"/"недели" (по умолчанию Asia/Tashkent)
"""
import os
from dotenv import load_dotenv

load_dotenv()  # загружаем переменные окружения из .env

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "8900726592:AAFknanrutIxK7xAUDWJTWg9B4aUu7NL160")
GOOGLE_SERVICE_ACCOUNT_FILE = os.environ.get("GOOGLE_SERVICE_ACCOUNT_FILE", "service-account.json")
SPREADSHEET_ID = os.environ.get("SPREADSHEET_ID", "https://docs.google.com/spreadsheets/d/1jKk4Fy09N1dnFIrzFJE_5AjXrvCGFMkH6rmR_L291W8/edit?gid=0#gid=0")
SHEET_NAME = os.environ.get("SHEET_NAME", "Expenses")
CURRENCY = os.environ.get("CURRENCY", "UZS")
TIMEZONE = os.environ.get("TIMEZONE", "Asia/Tashkent")

# Во сколько (по TIMEZONE) присылать сводку за день, формат "HH:MM"
DAILY_SUMMARY_TIME = os.environ.get("DAILY_SUMMARY_TIME", "22:00")
# Файл, где хранится список chat_id, кому слать сводку (регистрируются через /start)
SUBSCRIBERS_FILE = os.environ.get("SUBSCRIBERS_FILE", "subscribers.json")

if not TELEGRAM_BOT_TOKEN:
    raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN в переменных окружения")
if not SPREADSHEET_ID:
    raise RuntimeError("Не задан SPREADSHEET_ID в переменных окружения")
