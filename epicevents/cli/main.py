"""Commandes de session : login, whoami, logout."""

import click

from epicevents.auth import token_store
from epicevents.auth.authentication import AuthenticationError, authenticate, current_collaborator
from epicevents.auth.tokens import TokenError, create_token
from epicevents.config import get_settings
from epicevents.database import create_db_engine, create_session_factory


def open_session():
    """Ouvre une session sur la base configurée par DATABASE_URL."""
    return create_session_factory(create_db_engine(get_settings().database_url))()


def fail(message: str) -> None:
    """Affiche l'erreur sur la sortie d'erreur et quitte avec le code 1."""
    click.echo(f"[ERREUR] {message}", err=True)
    raise SystemExit(1)


@click.group()
def cli():
    """Epic Events CRM."""


@cli.command()
@click.option("--email", prompt="Email")
def login(email):
    """Se connecter ; le mot de passe est demandé à une invite masquée."""
    password = click.prompt("Mot de passe", hide_input=True)
    try:
        with open_session() as session:
            collaborator = authenticate(session, email, password)
            token = create_token(collaborator.id, get_settings().jwt_secret)
            greeting = f"[OK] Connecté : {collaborator.full_name} ({collaborator.role.name})."
    except (AuthenticationError, TokenError) as error:
        fail(str(error))
    token_store.save_token(token, token_store.DEFAULT_TOKEN_PATH)
    click.echo(greeting)


@cli.command()
def whoami():
    """Afficher le collaborateur connecté."""
    token = token_store.load_token(token_store.DEFAULT_TOKEN_PATH)
    try:
        with open_session() as session:
            collaborator = current_collaborator(session, token, get_settings().jwt_secret)
            click.echo(f"{collaborator.full_name} <{collaborator.email}> : {collaborator.role.name}")
    except (AuthenticationError, TokenError) as error:
        fail(str(error))


@cli.command()
def logout():
    """Se déconnecter : supprime le jeton de la machine."""
    token_store.delete_token(token_store.DEFAULT_TOKEN_PATH)
    click.echo("[OK] Déconnecté.")
