"""Configuration lue depuis l'environnement (et un `.env` local, hors Git)."""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:

    database_url: str
    environment: str
    jwt_secret: str
    timezone: str
    sentry_dsn: str

    @classmethod
    def from_env(cls) -> "Settings":
        default_db = f"sqlite:///{Path.cwd() / 'epicevents.db'}"
        return cls(
            database_url=os.getenv("DATABASE_URL", default_db),
            environment=os.getenv("EPIC_ENV", "development"),
            # Vide par défaut : aucun jeton n'est signé sans vrai secret.
            jwt_secret=os.getenv("EPIC_JWT_SECRET", ""),
            # Fuseau de saisie et d'affichage ; stockage en UTC.
            timezone=os.getenv("EPIC_TIMEZONE", "Europe/Paris"),
            # Vide : Sentry désactivé.
            sentry_dsn=os.getenv("SENTRY_DSN", ""),
        )


def get_settings() -> Settings:
    return Settings.from_env()
