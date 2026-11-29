"""Autorisation : que peut faire ce collaborateur ? (son identité est vérifiée par authentication).

Toutes les règles sont ici, tirées du cahier des charges. Tout ce qui n'est pas
explicitement autorisé est refusé. Le département vient toujours de la base,
jamais du jeton.
"""

from enum import StrEnum

from epicevents import monitoring
from epicevents.models import RoleName


class Action(StrEnum):
    COLLABORATOR_LIST = "collaborator:list"
    COLLABORATOR_CREATE = "collaborator:create"
    COLLABORATOR_UPDATE = "collaborator:update"
    COLLABORATOR_DEACTIVATE = "collaborator:deactivate"
    COLLABORATOR_ANONYMIZE = "collaborator:anonymize"
    CLIENT_READ = "client:read"
    CLIENT_CREATE = "client:create"
    CLIENT_UPDATE = "client:update"
    CLIENT_REASSIGN = "client:reassign"
    CONTRACT_READ = "contract:read"
    CONTRACT_CREATE = "contract:create"
    CONTRACT_UPDATE = "contract:update"
    EVENT_READ = "event:read"
    EVENT_CREATE = "event:create"
    EVENT_UPDATE = "event:update"
    EVENT_ASSIGN_SUPPORT = "event:assign_support"


# Cahier des charges : tous les collaborateurs lisent tous les clients, contrats et événements.
READ_ALL = {Action.CLIENT_READ, Action.CONTRACT_READ, Action.EVENT_READ}

ROLE_PERMISSIONS: dict[str, set[Action]] = {
    RoleName.GESTION: READ_ALL | {
        Action.COLLABORATOR_LIST,
        Action.COLLABORATOR_CREATE,
        Action.COLLABORATOR_UPDATE,
        Action.COLLABORATOR_DEACTIVATE,
        Action.COLLABORATOR_ANONYMIZE,
        Action.CLIENT_REASSIGN,
        Action.CONTRACT_CREATE,
        Action.CONTRACT_UPDATE,
        Action.EVENT_ASSIGN_SUPPORT,
    },
    RoleName.COMMERCIAL: READ_ALL | {
        Action.CLIENT_CREATE,
        Action.CLIENT_UPDATE,
        Action.CONTRACT_UPDATE,
        Action.EVENT_CREATE,
    },
    RoleName.SUPPORT: READ_ALL | {
        Action.EVENT_UPDATE,
    },
}

# Droits limités à ce dont le collaborateur est responsable : (département, action) -> règle.
OWNERSHIP_RULES = {
    (RoleName.COMMERCIAL, Action.CLIENT_UPDATE): lambda me, client: client.commercial_contact_id == me.id,
    (RoleName.COMMERCIAL, Action.CONTRACT_UPDATE): lambda me, contract: contract.client.commercial_contact_id == me.id,
    (RoleName.COMMERCIAL, Action.EVENT_CREATE): lambda me, contract: contract.client.commercial_contact_id == me.id,
    (RoleName.SUPPORT, Action.EVENT_UPDATE): lambda me, event: event.support_contact_id == me.id,
}


class PermissionDenied(Exception):
    """Le collaborateur n'a pas le droit de faire cette action."""


def can(collaborator, action: Action, target=None) -> bool:
    """Vrai seulement si le département autorise l'action et, si besoin, sur cette cible-là."""
    if not collaborator.is_active:
        return False
    role = collaborator.role.name
    if action not in ROLE_PERMISSIONS.get(role, set()):
        return False
    rule = OWNERSHIP_RULES.get((role, action))
    if rule is None:
        return True
    # Règle de propriété sans cible : impossible de vérifier, donc refusé.
    return target is not None and rule(collaborator, target)


def require(collaborator, action: Action, target=None) -> None:
    """Lève PermissionDenied si l'action n'est pas autorisée."""
    if can(collaborator, action, target):
        return
    # Un collaborateur connecté tente ce qu'il n'a pas le droit de faire : signal de sécurité.
    monitoring.record_event(
        "Permission refusée", level="warning",
        collaborator_id=collaborator.id, department=collaborator.role.name, action=action.value,
        target_id=getattr(target, "id", "-"),
    )
    if collaborator.is_active and action in ROLE_PERMISSIONS.get(collaborator.role.name, set()):
        # Le département a ce droit, mais pas sur cette cible : ce n'est pas la sienne.
        raise PermissionDenied("Action non autorisée : vous n'êtes pas responsable de cet élément.")
    raise PermissionDenied("Action non autorisée pour votre département.")
