"""Fixtures des tests fonctionnels : la CLI tourne sur la base de test, avec un jeton dans tmp_path."""

import pytest

from epicevents.auth import token_store
from epicevents.auth.tokens import create_token
from epicevents.cli import common

SECRET = "x" * 32


@pytest.fixture(autouse=True)
def wide_terminal(monkeypatch):
    """Rich lit COLUMNS : un terminal large évite que les tableaux coupent les valeurs testées."""
    monkeypatch.setenv("COLUMNS", "250")


@pytest.fixture()
def as_user(session, tmp_path, monkeypatch):
    """Renvoie une fonction qui connecte un collaborateur, comme après un login."""
    monkeypatch.setattr(common, "open_session", lambda: session)
    monkeypatch.setattr(token_store, "DEFAULT_TOKEN_PATH", tmp_path / "token")
    monkeypatch.setenv("EPIC_JWT_SECRET", SECRET)

    def log_in(collaborator):
        token_store.save_token(create_token(collaborator.id, SECRET), tmp_path / "token")
        return collaborator
    return log_in
