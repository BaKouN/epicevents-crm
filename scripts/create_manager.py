"""Crée le premier compte du département gestion, qui créera ensuite les autres.

Usage : python -m scripts.create_manager
Le mot de passe est saisi à une invite masquée : jamais en argument ni dans un fichier.
"""

from getpass import getpass

from sqlalchemy.exc import IntegrityError, OperationalError

from epicevents.auth.passwords import hash_password, validate_password
from epicevents.config import get_settings
from epicevents.database import create_db_engine, create_session_factory
from epicevents.models import Collaborator, RoleName
from epicevents.repositories import roles as role_repo
from epicevents.validators import clean_email


def create_manager(session, employee_number: str, full_name: str, email: str, password: str) -> Collaborator:
    """Enregistre un collaborateur gestion ; seul le hash du mot de passe est stocké."""
    validate_password(password)
    role = role_repo.get_by_name(session, RoleName.GESTION)
    if role is None:
        raise RuntimeError("Département gestion introuvable : lancez d'abord python -m scripts.init_db.")
    manager = Collaborator(
        employee_number=employee_number,
        full_name=full_name,
        email=clean_email(email),
        password_hash=hash_password(password),
        role=role,
    )
    session.add(manager)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ValueError("Ce numéro d'employé ou cet email est déjà utilisé.")
    return manager


def ask_password() -> str:
    """Demande le mot de passe deux fois, sans l'afficher."""
    password = getpass("Mot de passe : ")
    if getpass("Confirmez le mot de passe : ") != password:
        raise ValueError("Les deux mots de passe ne correspondent pas.")
    return password


def main() -> None:
    employee_number = input("Numéro d'employé : ").strip()
    full_name = input("Nom complet : ").strip()
    email = input("Email : ").strip()
    password = ask_password()

    engine = create_db_engine(get_settings().database_url)
    with create_session_factory(engine)() as session:
        manager = create_manager(session, employee_number, full_name, email, password)
    print(f"[OK] Compte gestion créé : {manager.email}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError) as error:
        raise SystemExit(f"[ERREUR] {error}")
    except OperationalError:
        raise SystemExit("[ERREUR] Base non initialisée : lancez d'abord python -m scripts.init_db.")
