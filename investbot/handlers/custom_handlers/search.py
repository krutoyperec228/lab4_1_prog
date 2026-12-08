"""Поиск и вывод котировок: команды, обычный текст и inline-кнопки."""

from telegram import Update
from telegram.ext import ContextTypes

from ...keyboards.inline import quote_keyboard, results_keyboard
from ...models import Instrument, Quote
from ...texts import SEARCH_PROMPT
from ...utils.callback_data import parse_instrument
from ...utils.dependencies import service
from ...utils.formatters import quote_text


async def show_quote(
    update: Update, context: ContextTypes.DEFAULT_TYPE, quote: Quote
) -> None:
    favorite = await service(context).is_favorite(update.effective_user.id, quote)
    await update.effective_message.reply_text(
        quote_text(quote),
        reply_markup=quote_keyboard(quote.market, quote.ticker, favorite),
    )


async def show_results(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    items: list[Instrument],
) -> None:
    if not items:
        await update.effective_message.reply_text(
            "Ничего не найдено среди акций и индексов. "
            "Попробуйте короткое название, например Сбер. "
            "Бот работает с инструментами Московской биржи. Примеры: /help."
        )
        return
    await update.effective_message.reply_text(
        "Нажмите нужный вариант, чтобы посмотреть котировку:",
        reply_markup=results_keyboard(items),
    )


async def search_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(SEARCH_PROMPT)


async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await search_prompt(update, context)
        return
    await perform_search(update, context, " ".join(context.args))


async def text_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await perform_search(update, context, update.effective_message.text.strip())


async def perform_search(
    update: Update, context: ContextTypes.DEFAULT_TYPE, value: str
) -> None:
    result = await service(context).search(value)
    if isinstance(result, Quote):
        await show_quote(update, context, result)
    else:
        await show_results(update, context, result)


async def quote_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    refresh = query.data.startswith("refresh:")
    prefix = "refresh" if refresh else "quote"
    market, ticker = parse_instrument(query.data, prefix)
    quote = await service(context).quote(
        ticker,
        market,
        refresh=refresh,
    )
    if refresh:
        favorite = await service(context).is_favorite(update.effective_user.id, quote)
        await query.edit_message_text(
            quote_text(quote),
            reply_markup=quote_keyboard(market, ticker, favorite),
        )
    else:
        await show_quote(update, context, quote)
