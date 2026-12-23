# FinCalc API — учебный проект по тестированию

REST API для учёта личных финансов: **10 методов с расчётами внутри**, база данных SQLite (SQLAlchemy),
**103 автотеста** (pytest) и всё готово к выкладке на хостинг.

- Стек: Python 3.12+, FastAPI, SQLAlchemy 2, Pydantic 2, SQLite, pytest + httpx
- Документация Swagger доступна прямо в браузере: `/docs`
- Все расчёты вынесены в чистые функции (`app/calculations.py`) и покрыты unit-тестами

## Структура проекта

```
fincalc-api/
├── app/
│   ├── main.py            # создание FastAPI-приложения, обработка ошибок, роутеры
│   ├── database.py        # подключение к БД, сессия, get_db()
│   ├── models.py          # ORM-таблицы: transactions, budgets, currency_rates, loan_calculations
│   ├── schemas.py         # Pydantic-схемы запросов/ответов
│   ├── services.py        # запросы к БД (суммы, баланс, границы месяца)
│   ├── calculations.py    # чистые функции с формулами (без БД и FastAPI)
│   ├── seed.py            # демо-данные при первом запуске
│   └── routers/
│       ├── transactions.py  # метод 1
│       ├── balance.py       # методы 2–3
│       ├── budgets.py       # методы 4–5
│       ├── analytics.py     # методы 6–8
│       └── calculators.py   # методы 9–10
├── tests/
│   ├── conftest.py               # фикстуры: in-memory БД, TestClient, помощник add_transaction
│   ├── test_calculations.py      # 50 unit-тестов чистых формул
│   ├── test_api_transactions.py
│   ├── test_api_balance.py
│   ├── test_api_budgets.py
│   ├── test_api_analytics.py
│   └── test_api_calculators.py
├── requirements.txt
├── pytest.ini
├── Dockerfile             # для любого хостинга с Docker
├── render.yaml            # готовый blueprint для Render.com
└── .python-version
```

## 10 методов API

Все данные — в рублях. Базовый URL: `/api/v1`.

| № | Метод | URL | Что считает |
|---|-------|-----|-------------|
| 1 | POST | `/transactions` | добавляет операцию и **баланс после неё**: `balance ± amount` |
| 2 | GET | `/balance` | доходы, расходы, баланс и **норма сбережений**: `(income - expense) / income * 100` |
| 3 | GET | `/balance/convert?currency=USD` | **конвертация баланса** по курсу из БД: `balance / rate_to_base` |
| 4 | PUT | `/budgets/{category}` | ставит месячный лимит и сразу считает **остаток, % использования, статус** |
| 5 | GET | `/budgets` | статусы всех бюджетов за текущий месяц + итоги |
| 6 | GET | `/analytics/daily-average?days=30` | **средний расход в день** и прогноз расходов на 30 дней |
| 7 | GET | `/analytics/top-categories?days=30&limit=3` | топ категорий расходов с **долями в %** |
| 8 | GET | `/analytics/forecast` | **прогноз баланса на конец месяца** по среднему чистому потоку |
| 9 | POST | `/loans/calculate` | **аннуитетный платёж**, итоговая выплата, переплата (сохраняется в БД) |
| 10 | POST | `/savings/plan` | **сколько месяцев копить на цель** с учётом процентов и взносов |

Плюс служебный `GET /health` — для проверки, что сервис жив (его используют хостинги).

### Формулы

- **Аннуитет (метод 9):** `payment = P * r / (1 - (1 + r)^(-n))`, где `P` — сумма, `r = annual_rate / 100 / 12`, `n` — месяцы.
  `total_payment = payment * n`, `overpayment = total_payment - P`. При ставке 0: `payment = P / n`.
- **Накопления (метод 10):** если ставка 0 — `months = ceil((goal - current) / monthly_deposit)`.
  Если ставка > 0 — решаем уравнение будущей стоимости `FV = current*(1+r)^n + M*((1+r)^n - 1)/r = goal` относительно `n`:
  `n = ln((goal + M/r) / (current + M/r)) / ln(1 + r)`, округляем вверх. Если цель недостижима (нет ни взносов, ни процентов) — ответ `422` с текстом ошибки.
- **Бюджеты (методы 4–5):** `remaining = limit - spent`, `usage_percent = spent / limit * 100`.
  Статус: `ok` (< 80%), `warning` (80–100% включительно), `over` (> 100%). Учитываются только **расходы** за **текущий календарный месяц**.
- **Прогноз (метод 8):** `avg_daily_net = (month_income - month_expense) / elapsed_days`,
  `forecast_balance = current_balance + avg_daily_net * remaining_days`.

## Запуск локально

```bash
cd fincalc-api
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn app.main:app --reload
```

Открыть в браузере:
- http://127.0.0.1:8000/docs — Swagger UI (можно нажимать «Try it out»)
- http://127.0.0.1:8000/redoc — ReDoc
- http://127.0.0.1:8000/health — проверка

При первом запуске автоматически создаётся файл `fincalc.db` и заполняется демо-данными
(курсы валют, ~40 операций за последние 25 дней, 4 бюджета) — чтобы все методы сразу что-то считали.

Переменные окружения:
- `DATABASE_URL` — адрес БД (по умолчанию `sqlite:///./fincalc.db`; можно указать PostgreSQL: `postgresql+psycopg://...`, добавив `psycopg[binary]` в requirements)
- `SEED_DEMO=0` — отключить демо-данные (курсы валют всё равно добавятся)

