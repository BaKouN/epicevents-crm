"""Tests de la table des collaborateurs."""

import pytest
from sqlalchemy.exc import IntegrityError

from epicevents.models import Collaborator, RoleName
from tests.factories import make_collaborator


def test_new_collaborator_is_active_and_linked_to_its_department(session):
    collaborator = make_collaborator(session)

    assert collaborator.is_active is True
    assert collaborator.role.name == RoleName.COMMERCIAL


def test_email_is_unique(session):
    make_collaborator(session)
    with pytest.raises(IntegrityError):
        make_collaborator(session, number="EMP-002")


def test_employee_number_is_unique(session):
    make_collaborator(session)
    with pytest.raises(IntegrityError):
        make_collaborator(session, email="kate@epicevents.io")


def test_unknown_department_is_refused(session):
    session.add(Collaborator(
        employee_number="EMP-001", full_name="X", email="x@epicevents.io", password_hash="h", role_id=999,
    ))
    with pytest.raises(IntegrityError):
        session.commit()


def test_department_with_collaborators_cannot_be_deleted(session):
    collaborator = make_collaborator(session)

    session.delete(collaborator.role)
    with pytest.raises(IntegrityError) as error:
        session.commit()
    # Refus par la clé étrangère (RESTRICT), et non par un NOT NULL après mise à NULL par l'ORM.
    assert "foreign key" in str(error.value).lower()  # SQLite et PostgreSQL
