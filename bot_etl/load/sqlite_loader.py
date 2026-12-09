"""Reusable atomic SQLite batch execution."""
import sqlite3
from contextlib import closing


def execute_batch(path, *, create_sql, write_sql, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=30)) as connection, connection:
        connection.execute(create_sql)
        before = connection.total_changes
        connection.executemany(write_sql, rows)
        return connection.total_changes - before
