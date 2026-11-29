"""Tests du stockage local du jeton."""

import stat

import pytest

from epicevents.auth.token_store import delete_token, load_token, save_token


@pytest.fixture()
def token_path(tmp_path):
    return tmp_path / ".epicevents" / "token"


def permissions(path):
    return stat.S_IMODE(path.stat().st_mode)


def test_saved_token_can_be_loaded_back(token_path):
    save_token("abc.def.ghi", token_path)

    assert load_token(token_path) == "abc.def.ghi"


def test_token_file_is_readable_by_its_owner_only(token_path):
    save_token("abc.def.ghi", token_path)

    assert permissions(token_path) == 0o600
    assert permissions(token_path.parent) == 0o700


def test_existing_file_with_open_permissions_is_tightened(token_path):
    token_path.parent.mkdir(mode=0o755)
    token_path.write_text("ancien")
    token_path.chmod(0o644)

    save_token("abc.def.ghi", token_path)

    assert permissions(token_path) == 0o600
    assert permissions(token_path.parent) == 0o700
    assert load_token(token_path) == "abc.def.ghi"


def test_no_token_means_nobody_is_logged_in(token_path):
    assert load_token(token_path) is None


def test_delete_removes_the_token_and_can_run_twice(token_path):
    save_token("abc.def.ghi", token_path)

    delete_token(token_path)
    delete_token(token_path)

    assert load_token(token_path) is None
