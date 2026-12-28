# Decisions and evidence

Working notes behind the pipeline. Counts are from the 28 December 2026 release unless
a date is given.

## Source files

Five CSVs from data.gov.sg collection 189.

| File | Rows | Months | Date means | Remaining lease |
|---|---:|---|---|---|
| resale_1990_1999.csv | 287,196 | 1990-01 to 1999-12 | approval | none |
| resale_2000_2012.csv | 369,651 | 2000-01 to 2012-02 | approval | none |
| resale_2012_2014.csv | 52,203 | 2012-03 to 2014-12 | registration | none |
| resale_2015_2016.csv | 37,153 | 2015-01 to 2016-12 | registration | whole years: `70` |
| resale_2017_onwards.csv | 247,694 | 2017-01 to 2026-12 | registration | `61 years 04 months` |

Total 993,897. The September 2026 release had 986,090, and only the last file differs.

The publisher documents the change from approval to registration date on the collection
page. The two dates cannot be converted into each other, so each row keeps a
`date_basis`. A trend that crosses March 2012 has a small break in it.

### September 2026 files (sha256)

The data stays out of git, so the hashes are kept here.

    2e064923f41cc96536db04c978901695aa0191022829895cf4ce177e42afad57  resale_1990_1999.csv
    5f6a72bd7b9120281863beb1fc4c89aa5f4923f00b0f6c52494c4347363f2c36  resale_2000_2012.csv
    6a16e2dc78f70048ec1a522b59a9727581c36e45e02022641c53e755a7657c72  resale_2012_2014.csv
    4ff7ce4a4f642fb384d2b75a42e75b0477e50005f4aaa9989591a7a92507d185  resale_2015_2016.csv
    88d0d51d849f0258a3b2132c6275ccb2582f09bbc5b383ab6060835ecd1e6cef  resale_2017_onwards.csv

## Loading

- Every raw column is text. A bad value becomes a row to look at, not a failed load.
- A row is identified by its file and its position in that file. There are 1,931 rows
  that repeat another row exactly. They are published records, so they stay.
- No value in the real data has failed a check so far.

## Cleaning

- **Flat models.** 13 of 21 are written two ways, such as `MODEL A` (70,381 rows, 1990
  to 1999 only) and `Model A` (221,121 rows, from 2000). The spellings never meet in one
  file, so making them all upper case is safe.
- **Flat types.** `MULTI GENERATION` (279 rows, to 1999) and `MULTI-GENERATION` (281
  rows, from 2000) are at the same 8 addresses, so they are one type. That leaves 7.
- **Storey bands.** 6,838 rows from March to May 2012 use 5-storey bands. They are kept
  as they are. The regressions treat each band as its own category.

## Remaining lease

`99 - (sale year - lease year)`, for every sale. HDB's own figure covers only 28.7% of
rows and has two formats.

Compared with HDB's figure:

- 2015-16 file, whole years: 20 rows are 1 below, 19,070 equal, 18,063 are 1 above.
- 2017 file, months: the largest gap is 14 months. 135 rows are 13 or 14 months off, and
  133 of those are January sales. The likely cause is the gap between applying for and
  registering a sale. That is not proven.
- The build stops if a gap is wider than 1 year (2015-16) or 14 months (2017 on).

51 sales are dated before their building's lease year, so the figure is 100 or 101. The
cause is unknown. They are kept.

## Three buildings with two lease years

| Address | Evidence | Decision |
|---|---|---|
| 21 Teban Gdns Rd | 1978 in 54 sales up to 1999-10. 2013 in 79 sales from 2016-08. No sales for 17 years between. | Rebuilt. Two rows, split at 2013-01-01, inside the gap. |
| 37 Teban Gdns Rd | 1966 in 21 sales. 1981 in one, 2025-01, whose remaining lease (40 years 01 month) implies 1966. | Typo. One row, 1966. |
| 114 Jurong East St 13 | 1981 in 10 sales up to 2014-10. 1982 in 3 sales from 2015-04, all matching the published lease. | Corrected by HDB. One row, 1982. A majority vote would be wrong. |

