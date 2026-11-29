"""Tests de la validation des saisies."""

from datetime import datetime, timezone
from decimal import Decimal

import pytest

from epicevents.validators import (
    ValidationError, clean_amount, clean_attendees, clean_datetime, clean_email, clean_phone, clean_text, to_local,
)


def test_email_is_lowercased_and_trimmed():
    assert clean_email("  Dawn@EpicEvents.io ") == "dawn@epicevents.io"


@pytest.mark.parametrize("email", ["", "dawn", "dawn@", "@epicevents.io", "dawn@epicevents", "da wn@epicevents.io"])
def test_malformed_email_is_refused(email):
    with pytest.raises(ValidationError):
        clean_email(email)


def test_text_is_trimmed_and_required():
    assert clean_text("  Bill  ", "Le nom", 10) == "Bill"
    with pytest.raises(ValidationError, match="obligatoire"):
        clean_text("   ", "Le nom", 10)


def test_text_longer_than_the_column_is_refused():
    with pytest.raises(ValidationError, match="10 caractères maximum"):
        clean_text("x" * 11, "Le nom", 10)


@pytest.mark.parametrize("phone", ["+678 123 456 78", "+1 234 567 8901", "(01) 23-45-67-89", "0612345678"])
def test_usual_phone_formats_are_accepted(phone):
    assert clean_phone(f"  {phone} ") == phone


@pytest.mark.parametrize("phone", ["", "12345", "06 12 ab 34 56", "+33 6 12; DROP TABLE clients", "+ - ( ) . . ."])
def test_invalid_phone_is_refused(phone):
    with pytest.raises(ValidationError):
        clean_phone(phone)


@pytest.mark.parametrize("value, expected", [("1000", "1000.00"), ("1000,5", "1000.50"), ("0.10", "0.10")])
def test_amount_is_an_exact_decimal(value, expected):
    assert clean_amount(value, "Le montant") == Decimal(expected)


@pytest.mark.parametrize("value, message", [
    ("abc", "un nombre"), ("NaN", "un nombre"), ("Infinity", "un nombre"),
    ("-1", "négatif"), ("10.001", "2 décimales"), ("100000000", "maximum"),
])
def test_invalid_amount_is_refused(value, message):
    with pytest.raises(ValidationError, match=message):
        clean_amount(value, "Le montant")


def test_paris_time_is_stored_in_utc_and_follows_daylight_saving():
    summer = clean_datetime("2026-06-04 15:00", "Le début", "Europe/Paris")
    winter = clean_datetime("2026-12-04 15:00", "Le début", "Europe/Paris")

    assert summer == datetime(2026, 6, 4, 13, 0, tzinfo=timezone.utc)  # UTC+2 en été
    assert winter == datetime(2026, 12, 4, 14, 0, tzinfo=timezone.utc)  # UTC+1 en hiver


def test_utc_from_the_database_is_shown_in_paris_time():
    stored = datetime(2026, 6, 4, 13, 0)  # SQLite relit sans fuseau

    assert to_local(stored, "Europe/Paris").strftime("%H:%M") == "15:00"


@pytest.mark.parametrize("value", ["04/06/2026 15:00", "2026-06-04", "2026-13-01 10:00", "demain"])
def test_badly_formatted_date_is_refused(value):
    with pytest.raises(ValidationError, match="AAAA-MM-JJ HH:MM"):
        clean_datetime(value, "Le début", "Europe/Paris")


def test_unknown_timezone_is_refused():
    with pytest.raises(ValidationError, match="Fuseau horaire inconnu"):
        clean_datetime("2026-06-04 15:00", "Le début", "Mars/Olympus")


@pytest.mark.parametrize("value, message", [("-1", "négatif"), ("beaucoup", "entier"), ("7.5", "entier")])
def test_invalid_attendees_are_refused(value, message):
    with pytest.raises(ValidationError, match=message):
        clean_attendees(value)
