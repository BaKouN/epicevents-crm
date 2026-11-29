"""Tests des commandes collaborators (CLI)."""

import pytest
from click.testing import CliRunner

from epicevents.auth import token_store
from epicevents.auth.tokens import create_token
from epicevents.cli import common, main
from epicevents.models import Collaborator, RoleName
from tests.factories import make_collaborator

SECRET = "x" * 32
PASSWORD = "un-mot-de-passe-assez-long"


@pytest.fixture()
def as_user(session, tmp_path, monkeypatch):
    """Renvoie une fonction qui connecte un collaborateur (jeton dans tmp_path)."""
    monkeypatch.setattr(common, "open_session", lambda: session)
    monkeypatch.setattr(token_store, "DEFAULT_TOKEN_PATH", tmp_path / "token")
    monkeypatch.setenv("EPIC_JWT_SECRET", SECRET)

    def log_in(collaborator):
        token_store.save_token(create_token(collaborator.id, SECRET), tmp_path / "token")
        return collaborator
    return log_in


@pytest.fixture()
def dawn(session, as_user):
    return as_user(make_collaborator(session, RoleName.GESTION, email="dawn@epicevents.io", number="EMP-001"))


@pytest.fixture()
def bill(session):
    return make_collaborator(session, RoleName.COMMERCIAL, email="bill@epicevents.io", number="EMP-002")


def reload(session, collaborator):
    """La CLI ferme sa session après chaque commande : on relit la ligne en base."""
    return session.get(Collaborator, collaborator.id)


def run(*args, input=None):
    return CliRunner().invoke(main.cli, ["collaborators", *args], input=input)


def test_list_shows_every_collaborator(dawn, bill):
    result = run("list")

    assert result.exit_code == 0
    assert "dawn@epicevents.io" in result.output and "bill@epicevents.io" in result.output
    assert "hash" not in result.output.lower()


def test_create_asks_the_password_twice_and_never_shows_it(dawn):
    result = run("create", "--employee-number", "EMP-003", "--full-name", "Kate Hastroff",
                 "--email", "kate@epicevents.io", "--role", "support", input=f"{PASSWORD}\n{PASSWORD}\n")

    assert result.exit_code == 0, result.output
    assert "Kate Hastroff" in result.output
    assert PASSWORD not in result.output


def test_create_has_no_password_option(dawn):
    result = run("create", "--password", PASSWORD)

    assert result.exit_code == 2  # option inconnue : le mot de passe ne passe jamais en argument


def test_invalid_input_gives_a_clear_error(dawn):
    result = run("create", "--employee-number", "EMP-003", "--full-name", "Kate",
                 "--email", "pas-un-email", "--role", "support", input=f"{PASSWORD}\n{PASSWORD}\n")

    assert result.exit_code == 1
    assert "[ERREUR] Email invalide" in result.output


def test_commercial_is_refused_before_typing_a_password(session, as_user, bill):
    as_user(bill)
    result = run("create", "--employee-number", "EMP-003", "--full-name", "Kate",
                 "--email", "kate@epicevents.io", "--role", "support")

    assert result.exit_code == 1
    assert "non autorisée" in result.output
    assert "Mot de passe" not in result.output


def test_update_changes_the_department(session, dawn, bill):
    result = run("update", str(bill.id), "--role", "support")

    assert result.exit_code == 0
    assert reload(session, bill).role.name == RoleName.SUPPORT


def test_deactivate_asks_for_confirmation(session, dawn, bill):
    assert run("deactivate", str(bill.id), input="n\n").exit_code == 1
    assert reload(session, bill).is_active

    assert run("deactivate", str(bill.id), input="y\n").exit_code == 0
    assert not reload(session, bill).is_active


def test_reactivate_undoes_a_deactivation(session, dawn, bill):
    run("deactivate", str(bill.id), input="y\n")

    result = run("reactivate", str(bill.id))

    assert result.exit_code == 0
    assert reload(session, bill).is_active


def test_anonymize_requires_retyping_the_employee_number(session, dawn, bill):
    run("deactivate", str(bill.id), input="y\n")

    wrong = run("anonymize", str(bill.id), input="EMP-021\n")
    assert wrong.exit_code == 1
    assert reload(session, bill).full_name == "Bill Boquet"

    right = run("anonymize", str(bill.id), input="EMP-002\n")
    assert right.exit_code == 0, right.output
    assert reload(session, bill).employee_number == f"ANON-{bill.id}"


def test_active_account_is_refused_before_asking_to_retype(dawn, bill):
    result = run("anonymize", str(bill.id), input="EMP-002\n")

    assert result.exit_code == 1
    assert "Désactivez d'abord" in result.output
    assert "Retapez" not in result.output


def test_not_logged_in_is_refused(session, as_user):
    result = run("list")

    assert result.exit_code == 1
    assert "pas connecté" in result.output
