"""Наполнение базы демо-данными при первом запуске.

Курсы валют добавляются всегда, если таблица пустая (нужны для /balance/convert).
Демо-операции и бюджеты добавляются, только если таблица операций пустая
и переменная окружения SEED_DEMO не равна 0.
"""
from __future__ import annotations

import os
import random
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Budget, CurrencyRate, Transaction, utcnow

RATES: dict[str, float] = {
    "USD": 92.5,
    "EUR": 100.2,
    "CNY": 12.8,
    "KZT": 0.19,
}

DEMO_BUDGETS: dict[str, float] = {
    "продукты": 15000.0,
    "транспорт": 4000.0,
    "кафе": 6000.0,
    "развлечения": 5000.0,
}

DEMO_EXPENSES: list[tuple[str, float, float]] = [
    ("продукты", 400, 1800),
    ("транспорт", 60, 400),
    ("кафе", 250, 900),
    ("развлечения", 500, 2500),
    ("коммуналка", 800, 1500),
    ("здоровье", 300, 2000),
]


def seed_if_empty(db: Session) -> None:
    if db.scalar(select(func.count()).select_from(CurrencyRate)) == 0:
        db.add_all(CurrencyRate(code=code, rate_to_base=rate) for code, rate in RATES.items())
        db.commit()

    if os.getenv("SEED_DEMO", "1").lower() in {"0", "false", "no"}:
        return
    if db.scalar(select(func.count()).select_from(Transaction)) > 0:
        return

    rng = random.Random(42)
    now = utcnow()

    db.add(
        Transaction(
            type="income",
            category="зарплата",
            amount=85000.0,
            comment="Зарплата",
            created_at=now - timedelta(days=25),
        )
    )
    for day_offset in range(24, -1, -1):
        for _ in range(rng.choice([1, 1, 2])):
            category, low, high = rng.choice(DEMO_EXPENSES)
            db.add(
                Transaction(
                    type="expense",
                    category=category,
                    amount=round(rng.uniform(low, high), 2),
                    comment="Демо-расход",
                    created_at=now - timedelta(days=day_offset, hours=rng.randint(1, 8)),
                )
            )

    db.add_all(Budget(category=category, limit_amount=limit) for category, limit in DEMO_BUDGETS.items())
    db.commit()
