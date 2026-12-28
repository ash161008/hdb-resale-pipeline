"""What may be published, what must be stopped, and what a failure leaves behind."""
import shutil

import psycopg2
import pytest
from fake_data import write_release

from hdb import CONF_DIR, SQL_DIR
from hdb.db import transaction
from hdb.download import SourceFileError
from hdb.load import RejectedRows
from hdb.publish import CheckFailed, build

NEWEST_FILE = "resale_2017_onwards.csv"


def query(statement):
    with transaction() as cur:
        cur.execute(statement)
        return cur.fetchall()


def live_state():
    """Everything a failed build must leave alone."""
    return (
        query("SELECT * FROM hdb_live.fact_resale ORDER BY resale_id"),
        query("SELECT * FROM hdb_admin.releases ORDER BY release_id"),
        query("SELECT nspname FROM pg_namespace WHERE nspname LIKE 'hdb%' ORDER BY 1"),
    )


@pytest.fixture
def old_release_survives(published):
    """Run the test, then prove that release 1 is still live and unchanged."""
    before = live_state()
    yield
    assert live_state() == before


# --- must be stopped ---


def test_bad_header(old_release_survives, files, tmp_path):
    folder = write_release(tmp_path / "next", files)
    path = folder / NEWEST_FILE
    path.write_text(path.read_text().replace("month,town", "town,month", 1))
    with pytest.raises(SourceFileError, match="columns differ"):
        build(folder)


def test_file_changed_after_download(old_release_survives, files, tmp_path):
    folder = write_release(tmp_path / "next", files)
    with (folder / NEWEST_FILE).open("a") as file:
        file.write((folder / NEWEST_FILE).read_text().splitlines()[-1] + "\n")
    with pytest.raises(SourceFileError, match="does not match manifest"):
        build(folder)


@pytest.mark.parametrize(
    "column, value, reason",
    [
        ("resale_price", "N/A", "price is not a number: N/A"),
        ("resale_price", "", "price is not a number: empty"),
        ("floor_area_sqm", "0", "floor area is zero"),
        ("month", "2026-13", "month is not a real month: 2026-13"),
        ("month", "2016-12", "month does not belong in this file: 2016-12"),
        ("month", "2026-08", "month does not belong in this file: 2026-08"),
        ("remaining_lease", "sixty years", "remaining lease is unreadable: sixty years"),
        ("lease_commence_date", "19810", "lease start is not a year: 19810"),
        ("storey_range", "GROUND", "storey range is unreadable: GROUND"),
        ("town", "", "town, block, street, flat type or flat model is empty"),
    ],
)
def test_bad_value_is_saved_and_nothing_is_published(
    old_release_survives, files, tmp_path, column, value, reason
):
    files[NEWEST_FILE][6][column] = value
    folder = write_release(tmp_path / "next", files)
    with pytest.raises(RejectedRows):
        build(folder)
    saved = query("SELECT source_folder, source_file, source_row, reason FROM hdb_admin.rejected_rows")
    assert saved == [("next", NEWEST_FILE, 7, reason)]


def test_last_six_months_missing(old_release_survives, files, tmp_path):
    files[NEWEST_FILE] = [row for row in files[NEWEST_FILE] if row["month"] < "2026-01"]
    with pytest.raises(CheckFailed) as stopped:
        build(write_release(tmp_path / "next", files))
    for check in ("fewer_rows", "earlier_last_month", "missing_months"):
        assert check in str(stopped.value)


def multiply_prices(rows):
    for row in rows:
        row["resale_price"] = str(int(row["resale_price"]) * 10)


@pytest.mark.parametrize("position", range(5))
def test_prices_in_one_file_times_ten(database, files, tmp_path, position):
    # No earlier release here: the jump between files must be enough by itself.
    multiply_prices(list(files.values())[position])
    with pytest.raises(CheckFailed, match="monthly_price_jump"):
        build(write_release(tmp_path / "first", files))


def test_prices_in_every_file_times_ten(old_release_survives, files, tmp_path):
    for rows in files.values():
        multiply_prices(rows)
    with pytest.raises(CheckFailed, match="price_level_changed"):
        build(write_release(tmp_path / "next", files))


def test_new_building_conflict(old_release_survives, files, tmp_path):
    files[NEWEST_FILE][0]["lease_commence_date"] = "1999"
    # A reason given with --accept must not get past a building conflict.
    with pytest.raises(CheckFailed, match="unknown_conflicts"):
        build(write_release(tmp_path / "next", files), accept="please")


