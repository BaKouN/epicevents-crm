"""Hachage (Argon2id) et politique des mots de passe."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from epicevents.validators import ValidationError

# NIST SP 800-63B-4 : 15 caractères minimum pour un mot de passe seul facteur, sans règle de composition.
MIN_PASSWORD_LENGTH = 15

# Paramètres par défaut d'argon2-cffi : Argon2id, profil recommandé par la RFC 9106.
_hasher = PasswordHasher()


def validate_password(password: str) -> None:
    """Lève ValidationError si le mot de passe est trop court."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f"Le mot de passe doit contenir au moins {MIN_PASSWORD_LENGTH} caractères.")


def hash_password(password: str) -> str:
    """Retourne le hash à stocker (algorithme, paramètres et sel inclus)."""
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Vrai si le mot de passe correspond au hash."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """Vrai si le hash a été calculé avec des paramètres plus faibles que les actuels."""
    return _hasher.check_needs_rehash(password_hash)
