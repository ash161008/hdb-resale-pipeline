"""A small invented dataset with the same shape and the same oddities as the real one."""
import csv

from hdb.download import load_sources, write_manifest

LAST_MONTH = "2026-06"

# block, street, town, flat type, flat model, first month of the lease
ORDINARY_FLATS = [
    ("10", "FAKE AVE 1", "ANG MO KIO", "3 ROOM", "New Generation", "1978-03"),
    ("11", "FAKE AVE 1", "ANG MO KIO", "4 ROOM", "Model A", "1981-09"),
    ("20", "FAKE ST 2", "BISHAN", "4 ROOM", "Simplified", "1986-01"),
    ("21A", "FAKE ST 2", "BISHAN", "5 ROOM", "Improved", "1988-12"),
    ("30", "FAKE RD 3", "YISHUN", "MULTI-GENERATION", "Multi Generation", "1987-06"),
]

# The three real conflicts:
# month, block, street, town, printed lease year, real first month of the lease
CONFLICT_SALES = [
    ("1995-05", "21", "TEBAN GDNS RD", "JURONG EAST", 1978, "1978-02"),
    ("1999-10", "21", "TEBAN GDNS RD", "JURONG EAST", 1978, "1978-02"),
    ("2016-08", "21", "TEBAN GDNS RD", "JURONG EAST", 2013, "2013-04"),
    ("2026-01", "21", "TEBAN GDNS RD", "JURONG EAST", 2013, "2013-04"),
    ("2017-10", "37", "TEBAN GDNS RD", "JURONG EAST", 1966, "1966-10"),
    ("2018-09", "37", "TEBAN GDNS RD", "JURONG EAST", 1966, "1966-11"),
    ("2025-01", "37", "TEBAN GDNS RD", "JURONG EAST", 1981, "1966-02"),
    ("2025-06", "37", "TEBAN GDNS RD", "JURONG EAST", 1966, "1966-11"),
    ("2014-10", "114", "JURONG EAST ST 13", "JURONG EAST", 1981, "1982-01"),
    ("2015-04", "114", "JURONG EAST ST 13", "JURONG EAST", 1982, "1982-01"),
    ("2025-12", "114", "JURONG EAST ST 13", "JURONG EAST", 1982, "1981-11"),
]


def month_number(month):
    year, month_of_year = month.split("-")
    return int(year) * 12 + int(month_of_year) - 1


def months_between(first, last):
    return [f"{n // 12}-{n % 12 + 1:02}" for n in range(month_number(first), month_number(last) + 1)]


def published_lease(month, lease_start, lease_format):
    """Write the remaining lease the way that year's file writes it."""
    months_left = 99 * 12 - (month_number(month) - month_number(lease_start))
    years, extra = divmod(months_left, 12)
    if lease_format == "years":
        return str(years)
    if extra == 0:
        return f"{years} years"
    return f"{years} years {extra:02} month{'s' if extra > 1 else ''}"


def fake_sale(month, block, street, town, flat_type, model, lease_year, lease_start, floor, source):
    # Prices rise slowly and evenly, so the price check has nothing to object to.
    area = 100 + floor
    price = round(area * (1000 + 10 * (month_number(month) - month_number("1990-01"))))
    row = {
        "month": month,
        "town": town,
        "flat_type": flat_type,
        "block": block,
        "street_name": street,
        "storey_range": f"{floor:02} TO {floor + 2:02}",
        "floor_area_sqm": str(area),
        "flat_model": model,
        "lease_commence_date": str(lease_year),
        "resale_price": str(price),
    }
    if "2012-03" <= month <= "2012-05":
        row["storey_range"] = "01 TO 05" if floor < 6 else "06 TO 10"
    if month < "2000-01":
        row["flat_model"] = model.upper()
        row["flat_type"] = flat_type.replace("-", " ")
    if source["lease_format"] != "none":
        row["remaining_lease"] = published_lease(month, lease_start, source["lease_format"])
    return row


def fake_rows():
    """Return {file name: list of rows} for all five files."""
    files = {}
    for source in load_sources():
        rows = []
        for month in months_between(source["first_month"], source["last_month"] or LAST_MONTH):
            for index, (block, street, town, flat_type, model, start) in enumerate(ORDINARY_FLATS):
                rows.append(
                    fake_sale(month, block, street, town, flat_type, model,
                              start[:4], start, 1 + 3 * index, source)
                )
            for sale_month, block, street, town, lease_year, start in CONFLICT_SALES:
                if sale_month == month:
                    rows.append(
                        fake_sale(month, block, street, town, "3 ROOM", "Improved",
                                  lease_year, start, 4, source)
                    )
        # Two records that match in every column. Both are real and must be kept.
        rows.append(dict(rows[-1]))
        files[source["file"]] = rows
    return files


def write_release(folder, files, downloaded_at="2026-07-01T09:00:00+08:00"):
    """Write the CSV files and their manifest, as a download would."""
    folder.mkdir()
    sources = load_sources()
    for source in sources:
        with (folder / source["file"]).open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=source["columns"])
            writer.writeheader()
            writer.writerows(files[source["file"]])
    write_manifest(folder, sources, downloaded_at)
    return folder
