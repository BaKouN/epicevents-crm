"""Requêtes sur les événements."""

from sqlalchemy import select

from epicevents.models import Event


def get(session, event_id: int) -> Event | None:
    return session.get(Event, event_id)


def list_filtered(session, support_id=None, unassigned=False) -> list[Event]:
    """Événements, éventuellement filtrés : d'un support, ou sans support attribué."""
    query = select(Event).order_by(Event.start_date)
    if support_id is not None:
        query = query.where(Event.support_contact_id == support_id)
    if unassigned:
        query = query.where(Event.support_contact_id.is_(None))
    return list(session.scalars(query))


def add(session, event: Event) -> Event:
    session.add(event)
    return event
