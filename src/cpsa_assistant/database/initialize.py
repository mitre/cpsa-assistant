# © 2026 The MITRE Corporation. All Rights Reserved.

"""Create protocol databases using the shared SQL schema."""

from contextlib import closing
from pathlib import Path
import sqlite3


def initialize_database(db_path: str | Path) -> None:
    """Create parent directories and missing tables, preserving existing data.

    This initializes the current schema; it does not migrate older schemas.
    """
    path = Path(db_path).expanduser()
    schema = Path(__file__).with_name("schema.sql").read_text()
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("PRAGMA foreign_keys = ON;")
        connection.executescript(schema)
