import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from check_sov import check_sov  # noqa: E402
from sovcheck import check_row, is_condo_billing_lot, norm_bbl, pct_gap  # noqa: E402


def test_norm_bbl_formats():
    assert norm_bbl("1009970029") == "1009970029"
    assert norm_bbl("4-00205-0015") == "4002050015"
    assert norm_bbl("1000120001.00000000") == "1000120001"
    assert norm_bbl("2023430014;2023460029") is None
    assert norm_bbl("1009970029, 1009970030") is None
    assert norm_bbl("") is None
    assert norm_bbl(None) is None
    assert norm_bbl("6009970029") is None


def test_condo_billing_lot():
    assert is_condo_billing_lot("1013387501")
    assert is_condo_billing_lot("1013387599")
    assert not is_condo_billing_lot("1013387600")
    assert not is_condo_billing_lot("1013380001")


def test_pct_gap():
    assert pct_gap(125, 100) == 0.25
    assert pct_gap(100, 0) is None
    assert pct_gap(None, 100) is None


def test_check_row_flags():
    p = {"bldgarea": 100000, "yearbuilt": 1950, "pfirm15_flag": "1"}
    r = check_row(130000, 1950, p)
    assert r["flags"] == ["sqft_gap", "flood_zone_2015_pfirm"]
    assert r["sqft_gap_pct"] == 30.0
    r = check_row(110000, 1962, {"bldgarea": 100000, "yearbuilt": 1950})
    assert r["flags"] == ["year_gap"] and r["year_diff"] == 12
    assert check_row(100000, 1953, {"bldgarea": 100000, "yearbuilt": 1950})["flags"] == []


def test_check_sov_end_to_end():
    pluto = pd.DataFrame([
        {"bbl": "1000010001", "bldgarea": 50000, "yearbuilt": 1920, "numbldgs": 1, "bldgclass": "O4", "pfirm15_flag": None},
        {"bbl": "1000017501", "bldgarea": 90000, "yearbuilt": 2005, "numbldgs": 1, "bldgclass": "RM", "pfirm15_flag": "1"},
    ]).set_index("bbl")
    sov = pd.DataFrame([
        {"loc": "A", "bbl": "1-00001-0001", "sqft": "80000", "year_built": "1920"},
        {"loc": "B", "bbl": "1000017501", "sqft": "90000", "year_built": "2005"},
        {"loc": "C", "bbl": "1000019999", "sqft": "1", "year_built": "2000"},
    ])
    out = check_sov(sov, pluto).set_index("loc")
    assert out.loc["A", "flags"] == "sqft_gap"
    assert out.loc["B", "flags"] == "flood_zone_2015_pfirm;condo_billing_lot"
    assert out.loc["C", "status"] == "no_single_bbl_match"
