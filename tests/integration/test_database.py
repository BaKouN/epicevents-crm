"""Tests de la connexion à la base."""

import os

import pytest
from sqlalchemy import text

from epicevents.database import create_db_engine, create_session_factory


def test_session_can_query_the_database():
    engine = create_db_engine("sqlite:///:memory:")
    with create_session_factory(engine)() as session:
        assert session.execute(text("SELECT 1")).scalar() == 1
    engine.dispose()  # ferme la connexion gardée par le pool


@pytest.mark.skipif(bool(os.getenv("TEST_DATABASE_URL")), reason="PRAGMA propre à SQLite")
def test_sqlite_foreign_keys_are_enforced():
    engine = create_db_engine("sqlite:///:memory:")
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1
    engine.dispose()
