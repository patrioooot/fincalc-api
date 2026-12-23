"""Тесты методов 2–3: GET /api/v1/balance и GET /api/v1/balance/convert."""
from __future__ import annotations

import allure

from app.models import CurrencyRate


pytestmark = [
    allure.epic("FinCalc API"),
    allure.feature("Баланс"),
    allure.tag("api"),
]


@allure.story("GET /api/v1/balance")
@allure.title("Пустая БД: все нули")
@allure.severity(allure.severity_level.CRITICAL)
def test_balance_is_zero_on_empty_database(client):
    response = client.get("/api/v1/balance")
    assert response.status_code == 200
    assert response.json() == {
        "base_currency": "RUB",
        "income": 0.0,
        "expense": 0.0,
        "balance": 0.0,
        "savings_rate_percent": 0.0,
        "operations_count": 0,
    }


@allure.story("GET /api/v1/balance")
@allure.title("Сводка: доходы, расходы, баланс, норма сбережений")
@allure.severity(allure.severity_level.CRITICAL)
def test_balance_summary(client, add_transaction):
    add_transaction("income", "salary", 85000)
    add_transaction("expense", "food", 15000)
    add_transaction("expense", "rent", 25000)

    data = client.get("/api/v1/balance").json()
    assert data["income"] == 85000.0
    assert data["expense"] == 40000.0
    assert data["balance"] == 45000.0
    # (85000 - 40000) / 85000 * 100 = 52.94
    assert data["savings_rate_percent"] == 52.94
    assert data["operations_count"] == 3


@allure.story("GET /api/v1/balance")
@allure.title("Отрицательный баланс и нулевая норма сбережений")
def test_balance_can_be_negative(client, add_transaction):
    add_transaction("expense", "food", 5000)
    data = client.get("/api/v1/balance").json()
    assert data["balance"] == -5000.0
    assert data["savings_rate_percent"] == 0.0  # дохода нет — норма сбережений 0


@allure.story("GET /api/v1/balance/convert")
@allure.title("Конвертация в RUB возвращает ту же сумму")
def test_convert_to_base_currency_returns_same_amount(client, add_transaction):
    add_transaction("income", "salary", 12345.67)
    response = client.get("/api/v1/balance/convert", params={"currency": "RUB"})
    assert response.status_code == 200
    data = response.json()
    assert data["currency"] == "RUB"
    assert data["rate_to_base"] == 1.0
    assert data["balance_converted"] == 12345.67


@allure.story("GET /api/v1/balance/convert")
@allure.title("Конвертация в USD по курсу из БД")
@allure.severity(allure.severity_level.CRITICAL)
def test_convert_to_usd_uses_rate_from_database(client, db_session, add_transaction):
    add_transaction("income", "salary", 9250)
    db_session.add(CurrencyRate(code="USD", rate_to_base=92.5))
    db_session.commit()

    response = client.get("/api/v1/balance/convert", params={"currency": "USD"})
    assert response.status_code == 200
    data = response.json()
    assert data["currency"] == "USD"
    assert data["rate_to_base"] == 92.5
    assert data["balance_base"] == 9250.0
    assert data["balance_converted"] == 100.0


@allure.story("GET /api/v1/balance/convert")
@allure.title("Код валюты регистронезависим")
@allure.severity(allure.severity_level.MINOR)
def test_convert_currency_code_is_case_insensitive(client, db_session):
    db_session.add(CurrencyRate(code="EUR", rate_to_base=100.2))
    db_session.commit()

    response = client.get("/api/v1/balance/convert", params={"currency": "eur"})
    assert response.status_code == 200
    assert response.json()["currency"] == "EUR"


@allure.story("GET /api/v1/balance/convert")
@allure.title("Неизвестная валюта → 404")
def test_convert_unknown_currency_returns_404(client):
    response = client.get("/api/v1/balance/convert", params={"currency": "XYZ"})
    assert response.status_code == 404
    assert "XYZ" in response.json()["detail"]


@allure.story("GET /api/v1/balance/convert")
@allure.title("Код валюты короче 3 букв → 422")
def test_convert_requires_three_letter_code(client):
    response = client.get("/api/v1/balance/convert", params={"currency": "US"})
    assert response.status_code == 422


@allure.story("GET /api/v1/balance/convert")
@allure.title("Без параметра currency → 422")
@allure.severity(allure.severity_level.MINOR)
def test_convert_without_currency_param_returns_422(client):
    response = client.get("/api/v1/balance/convert")
    assert response.status_code == 422
