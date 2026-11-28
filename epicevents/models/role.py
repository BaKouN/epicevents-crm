"""Rôle = département d'un collaborateur, stocké dans sa propre table."""

from enum import StrEnum

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from epicevents.database import Base


class RoleName(StrEnum):
    """Les trois départements d'Epic Events, utilisables dans le code sans faute de frappe."""

    GESTION = "gestion"
    COMMERCIAL = "commercial"
    SUPPORT = "support"


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False, default="")

    # passive_deletes="all" : l'ORM laisse la base appliquer le RESTRICT au lieu de vider role_id.
    collaborators = relationship("Collaborator", back_populates="role", passive_deletes="all")

    def __repr__(self) -> str:
        return f"<Role {self.name}>"
