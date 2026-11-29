"""Événements : le commercial les crée pour un contrat signé, la gestion attribue
un support, le support met à jour ceux dont il est responsable.

Les dates arrivent en heure locale (EPIC_TIMEZONE) et sont stockées en UTC.
"""

from epicevents.auth.permissions import Action, require
from epicevents.config import get_settings
from epicevents.controllers.errors import NotFound
from epicevents.models import Event, RoleName
from epicevents.repositories import collaborators as collaborator_repo
from epicevents.repositories import contracts as contract_repo
from epicevents.repositories import events as event_repo
from epicevents.validators import ValidationError, clean_attendees, clean_datetime, clean_text, to_local


def _get(session, event_id: int) -> Event:
    event = event_repo.get(session, event_id)
    if event is None:
        raise NotFound(f"Aucun événement n°{event_id}.")
    return event


def _as_utc(moment):
    """SQLite relit les dates sans fuseau : elles sont en UTC."""
    return to_local(moment, "UTC")


def _dates(start, end):
    tz_name = get_settings().timezone
    start_date = clean_datetime(start, "La date de début", tz_name)
    end_date = clean_datetime(end, "La date de fin", tz_name)
    if end_date <= start_date:
        raise ValidationError("La fin de l'événement doit être après son début.")
    return start_date, end_date


def list_events(session, me, mine=False, unassigned=False) -> list[Event]:
    """Tous les événements, ceux qui me sont attribués, ou ceux sans support."""
    require(me, Action.EVENT_READ)
    return event_repo.list_filtered(session, me.id if mine else None, unassigned)


def get_event(session, me, event_id: int) -> Event:
    require(me, Action.EVENT_READ)
    return _get(session, event_id)


def create_event(session, me, contract_id, name, start, end, location, attendees, notes="") -> Event:
    contract = contract_repo.get(session, contract_id)
    if contract is None:
        raise NotFound(f"Aucun contrat n°{contract_id}.")
    require(me, Action.EVENT_CREATE, contract)  # commercial du client seulement
    if not contract.is_signed:
        raise ValidationError(f"Le contrat n°{contract_id} n'est pas signé : pas encore d'événement possible.")
    if contract.event is not None:
        raise ValidationError(f"Le contrat n°{contract_id} a déjà un événement (n°{contract.event.id}).")
    start_date, end_date = _dates(start, end)
    event = event_repo.add(session, Event(
        contract=contract,
        name=clean_text(name, "Le nom de l'événement", 180),
        start_date=start_date,
        end_date=end_date,
        location=clean_text(location, "Le lieu", 255),
        attendees=clean_attendees(attendees),
        notes=notes.strip(),
    ))
    session.commit()
    return event


def assign_support(session, me, event_id, support_id) -> Event:
    """La gestion désigne le membre du support responsable de l'événement."""
    require(me, Action.EVENT_ASSIGN_SUPPORT)
    event = _get(session, event_id)
    support = collaborator_repo.get(session, support_id)
    if support is None or support.role.name != RoleName.SUPPORT:
        raise ValidationError(f"Le collaborateur n°{support_id} n'est pas membre du support.")
    if not support.is_active:
        raise ValidationError(f"{support.full_name} est désactivé : choisissez un support actif.")
    event.support_contact = support
    session.commit()
    return event


def update_event(session, me, event_id, name=None, start=None, end=None, location=None,
                 attendees=None, notes=None) -> Event:
    """Le support met à jour un événement qui lui est attribué ; seuls les champs fournis changent."""
    event = _get(session, event_id)
    require(me, Action.EVENT_UPDATE, event)
    if start is not None or end is not None:
        tz_name = get_settings().timezone
        start_date = clean_datetime(start, "La date de début", tz_name) if start else event.start_date
        end_date = clean_datetime(end, "La date de fin", tz_name) if end else event.end_date
        if _as_utc(end_date) <= _as_utc(start_date):
            raise ValidationError("La fin de l'événement doit être après son début.")
        event.start_date, event.end_date = start_date, end_date
    if name is not None:
        event.name = clean_text(name, "Le nom de l'événement", 180)
    if location is not None:
        event.location = clean_text(location, "Le lieu", 255)
    if attendees is not None:
        event.attendees = clean_attendees(attendees)
    if notes is not None:
        event.notes = notes.strip()
    session.commit()
    return event
