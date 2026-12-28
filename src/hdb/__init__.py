"""HDB resale pipeline. The folders used by every stage are named here."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONF_DIR = ROOT / "conf"
SQL_DIR = ROOT / "sql"
RELEASES_DIR = ROOT / "data" / "releases"
RESULTS_DIR = ROOT / "docs" / "results"
