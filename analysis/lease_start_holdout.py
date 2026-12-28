"""Test the estimated lease start month on sales the estimate has not seen."""
from pathlib import Path

import pandas as pd

QUERY = (Path(__file__).parent / "lease_start_holdout.sql").read_text()


def summarise(name, months_off):
    size = months_off.abs()
    return {
        "method": name,
        "hidden_sales": len(size),
        "exact_%": 100 * (size == 0).mean(),
        "within_1_month_%": 100 * (size <= 1).mean(),
        "average_error_months": size.mean(),
        "worst_error_months": size.max(),
    }


def run(cur, results_dir):
    cur.execute(QUERY)
    hidden = pd.DataFrame(cur.fetchall(), columns=[column.name for column in cur.description])
    tested = hidden.dropna(subset="months_off")
    # Both methods are scored on the same sales, so the comparison is fair.
    result = pd.DataFrame([
        summarise("estimated start month", tested["months_off"]),
        summarise("whole-year lease figure", tested["whole_year_months_off"]),
    ])
    result.round(2).to_csv(results_dir / "lease_start_holdout.csv", index=False)
    print(result.round(2).to_string(index=False))
    print(f"{len(hidden) - len(tested)} hidden sales had no other sale in their building and were not tested")
