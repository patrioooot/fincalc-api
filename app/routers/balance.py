"""Методы 2–3: баланс и конвертация баланса в другую валюту."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..calculations import convert_amount, savings_rate
from ..database import get_db
from ..models import CurrencyRate
from ..services import count_transactions, current_balance, total_expense, total_income

router = APIRouter()

BASE_CURRENCY = "RUB"


@router.get(
    "/balance",
    summary="Сводка по балансу: доходы, расходы, остаток и норма сбережений",
    description=(
        "Складывает все доходы и расходы из БД и считает:\n\n"
        "* balance = income - expense;\n"
        "* savings_rate_percent = (income - expense) / income * 100 (сколько процентов дохода осталось)."
    ),
)
def get_balance(db: Session = Depends(get_db)) -> dict:
    income = total_income(db)
    expense = total_expense(db)
    balance = round(income - expense, 2)
    return {
        "base_currency": BASE_CURRENCY,
        "income": income,
        "expense": expense,
        "balance": balance,
        "savings_rate_percent": savings_rate(income, expense),
        "operations_count": count_transactions(db),
    }


@router.get(
    "/balance/convert",
    summary="Перевести баланс в валюту по курсу из БД",
    description=(
        "Курс хранится в таблице currency_rates как «сколько рублей стоит 1 единица валюты» "
        "(rate_to_base). Пересчёт: balance_converted = balance / rate_to_base."
    ),
)
def convert_balance(
    currency: str = Query(..., min_length=3, max_length=3, description="Код валюты, например USD, EUR", examples=["USD"]),
    db: Session = Depends(get_db),
) -> dict:
    code = currency.upper()
    balance = current_balance(db)

    if code == BASE_CURRENCY:
        rate = 1.0
    else:
        rate_row = db.scalar(select(CurrencyRate).where(CurrencyRate.code == code))
        if rate_row is None:
            raise HTTPException(status_code=404, detail=f"Курс для валюты {code} не найден")
        rate = rate_row.rate_to_base

    return {
        "base_currency": BASE_CURRENCY,
        "currency": code,
        "rate_to_base": rate,
        "balance_base": balance,
        "balance_converted": convert_amount(balance, rate),
    }
