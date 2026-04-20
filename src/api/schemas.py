from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator, model_validator


# ── Users ─────────────────────────────────────────────────────────────────────

class UserCreateRequest(BaseModel):
    name: str
    email: str
    initial_credits: float = 0.0

    @field_validator("initial_credits")
    @classmethod
    def credits_non_negative(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Les crédits initiaux ne peuvent pas être négatifs.")
        return v


class AddCreditsRequest(BaseModel):
    amount: float

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Le montant à ajouter doit être positif.")
        return v


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    credits_balance: float


# ── Spaces ────────────────────────────────────────────────────────────────────

class SpaceCreateRequest(BaseModel):
    name: str
    space_type: str
    base_credit_cost_per_hour: float
    description: str = ""

    @field_validator("base_credit_cost_per_hour")
    @classmethod
    def cost_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Le coût par heure doit être positif.")
        return v


class SpaceResponse(BaseModel):
    id: str
    name: str
    space_type: str
    base_credit_cost_per_hour: float
    description: str


# ── Reservations ──────────────────────────────────────────────────────────────

class ReservationCreateRequest(BaseModel):
    user_id: str
    space_id: str
    start: datetime
    end: datetime

    @model_validator(mode="after")
    def end_after_start(self) -> ReservationCreateRequest:
        if self.end <= self.start:
            raise ValueError("La fin doit être postérieure au début.")
        return self


class CostEstimateRequest(BaseModel):
    space_id: str
    start: datetime
    end: datetime


class ReservationResponse(BaseModel):
    id: str
    user_id: str
    space_id: str
    start: datetime
    end: datetime
    status: str
    credits_paid: float


class CancellationResponse(BaseModel):
    reservation_id: str
    status: str
    refund_credits: float
    message: str


class CostEstimateResponse(BaseModel):
    space_id: str
    start: datetime
    end: datetime
    estimated_credits: float
    pricing_strategy: str
