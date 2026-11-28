"""Tests de la table des collaborateurs."""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from epicevents.models import Collaborator, Role, RoleName


def make_collaborator(session, role_name=RoleName.COMMERCIAL, email="bill@epicevents.io", number="EMP-001"):
    role = session.scalar(select(Role).where(Role.name == role_name))
    collaborator = Collaborator(
        employee_number=number,
        full_name="Bill Boquet",
        email=email,
        password_hash="pas-encore-de-hachage",
        role=role,
    )
    session.add(collaborator)
    session.commit()
    return collaborator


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
    # C'est la clé étrangère (RESTRICT) qui refuse, pas un role_id vidé par l'ORM (NOT NULL).
    assert "FOREIGN KEY" in str(error.value)
