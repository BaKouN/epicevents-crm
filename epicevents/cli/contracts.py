"""Commandes sur les contrats."""

import click

from epicevents.cli.common import fail, handle_errors, logged_in
from epicevents.controllers import contracts as controller


def describe(contract) -> str:
    status = "signé" if contract.is_signed else "non signé"
    return (f"#{contract.id}  client : {contract.client.full_name} ({contract.client.company_name})  "
            f"commercial : {contract.commercial_contact.full_name}  "
            f"total : {contract.total_amount} €  reste : {contract.remaining_amount} €  "
            f"{status}  créé le {contract.created_at:%d/%m/%Y}")


@click.group()
def contracts():
    """Consulter et gérer les contrats."""


@contracts.command("list")
@click.option("--mine", is_flag=True, help="Seulement les contrats de mes clients.")
@click.option("--unsigned", is_flag=True, help="Seulement les contrats non signés.")
@click.option("--unpaid", is_flag=True, help="Seulement les contrats pas entièrement payés.")
@handle_errors
def list_command(mine, unsigned, unpaid):
    """Lister les contrats (lecture ouverte à tous), avec des filtres combinables."""
    with logged_in() as (session, me):
        for contract in controller.list_contracts(session, me, mine=mine, unsigned=unsigned, unpaid=unpaid):
            click.echo(describe(contract))


@contracts.command()
@click.option("--client-id", type=int, prompt="Numéro du client")
@click.option("--total", prompt="Montant total (€)")
@click.option("--remaining", help="Reste à payer (€) ; par défaut le montant total.")
@handle_errors
def create(client_id, total, remaining):
    """Créer un contrat non signé pour un client (gestion)."""
    with logged_in() as (session, me):
        contract = controller.create_contract(session, me, client_id, total, remaining)
        click.echo(f"[OK] Créé : {describe(contract)}")


@contracts.command()
@click.argument("contract_id", type=int)
@click.option("--total", help="Nouveau montant total (€).")
@click.option("--remaining", help="Nouveau reste à payer (€).")
@handle_errors
def update(contract_id, total, remaining):
    """Modifier les montants d'un contrat (gestion, ou commercial du client)."""
    if total is None and remaining is None:
        fail("Rien à modifier : précisez --total ou --remaining.")
    with logged_in() as (session, me):
        contract = controller.update_contract(session, me, contract_id, total, remaining)
        click.echo(f"[OK] Modifié : {describe(contract)}")


@contracts.command()
@click.argument("contract_id", type=int)
@handle_errors
def sign(contract_id):
    """Marquer un contrat comme signé (définitif)."""
    with logged_in() as (session, me):
        contract = controller.get_contract(session, me, contract_id)
        controller.check_can_sign(me, contract)  # refus avant de demander confirmation
        click.echo(describe(contract))
        if not click.confirm("La signature est définitive. Signer ce contrat ?"):
            fail("Annulé : rien n'a été modifié.")
        contract = controller.sign_contract(session, me, contract_id)
        click.echo(f"[OK] Signé : {describe(contract)}")
