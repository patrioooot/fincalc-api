"""Метод 1: POST /api/v1/transactions — добавить операцию и посчитать баланс после неё."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..calculations import balance_after
from ..database import get_db
from ..models import Transaction
from ..schemas import TransactionCreate, TransactionCreated
from ..services import current_balance

router = APIRouter()


@router.post(
    "/transactions",
    response_model=TransactionCreated,
    status_code=201,
    summary="Добавить операцию и посчитать баланс после неё",
    description=(
        "Сохраняет доход или расход в БД. Внутри считается баланс до операции "
        "(сумма всех доходов минус сумма всех расходов) и баланс после неё."
    ),
)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)) -> TransactionCreated:
    previous_balance = current_balance(db)

    transaction = Transaction(
        type=payload.type,
        category=payload.category.strip(),
        amount=payload.amount,
        comment=payload.comment,
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    return TransactionCreated(
        id=transaction.id,
        type=transaction.type,
        category=transaction.category,
        amount=transaction.amount,
        comment=transaction.comment,
        created_at=transaction.created_at,
        balance_after=balance_after(previous_balance, transaction.type, transaction.amount),
    )
