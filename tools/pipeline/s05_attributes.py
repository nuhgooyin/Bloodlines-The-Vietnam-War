"""Stage 5: per-pixel terrain, province attributes, adjacency, colours, victory points.

Output cache/world.npz (rasters) and cache/world.json (tables).
"""
import json
import numpy as np
import cv2
from scipy import ndimage as ndi
from cfg import *
from s04_provinces import border_counts

# pixel terrain classes
T_PLAINS, T_FOREST, T_HILLS, T_MOUNTAIN, T_JUNGLE, T_MARSH, T_URBAN, T_FARM = 1, 2, 3, 4, 5, 6, 7, 8
TNAME = {T_PLAINS: "plains", T_FOREST: "forest", T_HILLS: "hills", T_MOUNTAIN: "mountain", T_JUNGLE: "jungle", T_MARSH: "marsh", T_URBAN: "urban", T_FARM: "plains"}

MARSH_POLYS = [
    [(10.95, 105.25), (10.95, 106.15), (10.55, 106.25), (10.45, 105.55)],          # Plain of Reeds
    [(9.75, 104.85), (9.75, 105.22), (8.70, 105.20), (8.58, 104.72)],              # U Minh / Ca Mau
    [(10.66, 106.74), (10.66, 107.03), (10.33, 107.03), (10.37, 106.74)],          # Rung Sat
]
URBAN_CITIES = ["Saigon", "Hanoi", "Haiphong", "Bangkok", "Rangoon", "Phnom Penh", "Canton", "Hong Kong", "Kunming", "Nanning", "Mandalay",
                "Macau", "Da Nang", "George Town"]


