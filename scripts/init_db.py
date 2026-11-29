"""Crée les tables et les trois départements (idempotent : relançable sans risque).

Usage : python -m scripts.init_db
"""

from sqlalchemy.engine import make_url

from epicevents.config import get_settings
from epicevents.database import create_db_engine, create_session_factory, init_db
from epicevents.models import Role, RoleName
from epicevents.repositories import roles as role_repo

DEFAULT_ROLES = {
    RoleName.GESTION: "Gère les collaborateurs et les contrats, assigne le support aux événements.",
    RoleName.COMMERCIAL: "Démarche et suit ses clients, crée les événements des contrats signés.",
    RoleName.SUPPORT: "Organise et met à jour les événements qui lui sont attribués.",
}


def seed_roles(session) -> None:
    """Insère chaque département s'il n'existe pas encore."""
    existing = role_repo.list_names(session)
    for name, description in DEFAULT_ROLES.items():
        if name not in existing:
            session.add(Role(name=name, description=description))
    session.commit()


def main() -> None:
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    init_db(engine)
    with create_session_factory(engine)() as session:
        seed_roles(session)
    # Jamais le mot de passe de la base à l'écran (historique du terminal, logs de CI).
    print(f"[OK] Base prête : {make_url(settings.database_url).render_as_string(hide_password=True)}")


if __name__ == "__main__":
    main()
