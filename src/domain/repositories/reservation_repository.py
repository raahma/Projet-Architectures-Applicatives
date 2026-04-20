from abc import ABC, abstractmethod
from typing import Optional, List

from src.domain.entities.reservation import Reservation
from src.domain.value_objects.time_slot import TimeSlot


class ReservationRepository(ABC):

    @abstractmethod
    def find_by_id(self, reservation_id: str) -> Optional[Reservation]:
        ...

    @abstractmethod
    def find_by_user_id(self, user_id: str) -> List[Reservation]:
        ...

    @abstractmethod
    def find_active_by_space_and_slot(
        self, space_id: str, time_slot: TimeSlot
    ) -> List[Reservation]:
        """Retourne les réservations actives qui chevauchent le créneau donné pour un espace."""
        ...

    @abstractmethod
    def find_active_by_user_and_slot(
        self, user_id: str, time_slot: TimeSlot
    ) -> List[Reservation]:
        """Retourne les réservations actives de l'utilisateur qui chevauchent le créneau donné."""
        ...

    @abstractmethod
    def find_all(self) -> List[Reservation]:
        ...

    @abstractmethod
    def save(self, reservation: Reservation) -> None:
        ...
