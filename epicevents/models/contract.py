"""Contrat : engagement financier d'un client."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from epicevents.database import Base, utcnow


class Contract(Base):
    __tablename__ = "contracts"
    __table_args__ = (
        CheckConstraint("total_amount >= 0", name="ck_contract_total_positive"),
        CheckConstraint("remaining_amount >= 0", name="ck_contract_remaining_positive"),
        CheckConstraint("remaining_amount <= total_amount", name="ck_contract_remaining_lte_total"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[int] = mapped_column(
        ForeignKey("clients.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # Numeric -> Decimal : calcul exact au centime, contrairement à Float.
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    remaining_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    is_signed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    client = relationship("Client", back_populates="contracts")
    event = relationship("Event", back_populates="contract", uselist=False, passive_deletes="all")

    @property
    def commercial_contact(self):
        """Pas de colonne : le commercial du contrat est celui du client (cahier des charges)."""
        return self.client.commercial_contact

    def __repr__(self) -> str:
        return f"<Contract {self.id} client={self.client_id} signed={self.is_signed}>"
