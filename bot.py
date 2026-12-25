import asyncio
import logging
import os
import sqlite3
import zipfile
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
BASE_DIR = Path(__file__).resolve().parent
TOKEN = os.getenv("BOT_TOKEN", "").strip()
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "@falcels").strip()
ADMIN_IDS = {int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip().isdigit()}
PRICE_STARS = 1000
CURRENCY = "XTR"
PROMO_CODE = "100g"
BOOK_PATH = BASE_DIR / "DARK_CODE.pdf"
ASSETS_DIR = BASE_DIR / "assets"
ASSETS_ARCHIVE = BASE_DIR / "visual_assets.zip"
if not ASSETS_DIR.exists() and ASSETS_ARCHIVE.exists():
    with zipfile.ZipFile(ASSETS_ARCHIVE) as archive:
        archive.extractall(ASSETS_DIR)
DB_PATH = Path(os.getenv("DATABASE_PATH", str(BASE_DIR / "dark_code.sqlite3")))

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing. Add it to Railway Variables.")
if not BOOK_PATH.exists():
    raise FileNotFoundError(f"DARK_CODE.pdf not found: {BOOK_PATH}")

bot = Bot(TOKEN)
dp = Dispatcher()


def db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
            joined_at TEXT, referred_by INTEGER)""")
        con.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            charge_id TEXT UNIQUE NOT NULL, currency TEXT NOT NULL,
            amount INTEGER NOT NULL, paid_at TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS promo_activations (
            user_id INTEGER PRIMARY KEY, code TEXT NOT NULL, activated_at TEXT NOT NULL)""")


def register_user(user, referrer_id=None):
    if referrer_id == user.id:
        referrer_id = None
    with db() as con:
        exists = con.execute("SELECT 1 FROM users WHERE user_id=?", (user.id,)).fetchone()
        if exists:
            con.execute("UPDATE users SET username=?, first_name=? WHERE user_id=?",
                        (user.username, user.first_name, user.id))
        else:
            valid_ref = None
            if referrer_id and con.execute("SELECT 1 FROM users WHERE user_id=?", (referrer_id,)).fetchone():
                valid_ref = referrer_id
            con.execute("INSERT INTO users VALUES(?,?,?,?,?)", (
                user.id, user.username, user.first_name,
                datetime.now(timezone.utc).isoformat(), valid_ref))


def has_paid(user_id):
    with db() as con:
        return con.execute("SELECT 1 FROM orders WHERE user_id=? LIMIT 1", (user_id,)).fetchone() is not None


def has_promo(user_id):
    with db() as con:
        return con.execute("SELECT 1 FROM promo_activations WHERE user_id=? LIMIT 1", (user_id,)).fetchone() is not None


def has_access(user_id):
    return has_paid(user_id) or has_promo(user_id)


def activate_promo(user_id):
    with db() as con:
        con.execute("INSERT OR IGNORE INTO promo_activations VALUES(?,?,?)",
                    (user_id, PROMO_CODE, datetime.now(timezone.utc).isoformat()))


def save_payment(message):
    p = message.successful_payment
    with db() as con:
        con.execute("INSERT OR IGNORE INTO orders(user_id,charge_id,currency,amount,paid_at) VALUES(?,?,?,?,?)",
                    (message.from_user.id, p.telegram_payment_charge_id, p.currency,
                     p.total_amount, datetime.now(timezone.utc).isoformat()))


def menu(*rows):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=label, callback_data=data) for label, data in row]
        for row in rows
    ])


def main_menu():
    return menu(
        [("О DARK CODE", "about"), ("Содержание", "contents")],
        [("Ознакомительный фрагмент", "preview")],
        [(f"Купить книгу · {PRICE_STARS} ⭐", "buy")],
        [("Личный кабинет", "mybook"), ("Промокод", "promo")],
        [("Статистика", "my_stats"), ("Пригласить друга", "referral")],
        [("О проекте", "project"), ("Блог", "blog")],
        [("Поддержка", "faq"), ("Настройки", "settings")]
    )


def back_menu():
    return menu([("← Главное меню", "home")])


def purchase_menu():
    return menu([(f"Оплатить · {PRICE_STARS} ⭐", "buy")], [("← Главное меню", "home")])


