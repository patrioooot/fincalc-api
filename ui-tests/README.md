# UI-тесты FinCalc API: Gradle + Selenide + Allure

Отдельный Gradle-проект на Java — повторяет стек из видео «Установка Allure для Gradle Selenium Selenide»:
**Gradle + Selenide (обёртка над Selenium) + JUnit 5 + Allure**, плагин `io.qameta.allure`, aspectjweaver
и автоматические скриншоты при падении тестов.

Так как у REST API нет собственного интерфейса, UI-тесты проверяют **Swagger UI** (`/docs`) запущенного приложения.

## Что проверяют тесты

| Тест | Что проверяет |
|---|---|
| `swaggerUiOpens` | страница `/docs` открывается, заголовок «FinCalc API» и описание на месте |
| `swaggerUiListsAllEndpoints` | в Swagger UI есть все 10 методов API (`/api/v1/transactions`, `/api/v1/balance`, …, `/api/v1/savings/plan`) |
| `tryItOutBalanceReturns200` | в блоке `GET /api/v1/balance` нажимаем **Try it out → Execute** и получаем **200** и тело с `balance` |

## Требования

- **JDK 17+** — проверь `java -version` (если нет: https://adoptium.net)
- **Google Chrome** — Selenide сам подберёт chromedriver (Selenium Manager), либо ChromeDriver уже в системе
- Интернет при первом запуске: Gradle Wrapper скачает Gradle 8.10.2 (~130 МБ) и зависимости из Maven Central

## Запуск

1. В корне проекта запусти API (в отдельном окне терминала):

```bash
uvicorn app.main:app --port 8000
```

2. В папке `ui-tests`:

```bash
# Git Bash
./gradlew test                         # headless-режим (браузер не виден)
./gradlew test -Dheadless=false        # видно окно браузера
./gradlew test -DbaseUrl=https://fincalc-api.onrender.com   # против задеплоенного API
./gradlew test -DdemoFail=true         # демо: намеренно падающий тест со скриншотом (BUILD FAILED — так и надо)

./gradlew allureServe                  # собрать отчёт и открыть в браузере
./gradlew allureReport                 # только собрать отчёт
```

В cmd/PowerShell вместо `./gradlew` пиши `gradlew.bat` (например, `gradlew.bat test`).

Отчёт после `allureReport`: `build/reports/allure-report/allureReport/index.html`.
`allureServe` поднимает локальный сервер и открывает отчёт в браузере сам (нужна Java — она уже есть для Gradle).

## Где смотреть скриншоты при падении

В `BaseUiTest` к Selenide подключён слушатель Allure:

```java
SelenideLogger.addListener("allure", new AllureSelenide()
        .screenshots(true)
        .savePageSource(false)
        .includeSelenideSteps(true));
```

Если Selenide-проверка (`shouldHave`, `shouldBe` и т.п.) падает, AllureSelenide прикладывает к шагу
**PNG-скриншот** — в отчёте он виден как вложение «Screenshot» у упавшего теста.

### Как показать это преподавателю (демо-тест)

В проекте есть намеренно падающий тест `DemoFailureTest` (тег `demo-fail`). В обычном прогоне он исключён,
поэтому `./gradlew test` запускает только 3 зелёных теста. Демонстрация:

```bash
# API запущен: uvicorn app.main:app --port 8000
./gradlew test -DdemoFail=true      # 1 test completed, 1 failed — так и задумано
./gradlew allureServe               # в отчёте: красный тест, ошибка Selenide и PNG-скриншот (шаг «Screenshot»)
```

## Структура

```
ui-tests/
├── build.gradle                  # плагин Allure 2.12.0, Selenide 7.5.1, allure-junit5/selenide, aspectjweaver
├── settings.gradle
├── gradle.properties
├── gradlew / gradlew.bat        # Gradle Wrapper 8.10.2
└── src/test/java/com/fincalc/ui/
    ├── BaseUiTest.java           # настройки браузера + слушатель Allure (скриншоты, шаги)
    └── SwaggerUiTest.java        # 3 дымовых UI-теста
```

## Полезные параметры запуска

| Параметр | По умолчанию | Назначение |
|---|---|---|
| `-DbaseUrl=...` | `http://localhost:8000` | адрес тестируемого приложения |
| `-Dheadless=false` | `true` | показать окно браузера |
| `-Dbrowser=chrome` | `chrome` | браузер Selenide (`chrome`, `firefox`, …) |
| `-DchromeBinary=/usr/bin/chromium` | — | путь к браузеру, если он нестандартный (Linux/CI) |
| `-Dwebdriver.chrome.driver=/usr/bin/chromedriver` | — | путь к chromedriver, если он уже установлен |

## Возможные проблемы

- **`JAVA_HOME is not set` / `java: command not found`** — установи JDK 17+ и переоткрой терминал; в Git Bash можно задать явно:
  `export JAVA_HOME="/c/Program Files/Eclipse Adoptium/jdk-17.0.x-hotspot"`
- **Первый запуск долгий** — Gradle скачивает дистрибутив и зависимости, это нормально; повторные запуски быстрые.
- **Тесты не видят API (`Connection refused`)** — проверь, что `uvicorn app.main:app --port 8000` запущен и `curl http://localhost:8000/health` отвечает `{"status":"ok"}`.
- **`no tests found`** — запускай из папки `ui-tests` и не меняй имя пакета `com.fincalc.ui`.
- **Хочешь повторить прогон, не меняя код** — `./gradlew test --rerun-tasks` (в `build.gradle` тесты и так всегда запускаются заново и чистят старые `allure-results`).
