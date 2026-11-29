"""Tests de la table des clients."""

import pytest
from sqlalchemy.exc import IntegrityError

from epicevents.models import Client
from tests.factories import make_client, make_collaborator


def test_client_is_linked_to_its_commercial_and_dated(session):
    commercial = make_collaborator(session)
    client = make_client(session, commercial)

    assert client.commercial_contact is commercial
    assert commercial.clients == [client]
    assert client.created_at is not None
    assert client.updated_at >= client.created_at


def test_update_refreshes_updated_at(session):
    client = make_client(session, make_collaborator(session))
    created_at = client.created_at

    client.phone = "+33 6 00 00 00 00"
    session.commit()

    assert client.updated_at > created_at
    assert client.created_at == created_at


def test_client_email_is_unique(session):
    commercial = make_collaborator(session)
    make_client(session, commercial)
    with pytest.raises(IntegrityError):
        make_client(session, commercial)


def test_client_requires_a_commercial(session):
    session.add(Client(full_name="X", email="x@startup.io", phone="0", company_name="X"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_commercial_with_clients_cannot_be_deleted(session):
    commercial = make_collaborator(session)
    make_client(session, commercial)

    session.delete(commercial)
    with pytest.raises(IntegrityError) as error:
        session.commit()
    # C'est la clé étrangère (RESTRICT) qui refuse, pas un commercial_contact_id vidé par l'ORM (NOT NULL).
    assert "foreign key" in str(error.value).lower()  # SQLite et PostgreSQL
