"""Show what the publisher changed between the last two releases."""
import csv

from psycopg2 import sql

from hdb import ROOT, SQL_DIR
from hdb.db import transaction
from hdb.publish import schema_name


def compare_releases(cur, old_id, new_id):
    """Return one row per file and month that changed."""
    query = sql.SQL((SQL_DIR / "revision.sql").read_text()).format(
        old=sql.Identifier(schema_name(old_id)), new=sql.Identifier(schema_name(new_id))
    )
    cur.execute(query)
    return cur.fetchall()


def report():
    with transaction() as cur:
        cur.execute(
            "SELECT release_id, source_folder FROM hdb_admin.releases "
            "WHERE removed_at IS NULL ORDER BY release_id DESC LIMIT 2"
        )
        releases = cur.fetchall()
        if len(releases) < 2:
            print("A comparison needs two releases. Publish another month first.")
            return
        (new_id, new_folder), (old_id, old_folder) = releases
        changes = compare_releases(cur, old_id, new_id)

    print(f"Changes from {old_folder} (release {old_id}) to {new_folder} (release {new_id})")
    header = ("source_file", "month", "kind", "rows_added", "rows_removed", "price_change")
    line = "{:<26}{:<9}{:<22}{:>11}{:>13}{:>18}"
    print(line.format(*header))
    for *names, added, removed, price_change in changes:
        print(line.format(*names, f"{added:,}", f"{removed:,}", f"{price_change:+,.2f}"))
    for kind in ("new month", "month still filling", "edit to an old month"):
        rows = [change for change in changes if change[2] == kind]
        print(f"{kind}: {sum(row[3] for row in rows):,} rows added, {sum(row[4] for row in rows):,} removed")

    results_dir = ROOT / "docs" / "results"
    results_dir.mkdir(exist_ok=True)
    with (results_dir / "revision.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["old_release", "new_release", *header])
        writer.writerows([old_folder, new_folder, *change] for change in changes)
