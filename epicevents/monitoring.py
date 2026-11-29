"""Journalisation Sentry : exceptions inattendues et événements métier exigés par le cahier.

Rien de personnel ne part chez Sentry : pas de nom, pas d'email, pas de mot de
passe ni de hash. Les événements portent seulement des identifiants (#id),
des départements et des actions.
"""

import sentry_sdk


def strip_query_parameters(crumb, _hint):
    """Retire les valeurs des requêtes SQL du fil d'Ariane.

    L'intégration SQLAlchemy les joint à chaque événement (noms, emails, hashes),
    même avec database_query_data=False.
    """
    if crumb.get("category") == "query":
        crumb.get("data", {}).pop("db.params", None)
    return crumb


def init_sentry(dsn: str, environment: str) -> bool:
    """Active Sentry si un DSN est configuré (SENTRY_DSN) ; sinon ne fait rien (dev, tests)."""
    if not dsn:
        return False
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        data_collection={
            # Aucune identité automatique (id, email, IP).
            "user_info": False,
            # Par défaut, le SDK 3 envoie les variables locales non masquées (mots de passe compris).
            "stack_frame_variables": False,
        },
        before_breadcrumb=strip_query_parameters,
    )
    return True


def record_event(message: str, level: str = "info", **tags) -> None:
    """Envoie un événement métier ; ne fait rien si Sentry n'est pas initialisé."""
    with sentry_sdk.new_scope() as scope:
        for key, value in tags.items():
            scope.set_tag(key, str(value))
        sentry_sdk.capture_message(message, level=level)
    _send_now()


def record_exception(error: BaseException) -> None:
    sentry_sdk.capture_exception(error)
    _send_now()


def _send_now() -> None:
    """Envoi immédiat : à la sortie de la CLI, le SDK afficherait un message d'attente."""
    sentry_sdk.flush(timeout=2)
