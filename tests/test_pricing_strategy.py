import pytest
from datetime import datetime
from decimal import Decimal
from typing import Optional, List

from src.domain.entities.space import Space
from src.domain.repositories.space_repository import SpaceRepository
from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.value_objects.space_type import SpaceType
from src.domain.value_objects.time_slot import TimeSlot
from src.domain.services.pricing_strategy import StandardPricingStrategy, DynamicPricingStrategy


class StubSpaceRepository(SpaceRepository):

    _SPACES = {
        "room-a": Space(
            id="room-a",
            name="Salle Réunion A",
            space_type=SpaceType.MEETING_ROOM,
            base_credit_cost_per_hour=CreditAmount(Decimal("10")),
        ),
        "desk-1": Space(
            id="desk-1",
            name="Bureau Nomade 1",
            space_type=SpaceType.NOMADIC_DESK,
            base_credit_cost_per_hour=CreditAmount(Decimal("5")),
        ),
    }

    def find_by_id(self, space_id: str) -> Optional[Space]:
        return self._SPACES.get(space_id)

    def find_all(self) -> List[Space]:
        return list(self._SPACES.values())

    def find_by_type(self, space_type: SpaceType) -> List[Space]:
        return [s for s in self._SPACES.values() if s.space_type == space_type]

    def save(self, space: Space) -> None:
        self._SPACES[space.id] = space

    def delete(self, space_id: str) -> None:
        self._SPACES.pop(space_id, None)


class TestStandardPricingStrategy:

    def setup_method(self):
        self.strategy = StandardPricingStrategy()
        self.repo = StubSpaceRepository()

    def test_cost_for_one_hour(self):
        space = self.repo.find_by_id("room-a")
        slot = TimeSlot(
            start=datetime(2025, 6, 10, 9, 0),
            end=datetime(2025, 6, 10, 10, 0),
        )
        cost = self.strategy.calculate(space.base_credit_cost_per_hour, slot)
        assert cost.value == Decimal("10.00")

    def test_cost_for_two_hours(self):
        space = self.repo.find_by_id("room-a")
        slot = TimeSlot(
            start=datetime(2025, 6, 10, 9, 0),
            end=datetime(2025, 6, 10, 11, 0),
        )
        cost = self.strategy.calculate(space.base_credit_cost_per_hour, slot)
        assert cost.value == Decimal("20.00")

    def test_cost_for_half_hour(self):
        space = self.repo.find_by_id("desk-1")
        slot = TimeSlot(
            start=datetime(2025, 6, 10, 14, 0),
            end=datetime(2025, 6, 10, 14, 30),
        )
        cost = self.strategy.calculate(space.base_credit_cost_per_hour, slot)
        assert cost.value == Decimal("2.50")

    def test_strategy_name(self):
        assert self.strategy.name == "standard"


class TestDynamicPricingStrategy:

    def setup_method(self):
        self.strategy = DynamicPricingStrategy()
        self.repo = StubSpaceRepository()

    def test_peak_hour_slot_costs_more(self):
        space = self.repo.find_by_id("room-a")
        slot = TimeSlot(
            start=datetime(2025, 6, 9, 10, 0),
            end=datetime(2025, 6, 9, 11, 0),
        )
        cost = self.strategy.calculate(space.base_credit_cost_per_hour, slot)
        assert cost.value == Decimal("15.00")

    def test_off_peak_slot_uses_base_rate(self):
        space = self.repo.find_by_id("room-a")
        slot = TimeSlot(
            start=datetime(2025, 6, 9, 19, 0),
            end=datetime(2025, 6, 9, 20, 0),
        )
        cost = self.strategy.calculate(space.base_credit_cost_per_hour, slot)
        assert cost.value == Decimal("10.00")

    def test_weekend_uses_base_rate(self):
        space = self.repo.find_by_id("room-a")
        slot = TimeSlot(
            start=datetime(2025, 6, 7, 10, 0),
            end=datetime(2025, 6, 7, 11, 0),
        )
        cost = self.strategy.calculate(space.base_credit_cost_per_hour, slot)
        assert cost.value == Decimal("10.00")

    def test_mixed_slot_partial_peak(self):
        """Lundi 11h30–13h30 : 30 min en pointe, 90 min hors pointe."""
        space = self.repo.find_by_id("room-a")
        slot = TimeSlot(
            start=datetime(2025, 6, 9, 11, 30),
            end=datetime(2025, 6, 9, 13, 30),
        )
        cost = self.strategy.calculate(space.base_credit_cost_per_hour, slot)
        assert cost.value == Decimal("22.50")

    def test_peak_more_expensive_than_standard(self):
        space = self.repo.find_by_id("room-a")
        standard = StandardPricingStrategy()
        slot = TimeSlot(
            start=datetime(2025, 6, 9, 9, 0),
            end=datetime(2025, 6, 9, 12, 0),
        )
        dynamic_cost = self.strategy.calculate(space.base_credit_cost_per_hour, slot)
        standard_cost = standard.calculate(space.base_credit_cost_per_hour, slot)
        assert dynamic_cost >= standard_cost

    def test_strategy_name(self):
        assert self.strategy.name == "dynamic"


class TestTimeSlot:

    def test_invalid_slot_raises(self):
        with pytest.raises(ValueError):
            TimeSlot(
                start=datetime(2025, 6, 10, 12, 0),
                end=datetime(2025, 6, 10, 10, 0),
            )

    def test_overlap_detection(self):
        slot_a = TimeSlot(datetime(2025, 6, 10, 9, 0), datetime(2025, 6, 10, 11, 0))
        slot_b = TimeSlot(datetime(2025, 6, 10, 10, 0), datetime(2025, 6, 10, 12, 0))
        assert slot_a.overlaps(slot_b)
        assert slot_b.overlaps(slot_a)

    def test_no_overlap_adjacent(self):
        slot_a = TimeSlot(datetime(2025, 6, 10, 9, 0), datetime(2025, 6, 10, 10, 0))
        slot_b = TimeSlot(datetime(2025, 6, 10, 10, 0), datetime(2025, 6, 10, 11, 0))
        assert not slot_a.overlaps(slot_b)

    def test_duration_hours(self):
        slot = TimeSlot(datetime(2025, 6, 10, 9, 0), datetime(2025, 6, 10, 11, 30))
        assert slot.duration_hours() == 2.5


class TestCreditAmount:

    def test_negative_value_raises(self):
        with pytest.raises(ValueError):
            CreditAmount(Decimal("-1"))

    def test_addition(self):
        a = CreditAmount(Decimal("10"))
        b = CreditAmount(Decimal("5"))
        assert (a + b).value == Decimal("15")

    def test_subtraction_insufficient_raises(self):
        a = CreditAmount(Decimal("5"))
        b = CreditAmount(Decimal("10"))
        with pytest.raises(ValueError):
            a - b
