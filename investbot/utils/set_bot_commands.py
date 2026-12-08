"""Публикация списка доступных команд Telegram."""

from telegram import BotCommand

COMMANDS = [
    ("start", "Открыть главное меню"),
    ("help", "Инструкция и примеры"),
    ("search", "Найти акцию или индекс"),
    ("favorites", "Мои сохранённые инструменты"),
]


async def set_default_commands(application):
    await application.bot.set_my_commands([BotCommand(*item) for item in COMMANDS])
