"""Contrats : la gestion les crée et les modifie tous, le commercial modifie ceux de ses clients.

La signature est définitive : un contrat signé ne redevient jamais non signé,
car un événement ne peut exister que pour un contrat signé.
"""

from epicevents import monitoring
from epicevents.auth.permissions import Action, require
from epicevents.controllers.errors import NotFound
from epicevents.models import Contract
from epicevents.repositories import clients as client_repo
from epicevents.repositories import contracts as contract_repo
from epicevents.validators import ValidationError, clean_amount


def _get(session, contract_id: int) -> Contract:
    contract = contract_repo.get(session, contract_id)
    if contract is None:
        raise NotFound(f"Aucun contrat n°{contract_id}.")
    return contract


def _check_amounts(total, remaining) -> None:
    """Même règle que le CHECK en base, vérifiée avant pour un message clair."""
    if remaining > total:
        raise ValidationError(f"Le reste à payer ({remaining} €) dépasse le montant total ({total} €).")


def list_contracts(session, me, mine=False, unsigned=False, unpaid=False) -> list[Contract]:
    require(me, Action.CONTRACT_READ)
    return contract_repo.list_filtered(session, me.id if mine else None, unsigned, unpaid)


def get_contract(session, me, contract_id: int) -> Contract:
    require(me, Action.CONTRACT_READ)
    return _get(session, contract_id)


def create_contract(session, me, client_id, total_amount, remaining_amount=None) -> Contract:
    """Crée un contrat non signé ; sans reste à payer précisé, rien n'est encore payé."""
    require(me, Action.CONTRACT_CREATE)
    client = client_repo.get(session, client_id)
    if client is None:
        raise NotFound(f"Aucun client n°{client_id}.")
    total = clean_amount(total_amount, "Le montant total")
    remaining = total if remaining_amount is None else clean_amount(remaining_amount, "Le reste à payer")
    _check_amounts(total, remaining)
    contract = contract_repo.add(session, Contract(client=client, total_amount=total, remaining_amount=remaining))
    session.commit()
    return contract


def update_contract(session, me, contract_id, total_amount=None, remaining_amount=None) -> Contract:
    """Modifie les montants ; la signature passe par sign_contract, et ne s'annule pas."""
    contract = _get(session, contract_id)
    require(me, Action.CONTRACT_UPDATE, contract)
    total = contract.total_amount if total_amount is None else clean_amount(total_amount, "Le montant total")
    remaining = (contract.remaining_amount if remaining_amount is None
                 else clean_amount(remaining_amount, "Le reste à payer"))
    _check_amounts(total, remaining)
    contract.total_amount, contract.remaining_amount = total, remaining
    session.commit()
    return contract


def check_can_sign(me, contract) -> None:
    """Droit de modifier ce contrat, et contrat pas encore signé."""
    require(me, Action.CONTRACT_UPDATE, contract)
    if contract.is_signed:
        raise ValidationError(f"Le contrat n°{contract.id} est déjà signé.")


def sign_contract(session, me, contract_id) -> Contract:
    contract = _get(session, contract_id)
    check_can_sign(me, contract)
    contract.is_signed = True
    session.commit()
    # Cahier : la signature d'un contrat est journalisée.
    monitoring.record_event("Contrat signé", actor_id=me.id, contract_id=contract.id, client_id=contract.client_id)
    return contract
