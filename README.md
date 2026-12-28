# HDB resale prices and remaining lease

A pipeline that downloads every published HDB resale sale since 1990, checks it,
and loads it into Postgres. It then asks one question: **inside a single town, how
much more do buyers pay for a flat with one more year of lease left?**

The numbers below come from the release downloaded on 28 December 2026:
**993,897 sales**, January 1990 to December 2026.

## The finding

![Effect of one more lease year, by town](docs/results/lease_by_town.png)

In **21 of 24 towns**, 4-room flats with more lease left clearly sold for more. One
more year goes with about 0.5% to 1.2% more per square metre.

| Town | % per lease year | 95% range | Without flat model |
|---|---:|---:|---:|
| Toa Payoh (highest) | +1.24 | 1.08 to 1.41 | +1.43 |
| Clementi | +1.08 | 0.85 to 1.31 | +1.34 |
| Tampines | +0.47 | 0.39 to 0.54 | +0.71 |
| Central Area | -0.27 | -1.36 to 0.82 | +1.40 |
| Bishan | -0.54 | -0.87 to -0.22 | +1.29 |
| Serangoon (lowest) | -1.21 | -1.83 to -0.59 | -0.57 |

All 24 towns are in [lease_by_town.csv](docs/results/lease_by_town.csv).

**How it is measured.** 4-room flats, January 2020 to November 2026, every town with
at least 500 sales. The price per sqm is compared between flats sold in the same
month, on the same storey band, with the same flat model, after allowing for floor area.
Error bars treat each building as one group, because flats in one building are alike.

**Read the last column.** Flat model is closely tied to a building's age, so
controlling for it also removes some of the lease effect. Central Area and Bishan
change sign depending on that one choice. For those two towns the data does not give
a firm answer.

### Did 2017 change anything?

In March 2017 the government reminded buyers that flats return to the state when the
lease ends. I compared the lease effect before and after, then ran the same test on
two earlier periods as a placebo.

| Test | Stronger later | Clearly stronger | Clearly weaker | Median change |
|---|---:|---:|---:|---:|
| 2013-16 to 2018-21 | 15 of 23 towns | 10 | 1 | +0.13 points |
| Placebo: 2009-12 to 2013-16 | 8 of 23 towns | 1 | 6 | -0.19 points |

The effect did grow in most towns after 2017, and the placebo did not show the same
growth. That fits the 2017 story but does not prove it: the 2019 CPF rule change and
the 2020 price boom fall in the same window.

## Run it

You need Docker, Python 3.12 or newer, and `make`.

```bash
git clone https://github.com/ash161008/hdb-resale-pipeline.git
cd hdb-resale-pipeline
cp .env.example .env      # then open .env and set PGPASSWORD
make all
```

`make all` downloads the data, builds and checks it, and writes the results to
`docs/results/`. It takes a few minutes and about 1 GB of disk. HDB updates the
data every month, so your numbers will be slightly newer than these.

| Command | What it does |
|---|---|
| `make up` | start Postgres on port 5434 |
| `make test` | run all tests on a small fake dataset |
| `make all` | download, build, check, analyse |
| `make report` | show what HDB changed between your last two releases |
| `docker compose down --volumes` | remove the database again |

If `python3` is an older version, use `make all PYTHON=python3.12`.

## How it works

```mermaid
flowchart TD
    A[5 CSV files from data.gov.sg] --> B[Save with a manifest: hash, rows, months]
    B --> C{Columns as expected?}
    C -- no --> X[Stop. The old release stays live]
    C -- yes --> D[Load as text into a new schema]
    D --> E{Every value readable?}
    E -- no --> F[Save file, row and reason] --> X
    E -- yes --> G[Clean values, apply building rules]
    G --> H[Fact table and 6 dimensions]
    H --> I{All checks pass?}
    I -- no --> X
    I -- yes --> J[Switch the hdb_live views in one transaction]
    J --> K[Analysis and chart]
```

Query the data through the `hdb_live` views, for example `hdb_live.fact_resale`.

## Design choices

- **Raw data is loaded as text.** One bad value cannot stop the load. It is found
  afterwards and reported with its file, row and reason.
- **Each release gets its own schema.** The live views move only when every check has
  passed, in one transaction. A failed build leaves the old release as it was.
- **Every fact is checked against the raw text**: price, area, town, block, flat type,
  model, storey, month, date basis and lease.
- **A new release is compared with the last one.** Fewer rows, a missing month or an
  earlier end stops it. So does a monthly median price that moves more than 30%. The
  biggest real move in 444 months was 24.5%, in May 1993.
- **Real changes can be accepted** with `make build ARGS='--accept "reason"'`. The
  reason is stored. Bad values and building conflicts can never be accepted this way.
