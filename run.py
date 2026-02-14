import asyncio
from datetime import date, datetime, timedelta
from typing import Optional, Tuple

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

# Токен бота (замените на свой)
BOT_TOKEN = "YOUR_BOT_TOKEN"


# Локализация календаря
class CalendarLocale:
    months = [
        (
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
        ),
        (
            "Jan",
            "Feb",
            "Mar",
            "Apr",
            "May",
            "Jun",
            "Jul",
            "Aug",
            "Sep",
            "Oct",
            "Nov",
            "Dec",
        ),
    ]
    days = [
        ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"),
        ("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"),
    ]

    @classmethod
    def get_month(cls, month_idx: int, lang: int = 0) -> str:
        return cls.months[lang][month_idx - 1]

    @classmethod
    def get_days_header(cls, lang: int = 0) -> list:
        return cls.days[lang]


class Calendar:
    def __init__(self, locale: int = 0):
        self.locale = locale  # 0 = ru, 1 = en

    def _get_days_in_month(self, year: int, month: int) -> int:
        """Возвращает количество дней в месяце"""
        if month == 12:
            return (date(year + 1, 1, 1) - date(year, month, 1)).days
        else:
            return (date(year, month + 1, 1) - date(year, month, 1)).days

    def _get_first_weekday(self, year: int, month: int) -> int:
        """Возвращает день недели первого числа месяца (0=Пн, 6=Вс)"""
        return date(year, month, 1).weekday()

    def build_calendar(self, year: int, month: int) -> InlineKeyboardMarkup:
        """Генерирует календарь для указанного месяца и года"""
        builder = InlineKeyboardBuilder()

        # Заголовок: [ << ] [ Месяц Год ] [ >> ]
        prev_month = month - 1 if month > 1 else 12
        prev_year = year if month > 1 else year - 1
        next_month = month + 1 if month < 12 else 1
        next_year = year if month < 12 else year + 1

        builder.button(
            text="«", callback_data=f"calendar:prev:{prev_year}:{prev_month}"
        )
        builder.button(
            text=f"{CalendarLocale.get_month(month, self.locale)} {year}",
            callback_data="ignore",
        )
        builder.button(
            text="»", callback_data=f"calendar:next:{next_year}:{next_month}"
        )
        builder.adjust(3)

        # Дни недели
        days_header = CalendarLocale.get_days_header(self.locale)
        for day in days_header:
            builder.button(text=day, callback_data="ignore")
        builder.adjust(7)

        # Дни месяца
        days_in_month = self._get_days_in_month(year, month)
        first_weekday = self._get_first_weekday(year, month)

        # Пустые кнопки до первого дня месяца
        for _ in range(first_weekday):
            builder.button(text=" ", callback_data="ignore")

        # Кнопки с днями
        for day in range(1, days_in_month + 1):
            builder.button(
                text=str(day), callback_data=f"calendar:day:{year}:{month}:{day}"
            )

        # Добавляем пустые кнопки в конце, чтобы сетка была 7×6
        total_days = first_weekday + days_in_month
        remaining = 42 - total_days  # 6 недель × 7 дней
        for _ in range(remaining):
            builder.button(text=" ", callback_data="ignore")

        builder.adjust(7)  # 7 кнопок в ряд

        # Кнопка "Отмена"
        builder.row(
            InlineKeyboardButton(text="❌ Отмена", callback_data="calendar:cancel")
        )

        return builder.as_markup()

    def process_selection(self, query: CallbackQuery) -> Optional[date]:
        """Обрабатывает выбор пользователя и возвращает дату или None"""
        data = query.data.split(":")

        if data[1] == "day" and len(data) == 5:
            try:
                year, month, day = int(data[2]), int(data[3]), int(data[4])
                return date(year, month, day)
            except (ValueError, IndexError):
                return None
        return None


# Инициализация бота и диспетчера
from config import BOT_TOKEN

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Экземпляр календаря (русская локализация)
calendar = Calendar(locale=0)


@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Команда /start - показывает календарь на текущий месяц"""
    now = datetime.now()
    markup = calendar.build_calendar(now.year, now.month)
    await message.answer("📅 Выберите дату:", reply_markup=markup)


@dp.callback_query(F.data.startswith("calendar:"))
async def calendar_callback_handler(callback_query: CallbackQuery):
    """Обработчик всех колбэков календаря"""
    data = callback_query.data.split(":")
    action = data[1]

    # Игнорируем пустые кнопки
    if action == "ignore":
        await callback_query.answer()
        return

    # Отмена выбора
    if action == "cancel":
        await callback_query.message.delete()
        await callback_query.answer("❌ Выбор отменён")
        return

    # Навигация по месяцам
    if action in ("prev", "next") and len(data) == 4:
        year, month = int(data[2]), int(data[3])
        markup = calendar.build_calendar(year, month)
        await callback_query.message.edit_reply_markup(reply_markup=markup)
        await callback_query.answer()
        return

    # Выбор дня
    if action == "day" and len(data) == 5:
        selected_date = calendar.process_selection(callback_query)
        if selected_date:
            await callback_query.message.edit_text(
                f"✅ Вы выбрали дату: {selected_date.strftime('%d.%m.%Y')}"
            )
            await callback_query.answer(
                f"Выбрана дата: {selected_date.strftime('%d.%m.%Y')}"
            )
        else:
            await callback_query.answer("❌ Ошибка выбора даты", show_alert=True)
        return

    await callback_query.answer()


async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
