"""Tests de la gestion des collaborateurs (contrôleur)."""

import pytest

from epicevents.auth.authentication import AuthenticationError, authenticate
from epicevents.auth.passwords import hash_password
from epicevents.auth.permissions import PermissionDenied
from epicevents.controllers import collaborators as controller
from epicevents.controllers.collaborators import ANONYMIZED_NAME
from epicevents.controllers.errors import NotFound
from epicevents.models import RoleName
from epicevents.validators import ValidationError
from tests.factories import make_client, make_collaborator

PASSWORD = "un-mot-de-passe-assez-long"


@pytest.fixture()
def dawn(session):
    return make_collaborator(session, RoleName.GESTION, email="dawn@epicevents.io", number="EMP-001")


@pytest.fixture()
def bill(session):
    return make_collaborator(session, RoleName.COMMERCIAL, email="bill@epicevents.io", number="EMP-002")


def create_kate(session, dawn, **overrides):
    fields = dict(employee_number="EMP-003", full_name="Kate Hastroff", email="Kate@EpicEvents.io",
                  role_name="support", password=PASSWORD)
    fields.update(overrides)
    return controller.create_collaborator(session, dawn, **fields)


def test_gestion_creates_a_collaborator_who_can_log_in(session, dawn):
    kate = create_kate(session, dawn)

    assert kate.email == "kate@epicevents.io"
    assert kate.role.name == RoleName.SUPPORT
    assert authenticate(session, "KATE@epicevents.io", PASSWORD) is kate


def test_other_departments_cannot_manage_collaborators(session, dawn, bill):
    with pytest.raises(PermissionDenied):
        create_kate(session, bill)
    with pytest.raises(PermissionDenied):
        controller.list_collaborators(session, bill)
    with pytest.raises(PermissionDenied):
        controller.deactivate_collaborator(session, bill, dawn.id)


@pytest.mark.parametrize("overrides, message", [
    ({"email": "pas-un-email"}, "Email invalide"),
    ({"full_name": "   "}, "obligatoire"),
    ({"role_name": "stagiaire"}, "Département inconnu"),
    ({"password": "trop-court"}, "15 caractères"),
    ({"email": "BILL@epicevents.io"}, "déjà utilisé"),
])
def test_invalid_input_is_refused_before_saving(session, dawn, bill, overrides, message):
    with pytest.raises(ValueError, match=message):
        create_kate(session, dawn, **overrides)

    assert len(controller.list_collaborators(session, dawn)) == 2


def test_update_changes_only_the_given_fields(session, dawn, bill):
    controller.update_collaborator(session, dawn, bill.id, role_name="Support")

    assert bill.role.name == RoleName.SUPPORT
    assert bill.full_name == "Bill Boquet"


def test_unknown_collaborator_is_reported(session, dawn):
    with pytest.raises(NotFound):
        controller.update_collaborator(session, dawn, 999, full_name="X")


def test_deactivated_collaborator_cannot_log_in_but_keeps_their_clients(session, dawn, bill):
    client = make_client(session, bill)
    bill.password_hash = hash_password(PASSWORD)

    controller.deactivate_collaborator(session, dawn, bill.id)

    with pytest.raises(AuthenticationError, match="désactivé"):
        authenticate(session, "bill@epicevents.io", PASSWORD)
    assert client.commercial_contact.full_name == "Bill Boquet"


def test_gestion_cannot_deactivate_themselves(session, dawn):
    with pytest.raises(ValidationError):
        controller.deactivate_collaborator(session, dawn, dawn.id)


def test_active_account_cannot_be_anonymized(session, dawn, bill):
    with pytest.raises(ValidationError, match="Désactivez d'abord"):
        controller.anonymize_collaborator(session, dawn, bill.id)


def test_anonymization_erases_personal_data_but_keeps_links(session, dawn, bill):
    client = make_client(session, bill)
    controller.deactivate_collaborator(session, dawn, bill.id)

    controller.anonymize_collaborator(session, dawn, bill.id)

    assert bill.full_name == ANONYMIZED_NAME
    assert bill.email == f"anonyme-{bill.id}@epicevents.invalid"
    assert bill.employee_number == f"ANON-{bill.id}"
    assert bill.role.name == RoleName.COMMERCIAL
    assert client.commercial_contact is bill  # le client garde un lien valide


def test_deactivated_collaborator_can_be_reactivated_and_log_in_again(session, dawn, bill):
    bill.password_hash = hash_password(PASSWORD)
    controller.deactivate_collaborator(session, dawn, bill.id)

    controller.reactivate_collaborator(session, dawn, bill.id)

    assert authenticate(session, "bill@epicevents.io", PASSWORD) is bill


def test_anonymized_collaborator_cannot_be_reactivated(session, dawn, bill):
    controller.deactivate_collaborator(session, dawn, bill.id)
    controller.anonymize_collaborator(session, dawn, bill.id)

    with pytest.raises(ValidationError, match="anonymisé"):
        controller.reactivate_collaborator(session, dawn, bill.id)
    assert not bill.is_active


def test_list_shows_active_accounts_first_then_by_id(session, dawn, bill):
    kate = create_kate(session, dawn)
    controller.deactivate_collaborator(session, dawn, bill.id)

    assert controller.list_collaborators(session, dawn) == [dawn, kate, bill]


def test_update_validates_and_lowercases_the_email(session, dawn, bill):
    with pytest.raises(ValidationError):
        controller.update_collaborator(session, dawn, bill.id, email="pas-un-email")

    controller.update_collaborator(session, dawn, bill.id, email="Bill.B@EpicEvents.io")
    assert bill.email == "bill.b@epicevents.io"
