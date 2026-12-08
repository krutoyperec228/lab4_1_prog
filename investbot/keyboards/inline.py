"""Inline-клавиатуры результатов, карточек и избранного."""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from ..models import Instrument, Market


def quote_keyboard(market: Market, ticker: str, favorite: bool) -> InlineKeyboardMarkup:
    action = "remove" if favorite else "add"
    label = "Убрать из избранного" if favorite else "Добавить в избранное"
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "Обновить", callback_data=f"refresh:{market}:{ticker}"
                )
            ],
            [
                InlineKeyboardButton(
                    label, callback_data=f"fav:{action}:{market}:{ticker}"
                )
            ],
        ]
    )


def results_keyboard(items: list[Instrument]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    f"{item.ticker} — {item.name[:60]}",
                    callback_data=f"quote:{item.market}:{item.ticker}",
                )
            ]
            for item in items
        ]
    )


def favorites_keyboard(items: list[Instrument]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    f"{item.ticker} ({'акция' if item.market == Market.SHARES else 'индекс'})",
                    callback_data=f"quote:{item.market}:{item.ticker}",
                ),
                InlineKeyboardButton(
                    "Убрать", callback_data=f"remove:{item.market}:{item.ticker}"
                ),
            ]
            for item in items
        ]
    )
