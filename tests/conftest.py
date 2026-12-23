"""Общие фикстуры для тестов.

Каждый тест получает:
  * db_session — пустую in-memory SQLite-базу (не трогает реальный файл fincalc.db);
  * client      — TestClient, у которого зависимость get_db подменена на db_session;
  * add_transaction — маленький помощник, чтобы добавлять операции через API.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",  # база в памяти — живёт только пока выполняется тест
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)  # без `with`, чтобы не запускать lifespan и не создавать файл БД
    try:
        yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture()
def add_transaction(client):
    """Добавляет операцию через POST /api/v1/transactions и возвращает JSON ответа."""

    def _add(tx_type: str, category: str, amount: float, comment: str | None = None) -> dict:
        payload: dict = {"type": tx_type, "category": category, "amount": amount}
        if comment is not None:
            payload["comment"] = comment
        response = client.post("/api/v1/transactions", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    return _add
