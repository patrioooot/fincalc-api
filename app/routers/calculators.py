"""Методы 9–10: кредитный калькулятор и планировщик накоплений."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..calculations import loan_summary, savings_plan
from ..database import get_db
from ..models import LoanCalculation
from ..schemas import LoanRequest, LoanResult, SavingsPlanResult, SavingsRequest

router = APIRouter()


@router.post(
    "/loans/calculate",
    response_model=LoanResult,
    status_code=201,
    summary="Аннуитетный платёж по кредиту: платёж, итоговая выплата, переплата",
    description=(
        "Считает ежемесячный платёж по формуле аннуитета:\n\n"
        "payment = P * r / (1 - (1 + r)^(-n)), где r = annual_rate / 100 / 12.\n\n"
        "total_payment = payment * months; overpayment = total_payment - amount.\n"
        "Каждый расчёт сохраняется в таблицу loan_calculations."
    ),
)
def calculate_loan(payload: LoanRequest, db: Session = Depends(get_db)) -> LoanCalculation:
    summary = loan_summary(payload.amount, payload.annual_rate, payload.months)
    record = LoanCalculation(**summary)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.post(
    "/savings/plan",
    response_model=SavingsPlanResult,
    summary="Сколько месяцев копить на цель",
    description=(
        "Считает срок достижения цели с учётом процентов на остаток и ежемесячных взносов:\n\n"
        "* ставка 0: months = ceil((goal - current) / monthly_deposit);\n"
        "* ставка > 0: решается уравнение FV = current*(1+r)^n + monthly_deposit*((1+r)^n - 1)/r "
        "относительно n (r = annual_rate / 100 / 12).\n\n"
        "Если цель недостижима (нет ни взносов, ни процентов) — ответ 422 с пояснением."
    ),
)
def savings_goal_plan(payload: SavingsRequest) -> dict:
    return savings_plan(
        goal=payload.goal,
        current=payload.current,
        monthly_deposit=payload.monthly_deposit,
        annual_rate=payload.annual_rate,
    )
