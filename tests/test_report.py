import csv
import shutil
from decimal import Decimal

from fake_data import write_release

from hdb import SQL_DIR
from hdb.db import transaction
from hdb.publish import build
from hdb.report import compare_releases, report

NEWEST_FILE = "resale_2017_onwards.csv"


def test_every_kind_of_change_is_counted(published, files, tmp_path):
    old_file, new_file = files["resale_1990_1999.csv"], files[NEWEST_FILE]
    # The 1990-1999 file ends with two identical sales. Remove one of them.
    assert old_file[-1] == old_file[-2]
    removed = old_file.pop()
    # An edited price in an old month is one row removed and one added.
    edited = new_file[0]
    edited["resale_price"] = str(int(edited["resale_price"]) + 100)
    # The old release was downloaded in July 2026, so July was still filling.
    new_file.append(dict(new_file[-1], month="2026-07", resale_price="500000"))
    new_file.append(dict(new_file[-1], month="2026-08", resale_price="600000"))
    # Moving rows around is not a change.
    new_file[10], new_file[20] = new_file[20], new_file[10]

    folder = write_release(tmp_path / "next", files, downloaded_at="2026-08-20T09:00:00+08:00")
    assert build(folder, accept="test") == 2
    with transaction() as cur:
        changes, removed_sales = compare_releases(cur, 1, 2)
    with transaction() as cur:
        nothing = compare_releases(cur, 2, 2)
    assert changes == [
        ("resale_1990_1999.csv", "1999-12", "edit to an old month", 0, 1, -Decimal(removed["resale_price"])),
        (NEWEST_FILE, "2017-01", "edit to an old month", 1, 1, Decimal(100)),
        (NEWEST_FILE, "2026-07", "month still filling", 1, 0, Decimal(500000)),
        (NEWEST_FILE, "2026-08", "new month", 1, 0, Decimal(600000)),
    ]
    assert [sale[-1] for sale in removed_sales] == ["no match", "same flat details, other price"]
    assert nothing == ([], [])


def test_a_removed_sale_that_came_back_later_is_recognised(published, files, tmp_path):
    sale = files[NEWEST_FILE][0]
    assert sale["month"] == "2017-01"
    sale["month"] = "2017-03"
    build(write_release(tmp_path / "next", files))
    with transaction() as cur:
        _, removed_sales = compare_releases(cur, 1, 2)
    price = sale["resale_price"]
    assert removed_sales == [
        ("2017-01", sale["block"], sale["street_name"], sale["storey_range"], price,
         "2017-03", price, "same flat details and price")
    ]


def sql_with_a_new_comment(tmp_path):
    """A code change that alters no result but still calls for a rebuild."""
    sql_dir = shutil.copytree(SQL_DIR, tmp_path / "sql")
    with (sql_dir / "3_marts" / "03_fact_resale.sql").open("a") as file:
        file.write("-- a new comment\n")
    return sql_dir


def kept_releases():
    with transaction() as cur:
        cur.execute("SELECT nspname FROM pg_namespace WHERE nspname LIKE 'hdb_release%' ORDER BY 1")
        return [name for (name,) in cur.fetchall()]


def test_rebuilding_a_download_keeps_the_one_before_it(published, files, tmp_path):
    files[NEWEST_FILE].append(dict(files[NEWEST_FILE][-1], month="2026-07", resale_price="500000"))
    second = write_release(tmp_path / "2026-08-01", files, downloaded_at="2026-08-01T09:00:00+08:00")
    assert build(second) == 2
    assert build(second, sql_dir=sql_with_a_new_comment(tmp_path)) == 3

    # Release 1 is the only build of the first download, so it must survive.
    assert kept_releases() == ["hdb_release_1", "hdb_release_3"]
    results = tmp_path / "results"
    report(results)
    with (results / "revision.csv").open() as file:
        rows = list(csv.DictReader(file))
    assert [(row["old_release"], row["new_release"], row["month"], row["rows_added"]) for row in rows] == [
        ("2026-07-01", "2026-08-01", "2026-07", "1")
    ]


def test_an_old_report_is_not_overwritten_when_there_is_nothing_to_compare(published, tmp_path):
    results = tmp_path / "results"
    results.mkdir()
    (results / "revision.csv").write_text("an earlier comparison")
    report(results)
    # A second build of the same download is still nothing to compare.
    assert build(published, sql_dir=sql_with_a_new_comment(tmp_path)) == 2
    assert kept_releases() == ["hdb_release_2"]
    report(results)
    assert (results / "revision.csv").read_text() == "an earlier comparison"
