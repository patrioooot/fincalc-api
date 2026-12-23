"""Тесты методов 4–5: PUT /api/v1/budgets/{category} и GET /api/v1/budgets."""
from __future__ import annotations

import allure

from datetime import timedelta

from sqlalchemy import func, select

from app.models import Budget, Transaction
from app.services import month_bounds


pytestmark = [
    allure.epic("FinCalc API"),
    allure.feature("Бюджеты"),
    allure.tag("api"),
]


@allure.story("PUT /api/v1/budgets/{category}")
@allure.title("PUT: лимит создаётся, статус ok")
@allure.severity(allure.severity_level.CRITICAL)
def test_put_budget_creates_limit_and_empty_status(client):
    response = client.put("/api/v1/budgets/food", json={"limit_amount": 10000})
    assert response.status_code == 200
    assert response.json() == {
        "category": "food",
        "limit_amount": 10000.0,
        "spent": 0.0,
        "remaining": 10000.0,
        "usage_percent": 0.0,
        "status": "ok",
    }


@allure.story("PUT /api/v1/budgets/{category}")
@allure.title("PUT: учитывает расходы месяца (85% → warning)")
@allure.severity(allure.severity_level.CRITICAL)
def test_put_budget_counts_current_month_expenses(client, add_transaction):
    add_transaction("expense", "food", 8500)
    response = client.put("/api/v1/budgets/food", json={"limit_amount": 10000})
    assert response.status_code == 200
    data = response.json()
    assert data["spent"] == 8500.0
    assert data["remaining"] == 1500.0
    assert data["usage_percent"] == 85.0
    assert data["status"] == "warning"


@allure.story("PUT /api/v1/budgets/{category}")
@allure.title("PUT: превышение лимита → over")
def test_put_budget_over_limit(client, add_transaction):
    add_transaction("expense", "food", 12000)
    data = client.put("/api/v1/budgets/food", json={"limit_amount": 10000}).json()
    assert data["remaining"] == -2000.0
    assert data["usage_percent"] == 120.0
    assert data["status"] == "over"


@allure.story("PUT /api/v1/budgets/{category}")
@allure.title("Доход в той же категории не тратит бюджет")
def test_budget_ignores_income_of_same_category(client, add_transaction):
    add_transaction("income", "food", 5000)  # доход в той же категории не тратит бюджет
    data = client.put("/api/v1/budgets/food", json={"limit_amount": 10000}).json()
    assert data["spent"] == 0.0
    assert data["status"] == "ok"


@allure.story("PUT /api/v1/budgets/{category}")
@allure.title("Расходы прошлых месяцев не учитываются")
def test_budget_ignores_previous_months(client, db_session):
    start_of_month, _ = month_bounds()
    db_session.add(
        Transaction(
            type="expense",
            category="food",
            amount=9999,
            created_at=start_of_month - timedelta(days=1),
        )
    )
    db_session.commit()

    data = client.put("/api/v1/budgets/food", json={"limit_amount": 10000}).json()
    assert data["spent"] == 0.0


@allure.story("PUT /api/v1/budgets/{category}")
@allure.title("Повторный PUT обновляет лимит без дублей")
def test_put_budget_updates_existing_limit_without_duplicates(client, db_session):
    client.put("/api/v1/budgets/food", json={"limit_amount": 10000})
    second = client.put("/api/v1/budgets/food", json={"limit_amount": 20000})
    assert second.json()["limit_amount"] == 20000.0

    count = db_session.scalar(select(func.count()).select_from(Budget))
    assert count == 1


@allure.story("PUT /api/v1/budgets/{category}")
@allure.title("Лимит ≤ 0 → 422")
def test_put_budget_rejects_non_positive_limit(client):
    assert client.put("/api/v1/budgets/food", json={"limit_amount": 0}).status_code == 422
    assert client.put("/api/v1/budgets/food", json={"limit_amount": -100}).status_code == 422


@allure.story("GET /api/v1/budgets")
@allure.title("GET: пустой список бюджетов")
def test_list_budgets_empty(client):
    response = client.get("/api/v1/budgets")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total_limit"] == 0.0
    assert data["total_spent"] == 0.0


@allure.story("GET /api/v1/budgets")
@allure.title("GET: статусы ok / warning / over и итоги")
@allure.severity(allure.severity_level.CRITICAL)
def test_list_budgets_returns_statuses_and_totals(client, add_transaction):
    add_transaction("expense", "food", 8500)
    add_transaction("expense", "transport", 6000)

    client.put("/api/v1/budgets/food", json={"limit_amount": 10000})       # 85% -> warning
    client.put("/api/v1/budgets/transport", json={"limit_amount": 5000})   # 120% -> over
    client.put("/api/v1/budgets/cafe", json={"limit_amount": 5000})       # 0% -> ok

    data = client.get("/api/v1/budgets").json()
    statuses = {item["category"]: item["status"] for item in data["items"]}
    assert statuses == {"cafe": "ok", "food": "warning", "transport": "over"}

    assert data["total_limit"] == 20000.0
    assert data["total_spent"] == 14500.0

    food = next(item for item in data["items"] if item["category"] == "food")
    assert food["usage_percent"] == 85.0
    assert food["remaining"] == 1500.0


@allure.story("GET /api/v1/budgets")
@allure.title("GET: период — текущий календарный месяц")
@allure.severity(allure.severity_level.MINOR)
def test_list_budgets_period_is_current_month(client):
    data = client.get("/api/v1/budgets").json()
    start, end = month_bounds()
    assert data["period_start"].startswith(start.strftime("%Y-%m-%dT%H:%M:%S"))
    assert data["period_end"].startswith(end.strftime("%Y-%m-%dT%H:%M:%S"))
