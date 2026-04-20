from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.exceptions import InsufficientCreditsException


@dataclass
class User:
    id: str
    name: str
    email: str
    _credits_balance: CreditAmount = field(default_factory=CreditAmount.zero)

    def __init__(self, id: str, name: str, email: str, credits_balance: CreditAmount | None = None) -> None:
        self.id = id
        self.name = name
        self.email = email
        self._credits_balance = credits_balance if credits_balance is not None else CreditAmount.zero()

    @property
    def credits_balance(self) -> CreditAmount:
        return self._credits_balance

    def add_credits(self, amount: CreditAmount) -> None:
        self._credits_balance = self._credits_balance + amount

    def deduct_credits(self, amount: CreditAmount) -> None:
        if self._credits_balance < amount:
            raise InsufficientCreditsException(
                f"Crédits insuffisants : solde={self._credits_balance.value}, "
                f"requis={amount.value}"
            )
        self._credits_balance = self._credits_balance - amount

    def has_enough_credits(self, amount: CreditAmount) -> bool:
        return self._credits_balance >= amount

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, name={self.name!r}, credits={self._credits_balance.value})"
