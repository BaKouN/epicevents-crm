"""Gestion des collaborateurs par le département gestion.

Un départ = désactivation (réversible, l'historique reste lisible).
Une demande d'effacement = anonymisation (irréversible, compte déjà désactivé).
"""

import secrets

from sqlalchemy.exc import IntegrityError

from epicevents import monitoring
from epicevents.auth.passwords import hash_password, validate_password
from epicevents.auth.permissions import Action, require
from epicevents.controllers.errors import NotFound
from epicevents.models import Collaborator
from epicevents.repositories import collaborators as collaborator_repo
from epicevents.repositories import roles as role_repo
from epicevents.validators import ValidationError, clean_email, clean_text

ANONYMIZED_NAME = "Collaborateur anonymisé"
ANONYMIZED_DOMAIN = "@epicevents.invalid"


def _role(session, role_name: str):
    role = role_repo.get_by_name(session, role_name.strip().lower())
    if role is None:
        raise ValidationError(f"Département inconnu : {role_name!r}.")
    return role


def _get(session, collaborator_id: int) -> Collaborator:
    collaborator = collaborator_repo.get(session, collaborator_id)
    if collaborator is None:
        raise NotFound(f"Aucun collaborateur n°{collaborator_id}.")
    return collaborator


def _record(message: str, me, collaborator) -> None:
    """Cahier : création et modification d'un collaborateur journalisées (identifiants seulement)."""
    monitoring.record_event(message, actor_id=me.id, collaborator_id=collaborator.id,
                            department=collaborator.role.name)


def _commit(session) -> None:
    """Enregistre ; un doublon d'email ou de numéro devient une erreur lisible."""
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ValidationError("Ce numéro d'employé ou cet email est déjà utilisé.")


def get_collaborator(session, me, collaborator_id) -> Collaborator:
    require(me, Action.COLLABORATOR_LIST)
    return _get(session, collaborator_id)


def require_can_create(me) -> None:
    require(me, Action.COLLABORATOR_CREATE)


def list_collaborators(session, me) -> list[Collaborator]:
    require(me, Action.COLLABORATOR_LIST)
    return collaborator_repo.list_all(session)


def create_collaborator(session, me, employee_number, full_name, email, role_name, password) -> Collaborator:
    require(me, Action.COLLABORATOR_CREATE)
    validate_password(password)
    collaborator = Collaborator(
        employee_number=clean_text(employee_number, "Le numéro d'employé", 32),
        full_name=clean_text(full_name, "Le nom complet", 120),
        email=clean_email(email),
        role=_role(session, role_name),
        password_hash=hash_password(password),
    )
    collaborator_repo.add(session, collaborator)
    _commit(session)
    _record("Collaborateur créé", me, collaborator)
    return collaborator


def update_collaborator(session, me, collaborator_id, full_name=None, email=None, role_name=None) -> Collaborator:
    """Modifie seulement les champs fournis."""
    require(me, Action.COLLABORATOR_UPDATE)
    collaborator = _get(session, collaborator_id)
    if full_name is not None:
        collaborator.full_name = clean_text(full_name, "Le nom complet", 120)
    if email is not None:
        collaborator.email = clean_email(email)
    if role_name is not None:
        collaborator.role = _role(session, role_name)
    _commit(session)
    _record("Collaborateur modifié", me, collaborator)
    return collaborator


def deactivate_collaborator(session, me, collaborator_id) -> Collaborator:
    require(me, Action.COLLABORATOR_DEACTIVATE)
    collaborator = _get(session, collaborator_id)
    if collaborator.id == me.id:
        raise ValidationError("Vous ne pouvez pas désactiver votre propre compte.")
    collaborator.is_active = False
    _commit(session)
    _record("Collaborateur désactivé", me, collaborator)
    return collaborator


def reactivate_collaborator(session, me, collaborator_id) -> Collaborator:
    """Annule une désactivation ; impossible après une anonymisation."""
    require(me, Action.COLLABORATOR_DEACTIVATE)
    collaborator = _get(session, collaborator_id)
    if collaborator.email.endswith(ANONYMIZED_DOMAIN):
        raise ValidationError("Compte anonymisé : il ne peut plus être réactivé, créez un nouveau compte.")
    collaborator.is_active = True
    _commit(session)
    _record("Collaborateur réactivé", me, collaborator)
    return collaborator


def check_can_be_anonymized(collaborator) -> None:
    if collaborator.is_active:
        raise ValidationError("Désactivez d'abord le compte : l'anonymisation est irréversible.")


def anonymize_collaborator(session, me, collaborator_id) -> Collaborator:
    """Efface les données personnelles ; garde l'id et le département pour l'historique."""
    require(me, Action.COLLABORATOR_ANONYMIZE)
    collaborator = _get(session, collaborator_id)
    check_can_be_anonymized(collaborator)
    collaborator.full_name = ANONYMIZED_NAME
    collaborator.email = f"anonyme-{collaborator.id}{ANONYMIZED_DOMAIN}"  # .invalid : domaine réservé (RFC 2606)
    collaborator.employee_number = f"ANON-{collaborator.id}"
    collaborator.password_hash = hash_password(secrets.token_urlsafe(32))  # mot de passe jeté aussitôt
    _commit(session)
    _record("Collaborateur anonymisé", me, collaborator)
    return collaborator
