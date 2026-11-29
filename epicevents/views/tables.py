"""Tableaux Rich des collaborateurs, clients, contrats et événements.

Sécurité : chaque donnée entre dans un tableau sous forme de Text, que Rich
affiche tel quel. Un client nommé « [bold red]Evil » s'affiche avec ses
crochets, jamais en rouge : le balisage n'existe que dans ce code, jamais
dans les données (même principe que les requêtes paramétrées contre l'injection SQL).
"""

from rich.console import Console
from rich.table import Table
from rich.text import Text

from epicevents.config import get_settings
from epicevents.validators import to_local


def console(stderr: bool = False) -> Console:
    """Console créée à chaque affichage : elle suit la sortie courante (utile aux tests)."""
    return Console(stderr=stderr, highlight=False)


def cell(value) -> Text:
    """Donnée utilisateur → Text : jamais interprétée comme du balisage."""
    return Text("-" if value is None or value == "" else str(value))


def _date(moment, with_time=False) -> Text:
    local = to_local(moment, get_settings().timezone)
    return cell(f"{local:%d/%m/%Y %H:%M}" if with_time else f"{local:%d/%m/%Y}")


def _table(title: str, *columns: str) -> Table:
    table = Table(title=title, header_style="bold cyan", show_lines=False)
    for column in columns:
        table.add_column(column, overflow="fold")  # retour à la ligne : jamais de valeur tronquée par « … »
    return table


def collaborators_table(collaborators) -> Table:
    table = _table("Collaborateurs", "#", "Numéro", "Nom", "Email", "Département", "Statut")
    for c in collaborators:
        status = Text("actif", style="green") if c.is_active else Text("désactivé", style="red")
        table.add_row(cell(c.id), cell(c.employee_number), cell(c.full_name), cell(c.email), cell(c.role.name),
                      status)
    return table


def clients_table(clients) -> Table:
    table = _table("Clients", "#", "Nom", "Email", "Téléphone", "Entreprise", "Commercial", "Créé le",
                   "Mis à jour le")
    for c in clients:
        table.add_row(cell(c.id), cell(c.full_name), cell(c.email), cell(c.phone), cell(c.company_name),
                      cell(c.commercial_contact.full_name), _date(c.created_at), _date(c.updated_at))
    return table


def contracts_table(contracts) -> Table:
    table = _table("Contrats", "#", "Client", "Entreprise", "Commercial", "Total (€)", "Reste (€)", "Statut",
                   "Créé le")
    for c in contracts:
        status = Text("signé", style="green") if c.is_signed else Text("non signé", style="yellow")
        table.add_row(cell(c.id), cell(c.client.full_name), cell(c.client.company_name),
                      cell(c.commercial_contact.full_name), cell(c.total_amount), cell(c.remaining_amount), status,
                      _date(c.created_at))
    for column in table.columns[4:6]:
        column.justify = "right"
    return table


def events_table(events) -> Table:
    """Les colonnes de la feuille Excel du support, contact client compris."""
    table = _table(f"Événements ({get_settings().timezone})", "#", "Événement", "Contrat", "Client",
                   "Contact client", "Début", "Fin", "Lieu", "Participants", "Support", "Notes")
    for e in events:
        client = e.client
        support = cell(e.support_contact.full_name) if e.support_contact else Text("à attribuer", style="yellow")
        table.add_row(cell(e.id), cell(e.name), cell(e.contract_id), cell(client.full_name),
                      cell(f"{client.email}\n{client.phone}"), _date(e.start_date, True), _date(e.end_date, True),
                      cell(e.location), cell(e.attendees), support, cell(e.notes))
    return table


def show(table: Table) -> None:
    if table.row_count == 0:
        console().print(Text("Aucun résultat.", style="dim"))
    else:
        console().print(table)


def success(message: str) -> None:
    console().print(Text.assemble(("[OK] ", "bold green"), message))


def error(message: str) -> None:
    """Les messages d'erreur peuvent contenir une saisie : eux aussi passent en Text."""
    console(stderr=True).print(Text.assemble(("[ERREUR] ", "bold red"), message))
