"""Stockage local du jeton de session : fichier 0600 dans un dossier 0700."""

import os
from pathlib import Path

DEFAULT_TOKEN_PATH = Path.home() / ".epicevents" / "token"


def save_token(token: str, path: Path = DEFAULT_TOKEN_PATH) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.parent.chmod(0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as token_file:
        os.fchmod(token_file.fileno(), 0o600)  # fichier préexistant aux droits plus larges
        token_file.write(token)


def load_token(path: Path = DEFAULT_TOKEN_PATH) -> str | None:
    try:
        return path.read_text().strip() or None
    except FileNotFoundError:
        return None


def delete_token(path: Path = DEFAULT_TOKEN_PATH) -> None:
    path.unlink(missing_ok=True)
