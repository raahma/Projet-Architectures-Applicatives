from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum

from src.domain.value_objects.time_slot import TimeSlot
from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.exceptions import CancellationNotAllowedException


class ReservationStatus(str, Enum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


@dataclass
class Reservation:
    id: str
    user_id: str
    space_id: str
    time_slot: TimeSlot
    credits_paid: CreditAmount
    status: ReservationStatus = ReservationStatus.CONFIRMED

    def is_active(self) -> bool:
        return self.status == ReservationStatus.CONFIRMED

    def calculate_refund(self, now: datetime) -> CreditAmount:
        """
        Règles d'annulation :
          - > 48h avant le début  → remboursement 100 %
          - Entre 24h et 48h      → remboursement 50 %
          - < 24h avant le début  → aucun remboursement
        """
        if not self.is_active():
            raise CancellationNotAllowedException(
                "Impossible d'annuler une réservation déjà annulée."
            )

        hours_until = self.time_slot.hours_until_start(now)

        if hours_until > 48:
            return self.credits_paid
        elif hours_until > 24:
            return self.credits_paid * Decimal("0.5")
        else:
            return CreditAmount.zero()

    def cancel(self, now: datetime) -> CreditAmount:
        refund = self.calculate_refund(now)
        self.status = ReservationStatus.CANCELLED
        return refund

    def __repr__(self) -> str:
        return (
            f"Reservation(id={self.id!r}, user={self.user_id!r}, "
            f"space={self.space_id!r}, slot={self.time_slot!r}, "
            f"status={self.status.value!r})"
        )
