"""Список избранного и явные действия добавления/удаления."""

from telegram import Update
from telegram.ext import ContextTypes

from ...keyboards.inline import favorites_keyboard, quote_keyboard
from ...utils.callback_data import parse_favorite, parse_instrument
from ...utils.dependencies import service

EMPTY_FAVORITES = (
    "Вы ещё ничего не сохранили. Отправьте SBER, откройте карточку и нажмите "
    "«Добавить в избранное». В следующий раз акция будет доступна здесь."
)
FAVORITES_TITLE = (
    "ИЗБРАННОЕ\nНажмите код для просмотра котировки или «Убрать» для удаления."
)


async def show(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    items = await service(context).favorites(update.effective_user.id)
    await update.effective_message.reply_text(
        FAVORITES_TITLE if items else EMPTY_FAVORITES,
        reply_markup=favorites_keyboard(items) if items else None,
    )


async def favorite_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    market, ticker, enabled = parse_favorite(query.data)
    await service(context).set_favorite(
        update.effective_user.id, market, ticker, enabled
    )
    await query.edit_message_reply_markup(
        reply_markup=quote_keyboard(market, ticker, enabled)
    )


async def remove_from_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    market, ticker = parse_instrument(query.data, "remove")
    await service(context).set_favorite(update.effective_user.id, market, ticker, False)
    items = await service(context).favorites(update.effective_user.id)
    await query.edit_message_text(
        FAVORITES_TITLE if items else EMPTY_FAVORITES,
        reply_markup=favorites_keyboard(items) if items else None,
    )
