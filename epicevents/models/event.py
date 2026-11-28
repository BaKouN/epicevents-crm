"""Événement : organisé pour un contrat signé, suivi par un membre du support."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from epicevents.database import Base


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("end_date > start_date", name="ck_event_end_after_start"),
        CheckConstraint("attendees >= 0", name="ck_event_attendees_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    # unique : un contrat donne un seul événement, la base bloque les doublons.
    contract_id: Mapped[int] = mapped_column(
        ForeignKey("contracts.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    # Facultatif : le commercial crée l'événement avant que la gestion désigne un support.
    # SET NULL : si le support disparaît, l'événement redevient « à attribuer ».
    support_contact_id: Mapped[int | None] = mapped_column(
        ForeignKey("collaborators.id", ondelete="SET NULL"), nullable=True, index=True
    )
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    attendees: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")

    contract = relationship("Contract", back_populates="event")
    support_contact = relationship("Collaborator", back_populates="supported_events")

    @property
    def client(self):
        """Pas de colonne : le client de l'événement est celui du contrat."""
        return self.contract.client

    def __repr__(self) -> str:
        return f"<Event {self.id} {self.name}>"
