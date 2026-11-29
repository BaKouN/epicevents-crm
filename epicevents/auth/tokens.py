"""Jetons de session JWT.

Le jeton ne porte que l'identifiant du collaborateur : département et statut actif
sont relus en base à chaque commande, un compte désactivé perd ses droits aussitôt.
"""

from datetime import datetime, timedelta, timezone

import jwt

ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(hours=8)  # une journée de travail
MIN_SECRET_LENGTH = 32  # HS256 : une clé d'au moins 256 bits (RFC 7518, section 3.2)


class TokenError(Exception):
    """Jeton absent, expiré, falsifié ou secret de signature inutilisable."""


def check_secret(secret: str) -> None:
    if not secret or "CHANGE_ME" in secret:
        raise TokenError("EPIC_JWT_SECRET n'est pas défini : voir .env.example.")
    if len(secret) < MIN_SECRET_LENGTH:
        raise TokenError(f"EPIC_JWT_SECRET doit contenir au moins {MIN_SECRET_LENGTH} caractères.")


def create_token(collaborator_id: int, secret: str, lifetime: timedelta = TOKEN_LIFETIME) -> str:
    check_secret(secret)
    now = datetime.now(timezone.utc)
    payload = {"sub": str(collaborator_id), "iat": now, "exp": now + lifetime}
    return jwt.encode(payload, secret, algorithm=ALGORITHM)


def decode_token(token: str, secret: str) -> int:
    """Retourne l'identifiant du collaborateur ; lève TokenError si le jeton est invalide."""
    check_secret(secret)
    try:
        # Algorithme imposé : refuse « none » et tout autre algorithme.
        payload = jwt.decode(token, secret, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]})
    except jwt.ExpiredSignatureError:
        raise TokenError("Session expirée : reconnectez-vous.")
    except jwt.InvalidTokenError:
        raise TokenError("Jeton invalide : reconnectez-vous.")
    return int(payload["sub"])