def image_path(name):
    path = ASSETS_DIR / f"{name}.jpg"
    return path if path.exists() else None


async def send_screen(target, image_name, caption, keyboard=None):
    """Send a section as a photo + caption + real Telegram inline controls."""
    path = image_path(image_name)
    if path:
        await target.answer_photo(FSInputFile(path), caption=caption, reply_markup=keyboard)
    else:
        await target.answer(caption, reply_markup=keyboard)


async def home_screen(target):
    await send_screen(
        target, "home",
        "DARK CODE\nMIND. POWER. INFLUENCE.\n\n"
        "Практическое руководство FACRAT о психологии общения, самообладании,"
        " уверенности и ответственном влиянии.\n\n"
        "Изучи книгу, посмотри фрагмент и выбери, когда будешь готов.",
        main_menu()
    )


@dp.message(CommandStart())
async def start(message: Message):
    referrer_id = None
    if message.text and len(message.text.split(maxsplit=1)) > 1:
        arg = message.text.split(maxsplit=1)[1]
        if arg.startswith("ref_") and arg[4:].isdigit():
            referrer_id = int(arg[4:])
    register_user(message.from_user, referrer_id)
    await home_screen(message)


@dp.callback_query(F.data == "home")
async def home(call: CallbackQuery):
    await call.answer()
    await home_screen(call.message)


@dp.callback_query(F.data == "about")
async def about(call: CallbackQuery):
    await call.answer()
    await send_screen(call.message, "home",
        "DARK CODE · MIND. POWER. INFLUENCE.\n\n"
        "Авторский проект FACRAT. Руководство о том, как понимать социальные ситуации,"
        " сохранять самообладание, выстраивать границы, общаться и убеждать без обмана и давления.\n\n"
        "MIND — понимание человека и контекста.\n"
        "POWER — внутренняя устойчивость и управление собой.\n"
        "INFLUENCE — речь, доверие, переговоры и ответственное влияние.", back_menu())


@dp.callback_query(F.data == "contents")
async def contents(call: CallbackQuery):
    await call.answer()
    await send_screen(call.message, "preview",
        "СОДЕРЖАНИЕ DARK CODE\n\n"
        "01. THE DARK CODE — введение в систему\n02. HUMAN NATURE — природа человека\n"
        "03. SOCIAL INTELLIGENCE — социальный интеллект\n04. SELF-CONTROL — управление собой\n"
        "05. CONFIDENCE — внутренняя уверенность\n06. CHARISMA — харизма и первое впечатление\n"
        "07. PERSONAL BOUNDARIES — личные границы\n08. ART OF COMMUNICATION — искусство общения\n"
        "09. NONVERBAL COMMUNICATION — язык тела\n10. RHETORIC AND SPEECH — сила речи\n"
        "11. PERSUASION — психология убеждения\n12. PSYCHOLOGICAL INFLUENCE — механизмы влияния\n"
        "13. NEGOTIATION AND CONFLICTS — переговоры и конфликты\n14. LEADERSHIP — психология лидера\n"
        "15. SOCIAL STATUS — социальный статус\n16. PERSONAL RELATIONSHIPS — отношения\n"
        "17–22. Практические сценарии, система FACRAT и 30-дневная программа.\n\nФормат: PDF.", purchase_menu())


@dp.callback_query(F.data == "preview")
async def preview(call: CallbackQuery):
    await call.answer()
    await send_screen(call.message, "preview",
        "ОЗНАКОМИТЕЛЬНЫЙ ФРАГМЕНТ\n\n"
        "«Сила влияния начинается не с контроля над другим человеком,"
        " а с точности собственного восприятия и управления собой».\n\n"
        "Три шага системы:\n1. Наблюдай: отделяй факты от догадок.\n"
        "2. Осознавай: замечай собственные эмоции и мотивы.\n"
        "3. Действуй: выбирай ясную коммуникацию и уважай границы.\n\n"
        "Это ознакомительный текст. Полная система доступна в книге.", purchase_menu())


