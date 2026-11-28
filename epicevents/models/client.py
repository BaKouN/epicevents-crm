"""Client : contact d'une entreprise, suivi par un commercial."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from epicevents.database import Base, utcnow


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    company_name: Mapped[str] = mapped_column(String(150), nullable=False)
    # created_at = date du premier contact ; updated_at = dernière mise à jour / dernier contact.
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
    # RESTRICT : la base refuse de supprimer un commercial qui suit encore des clients.
    commercial_contact_id: Mapped[int] = mapped_column(
        ForeignKey("collaborators.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    commercial_contact = relationship("Collaborator", back_populates="clients")
    contracts = relationship("Contract", back_populates="client", passive_deletes="all")

    def __repr__(self) -> str:
        return f"<Client {self.id} {self.company_name}>"
