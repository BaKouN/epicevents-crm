"""Garde le jeton sur la machine entre deux commandes, lisible par son seul propriétaire.

Même principe que gh ou aws : un fichier 0600 dans un dossier 0700 du dossier personnel.
"""

import os
from pathlib import Path

DEFAULT_TOKEN_PATH = Path.home() / ".epicevents" / "token"


def save_token(token: str, path: Path = DEFAULT_TOKEN_PATH) -> None:
    """Écrit le jeton dans un fichier créé directement en 0600 (aucun instant lisible par d'autres)."""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.parent.chmod(0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as token_file:
        os.fchmod(token_file.fileno(), 0o600)  # cas d'un fichier existant créé avec d'autres droits
        token_file.write(token)


def load_token(path: Path = DEFAULT_TOKEN_PATH) -> str | None:
    """Retourne le jeton enregistré, ou None si personne n'est connecté."""
    try:
        return path.read_text().strip() or None
    except FileNotFoundError:
        return None


def delete_token(path: Path = DEFAULT_TOKEN_PATH) -> None:
    """Supprime le jeton (déconnexion) ; ne fait rien s'il n'existe pas."""
    path.unlink(missing_ok=True)
