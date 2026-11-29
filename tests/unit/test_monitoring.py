"""Tests de la journalisation Sentry : ce qui part, et surtout ce qui ne part jamais."""

import json
import secrets

from epicevents import monitoring


def test_without_dsn_sentry_stays_off(monkeypatch):
    calls = []
    monkeypatch.setattr(monitoring.sentry_sdk, "init", lambda **options: calls.append(options))

    assert monitoring.init_sentry("", "development") is False
    assert calls == []


def test_business_event_carries_tags(sentry_events):
    monitoring.record_event("Contrat signé", actor_id=3, contract_id=7)

    event = sentry_events[0]
    assert event["message"] == "Contrat signé"
    assert event["level"] == "info"
    assert event["tags"]["actor_id"] == "3" and event["tags"]["contract_id"] == "7"


def test_local_variables_never_leave_the_machine(sentry_events):
    typed_password = secrets.token_urlsafe(16)  # comme une saisie : absent du code source

    def check_login(password):
        raise RuntimeError("bug pendant le login")

    try:
        check_login(typed_password)
    except RuntimeError as error:
        monitoring.record_exception(error)

    event = sentry_events[0]
    frames = event["exception"]["values"][0]["stacktrace"]["frames"]
    assert "bug pendant le login" in json.dumps(event)      # l'erreur part bien
    assert typed_password not in json.dumps(event)          # la valeur saisie, jamais
    assert not any("vars" in frame for frame in frames)     # aucune variable locale embarquée


def test_sql_parameters_are_removed_from_breadcrumbs():
    crumb = {"category": "query", "message": "INSERT INTO clients (email) VALUES (?)",
             "data": {"db.params": ["kevin@startup.io"], "db.paramstyle": "qmark"}}

    cleaned = monitoring.strip_query_parameters(crumb, None)

    assert "db.params" not in cleaned["data"]
    assert cleaned["message"] == "INSERT INTO clients (email) VALUES (?)"
