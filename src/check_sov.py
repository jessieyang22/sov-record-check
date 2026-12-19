"""Check a statement of values (SOV) against the NYC PLUTO tax lot record.

Usage: python src/check_sov.py my_sov.csv [out.csv]
Input columns: bbl, sqft, year_built (other columns are passed through).
Needs data/raw/pluto.csv (run src/fetch.sh first).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sovcheck import check_row, is_condo_billing_lot, norm_bbl  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def load_pluto(path=ROOT / "data" / "raw" / "pluto.csv"):
    pl = pd.read_csv(path, dtype=str)
    pl["bbl"] = pl.bbl.map(norm_bbl)
    for c in ["bldgarea", "yearbuilt", "numbldgs"]:
        pl[c] = pd.to_numeric(pl[c], errors="coerce")
    return pl.dropna(subset=["bbl"]).drop_duplicates("bbl").set_index("bbl")


def check_sov(sov, pluto):
    out = []
    for _, r in sov.iterrows():
        bbl = norm_bbl(r.get("bbl"))
        row = dict(r)
        if bbl is None or bbl not in pluto.index:
            row.update(status="no_single_bbl_match", flags="")
        else:
            p = pluto.loc[bbl]
            res = check_row(pd.to_numeric(r.get("sqft"), errors="coerce"),
                            pd.to_numeric(r.get("year_built"), errors="coerce"), p.to_dict())
            notes = []
            if is_condo_billing_lot(bbl):
                notes.append("condo_billing_lot")
            if p.numbldgs and p.numbldgs > 1:
                notes.append("multi_building_lot")
            row.update(status="checked", city_sqft=p.bldgarea, city_year_built=p.yearbuilt,
                       city_bldgclass=p.bldgclass, sqft_gap_pct=res["sqft_gap_pct"],
                       year_diff=res["year_diff"], flags=";".join(res["flags"] + notes))
        out.append(row)
    return pd.DataFrame(out)


if __name__ == "__main__":
    sov = pd.read_csv(sys.argv[1], dtype=str)
    res = check_sov(sov, load_pluto())
    if len(sys.argv) > 2:
        res.to_csv(sys.argv[2], index=False)
    print(res.to_string(index=False))