Three cases are few enough to decide by hand. The rules are in `conf/building_rules.csv`.
A fourth case stops the build until someone looks at it.

This is a date-effective building lookup. It is not a Type 2 slowly changing dimension,
because nothing detects a change and closes the old row by itself.

## Publishing

- **One transaction.** The new schema, the checks, the switch and the clean-up are one
  transaction, so a crash at any point leaves the old release alone.
- **Views are dropped and made again.** `CREATE OR REPLACE VIEW` fails when a table gains
  a column in the middle.
- **No `CASCADE`.** If someone builds a view on top of `hdb_live`, publishing stops with
  an error and their view survives.
- **Same input.** The file hashes, the SQL, the rules and the loader are hashed together.
  If nothing changed, nothing is built.
- **The 30% price limit.** From 1990 to 2026 the largest rise in the monthly median price
  per sqm was 24.5% (May 1993), the next was 8.6%, and the largest fall was 4.5%. The
  limit sits just above the largest.
- **The town price limit.** Each town's month is compared with its previous 12 months. The
  limit is twice, or half. With at least 3 sales, the furthest real moves were 1.88 times
  (Bukit Timah, May 1993) and 0.70 times. With 1 or 2 sales a single flat sets the
  median, and one real sale reached 0.501 times, almost at the limit. A minimum of 3 still
  covers 99.8% of sales. In quiet months Bukit Timah has fewer than 3 and is not checked.
- **Old data.** The newest file must reach the month before the download, or later. This
  needs no earlier release, so it works on a first build. `--accept` can allow it.
- **What is kept.** The newest build of each of the last 2 different downloads. A download
  is identified by the hash of its files, so rebuilding December after a code change does
  not push out September.

## Sales removed between September and December 2026

12 rows were removed. Of these, 2 have an added row with the same block, street, storey
band, floor area, flat model and price: 556 Woodlands Dr 53 (July to December) and 138 Lor
Ah Soo (August to November). Another 2 match on all but the price: 19 Balam Rd (318,888 to
310,000) and 216 Bishan St 23 (1,148,000 to 1,188,000).

Of the 8 with no match, one has a near match: 182A Woodlands St 13 has an October sale with
the same storey band and area, but a different flat model (`2-room`) and price.

A match can be chance, because a block has many similar flats. In a sample of 5,000 sales
since August 2025 that did not change, 10% had an added row with the same flat details, and
0.4% had one with the same price as well. So a match on price is strong evidence, and a
match without it is weak.

## Lease start month

From 2017 on, start = sale month - (99 years - published remaining lease). The most
common month per building is the estimate. 9,785 of 10,047 building rows have one. For
516 of them the estimate falls in the year after the published lease year.

A sale is flagged as odd when it is more than 3 months from its building's estimate.
Counts fall from 38,975 sales at +1 month to 212 at +3 and 52 at +4, then stay level.
That flags 250 of 247,694 sales.

The holdout test hides one sale in five and predicts it from the others. Its average error,
0.5 months, says how well sales in one building agree. It cannot say how close the estimate
is to the true start, which is not published. The estimate is probably a little late, because
sales are dated by registration and the remaining lease seems to be set earlier, at
application. That cause is likely, not proven.

## Regression

- Standard errors are clustered by building, with no small-sample correction. With the
  correction, the error for Central Area rises from 0.56 to 0.62. None of the
  24 towns changes between clear and unclear.
- The 2017 comparison uses towns with at least 300 sales in each period. An earlier
  version also needed R² above 0.25 and reported 11 of 12 towns. That filter is gone.
- Medians by period use the 23 towns measured in all three: 0.71, 0.47 and 0.91. Central
  Area has enough sales only in 2018-21, so it is left out.
- The 2009-12 period crosses the March 2012 date change, so the placebo is not perfect.
