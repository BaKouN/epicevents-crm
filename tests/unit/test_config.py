"""Tests de la configuration par variables d'environnement."""

from dataclasses import FrozenInstanceError

import pytest

from epicevents.config import get_settings


def test_settings_read_from_environment(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite:///test.db")
    monkeypatch.setenv("EPIC_ENV", "production")

    settings = get_settings()

    assert settings.database_url == "sqlite:///test.db"
    assert settings.environment == "production"


def test_settings_have_safe_defaults(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("EPIC_ENV", raising=False)
    monkeypatch.delenv("EPIC_JWT_SECRET", raising=False)
    monkeypatch.delenv("EPIC_TIMEZONE", raising=False)

    settings = get_settings()

    assert settings.database_url.startswith("sqlite:///")
    assert settings.environment == "development"
    assert settings.jwt_secret == ""  # aucun secret par défaut dans le code
    assert settings.timezone == "Europe/Paris"


def test_settings_are_immutable():
    settings = get_settings()

    with pytest.raises(FrozenInstanceError):
        settings.database_url = "sqlite:///autre.db"
