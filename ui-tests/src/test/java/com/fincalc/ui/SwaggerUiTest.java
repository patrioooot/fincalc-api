package com.fincalc.ui;

import com.codeborne.selenide.SelenideElement;
import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import io.qameta.allure.Severity;
import io.qameta.allure.SeverityLevel;
import io.qameta.allure.Story;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.util.List;

import static com.codeborne.selenide.CollectionCondition.sizeGreaterThanOrEqual;
import static com.codeborne.selenide.Condition.text;
import static com.codeborne.selenide.Condition.visible;
import static com.codeborne.selenide.Selenide.$;
import static com.codeborne.selenide.Selenide.$$;
import static com.codeborne.selenide.Selenide.open;

/**
 * Дымовые UI-тесты Swagger UI нашего API.
 * Запускаются против локального сервера (http://localhost:8000) или против
 * задеплоенного: ./gradlew test -DbaseUrl=https://fincalc-api.onrender.com
 */
@Epic("FinCalc API")
@Feature("Swagger UI (/docs)")
class SwaggerUiTest extends BaseUiTest {

    @Test
    @Story("Открытие документации")
    @Severity(SeverityLevel.CRITICAL)
    @DisplayName("Страница /docs открывается, заголовок и описание на месте")
    void swaggerUiOpens() {
        open("/docs");

        $(".title").shouldBe(visible).shouldHave(text("FinCalc API"));
        $(".info .description").shouldHave(text("REST API"));
    }

    @Test
    @Story("Список методов")
    @Severity(SeverityLevel.CRITICAL)
    @DisplayName("На странице /docs присутствуют все 10 эндпоинтов проекта")
    void swaggerUiListsAllEndpoints() {
        open("/docs");
        $$(".opblock").shouldHave(sizeGreaterThanOrEqual(10));

        List<String> paths = $$(".opblock-summary-path").texts();
        List<String> expected = List.of(
                "/api/v1/transactions",
                "/api/v1/balance",
                "/api/v1/balance/convert",
                "/api/v1/budgets/{category}",
                "/api/v1/budgets",
                "/api/v1/analytics/daily-average",
                "/api/v1/analytics/top-categories",
                "/api/v1/analytics/forecast",
                "/api/v1/loans/calculate",
                "/api/v1/savings/plan"
        );

        for (String path : expected) {
            if (!paths.contains(path)) {
                throw new AssertionError("В Swagger UI нет метода " + path + ", найдено: " + paths);
            }
        }
    }

    @Test
    @Story("GET /api/v1/balance")
    @Severity(SeverityLevel.CRITICAL)
    @DisplayName("Из Swagger UI можно выполнить GET /api/v1/balance и получить 200")
    void tryItOutBalanceReturns200() {
        open("/docs");
        // Swagger UI рисует список методов через JavaScript — ждём, пока блоки появятся
        $$(".opblock").shouldHave(sizeGreaterThanOrEqual(10));

        SelenideElement balanceBlock = $$(".opblock").stream()
                .filter(block -> block.find(".opblock-summary-path").exists()
                        && block.find(".opblock-summary-path").getText().trim().equals("/api/v1/balance"))
                .findFirst()
                .orElseThrow(() -> new AssertionError("Блок GET /api/v1/balance не найден в Swagger UI"));

        balanceBlock.find(".opblock-summary").click();
        balanceBlock.find("button.try-out__btn").shouldBe(visible).click();
        balanceBlock.find("button.execute").shouldBe(visible).click();

        balanceBlock.find(".live-responses-table tbody tr .response-col_status").shouldHave(text("200"));
        balanceBlock.find(".live-responses-table").shouldHave(text("balance"));
    }
}
