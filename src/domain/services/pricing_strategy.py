from __future__ import annotations
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from decimal import Decimal

from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.value_objects.time_slot import TimeSlot


class PricingStrategy(ABC):

    @abstractmethod
    def calculate(
        self,
        base_cost_per_hour: CreditAmount,
        time_slot: TimeSlot,
    ) -> CreditAmount: ...

    @property
    @abstractmethod
    def name(self) -> str:
        ...


class StandardPricingStrategy(PricingStrategy):

    @property
    def name(self) -> str:
        return "standard"

    def calculate(self, base_cost_per_hour: CreditAmount, time_slot: TimeSlot) -> CreditAmount:
        hours = Decimal(str(time_slot.duration_hours()))
        return base_cost_per_hour * hours


class DynamicPricingStrategy(PricingStrategy):
    """Heures de pointe (lun–ven 9h–12h et 14h–18h) : ×1,5 ; hors pointe : ×1,0."""

    PEAK_MULTIPLIER = Decimal("1.5")
    PEAK_RANGES = [(9, 12), (14, 18)]

    @property
    def name(self) -> str:
        return "dynamic"

    def calculate(self, base_cost_per_hour: CreditAmount, time_slot: TimeSlot) -> CreditAmount:
        peak_minutes, off_peak_minutes = self._split_minutes(time_slot)

        peak_hours = Decimal(str(peak_minutes)) / Decimal("60")
        off_peak_hours = Decimal(str(off_peak_minutes)) / Decimal("60")

        peak_cost = base_cost_per_hour * (peak_hours * self.PEAK_MULTIPLIER)
        off_peak_cost = base_cost_per_hour * off_peak_hours

        return peak_cost + off_peak_cost

    def _split_minutes(self, time_slot: TimeSlot) -> tuple[int, int]:
        peak = 0
        off_peak = 0
        current = time_slot.start
        while current < time_slot.end:
            if self._is_peak(current):
                peak += 1
            else:
                off_peak += 1
            current += timedelta(minutes=1)
        return peak, off_peak

    @staticmethod
    def _is_peak(dt: datetime) -> bool:
        if dt.weekday() >= 5:
            return False
        for start_h, end_h in DynamicPricingStrategy.PEAK_RANGES:
            if start_h <= dt.hour < end_h:
                return True
        return False
