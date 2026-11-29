"""Tests des jetons JWT."""

from datetime import timedelta

import jwt
import pytest

from epicevents.auth.tokens import TokenError, create_token, decode_token

SECRET = "x" * 32


def test_token_identifies_the_collaborator():
    assert decode_token(create_token(42, SECRET), SECRET) == 42


def test_token_carries_only_the_identity():
    payload = jwt.decode(create_token(42, SECRET), SECRET, algorithms=["HS256"])

    assert set(payload) == {"sub", "iat", "exp"}


def test_token_lasts_a_working_day():
    payload = jwt.decode(create_token(42, SECRET), SECRET, algorithms=["HS256"])

    assert payload["exp"] - payload["iat"] == 8 * 3600


def test_expired_token_is_refused():
    token = create_token(42, SECRET, lifetime=timedelta(seconds=-1))
    with pytest.raises(TokenError, match="expirée"):
        decode_token(token, SECRET)


def test_token_signed_with_another_secret_is_refused():
    token = create_token(42, "y" * 32)
    with pytest.raises(TokenError, match="invalide"):
        decode_token(token, SECRET)


def test_tampered_token_is_refused():
    header, _payload, signature = create_token(42, SECRET).split(".")
    forged_payload = create_token(1, SECRET).split(".")[1]  # on tente de devenir le collaborateur 1
    with pytest.raises(TokenError, match="invalide"):
        decode_token(f"{header}.{forged_payload}.{signature}", SECRET)


def test_unsigned_token_is_refused():
    unsigned = jwt.encode({"sub": "1", "exp": 9999999999}, key=None, algorithm="none")
    with pytest.raises(TokenError, match="invalide"):
        decode_token(unsigned, SECRET)


@pytest.mark.parametrize("secret", ["", "CHANGE_ME", "CHANGE_ME_this_is_long_enough_123456", "trop-court"])
def test_unusable_secret_is_refused(secret):
    with pytest.raises(TokenError):
        create_token(42, secret)
