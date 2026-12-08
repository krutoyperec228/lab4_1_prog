"""Репозиторий пользовательских предпочтений и избранного в SQLite."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from ..models import Instrument, Market, UserInputError, validate_ticker

MAX_FAVORITES = 20


class UserRepository:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS favorites (
                    user_id INTEGER NOT NULL,
                    market TEXT NOT NULL,
                    ticker TEXT NOT NULL,
                    PRIMARY KEY (user_id, market, ticker)
                );
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def favorites(self, user_id: int) -> list[Instrument]:
        with self.connect() as db:
            return [
                Instrument(row["ticker"], row["ticker"], Market(row["market"]))
                for row in db.execute(
                    "SELECT market, ticker FROM favorites WHERE user_id=? "
                    "ORDER BY market, ticker",
                    (user_id,),
                )
            ]

    def is_favorite(self, user_id: int, market: Market, ticker: str) -> bool:
        with self.connect() as db:
            return (
                db.execute(
                    "SELECT 1 FROM favorites WHERE user_id=? AND market=? AND ticker=?",
                    (user_id, market, ticker),
                ).fetchone()
                is not None
            )

    def set_favorite(
        self, user_id: int, market: Market, ticker: str, enabled: bool
    ) -> None:
        market, ticker = Market(market), validate_ticker(ticker)
        with self.connect() as db:
            # Одна транзакция защищает лимит и от параллельных добавлений.
            db.execute("BEGIN IMMEDIATE")
            key = (user_id, market, ticker)
            if not enabled:
                db.execute(
                    "DELETE FROM favorites WHERE user_id=? AND market=? AND ticker=?",
                    key,
                )
                return
            existing = db.execute(
                "SELECT 1 FROM favorites WHERE user_id=? AND market=? AND ticker=?",
                key,
            ).fetchone()
            count = db.execute(
                "SELECT COUNT(*) FROM favorites WHERE user_id=?", (user_id,)
            ).fetchone()[0]
            if not existing and count >= MAX_FAVORITES:
                raise UserInputError(
                    "В избранном уже 20 инструментов. Откройте /favorites, "
                    "выберите ненужный и нажмите «Убрать из избранного»."
                )
            db.execute("INSERT OR IGNORE INTO favorites VALUES (?, ?, ?)", key)
