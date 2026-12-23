# FinCalc API — учебный проект по тестированию

REST API для учёта личных финансов: **10 методов с расчётами внутри**, база данных SQLite (SQLAlchemy),
**103 API-теста** (pytest) + **3 UI-теста** (Gradle, Selenide), отчёты **Allure**, демо «что будет, если тест упадёт» и всё готово к выкладке на хостинг.

- Стек: Python 3.12+, FastAPI, SQLAlchemy 2, Pydantic 2, SQLite, pytest + httpx, allure-pytest
- UI-тесты: Java 17+, Gradle 8, Selenide 7, JUnit 5, allure-junit5, allure-selenide (папка `ui-tests/`)
- Документация Swagger доступна прямо в браузере: `/docs`
- Все расчёты вынесены в чистые функции (`app/calculations.py`) и покрыты unit-тестами
- Отчёт Allure: `allure serve allure-results` (API-тесты) и `./gradlew allureServe` (UI-тесты) — подробности ниже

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
│   ├── conftest.py               # фикстуры: in-memory БД, AllureTestClient (шаги+вложения), окружение Allure
│   ├── test_calculations.py      # 50 unit-тестов чистых формул
│   ├── test_api_transactions.py
│   ├── test_api_balance.py
│   ├── test_api_budgets.py
│   ├── test_api_analytics.py
│   └── test_api_calculators.py
├── ui-tests/                     # UI-автотесты: Gradle + Selenide + Allure (как в видео)
│   ├── build.gradle              # плагин Allure, Selenide, allure-junit5/selenide, aspectjweaver
│   ├── gradlew / gradlew.bat     # Gradle Wrapper (версия Gradle скачается сама)
│   └── src/test/java/com/fincalc/ui/
│       ├── BaseUiTest.java       # настройки Selenide + слушатель Allure (скриншоты при падении)
│       └── SwaggerUiTest.java    # 3 дымовых теста Swagger UI
├── .github/workflows/tests.yml   # CI: pytest + UI-тесты + сборка и публикация Allure-отчёта
├── requirements.txt
├── pytest.ini                    # addopts: --alluredir=allure-results --clean-alluredir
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
pytest                    # все 103 теста (демо-тест с маркером demo_fail исключён)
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
`client` — это `AllureTestClient` (см. ниже): он оборачивает каждый HTTP-вызов в шаг Allure и прикладывает к нему запрос и ответ.

## Allure-отчёт для API-тестов

К проекту подключён Allure через пакет `allure-pytest`. Каждый запуск `pytest` пишет результаты в `allure-results/`
(это задано в `pytest.ini`: `--alluredir=allure-results --clean-alluredir`).

Что попадает в отчёт:

- иерархия **Epic → Feature → Story**: `FinCalc API` → «Операции / Баланс / Бюджеты / Аналитика / Калькуляторы / Формулы» → эндпоинт или формула;
- русские названия тестов (`@allure.title`) и важность (`@allure.severity`: critical / normal / minor), теги `api` и `unit`;
- **шаги**: каждый HTTP-запрос — отдельный шаг `GET /api/v1/...` с вложениями «Query-параметры», «Тело запроса», «Ответ: HTTP 200» (JSON);
- вкладка **Environment** (`environment.properties`): проект, версия API, Python, ОС, фреймворк, БД;
- **Categories** (`categories.json`): failed / broken / skipped.

Если тест упал, в отчёте видно шаг, на котором это случилось, тело запроса и что именно вернул сервер —
это аналог скриншота при падении для REST API (см. `AllureTestClient` в `tests/conftest.py`).

### Как открыть отчёт у себя (Windows)

1. Установить Java 17+ (например, Temurin с adoptium.net) — она нужна только для Allure CLI.
2. Скачать Allure CLI: https://github.com/allure-framework/allure2/releases → `allure-2.30.0.zip`, распаковать, например, в `C:\tools\allure-2.30.0`.
3. Добавить в `PATH` папку `C:\tools\allure-2.30.0\bin` (или в Git Bash разово: `export PATH="$PATH:/c/tools/allure-2.30.0/bin"`).
4. Проверить: `allure --version`.
5. В папке проекта:

```bash
pytest                       # тесты + папка allure-results
allure serve allure-results  # собрать отчёт и открыть в браузере (Ctrl+C — остановить)
```

Вариант без `serve`:

```bash
allure generate allure-results -o allure-report --clean
allure open allure-report     # или просто открыть allure-report/index.html
```

### Retries (как вкладка Retries в видео)

`pytest-rerunfailures` уже в `requirements.txt`. Запуск с повторами упавших тестов:

```bash
pytest --reruns 2
```

Allure получает попытки с одинаковым `historyId` и показывает их как retries в карточке теста.

## UI-тесты: Graзывает их как retries в карточке теста.

## UI-тесты: Gradle + Selenide + Allure (как в видео)

В папке `ui-tests/` — отдельный Gradle-проект на Java. Он повторяет стек из видео: **Gradle + Selenide + Allure**,
скриншоты при падении, плагин `io.qameta.allure` с задачами `allureReport` и `allureServe`.
Так как у REST API нет своего интерфейса, UI-тесты проверяют **Swagger UI** (`/docs`):

- страница открывается, заголовок «FinCalc API» и описание на месте;
- в списке присутствуют все 10 методов API;
- кнопка **Try it out → Execute** для `GET /api/v1/balance` возвращает **200** и тело с полем `balance`.

