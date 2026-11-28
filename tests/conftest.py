"""Fixtures partagées : une base SQLite en mémoire, neuve pour chaque test."""

import pytest

from epicevents.database import create_db_engine, create_session_factory, init_db
from scripts.init_db import seed_roles


@pytest.fixture()
def session():
    engine = create_db_engine("sqlite:///:memory:")
    init_db(engine)
    db_session = create_session_factory(engine)()
    seed_roles(db_session)
    yield db_session
    db_session.close()
    engine.dispose()
