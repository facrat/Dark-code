import asyncio
import logging
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message, CallbackQuery, LabeledPrice, PreCheckoutQuery,
    InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
)
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN", "").strip()
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "@FACRATIZM").strip()
ADMIN_IDS = {
    int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",")
    if x.strip().isdigit()
}
PRICE_STARS = 1000
CURRENCY = "XTR"
BOOK_PATH = Path(__file__).with_name("DARK_CODE.pdf")
DB_PATH = Path(os.getenv("DATABASE_PATH", "dark_code.sqlite3"))

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing. Add it to Railway Variables.")
if not BOOK_PATH.exists():
    raise FileNotFoundError(
        f"DARK_CODE.pdf not found next to bot.py. Current path: {BOOK_PATH}"
    )

bot = Bot(TOKEN)
dp = Dispatcher()


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                joined_at TEXT,
                referred_by INTEGER
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                charge_id TEXT UNIQUE NOT NULL,
                currency TEXT NOT NULL,
                amount INTEGER NOT NULL,
                paid_at TEXT NOT NULL
            )
        """)


def register_user(user, referrer_id=None):
    if referrer_id == user.id:
        referrer_id = None
    with db() as con:
        existing = con.execute(
            "SELECT user_id FROM users WHERE user_id = ?", (user.id,)
        ).fetchone()
        if existing:
            con.execute(
                "UPDATE users SET username=?, first_name=? WHERE user_id=?",
                (user.username, user.first_name, user.id)
            )
        else:
            valid_referrer = None
            if referrer_id:
                found = con.execute(
                    "SELECT user_id FROM users WHERE user_id=?",
                    (referrer_id,)
                ).fetchone()
                if found:
                    valid_referrer = referrer_id
            con.execute("""
                INSERT INTO users(user_id, username, first_name, joined_at, referred_by)
                VALUES(?,?,?,?,?)
            """, (
                user.id, user.username, user.first_name,
                datetime.now(timezone.utc).isoformat(), valid_referrer
            ))


def has_paid(user_id):
    with db() as con:
        return con.execute(
            "SELECT 1 FROM orders WHERE user_id=? LIMIT 1", (user_id,)
        ).fetchone() is not None


def save_payment(message: Message):
    p = message.successful_payment
    with db() as con:
        con.execute("""
            INSERT OR IGNORE INTO orders(user_id, charge_id, currency, amount, paid_at)
            VALUES(?,?,?,?,?)
        """, (
            message.from_user.id, p.telegram_payment_charge_id,
            p.currency, p.total_amount, datetime.now(timezone.utc).isoformat()
        ))


def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="О DARK CODE", callback_data="about"),
         InlineKeyboardButton(text="Содержание", callback_data="contents")],
        [InlineKeyboardButton(text="Посмотреть фрагмент", callback_data="preview")],
        [InlineKeyboardButton(text=f"Получить книгу · {PRICE_STARS} ⭐", callback_data="buy")],
        [InlineKeyboardButton(text="Моя покупка", callback_data="mybook"),
         InlineKeyboardButton(text="Пригласить друга", callback_data="referral")],
        [InlineKeyboardButton(text="FAQ и поддержка", callback_data="faq")]
    ])


def back_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="← Главное меню", callback_data="home")]
    ])


def purchase_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"Оплатить · {PRICE_STARS} ⭐", callback_data="buy")],
        [InlineKeyboardButton(text="← Назад", callback_data="home")]
    ])


async def show_home(target, edit=False):
    text = (
        "DARK CODE\n"
        "MIND. POWER. INFLUENCE.\n\n"
        "Практическая система FACRAT о психологии общения, "
        "самоконтроле и ответственном влиянии.\n\n"
        "Изучи содержание, посмотри фрагмент и выбери, когда будешь готов."
    )
    if edit:
        await target.edit_text(text, reply_markup=main_menu())
    else:
        await target.answer(text, reply_markup=main_menu())


@dp.message(CommandStart())
async def start(message: Message):
    referrer_id = None
    if message.text and len(message.text.split(maxsplit=1)) > 1:
        arg = message.text.split(maxsplit=1)[1]
        if arg.startswith("ref_") and arg[4:].isdigit():
            referrer_id = int(arg[4:])
    register_user(message.from_user, referrer_id)
    await show_home(message)


@dp.message(Command("help"))
async def help_cmd(message: Message):
    register_user(message.from_user)
    await message.answer(
        f"Поддержка по заказам: {SUPPORT_USERNAME}\n"
        "Команда /mybook — повторно получить купленную книгу."
    )


@dp.message(Command("mybook"))
async def mybook_cmd(message: Message):
    register_user(message.from_user)
    if has_paid(message.from_user.id):
        await message.answer_document(
            FSInputFile(BOOK_PATH),
            caption="DARK CODE · FACRAT\nMIND. POWER. INFLUENCE."
        )
    else:
        await message.answer(
            "Покупка пока не найдена. Получить книгу можно после оплаты.",
            reply_markup=purchase_menu()
        )


@dp.callback_query(F.data == "home")
async def home(call: CallbackQuery):
    await show_home(call.message, edit=True)
    await call.answer()


@dp.callback_query(F.data == "about")
async def about(call: CallbackQuery):
    await call.message.edit_text(
        "DARK CODE · MIND. POWER. INFLUENCE.\n\n"
        "Авторский проект FACRAT. Практическое руководство о том, "
        "как понимать социальные ситуации, сохранять самообладание, "
        "выстраивать границы, общаться и убеждать без обмана и давления.\n\n"
        "MIND — понимание человека и контекста.\n"
        "POWER — внутренняя устойчивость и управление собой.\n"
        "INFLUENCE — речь, доверие, переговоры и ответственное влияние.",
        reply_markup=back_menu()
    )
    await call.answer()


@dp.callback_query(F.data == "contents")
async def contents(call: CallbackQuery):
    await call.message.edit_text(
        "СОДЕРЖАНИЕ DARK CODE\n\n"
        "01. THE DARK CODE — введение в систему\n"
        "02. HUMAN NATURE — природа человека\n"
        "03. SOCIAL INTELLIGENCE — социальный интеллект\n"
        "04. SELF-CONTROL — управление собой\n"
        "05. CONFIDENCE — внутренняя уверенность\n"
        "06. CHARISMA — харизма и первое впечатление\n"
        "07. PERSONAL BOUNDARIES — личные границы\n"
        "08. ART OF COMMUNICATION — искусство общения\n"
        "09. NONVERBAL COMMUNICATION — язык тела\n"
        "10. RHETORIC AND SPEECH — сила речи\n"
        "11. PERSUASION — психология убеждения\n"
        "12. PSYCHOLOGICAL INFLUENCE — механизмы влияния\n"
        "13. NEGOTIATION AND CONFLICTS — переговоры и конфликты\n"
        "14. LEADERSHIP — психология лидера\n"
        "15. SOCIAL STATUS — социальный статус\n"
        "16. PERSONAL RELATIONSHIPS — отношения\n"
        "17–22. Система FACRAT, практические сценарии и 30-дневная программа.\n\n"
        "Формат: PDF.",
        reply_markup=purchase_menu()
    )
    await call.answer()


@dp.callback_query(F.data == "preview")
async def preview(call: CallbackQuery):
    await call.message.edit_text(
        "ФРАГМЕНТ DARK CODE\n\n"
        "«Сила влияния начинается не с контроля над другим человеком, "
        "а с точности собственного восприятия и управления собой».\n\n"
        "В основе системы — три шага:\n"
        "1. Наблюдай: отделяй факты от догадок.\n"
        "2. Осознавай: замечай собственные эмоции и мотивы.\n"
        "3. Действуй: выбирай ясную коммуникацию и уважай границы.\n\n"
        "Это ознакомительный фрагмент. Полная система доступна в книге.",
        reply_markup=purchase_menu()
    )
    await call.answer()


@dp.callback_query(F.data == "faq")
async def faq(call: CallbackQuery):
    await call.message.edit_text(
        "FAQ И ПОДДЕРЖКА\n\n"
        "Как получить книгу?\n"
        "После успешной оплаты бот автоматически отправит PDF.\n\n"
        "В какой валюте оплата?\n"
        "В Telegram Stars — 1000 ⭐.\n\n"
        "Что делать, если файл потерялся?\n"
        "Нажми «Моя покупка» или отправь /mybook.\n\n"
        "Не проходит оплата или не пришёл файл?\n"
        f"Напиши в поддержку: {SUPPORT_USERNAME}",
        reply_markup=back_menu()
    )
    await call.answer()


@dp.callback_query(F.data == "mybook")
async def mybook_callback(call: CallbackQuery):
    if has_paid(call.from_user.id):
        await call.message.answer_document(
            FSInputFile(BOOK_PATH),
            caption="Твоя книга DARK CODE · FACRAT."
        )
        await call.answer("Покупка найдена.")
    else:
        await call.answer("Покупка пока не найдена.", show_alert=True)
        await call.message.answer(
            "После оплаты здесь будет доступна повторная отправка PDF.",
            reply_markup=purchase_menu()
        )


@dp.callback_query(F.data == "referral")
async def referral(call: CallbackQuery):
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=ref_{call.from_user.id}"
    with db() as con:
        count = con.execute(
            "SELECT COUNT(*) AS n FROM users WHERE referred_by=?",
            (call.from_user.id,)
        ).fetchone()["n"]
    await call.message.edit_text(
        "ПРИГЛАСИТЕЛЬНАЯ ССЫЛКА\n\n"
        "Поделись DARK CODE с теми, кому интересны психология общения, "
        "самообладание и развитие социального интеллекта.\n\n"
        f"Твоя ссылка:\n{link}\n\n"
        f"Переходов с регистрацией: {count}\n"
        "Ссылка учитывает новых пользователей, впервые запустивших бота.",
        reply_markup=back_menu()
    )
    await call.answer()


@dp.callback_query(F.data == "buy")
async def buy(call: CallbackQuery):
    await call.answer()
    await bot.send_invoice(
        chat_id=call.from_user.id,
        title="DARK CODE — электронная книга",
        description="Практическое руководство FACRAT в формате PDF.",
        payload=f"dark_code_pdf:{call.from_user.id}",
        currency=CURRENCY,
        prices=[LabeledPrice(label="DARK CODE PDF", amount=PRICE_STARS)],
        provider_token=""
    )


@dp.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    if query.currency != CURRENCY or query.total_amount != PRICE_STARS:
        await query.answer(
            ok=False,
            error_message="Не удалось проверить сумму заказа. Попробуйте ещё раз."
        )
        return
    await query.answer(ok=True)


@dp.message(F.successful_payment)
async def successful_payment(message: Message):
    payment = message.successful_payment
    if payment.currency != CURRENCY or payment.total_amount != PRICE_STARS:
        logging.warning(
            "Unexpected payment: currency=%s amount=%s",
            payment.currency, payment.total_amount
        )
        await message.answer(
            f"Платёж получен, но требуется проверка. Напишите: {SUPPORT_USERNAME}"
        )
        return

    save_payment(message)
    await message.answer(
        "Оплата подтверждена. Спасибо за покупку DARK CODE.\n"
        "Сохрани файл — повторно получить его можно через /mybook."
    )
    await message.answer_document(
        FSInputFile(BOOK_PATH),
        caption="DARK CODE · FACRAT\nMIND. POWER. INFLUENCE."
    )


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


@dp.message(Command("stats"))
async def stats(message: Message):
    if not is_admin(message.from_user.id):
        return
    with db() as con:
        users = con.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        orders = con.execute("SELECT COUNT(*) n FROM orders").fetchone()["n"]
        revenue = con.execute(
            "SELECT COALESCE(SUM(amount),0) n FROM orders WHERE currency='XTR'"
        ).fetchone()["n"]
        buyers = con.execute(
            "SELECT COUNT(DISTINCT user_id) n FROM orders"
        ).fetchone()["n"]
    await message.answer(
        "DARK CODE · ADMIN STATS\n\n"
        f"Пользователей: {users}\n"
        f"Покупателей: {buyers}\n"
        f"Оплаченных заказов: {orders}\n"
        f"Получено: {revenue} ⭐"
    )


@dp.message(Command("broadcast"))
async def broadcast(message: Message):
    if not is_admin(message.from_user.id):
        return
    text = message.text.partition(" ")[2].strip()
    if not text:
        await message.answer("Использование: /broadcast текст сообщения")
        return
    with db() as con:
        ids = [row["user_id"] for row in con.execute(
            "SELECT user_id FROM users"
        ).fetchall()]
    sent = 0
    failed = 0
    for user_id in ids:
        try:
            await bot.send_message(user_id, text)
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            failed += 1
    await message.answer(
        f"Рассылка завершена.\nДоставлено: {sent}\nНе доставлено: {failed}"
    )


async def main():
    logging.basicConfig(level=logging.INFO)
    init_db()
    logging.info("DARK CODE 2.0 bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
