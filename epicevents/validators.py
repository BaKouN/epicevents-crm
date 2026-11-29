"""Validation et normalisation des saisies, avant toute écriture en base."""

import re

# Chiffres, espaces, +, tirets, points et parenthèses : +678 123 456 78, (01) 23-45-67-89...
PHONE_PATTERN = re.compile(r"^\+?[0-9 ().-]{6,32}$")

# Volontairement simple : un @, un domaine avec un point, aucun espace. L'email réel se vérifie en l'utilisant.
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ValidationError(ValueError):
    """Saisie refusée ; le message explique quoi corriger."""


def normalize_email(email: str) -> str:
    """Minuscules et sans espaces autour : Dawn@Epic.io et dawn@epic.io sont le même compte."""
    return email.strip().lower()


def clean_email(email: str) -> str:
    email = normalize_email(email)
    if len(email) > 255 or not EMAIL_PATTERN.match(email):
        raise ValidationError(f"Email invalide : {email!r}.")
    return email


def clean_text(value: str, field: str, max_length: int) -> str:
    """Texte obligatoire, sans espaces autour, dans la longueur de la colonne."""
    value = value.strip()
    if not value:
        raise ValidationError(f"{field} est obligatoire.")
    if len(value) > max_length:
        raise ValidationError(f"{field} : {max_length} caractères maximum.")
    return value


def clean_phone(phone: str) -> str:
    phone = phone.strip()
    if not PHONE_PATTERN.match(phone) or sum(char.isdigit() for char in phone) < 6:
        raise ValidationError(f"Téléphone invalide : {phone!r}.")
    return phone
