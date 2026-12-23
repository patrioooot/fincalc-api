"""Unit-тесты чистых функций расчётов (без FastAPI и без БД)."""
from __future__ import annotations

import allure

import pytest

from app.calculations import (
    CalculationError,
    annuity_payment,
    average_per_day,
    balance_after,
    budget_status,
    convert_amount,
    future_value,
    loan_summary,
    month_forecast,
    projected_month_expense,
    savings_plan,
    savings_rate,
    top_categories_with_share,
)


# ---------- balance_after ----------

pytestmark = [
    allure.epic("FinCalc API"),
    allure.feature("Формулы (unit-тесты)"),
    allure.tag("unit"),
]


@allure.story("balance_after — баланс после операции")
@allure.title("Доход прибавляется к балансу")
def test_balance_after_income_adds_amount():
    assert balance_after(10000.0, "income", 2500.5) == 12500.5


@allure.story("balance_after — баланс после операции")
@allure.title("Расход вычитается из баланса")
def test_balance_after_expense_subtracts_amount():
    assert balance_after(10000.0, "expense", 2500.55) == 7499.45


@allure.story("balance_after — баланс после операции")
@allure.title("Неизвестный тип операции → ошибка")
@allure.severity(allure.severity_level.MINOR)
def test_balance_after_unknown_type_raises():
    with pytest.raises(CalculationError):
        balance_after(1000.0, "transfer", 100.0)


# ---------- savings_rate ----------

@allure.story("savings_rate — норма сбережений")
@allure.title("Норма сбережений: 60% от дохода")
def test_savings_rate_basic():
    assert savings_rate(1000, 400) == 60.0


@allure.story("savings_rate — норма сбережений")
@allure.title("Нет дохода → норма 0")
def test_savings_rate_zero_income_returns_zero():
    assert savings_rate(0, 500) == 0.0


@allure.story("savings_rate — норма сбережений")
@allure.title("Расходы больше дохода → отрицательная норма")
def test_savings_rate_negative_when_expenses_exceed_income():
    assert savings_rate(1000, 1200) == -20.0


# ---------- convert_amount ----------

@allure.story("convert_amount — конвертация валют")
@allure.title("Перевод RUB → USD по курсу")
def test_convert_rub_to_usd():
    assert convert_amount(9250, 92.5) == 100.0


@allure.story("convert_amount — конвертация валют")
@allure.title("Округление до 2 знаков")
def test_convert_rounds_to_two_decimals():
    assert convert_amount(10000, 100.2) == 99.8


@allure.story("convert_amount — конвертация валют")
@allure.title("Нулевой курс → ошибка")
@allure.severity(allure.severity_level.MINOR)
def test_convert_zero_rate_raises():
    with pytest.raises(CalculationError):
        convert_amount(1000, 0)


# ---------- budget_status ----------

@allure.story("budget_status — статус бюджета")
@allure.title("Меньше 80% лимита → ok")
def test_budget_status_ok_below_80_percent():
    result = budget_status(10000, 5000)
    assert result == {
        "limit_amount": 10000,
        "spent": 5000,
        "remaining": 5000,
        "usage_percent": 50.0,
        "status": "ok",
    }


@allure.story("budget_status — статус бюджета")
@allure.title("Ровно 80% → warning")
def test_budget_status_warning_at_exactly_80_percent():
    result = budget_status(10000, 8000)
    assert result["usage_percent"] == 80.0
    assert result["remaining"] == 2000
    assert result["status"] == "warning"


@allure.story("budget_status — статус бюджета")
@allure.title("Ровно 100% → warning, остаток 0")
def test_budget_status_exactly_at_limit_is_warning():
    result = budget_status(10000, 10000)
    assert result["usage_percent"] == 100.0
    assert result["remaining"] == 0
    assert result["status"] == "warning"


@allure.story("budget_status — статус бюджета")
@allure.title("Превышение лимита → over")
def test_budget_status_over():
    result = budget_status(10000, 10500)
    assert result["remaining"] == -500
    assert result["usage_percent"] == 105.0
    assert result["status"] == "over"


