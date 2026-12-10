"""Shared configuration and helpers for the Indochina HOI4 map pipeline."""
import os
import math
import numpy as np

ROOT = os.environ.get("INDOCHINA_WORK", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # holds data/ (sources); caches and builds go here too; default: the folder above this one
DATA = os.path.join(ROOT, "data")
CACHE = os.path.join(ROOT, "cache2")
BUILD = os.path.join(ROOT, "build2")
NEV = os.path.join(DATA, "nev")
MOD_NAME = "indochina_map"
MOD = os.path.join(BUILD, MOD_NAME)
# optional: one picture per leader or general, named after the person or the character key (see portraits.py)
PORTRAITS = os.path.join(ROOT, "portraits")

# ---- map grid -------------------------------------------------------------
W, H = 1792, 2048                 # both multiples of 256
LAT_TOP, LAT_BOT = 26.0, 5.0
LON_LEFT = 95.80
PHI0 = 15.5                       # standard parallel of the equirectangular projection
PXDY = H / (LAT_TOP - LAT_BOT)    # px per degree of latitude
PXDX = PXDY * math.cos(math.radians(PHI0))
LON_RIGHT = LON_LEFT + W / PXDX
KM_PER_PX = 111.195 / PXDY

SEA_LEVEL = 95                    # heightmap value of the water plane
WALL = 3                          # width in px of the impassable land strip (wall) on the west/east edges

# fictional island in the south-east corner standing in for the US Pacific bases (centre latitude, distance of the
# centre from the east edge, half-width and half-height in px). About 10 px of sea is left between the island and the
# east edge wall and the bottom edge, so ships can sail round it.
US_ISLAND = dict(lat=5.92, dx=43, rx=30, ry=78)

# ---- the game's building limits (1.20.1), checked offline by s10 and against the game's files by s13 --------
# NDefines.NBuildings.MAX_BUILDING_LEVELS (a higher level in a state file is a "malformed token") and MAX_SHARED_SLOTS
# (factories, military factories and dockyards in one state); level caps of common/buildings/00_buildings.txt; building
# slots of the base game's state categories. A state over these limits made 1.20.1 crash at game start.
MAX_BUILDING_LEVELS = 15
MAX_SHARED_SLOTS = 25
BUILDING_CAP = dict(infrastructure=5, air_base=10, naval_base=10, anti_air_building=5)
CATEGORY_SLOTS = dict(wasteland=0, enclave=0, tiny_island=0, small_island=1, pastoral=1, rural=2, town=4, large_town=5, city=6,
                      large_city=8, metropolis=10, megalopolis=12, large_island=3)

PROV_SPACING_KM = 25.0            # scale of the state layout: stage 3 sizes and splits states in provinces of this size
PROV_SPACING = PROV_SPACING_KM / KM_PER_PX
# Province density (December 2026). Stage 4 makes the land provinces PROV_DENSITY times smaller in area than the layout
# scale above (the impassable FIL filler excepted) and the sea provinces SEA_DENSITY times smaller than before, so that
# their size in pixels is about the base game's: 1.20.1 medians land 160 px, sea 2330 px (this map had 531 and 2877).
# The states do not move: stage 3 still uses PROV_SPACING. Land provinces are about 14 km across in the core countries.
PROV_DENSITY = 3.3
SEA_DENSITY = 1.28
LIN_DENSITY = PROV_DENSITY ** 0.5   # the same as a factor on lengths
# The game's supply reach falls off per province crossed, not per km. These NSupply defines are scaled by LIN_DENSITY so
# that supply reaches as far on the map as it did with the 25 km provinces: per-province penalties and the train
# factor divided, the logistic falloff's distance (counted in provinces) stretched. Base values from the game's
# 00_defines.lua (1.20.1); stage 13 checks they are still the game's. Value, then -1 (divide) or +1 (multiply).
SUPPLY_DEFINES_BASE = {
    "CAPITAL_STARTING_PENALTY_PER_PROVINCE": (0.5, -1),
    "CAPITAL_ADDED_PENALTY_PER_PROVINCE": (1.2, -1),
    "NODE_STARTING_PENALTY_PER_PROVINCE": (0.50, -1),
    "NODE_ADDED_PENALTY_PER_PROVINCE": (0.70, -1),
    "NAVAL_BASE_STARTING_PENALTY_PER_PROVINCE": (0.84, -1),
    "NAVAL_BASE_ADDED_PENALTY_PER_PROVINCE": (1.1, -1),
    "FLOATING_HARBOR_STARTING_PENALTY_PER_PROVINCE": (0.8, -1),
    "FLOATING_HARBOR_ADDED_PENALTY_PER_PROVINCE": (0.8, -1),
    "SUPPLY_FLOW_DIST_LOGISTICS_FALLOFF_K": (1.3, -1),
    "SUPPLY_FLOW_DIST_LOGISTICS_FALLOFF_MIDPOINT": (2.3, +1),
    "NUM_RAILWAYS_TRAIN_FACTOR": (0.03, -1),
}


# Units are brigades and regiments, about a third of a division (scen_data.SPLIT, December 2026). The commander limits and
# the battle stacking penalty count units, so they are scaled by UNIT_SCALE to let the same number of battalions behave as
# with divisions. Base values from the game's 00_defines.lua (1.20.1); stage 13 checks they are still the game's.
UNIT_SCALE = 3
UNIT_DEFINES_BASE = {
    "NMilitary.CORPS_COMMANDER_DIVISIONS_CAP": 24,
    "NMilitary.FIELD_MARSHAL_DIVISIONS_CAP": 24,
    "NMilitary.COMBAT_STACKING_START": 5,
    "NMilitary.COMBAT_STACKING_EXTRA": 3,
}


def supply_defines():
    """{name: scaled value} for the NSupply defines above."""
    return {k: (v / LIN_DENSITY if s < 0 else v * LIN_DENSITY) for k, (v, s) in SUPPLY_DEFINES_BASE.items()}


def ll2xy(lon, lat):
    """lon/lat (deg) -> fractional pixel coords (x right, y down)."""
    lon = np.asarray(lon, dtype=np.float64)
    lat = np.asarray(lat, dtype=np.float64)
    return (lon - LON_LEFT) * PXDX, (LAT_TOP - lat) * PXDY


def xy2ll(x, y):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    return LON_LEFT + x / PXDX, LAT_TOP - y / PXDY


def grid_lonlat():
    """lon/lat of every pixel centre, shape (H, W)."""
    xs = (np.arange(W) + 0.5)
    ys = (np.arange(H) + 0.5)
    lon = LON_LEFT + xs / PXDX
    lat = LAT_TOP - ys / PXDY
    return np.meshgrid(lon, lat)


def cpath(name):
    os.makedirs(CACHE, exist_ok=True)
    return os.path.join(CACHE, name)


if __name__ == "__main__":
    print(f"grid {W}x{H}  lon {LON_LEFT:.3f}..{LON_RIGHT:.3f}  lat {LAT_BOT}..{LAT_TOP}")
    print(f"px/deg x={PXDX:.3f} y={PXDY:.3f}  km/px={KM_PER_PX:.4f}  province spacing={PROV_SPACING:.1f}px")
