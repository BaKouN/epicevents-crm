"""Tests de l'authentification (login et collaborateur courant)."""

import pytest
from argon2 import PasswordHasher

from epicevents.auth import authentication
from epicevents.auth.authentication import (
    INACTIVE_ACCOUNT, INVALID_CREDENTIALS, AuthenticationError, authenticate, current_collaborator,
)
from epicevents.auth.passwords import hash_password
from epicevents.auth.tokens import TokenError, create_token
from tests.factories import make_collaborator

PASSWORD = "un-mot-de-passe-assez-long"
SECRET = "x" * 32


@pytest.fixture()
def bill(session):
    collaborator = make_collaborator(session)
    collaborator.password_hash = hash_password(PASSWORD)
    session.commit()
    return collaborator


def test_right_credentials_return_the_collaborator(session, bill):
    assert authenticate(session, "bill@epicevents.io", PASSWORD) is bill


def test_unknown_email_and_wrong_password_give_the_same_message(session, bill):
    with pytest.raises(AuthenticationError) as unknown:
        authenticate(session, "personne@epicevents.io", PASSWORD)
    with pytest.raises(AuthenticationError) as wrong:
        authenticate(session, "bill@epicevents.io", "mauvais-mot-de-passe")

    assert str(unknown.value) == str(wrong.value) == INVALID_CREDENTIALS


def test_unknown_email_still_verifies_a_hash(session, monkeypatch):
    calls = []
    monkeypatch.setattr(authentication, "verify_password", lambda *args: calls.append(args) or False)

    with pytest.raises(AuthenticationError):
        authenticate(session, "personne@epicevents.io", PASSWORD)

    assert len(calls) == 1  # même coût qu'un vrai compte : pas d'indice par le temps de réponse


def test_inactive_account_is_revealed_only_with_the_right_password(session, bill):
    bill.is_active = False
    session.commit()

    with pytest.raises(AuthenticationError, match=INVALID_CREDENTIALS):
        authenticate(session, "bill@epicevents.io", "mauvais-mot-de-passe")
    with pytest.raises(AuthenticationError, match=INACTIVE_ACCOUNT):
        authenticate(session, "bill@epicevents.io", PASSWORD)


def test_weak_hash_is_upgraded_at_login(session, bill):
    bill.password_hash = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1).hash(PASSWORD)
    session.commit()

    authenticate(session, "bill@epicevents.io", PASSWORD)

    assert bill.password_hash.startswith("$argon2id$v=19$m=65536,t=3,p=4$")


def test_token_gives_back_the_collaborator(session, bill):
    assert current_collaborator(session, create_token(bill.id, SECRET), SECRET) is bill


def test_no_token_means_not_logged_in(session):
    with pytest.raises(TokenError, match="pas connecté"):
        current_collaborator(session, None, SECRET)


def test_valid_token_of_a_deactivated_account_is_refused(session, bill):
    token = create_token(bill.id, SECRET)
    bill.is_active = False
    session.commit()

    with pytest.raises(AuthenticationError, match=INACTIVE_ACCOUNT):
        current_collaborator(session, token, SECRET)
