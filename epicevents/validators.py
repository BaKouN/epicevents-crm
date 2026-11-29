"""Validation et normalisation des saisies, avant toute écriture en base."""

import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DATETIME_FORMAT = "%Y-%m-%d %H:%M"

# Numeric(10, 2) en base : au plus 8 chiffres avant la virgule.
MAX_AMOUNT = Decimal("99999999.99")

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


def clean_amount(value, field: str) -> Decimal:
    """Montant en euros : Decimal exact, positif, au plus 2 décimales (virgule ou point acceptés)."""
    try:
        amount = Decimal(str(value).strip().replace(",", "."))
    except InvalidOperation:
        raise ValidationError(f"{field} doit être un nombre : {value!r}.")
    if not amount.is_finite():
        raise ValidationError(f"{field} doit être un nombre : {value!r}.")
    if amount < 0:
        raise ValidationError(f"{field} ne peut pas être négatif.")
    if amount != amount.quantize(Decimal("0.01")):
        raise ValidationError(f"{field} : 2 décimales maximum (centimes).")
    if amount > MAX_AMOUNT:
        raise ValidationError(f"{field} : {MAX_AMOUNT} € maximum.")
    return amount.quantize(Decimal("0.01"))


def _zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValidationError(f"Fuseau horaire inconnu : {name!r} (EPIC_TIMEZONE).")


def clean_datetime(value: str, field: str, tz_name: str) -> datetime:
    """Date saisie en heure locale (AAAA-MM-JJ HH:MM), convertie en UTC pour la base."""
    try:
        local = datetime.strptime(value.strip(), DATETIME_FORMAT)
    except ValueError:
        raise ValidationError(f"{field} : format attendu AAAA-MM-JJ HH:MM, reçu {value!r}.")
    return local.replace(tzinfo=_zone(tz_name)).astimezone(timezone.utc)


def to_local(moment: datetime, tz_name: str) -> datetime:
    """Date lue en base (UTC, sans fuseau sous SQLite) affichée dans le fuseau de l'équipe."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(_zone(tz_name))


def clean_attendees(value) -> int:
    try:
        attendees = int(str(value).strip())
    except ValueError:
        raise ValidationError(f"Le nombre de participants doit être un entier : {value!r}.")
    if attendees < 0:
        raise ValidationError("Le nombre de participants ne peut pas être négatif.")
    return attendees
