"""Сценарии приложения, независимые от Telegram."""

import asyncio

from ..api.moex import InstrumentNotFound, MoexClient
from ..database.repository import UserRepository
from ..models import Instrument, Market, Quote, UserInputError, validate_ticker


class InvestmentService:
    def __init__(self, api: MoexClient, users: UserRepository):
        self.api = api
        self.users = users

    async def close(self) -> None:
        await self.api.close()

    async def quote(
        self, ticker: str, market: Market | None = None, *, refresh: bool = False
    ) -> Quote:
        ticker = validate_ticker(ticker)
        candidates = [market] if market is not None else list(Market)
        for candidate in candidates:
            try:
                return await self.api.quote(ticker, candidate, refresh=refresh)
            except InstrumentNotFound:
                continue
        raise UserInputError(
            f"Инструмент {ticker} не найден. Проверьте код или напишите название компании."
        )

    async def search(self, query: str) -> Quote | list[Instrument]:
        """Один сценарий для команды /search и обычного текста."""
        if not 1 <= len(query.strip()) <= 80:
            raise UserInputError("Введите от 1 до 80 символов. Например: Сбербанк.")
        try:
            ticker = validate_ticker(query)
        except UserInputError:
            ticker = None
        if ticker:
            try:
                return await self.quote(ticker)
            except UserInputError:
                pass
        return await self.api.search(query)

    async def favorites(self, user_id: int) -> list[Instrument]:
        return await asyncio.to_thread(self.users.favorites, user_id)

    async def is_favorite(self, user_id: int, quote: Quote) -> bool:
        return await asyncio.to_thread(
            self.users.is_favorite, user_id, quote.market, quote.ticker
        )

    async def set_favorite(
        self, user_id: int, market: Market, ticker: str, enabled: bool
    ) -> None:
        if enabled:
            await self.api.quote(ticker, market)
        await asyncio.to_thread(
            self.users.set_favorite, user_id, market, ticker, enabled
        )
