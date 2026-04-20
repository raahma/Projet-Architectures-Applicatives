from __future__ import annotations
import uuid

from src.domain.entities.reservation import Reservation, ReservationStatus
from src.domain.entities.space import Space
from src.domain.value_objects.time_slot import TimeSlot
from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.services.pricing_strategy import PricingStrategy


class ReservationFactory:

    def __init__(self, pricing_strategy: PricingStrategy) -> None:
        self._pricing = pricing_strategy

    def create(
        self,
        user_id: str,
        space: Space,
        time_slot: TimeSlot,
    ) -> Reservation:
        cost = self._pricing.calculate(space.base_credit_cost_per_hour, time_slot)
        reservation = Reservation(
            id=str(uuid.uuid4()),
            user_id=user_id,
            space_id=space.id,
            time_slot=time_slot,
            credits_paid=cost,
            status=ReservationStatus.CONFIRMED,
        )
        object.__setattr__(reservation, "_space_type", space.space_type)
        return reservation

    def calculate_cost(self, space: Space, time_slot: TimeSlot) -> CreditAmount:
        return self._pricing.calculate(space.base_credit_cost_per_hour, time_slot)
