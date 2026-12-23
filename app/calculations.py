"""Чистые функции с финансовыми формулами.

Здесь нет ни базы данных, ни FastAPI — только математика.
Именно поэтому эти функции проще всего покрывать unit-тестами.
Каждая функция сама проверяет входные данные и бросает CalculationError,
если посчитать ничего нельзя.
"""
from __future__ import annotations

import math
from typing import Iterable


class CalculationError(ValueError):
    """Ошибка входных данных расчёта (например, недостижимая цель накоплений)."""


def balance_after(previous_balance: float, tx_type: str, amount: float) -> float:
    """Баланс после операции: доход прибавляется, расход вычитается."""
    if tx_type == "income":
        return round(previous_balance + amount, 2)
    if tx_type == "expense":
        return round(previous_balance - amount, 2)
    raise CalculationError(f"Неизвестный тип операции: {tx_type!r}")


def savings_rate(income: float, expense: float) -> float:
    """Норма сбережений: какая доля дохода остаётся после расходов, в процентах."""
    if income <= 0:
        return 0.0
    return round((income - expense) / income * 100, 2)


def convert_amount(amount: float, rate_to_base: float) -> float:
    """Переводит сумму в рублях в валюту по курсу rate_to_base (рублей за 1 единицу валюты)."""
    if rate_to_base <= 0:
        raise CalculationError("Курс валюты должен быть положительным")
    return round(amount / rate_to_base, 2)


def budget_status(limit_amount: float, spent: float) -> dict:
    """Сравнивает расходы с лимитом: остаток, процент использования и статус.

    Статусы:
      ok      — израсходовано меньше 80% лимита;
      warning — израсходовано от 80% до 100% включительно;
      over    — лимит превышен.
    """
    if limit_amount <= 0:
        raise CalculationError("Лимит бюджета должен быть положительным")
    if spent < 0:
        raise CalculationError("Сумма расходов не может быть отрицательной")
    remaining = round(limit_amount - spent, 2)
    usage_percent = round(spent / limit_amount * 100, 2)
    if spent > limit_amount:
        status = "over"
    elif usage_percent >= 80:
        status = "warning"
    else:
        status = "ok"
    return {
        "limit_amount": round(limit_amount, 2),
        "spent": round(spent, 2),
        "remaining": remaining,
        "usage_percent": usage_percent,
        "status": status,
    }


def average_per_day(total: float, days: int) -> float:
    """Средняя сумма в день за период."""
    if days <= 0:
        raise CalculationError("Количество дней должно быть положительным")
    return round(total / days, 2)


def projected_month_expense(total: float, days: int, horizon_days: int = 30) -> float:
    """Прогноз расходов на месяц (горизонт дней) по среднему расходу за период."""
    if days <= 0:
        raise CalculationError("Количество дней должно быть положительным")
    if horizon_days <= 0:
        raise CalculationError("Горизонт прогноза должен быть положительным")
    return round(total / days * horizon_days, 2)


def top_categories_with_share(rows: Iterable[tuple[str, float]], limit: int = 3) -> list[dict]:
    """Строит топ категорий расходов с долями в процентах.

    rows — пары (категория, сумма расходов). При равных суммах порядок
    определяется алфавитом, чтобы результат был стабильным.
    """
    if limit <= 0:
        raise CalculationError("limit должен быть положительным")
    rows = list(rows)
    total = sum(amount for _, amount in rows)
    ordered = sorted(rows, key=lambda row: (-row[1], row[0]))[:limit]
    result = []
    for category, amount in ordered:
        result.append(
            {
                "category": category,
                "amount": round(amount, 2),
                "share_percent": round(amount / total * 100, 2) if total > 0 else 0.0,
            }
        )
    return result


def month_forecast(
    current_balance: float,
    month_income: float,
    month_expense: float,
    elapsed_days: int,
    days_in_month: int,
) -> dict:
    """Прогноз баланса на конец месяца.

    Берём фактический чистый поток (доходы минус расходы) за прошедшие дни
    месяца, усредняем его на один день и умножаем на оставшиеся дни:

        avg_daily_net = (month_income - month_expense) / elapsed_days
        forecast = current_balance + avg_daily_net * remaining_days
    """
    if elapsed_days <= 0:
        raise CalculationError("elapsed_days должен быть положительным")
    if days_in_month <= 0:
        raise CalculationError("days_in_month должен быть положительным")
    if elapsed_days > days_in_month:
        raise CalculationError("Прошло больше дней, чем есть в месяце")

    remaining_days = days_in_month - elapsed_days
    net_flow = month_income - month_expense
    daily_net = net_flow / elapsed_days
    return {
        "current_balance": round(current_balance, 2),
        "month_income": round(month_income, 2),
        "month_expense": round(month_expense, 2),
        "net_flow": round(net_flow, 2),
        "elapsed_days": elapsed_days,
        "remaining_days": remaining_days,
        "avg_daily_net": round(daily_net, 2),
        "forecast_balance": round(current_balance + daily_net * remaining_days, 2),
    }


