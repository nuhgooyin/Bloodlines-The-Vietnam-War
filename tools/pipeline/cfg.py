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
WALL = 3                          # width in px of the impassable lake strip on the west/east edges

# fictional island in the south-east corner standing in for the US Pacific bases (centre latitude, distance of the
# centre from the east edge, half-width and half-height in px). About 10 px of sea is left between the island and the
# east edge wall and the bottom edge, so ships can sail round it.
US_ISLAND = dict(lat=5.92, dx=43, rx=30, ry=78)

PROV_SPACING_KM = 25.0            # target land province size
PROV_SPACING = PROV_SPACING_KM / KM_PER_PX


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
