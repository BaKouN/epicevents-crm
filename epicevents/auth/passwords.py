"""Hachage des mots de passe avec Argon2id (salé, lent, résistant aux GPU)."""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# Paramètres par défaut d'argon2-cffi : Argon2id, profil recommandé par la RFC 9106.
_hasher = PasswordHasher()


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
