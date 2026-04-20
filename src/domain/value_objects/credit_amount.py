from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


@dataclass(frozen=True)
class CreditAmount:
    value: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.value, Decimal):
            object.__setattr__(self, "value", Decimal(str(self.value)))
        if self.value < Decimal("0"):
            raise ValueError(f"Le montant de crédits ne peut pas être négatif : {self.value}")

    def __add__(self, other: CreditAmount) -> CreditAmount:
        return CreditAmount(self.value + other.value)

    def __sub__(self, other: CreditAmount) -> CreditAmount:
        result = self.value - other.value
        return CreditAmount(result)

    def __mul__(self, factor: Decimal) -> CreditAmount:
        result = (self.value * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return CreditAmount(result)

    def __ge__(self, other: CreditAmount) -> bool:
        return self.value >= other.value

    def __gt__(self, other: CreditAmount) -> bool:
        return self.value > other.value

    def __le__(self, other: CreditAmount) -> bool:
        return self.value <= other.value

    def __lt__(self, other: CreditAmount) -> bool:
        return self.value < other.value

    def __repr__(self) -> str:
        return f"CreditAmount({self.value})"

    @classmethod
    def zero(cls) -> CreditAmount:
        return cls(Decimal("0"))

    @classmethod
    def of(cls, value: float | int | str) -> CreditAmount:
        return cls(Decimal(str(value)))
