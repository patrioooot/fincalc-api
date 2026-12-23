"""Методы 6–8: аналитика расходов и прогноз баланса."""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..calculations import (
    average_per_day,
    month_forecast,
    projected_month_expense,
    top_categories_with_share,
)
from ..database import get_db
from ..models import Transaction, utcnow
from ..services import count_transactions, current_balance, month_bounds, sum_by_type

router = APIRouter()


@router.get(
    "/analytics/daily-average",
    summary="Средний расход в день и прогноз расходов на 30 дней",
    description=(
        "Берёт расходы за последние N дней (по умолчанию 30) и считает:\n\n"
        "* average_per_day = total_expense / days;\n"
        "* projected_expense_30_days = average_per_day * 30."
    ),
)
def daily_average(
    days: int = Query(30, ge=1, le=365, description="За сколько последних дней считать"),
    db: Session = Depends(get_db),
) -> dict:
    since = utcnow() - timedelta(days=days)
    total = total_expense(db) if False else sum_by_type(db, "expense", start=since)
    return {
        "days": days,
        "total_expense": total,
        "average_per_day": average_per_day(total, days),
        "projected_expense_30_days": projected_month_expense(total, days, horizon_days=30),
        "operations_count": count_transactions(db, tx_type="expense", start=since),
    }


@router.get(
    "/analytics/top-categories",
    summary="Топ категорий расходов с долями в процентах",
    description=(
        "Группирует расходы за последние N дней по категориям, сортирует по убыванию суммы "
        "и считает долю каждой категории: share_percent = amount / total * 100."
    ),
)
def get_top_categories(
    days: int = Query(30, ge=1, le=365, description="За сколько последних дней считать"),
    limit: int = Query(3, ge=1, le=20, description="Сколько категорий вернуть"),
    db: Session = Depends(get_db),
) -> dict:
    since = utcnow() - timedelta(days=days)
    rows = db.execute(
        select(Transaction.category, func.sum(Transaction.amount))
        .where(Transaction.type == "expense", Transaction.created_at >= since)
        .group_by(Transaction.category)
    ).all()
    rows = [(category, float(amount or 0.0)) for category, amount in rows]

    return {
        "days": days,
        "total_expense": round(sum(amount for _, amount in rows), 2),
        "items": top_categories_with_share(rows, limit=limit),
    }


@router.get(
    "/analytics/forecast",
    summary="Прогноз баланса на конец текущего месяца",
    description=(
        "Считает чистый поток (доходы минус расходы) за прошедшие дни месяца, "
        "усредняет его на один день и умножает на оставшиеся дни:\n\n"
        "forecast_balance = current_balance + (month_income - month_expense) / elapsed_days * remaining_days."
    ),
)
def forecast(db: Session = Depends(get_db)) -> dict:
    now = utcnow()
    start, end = month_bounds(now)
    days_in_month = (end - start).days
    elapsed_days = now.day

    month_income = sum_by_type(db, "income", start=start, end=end)
    month_expense = sum_by_type(db, "expense", start=start, end=end)

    result = month_forecast(
        current_balance=current_balance(db),
        month_income=month_income,
        month_expense=month_expense,
        elapsed_days=elapsed_days,
        days_in_month=days_in_month,
    )
    result["month_start"] = start
    return result
