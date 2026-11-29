"""Commandes sur les événements."""

import click

from epicevents.cli.common import fail, handle_errors, logged_in
from epicevents.views import tables as views
from epicevents.controllers import events as controller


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
        views.show(views.events_table(controller.list_events(session, me, mine=mine, unassigned=unassigned)))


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
        views.success("Créé.")
        views.show(views.events_table([event]))


@events.command()
@click.argument("event_id", type=int)
@click.argument("support_id", type=int)
@handle_errors
def assign(event_id, support_id):
    """Attribuer un membre du support à l'événement (gestion)."""
    with logged_in() as (session, me):
        event = controller.assign_support(session, me, event_id, support_id)
        views.success("Attribué.")
        views.show(views.events_table([event]))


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
        views.success("Modifié.")
        views.show(views.events_table([event]))
