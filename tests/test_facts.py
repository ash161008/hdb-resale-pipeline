"""Is every published fact the same as its line in the CSV file?"""
import csv
from decimal import Decimal

import pytest

from hdb import SQL_DIR
from hdb.db import transaction
from hdb.publish import check_live, run_checks

PUBLISHED_FACTS = """
SELECT r.source_file, r.source_row, to_char(d.sale_month, 'YYYY-MM'), t.town, ft.flat_type,
       b.block, b.street_name, s.storey_range, f.floor_area_sqm, fm.flat_model,
       f.resale_price, f.price_per_sqm, f.remaining_lease_years, f.date_basis
FROM hdb_live.fact_resale f
JOIN hdb_live.raw_resale r USING (resale_id)
JOIN hdb_live.dim_date d USING (date_key)
JOIN hdb_live.dim_town t USING (town_key)
JOIN hdb_live.dim_flat_type ft USING (flat_type_key)
JOIN hdb_live.dim_flat_model fm USING (flat_model_key)
JOIN hdb_live.dim_storey s USING (storey_key)
JOIN hdb_live.dim_building b USING (building_key)
"""

# The lease year each reviewed building should end up with.
REVIEWED_YEARS = {("37", "TEBAN GDNS RD"): 1966, ("114", "JURONG EAST ST 13"): 1982}


def expected_facts(folder):
    """Work out the right answer in Python, without using any of the SQL."""
    facts = set()
    for path in folder.glob("*.csv"):
        with path.open(newline="") as file:
            for number, row in enumerate(csv.DictReader(file), start=1):
                lease_year = REVIEWED_YEARS.get(
                    (row["block"], row["street_name"]), int(row["lease_commence_date"])
                )
                price, area = Decimal(row["resale_price"]), Decimal(row["floor_area_sqm"])
                facts.add((
                    path.name, number, row["month"], row["town"],
                    row["flat_type"].replace("MULTI GENERATION", "MULTI-GENERATION"),
                    row["block"], row["street_name"], row["storey_range"], area,
                    row["flat_model"].upper(), price, round(price / area, 6),
                    99 - (int(row["month"][:4]) - lease_year),
                    "approval" if row["month"] < "2012-03" else "registration",
                ))
    return facts


def test_every_fact_matches_its_csv_line(published):
    with transaction() as cur:
        cur.execute(PUBLISHED_FACTS)
        facts = cur.fetchall()
    rounded = {(*fact[:11], round(fact[11], 6), *fact[12:]) for fact in facts}
    assert rounded == expected_facts(published)
    # Sets hide repeats, so count as well: no sale may appear twice.
    assert len(facts) == len(rounded)


def test_fake_data_covers_the_known_oddities(published):
    """If the fake data lost one of these, other tests would pass for no reason."""
    with transaction() as cur:
        cur.execute("SELECT DISTINCT flat_type FROM hdb_live.raw_resale WHERE flat_type LIKE 'MULTI%'")
        assert len(cur.fetchall()) == 2
        cur.execute("SELECT DISTINCT storey_high - storey_low FROM hdb_live.dim_storey ORDER BY 1")
        assert cur.fetchall() == [(2,), (4,)]
        cur.execute(
            "SELECT count(*) FROM hdb_live.dim_building WHERE (block, street_name) IN "
            "(('21', 'TEBAN GDNS RD'), ('37', 'TEBAN GDNS RD'), ('114', 'JURONG EAST ST 13'))"
        )
        assert cur.fetchone() == (4,)
        cur.execute(
            "SELECT count(*) FROM (SELECT 1 FROM hdb_live.clean_resale "
            "GROUP BY block, street_name, sale_month, flat_type, storey_range, resale_price "
            "HAVING count(*) = 2) AS repeated"
        )
        assert cur.fetchone() == (5,)
    check_live()


@pytest.mark.parametrize(
    "change, reported",
    [
        ("resale_price = resale_price * 10", "price"),
        ("floor_area_sqm = floor_area_sqm + 1", "area"),
        ("price_per_sqm = price_per_sqm + 1", "price per sqm"),
        ("town_key = (SELECT town_key FROM dim_town WHERE town = 'YISHUN')", "town"),
        ("building_key = (SELECT building_key FROM dim_building WHERE block = '11')", "block"),
        ("flat_type_key = (SELECT flat_type_key FROM dim_flat_type WHERE flat_type = '5 ROOM')", "flat type"),
        ("flat_model_key = (SELECT flat_model_key FROM dim_flat_model WHERE flat_model = 'IMPROVED')", "flat model"),
        ("storey_key = (SELECT storey_key FROM dim_storey WHERE storey_range = '07 TO 09')", "storey"),
        ("date_key = 199002", "month"),
        ("date_basis = 'registration'", "date basis"),
        ("remaining_lease_years = 5", "lease"),
    ],
)
def test_one_wrong_fact_is_caught(published, change, reported):
    # Sale 1 is a 3 ROOM New Generation flat, block 10, Ang Mo Kio, January 1990.
    with transaction() as cur:
        cur.execute("SET LOCAL search_path TO hdb_release_1")
        cur.execute(f"UPDATE fact_resale SET {change} WHERE resale_id = 1")
        problems = run_checks(cur, SQL_DIR / "checks" / "2_facts")
    assert problems["fact_matches_raw"] == [("resale_1990_1999.csv", 1, reported)]


def test_a_missing_fact_is_caught(published):
    with transaction() as cur:
        cur.execute("SET LOCAL search_path TO hdb_release_1")
        cur.execute("DELETE FROM fact_resale WHERE resale_id = 1")
        problems = run_checks(cur, SQL_DIR / "checks" / "2_facts")
    assert "sale missing" in problems["fact_matches_raw"][0][2]
