"""Connexion SQLAlchemy : moteur et sessions."""

from datetime import datetime, timezone

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Base déclarative des modèles."""


def utcnow() -> datetime:
    """Horodatage UTC des colonnes de date."""
    return datetime.now(timezone.utc)


def create_db_engine(database_url: str) -> Engine:
    """Crée le moteur SQLAlchemy ; active les clés étrangères sur SQLite."""
    engine = create_engine(database_url)

    if database_url.startswith("sqlite"):
        # SQLite n'applique les clés étrangères que si on les active sur chaque connexion.
        @event.listens_for(engine, "connect")
        def _enable_foreign_keys(dbapi_connection, _record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Fabrique de sessions."""
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db(engine: Engine) -> None:
    """Crée les tables manquantes (idempotent : ne touche pas aux tables existantes)."""
    from epicevents import models  # noqa: F401  (enregistre les tables)

    Base.metadata.create_all(bind=engine)
