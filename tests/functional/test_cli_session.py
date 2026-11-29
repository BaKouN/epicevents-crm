"""Tests des commandes login, whoami et logout."""

import pytest
from click.testing import CliRunner

from epicevents.auth import token_store
from epicevents.auth.passwords import hash_password
from epicevents.cli import common, main
from tests.factories import make_collaborator

PASSWORD = "un-mot-de-passe-assez-long"


@pytest.fixture()
def cli_env(session, tmp_path, monkeypatch):
    """La CLI utilise la base de test, un jeton dans tmp_path et un vrai secret."""
    collaborator = make_collaborator(session)
    collaborator.password_hash = hash_password(PASSWORD)
    session.commit()
    monkeypatch.setattr(common, "open_session", lambda: session)
    monkeypatch.setattr(token_store, "DEFAULT_TOKEN_PATH", tmp_path / ".epicevents" / "token")
    monkeypatch.setenv("EPIC_JWT_SECRET", "x" * 32)
    return tmp_path / ".epicevents" / "token"


def run(*args, input=None):
    return CliRunner().invoke(main.cli, args, input=input)


def test_login_then_whoami_then_logout(cli_env):
    login = run("login", "--email", "bill@epicevents.io", input=f"{PASSWORD}\n")
    assert login.exit_code == 0, login.output
    assert cli_env.exists()

    whoami = run("whoami")
    assert "bill@epicevents.io" in whoami.output and "commercial" in whoami.output

    assert run("logout").exit_code == 0
    assert not cli_env.exists()
    assert run("whoami").exit_code == 1


def test_password_is_not_echoed(cli_env):
    result = run("login", "--email", "bill@epicevents.io", input=f"{PASSWORD}\n")

    assert PASSWORD not in result.output


def test_wrong_password_stores_no_token(cli_env):
    result = run("login", "--email", "bill@epicevents.io", input="mauvais-mot-de-passe\n")

    assert result.exit_code == 1
    assert "Email ou mot de passe incorrect" in result.output
    assert not cli_env.exists()


def test_login_refuses_a_placeholder_secret(cli_env, monkeypatch):
    monkeypatch.setenv("EPIC_JWT_SECRET", "CHANGE_ME")
    result = run("login", "--email", "bill@epicevents.io", input=f"{PASSWORD}\n")

    assert result.exit_code == 1
    assert not cli_env.exists()


def test_unexpected_error_is_reported_and_hidden_from_the_user(cli_env, monkeypatch):
    reported = []
    monkeypatch.setattr(main.common.monitoring, "record_exception", reported.append)
    monkeypatch.setattr(main, "authenticate", lambda *args: 1 / 0)

    result = run("login", "--email", "bill@epicevents.io", input=f"{PASSWORD}\n")

    assert result.exit_code == 1
    assert "Erreur inattendue" in result.output
    assert "ZeroDivisionError" not in result.output  # aucun détail interne affiché
    assert isinstance(reported[0], ZeroDivisionError)
