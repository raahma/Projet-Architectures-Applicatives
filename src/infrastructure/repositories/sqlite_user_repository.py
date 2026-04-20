from __future__ import annotations
from decimal import Decimal
from typing import Optional, List

from src.domain.entities.user import User
from src.domain.repositories.user_repository import UserRepository
from src.domain.value_objects.credit_amount import CreditAmount
from src.infrastructure.database import db_session


class SQLiteUserRepository(UserRepository):

    def __init__(self, db_url: str) -> None:
        self._db_url = db_url

    def find_by_id(self, user_id: str) -> Optional[User]:
        with db_session(self._db_url) as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        return self._to_entity(row) if row else None

    def find_by_email(self, email: str) -> Optional[User]:
        with db_session(self._db_url) as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()
        return self._to_entity(row) if row else None

    def find_all(self) -> List[User]:
        with db_session(self._db_url) as conn:
            rows = conn.execute("SELECT * FROM users").fetchall()
        return [self._to_entity(r) for r in rows]

    def save(self, user: User) -> None:
        with db_session(self._db_url) as conn:
            conn.execute(
                """
                INSERT INTO users (id, name, email, credits_balance)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name             = excluded.name,
                    email            = excluded.email,
                    credits_balance  = excluded.credits_balance
                """,
                (user.id, user.name, user.email, float(user.credits_balance.value)),
            )

    def delete(self, user_id: str) -> None:
        with db_session(self._db_url) as conn:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))

    @staticmethod
    def _to_entity(row: object) -> User:
        return User(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            credits_balance=CreditAmount(Decimal(str(row["credits_balance"]))),
        )
