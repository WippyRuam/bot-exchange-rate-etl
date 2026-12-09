"""Reusable SQLite transaction and batch execution."""
import sqlite3
from contextlib import closing, contextmanager


@contextmanager
def transaction(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=30)) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            yield connection


def execute_batch(path, *, create_sql, write_sql, rows):
    with transaction(path) as connection:
        connection.execute(create_sql)
        before = connection.total_changes
        connection.executemany(write_sql, rows)
        return connection.total_changes - before
