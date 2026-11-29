"""Commandes sur les événements."""

import click

from epicevents.cli.common import fail, handle_errors, logged_in
from epicevents.config import get_settings
from epicevents.controllers import events as controller
from epicevents.validators import to_local


def describe(event) -> str:
    """Les mêmes informations que la feuille Excel du support, contact client compris."""
    tz_name = get_settings().timezone
    client = event.client
    support = event.support_contact.full_name if event.support_contact else "à attribuer"
    return (f"#{event.id}  {event.name}  contrat #{event.contract_id}\n"
            f"    client : {client.full_name}  <{client.email}>  {client.phone}\n"
            f"    du {to_local(event.start_date, tz_name):%d/%m/%Y %H:%M} "
            f"au {to_local(event.end_date, tz_name):%d/%m/%Y %H:%M}  ({tz_name})\n"
            f"    lieu : {event.location}  participants : {event.attendees}  support : {support}\n"
            f"    notes : {event.notes or '-'}")


@click.group()
def events():
    """Consulter et gérer les événements."""


@events.command("list")
@click.option("--mine", is_flag=True, help="Seulement les événements qui me sont attribués.")
@click.option("--unassigned", is_flag=True, help="Seulement les événements sans support.")
@handle_errors
def list_command(mine, unassigned):
    """Lister les événements (lecture ouverte à tous)."""
    with logged_in() as (session, me):
        for event in controller.list_events(session, me, mine=mine, unassigned=unassigned):
            click.echo(describe(event))


@events.command()
@click.option("--contract-id", type=int, prompt="Numéro du contrat signé")
@click.option("--name", prompt="Nom de l'événement")
@click.option("--start", prompt="Début (AAAA-MM-JJ HH:MM)")
@click.option("--end", prompt="Fin (AAAA-MM-JJ HH:MM)")
@click.option("--location", prompt="Lieu")
@click.option("--attendees", prompt="Nombre de participants")
@click.option("--notes", default="", help="Notes pour le support.")
@handle_errors
def create(contract_id, name, start, end, location, attendees, notes):
    """Créer l'événement d'un contrat signé (commercial du client)."""
    with logged_in() as (session, me):
        event = controller.create_event(session, me, contract_id, name, start, end, location, attendees, notes)
        click.echo(f"[OK] Créé :\n{describe(event)}")


@events.command()
@click.argument("event_id", type=int)
@click.argument("support_id", type=int)
@handle_errors
def assign(event_id, support_id):
    """Attribuer un membre du support à l'événement (gestion)."""
    with logged_in() as (session, me):
        event = controller.assign_support(session, me, event_id, support_id)
        click.echo(f"[OK] Attribué :\n{describe(event)}")


@events.command()
@click.argument("event_id", type=int)
@click.option("--name")
@click.option("--start", help="AAAA-MM-JJ HH:MM")
@click.option("--end", help="AAAA-MM-JJ HH:MM")
@click.option("--location")
@click.option("--attendees")
@click.option("--notes")
@handle_errors
def update(event_id, name, start, end, location, attendees, notes):
    """Mettre à jour un événement qui vous est attribué (support)."""
    if all(value is None for value in (name, start, end, location, attendees, notes)):
        fail("Rien à modifier : précisez au moins une option (--help pour la liste).")
    with logged_in() as (session, me):
        event = controller.update_event(session, me, event_id, name, start, end, location, attendees, notes)
        click.echo(f"[OK] Modifié :\n{describe(event)}")
