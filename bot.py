"""
Telegram-бот учёта расходов.

Диалог добавления траты:
  /start (или /add) -> "Введите ваш расход" (сумма)
                     -> "Введите название товара" (на что потратили)
                     -> выбор категории кнопками
                     -> запись строки в Google Sheets (title, price, date, total(day))

/stats — статистика:
  - траты за прошлый месяц
  - средние траты в неделю
  - средние траты в день
  - категория, на которую уходит больше всего денег

Запуск:
  export TELEGRAM_BOT_TOKEN=...
  export GOOGLE_SERVICE_ACCOUNT_FILE=service_account.json
  export SPREADSHEET_ID=...
  python bot.py
"""
import logging
from datetime import datetime, time as dt_time
from zoneinfo import ZoneInfo

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from config import TELEGRAM_BOT_TOKEN, CURRENCY, TIMEZONE, DAILY_SUMMARY_TIME
from categories import CATEGORIES
from sheets import append_expense, get_all_expenses, today_str
from stats import (
    last_month_total,
    avg_per_day,
    avg_per_week,
    top_category,
    category_breakdown,
    expenses_for_date,
)
import subscribers

_tz = ZoneInfo(TIMEZONE)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

AMOUNT, TITLE, CATEGORY = range(3)


def fmt(amount: float) -> str:
    return f"{amount:,.0f} {CURRENCY}".replace(",", " ")


def category_keyboard() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(cat, callback_data=f"cat:{cat}")] for cat in CATEGORIES]
    return InlineKeyboardMarkup(rows)


async def start_or_add(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    subscribers.add_subscriber(update.effective_chat.id)
    await update.message.reply_text(
        "Введите ваш расход (число, например 25000):",
        reply_markup=ReplyKeyboardRemove(),
    )
    return AMOUNT


async def amount_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip().replace(" ", "").replace(",", ".")
    try:
        amount = float(text)
        if amount <= 0:
            raise ValueError
    except ValueError:
        await update.message.reply_text("Нужно просто число, например 25000. Попробуй ещё раз:")
        return AMOUNT

    context.user_data["amount"] = amount
    await update.message.reply_text("Введите название товара (на что были потрачены средства):")
    return TITLE


async def title_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    title = update.message.text.strip()
    if not title:
        await update.message.reply_text("Название не может быть пустым. Введите ещё раз:")
        return TITLE

    context.user_data["title"] = title
    await update.message.reply_text("Выберите категорию расхода:", reply_markup=category_keyboard())
    return CATEGORY


async def category_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    category = query.data.split(":", 1)[1]

    amount = context.user_data.pop("amount")
    title = context.user_data.pop("title")

    try:
        day_total = append_expense(title=title, price=amount, category=category)
    except Exception as e:
        log.exception("Sheets write failed")
        await query.edit_message_text(f"Не получилось записать в таблицу: {e}")
        return ConversationHandler.END

    await query.edit_message_text(
        f"Записал: <b>{title}</b> — {fmt(amount)} ({category})\n"
        f"Итого за {today_str()}: {fmt(day_total)}",
        parse_mode="HTML",
    )
    return ConversationHandler.END


async def cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text("Отменено.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END


async def stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        expenses = get_all_expenses()
    except Exception as e:
        log.exception("Sheets read failed")
        await update.message.reply_text(f"Не получилось прочитать таблицу: {e}")
        return

    if not expenses:
        await update.message.reply_text("Пока нет ни одной записи о расходах.")
        return

    lm_total = last_month_total(expenses)
    day_avg = avg_per_day(expenses)
    week_avg = avg_per_week(expenses)
    top = top_category(expenses)
    breakdown = category_breakdown(expenses)

    lines = ["📊 <b>Статистика расходов</b>", ""]
    lines.append(f"Траты за прошлый месяц: {fmt(lm_total)}")
    lines.append(f"Средние траты в день: {fmt(day_avg)}")
    lines.append(f"Средние траты в неделю: {fmt(week_avg)}")
    lines.append("")
    if top["category"]:
        lines.append(f"Больше всего денег уходит на: <b>{top['category']}</b> ({fmt(top['total'])})")
    lines.append("")
    lines.append("Разбивка по категориям (всего):")
    for row in breakdown:
        lines.append(f"• {row['category']}: {fmt(row['total'])}")

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


async def send_daily_summary(context: ContextTypes.DEFAULT_TYPE):
    chat_ids = subscribers.get_subscribers()
    if not chat_ids:
        return

    today = datetime.now(_tz).date()
    try:
        expenses = get_all_expenses()
    except Exception as e:
        log.exception("Sheets read failed in daily summary")
        return

    todays = expenses_for_date(expenses, today)
    total = round(sum(e["price"] for e in todays), 2)

    if not todays:
        text = f"📅 <b>{today.isoformat()}</b>\nСегодня трат не было."
    else:
        lines = [f"📅 <b>{today.isoformat()}</b>", "", f"Итого за день: <b>{fmt(total)}</b>", ""]
        for row in category_breakdown(todays):
            lines.append(f"• {row['category']}: {fmt(row['total'])}")
        text = "\n".join(lines)

    for chat_id in chat_ids:
        try:
            await context.bot.send_message(chat_id=chat_id, text=text, parse_mode="HTML")
        except Exception:
            log.exception(f"Не удалось отправить сводку в чат {chat_id}")


def _parse_summary_time() -> dt_time:
    hh, mm = DAILY_SUMMARY_TIME.split(":")
    return dt_time(hour=int(hh), minute=int(mm), tzinfo=_tz)


def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start_or_add), CommandHandler("add", start_or_add)],
        states={
            AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, amount_handler)],
            TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, title_handler)],
            CATEGORY: [CallbackQueryHandler(category_handler, pattern=r"^cat:")],
        },
        fallbacks=[CommandHandler("cancel", cancel_handler)],
    )

    app.add_handler(conv)
    app.add_handler(CommandHandler("stats", stats_handler))

    app.job_queue.run_daily(send_daily_summary, time=_parse_summary_time())

    log.info(f"Бот запущен, сводка за день будет приходить в {DAILY_SUMMARY_TIME} ({TIMEZONE})")
    app.run_polling()


if __name__ == "__main__":
    main()
