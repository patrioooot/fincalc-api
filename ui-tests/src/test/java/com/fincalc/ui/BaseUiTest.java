package com.fincalc.ui;

import com.codeborne.selenide.Configuration;
import com.codeborne.selenide.logevents.SelenideLogger;
import io.qameta.allure.selenide.AllureSelenide;
import org.junit.jupiter.api.BeforeAll;
import org.openqa.selenium.chrome.ChromeOptions;

import java.util.List;

/**
 * Общая настройка UI-тестов:
 *  - браузер и headless-режим берутся из системных свойств (baseUrl, headless, browser);
 *  - к Selenide подключается слушатель Allure: шаги и скриншоты при падении
 *    автоматически попадают в отчёт (как в видео, 30:00 «скриншот на упавших тестах»).
 */
public abstract class BaseUiTest {

    @BeforeAll
    static void setUp() {
        SelenideLogger.addListener("allure", new AllureSelenide()
                .screenshots(true)
                .savePageSource(false)
                .includeSelenideSteps(true));

        Configuration.baseUrl = System.getProperty("baseUrl", "http://localhost:8000");
        Configuration.browser = System.getProperty("browser", "chrome");
        Configuration.headless = Boolean.parseBoolean(System.getProperty("headless", "true"));
        Configuration.browserSize = "1440x900";
        Configuration.timeout = 15_000;
        Configuration.screenshots = true;
        Configuration.savePageSource = false;

        ChromeOptions options = new ChromeOptions();
        options.addArguments(
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--window-size=1440,900"
        );
        String chromeBinary = System.getProperty("chromeBinary");
        if (chromeBinary != null && !chromeBinary.isBlank()) {
            options.setBinary(chromeBinary);
        }
        Configuration.browserCapabilities = options;
    }
}
