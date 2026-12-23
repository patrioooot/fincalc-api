"""ДЕМО для преподавателя: «а если тест не пройдёт — что будет?»

Тест НАМЕРЕННО падает: он ждёт баланс 1 000 000, а сервер честно возвращает 10 000.
По умолчанию он исключён из обычного прогона маркером `demo_fail` (см. pytest.ini),
поэтому `pytest` по-прежнему даёт «103 passed».

Как показать падение:

    pytest -m demo_fail --reruns 2
    allure serve allure-results

Что будет видно в отчёте Allure:
  * тест красный (failed), в карточке — сообщение assert с фактическим значением
    и трассировка (в каком файле и на какой строке упало);
  * все шаги (allure.step) с вложенными HTTP-вызовами;
  * вложения «Тело запроса» и «Ответ: HTTP 200» — для REST API это аналог
    скриншота при падении UI-теста: сразу видно, что именно вернул сервер
    (balance = 10000.0), и не надо ничего воспроизводить руками;
  * вкладка Retries — 3 попытки (основная + 2 повтора из --reruns 2).
"""
from __future__ import annotations

import allure
import pytest

pytestmark = [
    pytest.mark.demo_fail,
    allure.epic("FinCalc API"),
    allure.feature("Демо: падение теста (для преподавателя)"),
    allure.tag("demo"),
]


@allure.story("Упавший API-тест: вложения вместо скриншота")
@allure.title("Баланс после дохода 10 000 должен быть 1 000 000 (специально неверное ожидание)")
@allure.severity(allure.severity_level.CRITICAL)
def test_demo_failure_shows_request_and_response(client, add_transaction):
    with allure.step("Добавить доход 10 000 (POST /api/v1/transactions)"):
        add_transaction("income", "salary", 10000)

    with allure.step("Запросить баланс (GET /api/v1/balance)"):
        response = client.get("/api/v1/balance")
        allure.attach(
            response.text,
            name="Снимок ответа сервера (аналог скриншота)",
            attachment_type=allure.attachment_type.JSON,
        )

    with allure.step("Проверить (неверное) ожидание — здесь тест упадёт"):
        balance = response.json()["balance"]
        assert balance == 1_000_000, (
            f"Ожидали balance = 1 000 000, а сервер вернул {balance}. "
            "Тест специально падает, чтобы показать отчёт Allure."
        )
