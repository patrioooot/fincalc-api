"""Тесты методов 6–8: аналитика (средний расход, топ категорий, прогноз)."""
from __future__ import annotations

import allure

from calendar import monthrange
from datetime import timedelta

from app.models import Transaction, utcnow
from app.services import month_bounds


# ---------- GET /api/v1/analytics/daily-average ----------

pytestmark = [
    allure.epic("FinCalc API"),
    allure.feature("Аналитика"),
    allure.tag("api"),
]


@allure.story("GET /api/v1/analytics/daily-average")
@allure.title("Средний расход: пустая БД")
def test_daily_average_on_empty_database(client):
    data = client.get("/api/v1/analytics/daily-average").json()
    assert data["days"] == 30
    assert data["total_expense"] == 0.0
    assert data["average_per_day"] == 0.0
    assert data["projected_expense_30_days"] == 0.0
    assert data["operations_count"] == 0


@allure.story("GET /api/v1/analytics/daily-average")
@allure.title("Средний расход: считаются только расходы")
@allure.severity(allure.severity_level.CRITICAL)
def test_daily_average_sums_only_expenses(client, add_transaction):
    add_transaction("expense", "food", 3000)
    add_transaction("expense", "transport", 1500)
    add_transaction("income", "salary", 10000)  # доход не учитывается

    data = client.get("/api/v1/analytics/daily-average", params={"days": 30}).json()
    assert data["total_expense"] == 4500.0
    assert data["average_per_day"] == 150.0          # 4500 / 30
    assert data["projected_expense_30_days"] == 4500.0
    assert data["operations_count"] == 2


@allure.story("GET /api/v1/analytics/daily-average")
@allure.title("Средний расход: учитывается период days")
def test_daily_average_respects_period(client, db_session):
    old = utcnow() - timedelta(days=40)
    db_session.add(Transaction(type="expense", category="food", amount=5000, created_at=old))
    db_session.commit()

    last_30 = client.get("/api/v1/analytics/daily-average", params={"days": 30}).json()
    last_60 = client.get("/api/v1/analytics/daily-average", params={"days": 60}).json()

    assert last_30["total_expense"] == 0.0
    assert last_60["total_expense"] == 5000.0
    assert last_60["average_per_day"] == 83.33  # 5000 / 60


@allure.story("GET /api/v1/analytics/daily-average")
@allure.title("Средний расход: days вне 1..365 → 422")
@allure.severity(allure.severity_level.MINOR)
def test_daily_average_validates_days(client):
    assert client.get("/api/v1/analytics/daily-average", params={"days": 0}).status_code == 422
    assert client.get("/api/v1/analytics/daily-average", params={"days": 366}).status_code == 422


# ---------- GET /api/v1/analytics/top-categories ----------

@allure.story("GET /api/v1/analytics/top-categories")
@allure.title("Топ категорий: сортировка и доли %")
@allure.severity(allure.severity_level.CRITICAL)
def test_top_categories_orders_and_computes_shares(client, add_transaction):
    add_transaction("expense", "food", 500)
    add_transaction("expense", "transport", 300)
    add_transaction("expense", "cafe", 150)
    add_transaction("expense", "health", 50)
    add_transaction("income", "food", 9999)  # доход игнорируется

    data = client.get("/api/v1/analytics/top-categories", params={"limit": 2}).json()
    assert data["total_expense"] == 1000.0
    assert data["items"] == [
        {"category": "food", "amount": 500.0, "share_percent": 50.0},
        {"category": "transport", "amount": 300.0, "share_percent": 30.0},
    ]


@allure.story("GET /api/v1/analytics/top-categories")
@allure.title("Топ категорий: суммирует одинаковые категории")
def test_top_categories_merges_same_category(client, add_transaction):
    add_transaction("expense", "food", 400)
    add_transaction("expense", "food", 600)
    add_transaction("expense", "transport", 500)

    data = client.get("/api/v1/analytics/top-categories", params={"limit": 1}).json()
    assert data["items"] == [{"category": "food", "amount": 1000.0, "share_percent": 66.67}]


