"""Build a release beside the live one, check it, then switch over."""
import hashlib

from psycopg2 import sql

from hdb import CONF_DIR, SQL_DIR
from hdb.db import transaction
from hdb.download import load_sources
from hdb.load import RejectedRows, check_files, load_clean, load_raw, run_sql_folder

DOWNLOADS_TO_KEEP = 2
# Any fixed number works. It only has to be the same in every run.
BUILD_LOCK = 1990


class CheckFailed(Exception):
    """A check found rows that are wrong."""

    def __init__(self, problems, can_accept=False):
        lines = [f"{len(rows)} problem(s) in {name}, for example {rows[0]}" for name, rows in problems.items()]
        if can_accept:
            lines.append('If the change is real, run again with --accept "why it is real".')
        super().__init__("nothing was published.\n  " + "\n  ".join(lines))


def schema_name(release_id):
    return f"hdb_release_{release_id}"


def run_checks(cur, folder):
    """Run each check in a folder. Return only the checks that found something."""
    problems = {}
    for path in sorted(folder.glob("*.sql")):
        cur.execute(path.read_text())
        rows = cur.fetchall()
        if rows:
            problems[path.stem] = rows
    return problems


def stop_on_problems(problems):
    if problems:
        raise CheckFailed(problems)


def hash_files(manifest):
    """Identify a download by its contents, whatever the code or the date."""
    return hashlib.sha256("".join(file["sha256"] for file in manifest["files"]).encode()).hexdigest()


def fingerprint(files_hash, sql_dir, conf_dir):
    """Identify a build. Same files, same code and same rules give the same value."""
    digest = hashlib.sha256(files_hash.encode())
    code = [*sql_dir.rglob("*.sql"), *conf_dir.iterdir(), SQL_DIR.parent / "src" / "hdb" / "load.py"]
    for path in sorted(code):
        digest.update(path.name.encode() + path.read_bytes())
    return digest.hexdigest()


def live_release(cur):
    """Return (release_id, fingerprint) of the newest release, or None."""
    cur.execute("SELECT release_id, fingerprint FROM hdb_admin.releases ORDER BY release_id DESC LIMIT 1")
    return cur.fetchone()


def switch_live_views(cur, schema):
    """Point hdb_live at a new release. Readers see the old one until commit."""
    # Dropped and made again because CREATE OR REPLACE VIEW fails when a table
    # gains a column anywhere but at the end. There is no CASCADE: if someone
    # built a view on top of these, the publish stops and their view survives.
    cur.execute("SELECT viewname FROM pg_views WHERE schemaname = 'hdb_live'")
    for (view,) in cur.fetchall():
        cur.execute(sql.SQL("DROP VIEW hdb_live.{}").format(sql.Identifier(view)))
    cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = %s", [schema])
    for (table,) in cur.fetchall():
        cur.execute(
            sql.SQL("CREATE VIEW hdb_live.{0} AS SELECT * FROM {1}.{0}").format(
                sql.Identifier(table), sql.Identifier(schema)
            )
        )


def remove_old_releases(cur):
    """Keep the newest build of each of the last few downloads and drop the rest."""
    # Grouped by download, because rebuilding one month after a code change must
    # not push out the month before it.
    cur.execute(
        "SELECT release_id FROM hdb_admin.releases WHERE removed_at IS NULL AND release_id NOT IN ("
        "  SELECT max(release_id) FROM hdb_admin.releases WHERE removed_at IS NULL "
        "  GROUP BY files_hash ORDER BY max(release_id) DESC LIMIT %s)",
        [DOWNLOADS_TO_KEEP],
    )
    for (release_id,) in cur.fetchall():
        schema = schema_name(release_id)
        cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = %s", [schema])
        tables = [sql.Identifier(schema, table) for (table,) in cur.fetchall()]
        # One statement can drop tables that reference each other, so CASCADE is
        # not needed. If a live view still used a table, this would fail safely.
        cur.execute(sql.SQL("DROP TABLE {}").format(sql.SQL(", ").join(tables)))
        cur.execute(sql.SQL("DROP SCHEMA {}").format(sql.Identifier(schema)))
        cur.execute("UPDATE hdb_admin.releases SET removed_at = now() WHERE release_id = %s", [release_id])


