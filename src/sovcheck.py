"""Core logic: normalize BBLs, compare a submitted building record to the PLUTO tax lot record.

A "submitted record" is anything an owner or broker reports about a building
(a statement of values row, or here the owner-filed LL84 benchmarking row).
"""
import re

import pandas as pd

BORO_CODE = {"MN": "1", "BX": "2", "BK": "3", "QN": "4", "SI": "5"}


def norm_bbl(raw):
    """Return a 10 digit BBL string, or None if the cell is not exactly one BBL.

    Accepts '1009970029', '4-00205-0015', '1009970029.00000000'.
    Cells holding several BBLs ('a;b', 'a, b') return None.
    """
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return None
    s = str(raw).strip()
    if re.search(r"[;,/&]| and ", s):
        return None
    s = re.sub(r"\.0+$", "", s)
    m = re.fullmatch(r"([1-5])-?(\d{1,5})-?(\d{1,4})", s)
    if m and "-" in s:
        return f"{m.group(1)}{int(m.group(2)):05d}{int(m.group(3)):04d}"
    if re.fullmatch(r"[1-5]\d{9}", s):
        return s
    return None


def is_condo_billing_lot(bbl):
    """Condo billing lots are lots 7501 to 7599. Their PLUTO area covers the whole condo."""
    lot = int(bbl[-4:])
    return 7501 <= lot <= 7599


def pct_gap(submitted, record):
    """Signed gap of the submitted value vs the record, as a fraction of the record."""
    if record is None or record <= 0 or submitted is None or submitted <= 0:
        return None
    return (submitted - record) / record


def check_row(submitted_sqft, submitted_year, pluto_row, sqft_tol=0.25, year_tol=5):
    """Flags for one building. pluto_row is a dict with bldgarea, yearbuilt, pfirm15_flag."""
    flags = []
    gap = pct_gap(submitted_sqft, pluto_row.get("bldgarea"))
    if gap is not None and abs(gap) > sqft_tol:
        flags.append("sqft_gap")
    yb = pluto_row.get("yearbuilt") or 0
    if submitted_year and yb > 0 and abs(submitted_year - yb) > year_tol:
        flags.append("year_gap")
    if str(pluto_row.get("pfirm15_flag") or "").strip() == "1":
        flags.append("flood_zone_2015_pfirm")
    return {"sqft_gap_pct": None if gap is None else round(gap * 100, 1),
            "year_diff": (submitted_year - yb) if (submitted_year and yb > 0) else None,
            "flags": flags}