### Примеры запросов (curl)

```bash
# 1. добавить расход
curl -X POST http://127.0.0.1:8000/api/v1/transactions \
  -H "Content-Type: application/json" \
  -d '{"type":"expense","category":"кафе","amount":450.5,"comment":"кофе"}'

# 2–3. баланс и конвертация
curl http://127.0.0.1:8000/api/v1/balance
curl "http://127.0.0.1:8000/api/v1/balance/convert?currency=USD"

# 4–5. бюджет
curl -X PUT http://127.0.0.1:8000/api/v1/budgets/кафе \
  -H "Content-Type: application/json" -d '{"limit_amount": 6000}'
curl http://127.0.0.1:8000/api/v1/budgets

# 6–8. аналитика
curl "http://127.0.0.1:8000/api/v1/analytics/daily-average?days=30"
curl "http://127.0.0.1:8000/api/v1/analytics/top-categories?days=30&limit=3"
curl http://127.0.0.1:8000/api/v1/analytics/forecast

# 9. кредит
curl -X POST http://127.0.0.1:8000/api/v1/loans/calculate \
  -H "Content-Type: application/json" \
  -d '{"amount":300000,"annual_rate":15.9,"months":60}'

# 10. накопления
curl -X POST http://127.0.0.1:8000/api/v1/savings/plan \
  -H "Content-Type: application/json" \
  -d '{"goal":120000,"current":0,"monthly_deposit":10000,"annual_rate":12}'
```

## Тесты

```bash
pytest                    # все 103 теста
pytest -v                 # подробно, с названиями
pytest tests/test_calculations.py   # только формулы
pytest -k budget          # только тесты про бюджеты
```

Что покрыто:

- **Unit-тесты формул** (`test_calculations.py`, 50 тестов): аннуитет (обычный, нулевая ставка, неверные входные данные),
  план накоплений (нулевая ставка, с процентами, цель уже достигнута, недостижимая цель, > 100 лет),
  статусы бюджетов на границах (79.99% → ok, ровно 80% → warning, ровно 100% → warning, 100.01% → over),
  доли категорий, прогноз (в т.ч. на последний день месяца и при отрицательном потоке), округления.
- **Тесты API** (53 теста): каждый из 10 методов — успешные сценарии, граничные случаи и ошибки валидации (422),
  404 для неизвестной валюты, проверка что отказ валидации не пишет мусор в БД, проверка что расчёт кредита реально сохранён в таблицу,
  проверка что бюджеты/аналитика учитывают только текущий месяц и только расходы.

Как устроены тесты: фикстура `db_session` создаёт **отдельную SQLite-базу в памяти** на каждый тест,
а `client` подменяет зависимость `get_db` (`app.dependency_overrides`) — реальный файл `fincalc.db` тесты не трогают.

## Выкладка на хостинг

### Вариант 1: Render.com (бесплатно, проще всего)

1. Залей проект в репозиторий на GitHub (файл `fincalc.db` и `__pycache__` не коммитить — они в `.gitignore`).
2. Зарегистрируйся на https://render.com (вход через GitHub).
3. **New → Web Service** → выбрать репозиторий.
   - Runtime: Python
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Instance Type: Free
   - Environment Variables: `PYTHON_VERSION=3.12.7`, `SEED_DEMO=1`
4. Либо проще: **New → Blueprint** и указать репозиторий — Render сам прочитает `render.yaml`.
5. Через 2–3 минуты сервис будет доступен по адресу вида `https://fincalc-api.onrender.com`.
   Документация: `https://fincalc-api.onrender.com/docs`.

Нюансы бесплатного тарифа Render: сервис «засыпает» после ~15 минут простоя (первый запрос после сна отвечает 30–60 секунд),
а диск временный — после передеплоя база пересоздаётся с демо-данными. Для сдачи задания это нормально.

### Вариант 2: любой хостинг с Docker (VPS, Amvera, Timeweb Cloud, Railway, Fly.io)

В проекте есть `Dockerfile`:

```bash
docker build -t fincalc-api .
docker run -p 8000:8000 fincalc-api
```

На хостинге достаточно указать репозиторий (или загрузить архив) — он соберёт образ и запустит контейнер.
Порт задаётся переменной `PORT` (по умолчанию 8000).

### Вариант 3: просто показать преподавателю с ноутбука

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

и открыть `http://<ваш-ip>:8000/docs`.

## Возможные вопросы преподавателя

- **Почему SQLite?** Не требует установки сервера БД, файл создаётся сам. Код через `DATABASE_URL` готов к PostgreSQL — нужно только поменять URL и добавить драйвер.
- **Где именно «расчёт внутри»?** В `app/calculations.py` — чистые функции; роутеры берут данные из БД, вызывают функцию и возвращают результат. Так формулы тестируются отдельно от HTTP и БД.
- **Чем unit-тесты отличаются от тестов API?** `test_calculations.py` проверяет только математику (быстро, без БД). Остальные файлы — интеграционные: HTTP-запрос → валидация → БД (в памяти) → расчёт → JSON.
- **Что происходит при неверных данных?** Pydantic возвращает 422 (например, отрицательная сумма), `CalculationError` — 422 с понятным текстом (например, цель недостижима), неизвестная валюта — 404.
- **Деньги во float — это точно?** Для учебного проекта допустимо; в продакшене суммы хранят в копейках (int) или `Decimal`/`Numeric`, чтобы избежать погрешностей округления. Все ответы округляются до 2 знаков (`round`).
