"""Point d'entrée de la CLI et commandes de session : login, whoami, logout."""

import click

from epicevents.auth import token_store
from epicevents.auth.authentication import authenticate
from epicevents.auth.tokens import create_token
from epicevents.cli import common
from epicevents.cli.clients import clients
from epicevents.cli.contracts import contracts
from epicevents.cli.events import events
from epicevents.cli.collaborators import collaborators
from epicevents import monitoring
from epicevents.config import get_settings
from epicevents.views import tables as views


@click.group()
def cli():
    """Epic Events CRM."""
    settings = get_settings()
    monitoring.init_sentry(settings.sentry_dsn, settings.environment)


cli.add_command(collaborators)
cli.add_command(clients)
cli.add_command(contracts)
cli.add_command(events)


@cli.command()
@click.option("--email", prompt="Email")
@common.handle_errors
def login(email):
    """Se connecter ; le mot de passe est demandé à une invite masquée."""
    password = click.prompt("Mot de passe", hide_input=True)
    with common.open_session() as session:
        collaborator = authenticate(session, email, password)
        token = create_token(collaborator.id, get_settings().jwt_secret)
        greeting = f"Connecté : {collaborator.full_name} ({collaborator.role.name})."
    token_store.save_token(token, token_store.DEFAULT_TOKEN_PATH)
    views.success(greeting)


@cli.command()
@common.handle_errors
def whoami():
    """Afficher le collaborateur connecté."""
    with common.logged_in() as (_session, me):
        views.show(views.collaborators_table([me]))


@cli.command()
def logout():
    """Se déconnecter : supprime le jeton de la machine."""
    token_store.delete_token(token_store.DEFAULT_TOKEN_PATH)
    views.success("Déconnecté.")
