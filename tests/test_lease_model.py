"""Does the regression find an answer we already know?"""
import numpy as np
import pandas as pd
import pytest
from lease_model import effect_by_town, lease_effect, load_sales

from hdb.db import transaction


def fake_town(true_effect, seed, buildings=80, sales_per_building=15):
    """Sales where one more lease year adds exactly true_effect % to the price.

    Newer buildings also have smaller flats, higher floors and a dearer model,
    and more of their sales are recent. A model without controls is misled.
    """
    random = np.random.default_rng(seed)
    building = np.repeat(np.arange(buildings), sales_per_building)
    lease_start = np.repeat(random.integers(1970, 2016, buildings), sales_per_building)
    newness = (lease_start - 1970) / 45
    month_index = np.minimum(random.integers(0, 60, building.size) + (15 * newness).astype(int), 59)
    months = pd.date_range("2020-01-01", periods=60, freq="MS")
    area = 105 - 15 * newness + random.normal(0, 3, building.size)
    floor = random.integers(0, 5, building.size) + (5 * newness).astype(int)
    model = np.where(random.random(building.size) < newness, "MODEL A", "SIMPLIFIED")
    lease = 99 - (months.year.to_numpy()[month_index] - lease_start)
    log_price = (
        8.5
        + true_effect / 100 * lease
        + 0.006 * month_index
        - 0.4 * np.log(area)
        + 0.02 * floor
        + 0.10 * (model == "MODEL A")
        # Each building is a bit dear or cheap in a way the data cannot explain.
        + np.repeat(random.normal(0, 0.05, buildings), sales_per_building)
        + random.normal(0, 0.03, building.size)
    )
    return pd.DataFrame({
        "town": "FAKE TOWN",
        "sale_month": months[month_index],
        "price_per_sqm": np.exp(log_price),
        "floor_area_sqm": area,
        "remaining_lease_years": lease,
        "storey_range": [f"{3 * f + 1:02} TO {3 * f + 3:02}" for f in floor],
        "flat_model": model,
        "building_key": building,
    })


@pytest.mark.parametrize("true_effect", [1.2, 0.0, -0.5])
def test_known_effect_is_found(true_effect):
    effect, error = lease_effect(fake_town(true_effect, seed=1))
    assert effect == pytest.approx(true_effect, abs=3 * error)
    assert error < 0.2


def test_without_controls_the_same_data_misleads():
    sales = fake_town(-0.5, seed=1)
    raw_slope = np.polyfit(sales["remaining_lease_years"], np.log(sales["price_per_sqm"]), 1)[0]
    assert raw_slope > 0
    assert lease_effect(sales)[0] < 0


def test_the_error_bars_are_honest():
    """A 95% interval should hold the true answer in about 95 of 100 datasets."""
    hits = 0
    for seed in range(100):
        effect, error = lease_effect(fake_town(0.8, seed))
        hits += abs(effect - 0.8) < 1.96 * error
    assert 88 <= hits <= 99


def test_one_flat_model_is_not_an_error():
    sales = fake_town(1.0, seed=2).assign(flat_model="MODEL A")
    assert lease_effect(sales) == lease_effect(sales, with_flat_model=False)


def test_small_towns_are_left_out_and_poor_fits_are_kept():
    small = fake_town(1.0, seed=3, buildings=10).assign(town="SMALL TOWN")
    flat = fake_town(0.0, seed=4).assign(town="FLAT TOWN")
    result = effect_by_town(pd.concat([small, flat]), min_sales=500)
    assert list(result["town"]) == ["FLAT TOWN"]


def test_query_returns_only_four_room_sales_in_the_window(published):
    with transaction() as cur:
        sales = load_sales(cur, "2020-01-01", "2020-12-01")
    assert set(sales["town"]) == {"ANG MO KIO", "BISHAN"}
    assert len(sales) == 24
    assert str(sales["sale_month"].min()) == "2020-01-01"
    assert str(sales["sale_month"].max()) == "2020-12-01"
