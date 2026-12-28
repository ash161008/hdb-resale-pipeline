"""Database connection. Every setting comes from the environment."""
import os
from contextlib import contextmanager

import psycopg2

REQUIRED_SETTINGS = ("PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD")


class SettingsError(Exception):
    """A database setting is missing."""


def connect():
    # No fallback values: a silent default could point at the wrong database.
    missing = [name for name in REQUIRED_SETTINGS if not os.environ.get(name)]
    if missing:
        raise SettingsError(
            f"Missing settings: {', '.join(missing)}. "
            "Copy .env.example to .env, set a password, and run through make."
        )
    return psycopg2.connect(
        host=os.environ["PGHOST"],
        port=os.environ["PGPORT"],
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=os.environ["PGPASSWORD"],
    )


@contextmanager
def transaction():
    """Give a cursor. Commit if the block succeeds, roll back if it fails."""
    connection = connect()
    try:
        # psycopg2's "with connection" ends the transaction but does not close.
        with connection, connection.cursor() as cur:
            yield cur
    finally:
        connection.close()
