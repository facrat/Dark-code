import asyncio
import logging
import os
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message, CallbackQuery, LabeledPrice, PreCheckoutQuery,
    InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
)
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "@FACRATIZM")
BOOK_PATH = Path(__file__).with_name("DARK_CODE.pdf")
PRICE_STARS = 1000
CURRENCY = "XTR"

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing. Add it to the .env file.")
if not BOOK_PATH.exists():
    raise FileNotFoundError(f"Book PDF not found: {BOOK_PATH}")

bot = Bot(TOKEN)
dp = Dispatcher()

def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="О книге", callback_data="about")],
        [InlineKeyboardButton(text="Что внутри", callback_data="benefits")],
        [InlineKeyboardButton(text=f"Купить за {PRICE_STARS} ⭐", callback_data="buy")],
        [InlineKeyboardButton(text="Поддержка", callback_data="support")],
    ])

def back_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="← Главное меню", callback_data="home")]
    ])

@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "DARK CODE\n"
        "MIND. POWER. INFLUENCE.\n\n"
        "Практическое руководство FACRAT по психологии общения, "
        "самоконтролю и ответственному влиянию.\n\n"
        "Изучи систему. Развивай ясность мышления. Действуй осознанно.",
        reply_markup=main_menu()
    )

@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(f"По вопросам покупки и доступа: {SUPPORT_USERNAME}")

@dp.callback_query(F.data == "home")
async def home(call: CallbackQuery):
    await call.message.edit_text(
        "DARK CODE\nMIND. POWER. INFLUENCE.\n\n"
        "Практическое руководство FACRAT по психологии общения, "
        "самоконтролю и ответственному влиянию.",
        reply_markup=main_menu()
    )
    await call.answer()

@dp.callback_query(F.data == "about")
async def about(call: CallbackQuery):
    await call.message.edit_text(
        "DARK CODE — практическое руководство по развитию социального "
        "интеллекта, уверенности, коммуникации и ответственного влияния.\n\n"
        "Книга помогает точнее понимать социальные ситуации, сохранять "
        "устойчивость и выбирать зрелые способы взаимодействия.\n\n"
        "Три опоры системы:\n"
        "• MIND — понимать людей и контекст.\n"
        "• POWER — управлять собой и сохранять достоинство.\n"
        "• INFLUENCE — ясно общаться, убеждать и договариваться.",
        reply_markup=back_menu()
    )
    await call.answer()

@dp.callback_query(F.data == "benefits")
async def benefits(call: CallbackQuery):
    await call.message.edit_text(
        "ЧТО ВНУТРИ DARK CODE\n\n"
        "• Психология человеческой природы и мотивов.\n"
        "• Первое впечатление и самопрезентация.\n"
        "• Эмоциональный интеллект и самоконтроль.\n"
        "• Уверенность и личные границы.\n"
        "• Искусство общения и убеждения.\n"
        "• Переговоры и конфликты.\n"
        "• Психология лидерства и социального статуса.\n"
        "• Практические сценарии и 30-дневная система развития.\n\n"
        "В книге есть упражнения для переноса идей в реальные ситуации.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"Получить книгу · {PRICE_STARS} ⭐", callback_data="buy")],
            [InlineKeyboardButton(text="← Главное меню", callback_data="home")]
        ])
    )
    await call.answer()

@dp.callback_query(F.data == "support")
async def support(call: CallbackQuery):
    await call.message.edit_text(
        f"Поддержка и вопросы по заказу: {SUPPORT_USERNAME}",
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
async def pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)

@dp.message(F.successful_payment)
async def successful_payment(message: Message):
    payment = message.successful_payment
    if payment.currency != CURRENCY or payment.total_amount != PRICE_STARS:
        logging.warning("Unexpected payment: currency=%s amount=%s",
                        payment.currency, payment.total_amount)
        await message.answer("Платёж получен. Напишите в поддержку для проверки заказа.")
        return

    await message.answer(
        "Оплата подтверждена. Спасибо за покупку DARK CODE.\n"
        "Отправляю вашу электронную книгу."
    )
    await message.answer_document(
        FSInputFile(BOOK_PATH),
        caption="DARK CODE · FACRAT\nMIND. POWER. INFLUENCE."
    )

async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
