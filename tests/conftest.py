"""Fixtures partagées : une base neuve pour chaque test.

SQLite en mémoire par défaut. Avec TEST_DATABASE_URL (voir `make test-postgres`),
la même suite tourne sur PostgreSQL : les tables sont recréées pour chaque test.
"""

import os

import pytest

from epicevents.database import Base

from epicevents.database import create_db_engine, create_session_factory, init_db
from scripts.init_db import seed_roles


@pytest.fixture()
def session():
    engine = create_db_engine(os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:"))
    Base.metadata.drop_all(bind=engine)  # sans effet en mémoire ; repart de zéro sur PostgreSQL
    init_db(engine)
    db_session = create_session_factory(engine)()
    seed_roles(db_session)
    yield db_session
    db_session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch):
    """Les tests ne dépendent jamais du .env ni de l'environnement de la machine.

    - SENTRY_DSN vide : un vrai DSN de développement ne reçoit rien des tests.
    - EPIC_TIMEZONE fixé : les dates affichées sont les mêmes partout.
    """
    monkeypatch.setenv("SENTRY_DSN", "")
    monkeypatch.setenv("EPIC_TIMEZONE", "Europe/Paris")


@pytest.fixture()
def sentry_events(monkeypatch):
    """Active un vrai client Sentry dont le transport garde les envois en mémoire au lieu de les poster."""
    import json

    import sentry_sdk
    from sentry_sdk.transport import Transport

    from epicevents import monitoring

    sent = []

    class MemoryTransport(Transport):
        def capture_envelope(self, envelope):
            for item in envelope.items:
                if item.type == "event":
                    sent.append(json.loads(item.payload.get_bytes()))

    real_init = sentry_sdk.init
    monkeypatch.setattr(monitoring.sentry_sdk, "init",
                        lambda **options: real_init(transport=MemoryTransport, **options))
    monitoring.init_sentry("https://public@o0.ingest.sentry.io/0", "test")
    yield sent
    real_init()  # client vide : Sentry désactivé pour les tests suivants