def main():
    P = np.load(cpath("provinces.npz"))
    prov = P["prov"]
    land, sea, lake, wall = P["land"], P["sea"], P["lake"], P["wall"]
    pj = json.load(open(cpath("provinces.json")))
    ptab = pj["provinces"]
    N = len(ptab)
    sj = json.load(open(cpath("states.json")))
    states = sj["states"]
    places = sj["places"]
    base = np.load(cpath("base.npz"))
    riv = np.load(cpath("rivers.npz"))["riv"]
    yy, xx = np.mgrid[0:H, 0:W]
    lon, lat = xy2ll(xx + 0.5, yy + 0.5)

    # ---- elevation on the final masks -------------------------------------------------------------
    el_land = np.nan_to_num(base["elev_land_raw"], nan=1.0)
    el0 = base["elev"]
    solid = land | lake | (wall & (el0 > 0))
    # walls keep the look of whatever is underneath them
    wall_land = wall & ndi.binary_dilation(land | lake, iterations=WALL + 1)
    solid = land | lake | wall_land
    sea_like = ~solid
    sea_val = np.where(el0 < 0, el0, np.nan)
    # fill sea depths where the base map had land
    valid = ~np.isnan(sea_val)
    idx = ndi.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    sea_val = sea_val[idx[0], idx[1]]
    d_in = ndi.distance_transform_edt(solid)
    d_out = ndi.distance_transform_edt(~solid)
    e_l = np.minimum(np.maximum(el_land, 1.0), 6.0 + np.maximum(d_in - 1, 0) ** 1.6 * 45.0)
    e_s = np.maximum(np.minimum(sea_val, -2.0), -(4.0 + np.maximum(d_out - 1, 0) ** 1.5 * 22.0))
    elev = np.where(solid, e_l, e_s).astype(np.float32)
    lake_px = lake
    elev_surface = elev.copy()          # lakes: surface elevation (for terrain), bed used for the heightmap later

    # ---- relief and land-cover hints ---------------------------------------------------------------
    es = ndi.gaussian_filter(np.where(solid, elev, 0.0), 1.0)
    relief = ndi.maximum_filter(es, size=11) - ndi.minimum_filter(es, size=11)
    relief = ndi.gaussian_filter(relief, 2.0)
    lc = np.load(DATA + "/NE2_HR_LC_crop.npy").astype(np.float32)      # 94..117E, 28..3N, 60 px/deg
    sx = (lon - 94.0) * 60.0 - 0.5
    sy = (28.0 - lat) * 60.0 - 0.5
    dry = ndi.map_coordinates(lc[..., 0] - lc[..., 1], [sy, sx], order=1, mode="nearest")
    dry = ndi.gaussian_filter(dry, 3.0)
    # settlement density from populated places
    dens = np.zeros((H, W), np.float32)
    for p in places:
        x, y = int(p["x"]), int(p["y"])
        if 0 <= x < W and 0 <= y < H:
            dens[y, x] += max(p["pop"], 2000) ** 0.5
    dens = ndi.gaussian_filter(dens, 22.0)
    dens /= dens[land].mean()

    marsh = np.zeros((H, W), np.uint8)
    for poly in MARSH_POLYS:
        x, y = ll2xy([q[1] for q in poly], [q[0] for q in poly])
        cv2.fillPoly(marsh, [np.round(np.stack([x, y], 1)).astype(np.int32).reshape(-1, 1, 2)], 1)
    marsh = marsh.astype(bool)
    d_lake = ndi.distance_transform_edt(~lake)

    terr = np.zeros((H, W), np.uint8)
    flat = relief < 150
    mountain = (relief >= 400) | ((elev >= 1300) & (relief >= 240))
    hills = ~mountain & ~flat
    wet = dry < -30.0
    jungle_hill = hills & (relief < 300) & wet & (lat < 22.5) & (elev < 1100)
    tropical = (lat < 23.6) & (elev < 1000)
    plains = flat & ((elev < 35) | ((dry > -28.5) & (elev < 420)) | (dens > 2.6))
    farm = plains & ((elev < 20) | (dens > 2.0))
    terr[flat & tropical] = T_JUNGLE
    terr[flat & ~tropical] = T_FOREST
    terr[plains] = T_PLAINS
    terr[farm] = T_FARM
    terr[flat & marsh & (elev < 12)] = T_MARSH
    terr[flat & (d_lake <= 4) & (elev < 15)] = T_MARSH
    terr[hills] = T_HILLS
    terr[jungle_hill] = T_JUNGLE
    terr[mountain] = T_MOUNTAIN
    terr[~land] = 0

    # ---- province table -------------------------------------------------------------------------------
    types = np.array([""] + [p["type"] for p in ptab])
    is_wall_p = np.zeros(N + 1, bool)
    is_wall_p[pj["wall_ids"]] = True
    is_land_p = (types == "land") & ~is_wall_p        # places never snap to the edge walls
    # centres: the most interior pixel of each province
    bnd = np.zeros((H, W), bool)
    bnd[:, 1:] |= prov[:, 1:] != prov[:, :-1]
    bnd[:, :-1] |= prov[:, 1:] != prov[:, :-1]
    bnd[1:, :] |= prov[1:, :] != prov[:-1, :]
    bnd[:-1, :] |= prov[1:, :] != prov[:-1, :]
    inner = ndi.distance_transform_edt(~bnd) + 0.5
    idxs = np.arange(1, N + 1)
    pos = ndi.maximum_position(inner, prov, index=idxs)
    cms = ndi.center_of_mass(np.ones((H, W)), prov, index=idxs)
    objs = ndi.find_objects(prov)
    areas = np.bincount(prov.ravel(), minlength=N + 1)

    # adjacency
    bc = border_counts(prov)
    adj = {i: {} for i in range(1, N + 1)}
    for (a, b), n in bc.items():
        adj[a][b] = n
        adj[b][a] = n

    # province terrain by pixel vote
    counts = np.zeros((N + 1, 9), np.int64)
    np.add.at(counts, (prov[land], terr[land]), 1)
    mean_el = ndi.mean(elev, prov, index=idxs)
    state_of = {s["id"]: s for s in states}

    # urban provinces
    urban_p = set()
    place_prov = []
    for p in places:
        x, y = int(p["x"]), int(p["y"])
        pid = int(prov[y, x])
        if not is_land_p[pid]:
            # snap to the nearest land province within a few pixels
            y0, y1, x0, x1 = max(0, y - 6), min(H, y + 7), max(0, x - 6), min(W, x + 7)
            sub = prov[y0:y1, x0:x1]
            lm = is_land_p[sub]
            if not lm.any():
                place_prov.append(None)
                continue
            ys, xs = np.where(lm)
            j = int(np.argmin((ys + y0 - y) ** 2 + (xs + x0 - x) ** 2))
            pid = int(sub[ys[j], xs[j]])
        place_prov.append(pid)
        if p["name"] in URBAN_CITIES:
            urban_p.add(pid)

    rngc = np.random.default_rng(424242)
    used = {(0, 0, 0)}
    table = []
    for p in ptab:
        i = p["id"]
        t = p["type"]
        if t == "land":
            c = counts[i]
            tot = max(1, c.sum())
            fm, fh = c[T_MOUNTAIN] / tot, c[T_HILLS] / tot
            if is_wall_p[i]:
                terrain = "mountain"              # the impassable edge walls
            elif i in urban_p:
                terrain = "urban"
            elif fm >= 0.42:
                terrain = "mountain"
            elif fm + fh >= 0.5:
                terrain = "hills" if fm < 0.3 else "mountain" if fm > fh else "hills"
            else:
                flatc = {"plains": c[T_PLAINS] + c[T_FARM], "jungle": c[T_JUNGLE], "forest": c[T_FOREST], "marsh": c[T_MARSH] * 1.6}
                terrain = max(flatc, key=flatc.get)
            coastal = any(types[j] == "sea" for j in adj[i])
            cont = 6
        elif t == "sea":
            terrain = "ocean"
            coastal = any(types[j] == "land" for j in adj[i])
            cont = 0
        else:
            terrain = "lakes"
            coastal = False
            cont = 0
        # unique colour
        while True:
            if t == "land":
                col = tuple(int(v) for v in rngc.integers(30, 250, 3))
            elif t == "sea":
                col = (int(rngc.integers(0, 70)), int(rngc.integers(20, 130)), int(rngc.integers(110, 256)))
            else:
                col = (int(rngc.integers(0, 60)), int(rngc.integers(130, 220)), int(rngc.integers(200, 256)))
            if col not in used:
                used.add(col)
                break
        sl = objs[i - 1]
        table.append(dict(id=i, type=t, state=p["state"], terrain=terrain, coastal=bool(coastal), continent=cont, rgb=col,
                          area=int(areas[i]), px=int(pos[i - 1][1]), py=int(pos[i - 1][0]), cx=float(cms[i - 1][1]), cy=float(cms[i - 1][0]),
                          bbox=[int(sl[1].start), int(sl[0].start), int(sl[1].stop), int(sl[0].stop)], elev=float(mean_el[i - 1]),
                          adj={str(j): n for j, n in adj[i].items()}))

    # the urban texture patch around urban province centres
    for i in urban_p:
        t = table[i - 1]
        m = (prov == i) & ((xx - t["px"]) ** 2 + (yy - t["py"]) ** 2 <= 4.5 ** 2)
        terr[m] = T_URBAN

    # ---- states: province lists -----------------------------------------------------------------------
    for s in states:
        s["provinces"] = [t["id"] for t in table if t["type"] == "land" and t["state"] == s["id"]]
        assert s["provinces"], s
        s["coastal"] = any(table[i - 1]["coastal"] for i in s["provinces"])
    # re-derive the state raster from provinces
    slut = np.zeros(N + 1, np.int32)
    for t in table:
        slut[t["id"]] = t["state"] if t["type"] == "land" else 0
    state_r = slut[prov]

    # ---- places -> provinces (victory points come later) ------------------------------------------------
    for p, pid in zip(places, place_prov):
        p["prov"] = pid
        p["state"] = table[pid - 1]["state"] if pid else None

    import collections
    tc = collections.Counter(t["terrain"] for t in table if t["type"] == "land")
    print("land province terrain:", dict(tc))
    print("coastal land provinces:", sum(1 for t in table if t["type"] == "land" and t["coastal"]), " coastal states:", sum(1 for s in states if s["coastal"]))
    print("urban provinces:", sorted(urban_p))
    big = [t for t in table if (t["bbox"][2] - t["bbox"][0]) > W // 8 or (t["bbox"][3] - t["bbox"][1]) > H // 8]
    print("provinces over the bounding-box limit:", [(t["id"], t["type"], t["bbox"]) for t in big])

    np.savez_compressed(cpath("world.npz"), prov=prov, land=land, sea=sea, lake=lake, wall=wall, elev=elev, relief=relief.astype(np.float32),
                        terr=terr, riv=riv, state=state_r, dry=dry.astype(np.float32), dens=dens)
    json.dump(dict(provinces=table, states=states, places=places, wall_ids=pj["wall_ids"]), open(cpath("world.json"), "w"), ensure_ascii=False)

    # debug picture: province terrain
    from PIL import Image
    colr = {"plains": (196, 214, 120), "forest": (60, 140, 70), "hills": (170, 140, 90), "mountain": (120, 100, 90), "jungle": (20, 110, 60),
            "marsh": (90, 160, 170), "urban": (230, 60, 60), "ocean": (40, 60, 110), "lakes": (70, 120, 200)}
    lut = np.zeros((N + 1, 3), np.uint8)
    for t in table:
        lut[t["id"]] = colr[t["terrain"]]
    img = lut[prov]
    img[bnd & land] = (img[bnd & land] * 0.8).astype(np.uint8)
    Image.fromarray(img).save(cpath("dbg_terrain.png"))
    Image.fromarray(img).resize((896, 1024), Image.LANCZOS).save(cpath("dbg_terrain_small.png"))


if __name__ == "__main__":
    main()
