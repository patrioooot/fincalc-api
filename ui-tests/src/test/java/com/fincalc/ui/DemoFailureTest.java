package com.fincalc.ui;

import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import io.qameta.allure.Severity;
import io.qameta.allure.SeverityLevel;
import io.qameta.allure.Story;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Tag;
import org.junit.jupiter.api.Test;

import static com.codeborne.selenide.Condition.text;
import static com.codeborne.selenide.Condition.visible;
import static com.codeborne.selenide.Selenide.$;
import static com.codeborne.selenide.Selenide.open;

/**
 * ДЕМО для преподавателя: «а если тест не пройдёт — что будет?»
 *
 * Тест НАМЕРЕННО падает: ждёт на странице /docs заголовок, которого там нет.
 * Selenide при падении проверки сам делает скриншот страницы,
 * а слушатель AllureSelenide (см. BaseUiTest) прикладывает его PNG в отчёт —
 * ровно как в видео (30:00 «скриншот на упавших тестах»).
 *
 * По умолчанию тест исключён из прогона тегом `demo-fail` (см. build.gradle).
 * Запуск демонстрации:
 *
 *     ./gradlew test -DdemoFail=true
 *     ./gradlew allureServe
 */
@Epic("FinCalc API")
@Feature("Демо: падение UI-теста (для преподавателя)")
@Tag("demo-fail")
class DemoFailureTest extends BaseUiTest {

    @Test
    @Story("Скриншот при падении")
    @Severity(SeverityLevel.CRITICAL)
    @DisplayName("На /docs должен быть заголовок «Такого заголовка нет» (специально неверное ожидание)")
    void demoFailureAttachesScreenshot() {
        open("/docs");

        // ждём не дольше 2 секунд, чтобы демонстрация не тянулась 15 секунд
        com.codeborne.selenide.Configuration.timeout = 2_000;

        $(".title")
                .shouldBe(visible)
                .shouldHave(text("Такого заголовка нет — специально падающий тест"));
    }
}