def test_third_lease_year_at_a_reviewed_building(old_release_survives, files, tmp_path):
    sale = next(row for row in files[NEWEST_FILE] if row["block"] == "37")
    sale["lease_commence_date"] = "1970"
    with pytest.raises(CheckFailed, match="sales_without_one_rule"):
        build(write_release(tmp_path / "next", files))


@pytest.mark.parametrize(
    "old_text, new_text, check",
    [
        ("1978,1900-01-01,2013-01-01", "1978,1900-01-01,2014-01-01", "overlapping_rules"),
        # A rule that starts too late leaves the 2016 sale with no building.
        ("2013,2013-01-01,9999-12-31", "2013,2017-01-01,9999-12-31", "sales_without_one_rule"),
    ],
)
def test_wrong_building_dates(old_release_survives, files, tmp_path, old_text, new_text, check):
    conf_dir = shutil.copytree(CONF_DIR, tmp_path / "conf")
    rules = conf_dir / "building_rules.csv"
    assert old_text in rules.read_text()
    rules.write_text(rules.read_text().replace(old_text, new_text))
    with pytest.raises(CheckFailed, match=check):
        build(write_release(tmp_path / "next", files), conf_dir=conf_dir)


def test_failure_during_the_switch(published, files, tmp_path):
    """Someone's own view depends on ours, so our view cannot be dropped."""
    with transaction() as cur:
        cur.execute("CREATE VIEW public.my_view AS SELECT count(*) AS sales FROM hdb_live.fact_resale")
    before = live_state()
    files[NEWEST_FILE].append(dict(files[NEWEST_FILE][-1]))
    with pytest.raises(psycopg2.errors.DependentObjectsStillExist):
        build(write_release(tmp_path / "next", files))
    assert live_state() == before
    assert query("SELECT sales FROM public.my_view") == [(len(before[0]),)]


# --- must work ---


def test_same_input_twice_changes_nothing(published, files, tmp_path):
    before = live_state()
    assert build(published) == 1
    assert build(write_release(tmp_path / "next day", files)) == 1
    assert live_state() == before


def test_one_new_sale(published, files, tmp_path):
    before = query("SELECT count(*) FROM hdb_live.fact_resale")[0][0]
    files[NEWEST_FILE].append(dict(files[NEWEST_FILE][-2], resale_price="555555"))
    assert build(write_release(tmp_path / "next", files)) == 2
    assert query("SELECT count(*) FROM hdb_live.fact_resale") == [(before + 1,)]
    assert query("SELECT count(*) FROM hdb_live.fact_resale WHERE resale_price = 555555") == [(1,)]


def test_new_column_in_the_middle_of_the_fact_table(published, tmp_path):
    sql_dir = shutil.copytree(SQL_DIR, tmp_path / "sql")
    fact = sql_dir / "3_marts" / "03_fact_resale.sql"
    price = "    resale_price          NUMERIC NOT NULL,\n"
    assert price in fact.read_text()
    fact.write_text(fact.read_text().replace(price, "    is_new BOOLEAN DEFAULT true,\n" + price))
    assert build(published, sql_dir=sql_dir) == 2
    columns = query(
        "SELECT column_name FROM information_schema.columns WHERE table_schema = 'hdb_live' "
        "AND table_name = 'fact_resale' ORDER BY ordinal_position"
    )
    position = columns.index(("is_new",))
    assert columns[position + 1] == ("resale_price",)


def test_accepted_change_is_published_with_its_reason(published, files, tmp_path):
    files[NEWEST_FILE].pop()
    folder = write_release(tmp_path / "next", files)
    assert build(folder, accept="HDB withdrew one sale") == 2
    assert query("SELECT accepted_checks, accepted_reason FROM hdb_admin.releases ORDER BY release_id") == [
        (None, None),
        ("fewer_rows", "HDB withdrew one sale"),
    ]


def test_only_the_last_two_downloads_are_kept(published, files, tmp_path):
    for number in (2, 3):
        files[NEWEST_FILE].append(dict(files[NEWEST_FILE][-1]))
        assert build(write_release(tmp_path / f"release {number}", files)) == number
    schemas = query("SELECT nspname FROM pg_namespace WHERE nspname LIKE 'hdb_release%' ORDER BY 1")
    assert schemas == [("hdb_release_2",), ("hdb_release_3",)]
    removed = query("SELECT release_id FROM hdb_admin.releases WHERE removed_at IS NOT NULL")
    assert removed == [(1,)]
