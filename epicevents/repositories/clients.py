"""Requêtes sur les clients."""

from sqlalchemy import select

from epicevents.models import Client


def get(session, client_id: int) -> Client | None:
    return session.get(Client, client_id)


def list_all(session, commercial_id: int | None = None) -> list[Client]:
    """Tous les clients, ou seulement ceux d'un commercial."""
    query = select(Client).order_by(Client.company_name, Client.full_name)
    if commercial_id is not None:
        query = query.where(Client.commercial_contact_id == commercial_id)
    return list(session.scalars(query))


def add(session, client: Client) -> Client:
    session.add(client)
    return client
