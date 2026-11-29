"""Tests des commandes clients (CLI)."""

import pytest
from click.testing import CliRunner

from epicevents.cli import main
from epicevents.models import Client, RoleName
from tests.factories import make_client, make_collaborator


@pytest.fixture()
def bill(session):
    return make_collaborator(session, RoleName.COMMERCIAL, email="bill@epicevents.io", number="EMP-002")


@pytest.fixture()
def jane(session):
    return make_collaborator(session, RoleName.COMMERCIAL, email="jane@epicevents.io", number="EMP-003")


def run(*args, input=None):
    return CliRunner().invoke(main.cli, ["clients", *args], input=input)


def test_commercial_creates_a_client_assigned_to_them(session, as_user, bill):
    as_user(bill)
    result = run("create", "--full-name", "Kevin Casey", "--email", "kevin@startup.io",
                 "--phone", "+678 123 456 78", "--company-name", "Cool Startup LLC")

    assert result.exit_code == 0, result.output
    assert "Kevin Casey" in result.output and "Bill Boquet" in result.output


def test_support_cannot_create_a_client(session, as_user):
    as_user(make_collaborator(session, RoleName.SUPPORT, email="kate@epicevents.io", number="EMP-004"))
    result = run("create", "--full-name", "Kevin", "--email", "kevin@startup.io",
                 "--phone", "+678 123 456 78", "--company-name", "Cool")

    assert result.exit_code == 1
    assert "non autorisée" in result.output


def test_list_shows_everyone_and_mine_filters(session, as_user, bill, jane):
    make_client(session, bill)
    make_client(session, jane, email="lou@bouzin.grd")
    as_user(bill)

    everyone = run("list").output
    assert "kevin@startup.io" in everyone and "lou@bouzin.grd" in everyone
    mine = run("list", "--mine").output
    assert "kevin@startup.io" in mine and "lou@bouzin.grd" not in mine


def test_commercial_cannot_update_someone_elses_client(session, as_user, bill, jane):
    client = make_client(session, jane)
    as_user(bill)

    result = run("update", str(client.id), "--phone", "+33 6 00 00 00 00")

    assert result.exit_code == 1
    assert "pas responsable" in result.output
    assert session.get(Client, client.id).phone == "+678 123 456 78"


def test_gestion_reassigns_a_client(session, as_user, bill, jane):
    client = make_client(session, bill)
    as_user(make_collaborator(session, RoleName.GESTION, email="dawn@epicevents.io", number="EMP-001"))

    result = run("reassign", str(client.id), str(jane.id))

    assert result.exit_code == 0, result.output
    assert session.get(Client, client.id).commercial_contact_id == jane.id


def test_markup_typed_by_a_user_is_displayed_as_is(session, as_user, bill):
    as_user(bill)
    result = run("create", "--full-name", "[bold red]Evil", "--email", "[red]x",
                 "--phone", "+33 6 00 00 00 00", "--company-name", "X")

    assert "[red]x" in result.output  # le message d'erreur reprend la saisie telle quelle
