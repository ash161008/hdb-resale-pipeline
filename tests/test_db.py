import pytest

from hdb import db


def test_missing_settings_are_named(monkeypatch):
    monkeypatch.delenv("PGPASSWORD", raising=False)
    monkeypatch.setenv("PGHOST", "")
    with pytest.raises(db.SettingsError, match="PGHOST.*PGPASSWORD"):
        db.connect()
