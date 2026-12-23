"""Точка входа приложения: FinCalc API."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .calculations import CalculationError
from .database import Base, SessionLocal, engine
from .routers import analytics, balance, budgets, calculators, transactions
from .seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    # при старте создаём таблицы (если их нет) и наполняем БД демо-данными
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_if_empty(db)
    yield


app = FastAPI(
    title="FinCalc API",
    description=(
        "Учебный REST API для учёта личных финансов: 10 методов с расчётами "
        "(баланс, бюджеты, аналитика, кредитный калькулятор, накопления) и базой данных SQLite."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(CalculationError)
async def calculation_error_handler(request: Request, exc: CalculationError) -> JSONResponse:
    """Ошибки расчёта (например, недостижимая цель) отдаём как 422 с понятным текстом."""
    return JSONResponse(status_code=422, content={"detail": str(exc)})


app.include_router(transactions.router, prefix="/api/v1", tags=["Операции"])
app.include_router(balance.router, prefix="/api/v1", tags=["Баланс"])
app.include_router(budgets.router, prefix="/api/v1", tags=["Бюджеты"])
app.include_router(analytics.router, prefix="/api/v1", tags=["Аналитика"])
app.include_router(calculators.router, prefix="/api/v1", tags=["Калькуляторы"])


@app.get("/health", tags=["Служебные"], summary="Проверка, что сервис жив")
def health() -> dict:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {"service": "FinCalc API", "docs": "/docs", "openapi": "/openapi.json"}
