"""Requêtes sur les collaborateurs (l'équivalent d'un Manager Django)."""

from sqlalchemy import select

from epicevents.models import Collaborator


def get(session, collaborator_id: int) -> Collaborator | None:
    return session.get(Collaborator, collaborator_id)


def get_by_email(session, email: str) -> Collaborator | None:
    return session.scalar(select(Collaborator).where(Collaborator.email == email))


def list_all(session) -> list[Collaborator]:
    """Les comptes actifs d'abord, puis par numéro d'ordre (#)."""
    query = select(Collaborator).order_by(Collaborator.is_active.desc(), Collaborator.id)
    return list(session.scalars(query))


def add(session, collaborator: Collaborator) -> Collaborator:
    session.add(collaborator)
    return collaborator
