"""Tests de la table des contrats."""

from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from tests.factories import make_client, make_collaborator, make_contract


def test_new_contract_is_unsigned_and_dated(session):
    contract = make_contract(session, make_client(session, make_collaborator(session)))

    assert contract.is_signed is False
    assert contract.created_at is not None


def test_commercial_is_deduced_from_the_client(session):
    bill = make_collaborator(session)
    client = make_client(session, bill)
    contract = make_contract(session, client)
    assert contract.commercial_contact is bill

    kate = make_collaborator(session, email="kate@epicevents.io", number="EMP-002")
    client.commercial_contact = kate
    session.commit()

    # Une seule source de vérité : changer le commercial du client suffit.
    assert contract.commercial_contact is kate


def test_amounts_are_exact_decimals(session):
    contract = make_contract(session, make_client(session, make_collaborator(session)), total="0.30", remaining="0.00")
    contract.remaining_amount = Decimal("0.10") + Decimal("0.20")
    session.commit()
    session.expire_all()

    assert contract.remaining_amount == Decimal("0.30")
    assert isinstance(contract.total_amount, Decimal)


@pytest.mark.parametrize("total, remaining", [("-1.00", "0.00"), ("100.00", "-1.00"), ("100.00", "150.00")])
def test_invalid_amounts_are_refused_by_the_database(session, total, remaining):
    client = make_client(session, make_collaborator(session))
    with pytest.raises(IntegrityError) as error:
        make_contract(session, client, total=total, remaining=remaining)
    assert "check constraint" in str(error.value).lower()


def test_client_with_contracts_cannot_be_deleted(session):
    client = make_client(session, make_collaborator(session))
    make_contract(session, client)

    session.delete(client)
    with pytest.raises(IntegrityError) as error:
        session.commit()
    assert "foreign key" in str(error.value).lower()  # SQLite et PostgreSQL
