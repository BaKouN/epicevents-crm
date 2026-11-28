"""Fabriques de données de test partagées entre les fichiers de tests."""

from decimal import Decimal

from sqlalchemy import select

from epicevents.models import Client, Collaborator, Contract, Role, RoleName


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
