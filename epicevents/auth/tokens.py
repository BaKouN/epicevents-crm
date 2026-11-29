"""Jetons JWT : prouvent l'identité d'un collaborateur entre deux commandes.

Le jeton ne contient que l'identifiant du collaborateur. Son département et son
statut actif sont relus en base à chaque commande : un compte désactivé perd
ses droits immédiatement, même si son jeton est encore valide.
"""

from datetime import datetime, timedelta, timezone

import jwt

ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(hours=8)  # une journée de travail
MIN_SECRET_LENGTH = 32  # HS256 : une clé d'au moins 256 bits (RFC 7518, section 3.2)


class TokenError(Exception):
    """Jeton absent, expiré, falsifié ou secret de signature inutilisable."""


def check_secret(secret: str) -> None:
    """Refuse un secret vide, trop court ou laissé à sa valeur d'exemple."""
    if not secret or "CHANGE_ME" in secret:
        raise TokenError("EPIC_JWT_SECRET n'est pas défini : voir .env.example.")
    if len(secret) < MIN_SECRET_LENGTH:
        raise TokenError(f"EPIC_JWT_SECRET doit contenir au moins {MIN_SECRET_LENGTH} caractères.")


def create_token(collaborator_id: int, secret: str, lifetime: timedelta = TOKEN_LIFETIME) -> str:
    """Signe un jeton qui identifie le collaborateur jusqu'à son expiration."""
    check_secret(secret)
    now = datetime.now(timezone.utc)
    payload = {"sub": str(collaborator_id), "iat": now, "exp": now + lifetime}
    return jwt.encode(payload, secret, algorithm=ALGORITHM)


def decode_token(token: str, secret: str) -> int:
    """Vérifie la signature et l'expiration, puis retourne l'identifiant du collaborateur."""
    check_secret(secret)
    try:
        # algorithms imposé : un jeton signé autrement (ou « none ») est refusé.
        payload = jwt.decode(token, secret, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]})
    except jwt.ExpiredSignatureError:
        raise TokenError("Session expirée : reconnectez-vous.")
    except jwt.InvalidTokenError:
        raise TokenError("Jeton invalide : reconnectez-vous.")
    return int(payload["sub"])
