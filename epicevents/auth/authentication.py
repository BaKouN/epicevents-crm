"""Authentification : qui est le collaborateur ? (ses droits sont vérifiés ailleurs)."""

from functools import cache

from epicevents.auth.passwords import hash_password, needs_rehash, verify_password
from epicevents.auth.tokens import TokenError, decode_token
from epicevents.models import Collaborator
from epicevents.repositories import collaborators as collaborator_repo
from epicevents.validators import normalize_email

INVALID_CREDENTIALS = "Email ou mot de passe incorrect."
INACTIVE_ACCOUNT = "Compte désactivé : contactez le département gestion."


class AuthenticationError(Exception):
    """Identifiants refusés, ou compte désactivé."""


@cache
def _dummy_hash() -> str:
    """Hash factice, calculé une fois, vérifié quand l'email est inconnu."""
    return hash_password("mot-de-passe-factice-pour-egaliser-le-temps")


def authenticate(session, email: str, password: str) -> Collaborator:
    """Retourne le collaborateur si l'email et le mot de passe correspondent."""
    collaborator = collaborator_repo.get_by_email(session, normalize_email(email))
    if collaborator is None:
        # Même travail qu'avec un vrai compte : le temps de réponse ne révèle pas si l'email existe.
        verify_password(_dummy_hash(), password)
        raise AuthenticationError(INVALID_CREDENTIALS)
    if not verify_password(collaborator.password_hash, password):
        raise AuthenticationError(INVALID_CREDENTIALS)
    # Seul celui qui connaît le bon mot de passe apprend que le compte est désactivé.
    if not collaborator.is_active:
        raise AuthenticationError(INACTIVE_ACCOUNT)
    if needs_rehash(collaborator.password_hash):
        collaborator.password_hash = hash_password(password)
        session.commit()
    return collaborator


def current_collaborator(session, token: str | None, secret: str) -> Collaborator:
    """Retrouve le collaborateur du jeton et relit en base son statut actif."""
    if token is None:
        raise TokenError("Vous n'êtes pas connecté : lancez d'abord login.")
    collaborator = collaborator_repo.get(session, decode_token(token, secret))
    if collaborator is None or not collaborator.is_active:
        raise AuthenticationError(INACTIVE_ACCOUNT)
    return collaborator
