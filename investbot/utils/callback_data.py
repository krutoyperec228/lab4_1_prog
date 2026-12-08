"""Проверка данных inline-кнопок на границе Telegram-интерфейса."""

from ..models import Market, UserInputError, validate_ticker


def parse_instrument(data: str, prefix: str) -> tuple[Market, str]:
    try:
        action, market, ticker = data.split(":")
        if action != prefix:
            raise ValueError("Invalid action")
        return Market(market), validate_ticker(ticker)
    except (ValueError, AttributeError) as exc:
        raise UserInputError(
            "Кнопка устарела. Откройте /start и найдите инструмент заново."
        ) from exc


def parse_favorite(data: str) -> tuple[Market, str, bool]:
    try:
        prefix, action, market, ticker = data.split(":")
        if prefix != "fav" or action not in {"add", "remove"}:
            raise ValueError("Invalid action")
        return Market(market), validate_ticker(ticker), action == "add"
    except (ValueError, AttributeError) as exc:
        raise UserInputError("Кнопка устарела. Откройте котировку заново.") from exc