@allure.story("GET /api/v1/analytics/top-categories")
@allure.title("Топ категорий: по умолчанию 3 категории")
@allure.severity(allure.severity_level.MINOR)
def test_top_categories_default_limit_is_three(client, add_transaction):
    for category in ["a", "b", "c", "d"]:
        add_transaction("expense", category, 100)
    data = client.get("/api/v1/analytics/top-categories").json()
    assert len(data["items"]) == 3


@allure.story("GET /api/v1/analytics/top-categories")
@allure.title("Топ категорий: старые расходы не учитываются")
def test_top_categories_ignores_old_expenses(client, db_session):
    db_session.add(
        Transaction(
            type="expense",
            category="food",
            amount=7777,
            created_at=utcnow() - timedelta(days=45),
        )
    )
    db_session.commit()

    data = client.get("/api/v1/analytics/top-categories", params={"days": 30}).json()
    assert data["items"] == []
    assert data["total_expense"] == 0.0


@allure.story("GET /api/v1/analytics/top-categories")
@allure.title("Топ категорий: некорректные days/limit → 422")
@allure.severity(allure.severity_level.MINOR)
def test_top_categories_validates_params(client):
    assert client.get("/api/v1/analytics/top-categories", params={"days": 0}).status_code == 422
    assert client.get("/api/v1/analytics/top-categories", params={"limit": 0}).status_code == 422


# ---------- GET /api/v1/analytics/forecast ----------

@allure.story("GET /api/v1/analytics/forecast")
@allure.title("Прогноз: пустая БД")
def test_forecast_on_empty_database(client):
    now = utcnow()
    days_in_month = monthrange(now.year, now.month)[1]

    data = client.get("/api/v1/analytics/forecast").json()
    assert data["current_balance"] == 0.0
    assert data["month_income"] == 0.0
    assert data["month_expense"] == 0.0
    assert data["net_flow"] == 0.0
    assert data["avg_daily_net"] == 0.0
    assert data["forecast_balance"] == 0.0
    assert data["elapsed_days"] == now.day
    assert data["remaining_days"] == days_in_month - now.day


@allure.story("GET /api/v1/analytics/forecast")
@allure.title("Прогноз: формула и согласованность полей")
@allure.severity(allure.severity_level.CRITICAL)
def test_forecast_formula_and_consistency(client, add_transaction):
    now = utcnow()
    days_in_month = monthrange(now.year, now.month)[1]

    add_transaction("income", "salary", 30000)
    add_transaction("expense", "food", 10000)

    data = client.get("/api/v1/analytics/forecast").json()

    elapsed = now.day
    remaining = days_in_month - now.day
    net_flow = 20000.0
    expected_forecast = round(20000.0 + net_flow / elapsed * remaining, 2)

    assert data["elapsed_days"] == elapsed
    assert data["remaining_days"] == remaining
    assert data["month_income"] == 30000.0
    assert data["month_expense"] == 10000.0
    assert data["net_flow"] == net_flow
    assert data["avg_daily_net"] == round(net_flow / elapsed, 2)
    assert data["forecast_balance"] == expected_forecast
    assert data["current_balance"] == 20000.0


@allure.story("GET /api/v1/analytics/forecast")
@allure.title("Прогноз: прошлый месяц не входит в оборот месяца")
def test_forecast_ignores_previous_month_in_month_totals(client, db_session):
    start_of_month, _ = month_bounds()
    db_session.add(
        Transaction(
            type="income",
            category="salary",
            amount=5000,
            created_at=start_of_month - timedelta(days=1),
        )
    )
    db_session.commit()

    data = client.get("/api/v1/analytics/forecast").json()
    # в текущем месяце операций нет...
    assert data["month_income"] == 0.0
    assert data["month_expense"] == 0.0
    # ...но общий баланс учитывает прошлую операцию
    assert data["current_balance"] == 5000.0
    assert data["forecast_balance"] == 5000.0
