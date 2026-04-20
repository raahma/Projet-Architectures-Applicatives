from __future__ import annotations
from datetime import datetime
from typing import List

from src.domain.entities.reservation import Reservation
from src.domain.entities.space import Space
from src.domain.entities.user import User
from src.domain.repositories.reservation_repository import ReservationRepository
from src.domain.repositories.space_repository import SpaceRepository
from src.domain.repositories.user_repository import UserRepository
from src.domain.services.reservation_domain_service import ReservationDomainService
from src.domain.value_objects.space_type import SpaceType
from src.domain.value_objects.time_slot import TimeSlot
from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.exceptions import (
    ReservationNotFoundException,
    SpaceNotFoundException,
    UserNotFoundException,
)
from src.application.factories.reservation_factory import ReservationFactory


class ReservationApplicationService:

    def __init__(
        self,
        user_repo: UserRepository,
        space_repo: SpaceRepository,
        reservation_repo: ReservationRepository,
        domain_service: ReservationDomainService,
        reservation_factory: ReservationFactory,
    ) -> None:
        self._users = user_repo
        self._spaces = space_repo
        self._reservations = reservation_repo
        self._domain_service = domain_service
        self._factory = reservation_factory

    def create_reservation(
        self,
        user_id: str,
        space_id: str,
        start: datetime,
        end: datetime,
    ) -> Reservation:
        user = self._get_user_or_raise(user_id)
        space = self._get_space_or_raise(space_id)
        time_slot = TimeSlot(start, end)

        cost = self._factory.calculate_cost(space, time_slot)

        conflicting = self._reservations.find_active_by_space_and_slot(space_id, time_slot)
        user_active = self._reservations.find_active_by_user_and_slot(user_id, time_slot)

        user_active_enriched = self._enrich_with_space_type(user_active)

        self._domain_service.validate_reservation(
            space=space,
            user=user,
            time_slot=time_slot,
            cost=cost,
            conflicting_space_reservations=conflicting,
            user_active_reservations=user_active_enriched,
        )

        reservation = self._factory.create(user_id, space, time_slot)
        user.deduct_credits(reservation.credits_paid)

        self._reservations.save(reservation)
        self._users.save(user)

        return reservation

    def cancel_reservation(
        self,
        reservation_id: str,
        now: datetime | None = None,
    ) -> CreditAmount:
        if now is None:
            now = datetime.now()

        reservation = self._get_reservation_or_raise(reservation_id)
        user = self._get_user_or_raise(reservation.user_id)

        refund = reservation.cancel(now)

        user.add_credits(refund)
        self._reservations.save(reservation)
        self._users.save(user)

        return refund

    def get_reservation(self, reservation_id: str) -> Reservation:
        return self._get_reservation_or_raise(reservation_id)

    def get_user_reservations(self, user_id: str) -> List[Reservation]:
        self._get_user_or_raise(user_id)
        return self._reservations.find_by_user_id(user_id)

    def list_all_reservations(self) -> List[Reservation]:
        return self._reservations.find_all()

    def estimate_cost(self, space_id: str, start: datetime, end: datetime) -> CreditAmount:
        space = self._get_space_or_raise(space_id)
        time_slot = TimeSlot(start, end)
        return self._factory.calculate_cost(space, time_slot)

    def _get_user_or_raise(self, user_id: str) -> User:
        user = self._users.find_by_id(user_id)
        if user is None:
            raise UserNotFoundException(f"Utilisateur introuvable : {user_id}")
        return user

    def _get_space_or_raise(self, space_id: str) -> Space:
        space = self._spaces.find_by_id(space_id)
        if space is None:
            raise SpaceNotFoundException(f"Espace introuvable : {space_id}")
        return space

    def _get_reservation_or_raise(self, reservation_id: str) -> Reservation:
        reservation = self._reservations.find_by_id(reservation_id)
        if reservation is None:
            raise ReservationNotFoundException(f"Réservation introuvable : {reservation_id}")
        return reservation

    def _enrich_with_space_type(self, reservations: List[Reservation]) -> List[Reservation]:
        enriched = []
        for r in reservations:
            space = self._spaces.find_by_id(r.space_id)
            if space is not None:
                object.__setattr__(r, "_space_type", space.space_type)
            enriched.append(r)
        return enriched