- **Buildings use a date-effective lookup.** Rules and their evidence are in
  [building_rules.csv](conf/building_rules.csv). An unknown conflict stops the build.

More detail is in [docs/decisions.md](docs/decisions.md).

## What HDB changed without saying so

`make report` compares two releases and counts identical rows properly. Between my
downloads of 6 September and 28 December 2026:

| | Rows added | Rows removed |
|---|---:|---:|
| New months (October to December 2026) | 6,002 | 0 |
| September 2026, which was still filling | 1,817 | 1 |
| Edits to older months | 0 | 11 |

So 12 published sales quietly disappeared, from as far back as August 2025. A
pipeline that only added new months would still be counting them.

## Problems found in the data

- **Three addresses had two lease years, for three different reasons.**
  - *21 Teban Gardens Rd* was rebuilt. Sales say 1978 until 1999, then nothing for 17
    years, then 2013. It is two buildings at one address.
  - *37 Teban Gardens Rd* has a typo. One sale in January 2025 says 1981. The other 21
    say 1966, and that sale's own remaining lease also points to 1966.
  - *114 Jurong East St 13* was corrected. It says 1981 until 2014 and 1982 after. A
    majority vote would pick 1981, which is wrong.
- **Remaining lease has two formats** (`70` and `61 years 04 months`) and is missing
  from 71% of rows. I work it out from the lease year instead. It agrees with HDB to
  within a year, except for 135 rows that are 13 to 14 months off. The likely cause is
  the gap between applying for and registering a sale. I have not proved that.
- **The meaning of the date changes in March 2012**, from approval to registration.
  data.gov.sg documents this. Each row records which one applies.
- **13 of 21 flat models, and one flat type, are spelled two ways.** They are merged
  in the clean layer only, which leaves 7 flat types.
- **6,838 sales from March to May 2012 use 5-storey bands** instead of 3-storey ones.
- **1,931 rows are exact repeats of another row.** They are published records, so
  they are kept.
- **51 sales happened before their building's lease year**, so their lease shows as
  100 or 101 years. They are from 1991 to 2011 and do not touch the finding.

### Estimating the lease start month

HDB publishes only the year a lease began. Since 2017 it also publishes the lease left
in months, so each sale points back to a start month. I take the most common month in
each building. To test it, I hid one sale in five and predicted it from the rest:

| 49,519 hidden sales | Exact | Within 1 month | Average error |
|---|---:|---:|---:|
| Estimated start month | 52.4% | 98.0% | 0.5 months |
| Whole-year lease figure | 7.8% | 23.2% | 4.0 months |

37 Teban Gardens Rd comes out as November 1966, and its January 2025 sale is flagged
as odd. The estimate has its own column and does not replace the main lease figure.

## What I got wrong first

My first version put all towns together and got a U-shaped curve, where flats with the
least lease looked almost as expensive as new ones. These are 4-room flats sold in 2016:

| Lease left | 50s | 60s | 70s | 80s | 90s |
|---|---:|---:|---:|---:|---:|
| Average S$ per sqm | 5,369 | 4,453 | 3,960 | 4,485 | 5,624 |

That was location, not lease: many of the oldest flats are in central towns.

My second version compared flats inside each town but controlled for nothing else. It
also hid 10 towns whose fit was poor, using an R² cut-off, and I wrongly wrote that their
lease range was too narrow. Central Area came top of that chart. With controls, it has
no clear effect at all. The chart above now shows every town.

## Limits

- **Lease and building age cannot be separated.** A flat with 50 years left is in a
  49-year-old building. These numbers are the two effects together.
- **Location inside a town is not controlled.** Distance to an MRT station, a view or
  a good school may explain part of the result.
- **This shows what goes together, not what causes what.**
- **Central Area has only 37 buildings**, so its true uncertainty is probably a little
  wider than its error bar.
- **The price check catches big mistakes only.** A month that is 10% too high would pass.
- The current month is always incomplete, so the analysis stops at the month before the
  download.

None of this is property advice.

## Data and licence

Source: [HDB Resale Flat Prices](https://data.gov.sg/collections/189/view), data.gov.sg,
accessed 6 September and 28 December 2026. The five dataset ids are in
[sources.json](conf/sources.json).

Contains information from these datasets, made available under the terms of the
[Singapore Open Data Licence version 1.0](https://data.gov.sg/open-data-licence). This
project has no official status and is not endorsed by HDB or any Singapore government
agency.

The code is under the [MIT licence](LICENSE). That covers the code only and gives no
rights over the data. These are records of real sales. They carry no flat number, and
this project does not try to identify anyone.
