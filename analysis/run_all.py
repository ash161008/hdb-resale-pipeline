"""Run every analysis on the live release and write the results to docs/results/."""
from pathlib import Path

import change_in_2017
import lease_by_town
import lease_start_holdout
import pandas as pd

from hdb import ROOT
from hdb.db import transaction


def pooled_by_lease_decade(cur, results_dir):
    cur.execute((Path(__file__).parent / "pooled_by_lease_decade.sql").read_text())
    table = pd.DataFrame(cur.fetchall(), columns=[column.name for column in cur.description])
    table.to_csv(results_dir / "pooled_by_lease_decade.csv", index=False)
    print(table[table["year"] == 2025].to_string(index=False))


def main():
    results_dir = ROOT / "docs" / "results"
    results_dir.mkdir(exist_ok=True)
    with transaction() as cur:
        print("\n== Effect of one more lease year, by town ==")
        lease_by_town.run(cur, results_dir)
        print("\n== Before and after 2017 ==")
        change_in_2017.run(cur, results_dir)
        print("\n== Can we predict the lease start of sales we hide? ==")
        lease_start_holdout.run(cur, results_dir)
        print("\n== What I got wrong first: all towns together ==")
        pooled_by_lease_decade(cur, results_dir)


if __name__ == "__main__":
    main()
