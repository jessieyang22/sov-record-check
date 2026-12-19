# sov-record-check

How often do two public records for the same New York City building disagree on square footage and year built? And a small tool that checks a statement of values (SOV) against the city's tax lot record before a commercial property quote goes out.

## Why this exists

[Qlo](https://www.ycombinator.com/companies/qlo) (YC Summer 2026, New York City) builds an AI underwriting workbench for commercial insurance carriers, MGAs, and program administrators. Its agents handle submission intake, rating, quoting, binding, issuance, renewals, and bordereaux for each line of business, alongside the carrier's existing system of record ([YC page](https://www.ycombinator.com/companies/qlo), [getqlo.com](https://getqlo.com)).

For commercial property, two inputs on almost every submission are building square footage and year built. Square footage drives the insured value. Year built drives roof, wiring, plumbing, and code assumptions. Those numbers come from whoever filled out the SOV. A public record check at intake is one way an intake agent could catch a bad row before rating.

Broker SOVs are not public. So this repo uses the closest public stand-in. NYC Local Law 84 requires owners of large buildings to file energy benchmarking every year, and the filing includes the owner's own gross floor area and year built. The city's PLUTO tax lot file has the same two fields from city records. Comparing them shows how often an owner-supplied number and the public record disagree for the same building.

## What I built

- `src/fetch.sh` pulls both tables from NYC Open Data (no key, no login).
- `src/analyze.py` normalizes BBLs (borough, block, lot) and joins the records. It writes the aggregate results to `results/`.
- `src/sovcheck.py` and `src/check_sov.py` make up the tool. Give it an SOV CSV with `bbl`, `sqft`, and `year_built`. It returns the city's numbers next to yours, the gap, and flags. Square footage is flagged when it is more than 25% off, year built when it is more than 5 years off. It also flags lots in the 2015 preliminary FEMA flood zone, condo billing lots, and lots with more than one building.
- `tests/` has logic tests plus a check that every headline number in this README matches `results/summary.json` and the CSVs.

## Results

Data is LL84 report year 2025 (calendar year 2024 energy data) and PLUTO version 26v3. I kept only standalone, existing, single-building properties with exactly one BBL, dropped condo billing lots, and required PLUTO to show one building on the lot. That leaves 18,468 buildings.

**Square footage.** Across 18,404 buildings with both values, the two records match within half a percent for 43.9%. They differ by more than 10% for 24.7%, by more than 25% for 7.4%, and by more than 50% for 2.4%. When the gap is over 25%, the owner's figure is the higher one 82.8% of the time. In total the owners report 1703.8 million square feet against 1637.7 million in the city record.

| Gap between owner and city square footage | Buildings | Share |
|---|---|---|
| under 5% | 10,679 | 58.0% |
| 5 to 10% | 2,997 | 16.3% |
| 10 to 25% | 3,351 | 18.2% |
| 25 to 50% | 928 | 5.0% |
| 50 to 100% | 319 | 1.7% |
| over 100% | 130 | 0.7% |

**Year built.** Across 18,394 buildings, the years match exactly for 78.1%. They differ by more than 5 years for 9.9% and by more than 20 years for 5.9%. Where they differ by more than 5 years, the owner reports the newer year 69.0% of the time, and the city year is a round decade (like 1920) in 22.8% of those cases.

**Combined.** 16.3% of the 18,392 buildings with both fields would trip at least one flag (square footage off by more than 25% or year built off by more than 5 years). For the 3,793 business-use buildings (offices, hotels, warehouses, retail, and similar types listed in `COMMERCIAL` in `src/analyze.py`), the rate is 23.5%. That's 10.4% on square footage and 14.8% on year built. Multifamily housing has the lowest gaps, with a median square footage gap of 0.0%, which suggests many filers start from the city's own figure.

**Flood.** 1,147 of the 18,468 buildings (6.2%) sit on lots in the 2015 preliminary FEMA flood map. PLUTO returns it from the same BBL lookup.

| Property type (300+ buildings) | Buildings | Sqft gap over 25% | Median sqft gap | Year off by 5+ |
|---|---|---|---|---|
| Multifamily Housing | 12,286 | 2.6% | 0.0% | 7.9% |
| Office | 1,538 | 7.6% | 6.4% | 14.2% |
| K-12 School | 1,127 | 35.4% | 18.2% | 13.2% |
| Hotel | 441 | 6.1% | 4.1% | 13.6% |
| Non-Refrigerated Warehouse | 324 | 9.9% | 1.4% | 14.2% |

What this means for intake. For about one in four business-use buildings here, an owner-supplied record and the city record disagree by enough to change a rate or an insured value. Neither record is automatically right. The city's year built is sometimes a rounded estimate. LL84 floor area can leave out or add parking, mechanical space, or a connected annex. So the tool puts both numbers in front of the underwriter and leaves the SOV as submitted.

## How to run

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./src/fetch.sh                      # about 900k rows, a minute or two
.venv/bin/python src/analyze.py     # writes results/
.venv/bin/python src/check_sov.py my_sov.csv flagged.csv
.venv/bin/python -m pytest -q       # logic tests + README numbers check
```

## Limits

- LL84 is not an SOV. It covers only large NYC buildings (generally over 25,000 square feet) and its floor area follows ENERGY STAR rules, which can differ from how a broker measures. Treat the gap rates as a rough guide to what intake sees, not a measured SOV error rate.
- PLUTO building area comes from Department of Finance records and can lag renovations and additions.
- Only single-building, single-lot properties are compared. Campuses, multi-lot properties, and condos are left out, and those are probably where the records disagree most.
- NYC only. Other cities have different public records, and some have none.
- Per-building results are written to `output/`, which is not committed. The repo lists no individual buildings.

## Data and license

Both datasets are from [NYC Open Data](https://opendata.cityofnewyork.us/) and used under the [NYC Open Data Terms of Use](https://www.nyc.gov/home/terms-of-use.page). LL84 benchmarking is dataset `5zyy-y8am`. PLUTO is dataset `64uk-42ks`. Raw pulls are not committed. Run `src/fetch.sh` to get them. Code is MIT licensed.

Not affiliated with Qlo.
