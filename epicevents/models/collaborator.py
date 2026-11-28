"""Collaborateur : employé d'Epic Events qui se connecte au CRM."""

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from epicevents.database import Base


class Collaborator(Base):
    __tablename__ = "collaborators"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    # On désactive au lieu de supprimer : les clients, contrats et événements gardent leur collaborateur.
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    role = relationship("Role", back_populates="collaborators")
    clients = relationship("Client", back_populates="commercial_contact", passive_deletes="all")
    # passive_deletes=True : la base applique elle-même le SET NULL sur events.support_contact_id.
    supported_events = relationship("Event", back_populates="support_contact", passive_deletes=True)

    def __repr__(self) -> str:
        return f"<Collaborator {self.employee_number} {self.email}>"
