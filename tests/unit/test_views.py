"""Tests de l'affichage : les données ne sont jamais interprétées comme du balisage Rich."""

from datetime import datetime
from types import SimpleNamespace

from rich.console import Console

from epicevents.views import tables

EVIL = "[bold red]Evil[/bold red] [link=https://phishing.example]cliquez[/link]"


def render_in_color(table) -> str:
    """Rendu dans un vrai terminal couleur, codes ANSI compris."""
    color_console = Console(force_terminal=True, color_system="truecolor", width=250)
    with color_console.capture() as capture:
        color_console.print(table)
    return capture.get()


def evil_client():
    now = datetime(2026, 6, 4, 13, 0)
    return SimpleNamespace(id=1, full_name=EVIL, email="evil@x.io", phone="+33 6 00 00 00 00",
                           company_name="X", commercial_contact=SimpleNamespace(full_name="Bill"),
                           created_at=now, updated_at=now)


def test_markup_in_data_is_shown_literally():
    output = render_in_color(tables.clients_table([evil_client()]))

    assert "[bold red]Evil[/bold red]" in output  # les crochets restent visibles
    assert "\x1b[1;31mEvil" not in output          # pas de rouge gras : rien n'a été interprété
    assert "\x1b]8;" not in output                 # pas de lien cliquable caché


def test_every_cell_is_plain_text():
    assert tables.cell(EVIL).plain == EVIL
    assert tables.cell(None).plain == "-"


def test_values_are_never_cut_in_a_narrow_terminal():
    narrow = Console(width=60)
    with narrow.capture() as capture:
        narrow.print(tables.clients_table([evil_client()]))

    assert "…" not in capture.get()
