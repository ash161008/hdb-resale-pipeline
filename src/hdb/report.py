"""Show what the publisher changed between the last two downloads."""
import csv
from collections import Counter

from psycopg2 import sql

from hdb import RESULTS_DIR, SQL_DIR
from hdb.db import transaction
from hdb.publish import schema_name


def compare_releases(cur, old_id, new_id):
    """Return the changes by file and month, and every removed sale."""
    schemas = {"old": sql.Identifier(schema_name(old_id)), "new": sql.Identifier(schema_name(new_id))}
    results = []
    for name in ("1_changes.sql", "2_by_month.sql", "3_removed_sales.sql"):
        cur.execute(sql.SQL((SQL_DIR / "revision" / name).read_text()).format(**schemas))
        if cur.description:  # the first file only fills a table
            results.append(cur.fetchall())
    by_month, removed_sales = results
    return by_month, removed_sales


def report(results_dir=RESULTS_DIR):
    with transaction() as cur:
        # publish.py keeps one build per download, so these are two different
        # downloads. Ordered by download time, so old and new are never swapped.
        cur.execute(
            "SELECT release_id, source_folder FROM hdb_admin.releases "
            "WHERE removed_at IS NULL ORDER BY downloaded_at DESC LIMIT 2"
        )
        releases = cur.fetchall()
        if len(releases) < 2:
            print("A comparison needs two different downloads. Publish another month first.")
            return
        (new_id, new_folder), (old_id, old_folder) = releases
        changes, removed_sales = compare_releases(cur, old_id, new_id)
    if not changes:
        # Leave the last real comparison in place instead of writing an empty file.
        print(f"{old_folder} and {new_folder} hold the same sales. Nothing to report.")
        return

    print(f"Changes from {old_folder} (release {old_id}) to {new_folder} (release {new_id})")
    header = ("source_file", "month", "kind", "rows_added", "rows_removed", "price_change")
    line = "{:<26}{:<9}{:<22}{:>11}{:>13}{:>18}"
    print(line.format(*header))
    for *names, added, removed, price_change in changes:
        print(line.format(*names, f"{added:,}", f"{removed:,}", f"{price_change:+,.2f}"))
    for kind in ("new month", "month still filling", "edit to an old month"):
        rows = [change for change in changes if change[2] == kind]
        print(f"{kind}: {sum(row[3] for row in rows):,} rows added, {sum(row[4] for row in rows):,} removed")

    print("\nRemoved sales, and whether an added sale looks like the same one")
    for month, block, street, storey, price, match_month, match_price, result in removed_sales:
        match = f" ({match_month}, {match_price})" if match_month else ""
        print(f"{month}  {block} {street}, {storey}, {price}: {result}{match}")
    for result, count in Counter(row[-1] for row in removed_sales).most_common():
        print(f"{result}: {count}")

    results_dir.mkdir(exist_ok=True)
    with (results_dir / "revision.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["old_release", "new_release", *header])
        writer.writerows([old_folder, new_folder, *change] for change in changes)
