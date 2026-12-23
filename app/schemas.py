"""Pydantic-схемы: валидация входящих данных и описание ответов."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TransactionType = Literal["income", "expense"]


# ---------- Операции ----------

class TransactionCreate(BaseModel):
    type: TransactionType = Field(description="Тип операции: income — доход, expense — расход")
    category: str = Field(min_length=1, max_length=64, examples=["продукты"])
    amount: float = Field(gt=0, le=1_000_000_000, description="Сумма в рублях (строго больше нуля)", examples=[1500.5])
    comment: str | None = Field(default=None, max_length=255, examples=["Пятёрочка"])


class TransactionOut(TransactionCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class TransactionCreated(TransactionOut):
    balance_after: float = Field(description="Баланс после добавления этой операции")


# ---------- Бюджеты ----------

class BudgetPut(BaseModel):
    limit_amount: float = Field(gt=0, le=1_000_000_000, description="Месячный лимит расходов по категории")


class BudgetStatus(BaseModel):
    category: str
    limit_amount: float
    spent: float
    remaining: float
    usage_percent: float
    status: Literal["ok", "warning", "over"]


# ---------- Кредит ----------

class LoanRequest(BaseModel):
    amount: float = Field(gt=0, le=1_000_000_000_000, description="Сумма кредита", examples=[120000])
    annual_rate: float = Field(ge=0, le=100, description="Годовая процентная ставка, %", examples=[12])
    months: int = Field(ge=1, le=600, description="Срок кредита в месяцах", examples=[12])


class LoanResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: float
    annual_rate: float
    months: int
    monthly_payment: float
    total_payment: float
    overpayment: float
    created_at: datetime


# ---------- Накопления ----------

class SavingsRequest(BaseModel):
    goal: float = Field(gt=0, description="Цель по накоплениям", examples=[120000])
    current: float = Field(default=0.0, ge=0, description="Уже накоплено", examples=[0])
    monthly_deposit: float = Field(ge=0, description="Ежемесячный взнос", examples=[10000])
    annual_rate: float = Field(default=0.0, ge=0, le=100, description="Годовая ставка по вкладу, %", examples=[12])


class SavingsPlanResult(BaseModel):
    target: float
    months: int
    years: float
    monthly_deposit: float
    total_deposited: float
    interest_earned: float
    final_amount: float