@allure.story("budget_status — статус бюджета")
@allure.title("Лимит ≤ 0 → ошибка")
@allure.severity(allure.severity_level.MINOR)
def test_budget_status_non_positive_limit_raises():
    with pytest.raises(CalculationError):
        budget_status(0, 100)


@allure.story("budget_status — статус бюджета")
@allure.title("Отрицательные расходы → ошибка")
@allure.severity(allure.severity_level.MINOR)
def test_budget_status_negative_spent_raises():
    with pytest.raises(CalculationError):
        budget_status(1000, -1)


# ---------- average_per_day / projected_month_expense ----------

@allure.story("average_per_day — средний расход в день")
@allure.title("Средний расход в день")
def test_average_per_day():
    assert average_per_day(3000, 30) == 100.0


@allure.story("average_per_day — средний расход в день")
@allure.title("Средний расход округляется")
def test_average_per_day_rounds():
    assert average_per_day(1000, 3) == 333.33


@allure.story("average_per_day — средний расход в день")
@allure.title("0 дней → ошибка")
@allure.severity(allure.severity_level.MINOR)
def test_average_per_day_non_positive_days_raises():
    with pytest.raises(CalculationError):
        average_per_day(1000, 0)


@allure.story("projected_month_expense — прогноз на месяц")
@allure.title("Прогноз расходов на 30 дней")
def test_projected_month_expense():
    assert projected_month_expense(3000, 30) == 3000.0


@allure.story("projected_month_expense — прогноз на месяц")
@allure.title("Пересчёт на горизонт 30 дней")
def test_projected_month_expense_recalculates_to_horizon():
    # 3100 рублей за 31 день — это 100 рублей в день, то есть 3000 рублей за 30 дней
    assert projected_month_expense(3100, 31) == 3000.0


@allure.story("projected_month_expense — прогноз на месяц")
@allure.title("0 дней → ошибка")
@allure.severity(allure.severity_level.MINOR)
def test_projected_month_expense_non_positive_days_raises():
    with pytest.raises(CalculationError):
        projected_month_expense(1000, 0)


# ---------- top_categories_with_share ----------

@allure.story("top_categories_with_share — топ категорий")
@allure.title("Сортировка по убыванию и доли")
def test_top_categories_orders_desc_and_computes_share():
    rows = [("food", 500), ("transport", 300), ("cafe", 150), ("health", 50)]
    result = top_categories_with_share(rows, limit=2)
    assert result == [
        {"category": "food", "amount": 500, "share_percent": 50.0},
        {"category": "transport", "amount": 300, "share_percent": 30.0},
    ]


@allure.story("top_categories_with_share — топ категорий")
@allure.title("Равные суммы — по алфавиту")
def test_top_categories_ties_are_sorted_alphabetically():
    rows = [("b", 100), ("a", 100)]
    first = top_categories_with_share(rows, limit=1)
    second = top_categories_with_share([("a", 100), ("b", 100)], limit=1)
    assert first[0]["category"] == "a"
    assert second[0]["category"] == "a"


@allure.story("top_categories_with_share — топ категорий")
@allure.title("Пустой список → пустой результат")
def test_top_categories_empty_rows_return_empty_list():
    assert top_categories_with_share([], limit=3) == []


@allure.story("top_categories_with_share — топ категорий")
@allure.title("Нулевой итог → доля 0")
def test_top_categories_zero_total_gives_zero_share():
    result = top_categories_with_share([("food", 0)], limit=1)
    assert result[0]["share_percent"] == 0.0


@allure.story("top_categories_with_share — топ категорий")
@allure.title("limit ≤ 0 → ошибка")
@allure.severity(allure.severity_level.MINOR)
def test_top_categories_non_positive_limit_raises():
    with pytest.raises(CalculationError):
        top_categories_with_share([("food", 100)], limit=0)


# ---------- month_forecast ----------

@allure.story("month_forecast — прогноз баланса")
@allure.title("Базовый прогноз баланса")
def test_month_forecast_basic():
    result = month_forecast(
        current_balance=10000,
        month_income=50000,
        month_expense=20000,
        elapsed_days=10,
        days_in_month=30,
    )
    assert result == {
        "current_balance": 10000,
        "month_income": 50000,
        "month_expense": 20000,
        "net_flow": 30000,
        "elapsed_days": 10,
        "remaining_days": 20,
        "avg_daily_net": 3000.0,
        "forecast_balance": 70000.0,
    }


