from decimal import Decimal

from fake_data import write_release

from hdb.db import transaction
from hdb.publish import build
from hdb.report import compare_releases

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
        changes = compare_releases(cur, 1, 2)
        nothing = compare_releases(cur, 2, 2)
    assert changes == [
        ("resale_1990_1999.csv", "1999-12", "edit to an old month", 0, 1, -Decimal(removed["resale_price"])),
        (NEWEST_FILE, "2017-01", "edit to an old month", 1, 1, Decimal(100)),
        (NEWEST_FILE, "2026-07", "month still filling", 1, 0, Decimal(500000)),
        (NEWEST_FILE, "2026-08", "new month", 1, 0, Decimal(600000)),
    ]
    assert nothing == []
