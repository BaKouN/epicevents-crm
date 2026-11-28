"""Tests de la table des départements."""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from epicevents.models import Role
from scripts.init_db import seed_roles


def test_three_departments_are_seeded(session):
    names = sorted(session.scalars(select(Role.name)))
    assert names == ["commercial", "gestion", "support"]


def test_seed_roles_can_run_twice(session):
    seed_roles(session)
    assert len(session.scalars(select(Role)).all()) == 3


def test_department_name_is_unique(session):
    session.add(Role(name="support"))
    with pytest.raises(IntegrityError):
        session.commit()
