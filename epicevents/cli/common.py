"""Outils partagés par toutes les commandes : session, collaborateur connecté, erreurs."""

from contextlib import contextmanager
from functools import wraps

from epicevents import monitoring
from epicevents.auth import token_store
from epicevents.auth.authentication import AuthenticationError, current_collaborator
from epicevents.auth.permissions import PermissionDenied
from epicevents.auth.tokens import TokenError
from epicevents.config import get_settings
from epicevents.controllers.errors import NotFound
from epicevents.database import create_db_engine, create_session_factory
from epicevents.validators import ValidationError
from epicevents.views import tables as views

# Erreurs attendues : un message clair, pas de trace Python.
EXPECTED_ERRORS = (AuthenticationError, TokenError, PermissionDenied, NotFound, ValidationError)


def open_session():
    return create_session_factory(create_db_engine(get_settings().database_url))()


def fail(message: str) -> None:
    views.error(message)
    raise SystemExit(1)


def handle_errors(command):
    @wraps(command)
    def wrapper(*args, **kwargs):
        try:
            return command(*args, **kwargs)
        except EXPECTED_ERRORS as error:
            fail(str(error))
        except Exception as error:
            # Trace complète vers Sentry, aucun détail interne affiché.
            monitoring.record_exception(error)
            fail("Erreur inattendue : elle a été signalée à l'équipe technique.")
    return wrapper


@contextmanager
def logged_in():
    token = token_store.load_token(token_store.DEFAULT_TOKEN_PATH)
    with open_session() as session:
        yield session, current_collaborator(session, token, get_settings().jwt_secret)
