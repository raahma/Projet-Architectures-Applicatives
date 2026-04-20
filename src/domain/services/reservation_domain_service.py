from __future__ import annotations
from typing import List

from src.domain.entities.reservation import Reservation
from src.domain.entities.space import Space
from src.domain.entities.user import User
from src.domain.value_objects.time_slot import TimeSlot
from src.domain.value_objects.space_type import SpaceType
from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.exceptions import (
    SpaceNotAvailableException,
    MeetingRoomRequiredException,
    InsufficientCreditsException,
)


class ReservationDomainService:

    def validate_reservation(
        self,
        space: Space,
        user: User,
        time_slot: TimeSlot,
        cost: CreditAmount,
        conflicting_space_reservations: List[Reservation],
        user_active_reservations: List[Reservation],
    ) -> None:
        self._check_space_availability(space, time_slot, conflicting_space_reservations)
        self._check_av_equipment_dependency(space, time_slot, user_active_reservations)
        self._check_sufficient_credits(user, cost)

    def _check_space_availability(
        self,
        space: Space,
        time_slot: TimeSlot,
        existing: List[Reservation],
    ) -> None:
        if existing:
            raise SpaceNotAvailableException(
                f"L'espace « {space.name} » n'est pas disponible sur le créneau {time_slot}."
            )

    def _check_av_equipment_dependency(
        self,
        space: Space,
        time_slot: TimeSlot,
        user_reservations: List[Reservation],
    ) -> None:
        if not space.space_type.requires_meeting_room():
            return

        has_meeting_room = any(
            r.space_id != space.id
            and self._is_meeting_room_reservation(r)
            and r.time_slot.overlaps(time_slot)
            for r in user_reservations
        )
        if not has_meeting_room:
            raise MeetingRoomRequiredException(
                "Vous devez réserver une salle de réunion sur le même créneau "
                "avant de réserver du matériel audiovisuel."
            )

    @staticmethod
    def _is_meeting_room_reservation(reservation: Reservation) -> bool:
        return getattr(reservation, "_space_type", None) == SpaceType.MEETING_ROOM

    def _check_sufficient_credits(self, user: User, cost: CreditAmount) -> None:
        if not user.has_enough_credits(cost):
            raise InsufficientCreditsException(
                f"Crédits insuffisants. Solde : {user.credits_balance.value}, "
                f"coût : {cost.value}."
            )