def annuity_payment(amount: float, annual_rate: float, months: int) -> float:
    """Ежемесячный платёж по кредиту с аннуитетной схемой погашения.

    Формула:  P * r / (1 - (1 + r)^(-n)),
    где P — сумма кредита, r — месячная ставка (годовая / 100 / 12), n — срок в месяцах.
    При нулевой ставке платёж равен P / n.
    """
    if amount < 0:
        raise CalculationError("Сумма кредита не может быть отрицательной")
    if months <= 0:
        raise CalculationError("Срок кредита должен быть положительным")
    if annual_rate < 0:
        raise CalculationError("Ставка не может быть отрицательной")
    monthly_rate = annual_rate / 100 / 12
    if monthly_rate == 0:
        return round(amount / months, 2)
    growth = (1 + monthly_rate) ** months
    coefficient = monthly_rate * growth / (growth - 1)
    return round(amount * coefficient, 2)


def loan_summary(amount: float, annual_rate: float, months: int) -> dict:
    """Полная сводка по кредиту: платёж, итоговая выплата и переплата."""
    payment = annuity_payment(amount, annual_rate, months)
    total_payment = round(payment * months, 2)
    return {
        "amount": round(amount, 2),
        "annual_rate": annual_rate,
        "months": months,
        "monthly_payment": payment,
        "total_payment": total_payment,
        "overpayment": round(total_payment - amount, 2),
    }


def future_value(current: float, monthly_deposit: float, monthly_rate: float, months: int) -> float:
    """Будущая стоимость вклада: капитализация процентов + ежемесячные взносы.

        FV = current * (1 + r)^n + monthly_deposit * ((1 + r)^n - 1) / r
    """
    if months <= 0:
        return current
    if monthly_rate == 0:
        return current + monthly_deposit * months
    growth = (1 + monthly_rate) ** months
    return current * growth + monthly_deposit * (growth - 1) / monthly_rate


def savings_plan(goal: float, current: float, monthly_deposit: float, annual_rate: float) -> dict:
    """Сколько месяцев копить на цель с учётом процентов на остаток.

    Если ставка нулевая: месяцы = ceil((цель - накоплено) / взнос).
    Если ставка ненулевая, решаем уравнение будущей стоимости относительно n:

        (1 + r)^n = (goal + M/r) / (current + M/r)
        n = ln(...) / ln(1 + r)

    и округляем вверх до целого месяца.
    """
    if goal <= 0:
        raise CalculationError("Цель должна быть больше нуля")
    if current < 0 or monthly_deposit < 0:
        raise CalculationError("Суммы не могут быть отрицательными")
    if annual_rate < 0:
        raise CalculationError("Ставка не может быть отрицательной")

    if current >= goal:
        return {
            "target": round(goal, 2),
            "months": 0,
            "years": 0.0,
            "monthly_deposit": round(monthly_deposit, 2),
            "total_deposited": 0.0,
            "interest_earned": 0.0,
            "final_amount": round(current, 2),
        }

    monthly_rate = annual_rate / 100 / 12
    if monthly_rate == 0:
        if monthly_deposit <= 0:
            raise CalculationError("Без процентов и без ежемесячных взносов цель недостижима")
        months = math.ceil((goal - current) / monthly_deposit)
    else:
        base = current + monthly_deposit / monthly_rate
        if base <= 0:
            raise CalculationError("При нулевых накоплениях и взносах цель недостижима")
        months = math.ceil(
            math.log((goal + monthly_deposit / monthly_rate) / base) / math.log(1 + monthly_rate)
        )

    if months > 1200:
        raise CalculationError("Цель недостижима за разумный срок (более 100 лет)")

    final_amount = round(future_value(current, monthly_deposit, monthly_rate, months), 2)
    total_deposited = round(monthly_deposit * months, 2)
    return {
        "target": round(goal, 2),
        "months": months,
        "years": round(months / 12, 2),
        "monthly_deposit": round(monthly_deposit, 2),
        "total_deposited": total_deposited,
        "interest_earned": round(final_amount - current - total_deposited, 2),
        "final_amount": final_amount,
    }
