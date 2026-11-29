"""Requêtes sur les départements."""

from sqlalchemy import select

from epicevents.models import Role


def get_by_name(session, name: str) -> Role | None:
    return session.scalar(select(Role).where(Role.name == name))


def list_names(session) -> set[str]:
    return set(session.scalars(select(Role.name)))
