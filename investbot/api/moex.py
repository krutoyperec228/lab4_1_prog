"""Асинхронный клиент MOEX ISS: HTTPS, таймауты, повторы и кэш."""

import asyncio
import math
import ssl
import time

import httpx

from ..config_data.config import ROOT
from ..models import Instrument, Market, Quote, UserInputError, validate_ticker

BASE_URL = "https://iss.moex.com/iss/"


class ApiError(Exception):
    """Ошибка источника данных, которую можно показать пользователю."""


class InstrumentNotFound(ApiError):
    """Инструмент отсутствует на конкретном рынке."""


def rows(payload: dict, block: str) -> list[dict]:
    table = payload.get(block, {})
    if not isinstance(table, dict):
        raise ValueError("Invalid ISS table")
    if not isinstance(table.get("data", []), list):
        raise ValueError("Invalid ISS rows")
    return [
        dict(zip(table["columns"], row, strict=True)) for row in table.get("data", [])
    ]


def optional_number(value: object) -> float | None:
    if value is None:
        return None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise ValueError("Invalid numeric value in ISS response")
    return float(value)


class MoexClient:
    def __init__(self, client: httpx.AsyncClient | None = None):
        if client is None:
            context = ssl.create_default_context()
            certificate = ROOT / "certs" / "russian_trusted_root_ca.pem"
            if certificate.exists():
                context.load_verify_locations(certificate)
            client = httpx.AsyncClient(
                base_url=BASE_URL,
                timeout=15,
                verify=context,
                trust_env=False,
            )
        self.client = client
        self.cache: dict[str, tuple[float, dict]] = {}

    async def close(self):
        await self.client.aclose()

    async def request(self, path: str, *, refresh: bool = False, **params) -> dict:
        key = path + str(sorted(params.items()))
        cached = self.cache.get(key)
        if not refresh and cached and time.monotonic() - cached[0] < 30:
            return cached[1]
        for attempt in range(3):
            try:
                response = await self.client.get(
                    path,
                    params={"iss.meta": "off", **params},
                )
                if (
                    response.status_code == 429 or response.status_code >= 500
                ) and attempt < 2:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                response.raise_for_status()
                result = response.json()
                if not isinstance(result, dict):
                    raise TypeError("Expected object")
                if len(self.cache) >= 200:
                    self.cache.clear()
                self.cache[key] = (time.monotonic(), result)
                return result
            except httpx.TransportError as exc:
                if attempt < 2:
                    await asyncio.sleep(0.5 * (attempt + 1))
                    continue
                raise ApiError(
                    "Нет соединения с MOEX. Проверьте сеть и повторите запрос."
                ) from exc
            except (httpx.HTTPStatusError, ValueError, TypeError) as exc:
                raise ApiError("MOEX временно не может выдать данные.") from exc
        raise ApiError("MOEX временно недоступен.")

    async def search(
        self, query: str, market: Market | None = None
    ) -> list[Instrument]:
        market = Market(market) if market is not None else None
        if not 1 <= len(query.strip()) <= 80:
            raise UserInputError("Введите от 1 до 80 символов. Например: Сбербанк.")
        payload = await self.request("securities.json", q=query, limit=100)
        try:
            found = rows(payload, "securities")
            groups = {"stock_shares": Market.SHARES, "stock_index": Market.INDEX}
            return [
                Instrument(
                    validate_ticker(r["secid"]),
                    r.get("shortname") or r.get("name") or r["secid"],
                    groups[r["group"]],
                )
                for r in found
                if r.get("group") in groups
                and (market is None or groups[r["group"]] == market)
                and r.get("is_traded") == 1
            ][:10]
        except (KeyError, TypeError, ValueError) as exc:
            raise ApiError("Неожиданный формат ответа поиска MOEX.") from exc

    async def quote(
        self,
        ticker: str,
        market: Market = Market.SHARES,
        *,
        refresh: bool = False,
    ) -> Quote:
        ticker = validate_ticker(ticker)
        market = Market(market)
        # У IMOEX и RTSI разные режимы: запрос индекса не ограничиваем SNDX.
        path = (
            f"engines/stock/markets/shares/boards/TQBR/securities/{ticker}.json"
            if market == Market.SHARES
            else f"engines/stock/markets/index/securities/{ticker}.json"
        )
        payload = await self.request(path, refresh=refresh)
        try:
            securities = rows(payload, "securities")
            if not securities:
                raise InstrumentNotFound(
                    f"Инструмент {ticker} не найден. Проверьте код или напишите название компании."
                )
            security = securities[0]
            data = rows(payload, "marketdata")
            current = next(
                (
                    record
                    for record in data
                    if record.get("BOARDID") == security.get("BOARDID")
                    and record.get("SECID") == security.get("SECID")
                ),
                {},
            )
            price = current.get("LAST")
            source = "последняя сделка"
            if price is None and market == "index":
                price = current.get("CURRENTVALUE")
                source = "последнее значение индекса"
            previous = security.get("PREVPRICE")
            if previous is None:
                previous = security.get("PREVLEGALCLOSEPRICE")
            if previous is None:
                previous = security.get("PREVVALUE")
            if market == "index":
                previous = current.get("PREV_DAY_CLOSE")
            # Не выдаём цену предыдущего дня за текущую.
            return Quote(
                ticker,
                security.get("SECNAME")
                or security.get("NAME")
                or security.get("SHORTNAME")
                or ticker,
                market,
                optional_number(price),
                optional_number(previous),
                (
                    "RUB"
                    if security.get("CURRENCYID") in {"SUR", "RUB", None}
                    else security["CURRENCYID"]
                )
                if market == "shares"
                else "пунктов",
                current.get("TRADEDATE") or current.get("SYSTIME") or "не указана",
                current.get("UPDATETIME") or current.get("TIME") or "не указано",
                source,
                security.get("LOTSIZE"),
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise ApiError("Неожиданный формат котировки MOEX.") from exc
