"""Load one downloaded release into its own schema and clean it."""
import json

from psycopg2 import sql

from hdb.download import SourceFileError, describe_file


class RejectedRows(Exception):
    """Some rows hold values that cannot be converted."""

    def __init__(self, rows):
        self.rows = rows
        examples = "\n".join(f"  {file} row {row}: {reason}" for file, row, reason in rows[:10])
        super().__init__(f"{len(rows)} bad rows, nothing was published.\n{examples}")


def run_sql_folder(cur, folder):
    """Run every file in name order. The number in each file name is its place."""
    for path in sorted(folder.glob("*.sql")):
        cur.execute(path.read_text())


def check_files(folder, sources):
    """Make sure the files on disk are the ones the manifest describes."""
    if not (folder / "manifest.json").exists():
        raise SourceFileError(f"{folder} has no manifest.json, so it is not a downloaded release")
    manifest = json.loads((folder / "manifest.json").read_text())
    recorded = {file["file"]: file for file in manifest["files"]}
    for source in sources:
        name = source["file"]
        if describe_file(folder / name, source) != recorded.get(name):
            raise SourceFileError(f"{name} does not match manifest.json. Download it again.")
    return manifest


def copy_file(cur, path, source, manifest_entry, download_month):
    """COPY one CSV into raw_resale, remembering the file and row of each sale."""
    columns = source["columns"]
    column_list = sql.SQL(", ").join(sql.Identifier(name) for name in columns)
    text_columns = sql.SQL(", ").join(sql.SQL("{} TEXT").format(sql.Identifier(name)) for name in columns)

    # The files have 10 or 11 columns, so each one goes through a table of its
    # own shape. The identity column numbers the rows in file order.
    cur.execute(
        sql.SQL(
            "CREATE TEMP TABLE incoming (source_row INT GENERATED ALWAYS AS IDENTITY, {}) ON COMMIT DROP"
        ).format(text_columns)
    )
    with path.open(encoding="utf-8") as file:
        cur.copy_expert(
            sql.SQL("COPY incoming ({}) FROM STDIN WITH (FORMAT csv, HEADER true)").format(column_list),
            file,
        )
    cur.execute(
        sql.SQL(
            "INSERT INTO raw_resale ({0}, source_file, source_row) "
            "SELECT {0}, %s, source_row FROM incoming ORDER BY source_row"
        ).format(column_list),
        [source["file"]],
    )
    cur.execute("DROP TABLE incoming")
    cur.execute(
        "INSERT INTO source_files VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        [
            source["file"],
            source["dataset_id"],
            manifest_entry["sha256"],
            manifest_entry["rows"],
            manifest_entry["first_month"],
            manifest_entry["last_month"],
            source["date_basis"],
            source["lease_format"],
            source["first_month"],
            # The newest file is still growing, but it cannot hold future sales.
            source["last_month"] or download_month,
            source["last_month"] is None,
        ],
    )


def load_raw(cur, folder, sources, manifest, rules_file):
    """Fill the raw tables from the CSV files and the building rules."""
    entries = {file["file"]: file for file in manifest["files"]}
    download_month = manifest["downloaded_at"][:7]
    for source in sources:
        name = source["file"]
        copy_file(cur, folder / name, source, entries[name], download_month)
        print(f"loaded {name}: {entries[name]['rows']:,} rows")
    with rules_file.open(encoding="utf-8") as file:
        cur.copy_expert(
            "COPY building_rules (block, street_name, lease_commence_year, valid_from, valid_to, "
            "accepted_source_years, evidence) FROM STDIN WITH (FORMAT csv, HEADER match)",
            file,
        )
    cur.execute("ANALYZE raw_resale")


def load_clean(cur, sql_dir):
    """Reject the release if any value is bad. Otherwise convert it."""
    cur.execute((sql_dir / "2_clean" / "01_rejected_rows.sql").read_text())
    cur.execute("SELECT source_file, source_row, reason FROM rejected_rows ORDER BY 1, 2")
    rows = cur.fetchall()
    if rows:
        raise RejectedRows(rows)
    cur.execute((sql_dir / "2_clean" / "02_clean_resale.sql").read_text())
