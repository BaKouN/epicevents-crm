"""Tests du hachage des mots de passe."""

import pytest
from argon2 import PasswordHasher

from epicevents.auth.passwords import hash_password, needs_rehash, validate_password, verify_password


def test_hash_is_argon2id_and_never_the_password():
    password_hash = hash_password("s3cret-Passw0rd")

    assert password_hash.startswith("$argon2id$")
    assert "s3cret-Passw0rd" not in password_hash


def test_same_password_gives_different_hashes_thanks_to_the_salt():
    assert hash_password("s3cret-Passw0rd") != hash_password("s3cret-Passw0rd")


def test_verify_accepts_the_right_password_only():
    password_hash = hash_password("s3cret-Passw0rd")

    assert verify_password(password_hash, "s3cret-Passw0rd") is True
    assert verify_password(password_hash, "wrong-password") is False


def test_verify_refuses_a_corrupted_hash():
    assert verify_password("pas-un-hash", "s3cret-Passw0rd") is False


def test_hash_made_with_weaker_parameters_needs_rehash():
    weak_hash = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1).hash("s3cret-Passw0rd")

    assert needs_rehash(weak_hash) is True
    assert needs_rehash(hash_password("s3cret-Passw0rd")) is False


def test_password_of_15_characters_is_accepted():
    validate_password("a" * 15)


def test_password_shorter_than_15_characters_is_refused():
    with pytest.raises(ValueError):
        validate_password("a" * 14)
