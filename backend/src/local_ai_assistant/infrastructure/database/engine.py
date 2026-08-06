from __future__ import annotations

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from local_ai_assistant.infrastructure.database import models as _models
from local_ai_assistant.infrastructure.database.base import Base

# _models нужно импортировать, чтобы ConversationModel и MessageModel
# зарегистрировали свои таблицы в Base.metadata до вызова create_all()
# в initialize_database(). Не удалять как "неиспользуемый" импорт.


def create_database_engine(database_url: str) -> Engine:
    """Создаёт SQLAlchemy Engine для подключения к базе данных."""
    return create_engine(database_url, pool_pre_ping=True)


def initialize_database(engine: Engine) -> None:
    """Создаёт в базе данных недостающие таблицы и индексы по описанным моделям."""
    Base.metadata.create_all(bind=engine)


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Создаёт фабрику сессий SQLAlchemy для работы с базой данных."""
    return sessionmaker(engine, expire_on_commit=False)
