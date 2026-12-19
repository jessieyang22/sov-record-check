#!/bin/sh
# Pulls the two public NYC Open Data tables used here. No login, no key.
# LL84 benchmarking (owner-reported): 5zyy-y8am. PLUTO (city tax lot record): 64uk-42ks.
set -e
cd "$(dirname "$0")/.."
mkdir -p data/raw
B=https://data.cityofnewyork.us/resource
curl -sf -G "$B/5zyy-y8am.csv" \
  --data-urlencode '$select=report_year,property_id,parent_property_id,nyc_borough_block_and_lot,number_of_buildings,primary_property_type,largest_property_use_type,year_built,property_gfa_self_reported,property_gfa_calculated,construction_status,borough' \
  --data-urlencode '$where=report_year=2025' \
  --data-urlencode '$limit=100000' -o data/raw/ll84_2025.csv
curl -sf -G "$B/64uk-42ks.csv" \
  --data-urlencode '$select=bbl,borough,bldgclass,landuse,numbldgs,numfloors,bldgarea,yearbuilt,yearalter1,yearalter2,condono,lot,pfirm15_flag,firm07_flag,version' \
  --data-urlencode '$limit=1000000' -o data/raw/pluto.csv
wc -l data/raw/*.csv
