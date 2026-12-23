"""Общие фикстуры для тестов.

Каждый тест получает:
  * db_session — пустую in-memory SQLite-базу (не трогает реальный файл fincalc.db);
  * client      — TestClient, у которого зависимость get_db подменена на db_session;
  * add_transaction — маленький помощник, чтобы добавлять операции через API.

Интеграция с Allure:
  * AllureTestClient оборачивает каждый HTTP-вызов в шаг отчёта и прикладывает
    параметры, тело запроса и ответ сервера (для REST API это аналог скриншота
    при падении UI-теста: если проверка не прошла, видно, что именно вернул сервер);
  * фикстура allure_environment добавляет в отчёт блок Environment и категории дефектов.
"""
from __future__ import annotations

import json
import platform
from pathlib import Path

import allure
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


class AllureTestClient(TestClient):
    """TestClient, который пишет в Allure-отчёт каждый запрос и каждый ответ."""

    def request(self, method, url, *args, **kwargs):  # type: ignore[override]
        with allure.step(f"{method.upper()} {url}"):
            if kwargs.get("params"):
                allure.attach(
                    json.dumps(kwargs["params"], ensure_ascii=False, indent=2),
                    name="Query-параметры",
                    attachment_type=allure.attachment_type.JSON,
                )
            if kwargs.get("json") is not None:
                allure.attach(
                    json.dumps(kwargs["json"], ensure_ascii=False, indent=2),
                    name="Тело запроса",
                    attachment_type=allure.attachment_type.JSON,
                )

            response = super().request(method, url, *args, **kwargs)

            try:
                body = json.dumps(response.json(), ensure_ascii=False, indent=2)
                attachment_type = allure.attachment_type.JSON
            except ValueError:
                body = response.text
                attachment_type = allure.attachment_type.TEXT
            allure.attach(body, name=f"Ответ: HTTP {response.status_code}", attachment_type=attachment_type)
            return response


@pytest.fixture(scope="session", autouse=True)
def allure_environment(request):
    """Дописывает в папку результатов environment.properties и categories.json."""
    report_dir = getattr(request.config.option, "allure_report_dir", None)
    if not report_dir:
        return

    results_dir = Path(report_dir)
    results_dir.mkdir(parents=True, exist_ok=True)

    # Java-парсер .properties читает файл как ISO-8859-1 и режет ключи по пробелам,
    # поэтому ключи и значения пишем только латиницей без пробелов.
    (results_dir / "environment.properties").write_text(
        "\n".join(
            [
                "Project=FinCalc API",
                "API_version=1.0.0",
                f"Python={platform.python_version()}",
                f"OS={platform.system()} {platform.release()}",
                "Framework=FastAPI",
                "Database=SQLite_in-memory_(tests)",
                "Base_URL=/api/v1",
            ]
        ),
        encoding="utf-8",
    )

    categories = [
        {"name": "Падение проверки (failed)", "matchedStatuses": ["failed"]},
        {"name": "Ошибка в тесте (broken)", "matchedStatuses": ["broken"]},
        {"name": "Пропущенный тест (skipped)", "matchedStatuses": ["skipped"]},
    ]
    (results_dir / "categories.json").write_text(
        json.dumps(categories, ensure_ascii=False, indent=2), encoding="utf-8"
    )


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
    test_client = AllureTestClient(app)  # без `with`, чтобы не запускать lifespan и не создавать файл БД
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
