"""Did the lease effect get stronger after 2017, and does an earlier gap look the same?

In March 2017 the government reminded buyers that flats return to the state with
no value when the lease ends. If that mattered, the effect should grow from
2013-16 to 2018-21. The placebo repeats the test on two periods before 2017. If
the placebo moves as well, a change around 2017 is not special. The third
comparison skips the middle period, to see whether a rise is only a rebound.
"""
import warnings

import numpy as np
import pandas as pd
from lease_model import effect_by_town, load_sales

MIN_SALES = 300
PERIODS = {
    "2009-12": ("2009-01-01", "2012-12-01"),
    "2013-16": ("2013-01-01", "2016-12-01"),
    "2018-21": ("2018-01-01", "2021-12-01"),
}


def compare(before, after):
    """Put two periods side by side. Only towns measured in both can be compared."""
    columns = ["town", "effect", "error"]
    both = before[columns].merge(after[columns], on="town", suffixes=("_before", "_after"))
    both["change"] = both["effect_after"] - both["effect_before"]
    # The two periods hold different sales, so their errors are treated as independent.
    both["change_error"] = np.hypot(both["error_before"], both["error_after"])
    return both


def run(cur, results_dir):
    effects = {}
    with warnings.catch_warnings():
        # The 5-storey bands exist only in March to May 2012, so in 2009-12 the
        # storey and month controls overlap. That does not touch the lease number.
        warnings.filterwarnings("ignore", message="The design matrix is rank-deficient")
        for name, (first_month, last_month) in PERIODS.items():
            effects[name] = effect_by_town(load_sales(cur, first_month, last_month), MIN_SALES)

    tests = {
        "2017 test: 2013-16 to 2018-21": compare(effects["2013-16"], effects["2018-21"]),
        "placebo: 2009-12 to 2013-16": compare(effects["2009-12"], effects["2013-16"]),
        "whole span: 2009-12 to 2018-21": compare(effects["2009-12"], effects["2018-21"]),
    }
    # The same towns in every period, or the medians could not be compared.
    all_effects = pd.concat({name: result.set_index("town")["effect"] for name, result in effects.items()}, axis=1)
    medians = all_effects.dropna().median().rename("median_effect").rename_axis("period").reset_index()
    medians["towns"] = len(all_effects.dropna())
    medians.round(3).to_csv(results_dir / "median_effect_by_period.csv", index=False)
    print(medians.round(2).to_string(index=False))

    for name, result in tests.items():
        clear = result["change"].abs() > 1.96 * result["change_error"]
        stronger = result["change"] > 0
        print(
            f"{name}: stronger in {stronger.sum()} of {len(result)} towns "
            f"({(stronger & clear).sum()} clearly), clearly weaker in {(~stronger & clear).sum()}, "
            f"median change {result['change'].median():+.2f} points"
        )
    table = pd.concat(tests, names=["test"]).reset_index(level="test")
    table.round(3).to_csv(results_dir / "change_in_2017.csv", index=False)
