"""Тесты метода 1: POST /api/v1/transactions."""
from __future__ import annotations

import allure


pytestmark = [
    allure.epic("FinCalc API"),
    allure.feature("Операции"),
    allure.story("POST /api/v1/transactions"),
    allure.tag("api"),
]


@allure.title("Доход: 201 и баланс после операции")
@allure.severity(allure.severity_level.CRITICAL)
def test_create_income_returns_balance_after(client):
    response = client.post(
        "/api/v1/transactions",
        json={"type": "income", "category": "зарплата", "amount": 10000, "comment": "Аванс"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["id"] > 0
    assert data["type"] == "income"
    assert data["category"] == "зарплата"
    assert data["amount"] == 10000
    assert data["comment"] == "Аванс"
    assert data["balance_after"] == 10000.0
    assert data["created_at"]


@allure.title("Расход уменьшает баланс")
@allure.severity(allure.severity_level.CRITICAL)
def test_create_expense_reduces_balance(client, add_transaction):
    add_transaction("income", "salary", 10000)
    data = add_transaction("expense", "food", 2500.55)
    assert data["balance_after"] == 7499.45


@allure.title("Баланс после операции накапливается по всем операциям")
def test_balance_after_accumulates_over_several_operations(client, add_transaction):
    first = add_transaction("income", "salary", 50000)
    second = add_transaction("expense", "food", 12000.5)
    third = add_transaction("expense", "transport", 499.5)

    assert first["balance_after"] == 50000.0
    assert second["balance_after"] == 37999.5
    assert third["balance_after"] == 37500.0


@allure.title("Комментарий необязателен")
@allure.severity(allure.severity_level.MINOR)
def test_comment_is_optional(client):
    response = client.post(
        "/api/v1/transactions",
        json={"type": "expense", "category": "food", "amount": 100},
    )
    assert response.status_code == 201
    assert response.json()["comment"] is None


@allure.title("Категория обрезается от пробелов")
@allure.severity(allure.severity_level.MINOR)
def test_category_is_trimmed(client):
    response = client.post(
        "/api/v1/transactions",
        json={"type": "expense", "category": "  food  ", "amount": 100},
    )
    assert response.status_code == 201
    assert response.json()["category"] == "food"


@allure.title("Нулевая сумма → 422")
def test_zero_amount_is_rejected(client):
    response = client.post(
        "/api/v1/transactions",
        json={"type": "expense", "category": "food", "amount": 0},
    )
    assert response.status_code == 422


@allure.title("Отрицательная сумма → 422")
def test_negative_amount_is_rejected(client):
    response = client.post(
        "/api/v1/transactions",
        json={"type": "expense", "category": "food", "amount": -100},
    )
    assert response.status_code == 422


@allure.title("Неизвестный тип операции → 422")
def test_unknown_type_is_rejected(client):
    response = client.post(
        "/api/v1/transactions",
        json={"type": "transfer", "category": "food", "amount": 100},
    )
    assert response.status_code == 422


@allure.title("Пустая категория → 422")
def test_empty_category_is_rejected(client):
    response = client.post(
        "/api/v1/transactions",
        json={"type": "expense", "category": "", "amount": 100},
    )
    assert response.status_code == 422


@allure.title("Отклонённая операция не попадает в БД")
def test_rejected_operation_is_not_saved(client):
    client.post("/api/v1/transactions", json={"type": "expense", "category": "food", "amount": -5})
    balance = client.get("/api/v1/balance").json()
    assert balance["operations_count"] == 0
    assert balance["balance"] == 0.0
