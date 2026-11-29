"""Journalisation Sentry : exceptions inattendues et événements métier exigés par le cahier.

Rien de personnel ne part chez Sentry : pas de nom, pas d'email, pas de mot de
passe ni de hash. Les événements portent seulement des identifiants (#id),
des départements et des actions.
"""

import sentry_sdk


def strip_query_parameters(crumb, _hint):
    """Les requêtes SQL du fil d'Ariane gardent leur texte (avec des ?) mais jamais leurs valeurs.

    Constaté par les tests : sans ce filtre, l'intégration SQLAlchemy joint les paramètres
    (nom, email, hash du mot de passe) à chaque événement, même avec database_query_data=False.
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
            # Par défaut, le SDK 3 envoie les variables locales de chaque frame SANS les masquer :
            # un mot de passe en cours de vérification partirait en clair.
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
    """Une commande CLI se termine aussitôt : on envoie tout de suite plutôt qu'à la sortie,
    où le SDK afficherait « Sentry is attempting to send… » à l'utilisateur."""
    sentry_sdk.flush(timeout=2)
