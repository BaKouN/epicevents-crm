"""Tests de la gestion des clients (contrôleur)."""

import pytest

from epicevents.auth.permissions import PermissionDenied
from epicevents.controllers import clients as controller
from epicevents.controllers.errors import NotFound
from epicevents.models import RoleName
from epicevents.validators import ValidationError
from tests.factories import make_collaborator


@pytest.fixture()
def dawn(session):
    return make_collaborator(session, RoleName.GESTION, email="dawn@epicevents.io", number="EMP-001")


@pytest.fixture()
def bill(session):
    return make_collaborator(session, RoleName.COMMERCIAL, email="bill@epicevents.io", number="EMP-002")


@pytest.fixture()
def jane(session):
    return make_collaborator(session, RoleName.COMMERCIAL, email="jane@epicevents.io", number="EMP-003")


@pytest.fixture()
def kate(session):
    return make_collaborator(session, RoleName.SUPPORT, email="kate@epicevents.io", number="EMP-004")


def create_kevin(session, commercial, **overrides):
    fields = dict(full_name="Kevin Casey", email="Kevin@Startup.io", phone="+678 123 456 78",
                  company_name="Cool Startup LLC")
    fields.update(overrides)
    return controller.create_client(session, commercial, **fields)


def test_new_client_is_assigned_to_the_commercial_who_creates_it(session, bill):
    client = create_kevin(session, bill)

    assert client.commercial_contact is bill
    assert client.email == "kevin@startup.io"


@pytest.mark.parametrize("role_fixture", ["dawn", "kate"])
def test_only_commercials_create_clients(session, request, role_fixture):
    with pytest.raises(PermissionDenied):
        create_kevin(session, request.getfixturevalue(role_fixture))


@pytest.mark.parametrize("overrides, message", [
    ({"email": "pas-un-email"}, "Email invalide"),
    ({"phone": "abc"}, "Téléphone invalide"),
    ({"company_name": " "}, "obligatoire"),
])
def test_invalid_client_is_refused(session, bill, overrides, message):
    with pytest.raises(ValidationError, match=message):
        create_kevin(session, bill, **overrides)


def test_duplicate_email_gives_a_clear_error(session, bill, jane):
    create_kevin(session, bill)
    with pytest.raises(ValidationError, match="déjà cet email"):
        create_kevin(session, jane, email="kevin@startup.io")


def test_everyone_reads_every_client(session, bill, jane, kate, dawn):
    create_kevin(session, bill)
    create_kevin(session, jane, email="lou@bouzin.grd")

    for reader in (bill, jane, kate, dawn):
        assert len(controller.list_clients(session, reader)) == 2


def test_commercial_can_list_only_their_clients(session, bill, jane):
    mine = create_kevin(session, bill)
    create_kevin(session, jane, email="lou@bouzin.grd")

    assert controller.list_clients(session, bill, mine=True) == [mine]


def test_commercial_updates_their_client_only(session, bill, jane):
    client = create_kevin(session, bill)

    controller.update_client(session, bill, client.id, phone="+33 6 00 00 00 00")
    assert client.phone == "+33 6 00 00 00 00"

    with pytest.raises(PermissionDenied):
        controller.update_client(session, jane, client.id, phone="+33 6 11 11 11 11")


def test_unknown_client_is_reported(session, bill):
    with pytest.raises(NotFound):
        controller.update_client(session, bill, 999, phone="+33 6 00 00 00 00")


def test_only_gestion_reassigns_a_client(session, dawn, bill, jane):
    client = create_kevin(session, bill)

    with pytest.raises(PermissionDenied):
        controller.reassign_client(session, bill, client.id, jane.id)  # se retirer ou refiler un client

    controller.reassign_client(session, dawn, client.id, jane.id)
    assert client.commercial_contact is jane


def test_client_goes_only_to_an_active_commercial(session, dawn, bill, jane, kate):
    client = create_kevin(session, bill)

    with pytest.raises(ValidationError, match="pas un commercial"):
        controller.reassign_client(session, dawn, client.id, kate.id)

    jane.is_active = False
    session.commit()
    with pytest.raises(ValidationError, match="désactivé"):
        controller.reassign_client(session, dawn, client.id, jane.id)
    assert client.commercial_contact is bill


@pytest.mark.parametrize("field, value", [("full_name", " "), ("email", "pas-un-email"), ("phone", "abc"),
                                          ("company_name", " ")])
def test_updates_are_validated_like_creations(session, bill, field, value):
    client = create_kevin(session, bill)

    with pytest.raises(ValidationError):
        controller.update_client(session, bill, client.id, **{field: value})


def test_update_can_change_every_field(session, bill):
    client = create_kevin(session, bill)

    controller.update_client(session, bill, client.id, full_name="Kevin C.", email="K@Startup.io",
                             company_name="Cool Startup SAS")

    assert (client.full_name, client.email, client.company_name) == ("Kevin C.", "k@startup.io", "Cool Startup SAS")