@allure.story("month_forecast — прогноз баланса")
@allure.title("Последний день месяца → прогноз = текущий баланс")
def test_month_forecast_on_last_day_returns_current_balance():
    result = month_forecast(5000, 10000, 15000, elapsed_days=30, days_in_month=30)
    assert result["remaining_days"] == 0
    assert result["forecast_balance"] == 5000.0


@allure.story("month_forecast — прогноз баланса")
@allure.title("Отрицательный поток снижает прогноз")
def test_month_forecast_negative_flow_lowers_forecast():
    result = month_forecast(10000, 0, 9000, elapsed_days=10, days_in_month=30)
    assert result["net_flow"] == -9000
    assert result["avg_daily_net"] == -900.0
    assert result["forecast_balance"] == -8000.0


@allure.story("month_forecast — прогноз баланса")
@allure.title("Некорректные дни → ошибка")
@allure.severity(allure.severity_level.MINOR)
def test_month_forecast_invalid_elapsed_days_raises():
    with pytest.raises(CalculationError):
        month_forecast(0, 0, 0, elapsed_days=0, days_in_month=30)
    with pytest.raises(CalculationError):
        month_forecast(0, 0, 0, elapsed_days=31, days_in_month=30)


# ---------- annuity_payment / loan_summary ----------

@allure.story("annuity_payment — аннуитетный платёж")
@allure.title("Аннуитет: 120 000 ₽ под 12% на 12 мес.")
@allure.severity(allure.severity_level.CRITICAL)
def test_annuity_payment_typical_loan():
    # 120 000 под 12% годовых на 12 месяцев
    assert annuity_payment(120000, 12, 12) == 10661.85


@allure.story("annuity_payment — аннуитетный платёж")
@allure.title("Аннуитет при ставке 0%")
def test_annuity_payment_zero_rate():
    assert annuity_payment(12000, 0, 12) == 1000.0


@allure.story("annuity_payment — аннуитетный платёж")
@allure.title("Аннуитет: 300 000 ₽ под 15,9% на 60 мес.")
def test_annuity_payment_smaller_than_interest_rate_check():
    # срок 60 месяцев, ставка 15.9% — считаем, что платёж больше суммы/срок
    payment = annuity_payment(300000, 15.9, 60)
    assert payment == 7279.49
    assert payment > 300000 / 60


@pytest.mark.parametrize(
    "amount, annual_rate, months",
    [
        (-1, 10, 12),
        (1000, 10, 0),
        (1000, -1, 12),
    ],
)
@allure.story("annuity_payment — аннуитетный платёж")
@allure.title("Неверные данные ({amount}, {annual_rate}%, {months} мес.) → ошибка")
@allure.severity(allure.severity_level.MINOR)
def test_annuity_payment_invalid_input_raises(amount, annual_rate, months):
    with pytest.raises(CalculationError):
        annuity_payment(amount, annual_rate, months)


@allure.story("loan_summary — сводка по кредиту")
@allure.title("Сводка по кредиту согласована")
def test_loan_summary_consistency():
    result = loan_summary(120000, 12, 12)
    assert result["monthly_payment"] == 10661.85
    assert result["total_payment"] == 127942.2
    assert result["overpayment"] == 7942.2
    assert result["total_payment"] == round(result["monthly_payment"] * 12, 2)
    assert result["overpayment"] == round(result["total_payment"] - 120000, 2)


@allure.story("loan_summary — сводка по кредиту")
@allure.title("Ставка 0% → переплата 0")
def test_loan_summary_zero_rate_has_no_overpayment():
    result = loan_summary(12000, 0, 12)
    assert result["overpayment"] == 0.0
    assert result["total_payment"] == 12000.0


# ---------- future_value / savings_plan ----------

@allure.story("future_value — будущая стоимость")
@allure.title("0 месяцев → текущая сумма")
def test_future_value_zero_months_returns_current():
    assert future_value(1000, 100, 0.01, 0) == 1000


