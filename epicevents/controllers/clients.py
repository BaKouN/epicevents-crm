"""Clients : le commercial crée et suit les siens, tout le monde les consulte.

Changer le commercial d'un client est réservé à la gestion : un commercial ne
peut ni confier son client à un collègue, ni s'en retirer, sans validation.
"""

from sqlalchemy.exc import IntegrityError

from epicevents.auth.permissions import Action, require
from epicevents.controllers.errors import NotFound
from epicevents.models import Client, RoleName
from epicevents.repositories import clients as client_repo
from epicevents.repositories import collaborators as collaborator_repo
from epicevents.validators import ValidationError, clean_email, clean_phone, clean_text


def _get(session, client_id: int) -> Client:
    client = client_repo.get(session, client_id)
    if client is None:
        raise NotFound(f"Aucun client n°{client_id}.")
    return client


def _commit(session) -> None:
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ValidationError("Un client utilise déjà cet email.")


def list_clients(session, me, mine: bool = False) -> list[Client]:
    """Tous les clients (lecture ouverte à tous), ou seulement les miens."""
    require(me, Action.CLIENT_READ)
    return client_repo.list_all(session, commercial_id=me.id if mine else None)


def get_client(session, me, client_id: int) -> Client:
    require(me, Action.CLIENT_READ)
    return _get(session, client_id)


def create_client(session, me, full_name, email, phone, company_name) -> Client:
    """Le client est automatiquement associé au commercial qui le crée (cahier des charges)."""
    require(me, Action.CLIENT_CREATE)
    client = Client(
        full_name=clean_text(full_name, "Le nom complet", 120),
        email=clean_email(email),
        phone=clean_phone(phone),
        company_name=clean_text(company_name, "Le nom de l'entreprise", 150),
        commercial_contact=me,
    )
    client_repo.add(session, client)
    _commit(session)
    return client


def update_client(session, me, client_id, full_name=None, email=None, phone=None, company_name=None) -> Client:
    """Modifie seulement les champs fournis ; le commercial associé ne change pas ici."""
    client = _get(session, client_id)
    require(me, Action.CLIENT_UPDATE, client)
    if full_name is not None:
        client.full_name = clean_text(full_name, "Le nom complet", 120)
    if email is not None:
        client.email = clean_email(email)
    if phone is not None:
        client.phone = clean_phone(phone)
    if company_name is not None:
        client.company_name = clean_text(company_name, "Le nom de l'entreprise", 150)
    _commit(session)
    return client


def reassign_client(session, me, client_id, commercial_id) -> Client:
    """La gestion confie le client à un autre commercial, actif (départ, réorganisation)."""
    require(me, Action.CLIENT_REASSIGN)
    client = _get(session, client_id)
    commercial = collaborator_repo.get(session, commercial_id)
    if commercial is None or commercial.role.name != RoleName.COMMERCIAL:
        raise ValidationError(f"Le collaborateur n°{commercial_id} n'est pas un commercial.")
    if not commercial.is_active:
        raise ValidationError(f"{commercial.full_name} est désactivé : choisissez un commercial actif.")
    client.commercial_contact = commercial
    _commit(session)
    return client
