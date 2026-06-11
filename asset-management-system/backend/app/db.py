from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

import pymysql
from pymysql.cursors import DictCursor

from .config import settings


def get_connection(*, dict_cursor: bool = True) -> pymysql.connections.Connection:
    cursor_class = DictCursor if dict_cursor else pymysql.cursors.Cursor
    return pymysql.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
        charset="utf8mb4",
        cursorclass=cursor_class,
        autocommit=False,
    )


@contextmanager
def transaction(*, dict_cursor: bool = True) -> Iterator[tuple[pymysql.connections.Connection, Any]]:
    connection = get_connection(dict_cursor=dict_cursor)
    try:
        with connection.cursor() as cursor:
            yield connection, cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def fetch_all(query: str, params: tuple[Any, ...] | list[Any] | None = None) -> list[dict[str, Any]]:
    with transaction() as (_, cursor):
        cursor.execute(query, params or ())
        return list(cursor.fetchall())


def fetch_one(query: str, params: tuple[Any, ...] | list[Any] | None = None) -> dict[str, Any] | None:
    with transaction() as (_, cursor):
        cursor.execute(query, params or ())
        return cursor.fetchone()


def execute(query: str, params: tuple[Any, ...] | list[Any] | None = None) -> int:
    with transaction() as (_, cursor):
        cursor.execute(query, params or ())
        return cursor.rowcount