@allure.story("future_value — будущая стоимость")
@allure.title("Ставка 0% → сумма взносов")
def test_future_value_zero_rate_sums_deposits():
    assert future_value(1000, 100, 0, 5) == 1500


@allure.story("future_value — будущая стоимость")
@allure.title("Капитализация процентов")
def test_future_value_with_capitalization():
    # 10 000 под 1% в месяц на 12 месяцев без взносов: 10000 * 1.01^12
    assert round(future_value(10000, 0, 0.01, 12), 2) == 11268.25


@allure.story("savings_plan — план накоплений")
@allure.title("Точное число месяцев без процентов")
def test_savings_plan_zero_rate_exact_months():
    result = savings_plan(goal=120000, current=0, monthly_deposit=10000, annual_rate=0)
    assert result["months"] == 12
    assert result["years"] == 1.0
    assert result["total_deposited"] == 120000
    assert result["interest_earned"] == 0
    assert result["final_amount"] == 120000


@allure.story("savings_plan — план накоплений")
@allure.title("Округление месяцев вверх")
def test_savings_plan_zero_rate_rounds_months_up():
    result = savings_plan(goal=125000, current=0, monthly_deposit=10000, annual_rate=0)
    assert result["months"] == 13
    assert result["final_amount"] == 130000


@allure.story("savings_plan — план накоплений")
@allure.title("Проценты сокращают срок")
def test_savings_plan_with_interest_finishes_earlier_than_without():
    with_interest = savings_plan(goal=120000, current=0, monthly_deposit=10000, annual_rate=12)
    without_interest = savings_plan(goal=120000, current=0, monthly_deposit=10000, annual_rate=0)
    assert with_interest["months"] <= without_interest["months"]
    assert with_interest["interest_earned"] > 0


@allure.story("savings_plan — план накоплений")
@allure.title("План под 12%: точные значения")
@allure.severity(allure.severity_level.CRITICAL)
def test_savings_plan_with_interest_exact_values():
    result = savings_plan(goal=120000, current=0, monthly_deposit=10000, annual_rate=12)
    assert result["months"] == 12
    assert result["final_amount"] == 126825.03
    assert result["total_deposited"] == 120000
    assert result["interest_earned"] == 6825.03
    assert result["final_amount"] >= result["target"]


@allure.story("savings_plan — план накоплений")
@allure.title("Цель уже достигнута → 0 месяцев")
def test_savings_plan_current_already_reaches_goal():
    result = savings_plan(goal=50000, current=60000, monthly_deposit=1000, annual_rate=10)
    assert result["months"] == 0
    assert result["final_amount"] == 60000
    assert result["total_deposited"] == 0
    assert result["interest_earned"] == 0


@allure.story("savings_plan — план накоплений")
@allure.title("Только проценты: удвоение за 70 месяцев")
def test_savings_plan_only_interest_no_deposits_doubles_money():
    # 100 000 под 12% годовых без взносов: 100000 * 1.01^70 ≈ 200 676
    result = savings_plan(goal=200000, current=100000, monthly_deposit=0, annual_rate=12)
    assert result["months"] == 70
    assert result["total_deposited"] == 0
    assert result["final_amount"] == 200676.34
    assert result["interest_earned"] == 100676.34


@allure.story("savings_plan — план накоплений")
@allure.title("Без процентов и взносов → ошибка")
def test_savings_plan_impossible_without_rate_and_deposits():
    with pytest.raises(CalculationError):
        savings_plan(goal=100000, current=0, monthly_deposit=0, annual_rate=0)


@allure.story("savings_plan — план накоплений")
@allure.title("Срок больше 100 лет → ошибка")
def test_savings_plan_impossible_over_100_years():
    with pytest.raises(CalculationError):
        savings_plan(goal=100_000_000, current=0, monthly_deposit=1, annual_rate=0)


@allure.story("savings_plan — план накоплений")
@allure.title("Цель ≤ 0 → ошибка")
@allure.severity(allure.severity_level.MINOR)
def test_savings_plan_invalid_goal_raises():
    with pytest.raises(CalculationError):
        savings_plan(goal=0, current=0, monthly_deposit=1000, annual_rate=0)
