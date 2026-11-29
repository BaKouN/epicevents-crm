"""Tests de la gestion des événements (contrôleur)."""

import pytest
from sqlalchemy import text

from epicevents.auth.permissions import PermissionDenied
from epicevents.controllers import events as controller
from epicevents.controllers.errors import NotFound
from epicevents.models import RoleName
from epicevents.validators import ValidationError, to_local
from tests.factories import make_client, make_collaborator, make_contract


@pytest.fixture()
def dawn(session):
    return make_collaborator(session, RoleName.GESTION, email="dawn@epicevents.io", number="EMP-001")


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


def create_wedding(session, me, contract, **overrides):
    fields = dict(name="John Ouick Wedding", start="2026-06-04 15:00", end="2026-06-05 02:00",
                  location="53 Rue du Château, 41120 Candé-sur-Beuvron", attendees="75",
                  notes="Wedding starts at 3PM, by the river.")
    fields.update(overrides)
    return controller.create_event(session, me, contract.id, **fields)


def test_commercial_creates_the_event_of_a_signed_contract(session, bill, signed):
    event = create_wedding(session, bill, signed)

    assert event.client is signed.client
    assert event.support_contact is None
    assert to_local(event.start_date, "Europe/Paris").strftime("%d/%m %H:%M") == "04/06 15:00"


def test_dates_are_stored_in_utc(session, bill, signed):
    event = create_wedding(session, bill, signed)

    stored = session.execute(text("SELECT start_date FROM events WHERE id = :id"), {"id": event.id}).scalar()

    assert str(stored).startswith("2026-06-04 13:00")  # 15 h à Paris en juin = 13 h UTC


def test_unsigned_contract_cannot_have_an_event(session, bill):
    unsigned = make_contract(session, make_client(session, bill))

    with pytest.raises(ValidationError, match="pas signé"):
        create_wedding(session, bill, unsigned)


def test_only_the_clients_commercial_creates_the_event(session, dawn, signed):
    jane = make_collaborator(session, RoleName.COMMERCIAL, email="jane@epicevents.io", number="EMP-004")

    with pytest.raises(PermissionDenied, match="pas responsable"):
        create_wedding(session, jane, signed)
    with pytest.raises(PermissionDenied):
        create_wedding(session, dawn, signed)


def test_a_contract_gets_one_event_with_a_clear_message(session, bill, signed):
    create_wedding(session, bill, signed)

    with pytest.raises(ValidationError, match="déjà un événement"):
        create_wedding(session, bill, signed)


@pytest.mark.parametrize("overrides, message", [
    ({"end": "2026-06-04 14:00"}, "après son début"),
    ({"start": "04/06/2026"}, "AAAA-MM-JJ"),
    ({"attendees": "-3"}, "négatif"),
    ({"location": " "}, "obligatoire"),
])
def test_invalid_event_is_refused(session, bill, signed, overrides, message):
    with pytest.raises(ValidationError, match=message):
        create_wedding(session, bill, signed, **overrides)


def test_gestion_assigns_an_active_support_only(session, dawn, bill, kate, signed):
    event = create_wedding(session, bill, signed)

    with pytest.raises(ValidationError, match="pas membre du support"):
        controller.assign_support(session, dawn, event.id, bill.id)
    with pytest.raises(PermissionDenied):
        controller.assign_support(session, bill, event.id, kate.id)

    controller.assign_support(session, dawn, event.id, kate.id)
    assert event.support_contact is kate


def test_support_updates_only_their_events(session, dawn, bill, kate, signed):
    event = create_wedding(session, bill, signed)
    with pytest.raises(PermissionDenied, match="pas responsable"):
        controller.update_event(session, kate, event.id, attendees="80")

    controller.assign_support(session, dawn, event.id, kate.id)
    controller.update_event(session, kate, event.id, attendees="80", end="2026-06-05 03:00")

    assert event.attendees == 80
    assert to_local(event.end_date, "Europe/Paris").strftime("%H:%M") == "03:00"


def test_gestion_and_commercial_cannot_edit_the_event(session, dawn, bill, signed):
    event = create_wedding(session, bill, signed)

    for someone in (dawn, bill):
        with pytest.raises(PermissionDenied):
            controller.update_event(session, someone, event.id, location="Ailleurs")


def test_moving_the_start_after_the_end_is_refused(session, dawn, bill, kate, signed):
    event = create_wedding(session, bill, signed)
    controller.assign_support(session, dawn, event.id, kate.id)

    with pytest.raises(ValidationError, match="après son début"):
        controller.update_event(session, kate, event.id, start="2026-06-06 10:00")


def test_filters_unassigned_and_mine(session, dawn, bill, kate, signed):
    assigned = create_wedding(session, bill, signed)
    controller.assign_support(session, dawn, assigned.id, kate.id)
    other = make_contract(session, make_client(session, bill, email="lou@bouzin.grd"), remaining="0.00")
    other.is_signed = True
    session.commit()
    unassigned = create_wedding(session, bill, other, name="Lou Bouzin General Assembly")

    assert controller.list_events(session, dawn, unassigned=True) == [unassigned]
    assert controller.list_events(session, kate, mine=True) == [assigned]
    assert len(controller.list_events(session, bill)) == 2


def test_unknown_contract_or_event_is_reported(session, dawn, bill, kate):
    with pytest.raises(NotFound, match="contrat"):
        controller.create_event(session, bill, 999, "X", "2026-06-04 15:00", "2026-06-04 18:00", "Lieu", "10")
    with pytest.raises(NotFound, match="événement"):
        controller.assign_support(session, dawn, 999, kate.id)


def test_deactivated_support_cannot_be_assigned(session, dawn, bill, kate, signed):
    event = create_wedding(session, bill, signed)
    kate.is_active = False
    session.commit()

    with pytest.raises(ValidationError, match="désactivé"):
        controller.assign_support(session, dawn, event.id, kate.id)
    assert event.support_contact is None


@pytest.mark.parametrize("field, value", [("name", " "), ("location", " "), ("attendees", "-1"), ("start", "demain")])
def test_updates_are_validated_like_creations(session, dawn, bill, kate, signed, field, value):
    event = create_wedding(session, bill, signed)
    controller.assign_support(session, dawn, event.id, kate.id)

    with pytest.raises(ValidationError):
        controller.update_event(session, kate, event.id, **{field: value})
