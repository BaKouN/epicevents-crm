"""Commandes du département gestion pour gérer les collaborateurs."""

import click

from epicevents.cli.common import fail, handle_errors, logged_in
from epicevents.controllers import collaborators as controller
from epicevents.models import RoleName

ROLE_CHOICE = click.Choice([role.value for role in RoleName], case_sensitive=False)


def describe(collaborator) -> str:
    status = "actif" if collaborator.is_active else "désactivé"
    return (f"#{collaborator.id}  {collaborator.employee_number}  {collaborator.full_name}  "
            f"<{collaborator.email}>  {collaborator.role.name}  ({status})")


@click.group()
def collaborators():
    """Gérer les collaborateurs (département gestion)."""


@collaborators.command("list")
@handle_errors
def list_command():
    """Lister les collaborateurs."""
    with logged_in() as (session, me):
        for collaborator in controller.list_collaborators(session, me):
            click.echo(describe(collaborator))


@collaborators.command()
@click.option("--employee-number", prompt="Numéro d'employé")
@click.option("--full-name", prompt="Nom complet")
@click.option("--email", prompt="Email")
@click.option("--role", prompt="Département", type=ROLE_CHOICE)
@handle_errors
def create(employee_number, full_name, email, role):
    """Créer un collaborateur ; le mot de passe est demandé à une invite masquée."""
    with logged_in() as (session, me):
        controller.require_can_create(me)  # refus immédiat, avant de demander le mot de passe
        password = click.prompt("Mot de passe", hide_input=True, confirmation_prompt="Confirmez le mot de passe")
        collaborator = controller.create_collaborator(session, me, employee_number, full_name, email, role, password)
        click.echo(f"[OK] Créé : {describe(collaborator)}")


@collaborators.command()
@click.argument("collaborator_id", type=int)
@click.option("--full-name")
@click.option("--email")
@click.option("--role", type=ROLE_CHOICE)
@handle_errors
def update(collaborator_id, full_name, email, role):
    """Modifier le nom, l'email ou le département d'un collaborateur."""
    if full_name is None and email is None and role is None:
        fail("Rien à modifier : précisez --full-name, --email ou --role.")
    with logged_in() as (session, me):
        collaborator = controller.update_collaborator(session, me, collaborator_id, full_name, email, role)
        click.echo(f"[OK] Modifié : {describe(collaborator)}")


@collaborators.command()
@click.argument("collaborator_id", type=int)
@handle_errors
def deactivate(collaborator_id):
    """Désactiver un collaborateur qui quitte l'entreprise (réversible)."""
    with logged_in() as (session, me):
        target = controller.get_collaborator(session, me, collaborator_id)
        click.echo(describe(target))
        if not click.confirm("Désactiver ce compte ?"):
            fail("Annulé : rien n'a été modifié.")
        controller.deactivate_collaborator(session, me, collaborator_id)
        click.echo(f"[OK] Désactivé : {describe(target)}")


@collaborators.command()
@click.argument("collaborator_id", type=int)
@handle_errors
def reactivate(collaborator_id):
    """Réactiver un collaborateur désactivé (pas un compte anonymisé)."""
    with logged_in() as (session, me):
        collaborator = controller.reactivate_collaborator(session, me, collaborator_id)
        click.echo(f"[OK] Réactivé : {describe(collaborator)}")


@collaborators.command()
@click.argument("collaborator_id", type=int)
@handle_errors
def anonymize(collaborator_id):
    """Anonymiser un collaborateur désactivé (demande d'effacement, IRRÉVERSIBLE)."""
    with logged_in() as (session, me):
        target = controller.get_collaborator(session, me, collaborator_id)
        controller.check_can_be_anonymized(target)  # refus avant de faire retaper quoi que ce soit
        click.echo(describe(target))
        click.echo("Action irréversible : nom, email et numéro d'employé seront effacés.")
        # Comme la suppression d'un dépôt GitHub : on retape l'identifiant pour prouver qu'on a lu.
        if click.prompt("Retapez le numéro d'employé pour confirmer") != target.employee_number:
            fail("Numéro différent : rien n'a été modifié.")
        controller.anonymize_collaborator(session, me, collaborator_id)
        click.echo(f"[OK] Anonymisé : {describe(target)}")
