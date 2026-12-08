"""Приветствие, помощь, неизвестные команды и неподдерживаемые сообщения."""

from telegram import Update
from telegram.ext import ContextTypes

from ...keyboards.reply import MENU
from ...texts import HELP, WELCOME


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(WELCOME, reply_markup=MENU)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(HELP, reply_markup=MENU)


async def unknown_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "Такой команды нет. Отправьте название или тикер, чтобы посмотреть акцию. "
        "Список команд и примеры: /help.",
        reply_markup=MENU,
    )


async def unsupported(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "Я понимаю текст: напишите название компании, например Сбербанк, "
        "или биржевой код(тикер). Фото и голосовые сообщения не распознаются. "
        "Инструкция: /help.",
        reply_markup=MENU,
    )


async def stale_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.callback_query.answer()
    await update.effective_message.reply_text(
        "Эта кнопка из старой версии бота. Отправьте /start и откройте инструмент заново.",
        reply_markup=MENU,
    )
