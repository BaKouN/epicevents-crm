"""Tests de la validation des saisies."""

import pytest

from epicevents.validators import ValidationError, clean_email, clean_text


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
