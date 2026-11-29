"""Tests des commandes contracts (CLI)."""

from decimal import Decimal

import pytest
from click.testing import CliRunner

from epicevents.cli import main
from epicevents.models import Contract, RoleName
from tests.factories import make_client, make_collaborator, make_contract


@pytest.fixture()
def bill(session):
    return make_collaborator(session, RoleName.COMMERCIAL, email="bill@epicevents.io", number="EMP-002")


@pytest.fixture()
def dawn(session):
    return make_collaborator(session, RoleName.GESTION, email="dawn@epicevents.io", number="EMP-001")


def run(*args, input=None):
    return CliRunner().invoke(main.cli, ["contracts", *args], input=input)


def test_gestion_creates_a_contract_with_a_french_decimal(session, as_user, dawn, bill):
    client = make_client(session, bill)
    as_user(dawn)

    result = run("create", "--client-id", str(client.id), "--total", "1500,50")

    assert result.exit_code == 0, result.output
    assert result.output.count("1500.50") == 2  # total et reste
    assert "non signé" in result.output and "Bill Boquet" in result.output


def test_filters_combine(session, as_user, bill):
    client = make_client(session, bill)
    make_contract(session, client, total="100.00", remaining="0.00")
    make_contract(session, client, total="200.00", remaining="50.00")
    as_user(bill)

    output = run("list", "--mine", "--unpaid").output
    assert "200.00" in output and "100.00" not in output


def test_commercial_updates_what_remains_to_pay(session, as_user, bill):
    contract = make_contract(session, make_client(session, bill))
    as_user(bill)

    result = run("update", str(contract.id), "--remaining", "250")

    assert result.exit_code == 0, result.output
    assert session.get(Contract, contract.id).remaining_amount == Decimal("250.00")


def test_invalid_amount_gives_a_clear_error(session, as_user, bill):
    contract = make_contract(session, make_client(session, bill))
    as_user(bill)

    result = run("update", str(contract.id), "--remaining", "beaucoup")

    assert result.exit_code == 1
    assert "[ERREUR] Le reste à payer doit être un nombre" in result.output


def test_signing_asks_for_confirmation_and_is_final(session, as_user, bill):
    contract = make_contract(session, make_client(session, bill))
    as_user(bill)

    assert run("sign", str(contract.id), input="n\n").exit_code == 1
    assert not session.get(Contract, contract.id).is_signed

    assert run("sign", str(contract.id), input="y\n").exit_code == 0
    assert session.get(Contract, contract.id).is_signed

    again = run("sign", str(contract.id), input="y\n")
    assert again.exit_code == 1
    assert "déjà signé" in again.output
    assert "Signer ce contrat ?" not in again.output  # refusé avant la question


def test_other_commercial_is_refused_before_confirming(session, as_user, bill):
    contract = make_contract(session, make_client(session, bill))
    as_user(make_collaborator(session, RoleName.COMMERCIAL, email="jane@epicevents.io", number="EMP-003"))

    result = run("sign", str(contract.id), input="y\n")

    assert result.exit_code == 1
    assert "pas responsable" in result.output
    assert "Signer ce contrat ?" not in result.output
