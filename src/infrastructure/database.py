import sqlite3
import os
from contextlib import contextmanager
from typing import Generator

DATABASE_URL: str = os.getenv("DATABASE_URL", "coworking.db")


def get_connection(db_url: str = DATABASE_URL) -> sqlite3.Connection:
    conn = sqlite3.connect(db_url, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def db_session(db_url: str = DATABASE_URL) -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection(db_url)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_url: str = DATABASE_URL) -> None:
    with db_session(db_url) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id                TEXT PRIMARY KEY,
                name              TEXT NOT NULL,
                email             TEXT NOT NULL UNIQUE,
                credits_balance   REAL NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS spaces (
                id                         TEXT PRIMARY KEY,
                name                       TEXT NOT NULL,
                space_type                 TEXT NOT NULL,
                base_credit_cost_per_hour  REAL NOT NULL,
                description                TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS reservations (
                id            TEXT PRIMARY KEY,
                user_id       TEXT NOT NULL,
                space_id      TEXT NOT NULL,
                start_time    TEXT NOT NULL,
                end_time      TEXT NOT NULL,
                status        TEXT NOT NULL DEFAULT 'confirmed',
                credits_paid  REAL NOT NULL,
                FOREIGN KEY (user_id)  REFERENCES users(id),
                FOREIGN KEY (space_id) REFERENCES spaces(id)
            );
            """
        )
