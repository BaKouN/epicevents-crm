"""Tests des permissions : chaque ligne du cahier des charges, et tout le reste refusé."""

import pytest

from epicevents.auth.permissions import ROLE_PERMISSIONS, Action, PermissionDenied, can, require
from epicevents.models import Role, RoleName
from tests.factories import make_client, make_collaborator, make_contract, make_event

GESTION, COMMERCIAL, SUPPORT = RoleName.GESTION, RoleName.COMMERCIAL, RoleName.SUPPORT


@pytest.fixture()
def team(session):
    return {
        GESTION: make_collaborator(session, GESTION, email="dawn@epicevents.io", number="EMP-001"),
        COMMERCIAL: make_collaborator(session, COMMERCIAL, email="bill@epicevents.io", number="EMP-002"),
        SUPPORT: make_collaborator(session, SUPPORT, email="kate@epicevents.io", number="EMP-003"),
    }


@pytest.mark.parametrize("role", [GESTION, COMMERCIAL, SUPPORT])
@pytest.mark.parametrize("action", [Action.CLIENT_READ, Action.CONTRACT_READ, Action.EVENT_READ])
def test_everyone_reads_clients_contracts_and_events(team, role, action):
    assert can(team[role], action)


@pytest.mark.parametrize("role, allowed", [
    (GESTION, True), (COMMERCIAL, False), (SUPPORT, False),
])
@pytest.mark.parametrize("action", [
    Action.COLLABORATOR_LIST, Action.COLLABORATOR_CREATE, Action.COLLABORATOR_UPDATE,
    Action.COLLABORATOR_DEACTIVATE, Action.COLLABORATOR_ANONYMIZE, Action.CLIENT_REASSIGN, Action.CONTRACT_CREATE,
    Action.EVENT_ASSIGN_SUPPORT,
])
def test_only_gestion_manages_collaborators_contracts_and_support(team, role, allowed, action):
    assert can(team[role], action) is allowed


def test_only_commercials_create_clients(team):
    assert [can(team[r], Action.CLIENT_CREATE) for r in (GESTION, COMMERCIAL, SUPPORT)] == [False, True, False]


def test_commercial_updates_only_their_own_clients(session, team):
    other = make_collaborator(session, COMMERCIAL, email="other@epicevents.io", number="EMP-004")
    mine = make_client(session, team[COMMERCIAL])
    theirs = make_client(session, other, email="lou@bouzin.grd")

    assert can(team[COMMERCIAL], Action.CLIENT_UPDATE, mine)
    assert not can(team[COMMERCIAL], Action.CLIENT_UPDATE, theirs)


def test_commercial_updates_contracts_and_creates_events_only_for_their_clients(session, team):
    other = make_collaborator(session, COMMERCIAL, email="other@epicevents.io", number="EMP-004")
    mine = make_contract(session, make_client(session, team[COMMERCIAL]))
    theirs = make_contract(session, make_client(session, other, email="lou@bouzin.grd"))

    for action in (Action.CONTRACT_UPDATE, Action.EVENT_CREATE):
        assert can(team[COMMERCIAL], action, mine)
        assert not can(team[COMMERCIAL], action, theirs)


def test_gestion_updates_every_contract(session, team):
    contract = make_contract(session, make_client(session, team[COMMERCIAL]))

    assert can(team[GESTION], Action.CONTRACT_UPDATE, contract)


def test_support_updates_only_events_assigned_to_them(session, team):
    client = make_client(session, team[COMMERCIAL])
    assigned = make_event(session, make_contract(session, client, remaining="0.00"), support=team[SUPPORT])
    unassigned = make_event(session, make_contract(session, client, remaining="0.00"))

    assert can(team[SUPPORT], Action.EVENT_UPDATE, assigned)
    assert not can(team[SUPPORT], Action.EVENT_UPDATE, unassigned)
    assert not can(team[GESTION], Action.EVENT_UPDATE, assigned)  # la gestion attribue, elle ne modifie pas


def test_ownership_rule_without_target_is_refused(team):
    assert not can(team[COMMERCIAL], Action.CLIENT_UPDATE)


def test_deactivated_collaborator_can_do_nothing(session, team):
    team[GESTION].is_active = False
    session.commit()

    assert not any(can(team[GESTION], action) for action in Action)


def test_unknown_department_has_no_rights(session):
    session.add(Role(name="stagiaire"))
    session.commit()
    intern = make_collaborator(session, "stagiaire")

    assert not any(can(intern, action) for action in Action)


def test_every_department_is_listed():
    assert set(ROLE_PERMISSIONS) == set(RoleName)


def test_require_raises_when_refused(team):
    require(team[GESTION], Action.COLLABORATOR_CREATE)
    with pytest.raises(PermissionDenied, match="votre département"):
        require(team[SUPPORT], Action.COLLABORATOR_CREATE)


def test_require_explains_when_the_target_is_not_yours(session, team):
    other = make_collaborator(session, COMMERCIAL, email="other@epicevents.io", number="EMP-004")
    theirs = make_client(session, other)

    with pytest.raises(PermissionDenied, match="pas responsable"):
        require(team[COMMERCIAL], Action.CLIENT_UPDATE, theirs)
