"""Explicitly owned SQLite connections for Windows-safe lifecycle handling."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def managed_connection(
    database_path: str | Path, *, row_factory: bool = False
) -> Iterator[sqlite3.Connection]:
    """Commit or roll back a transaction and always close the file handle."""

    connection = sqlite3.connect(database_path, timeout=5.0)
    if row_factory:
        connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=5000")
    try:
        with connection:
            yield connection
    finally:
        connection.close()
