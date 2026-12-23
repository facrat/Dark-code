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
        "DARK CODE · MIND. POWER. INFLUENCE.\n"
        "Автор — FACRAT. 91 страница, PDF, на русском языке.\n"
        "\n"
        "Это система знаний о том, как устроены люди, как возникает влияние и как сохранять внутреннюю силу. «Тёмное» здесь — не секретные трюки, а то, о чём принято молчать: страх отвержения, жажда признания, зависть, тщеславие.\n"
        "\n"
        "Книга сначала показывает человека без прикрас, а потом на этой основе учит наблюдать, говорить, убеждать, держать границы и вести за собой.\n"
        "\n"
        "Три столпа:\n"
        "• MIND — видеть людей и их мотивы без иллюзий и цинизма.\n"
        "• POWER — самообладание, самоуважение, устойчивость к давлению.\n"
        "• INFLUENCE — речь, убеждение, доверие и честное влияние.\n"
        "\n"
        "Для кого: для тех, кто хочет увереннее общаться, спокойнее проходить конфликты и переговоры и лучше понимать себя.",
        reply_markup=back_menu()
    )
    await call.answer()

@dp.callback_query(F.data == "benefits")
async def benefits(call: CallbackQuery):
    await call.message.edit_text(
        "ЧТО ВНУТРИ DARK CODE\n"
        "\n"
        "I. MIND — понимание человека\n"
        "Природа человека, психологические портреты, социальный интеллект.\n"
        "\n"
        "II. POWER — внутренняя сила\n"
        "Владение собой, харизма, первое впечатление.\n"
        "\n"
        "III. INFLUENCE — взаимодействие\n"
        "Общение, язык тела, речь, убеждение, механизмы влияния.\n"
        "\n"
        "IV. Социальная среда\n"
        "Переговоры и конфликты, лидерство, статус, отношения.\n"
        "\n"
        "V. Система FACRAT\n"
        "10 принципов и 9 авторских техник.\n"
        "\n"
        "VI. Практика\n"
        "• 15 разборов ситуаций с примерами диалогов.\n"
        "• 30-дневная программа, 15–30 минут в день.\n"
        "• Готовые фразы для знакомства, защиты границ и ответа на провокации.",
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
