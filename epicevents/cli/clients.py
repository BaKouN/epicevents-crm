"""Commandes sur les clients : tout le monde consulte, le commercial gère les siens."""

import click

from epicevents.cli.common import fail, handle_errors, logged_in
from epicevents.controllers import clients as controller


def describe(client) -> str:
    return (f"#{client.id}  {client.full_name}  <{client.email}>  {client.phone}  {client.company_name}  "
            f"commercial : {client.commercial_contact.full_name}  "
            f"créé le {client.created_at:%d/%m/%Y}, mis à jour le {client.updated_at:%d/%m/%Y}")


@click.group()
def clients():
    """Consulter et gérer les clients."""


@clients.command("list")
@click.option("--mine", is_flag=True, help="Seulement les clients dont je suis le commercial.")
@handle_errors
def list_command(mine):
    """Lister les clients (lecture ouverte à tous)."""
    with logged_in() as (session, me):
        for client in controller.list_clients(session, me, mine=mine):
            click.echo(describe(client))


@clients.command()
@click.option("--full-name", prompt="Nom complet")
@click.option("--email", prompt="Email")
@click.option("--phone", prompt="Téléphone")
@click.option("--company-name", prompt="Entreprise")
@handle_errors
def create(full_name, email, phone, company_name):
    """Créer un client (commerciaux) ; il vous est automatiquement associé."""
    with logged_in() as (session, me):
        client = controller.create_client(session, me, full_name, email, phone, company_name)
        click.echo(f"[OK] Créé : {describe(client)}")


@clients.command()
@click.argument("client_id", type=int)
@click.option("--full-name")
@click.option("--email")
@click.option("--phone")
@click.option("--company-name")
@handle_errors
def update(client_id, full_name, email, phone, company_name):
    """Modifier un de vos clients (commerciaux)."""
    if all(value is None for value in (full_name, email, phone, company_name)):
        fail("Rien à modifier : précisez --full-name, --email, --phone ou --company-name.")
    with logged_in() as (session, me):
        client = controller.update_client(session, me, client_id, full_name, email, phone, company_name)
        click.echo(f"[OK] Modifié : {describe(client)}")


@clients.command()
@click.argument("client_id", type=int)
@click.argument("commercial_id", type=int)
@handle_errors
def reassign(client_id, commercial_id):
    """Confier un client à un autre commercial (gestion)."""
    with logged_in() as (session, me):
        client = controller.reassign_client(session, me, client_id, commercial_id)
        click.echo(f"[OK] Réattribué : {describe(client)}")
