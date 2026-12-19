"""How often do owner-filed building facts (NYC LL84 benchmarking) disagree with the
city tax lot record (PLUTO)? Writes aggregates to results/. Per-building output goes
to output/ (gitignored) so the public repo never lists individual buildings."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sovcheck import is_condo_billing_lot, norm_bbl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RES = ROOT / "results"
OUT = ROOT / "output"


# Business-use property types (LL84 / ENERGY STAR names). Leaves out housing,
# schools, worship, care, and other institutional uses.
COMMERCIAL = [
    "Office", "Medical Office", "Bank Branch", "Financial Office", "Hotel",
    "Retail Store", "Strip Mall", "Enclosed Mall", "Supermarket/Grocery Store",
    "Food Sales", "Food Service", "Restaurant", "Wholesale Club/Supercenter",
    "Mixed Use Property", "Non-Refrigerated Warehouse", "Refrigerated Warehouse",
    "Distribution Center", "Self-Storage Facility", "Manufacturing/Industrial Plant",
    "Parking", "Vehicle Repair Services", "Automobile Dealership", "Laboratory",
    "Data Center", "Fitness Center/Health Club/Gym", "Movie Theater",
    "Personal Services (Health/Beauty, Dry Cleaning, etc)", "Repair Services (Vehicle, Shoe, Locksmith, etc)",
]


def r1(x):
    return round(float(x), 1)


def share(mask):
    return r1(100 * mask.mean())


def main():
    RES.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    ll = pd.read_csv(RAW / "ll84_2025.csv", dtype=str)
    pl = pd.read_csv(RAW / "pluto.csv", dtype=str)
    funnel = {"ll84_rows": len(ll)}

    ll = ll[ll.construction_status == "Existing"]
    ll = ll[ll.parent_property_id == "Not Applicable: Standalone Property"]
    funnel["standalone_existing"] = len(ll)
    ll = ll[ll.number_of_buildings == "1"]
    funnel["one_building"] = len(ll)
    ll = ll.assign(bbl=ll.nyc_borough_block_and_lot.map(norm_bbl))
    ll = ll[ll.bbl.notna()]
    funnel["one_bbl"] = len(ll)
    ll = ll[~ll.bbl.duplicated(keep=False)]
    funnel["bbl_unique"] = len(ll)
    ll = ll[~ll.bbl.map(is_condo_billing_lot)]
    funnel["not_condo_billing_lot"] = len(ll)

    pl = pl.assign(bbl=pl.bbl.map(norm_bbl))
    pl = pl[pl.bbl.notna()].drop_duplicates("bbl")
    for c in ["bldgarea", "yearbuilt", "numbldgs", "numfloors"]:
        pl[c] = pd.to_numeric(pl[c], errors="coerce")
    pluto_version = pl.version.dropna().mode().iloc[0]

    m = ll.merge(pl, on="bbl", how="inner", suffixes=("", "_pl"))
    funnel["matched_pluto"] = len(m)
    m = m[m.numbldgs == 1]
    funnel["pluto_one_building"] = len(m)

    m["sub_sqft"] = pd.to_numeric(m.property_gfa_self_reported, errors="coerce")
    m["sub_year"] = pd.to_numeric(m.year_built, errors="coerce")
    a = m[(m.sub_sqft > 0) & (m.bldgarea > 0)].copy()
    funnel["sqft_comparable"] = len(a)
    a["gap"] = (a.sub_sqft - a.bldgarea) / a.bldgarea
    a["absgap"] = a.gap.abs()

    y = m[(m.sub_year > 1700) & (m.yearbuilt > 1700)].copy()
    funnel["year_comparable"] = len(y)
    y["ydiff"] = y.sub_year - y.yearbuilt

    either = m[(m.sub_sqft > 0) & (m.bldgarea > 0) & (m.sub_year > 1700) & (m.yearbuilt > 1700)].copy()
    either["gap"] = (either.sub_sqft - either.bldgarea) / either.bldgarea
    any_flag = (either.gap.abs() > 0.25) | ((either.sub_year - either.yearbuilt).abs() > 5)

    com = either.primary_property_type.isin(COMMERCIAL)
    ec = either[com]
    com_flag = (ec.gap.abs() > 0.25) | ((ec.sub_year - ec.yearbuilt).abs() > 5)

    flood = m[m.pfirm15_flag.fillna("").str.strip() == "1"]

    s = {
        "ll84_report_year": 2025,
        "ll84_data_year": 2024,
        "pluto_version": pluto_version,
        "funnel": funnel,
        "buildings": funnel["pluto_one_building"],
        "sqft_n": len(a),
        "sqft_exact_share": share(a.absgap < 0.005),
        "sqft_gap_over_10": share(a.absgap > 0.10),
        "sqft_gap_over_25": share(a.absgap > 0.25),
        "sqft_gap_over_50": share(a.absgap > 0.50),
        "sqft_gap_median_abs": r1(100 * a.absgap.median()),
        "sqft_over25_owner_higher_share": share(a[a.absgap > 0.25].gap > 0),
        "sqft_total_owner_m": r1(a.sub_sqft.sum() / 1e6),
        "sqft_total_city_m": r1(a.bldgarea.sum() / 1e6),
        "year_n": len(y),
        "year_exact_share": share(y.ydiff == 0),
        "year_diff_over_5": share(y.ydiff.abs() > 5),
        "year_diff_over_20": share(y.ydiff.abs() > 20),
        "year_over5_owner_newer_share": share(y[y.ydiff.abs() > 5].ydiff > 0),
        "both_n": len(either),
        "any_flag_share": share(any_flag),
        "commercial_n": len(ec),
        "commercial_any_flag_share": share(com_flag),
        "commercial_sqft_gap_over_25": share(ec.gap.abs() > 0.25),
        "commercial_year_diff_over_5": share((ec.sub_year - ec.yearbuilt).abs() > 5),
        "flood_n": len(flood),
        "flood_share": share(m.pfirm15_flag.fillna("").str.strip() == "1"),
    }
    # Year built often snaps to a round decade in one record and not the other.
    yo = y[y.ydiff.abs() > 5]
    s["year_over5_city_round_decade_share"] = share(yo.yearbuilt % 10 == 0)

    rows = []
    for t, g in a.groupby("primary_property_type"):
        if len(g) < 300:
            continue
        yy = y[y.primary_property_type == t]
        rows.append({"property_type": t, "buildings": len(g),
                     "sqft_gap_over_25_pct": share(g.absgap > 0.25),
                     "sqft_gap_median_abs_pct": r1(100 * g.absgap.median()),
                     "year_diff_over_5_pct": share(yy.ydiff.abs() > 5)})
    bt = pd.DataFrame(rows).sort_values("buildings", ascending=False)
    bt.to_csv(RES / "by_property_type.csv", index=False)

    bands = [0, 0.05, 0.10, 0.25, 0.50, 1.0, float("inf")]
    labels = ["under 5%", "5 to 10%", "10 to 25%", "25 to 50%", "50 to 100%", "over 100%"]
    a["band"] = pd.cut(a.absgap, bands, labels=labels, right=False)
    dist = a.band.value_counts().reindex(labels).rename_axis("sqft_gap_band").reset_index(name="buildings")
    dist["share_pct"] = (100 * dist.buildings / len(a)).round(1)
    dist.to_csv(RES / "sqft_gap_distribution.csv", index=False)

    (RES / "summary.json").write_text(json.dumps(s, indent=2) + "\n")
    # Per-building detail stays local (gitignored).
    a[["bbl", "primary_property_type", "sub_sqft", "bldgarea", "gap", "sub_year", "yearbuilt",
       "bldgclass", "pfirm15_flag"]].to_csv(OUT / "per_building.csv", index=False)
    print(json.dumps(s, indent=2))
    print(bt.to_string(index=False))
    print(dist.to_string(index=False))


if __name__ == "__main__":
    main()
