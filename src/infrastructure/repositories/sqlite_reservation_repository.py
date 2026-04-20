from __future__ import annotations
from decimal import Decimal
from datetime import datetime
from typing import Optional, List

from src.domain.entities.reservation import Reservation, ReservationStatus
from src.domain.repositories.reservation_repository import ReservationRepository
from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.value_objects.time_slot import TimeSlot
from src.infrastructure.database import db_session

_DT_FMT = "%Y-%m-%dT%H:%M:%S"


class SQLiteReservationRepository(ReservationRepository):

    def __init__(self, db_url: str) -> None:
        self._db_url = db_url

    def find_by_id(self, reservation_id: str) -> Optional[Reservation]:
        with db_session(self._db_url) as conn:
            row = conn.execute(
                "SELECT * FROM reservations WHERE id = ?", (reservation_id,)
            ).fetchone()
        return self._to_entity(row) if row else None

    def find_by_user_id(self, user_id: str) -> List[Reservation]:
        with db_session(self._db_url) as conn:
            rows = conn.execute(
                "SELECT * FROM reservations WHERE user_id = ?", (user_id,)
            ).fetchall()
        return [self._to_entity(r) for r in rows]

    def find_active_by_space_and_slot(
        self, space_id: str, time_slot: TimeSlot
    ) -> List[Reservation]:
        """
        Recherche les réservations actives dont le créneau chevauche time_slot.
        Deux créneaux [A, B] et [C, D] se chevauchent si A < D et C < B.
        """
        with db_session(self._db_url) as conn:
            rows = conn.execute(
                """
                SELECT * FROM reservations
                WHERE space_id = ?
                  AND status   = 'confirmed'
                  AND start_time < ?
                  AND end_time   > ?
                """,
                (
                    space_id,
                    time_slot.end.strftime(_DT_FMT),
                    time_slot.start.strftime(_DT_FMT),
                ),
            ).fetchall()
        return [self._to_entity(r) for r in rows]

    def find_active_by_user_and_slot(
        self, user_id: str, time_slot: TimeSlot
    ) -> List[Reservation]:
        with db_session(self._db_url) as conn:
            rows = conn.execute(
                """
                SELECT * FROM reservations
                WHERE user_id  = ?
                  AND status   = 'confirmed'
                  AND start_time < ?
                  AND end_time   > ?
                """,
                (
                    user_id,
                    time_slot.end.strftime(_DT_FMT),
                    time_slot.start.strftime(_DT_FMT),
                ),
            ).fetchall()
        return [self._to_entity(r) for r in rows]

    def find_all(self) -> List[Reservation]:
        with db_session(self._db_url) as conn:
            rows = conn.execute("SELECT * FROM reservations").fetchall()
        return [self._to_entity(r) for r in rows]

    def save(self, reservation: Reservation) -> None:
        with db_session(self._db_url) as conn:
            conn.execute(
                """
                INSERT INTO reservations (id, user_id, space_id, start_time, end_time, status, credits_paid)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    status       = excluded.status,
                    credits_paid = excluded.credits_paid
                """,
                (
                    reservation.id,
                    reservation.user_id,
                    reservation.space_id,
                    reservation.time_slot.start.strftime(_DT_FMT),
                    reservation.time_slot.end.strftime(_DT_FMT),
                    reservation.status.value,
                    float(reservation.credits_paid.value),
                ),
            )

    @staticmethod
    def _to_entity(row: object) -> Reservation:
        return Reservation(
            id=row["id"],
            user_id=row["user_id"],
            space_id=row["space_id"],
            time_slot=TimeSlot(
                start=datetime.strptime(row["start_time"], _DT_FMT),
                end=datetime.strptime(row["end_time"], _DT_FMT),
            ),
            credits_paid=CreditAmount(Decimal(str(row["credits_paid"]))),
            status=ReservationStatus(row["status"]),
        )
