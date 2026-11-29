"""Les événements exigés par le cahier partent vers Sentry, sans aucune donnée personnelle."""

import json

import pytest

from epicevents.auth.permissions import PermissionDenied
from epicevents.controllers import clients as client_controller
from epicevents.controllers import collaborators as collaborator_controller
from epicevents.controllers import contracts as contract_controller
from epicevents.models import RoleName
from tests.factories import make_client, make_collaborator, make_contract

PASSWORD = "un-mot-de-passe-assez-long"


@pytest.fixture()
def dawn(session):
    return make_collaborator(session, RoleName.GESTION, email="dawn@epicevents.io", number="EMP-001")


def without_source_code(events):
    """Sentry joint quelques lignes du code source autour de l'appel ; elles contiennent ici les
    valeurs écrites en dur dans le test. On vérifie tout le reste : tags, fil d'Ariane, contexte."""
    events = json.loads(json.dumps(events))
    for event in events:
        for thread in event.get("threads", {}).get("values", []) + event.get("exception", {}).get("values", []):
            for frame in (thread.get("stacktrace") or {}).get("frames", []):
                for key in ("pre_context", "context_line", "post_context"):
                    frame.pop(key, None)
    return json.dumps(events)


def messages(sentry_events):
    return [event["message"] for event in sentry_events]


def test_collaborator_creation_and_update_are_recorded_without_personal_data(session, sentry_events, dawn):
    kate = collaborator_controller.create_collaborator(session, dawn, "EMP-003", "Kate Hastroff",
                                                       "kate@epicevents.io", "support", PASSWORD)
    collaborator_controller.update_collaborator(session, dawn, kate.id, full_name="Kate H.")

    assert messages(sentry_events) == ["Collaborateur créé", "Collaborateur modifié"]
    assert sentry_events[0]["tags"]["collaborator_id"] == str(kate.id)
    assert sentry_events[0]["tags"]["actor_id"] == str(dawn.id)
    payload = without_source_code(sentry_events)
    for personal in ("Kate", "kate@epicevents.io", "dawn@epicevents.io", PASSWORD, "$argon2"):
        assert personal not in payload


def test_contract_signature_is_recorded(session, sentry_events, dawn):
    bill = make_collaborator(session, RoleName.COMMERCIAL, email="bill@epicevents.io", number="EMP-002")
    contract = make_contract(session, make_client(session, bill))

    contract_controller.sign_contract(session, bill, contract.id)

    assert messages(sentry_events) == ["Contrat signé"]
    assert sentry_events[0]["tags"]["contract_id"] == str(contract.id)


def test_permission_denied_is_recorded_as_a_warning(session, sentry_events):
    kate = make_collaborator(session, RoleName.SUPPORT, email="kate@epicevents.io", number="EMP-003")

    with pytest.raises(PermissionDenied):
        client_controller.create_client(session, kate, "Kevin", "kevin@startup.io", "+33 6 00 00 00 00", "X")

    event = sentry_events[0]
    assert (event["message"], event["level"]) == ("Permission refusée", "warning")
    assert event["tags"]["action"] == "client:create"
    assert event["tags"]["department"] == "support"
    assert "kevin@startup.io" not in without_source_code([event])  # la saisie refusée ne part pas


def test_typos_are_not_sent(session, sentry_events, dawn):
    with pytest.raises(ValueError):
        collaborator_controller.create_collaborator(session, dawn, "EMP-003", "Kate", "pas-un-email",
                                                    "support", PASSWORD)

    assert sentry_events == []
