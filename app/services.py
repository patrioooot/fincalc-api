"""Запросы к БД, которые переиспользуют несколько роутеров."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import Transaction, utcnow


def month_bounds(now: datetime | None = None) -> tuple[datetime, datetime]:
    """Границы текущего календарного месяца: [начало месяца, начало следующего месяца)."""
    now = now or utcnow()
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if start.month == 12:
        end = start.replace(year=start.year + 1, month=1)
    else:
        end = start.replace(month=start.month + 1)
    return start, end


def sum_by_type(
    db: Session,
    tx_type: str,
    start: datetime | None = None,
    end: datetime | None = None,
    category: str | None = None,
) -> float:
    """Сумма операций указанного типа за период (и при необходимости по категории)."""
    statement = select(func.coalesce(func.sum(Transaction.amount), 0.0)).where(Transaction.type == tx_type)
    if start is not None:
        statement = statement.where(Transaction.created_at >= start)
    if end is not None:
        statement = statement.where(Transaction.created_at < end)
    if category is not None:
        statement = statement.where(Transaction.category == category)
    return round(float(db.scalar(statement) or 0.0), 2)


def total_income(db: Session, start: datetime | None = None, end: datetime | None = None) -> float:
    return sum_by_type(db, "income", start=start, end=end)


def total_expense(db: Session, start: datetime | None = None, end: datetime | None = None) -> float:
    return sum_by_type(db, "expense", start=start, end=end)


def current_balance(db: Session) -> float:
    """Текущий баланс: все доходы минус все расходы."""
    return round(total_income(db) - total_expense(db), 2)


def count_transactions(
    db: Session,
    tx_type: str | None = None,
    start: datetime | None = None,
    end: datetime | None = None,
) -> int:
    statement = select(func.count()).select_from(Transaction)
    if tx_type is not None:
        statement = statement.where(Transaction.type == tx_type)
    if start is not None:
        statement = statement.where(Transaction.created_at >= start)
    if end is not None:
        statement = statement.where(Transaction.created_at < end)
    return int(db.scalar(statement) or 0)
