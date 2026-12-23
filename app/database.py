"""Подключение к базе данных.

Локально используется SQLite-файл fincalc.db, который создаётся автоматически.
Через переменную окружения DATABASE_URL можно указать другую базу, например
PostgreSQL: postgresql+psycopg://user:password@host:5432/dbname
"""
from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./fincalc.db")

# SQLite по умолчанию запрещает использовать соединение из другого потока —
# для FastAPI это нужно разрешить.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Базовый класс для всех ORM-моделей."""


def get_db():
    """FastAPI-зависимость: отдаёт сессию БД на время запроса и закрывает её."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
