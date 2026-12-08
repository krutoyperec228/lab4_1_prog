"""Представление котировки в сообщении."""

from ..models import Market, Quote


def quote_text(quote: Quote) -> str:
    def number(value: float | None) -> str:
        return "нет данных" if value is None else f"{value:,.2f}".replace(",", " ")

    label = "Цена одной акции" if quote.market == Market.SHARES else "Значение индекса"
    change = "нет данных" if quote.change is None else f"{quote.change:+.2f}%"
    lines = [
        f"{quote.name} ({quote.ticker})",
        f"{label}: {number(quote.price)} {quote.unit}",
        f"Изменение к предыдущему закрытию: {change}",
        f"Предыдущее закрытие: {number(quote.previous)} {quote.unit}",
    ]
    if quote.price is None:
        lines.append("Текущая цена недоступна: источник пока не передал её.")
    if quote.market == Market.SHARES and quote.lot is not None:
        lines.append(f"В одном лоте: {quote.lot} акций")
    lines += [
        f"Дата данных MOEX: {quote.date}",
        f"Время обновления MOEX: {quote.updated}",
        "Источник: Московская биржа. Возможна задержка данных.",
    ]
    return "\n".join(lines)