@dp.callback_query(F.data == "buy")
async def buy(call: CallbackQuery):
    await call.answer()
    await send_screen(call.message, "purchase",
        f"DARK CODE · ПОЛНАЯ ВЕРСИЯ\n\nЭлектронная книга FACRAT в формате PDF.\nСтоимость: {PRICE_STARS} ⭐ Telegram Stars.\n\n"
        "После успешной оплаты бот автоматически отправит файл. Сохрани его на своём устройстве.", purchase_menu())
    await bot.send_invoice(
        chat_id=call.from_user.id, title="DARK CODE — электронная книга",
        description="Практическое руководство FACRAT в формате PDF.",
        payload=f"dark_code_pdf:{call.from_user.id}", currency=CURRENCY,
        prices=[LabeledPrice(label="DARK CODE PDF", amount=PRICE_STARS)], provider_token="")


@dp.callback_query(F.data == "mybook")
async def mybook_callback(call: CallbackQuery):
    await call.answer()
    if has_access(call.from_user.id):
        await send_screen(call.message, "account", "ЛИЧНЫЙ КАБИНЕТ\n\nДоступ к DARK CODE открыт. Отправляю твою книгу повторно.", back_menu())
        await call.message.answer_document(FSInputFile(BOOK_PATH), caption="DARK CODE · FACRAT\nMIND. POWER. INFLUENCE.")
    else:
        await send_screen(call.message, "account", "ЛИЧНЫЙ КАБИНЕТ\n\nПока покупок нет. После оплаты здесь можно будет повторно получить PDF.", purchase_menu())


@dp.callback_query(F.data == "promo")
async def promo(call: CallbackQuery):
    await call.answer()
    await send_screen(call.message, "promo", "ПРОМОКОД\n\nОтправь промокод сообщением в этот чат, чтобы получить доступ к DARK CODE.", back_menu())


@dp.callback_query(F.data == "my_stats")
async def my_stats(call: CallbackQuery):
    await call.answer()
    with db() as con:
        invited = con.execute("SELECT COUNT(*) n FROM users WHERE referred_by=?", (call.from_user.id,)).fetchone()["n"]
        bought = has_paid(call.from_user.id)
    if bought:
        status = "DARK CODE приобретён"
    elif has_promo(call.from_user.id):
        status = "доступ открыт по промокоду"
    else:
        status = "покупок пока нет"
    await send_screen(call.message, "stats",
        "ТВОЯ СТАТИСТИКА\n\n"
        f"Приглашено пользователей: {invited}\n"
        f"Статус покупки: {status}\n\n"
        "Подробная статистика продаж доступна администратору через /stats.", back_menu())


@dp.callback_query(F.data == "referral")
async def referral(call: CallbackQuery):
    await call.answer()
    me = await bot.get_me()
    link = f"https://t.me/{me.username}?start=ref_{call.from_user.id}"
    with db() as con:
        count = con.execute("SELECT COUNT(*) n FROM users WHERE referred_by=?", (call.from_user.id,)).fetchone()["n"]
    await send_screen(call.message, "referral",
        "РЕФЕРАЛЬНАЯ ПРОГРАММА\n\nПоделись DARK CODE с теми, кому интересны психология общения и развитие социального интеллекта.\n\n"
        f"Твоя ссылка:\n{link}\n\nРегистраций по ссылке: {count}\n"
        "Система фиксирует новых пользователей, впервые запустивших бота.", back_menu())


@dp.callback_query(F.data == "faq")
async def faq(call: CallbackQuery):
    await call.answer()
    await send_screen(call.message, "support",
        "ПОДДЕРЖКА И FAQ\n\nКак получить книгу? После успешной оплаты бот автоматически отправит PDF.\n\n"
        "Валюта оплаты: Telegram Stars — 1000 ⭐.\n\nЕсли файл потерялся, нажми «Личный кабинет» или отправь /mybook.\n\n"
        f"Поддержка: {SUPPORT_USERNAME}", back_menu())


@dp.callback_query(F.data == "project")
async def project(call: CallbackQuery):
    await call.answer()
    await send_screen(call.message, "project",
        "FACRATIZM\n\nФилософия. Бренд. Стиль.\n\nDARK CODE — образовательный продукт о понимании людей, внутренней устойчивости и ответственном влиянии.", back_menu())


@dp.callback_query(F.data == "blog")
async def blog(call: CallbackQuery):
    await call.answer()
    await send_screen(call.message, "blog",
        "БЛОГ FACRAT\n\nЗдесь будут публиковаться заметки о психологии общения, аналитике, дисциплине и практическом применении идей DARK CODE.\n\nРаздел подготовлен; публикации можно добавить через следующие обновления.", back_menu())


