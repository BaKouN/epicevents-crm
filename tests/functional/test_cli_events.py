"""Tests des commandes events (CLI)."""

import pytest
from click.testing import CliRunner

from epicevents.cli import main
from epicevents.models import Event, RoleName
from tests.factories import make_client, make_collaborator, make_contract, make_event


@pytest.fixture(autouse=True)
def paris(monkeypatch):
    monkeypatch.setenv("EPIC_TIMEZONE", "Europe/Paris")


@pytest.fixture()
def bill(session):
    return make_collaborator(session, RoleName.COMMERCIAL, email="bill@epicevents.io", number="EMP-002")


@pytest.fixture()
def kate(session):
    return make_collaborator(session, RoleName.SUPPORT, email="kate@epicevents.io", number="EMP-003")


@pytest.fixture()
def signed(session, bill):
    contract = make_contract(session, make_client(session, bill), remaining="0.00")
    contract.is_signed = True
    session.commit()
    return contract


def run(*args, input=None):
    return CliRunner().invoke(main.cli, ["events", *args], input=input)


def test_commercial_creates_an_event_shown_with_the_client_contact(session, as_user, bill, signed):
    as_user(bill)
    result = run("create", "--contract-id", str(signed.id), "--name", "John Ouick Wedding",
                 "--start", "2026-06-04 15:00", "--end", "2026-06-05 02:00",
                 "--location", "Candé-sur-Beuvron", "--attendees", "75")

    assert result.exit_code == 0, result.output
    for expected in ("Kevin Casey", "kevin@startup.io", "+678 123 456 78",  # contact client exigé par le cahier
                     "04/06/2026 15:00", "05/06/2026 02:00", "Europe/Paris", "à attribuer"):
        assert expected in result.output


def test_gestion_lists_unassigned_then_assigns_a_support(session, as_user, kate, signed):
    event = make_event(session, signed)
    as_user(make_collaborator(session, RoleName.GESTION, email="dawn@epicevents.io", number="EMP-001"))

    assert "John Ouick Wedding" in run("list", "--unassigned").output

    result = run("assign", str(event.id), str(kate.id))
    assert result.exit_code == 0, result.output
    assert session.get(Event, event.id).support_contact_id == kate.id
    assert "Aucun résultat" in run("list", "--unassigned").output


def test_support_sees_and_updates_their_events(session, as_user, kate, signed):
    event = make_event(session, signed, support=kate)
    as_user(kate)

    assert "John Ouick Wedding" in run("list", "--mine").output

    result = run("update", str(event.id), "--attendees", "80", "--notes", "DJ à prévoir")
    assert result.exit_code == 0, result.output
    assert session.get(Event, event.id).attendees == 80


def test_commercial_cannot_update_the_event(session, as_user, bill, kate, signed):
    event = make_event(session, signed, support=kate)
    as_user(bill)

    result = run("update", str(event.id), "--attendees", "1")

    assert result.exit_code == 1
    assert session.get(Event, event.id).attendees == 75
