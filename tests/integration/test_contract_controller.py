"""Tests de la gestion des contrats (contrôleur)."""

from decimal import Decimal

import pytest

from epicevents.auth.permissions import PermissionDenied
from epicevents.controllers import contracts as controller
from epicevents.controllers.errors import NotFound
from epicevents.models import RoleName
from epicevents.validators import ValidationError
from tests.factories import make_client, make_collaborator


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
def kevin(session, bill):
    return make_client(session, bill)


def test_gestion_creates_an_unsigned_unpaid_contract(session, dawn, kevin, bill):
    contract = controller.create_contract(session, dawn, kevin.id, "1500,50")

    assert contract.total_amount == contract.remaining_amount == Decimal("1500.50")
    assert contract.is_signed is False
    assert contract.commercial_contact is bill  # déduit du client


def test_only_gestion_creates_contracts(session, bill, kevin):
    with pytest.raises(PermissionDenied):
        controller.create_contract(session, bill, kevin.id, "1000")


def test_contract_needs_an_existing_client(session, dawn):
    with pytest.raises(NotFound):
        controller.create_contract(session, dawn, 999, "1000")


def test_remaining_above_total_is_refused_with_a_clear_message(session, dawn, kevin):
    with pytest.raises(ValidationError, match="dépasse le montant total"):
        controller.create_contract(session, dawn, kevin.id, "100", "150")


def test_commercial_updates_contracts_of_their_clients_only(session, dawn, bill, jane, kevin):
    contract = controller.create_contract(session, dawn, kevin.id, "1000")

    controller.update_contract(session, bill, contract.id, remaining_amount="400")
    assert contract.remaining_amount == Decimal("400.00")

    with pytest.raises(PermissionDenied, match="pas responsable"):
        controller.update_contract(session, jane, contract.id, remaining_amount="0")


def test_gestion_updates_any_contract(session, dawn, kevin):
    contract = controller.create_contract(session, dawn, kevin.id, "1000")

    controller.update_contract(session, dawn, contract.id, total_amount="1200")

    assert contract.total_amount == Decimal("1200.00")


def test_lowering_the_total_below_what_remains_is_refused(session, dawn, kevin):
    contract = controller.create_contract(session, dawn, kevin.id, "1000")

    with pytest.raises(ValidationError, match="dépasse"):
        controller.update_contract(session, dawn, contract.id, total_amount="500")
    assert contract.total_amount == Decimal("1000.00")


def test_signature_is_final(session, dawn, bill, kevin):
    contract = controller.create_contract(session, dawn, kevin.id, "1000")

    controller.sign_contract(session, bill, contract.id)
    assert contract.is_signed

    with pytest.raises(ValidationError, match="déjà signé"):
        controller.sign_contract(session, dawn, contract.id)


def test_update_cannot_unsign(session, dawn, kevin):
    contract = controller.create_contract(session, dawn, kevin.id, "1000")
    controller.sign_contract(session, dawn, contract.id)

    with pytest.raises(TypeError):
        controller.update_contract(session, dawn, contract.id, is_signed=False)


def test_filters_unsigned_unpaid_and_mine(session, dawn, bill, jane, kevin):
    lou = make_client(session, jane, email="lou@bouzin.grd")
    paid_signed = controller.create_contract(session, dawn, kevin.id, "1000", "0")
    controller.sign_contract(session, dawn, paid_signed.id)
    unpaid_unsigned = controller.create_contract(session, dawn, kevin.id, "500")
    janes = controller.create_contract(session, dawn, lou.id, "300")

    assert set(controller.list_contracts(session, bill, unsigned=True)) == {unpaid_unsigned, janes}
    assert set(controller.list_contracts(session, bill, unpaid=True)) == {unpaid_unsigned, janes}
    assert set(controller.list_contracts(session, bill, mine=True)) == {paid_signed, unpaid_unsigned}
    assert controller.list_contracts(session, bill, mine=True, unpaid=True) == [unpaid_unsigned]


def test_unknown_contract_is_reported(session, dawn):
    with pytest.raises(NotFound):
        controller.update_contract(session, dawn, 999, total_amount="10")
