import os
from typing import Any

import psycopg
from psycopg.rows import dict_row


def connect():
    return psycopg.connect(os.environ.get("DATABASE_URL", "postgresql://bubunnn@127.0.0.1:5433/kerjakita"), row_factory=dict_row)


def _conn():
    return connect()


def query(sql: str, params: tuple = ()) -> list[dict[str, Any]]:
    with _conn() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def one(sql: str, params: tuple = ()) -> dict[str, Any] | None:
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params: tuple = ()) -> None:
    with _conn() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        conn.commit()


def execute_returning(sql: str, params: tuple = ()) -> dict[str, Any] | None:
    with _conn() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        row = cur.fetchone()
        conn.commit()
        return row
