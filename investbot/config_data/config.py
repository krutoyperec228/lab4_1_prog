"""Настройки запуска. Пользовательский интерфейс не содержит конфигурации."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]


class ConfigurationError(Exception):
    """Ошибка локальной конфигурации запуска."""


@dataclass(frozen=True)
class Config:
    token: str = field(repr=False)
    database_path: Path = ROOT / "data" / "users.sqlite3"

    @classmethod
    def from_env(cls) -> "Config":
        load_dotenv(ROOT / ".env")
        token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        if not token:
            raise ConfigurationError(
                "Укажите TELEGRAM_BOT_TOKEN в .env. "
                "Инструкция: README.md, раздел «Первый запуск»."
            )
        return cls(token=token)
