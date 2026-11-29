"""Tests de la table des événements."""

from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from epicevents.models import RoleName
from tests.factories import make_client, make_collaborator, make_contract, make_event


@pytest.fixture()
def contract(session):
    return make_contract(session, make_client(session, make_collaborator(session)), remaining="0.00")


def make_support(session):
    return make_collaborator(session, RoleName.SUPPORT, email="kate@epicevents.io", number="EMP-002")


def test_event_can_start_without_support(session, contract):
    event = make_event(session, contract)

    assert event.support_contact is None
    assert event.notes == ""


def test_client_is_deduced_from_the_contract(session, contract):
    event = make_event(session, contract)

    assert event.client is contract.client
    assert contract.event is event


def test_a_contract_has_only_one_event(session, contract):
    make_event(session, contract)
    with pytest.raises(IntegrityError) as error:
        make_event(session, contract)
    assert "unique" in str(error.value).lower()


def test_end_must_be_after_start(session, contract):
    start = datetime(2023, 6, 4, 13, 0, tzinfo=timezone.utc)
    with pytest.raises(IntegrityError) as error:
        make_event(session, contract, start=start, end=start)
    assert "ck_event_end_after_start" in str(error.value)


def test_attendees_cannot_be_negative(session, contract):
    with pytest.raises(IntegrityError) as error:
        make_event(session, contract, attendees=-1)
    assert "ck_event_attendees_positive" in str(error.value)


def test_deleting_the_support_puts_the_event_back_to_unassigned(session, contract):
    support = make_support(session)
    event = make_event(session, contract, support=support)
    session.expire_all()  # rien en mémoire : c'est bien la base qui doit faire le SET NULL

    session.delete(support)
    session.commit()
    session.refresh(event)

    assert event.support_contact_id is None


def test_contract_with_an_event_cannot_be_deleted(session, contract):
    make_event(session, contract)

    session.delete(contract)
    with pytest.raises(IntegrityError) as error:
        session.commit()
    assert "foreign key" in str(error.value).lower()  # SQLite et PostgreSQL
