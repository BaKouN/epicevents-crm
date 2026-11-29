"""Tests du script de création du premier compte gestion."""

import pytest
from sqlalchemy import select

from epicevents.auth.passwords import verify_password
from epicevents.models import Collaborator, RoleName
from scripts import create_manager as script

PASSWORD = "un-mot-de-passe-assez-long"


def test_manager_is_created_in_gestion_with_a_hashed_password(session):
    manager = script.create_manager(session, "EMP-001", "Dawn Stanley", "dawn@epicevents.io", PASSWORD)

    assert manager.role.name == RoleName.GESTION
    assert manager.password_hash != PASSWORD
    assert verify_password(manager.password_hash, PASSWORD)


def test_short_password_is_refused_before_anything_is_saved(session):
    with pytest.raises(ValueError):
        script.create_manager(session, "EMP-001", "Dawn Stanley", "dawn@epicevents.io", "trop-court")

    assert session.scalars(select(Collaborator)).all() == []


def test_duplicate_email_gives_a_clear_error(session):
    script.create_manager(session, "EMP-001", "Dawn Stanley", "dawn@epicevents.io", PASSWORD)
    with pytest.raises(ValueError, match="déjà utilisé"):
        script.create_manager(session, "EMP-002", "Dawn Bis", "dawn@epicevents.io", PASSWORD)


def test_password_confirmation_must_match(monkeypatch):
    answers = iter([PASSWORD, "autre-chose-de-tres-long"])
    monkeypatch.setattr(script, "getpass", lambda _prompt: next(answers))

    with pytest.raises(ValueError):
        script.ask_password()
