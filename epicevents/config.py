"""Configuration chargée exclusivement depuis les variables d'environnement.

Aucun secret n'est écrit dans le code : tout vient de l'environnement,
ou du fichier `.env` local (ignoré par Git).
"""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    """Paramètres d'exécution, figés une fois chargés."""

    database_url: str
    environment: str
    jwt_secret: str
    timezone: str
    sentry_dsn: str

    @classmethod
    def from_env(cls) -> "Settings":
        """Construit les paramètres depuis l'environnement."""
        default_db = f"sqlite:///{Path.cwd() / 'epicevents.db'}"
        return cls(
            database_url=os.getenv("DATABASE_URL", default_db),
            environment=os.getenv("EPIC_ENV", "development"),
            # Vide par défaut : le module des jetons refuse de signer sans vrai secret.
            jwt_secret=os.getenv("EPIC_JWT_SECRET", ""),
            # Fuseau dans lequel l'équipe saisit et lit les dates ; tout est stocké en UTC.
            timezone=os.getenv("EPIC_TIMEZONE", "Europe/Paris"),
            # Vide : Sentry désactivé (développement, tests).
            sentry_dsn=os.getenv("SENTRY_DSN", ""),
        )


def get_settings() -> Settings:
    """Retourne les paramètres lus dans l'environnement courant."""
    return Settings.from_env()
