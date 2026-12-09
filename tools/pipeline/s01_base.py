"""Stage 1: land mask, lakes, admin label rasters and elevation on the map grid."""
import numpy as np
import cv2
import shapefile
from scipy import ndimage as ndi
from cfg import *

SS = 4  # supersampling for polygon coverage


def shapes_in_bbox(path, margin=1.0, encoding="utf-8"):
    sf = shapefile.Reader(path, encoding=encoding, encodingErrors="replace")
    fields = [f[0] for f in sf.fields[1:]]
    lo0, lo1, la0, la1 = LON_LEFT - margin, LON_RIGHT + margin, LAT_BOT - margin, LAT_TOP + margin
    for i in range(len(sf)):
        shp = sf.shape(i)
        if shp.shapeType == 0:
            continue
        if len(shp.points) == 0:
            continue
        if hasattr(shp, "bbox") and len(shp.bbox) == 4:
            b = shp.bbox
            if b[2] < lo0 or b[0] > lo1 or b[3] < la0 or b[1] > la1:
                continue
        else:
            x, y = shp.points[0]
            if x < lo0 or x > lo1 or y < la0 or y > la1:
                continue
        rec = dict(zip(fields, sf.record(i)))
        yield shp, rec


def rings_px(shp, scale=1.0):
    """Return list of int32 arrays (N,1,2) of ring pixel coordinates (scaled)."""
    pts = np.asarray(shp.points, dtype=np.float64)
    parts = list(shp.parts) + [len(pts)]
    out = []
    for a, b in zip(parts[:-1], parts[1:]):
        ring = pts[a:b]
        if len(ring) < 3:
            continue
        # skip rings entirely outside (cheap test)
        if ring[:, 0].max() < LON_LEFT - 1 or ring[:, 0].min() > LON_RIGHT + 1 or ring[:, 1].max() < LAT_BOT - 1 or ring[:, 1].min() > LAT_TOP + 1:
            continue
        x, y = ll2xy(ring[:, 0], ring[:, 1])
        out.append(np.round(np.stack([x, y], axis=1) * scale).astype(np.int32).reshape(-1, 1, 2))
    return out


def fill_shape(canvas, shp, value, scale=1.0):
    rings = rings_px(shp, scale)
    if rings:
        cv2.fillPoly(canvas, rings, value)  # even-odd rule handles holes


def coverage(shape_iter):
    big = np.zeros((H * SS, W * SS), np.uint8)
    for shp in shape_iter:
        tmp_rings = rings_px(shp, SS)
        if tmp_rings:
            # fill each shape separately so overlapping shapes union instead of xor
            m = np.zeros_like(big) if len(tmp_rings) > 400 else None
            if m is None:
                x0 = max(0, min(r[:, 0, 0].min() for r in tmp_rings)); x1 = min(W * SS, max(r[:, 0, 0].max() for r in tmp_rings) + 1)
                y0 = max(0, min(r[:, 0, 1].min() for r in tmp_rings)); y1 = min(H * SS, max(r[:, 0, 1].max() for r in tmp_rings) + 1)
                if x1 <= x0 or y1 <= y0:
                    continue
                sub = np.zeros((y1 - y0, x1 - x0), np.uint8)
                cv2.fillPoly(sub, [r - np.array([x0, y0], np.int32) for r in tmp_rings], 1)
                big[y0:y1, x0:x1] |= sub
            else:
                cv2.fillPoly(m, tmp_rings, 1)
                big |= m
    cov = big.reshape(H, SS, W, SS).mean(axis=(1, 3))
    return cov


def us_island_mask():
    """Fictional island in the south-east corner standing in for the US Pacific bases (Subic Bay, Clark, Guam, Okinawa)."""
    yy, xx = np.mgrid[0:H, 0:W]
    cy = (LAT_TOP - US_ISLAND["lat"]) * PXDY
    cx = W - US_ISLAND["dx"]
    rx, ry = US_ISLAND["rx"], US_ISLAND["ry"]
    u = (xx + 0.5 - cx) / rx
    v = (yy + 0.5 - cy) / ry
    th = np.arctan2(v, u)
    rr = np.hypot(u, v)
    rng = np.random.default_rng(11)
    mod = np.ones_like(rr)
    for k in range(1, 8):
        mod += rng.normal(0, 0.075) / k ** 0.7 * np.cos(k * th + rng.uniform(0, 2 * np.pi))
    # a bay on the west coast for the naval base
    bay = ((xx + 0.5 - (cx - 0.55 * rx)) / (0.45 * rx)) ** 2 + ((yy + 0.5 - (cy + 0.18 * ry)) / (0.07 * ry)) ** 2 < 1.0
    return (rr <= mod) & ~bay


