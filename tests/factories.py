"""Fabriques de données de test partagées entre les fichiers de tests."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select

from epicevents.models import Client, Collaborator, Contract, Event, Role, RoleName


def make_collaborator(session, role_name=RoleName.COMMERCIAL, email="bill@epicevents.io", number="EMP-001"):
    role = session.scalar(select(Role).where(Role.name == role_name))
    collaborator = Collaborator(
        employee_number=number,
        full_name="Bill Boquet",
        email=email,
        password_hash="pas-encore-de-hachage",
        role=role,
    )
    session.add(collaborator)
    session.commit()
    return collaborator


def make_client(session, commercial, email="kevin@startup.io"):
    client = Client(
        full_name="Kevin Casey",
        email=email,
        phone="+678 123 456 78",
        company_name="Cool Startup LLC",
        commercial_contact=commercial,
    )
    session.add(client)
    session.commit()
    return client


def make_contract(session, client, total="1000.00", remaining="1000.00"):
    contract = Contract(client=client, total_amount=Decimal(total), remaining_amount=Decimal(remaining))
    session.add(contract)
    session.commit()
    return contract


def make_event(session, contract, support=None, start=None, end=None, attendees=75):
    event = Event(
        name="John Ouick Wedding",
        contract=contract,
        support_contact=support,
        start_date=start or datetime(2023, 6, 4, 13, 0, tzinfo=timezone.utc),
        end_date=end or datetime(2023, 6, 5, 2, 0, tzinfo=timezone.utc),
        location="53 Rue du Château, 41120 Candé-sur-Beuvron, France",
        attendees=attendees,
    )
    session.add(event)
    session.commit()
    return event
