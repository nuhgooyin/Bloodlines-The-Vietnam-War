# Indochina map pipeline (v0.4.1)

The Python that builds this mod's map, states, history, armies, characters and the two tools in `tools/` from open
geographic data. The game never reads this folder.

Run `./run_all.sh` (or `./run_all.sh N` to start again at stage N). Needs Python 3.10+ with numpy, scipy,
scikit-image, opencv-python, pillow and pyshp; GMT with the GSHHG data set only for the one-off river export.
Set `INDOCHINA_WORK` to the folder that holds `data/` (by default, the folder above this one). The intermediate results go to
`cache2/` there, the built mod to `build2/indochina_map`, and the Bloodlines tree (stage 14) to `bloodlines_build/`.
None of these are in the repository: stages 1-7 need the data below, stages 8-14 need `cache2/` from stages 1-7.

| Stage | Script | What it does |
|---|---|---|
| 1 | s01_base.py | land mask, lakes, admin labels, elevation, the off-map US base island |
| 2 | s02_rivers.py | closes estuaries, builds the 4-connected river network |
| 3 | s03_states.py | administrative units -> states (DMZ, War Zone C, U Minh, impassable filler) |
| 4 | s04_provinces.py | land, sea, lake and edge-wall provinces; X-crossing removal |
| 5 | s05_attributes.py | terrain, adjacency, colours, province table |
| 6 | s06_scenario.py | strategic regions, countries, bases, victory points, railways, straits, owners per date, base areas |
| 7 | s07_heightmap.py | 8-bit heightmap |
| 8 | s08_write.py | every text file of the mod: map data, history for the three bookmarks, characters, decisions, start-up script |
| 9 | s09_gfx.py | bitmaps, colour maps, flags |
| 10 | s10_validate.py | reads the mod back and cross-checks it, date by date |
| 11 | s11_preview.py | preview images, one political map per start date |
| 12 | s12_test_retime.py | runs `retime_tech.py` against a mock installation and checks what it writes |
| 13 | s13_check_game.py | checks the mod against a copy of the game's files (`HOI4_GAME`, or `game/` folder as 2nd argument) |
| 14 | s14_bloodlines.py | the Bloodlines repository's tree: the build plus what is borrowed from `master` (portraits, names, pictures) |

Main settings:
- `cfg.py`: map size, bounds, province spacing, the US island, folders.
- `s06_scenario.py`: countries, owners and occupied states per date, bases, victory points, railways.
- `scen_data.py`: leaders, generals (with traits), politics, party names, technology (starting lists, the 1945-1975
  calendar, research pace, lags per country), division templates, orders of battle, bookmark texts, the Cambodia
  decisions, the Viet Cong base areas (BASE_AREAS, POCKET_RADIUS_SCALE) and the rules that keep them alive.
- `portraits.py` becomes `tools/add_portraits.py`; `retime.py` becomes `tools/retime_tech.py` with this build's
  settings written into it.

## Checking against the game

`HOI4_GAME="/path/to/Hearts of Iron IV" python3 s13_check_game.py <mod folder>` cross-checks everything the mod names
(technologies, units, equipment, sprites, traits, ideologies, buildings, terrain, defines, map files, name lists, and
every effect and trigger against the game's own documentation). A copy of the game's text files is enough: `common`,
`interface`, `documentation`, `events`, `history`, `localisation/english`, the text files of `map` and `music`, and
`launcher-settings.json`.

## Updating the repository

`python3 s14_bloodlines.py` reads `master` with `git archive` (from the repository this folder is in, or
`BLOODLINES_REPO`) and writes the whole tree, this folder included, to `$INDOCHINA_WORK/bloodlines_build`. To put it
on the branch: `git rm -r -q .`, copy the tree in (`cp -a .../bloodlines_build/. .`), `git add -A`, check, commit.

## Inputs expected under `data/`
- `nev/` Natural Earth 10m vectors (github.com/nvkelso/natural-earth-vector): land, minor islands, lakes,
  rivers, admin 0 and 1, populated places.
- `NE2_HR_LC_SR_crop.npy`, `NE2_HR_LC_crop.npy`, `SR_HR_crop.npy`: crops (94-117E, 3-28N, 60 px/degree) of the
  Natural Earth rasters of the same names (github.com/nvkelso/natural-earth-raster).
- `marble_mosaic.npy`: KDE Marble "srtm" level-3 tiles rows 2-3, columns 12-13 stitched (90-135E, 0-45N).
- `gmt/riv_*.txt`: `gmt pscoast -R95.3/115.4/4.5/26.5 -Dh -I<class> -M` for classes 1-3 and `-Df -I0`.
- `gb/CHN-ADM2.geojson`, `gb/MMR-ADM2.geojson`: geoBoundaries simplified ADM2.