@dp.callback_query(F.data == "settings")
async def settings(call: CallbackQuery):
    await call.answer()
    await send_screen(call.message, "settings",
        "НАСТРОЙКИ\n\nЯзык: русский\nУведомления: только сервисные сообщения и ответы на действия пользователя.\n\nДля помощи используй раздел «Поддержка».", back_menu())


@dp.message(Command("help"))
async def help_cmd(message: Message):
    register_user(message.from_user)
    await message.answer(f"Поддержка: {SUPPORT_USERNAME}\n/mybook — повторно получить купленную книгу.")


@dp.message(Command("mybook"))
async def mybook_cmd(message: Message):
    register_user(message.from_user)
    if has_access(message.from_user.id):
        await message.answer_document(FSInputFile(BOOK_PATH), caption="DARK CODE · FACRAT\nMIND. POWER. INFLUENCE.")
    else:
        await send_screen(message, "purchase", "Покупка пока не найдена. Получить книгу можно после оплаты.", purchase_menu())


@dp.message(F.text.strip().lower() == PROMO_CODE)
async def redeem_promo(message: Message):
    register_user(message.from_user)
    activate_promo(message.from_user.id)
    await message.answer("Промокод принят. Доступ к DARK CODE открыт.\nПовторная выдача доступна через /mybook.")
    await message.answer_document(FSInputFile(BOOK_PATH), caption="DARK CODE · FACRAT\nMIND. POWER. INFLUENCE.")


@dp.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    if query.currency != CURRENCY or query.total_amount != PRICE_STARS:
        await query.answer(ok=False, error_message="Не удалось проверить сумму заказа. Попробуйте ещё раз.")
    else:
        await query.answer(ok=True)


@dp.message(F.successful_payment)
async def successful_payment(message: Message):
    p = message.successful_payment
    if p.currency != CURRENCY or p.total_amount != PRICE_STARS:
        logging.warning("Unexpected payment currency=%s amount=%s", p.currency, p.total_amount)
        await message.answer(f"Платёж получен, но требуется проверка. Напиши: {SUPPORT_USERNAME}")
        return
    save_payment(message)
    await message.answer("Оплата подтверждена. Спасибо за покупку DARK CODE.\nПовторная выдача доступна через /mybook.")
    await message.answer_document(FSInputFile(BOOK_PATH), caption="DARK CODE · FACRAT\nMIND. POWER. INFLUENCE.")


def is_admin(user_id):
    return user_id in ADMIN_IDS


@dp.message(Command("stats"))
async def stats(message: Message):
    if not is_admin(message.from_user.id):
        return
    with db() as con:
        users = con.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
        orders = con.execute("SELECT COUNT(*) n FROM orders").fetchone()["n"]
        revenue = con.execute("SELECT COALESCE(SUM(amount),0) n FROM orders WHERE currency='XTR'").fetchone()["n"]
        buyers = con.execute("SELECT COUNT(DISTINCT user_id) n FROM orders").fetchone()["n"]
        promos = con.execute("SELECT COUNT(*) n FROM promo_activations").fetchone()["n"]
    await message.answer(f"DARK CODE · ADMIN STATS\n\nПользователей: {users}\nПокупателей: {buyers}\nЗаказов: {orders}\nПолучено: {revenue} ⭐\nАктиваций промокода: {promos}")


@dp.message(Command("broadcast"))
async def broadcast(message: Message):
    if not is_admin(message.from_user.id):
        return
    text = message.text.partition(" ")[2].strip()
    if not text:
        await message.answer("Использование: /broadcast текст сообщения")
        return
    with db() as con:
        ids = [r["user_id"] for r in con.execute("SELECT user_id FROM users").fetchall()]
    sent = failed = 0
    for uid in ids:
        try:
            await bot.send_message(uid, text)
            sent += 1
            await asyncio.sleep(0.05)
        except Exception:
            failed += 1
    await message.answer(f"Рассылка завершена.\nДоставлено: {sent}\nНе доставлено: {failed}")


async def main():
    logging.basicConfig(level=logging.INFO)
    init_db()
    logging.info("DARK CODE 2.1 visual bot started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
