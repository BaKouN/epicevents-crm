"""Tests de la validation des saisies."""

from decimal import Decimal

import pytest

from epicevents.validators import ValidationError, clean_amount, clean_email, clean_phone, clean_text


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
