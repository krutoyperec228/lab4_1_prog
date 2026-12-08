"""Сборка приложения и управление его жизненным циклом."""

import logging
import sqlite3

from telegram.error import Conflict, InvalidToken, NetworkError, TelegramError
from telegram.ext import Application
from telegram.request import HTTPXRequest

from .api.moex import MoexClient
from .config_data.config import Config, ConfigurationError
from .database.repository import UserRepository
from .handlers import register_handlers
from .services.investments import InvestmentService
from .utils.set_bot_commands import set_default_commands


async def shutdown(application):
    await application.bot_data["service"].close()


def create_application(config: Config, service: InvestmentService) -> Application:
    application = (
        Application.builder()
        .token(config.token)
        .request(HTTPXRequest(connect_timeout=20))
        .get_updates_request(HTTPXRequest(connect_timeout=20))
        .post_init(set_default_commands)
        .post_shutdown(shutdown)
        .build()
    )
    application.bot_data["service"] = service
    register_handlers(application)
    return application


def main() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    try:
        config = Config.from_env()
        users = UserRepository(config.database_path)
        service = InvestmentService(MoexClient(), users)
        application = create_application(config, service)
        application.run_polling(allowed_updates=["message", "callback_query"])
    except (ConfigurationError, InvalidToken):
        raise SystemExit(
            "Проверьте TELEGRAM_BOT_TOKEN в .env. Инструкция запуска: README.md."
        ) from None
    except NetworkError:
        raise SystemExit(
            "Не удалось подключиться к Telegram API. Проверьте подключение "
            "к интернету и доступность api.telegram.org через используемое "
            "на компьютере сетевое подключение."
        ) from None
    except Conflict:
        raise SystemExit(
            "Этот бот уже запущен в другом процессе. Остановите второй экземпляр "
            "и повторите запуск."
        ) from None
    except TelegramError as exc:
        raise SystemExit(
            f"Telegram не запущен ({type(exc).__name__}). Проверьте подключение "
            "и убедитесь, что запущен только один экземпляр бота."
        ) from None
    except sqlite3.Error:
        raise SystemExit(
            "Не удалось открыть пользовательскую базу. Проверьте права доступа "
            "к папке data и свободное место на диске."
        ) from None