### Запуск

Нужны JDK 17+ (`java -version`) и установленный Chrome. Первый запуск скачает Gradle 8.10.2 и зависимости из Maven Central (нужен интернет, ~200 МБ).

```bash
# 1) в корне проекта запустить API
uvicorn app.main:app --port 8000

# 2) в другом окне Git Bash
cd ui-tests
./gradlew test                                  # headless Chrome
./gradlew test -Dheadless=false                 # видно окно браузера
./gradlew test -DbaseUrl=https://fincalc-api.onrender.com   # против задеплоенного API

./gradlew allureServe                           # собрать отчёт и открыть в браузере
./gradlew allureReport                          # только собрать: build/reports/allure-report/allureReport/index.html
```

В cmd/PowerShell вместо `./gradlew` — `gradlew.bat`.

### Что внутри

- `build.gradle` — плагин `io.qameta.allure` 2.12.0, зависимости `selenide` 7.5.1, `allure-junit5`, `allure-selenide`, `aspectjweaver`
  и подключение aspectjweaver как `-javaagent` (шаги `@Step`), как в видео на 09:04;
- `BaseUiTest` — настройки Selenide (baseUrl, headless, ChromeOptions) и
  `SelenideLogger.addListener("allure", new AllureSelenide().screenshots(true)...)` — �а с аннотациями `@Epic`, `@Feature`, `@Story`, `@Severity`, `@DisplayName`.

Скриншоты: если Selenide-проверка падает, `AllureSelenide` прикладывает PNG-скриншот в шаг «Screenshot» —
проверено, в отчёте вложение типа `image/png`.

## CI: GitHub Actions

Файл `.github/workflows/tests.yml` запускается на каждый push в `main` (и вручную через Actions → Run workflow):

1. ставит Python 3.12 и Java 17, запускает `pytest` (103 API-теста);
2. поднимает API на порту 8000 и запускает `./gradlew test` в `ui-tests/` (3 UI-теста в headless Chrome);
3. ставит Allure CLI и собирает **общий отчёт** API + UI: `allure generate allure-results ui-tests/build/allure-results -o allure-report --clean`;
4. загружает отчёт артефактом `allure-report` (вкладка Actions → запуск → Artifacts);
5. публикует отчёт на GitHub Pages (ветка `gh-pages`).

Чтобы ссылка на отчёт заработала: в репозитории **Settings → Pages → Source: Deploy from a branch → Branch: `gh-pages`, папка `/ (root)` → Save**.
Через пару минут после push отчёт откроется по адресу `https://<твой-логин>.github.io/fincalc-api/`.

## Соответствие видео про Allure

| В видео | У нас |
|---|---|
| 03:55 зависимости Allure | Python: `allure-pytest` в `requirements.txt`; Java: `allure-junit5`, `allure-selenide` в `ui-tests/build.gradle` |
| 07:54 плагин Allure для Gradle | `id 'io.qameta.allure' version '2.12.0'`; задачи `allureReport` и `allureServe` |
| 09:04 aspectjweaver | зависимость + `-javaagent:aspectjweaver-*.jar` в `ui-tests/build.gradle` |
| 15:12 папка allure-results | `allure-results/` (pytest.ini) и `ui-tests/build/allure-results` |
| 17:48 allureReport и открытие отчёта | `allure serve allure-results` для pytest; `./gradlew allureReport` / `allureServe` для UI |
| 23:10 информативные поля | `@Epic`, `@Feature`, `@Story`, `@Title`/`@DisplayName`, `@Severity`, теги; `environment.properties`, `categories.json` |
| 27:47 Retries | `pytest --reruns 2` (pytest-rerunfailures), попытки с одним `historyId` |
| 30:00 скриншот на упавших тестах | `AllureSelenide().screenshots(true)` — PNG в шаг «Screenshot»; для API-тестов аналог — вложения «Тело запроса» / «Ответ» в каждом шаге |
| 34:18 вложение в результат | `allure.attach(...)` в `AllureTestClient`, скриншоты Selenide |
| 45:49 Allure + Selenide | `ui-tests/src/test/java/com/fincalc/ui/BaseUiTest.java`, `SwaggerUiTest.java` |
| 48:17 логер для Selenide | `SelenideLogger.addListener("allure", new AllureSelenide()...)` |
| 54:36 Allure для Maven | не используется: у нас Gradle (Java) и pytest (Python) |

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

- **Зачем в проекте Allure и как он связан с видео?** Видео показывает Allure в Java/Gradle-проекте с Selenium и Selenide. У нас две части:
  (1) API-тесты на Python — для них используется `allure-pytest` (то же самое: шаги, вложения, epic/feature/story, environment);
  (2) отдельный модуль `ui-tests/` на Gradle + Selenide + Allure, который проверяет Swagger UI и делает скриншоты при падении — ровно как в видео.
  Таблица соответствия таймкодов — в разделе «Соответствие видео про Allure».
- **Где посмотреть отчёт Allure?** Локально: `pytest`, затем `allure serve allure-results`; для UI-тестов: `cd ui-tests && ./gradlew allureServe`.
  В CI (GitHub Actions) отчёт собирается автоматически и публикуется на GitHub Pages (ветка `gh-pages`, включить в Settings → Pages).
�я на GitHub Pages (ветка `gh-pages`, включить в Settings → Pages).
�ть в Settings → Pages).
