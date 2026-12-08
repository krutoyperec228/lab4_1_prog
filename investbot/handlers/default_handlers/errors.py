"""Единая граница обработки ошибок; секреты не попадают в сообщения и журнал."""

import logging
import sqlite3

from telegram import Update
from telegram.error import BadRequest, TelegramError
from telegram.ext import ContextTypes

from ...api.moex import ApiError
from ...models import UserInputError

logger = logging.getLogger(__name__)


async def handle_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    exc = context.error
    if isinstance(exc, BadRequest) and "message is not modified" in str(exc).lower():
        return
    if isinstance(exc, (ApiError, UserInputError)):
        message = str(exc)
    elif isinstance(exc, sqlite3.Error):
        message = (
            "Не удалось прочитать или сохранить избранное. Повторите запрос позже."
        )
    else:
        # Только тип: в строке сетевого исключения может оказаться токен Telegram.
        logger.error("Ошибка обработчика: %s", type(exc).__name__)
        message = "Не удалось выполнить запрос. Повторите позже или откройте /help."
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(message)
        except TelegramError:
            logger.error("Не удалось доставить сообщение об ошибке")
