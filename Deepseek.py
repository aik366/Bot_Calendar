import asyncio
import calendar
from datetime import datetime
from this import s

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from pydantic_core.core_schema import WhenUsed

from config import BOT_TOKEN


# Функция создания календаря (без CallbackData, всё через строки)
def create_calendar(year: int, month: int) -> InlineKeyboardMarkup:
    cal = calendar.monthcalendar(year, month)
    months = [
        "Янв",
        "Фев",
        "Мар",
        "Апр",
        "Май",
        "Июн",
        "Июл",
        "Авг",
        "Сен",
        "Окт",
        "Ноя",
        "Дек",
    ]
    month_name = months[month - 1]

    # Строка навигации: кодируем действие и параметры через ":"
    nav = [
        InlineKeyboardButton(text="<<", callback_data=f"prev_year:{year}:{month}"),
        InlineKeyboardButton(text="<", callback_data=f"prev_month:{year}:{month}"),
        InlineKeyboardButton(
            text=f"{month_name} {str(year)[2:]}", callback_data="today"
        ),
        InlineKeyboardButton(text=">", callback_data=f"next_month:{year}:{month}"),
        InlineKeyboardButton(text=">>", callback_data=f"next_year:{year}:{month}"),
    ]

    # Заголовки дней недели
    week_days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    week_row = [InlineKeyboardButton(text=d, callback_data="ignore") for d in week_days]

    keyboard = InlineKeyboardMarkup(inline_keyboard=[nav, week_row])

    # Добавляем дни
    for week in cal:
        row = []
        for day in week:
            if day == 0:
                row.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
            else:
                now = datetime.now()
                if day == int(now.day) and now.month == month and now.year == year:
                    row.append(
                        InlineKeyboardButton(
                            text=str(day),
                            callback_data=f"day:{year}:{month}:{day}",
                            style="success",
                        )
                    )
                else:
                    row.append(
                        InlineKeyboardButton(
                            text=str(day), callback_data=f"day:{year}:{month}:{day}"
                        )
                    )
        keyboard.inline_keyboard.append(row)

    return keyboard


router = Router()


# Обработчик всех callback-запросов, начинающихся с известных префиксов
@router.callback_query(F.data.startswith(("prev_", "next_", "today", "day", "ignore")))
async def calendar_handler(query: CallbackQuery):
    print(f"Callback data: {query.data}")  # отладка

    data = query.data.split(":")
    action = data[0]

    if action == "ignore":
        await query.answer()
        return

    today = datetime.now()
    cur_year, cur_month = today.year, today.month

    # Определяем текущий год/месяц (для навигации)
    if action == "today":
        year, month = cur_year, cur_month
    else:
        # для остальных действий параметры идут в data[1], data[2]
        year = int(data[1]) if len(data) > 1 and data[1] else cur_year
        month = int(data[2]) if len(data) > 2 and data[2] else cur_month

    # Обработка действий
    if action == "prev_year":
        year -= 1
    elif action == "next_year":
        year += 1
    elif action == "prev_month":
        if month == 1:
            month = 12
            year -= 1
        else:
            month -= 1
    elif action == "next_month":
        if month == 12:
            month = 1
            year += 1
        else:
            month += 1
    elif action == "day":
        # Выбрана конкретная дата
        selected = f"{data[3]:0>2}.{month:02d}.{year}"
        await query.message.edit_text(f"Вы выбрали: {selected}")
        await query.answer()
        return

    # Обновляем календарь
    new_kb = create_calendar(year, month)
    await query.message.edit_text("Выберите дату:", reply_markup=new_kb)
    await query.answer()


# Команда для вызова календаря
@router.message(Command("calendar"))
async def cmd_calendar(message: Message):
    today = datetime.now()
    await message.answer(
        "Выберите дату:", reply_markup=create_calendar(today.year, today.month)
    )


# Запуск
async def main():
    bot = Bot(token=BOT_TOKEN)
    print("Bot started")
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
