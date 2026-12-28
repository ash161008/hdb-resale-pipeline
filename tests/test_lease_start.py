from datetime import date

import lease_start_holdout
import pandas as pd
from fake_data import ORDINARY_FLATS

from hdb.db import transaction


def test_estimated_start_is_the_real_start(published):
    with transaction() as cur:
        cur.execute("SELECT block, street_name, to_char(estimated_lease_start, 'YYYY-MM') FROM hdb_live.dim_building")
        estimates = {(block, street): start for block, street, start in cur.fetchall()}
    for block, street, _, _, _, start in ORDINARY_FLATS:
        assert estimates[(block, street)] == start


def test_the_known_typo_is_the_only_odd_sale(published):
    with transaction() as cur:
        cur.execute(
            "SELECT b.block, f.date_key, b.estimated_lease_start, f.lease_start_gap_months, f.remaining_lease_years "
            "FROM hdb_live.fact_resale f JOIN hdb_live.dim_building b USING (building_key) "
            "WHERE f.lease_start_is_odd"
        )
        # The main lease figure still comes from the lease year: 99 - (2025 - 1966).
        assert cur.fetchall() == [("37", 202501, date(1966, 11, 1), -9, 40)]


def test_no_estimate_without_published_months(published):
    with transaction() as cur:
        cur.execute(
            "SELECT count(*) FROM hdb_live.dim_building "
            "WHERE street_name = 'TEBAN GDNS RD' AND lease_commence_year = 1978 AND estimated_lease_start IS NULL"
        )
        assert cur.fetchone() == (1,)


def test_holdout_scores_the_estimate(published, tmp_path):
    with transaction() as cur:
        lease_start_holdout.run(cur, tmp_path)
    result = pd.read_csv(tmp_path / "lease_start_holdout.csv").set_index("method")
    # Fake buildings have one exact start month, so nearly every guess is right.
    assert result.loc["estimated start month", "exact_%"] > 95
    assert result.loc["whole-year lease figure", "average_error_months"] > 1
