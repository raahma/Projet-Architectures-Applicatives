from __future__ import annotations
from decimal import Decimal
from typing import Optional, List

from src.domain.entities.space import Space
from src.domain.repositories.space_repository import SpaceRepository
from src.domain.value_objects.credit_amount import CreditAmount
from src.domain.value_objects.space_type import SpaceType
from src.infrastructure.database import db_session


class SQLiteSpaceRepository(SpaceRepository):

    def __init__(self, db_url: str) -> None:
        self._db_url = db_url

    def find_by_id(self, space_id: str) -> Optional[Space]:
        with db_session(self._db_url) as conn:
            row = conn.execute(
                "SELECT * FROM spaces WHERE id = ?", (space_id,)
            ).fetchone()
        return self._to_entity(row) if row else None

    def find_all(self) -> List[Space]:
        with db_session(self._db_url) as conn:
            rows = conn.execute("SELECT * FROM spaces").fetchall()
        return [self._to_entity(r) for r in rows]

    def find_by_type(self, space_type: SpaceType) -> List[Space]:
        with db_session(self._db_url) as conn:
            rows = conn.execute(
                "SELECT * FROM spaces WHERE space_type = ?", (space_type.value,)
            ).fetchall()
        return [self._to_entity(r) for r in rows]

    def save(self, space: Space) -> None:
        with db_session(self._db_url) as conn:
            conn.execute(
                """
                INSERT INTO spaces (id, name, space_type, base_credit_cost_per_hour, description)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name                       = excluded.name,
                    space_type                 = excluded.space_type,
                    base_credit_cost_per_hour  = excluded.base_credit_cost_per_hour,
                    description                = excluded.description
                """,
                (
                    space.id,
                    space.name,
                    space.space_type.value,
                    float(space.base_credit_cost_per_hour.value),
                    space.description,
                ),
            )

    def delete(self, space_id: str) -> None:
        with db_session(self._db_url) as conn:
            conn.execute("DELETE FROM spaces WHERE id = ?", (space_id,))

    @staticmethod
    def _to_entity(row: object) -> Space:
        return Space(
            id=row["id"],
            name=row["name"],
            space_type=SpaceType(row["space_type"]),
            base_credit_cost_per_hour=CreditAmount(Decimal(str(row["base_credit_cost_per_hour"]))),
            description=row["description"],
        )
