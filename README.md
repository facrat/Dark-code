# DARK CODE 2.1 — Visual Telegram Bot

## Что подключено
- Иллюстрированный главный экран и тематические экраны разделов.
- О книге, содержание, ознакомительный текст, покупка за 1000 Telegram Stars.
- Личный кабинет с повторной выдачей PDF после покупки.
- Промокод `100g`: отправленный боту, бесплатно открывает доступ к PDF (без лимита активаций).
- Пользовательская статистика, реферальные ссылки и учёт регистраций.
- Поддержка, FACRATIZM, блог (экран подготовлен), настройки.
- Админ-команды /stats и /broadcast текст.

## Структура
- bot.py
- requirements.txt
- DARK_CODE.pdf
- assets/*.jpg — иллюстрации для экранов

## Railway
Variables: BOT_TOKEN (только новый токен от @BotFather), SUPPORT_USERNAME, ADMIN_IDS.
Для сохранения SQLite между перезапусками создай Railway Volume и установи DATABASE_PATH=/data/dark_code.sqlite3 (mount path /data).
Start command: `python bot.py`

## Важно
Цифровой PDF внутри Telegram продаётся через Telegram Stars (XTR). Не загружай токен в GitHub. Старый токен, ранее отправленный в чат, нужно отозвать через @BotFather.