def build_and_publish(cur, folder, accept, sql_dir, conf_dir):
    """Everything here is one transaction, so a failure leaves no trace."""
    sources = load_sources(conf_dir)
    manifest = check_files(folder, sources)
    cur.execute("SELECT pg_advisory_xact_lock(%s)", [BUILD_LOCK])  # one build at a time

    live = live_release(cur)
    files_hash = hash_files(manifest)
    new_fingerprint = fingerprint(files_hash, sql_dir, conf_dir)
    if live and live[1] == new_fingerprint:
        print(f"Release {live[0]} already holds this data. Nothing to do.")
        return live[0]

    cur.execute(
        "INSERT INTO hdb_admin.releases (source_folder, downloaded_at, files_hash, fingerprint) "
        "VALUES (%s, %s, %s, %s) RETURNING release_id",
        [folder.name, manifest["downloaded_at"], files_hash, new_fingerprint],
    )
    release_id = cur.fetchone()[0]
    schema = schema_name(release_id)
    cur.execute(sql.SQL("CREATE SCHEMA {0}; SET LOCAL search_path TO {0}").format(sql.Identifier(schema)))

    checks = sql_dir / "checks"
    run_sql_folder(cur, sql_dir / "1_raw")
    load_raw(cur, folder, sources, manifest, conf_dir / "building_rules.csv")
    load_clean(cur, sql_dir)
    stop_on_problems(run_checks(cur, checks / "1_buildings"))
    run_sql_folder(cur, sql_dir / "3_marts")
    stop_on_problems(run_checks(cur, checks / "2_facts"))

    # These can be right even when they look wrong, so a person may accept them.
    warnings = run_checks(cur, checks / "3_this_release")
    if live:
        warnings |= run_checks(cur, checks / "4_previous")
    if warnings and not accept:
        raise CheckFailed(warnings, can_accept=True)
    if warnings:
        cur.execute(
            "UPDATE hdb_admin.releases SET accepted_checks = %s, accepted_reason = %s WHERE release_id = %s",
            [", ".join(warnings), accept, release_id],
        )
        print(f"Accepted {', '.join(warnings)}: {accept}")

    switch_live_views(cur, schema)
    remove_old_releases(cur)
    print(f"Published release {release_id} from {folder.name}")
    return release_id


def build(folder, accept=None, sql_dir=SQL_DIR, conf_dir=CONF_DIR):
    """Publish one downloaded folder and return its release id."""
    with transaction() as cur:
        cur.execute((sql_dir / "admin.sql").read_text())
    try:
        with transaction() as cur:
            return build_and_publish(cur, folder, accept, sql_dir, conf_dir)
    except RejectedRows as error:
        # The build was rolled back, so the bad rows are saved separately.
        with transaction() as cur:
            cur.executemany(
                "INSERT INTO hdb_admin.rejected_rows (source_folder, source_file, source_row, reason) "
                "VALUES (%s, %s, %s, %s)",
                [(folder.name, *row) for row in error.rows],
            )
        raise


def check_live():
    """Run the building and fact checks again on the release that is live."""
    with transaction() as cur:
        live = live_release(cur)
        if live is None:
            raise CheckFailed({"live release": ["nothing is published yet"]})
        cur.execute(sql.SQL("SET LOCAL search_path TO {}").format(sql.Identifier(schema_name(live[0]))))
        for folder in ("1_buildings", "2_facts"):
            stop_on_problems(run_checks(cur, SQL_DIR / "checks" / folder))
    print(f"Release {live[0]}: all checks passed")
