"""Доступ обработчиков к сервису, переданному при сборке приложения."""

from telegram.ext import ContextTypes

from ..services.investments import InvestmentService


def service(context: ContextTypes.DEFAULT_TYPE) -> InvestmentService:
    return context.bot_data["service"]
