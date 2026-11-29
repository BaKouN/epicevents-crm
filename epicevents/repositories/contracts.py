"""Requêtes sur les contrats."""

from sqlalchemy import select

from epicevents.models import Client, Contract


def get(session, contract_id: int) -> Contract | None:
    return session.get(Contract, contract_id)


def list_filtered(session, commercial_id=None, unsigned=False, unpaid=False) -> list[Contract]:
    """Contrats, éventuellement filtrés : d'un commercial, non signés, pas entièrement payés."""
    query = select(Contract).join(Contract.client).order_by(Contract.created_at.desc())
    if commercial_id is not None:
        query = query.where(Client.commercial_contact_id == commercial_id)
    if unsigned:
        query = query.where(Contract.is_signed.is_(False))
    if unpaid:
        query = query.where(Contract.remaining_amount > 0)
    return list(session.scalars(query))


def add(session, contract: Contract) -> Contract:
    session.add(contract)
    return contract
