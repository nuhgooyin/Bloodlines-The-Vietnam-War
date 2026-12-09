#!/bin/bash
# Rebuild the whole mod from the cached source rasters. Usage: ./run_all.sh [first_stage_number]
set -e
cd "$(dirname "$0")"
first=${1:-1}
for s in s01_base s02_rivers s03_states s04_provinces s05_attributes s06_scenario s07_heightmap s08_write s09_gfx s10_validate s11_preview s12_test_retime s13_check_game s14_bloodlines; do
  n=$((10#${s:1:2}))
  if [ "$n" -ge "$first" ]; then echo "=== $s"; python3 $s.py | tail -${TAILN:-6}; fi
done
