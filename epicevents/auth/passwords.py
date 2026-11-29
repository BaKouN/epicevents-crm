"""Hachage des mots de passe avec Argon2id (salé, lent, résistant aux GPU)."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from epicevents.validators import ValidationError

# NIST SP 800-63B-4 : au moins 15 caractères quand le mot de passe est le seul facteur,
# et aucune règle de composition imposée (majuscule, chiffre, symbole...).
MIN_PASSWORD_LENGTH = 15

# Paramètres par défaut d'argon2-cffi : Argon2id, profil recommandé par la RFC 9106.
_hasher = PasswordHasher()


def validate_password(password: str) -> None:
    """Lève ValidationError si le mot de passe est trop court (len compte les caractères Unicode)."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(f"Le mot de passe doit contenir au moins {MIN_PASSWORD_LENGTH} caractères.")


def hash_password(password: str) -> str:
    """Retourne le hash à stocker ; il contient l'algorithme, les paramètres et un sel aléatoire."""
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Vrai si le mot de passe correspond ; faux aussi si le hash stocké est illisible."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """Vrai si le hash a été calculé avec des paramètres plus faibles que les actuels."""
    return _hasher.check_needs_rehash(password_hash)
