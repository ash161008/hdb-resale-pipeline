"""How much does price per sqm change with one more year of lease, inside a town?"""
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

SALES_QUERY = (Path(__file__).parent / "four_room_sales.sql").read_text()


def load_sales(cur, first_month, last_month):
    cur.execute(SALES_QUERY, {"first_month": first_month, "last_month": last_month})
    return pd.DataFrame(cur.fetchall(), columns=[column.name for column in cur.description])


def lease_effect(sales, with_flat_model=True):
    """Return (effect, standard error) in % of price per extra lease year."""
    data = sales.assign(
        log_price=np.log(sales["price_per_sqm"]),
        log_area=np.log(sales["floor_area_sqm"]),
    )
    formula = "log_price ~ remaining_lease_years + C(sale_month) + log_area + C(storey_range)"
    # A town can have a single flat model, and then there is nothing to control for.
    if with_flat_model and data["flat_model"].nunique() > 1:
        formula += " + C(flat_model)"
    # Flats in one building share a lease and a location, so their errors move
    # together. Clustering stops them counting as independent evidence.
    # This is the plain form, with no small-sample correction.
    fit = smf.ols(formula, data).fit(
        cov_type="cluster",
        cov_kwds={"groups": data["building_key"], "use_correction": False},
    )
    # The price is in logs, so 100 x the coefficient is close to a percentage.
    return 100 * fit.params["remaining_lease_years"], 100 * fit.bse["remaining_lease_years"]


def effect_by_town(sales, min_sales):
    """Fit every town with enough sales. No town is dropped for a poor fit."""
    rows = []
    for town, group in sales.groupby("town"):
        if len(group) < min_sales:
            continue
        effect, error = lease_effect(group)
        effect_without, error_without = lease_effect(group, with_flat_model=False)
        rows.append({
            "town": town,
            "sales": len(group),
            "buildings": group["building_key"].nunique(),
            "effect": effect,
            "error": error,
            "low": effect - 1.96 * error,
            "high": effect + 1.96 * error,
            "effect_without_model": effect_without,
            "error_without_model": error_without,
        })
    return pd.DataFrame(rows)


def last_complete_month(cur):
    """The month before the download, because the download month is still filling up."""
    cur.execute(
        "SELECT (date_trunc('month', downloaded_at AT TIME ZONE 'Asia/Singapore') - INTERVAL '1 month')::date "
        "FROM hdb_admin.releases ORDER BY release_id DESC LIMIT 1"
    )
    return cur.fetchone()[0]
