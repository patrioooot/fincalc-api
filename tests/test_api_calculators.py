"""Тесты методов 9–10: кредитный калькулятор и план накоплений."""
from __future__ import annotations

import allure

from sqlalchemy import func, select

from app.models import LoanCalculation


# ---------- POST /api/v1/loans/calculate ----------

pytestmark = [
    allure.epic("FinCalc API"),
    allure.feature("Калькуляторы"),
    allure.tag("api"),
]


@allure.story("POST /api/v1/loans/calculate")
@allure.title("Кредит: аннуитетный платёж и переплата")
@allure.severity(allure.severity_level.CRITICAL)
def test_loan_calculation_returns_annuity_values(client):
    response = client.post(
        "/api/v1/loans/calculate",
        json={"amount": 120000, "annual_rate": 12, "months": 12},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["monthly_payment"] == 10661.85
    assert data["total_payment"] == 127942.2
    assert data["overpayment"] == 7942.2
    assert data["id"] > 0
    assert data["created_at"]


@allure.story("POST /api/v1/loans/calculate")
@allure.title("Кредит под 0%: платёж = сумма / срок")
def test_loan_zero_rate(client):
    response = client.post(
        "/api/v1/loans/calculate",
        json={"amount": 12000, "annual_rate": 0, "months": 12},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["monthly_payment"] == 1000.0
    assert data["total_payment"] == 12000.0
    assert data["overpayment"] == 0.0


@allure.story("POST /api/v1/loans/calculate")
@allure.title("Кредит: расчёт сохраняется в БД")
@allure.severity(allure.severity_level.CRITICAL)
def test_loan_calculation_is_saved_to_database(client, db_session):
    response = client.post(
        "/api/v1/loans/calculate",
        json={"amount": 300000, "annual_rate": 15.9, "months": 60},
    )
    data = response.json()

    count = db_session.scalar(select(func.count()).select_from(LoanCalculation))
    assert count == 1

    record = db_session.scalar(select(LoanCalculation).where(LoanCalculation.id == data["id"]))
    assert record is not None
    assert record.amount == 300000
    assert record.annual_rate == 15.9
    assert record.months == 60
    assert record.monthly_payment == data["monthly_payment"] == 7279.49
    assert record.total_payment == 436769.4
    assert record.overpayment == 136769.4


@allure.story("POST /api/v1/loans/calculate")
@allure.title("Кредит: история расчётов накапливается")
def test_loan_history_accumulates(client, db_session):
    for months in (6, 12, 24):
        client.post(
            "/api/v1/loans/calculate",
            json={"amount": 100000, "annual_rate": 10, "months": months},
        )
    assert db_session.scalar(select(func.count()).select_from(LoanCalculation)) == 3


@allure.story("POST /api/v1/loans/calculate")
@allure.title("Кредит: неверные входные данные → 422")
def test_loan_validation(client):
    bad_payloads = [
        {"amount": 0, "annual_rate": 10, "months": 12},
        {"amount": -100, "annual_rate": 10, "months": 12},
        {"amount": 10000, "annual_rate": -1, "months": 12},
        {"amount": 10000, "annual_rate": 101, "months": 12},
        {"amount": 10000, "annual_rate": 10, "months": 0},
        {"amount": 10000, "annual_rate": 10, "months": 601},
    ]
    for payload in bad_payloads:
        assert client.post("/api/v1/loans/calculate", json=payload).status_code == 422, payload


# ---------- POST /api/v1/savings/plan ----------

@allure.story("POST /api/v1/savings/plan")
@allure.title("Накопления под 0%: месяцы = ceil(остаток / взнос)")
@allure.severity(allure.severity_level.CRITICAL)
def test_savings_plan_zero_rate(client):
    response = client.post(
        "/api/v1/savings/plan",
        json={"goal": 120000, "current": 10000, "monthly_deposit": 10000, "annual_rate": 0},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["months"] == 11
    assert data["years"] == 0.92
    assert data["total_deposited"] == 110000
    assert data["interest_earned"] == 0
    assert data["final_amount"] == 120000


@allure.story("POST /api/v1/savings/plan")
@allure.title("Накопления под 12%: проценты сокращают срок")
@allure.severity(allure.severity_level.CRITICAL)
def test_savings_plan_with_interest(client):
    response = client.post(
        "/api/v1/savings/plan",
        json={"goal": 120000, "current": 0, "monthly_deposit": 10000, "annual_rate": 12},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["months"] == 12
    assert data["years"] == 1.0
    assert data["total_deposited"] == 120000
    assert data["interest_earned"] == 6825.03
    assert data["final_amount"] == 126825.03


@allure.story("POST /api/v1/savings/plan")
@allure.title("Накопления: цель уже достигнута → 0 месяцев")
def test_savings_plan_goal_already_reached(client):
    response = client.post(
        "/api/v1/savings/plan",
        json={"goal": 50000, "current": 55000, "monthly_deposit": 1000, "annual_rate": 0},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["months"] == 0
    assert data["final_amount"] == 55000
    assert data["total_deposited"] == 0


@allure.story("POST /api/v1/savings/plan")
@allure.title("Накопления: цель недостижима → 422 с текстом")
def test_savings_plan_impossible_returns_422_with_message(client):
    response = client.post(
        "/api/v1/savings/plan",
        json={"goal": 100000, "current": 0, "monthly_deposit": 0, "annual_rate": 0},
    )
    assert response.status_code == 422
    assert "недостижима" in response.json()["detail"]


@allure.story("POST /api/v1/savings/plan")
@allure.title("Накопления: неверные данные → 422")
def test_savings_plan_validation(client):
    bad_payloads = [
        {"goal": 0, "current": 0, "monthly_deposit": 1000, "annual_rate": 0},
        {"goal": 1000, "current": -1, "monthly_deposit": 1000, "annual_rate": 0},
        {"goal": 1000, "current": 0, "monthly_deposit": -100, "annual_rate": 0},
        {"goal": 1000, "current": 0, "monthly_deposit": 100, "annual_rate": 101},
    ]
    for payload in bad_payloads:
        assert client.post("/api/v1/savings/plan", json=payload).status_code == 422, payload


@allure.story("POST /api/v1/savings/plan")
@allure.title("Накопления: значения по умолчанию")
@allure.severity(allure.severity_level.MINOR)
def test_savings_plan_uses_defaults(client):
    response = client.post("/api/v1/savings/plan", json={"goal": 12000, "monthly_deposit": 1000})
    assert response.status_code == 200
    assert response.json()["months"] == 12


# ---------- служебные эндпоинты ----------

@allure.story("GET /health")
@allure.title("Health-check отвечает ok")
@allure.severity(allure.severity_level.MINOR)
def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
