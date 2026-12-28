import pytest
from fake_data import fake_rows, write_release

from hdb.db import connect
from hdb.publish import build

TEST_DATABASE = "hdb_test"


def run_outside_transaction(statement):
    # CREATE and DROP DATABASE are not allowed inside a transaction.
    connection = connect()
    connection.autocommit = True
    with connection.cursor() as cur:
        cur.execute(statement)
    connection.close()


@pytest.fixture
def database(monkeypatch):
    """An empty database for one test. The real one is never opened."""
    run_outside_transaction(f"DROP DATABASE IF EXISTS {TEST_DATABASE}")
    run_outside_transaction(f"CREATE DATABASE {TEST_DATABASE}")
    with monkeypatch.context() as patch:
        patch.setenv("PGDATABASE", TEST_DATABASE)
        yield
    run_outside_transaction(f"DROP DATABASE {TEST_DATABASE}")


@pytest.fixture
def files():
    """The rows of the five fake files, free for a test to change."""
    return fake_rows()


@pytest.fixture
def published(database, files, tmp_path):
    """Publish the fake data as release 1 and return its folder."""
    folder = write_release(tmp_path / "2026-07-01", files)
    assert build(folder) == 1
    return folder
