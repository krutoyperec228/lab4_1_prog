"""Модели предметной области. Не зависят от Telegram, HTTP или SQLite."""

import re
from dataclasses import dataclass
from enum import StrEnum


class UserInputError(ValueError):
    """Ожидаемая ошибка ввода, текст которой можно показать пользователю."""


class Market(StrEnum):
    SHARES = "shares"
    INDEX = "index"


def validate_ticker(value: str) -> str:
    ticker = value.strip().upper()
    if not re.fullmatch(r"[A-Z0-9_]{1,24}", ticker):
        raise UserInputError(
            "Тикер — короткий код латинскими буквами, например SBER или IMOEX. "
            "Если знаете только название компании, напишите его сообщением: Сбербанк."
        )
    return ticker


@dataclass(frozen=True)
class Instrument:
    ticker: str
    name: str
    market: Market


@dataclass(frozen=True)
class Quote:
    ticker: str
    name: str
    market: Market
    price: float | None
    previous: float | None
    unit: str
    date: str
    updated: str
    source: str
    lot: int | None

    @property
    def change(self) -> float | None:
        if self.price is None or not self.previous:
            return None
        return (self.price / self.previous - 1) * 100
