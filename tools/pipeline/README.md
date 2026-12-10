# Indochina map pipeline (v0.4.4)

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
| 6 | s06_scenario.py | strategic regions, countries, population and buildings per date, victory points, base areas, railways and supply hubs, straits, owners per date |
| 7 | s07_heightmap.py | 8-bit heightmap |
| 8 | s08_write.py | every text file of the mod: map data, history for the three bookmarks, characters, start-up script; calls `war.py` (decisions, events, game rules, aid) and `forces.py` (air forces and navies) |
| 9 | s09_gfx.py | bitmaps, colour maps, flags |
| 10 | s10_validate.py | reads the mod back and cross-checks it, date by date (including that every supply hub reaches its capital by rail or sea, that every decision, event and game rule has its texts, that buildings stay within the game's limits (15 levels, 25 factory slots per state), that history files keep else inside if, that no province has a pixel joined only at a corner, and that the tutorial names only places on this map) |
| 11 | s11_preview.py | preview images, one political map per start date |
| 12 | s12_test_retime.py | runs `retime_tech.py` against a mock installation and checks what it writes |
| 13 | s13_check_game.py | checks the mod against a copy of the game's files (`HOI4_GAME`, or `game/` folder as 2nd argument) |
| 14 | s14_bloodlines.py | the Bloodlines repository's tree: the build plus what is borrowed from `master` (portraits, names, pictures, ideology icons, loading-screen quotations) |

Main settings:
- `cfg.py`: map size, bounds, province spacing and density (with the supply defines scaled to it), the US island, folders.
- `s06_scenario.py`: countries, owners and occupied states per date, victory point overrides, railways and the road
  links that stand in for highways to supply hubs off the railway.
- `hist_data.py`: the period figures, each table with its source: census populations by province (North Vietnam 1960,
  South Vietnam 1967-70, Laos 1962, Cambodia 1962/1971, Thailand 1960/1970, China 1953/1964/1982) and how the old
  provinces map onto today's, town sizes about 1960 (victory points), and air bases, ports, factories and
  infrastructure for each bookmark.
- `population.py`: spreads those figures over the game's provinces (by area and terrain inside each old province,
  towns placed where they are) and interpolates them to 22 Jul 1954, 1 Oct 1963 and 1 Jan 1968. The state files
  carry 1954; the start-up script adds the growth on the later bookmarks.
- `scen_data.py`: leaders, generals (with traits), politics, party names, technology (starting lists, the 1945-1975
  calendar, research pace, lags per country), division templates, orders of battle, bookmark texts, the Viet Cong
  base areas (BASE_AREAS, POCKET_RADIUS_SCALE) and the rules that keep them alive.
- `war_data.py` and `war.py`: the war layer. Laws per country and date, foreign aid (levels, amounts, the historical
  schedule), the American build-up and withdrawal, elections, and the decisions and events themselves with their
  texts. Historical mode: each decision's AI weight is 0 while the country follows history (the game's Historical
  Focus setting or the country's own game rule); `on_weekly_<TAG>` takes it for an AI country after its historical
  date instead. Decisions call `IC_do_<name>` scripted effects; every bookmark's start-up calls `IC_war_setup_<year>`.
  Events that put a choice to a country have an option per path; the historical one gets all the AI weight in
  historical mode (factor 100 on it, 0 on the others), so players choose freely and observer runs stay historical.
- `forces.py`: air forces and navies per country and date, the plane and ship designs (By Blood Alone and Man the
  Guns) and the base-game types used without those DLC, and the technologies the designs need.
- `ideology.py`: the six ideology groups of Bloodlines 0.2 (Constitutional Republic, Authoritarian Democracy,
  Marxism-Leninism, Nationalism, Military Rule, Constitutional Monarchy) and their sub-ideologies. Four keep the base
  game's keys (democratic, communism, fascism, neutrality), which its laws and scripts test by name; it writes
  `common/ideologies/00_ideologies.txt` (replacing the game's file), the icons' sprites and the names.
- `tutorial.py`: the base game's `tutorial/tutorial.txt` with its places moved onto this map. The game reads that file by
  name at every game start, whatever the replace_path lines say, and looks up its places; the base game's names
  Eritrea (state 550) and crashed 1.20.1 at the start of the first two launches.
- `portraits.py` becomes `tools/add_portraits.py`; `retime.py` becomes `tools/retime_tech.py` with this build's
  settings written into it.

## Checking against the game

`HOI4_GAME="/path/to/Hearts of Iron IV" python3 s13_check_game.py <mod folder>` cross-checks everything the mod names
(technologies, units, equipment, sprites, traits, ideologies, buildings, terrain, defines, map files, name lists, plane
and ship designs and their modules, the equipment of every air wing and ship, game rules, the events fired, and every
effect and trigger against the game's own documentation), and runs the country histories at each bookmark, as shipped
and after `retime_tech.py`, to check that whoever makes the equipment in an order of battle has a technology for it
then; that the tutorial the game will read names only places on this map; that the base game's AI navy and railway
gun files for countries the mod lacks are emptied; and that any base-game AI strategies the mod keeps name only
its areas and strategic regions. A copy of the game's text files is enough: `common`,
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