def us_island_elev(island):
    yy, xx = np.mgrid[0:H, 0:W]
    d = ndi.distance_transform_edt(island)
    rng = np.random.default_rng(12)
    n = ndi.gaussian_filter(rng.normal(0, 1, (H, W)), 4)
    n = n / (np.abs(n[island]).max() + 1e-9)
    return np.where(island, 8.0 + 520.0 * np.clip(d / d.max(), 0, 1) ** 1.3 * (0.75 + 0.25 * n), 0.0).astype(np.float32)


def main():
    P = NEV + "/10m_physical/"
    C = NEV + "/10m_cultural/"

    # ---------------- land -------------------------------------------------
    land_cov = coverage(s for s, r in shapes_in_bbox(P + "ne_10m_land"))
    isl_cov = coverage(s for s, r in shapes_in_bbox(P + "ne_10m_minor_islands"))
    cov = np.maximum(land_cov, isl_cov)
    land = cov >= 0.5
    # keep small islands that would vanish at 0.5 coverage: any island polygon with >=0.2 coverage peak
    lab, n = ndi.label(isl_cov > 0.15)
    if n:
        peak = ndi.maximum(isl_cov, lab, index=np.arange(1, n + 1))
        tot = ndi.sum(isl_cov, lab, index=np.arange(1, n + 1))
        keep = np.isin(lab, 1 + np.where((tot >= 1.5))[0])
        land |= keep & (isl_cov >= 0.25)
    print("land px (raw):", int(land.sum()))

    # ---------------- countries / admin-1 ----------------------------------
    countries = []   # (a3, name)
    c_lab = np.zeros((H, W), np.int16)  # 0 = none
    for shp, rec in shapes_in_bbox(C + "ne_10m_admin_0_countries"):
        a3 = rec.get("ADM0_A3") or rec.get("ISO_A3")
        countries.append((a3, rec.get("NAME_LONG") or rec.get("NAME")))
        fill_shape(c_lab, shp, len(countries))
    print("countries in frame:", countries)

    admin = []       # dicts
    a_lab = np.zeros((H, W), np.int32)
    for shp, rec in shapes_in_bbox(C + "ne_10m_admin_1_states_provinces"):
        d = dict(a3=rec.get("adm0_a3"), name=rec.get("name"), name_en=rec.get("name_en"), type=rec.get("type_en"),
                 iso=rec.get("iso_3166_2"), lat=rec.get("latitude"), lon=rec.get("longitude"), admin=rec.get("admin"),
                 gn_name=rec.get("gn_name"), woe_name=rec.get("woe_name"), region=rec.get("region"))
        admin.append(d)
        fill_shape(a_lab, shp, len(admin))
    print("admin-1 units in frame:", len(admin))

    # remove Indonesia (only a sliver of Sumatra's north coast falls inside the frame)
    idn = [i + 1 for i, (a3, _) in enumerate(countries) if a3 == "IDN"]
    idn_mask = np.isin(c_lab, idn)
    idn_mask = ndi.binary_dilation(idn_mask, iterations=3)
    # anything in the far south-west corner is Sumatra
    yy, xx = np.mgrid[0:H, 0:W]
    lon, lat = xy2ll(xx + 0.5, yy + 0.5)
    sumatra = (lat < 5.9) & (lon < 98.3)
    land &= ~(idn_mask | sumatra)

    # ---------------- lakes -------------------------------------------------
    lakes = []
    lake_lab = np.zeros((H, W), np.int16)
    for shp, rec in shapes_in_bbox(P + "ne_10m_lakes", margin=0.2):
        nm = rec.get("name") or ""
        fc = rec.get("featurecla") or ""
        tmp = np.zeros((H, W), np.uint8)
        fill_shape(tmp, shp, 1)
        area = int(tmp.sum())
        lakes.append(dict(name=nm, cls=fc, area=area))
        print(f"  lake {nm!r:28s} {fc:16s} area_px={area}")
        if area >= 110 and "eservoir" not in fc:
            lake_lab[tmp > 0] = len(lakes)
    lake = lake_lab > 0
    land_or_lake = land | lake
    # lakes must be surrounded by land: only keep the part of a lake that sits inside land
    lake &= ndi.binary_fill_holes(land_or_lake)
    land &= ~lake

    # ---------------- notable small islands ---------------------------------
    notable = [
        # name, lat, lon, radius(px)
        ("Pattle Island (Crescent Group)", 16.53, 111.61, 3.4),
        ("Woody Island (Amphitrite Group)", 16.83, 112.34, 3.4),
        ("Con Co", 17.16, 107.34, 2.9),
        ("Bach Long Vi", 20.13, 107.73, 3.0),
        ("Phu Quy", 10.53, 108.94, 3.0),
        ("Tho Chu", 9.30, 103.48, 3.0),
    ]
    stamp = np.zeros((H, W), bool)
    island = us_island_mask()
    stamp |= island
    for nm, la, lo, r in notable:
        x, y = ll2xy(lo, la)
        stamp |= (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2 <= r * r

    # ---------------- clean-up ----------------------------------------------
    # 1. drop tiny islands (unless stamped), grow small ones a little
    lab, n = ndi.label(land, structure=np.ones((3, 3)))
    sizes = ndi.sum(land, lab, index=np.arange(1, n + 1)).astype(int)
    small = np.isin(lab, 1 + np.where(sizes < 14)[0])
    # isolated specks near the open-sea stamps are removed too
    near_stamp = ndi.binary_dilation(stamp, iterations=14)
    lab2 = lab.copy()
    mid = np.isin(lab, 1 + np.where((sizes >= 14) & (sizes < 40))[0])
    land &= ~small
    land &= ~(near_stamp & np.isin(lab, 1 + np.where(sizes < 200)[0]))
    grow = ndi.binary_dilation(mid & land, structure=np.ones((3, 3))) & ~lake
    land |= grow
    land |= stamp
    # 2. fill tiny enclosed sea ponds / 1px gulfs
    sea = ~land & ~lake
    lab, n = ndi.label(sea)
    sizes = ndi.sum(sea, lab, index=np.arange(1, n + 1)).astype(int)
    pond = np.isin(lab, 1 + np.where(sizes < 30)[0])
    land |= pond
    # 3. remove 1-px land spikes and 1-px sea notches with a gentle majority vote (coast only)
    for _ in range(2):
        nb = ndi.convolve(land.astype(np.uint8), np.ones((3, 3), np.uint8), mode="nearest")
        spike = land & (nb <= 2) & ~stamp
        notch = ~land & ~lake & (nb >= 8)
        land &= ~spike
        land |= notch
    # 4. keep the outermost map rows/cols free of awkward 1px features is not needed (walls are added later)
    sea = ~land & ~lake
    print("land px:", int(land.sum()), " lake px:", int(lake.sum()), " sea px:", int(sea.sum()))
    lab, n = ndi.label(land, structure=np.ones((3, 3)))
    sizes = ndi.sum(land, lab, index=np.arange(1, n + 1)).astype(int)
    print("land components:", n, " <40px:", int((sizes < 40).sum()), " smallest:", sorted(sizes)[:15])

    # ---------------- admin labels on land ----------------------------------
    # every land pixel gets the nearest admin-1 / country label
    def spread(lab_img, mask):
        have = (lab_img > 0)
        idx = ndi.distance_transform_edt(~have, return_distances=False, return_indices=True)
        out = lab_img[idx[0], idx[1]]
        out = np.where(mask, out, 0)
        return out
    countries.append(("USA", "United States"))
    c_lab[island] = len(countries)
    admin.append(dict(a3="USA", name="U.S. Pacific Bases", name_en="U.S. Pacific Bases", type="Off-map", iso="", lat=US_ISLAND["lat"],
                      lon=None, admin="United States", gn_name="", woe_name="", region=""))
    a_lab[island] = len(admin)
    a_lab = spread(a_lab, land | lake)
    c_lab = spread(c_lab, land | lake)

    # ---------------- elevation ---------------------------------------------
    mos = np.load(DATA + "/marble_mosaic.npy").astype(np.float32)  # 90..135E, 45..0N at 30 px/deg
    mos = ndi.gaussian_filter(mos, 0.6)
    land_knots_g = np.array([97, 115, 133, 150, 178.5, 196, 212, 229.5, 242, 255], np.float32)
    land_knots_m = np.array([0, 50, 200, 500, 1000, 2000, 3500, 5000, 7000, 8800], np.float32)
    sea_knots_g = np.array([0, 17.9, 35.7, 53.5, 71.4, 79], np.float32)
    sea_knots_m = np.array([-11000, -6500, -4000, -2000, -200, 0], np.float32)
    m_land = np.interp(mos, land_knots_g, land_knots_m)
    m_sea = np.interp(mos, sea_knots_g, sea_knots_m)
    is_land_m = mos >= 90
    glon, glat = grid_lonlat()
    sx = (glon - 90.0) * 30.0 - 0.5
    sy = (45.0 - glat) * 30.0 - 0.5

    def fill_nan(a, valid):
        idx = ndi.distance_transform_edt(~valid, return_distances=False, return_indices=True)
        return a[idx[0], idx[1]]
    ml = fill_nan(m_land, is_land_m)
    msea = fill_nan(m_sea, ~is_land_m)
    ml = ndi.gaussian_filter(ml, 0.5)
    msea = ndi.gaussian_filter(msea, 1.0)
    elev_land = ndi.map_coordinates(ml, [sy, sx], order=3, mode="nearest")
    elev_sea = ndi.map_coordinates(msea, [sy, sx], order=1, mode="nearest")
    elev_land = np.maximum(elev_land, 1.0)
    elev_sea = np.minimum(elev_sea, -2.0)
    # coastal ramps: beaches are low, the first few sea pixels are shallow
    d_in = ndi.distance_transform_edt(land | lake)
    d_out = ndi.distance_transform_edt(~(land | lake))
    elev_land = np.minimum(elev_land, 6.0 + np.maximum(d_in - 1, 0) ** 1.6 * 45.0)
    elev_sea = np.maximum(elev_sea, -(4.0 + np.maximum(d_out - 1, 0) ** 1.5 * 22.0))
    elev_land = np.where(island, us_island_elev(island), elev_land)
    elev = np.where(land, elev_land, elev_sea).astype(np.float32)
    elev[lake] = np.minimum(elev_land[lake], 1.0) * 0 - 3.0   # lake beds sit just below their surface
    lake_surface = np.zeros((H, W), np.float32)
    lake_surface[lake] = elev_land[lake]
    print("elev land min/max:", float(elev[land].min()), float(elev[land].max()), " sea min:", float(elev[sea].min()))

    np.savez_compressed(cpath("base.npz"), land=land, lake=lake, lake_lab=lake_lab * lake, a_lab=a_lab, c_lab=c_lab,
                        elev=elev, elev_land_raw=elev_land.astype(np.float32), lake_surface=lake_surface)
    import json
    json.dump(dict(countries=countries, admin=admin, lakes=lakes, notable=notable), open(cpath("base_meta.json"), "w"), ensure_ascii=False, indent=1)
    np.save(cpath("us_island.npy"), island)

    # debug view
    from PIL import Image
    v = np.zeros((H, W, 3), np.uint8)
    e = np.clip(elev, 0, 3000) / 3000.0
    v[..., 0] = (90 + 150 * e ** 0.5) * land
    v[..., 1] = (140 + 90 * e ** 0.5) * land
    v[..., 2] = (70 + 150 * e ** 0.6) * land
    dep = np.clip(-elev, 0, 4000) / 4000.0
    v[sea] = np.stack([40 - 30 * dep[sea], 90 - 50 * dep[sea], 170 - 70 * dep[sea]], axis=1).astype(np.uint8)
    v[lake] = (60, 140, 220)
    Image.fromarray(v).save(cpath("dbg_base.png"))


if __name__ == "__main__":
    main()
