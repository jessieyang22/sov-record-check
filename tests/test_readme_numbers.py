"""Fails if any headline number in README.md disagrees with the results files
that src/analyze.py wrote."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text()
S = json.loads((ROOT / "results" / "summary.json").read_text())


def n(x):
    return f"{int(x):,}"


EXPECTED = {
    "versions": f"LL84 report year {S['ll84_report_year']} (calendar year {S['ll84_data_year']} energy data) and PLUTO version {S['pluto_version']}",
    "buildings": f"That leaves {n(S['buildings'])} buildings",
    "sqft": (f"Across {n(S['sqft_n'])} buildings with both values, the two records match within half a percent for "
             f"{S['sqft_exact_share']}%. They differ by more than 10% for {S['sqft_gap_over_10']}%, by more than 25% for "
             f"{S['sqft_gap_over_25']}%, and by more than 50% for {S['sqft_gap_over_50']}%"),
    "owner_higher": f"owner's figure is the higher one {S['sqft_over25_owner_higher_share']}% of the time",
    "totals": f"owners report {S['sqft_total_owner_m']} million square feet against {S['sqft_total_city_m']} million",
    "year": (f"Across {n(S['year_n'])} buildings, the years match exactly for {S['year_exact_share']}%. They differ by more "
             f"than 5 years for {S['year_diff_over_5']}% and by more than 20 years for {S['year_diff_over_20']}%"),
    "year_newer": f"newer year {S['year_over5_owner_newer_share']}% of the time",
    "round": f"round decade (like 1920) in {S['year_over5_city_round_decade_share']}%",
    "combined": f"{S['any_flag_share']}% of the {n(S['both_n'])} buildings with both fields",
    "commercial": (f"For the {n(S['commercial_n'])} business-use buildings (offices, hotels, warehouses, retail, and similar types listed in `COMMERCIAL` in `src/analyze.py`), the rate is "
                   f"{S['commercial_any_flag_share']}%. That's {S['commercial_sqft_gap_over_25']}% on square footage and "
                   f"{S['commercial_year_diff_over_5']}% on year built"),
    "flood": f"{n(S['flood_n'])} of the {n(S['buildings'])} buildings ({S['flood_share']}%)",
}


def test_headline_numbers_match_summary():
    missing = {k: v for k, v in EXPECTED.items() if v not in README}
    assert not missing, f"README out of date: {missing}"


def test_funnel_consistent():
    f = S["funnel"]
    assert f["pluto_one_building"] == S["buildings"]
    assert S["sqft_n"] <= S["buildings"] and S["year_n"] <= S["buildings"]


def test_distribution_table_matches_csv():
    with open(ROOT / "results" / "sqft_gap_distribution.csv") as fh:
        rows = list(csv.DictReader(fh))
    assert sum(int(r["buildings"]) for r in rows) == S["sqft_n"]
    for r in rows:
        row = f"| {r['sqft_gap_band']} | {n(r['buildings'])} | {r['share_pct']}% |"
        assert row in README, f"missing or wrong row: {row}"


def test_property_type_table_matches_csv():
    with open(ROOT / "results" / "by_property_type.csv") as fh:
        for r in csv.DictReader(fh):
            row = (f"| {r['property_type']} | {n(r['buildings'])} | {r['sqft_gap_over_25_pct']}% | "
                   f"{r['sqft_gap_median_abs_pct']}% | {r['year_diff_over_5_pct']}% |")
            assert row in README, f"missing or wrong row: {row}"
