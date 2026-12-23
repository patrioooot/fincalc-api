"""Методы 4–5: бюджеты по категориям на текущий месяц."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Path
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..calculations import budget_status
from ..database import get_db
from ..models import Budget, Transaction
from ..schemas import BudgetPut, BudgetStatus
from ..services import month_bounds, sum_by_type

router = APIRouter()


def _status_for_budget(db: Session, budget: Budget) -> dict:
    """Считает расходы по категории за текущий месяц и сравнивает с лимитом."""
    start, end = month_bounds()
    spent = sum_by_type(db, "expense", start=start, end=end, category=budget.category)
    return {"category": budget.category, **budget_status(budget.limit_amount, spent)}


@router.put(
    "/budgets/{category}",
    response_model=BudgetStatus,
    summary="Установить месячный лимит по категории и посчитать статус",
    description=(
        "Создаёт или обновляет лимит расходов на текущий месяц. Сразу возвращает статус:\n\n"
        "* remaining = limit_amount - spent;\n"
        "* usage_percent = spent / limit_amount * 100;\n"
        "* status: ok (< 80%), warning (80–100%), over (> 100%)."
    ),
)
def set_budget(
    payload: BudgetPut,
    category: str = Path(..., min_length=1, max_length=64, description="Категория расходов, например продукты"),
    db: Session = Depends(get_db),
) -> dict:
    category = category.strip()
    budget = db.scalar(select(Budget).where(Budget.category == category))
    if budget is None:
        budget = Budget(category=category, limit_amount=payload.limit_amount)
        db.add(budget)
    else:
        budget.limit_amount = payload.limit_amount
    db.commit()
    db.refresh(budget)
    return _status_for_budget(db, budget)


@router.get(
    "/budgets",
    response_model=dict,
    summary="Статусы всех бюджетов за текущий месяц",
    description=(
        "Для каждой категории с лимитом считает расходы за текущий календарный месяц, "
        "остаток, процент использования и статус (ok / warning / over)."
    ),
)
def list_budgets(db: Session = Depends(get_db)) -> dict:
    start, end = month_bounds()

    rows = db.execute(
        select(Transaction.category, func.sum(Transaction.amount))
        .where(
            Transaction.type == "expense",
            Transaction.created_at >= start,
            Transaction.created_at < end,
        )
        .group_by(Transaction.category)
    ).all()
    spent_by_category = {category: round(float(amount or 0.0), 2) for category, amount in rows}

    budgets = db.scalars(select(Budget).order_by(Budget.category)).all()

    items = []
    for budget in budgets:
        spent = spent_by_category.get(budget.category, 0.0)
        items.append({"category": budget.category, **budget_status(budget.limit_amount, spent)})

    return {
        "period_start": start,
        "period_end": end,
        "items": items,
        "total_limit": round(sum(budget.limit_amount for budget in budgets), 2),
        "total_spent": round(sum(item["spent"] for item in items), 2),
    }
