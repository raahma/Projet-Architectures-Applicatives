from __future__ import annotations
from dataclasses import dataclass

from src.domain.value_objects.space_type import SpaceType
from src.domain.value_objects.credit_amount import CreditAmount


@dataclass
class Space:
    id: str
    name: str
    space_type: SpaceType
    base_credit_cost_per_hour: CreditAmount
    description: str = ""

    def __repr__(self) -> str:
        return (
            f"Space(id={self.id!r}, name={self.name!r}, "
            f"type={self.space_type.value!r}, "
            f"cost/h={self.base_credit_cost_per_hour.value})"
        )
