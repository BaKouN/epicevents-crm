"""Bout en bout : les vraies commandes, dans de vrais processus, comme dans un terminal.

Contrairement aux tests fonctionnels (CliRunner, même processus), rien n'est remplacé :
vraie base SQLite sur disque, vrai dossier personnel, vrai fichier de jeton, vrai .env ignoré.
"""

import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[2]
PASSWORD = "un-mot-de-passe-assez-long"
DAWN = f"EMP-001\nDawn\ndawn@epicevents.io\n{PASSWORD}\n{PASSWORD}\n"


@pytest.fixture()
def env(tmp_path):
    return {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),  # le jeton ira dans tmp_path/.epicevents/token
        "DATABASE_URL": f"sqlite:///{tmp_path / 'e2e.db'}",
        "EPIC_JWT_SECRET": "e2e-" + "x" * 40,
        "EPIC_TIMEZONE": "Europe/Paris",
        "SENTRY_DSN": "",
        "COLUMNS": "250",
    }


def run(env, *args, stdin=""):
    # Sans terminal de contrôle, getpass lit stdin au lieu d'ouvrir /dev/tty :
    # le test reste non interactif même lancé depuis un vrai terminal.
    return subprocess.run([sys.executable, *args], input=stdin, capture_output=True, text=True,
                          cwd=PROJECT, env=env, timeout=60, start_new_session=True)


def test_install_then_login_whoami_logout(env, tmp_path):
    assert run(env, "-m", "scripts.init_db").returncode == 0

    created = run(env, "-m", "scripts.create_manager",
                  stdin=f"EMP-001\nDawn Stanley\nDawn@EpicEvents.io\n{PASSWORD}\n{PASSWORD}\n")
    assert created.returncode == 0, created.stderr
    assert "dawn@epicevents.io" in created.stdout

    login = run(env, "epicevents.py", "login", "--email", "dawn@epicevents.io", stdin=f"{PASSWORD}\n")
    assert login.returncode == 0, login.stderr
    token = tmp_path / ".epicevents" / "token"
    assert stat.S_IMODE(token.stat().st_mode) == 0o600

    whoami = run(env, "epicevents.py", "whoami")
    assert "Dawn Stanley" in whoami.stdout and "gestion" in whoami.stdout

    assert run(env, "epicevents.py", "logout").returncode == 0
    assert not token.exists()
    assert run(env, "epicevents.py", "whoami").returncode == 1


def test_wrong_password_and_missing_database_give_clean_errors(env):
    missing = run(env, "-m", "scripts.create_manager", stdin=DAWN)
    assert missing.returncode == 1
    assert "lancez d'abord python -m scripts.init_db" in missing.stderr
    assert "Traceback" not in missing.stderr

    run(env, "-m", "scripts.init_db")
    run(env, "-m", "scripts.create_manager", stdin=DAWN)
    wrong = run(env, "epicevents.py", "login", "--email", "dawn@epicevents.io", stdin="mauvais-mot-de-passe\n")
    assert wrong.returncode == 1
    assert "Email ou mot de passe incorrect" in wrong.stderr


def test_init_db_never_prints_the_database_password(env):
    env["DATABASE_URL"] = "postgresql+psycopg://epicevents:mot-de-passe-secret@localhost:1/epicevents"

    result = run(env, "-m", "scripts.init_db")

    assert "mot-de-passe-secret" not in result.stdout + result.stderr
