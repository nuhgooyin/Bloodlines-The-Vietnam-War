"""Stage 3: turn administrative units into HOI4 state regions for a 1965 start.

Output cache/states.npz : state (int32 raster, 0 = not land), plus cache/states.json with metadata.
"""
import json
import unicodedata
import numpy as np
import shapefile
from scipy import ndimage as ndi
from cfg import *

A0_CORE = PROV_SPACING ** 2            # target land province area (px) in the core countries
PERIPHERY = {"PRC": 1.6, "FIL": 22.0, "USA": 4.0}   # area factor per tag (FIL = impassable ownerless filler)

RENAME = {
    # Natural Earth quirks
    "Dong Nam Bo": "Dong Nai", "Dong Bac": "Bac Kan", "Dong Bang Song Hong": "Hung Yen", "Quang Nam": "Quang Nam",
    "Ha Noi": "Hanoi", "Hai Phong": "Haiphong", "Ho Chi Minh city": "Saigon", "Thua Thien - Hue": "Thua Thien",
    "Ba Ria - Vung Tau": "Phuoc Tuy", "Dong Thap": "Kien Phong",
    # Laos
    "Louangphrabang": "Luang Prabang", "Xaignabouri": "Sayaboury", "Khammouan": "Khammouane", "Phongsali": "Phongsaly",
    "Bolikhamxai": "Borikhamxay", "Xiangkhoang": "Xieng Khouang", "Oudomxai": "Oudomxay", "Saravan": "Saravane",
    "Louang Namtha": "Luang Namtha", "Attapu": "Attapeu", "Xekong": "Sekong", "Houaphan": "Sam Neua",
    "Vientiane [prefecture]": "Vientiane", "Vientiane": "Vientiane Province", "Champasak": "Champassak", "Savannakhet": "Savannakhet",
    # Cambodia
    "Siemreab": "Siem Reap", "Kampong Thum": "Kompong Thom", "Mondol Kiri": "Mondulkiri", "Preah Vihear": "Preah Vihear",
    "Kaoh Kong": "Koh Kong", "Pouthisat": "Pursat", "Batdambang": "Battambang", "Rotanokiri": "Ratanakiri", "Kracheh": "Kratie",
    "Stoeng Treng": "Stung Treng", "Stng Treng": "Stung Treng", "Kampong Cham": "Kompong Cham", "Kampong Spoe": "Kompong Speu", "Kampong Sp": "Kompong Speu",
    "Banteay Meanchey": "Banteay Meanchey", "Kampong Chhnang": "Kompong Chhnang", "Prey Veng": "Prey Veng", "Kampot": "Kampot",
    "Kandal": "Kandal", "Otdar Mean Chey": "Oddar Meanchey", "Takev": "Takeo", "Krong Preah Sihanouk": "Kompong Som",
    "Krong Pailin": "Pailin",
    # Burma
    "Tanintharyi": "Tenasserim", "Kayin": "Karen", "Bago": "Pegu", "Yangon": "Rangoon", "Ayeyarwady": "Irrawaddy", "Magway": "Magwe",
    # Malaya
    "Pulau Pinang": "Penang",
}
RVN_NAMES = {   # modern province -> 1965 province name
    "Kon Tum": "Kontum", "Gia Lai": "Pleiku", "Dak Lak": "Darlac", "Dak Nong": "Quang Duc", "Lam Dong": "Tuyen Duc",
    "Binh Phuoc": "Phuoc Long", "Dong Nai": "Bien Hoa", "Tien Giang": "Dinh Tuong", "Ben Tre": "Kien Hoa", "Tra Vinh": "Vinh Binh",
    "Can Tho": "Phong Dinh", "Hau Giang": "Chuong Thien", "Soc Trang": "Ba Xuyen", "Ca Mau": "An Xuyen",
}
CITY_RENAME = {"Ho Chi Minh City": "Saigon", "Yangon": "Rangoon", "Rangoon": "Rangoon", "Guangzhou": "Canton", "Sihanoukville": "Kompong Som",
               "Bago": "Pegu", "Mawlamyine": "Moulmein", "Dawei": "Tavoy", "Myeik": "Mergui", "Pyin Oo Lwin": "Maymyo", "George Town": "George Town",
               "Xianggang": "Hong Kong", "Thanh Pho Ho Chi Minh": "Saigon", "Krong Kaoh Kong": "Koh Kong", "Naypyidaw": "Pyinmana", "Nay Pyi Taw": "Pyinmana"}


def fold(s):
    if s is None:
        return ""
    s = s.replace("Đ", "D").replace("đ", "d").replace("Ð", "D").replace("œ", "oe").replace("Œ", "OE")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.encode("ascii", "ignore").decode("ascii")
    return " ".join(s.split())


def load_places():
    sf = shapefile.Reader(NEV + "/10m_cultural/ne_10m_populated_places", encoding="utf-8", encodingErrors="replace")
    fields = [f[0] for f in sf.fields[1:]]
    out = []
    for i in range(len(sf)):
        rec = dict(zip(fields, sf.record(i)))
        lon, lat = rec.get("LONGITUDE"), rec.get("LATITUDE")
        if lon is None or not (LON_LEFT < lon < LON_RIGHT and LAT_BOT < lat < LAT_TOP):
            continue
        nm = fold(rec.get("NAMEASCII") or rec.get("NAME"))
        nm = CITY_RENAME.get(nm, nm)
        x, y = ll2xy(lon, lat)
        out.append(dict(name=nm, a3=rec.get("ADM0_A3"), pop=int(rec.get("POP_MAX") or 0), cls=rec.get("FEATURECLA"),
                        x=float(x), y=float(y), lon=lon, lat=lat, rank=int(rec.get("SCALERANK") or 9)))
    return out


def raster_geojson(path):
    """Label raster (1..n) and names for the polygons of a geoBoundaries file that touch the frame."""
    import cv2
    g = json.load(open(path))
    lab = np.zeros((H, W), np.int32)
    names = []
    for f in g["features"]:
        geom = f["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        rings = []
        for poly in polys:
            ring = np.asarray(poly[0], dtype=np.float64)
            if ring[:, 0].max() < LON_LEFT or ring[:, 0].min() > LON_RIGHT or ring[:, 1].max() < LAT_BOT or ring[:, 1].min() > LAT_TOP:
                continue
            x, y = ll2xy(ring[:, 0], ring[:, 1])
            rings.append(np.round(np.stack([x, y], 1)).astype(np.int32).reshape(-1, 1, 2))
        if not rings:
            continue
        names.append(f["properties"].get("shapeName") or "")
        for rg in rings:
            cv2.fillPoly(lab, [rg], len(names))
    return lab, names


MMR_NAMES = {"Bago": "Pegu", "Taungoo": "Toungoo", "Pyay": "Prome", "Thayarwady": "Tharrawaddy", "Hpa-An": "Pa-an", "Mawlamyine": "Moulmein",
             "Dawei": "Tavoy", "Myeik": "Mergui", "Kawthoung": "Victoria Point", "Pyinoolwin": "Maymyo", "Magway": "Magwe", "Det Khi Na": "Pyinmana",
             "Oke Ta Ra": "Pyinmana", "Hpapun": "Papun", "Puta-O": "Putao", "Loilen": "Loilem", "Yangon (East)": "Rangoon", "Yangon (North)": "Rangoon",
             "Yangon (South)": "Rangoon", "Yangon (West)": "Rangoon"}


_ETH = ["zhuangzu", "hanizhu", "hanizu", "miaozhu", "miaozu", "yaozhu", "yaozu", "daizhu", "daizu", "yizhu", "yizu", "lahuzhu", "lahuzu", "laguzu", "buyizu",
        "dongzu", "huizu", "baizu", "maonanzu", "shuizu", "blangzu", "wazu", "lizu", "gezu", "ezu", "zizhixian"]


def county_name(raw):
    """'Jinghongshi' -> 'Jinghong', 'Mojianghanizuzizhixian' -> 'Mojiang'."""
    n = (raw or "").lower()
    cut = len(n)
    for tok in _ETH:
        i = n.find(tok, 3)
        if i >= 3:
            cut = min(cut, i)
    n = n[:cut]
    for suf in ("tequ", "xian", "hsi", "shi"):
        if n.endswith(suf) and len(n) - len(suf) >= 3:
            n = n[: -len(suf)]
            break
    return n.capitalize()


def largest_component_fix(lab_img, mask, ids):
    """Make every label in ids 4-connected: stray fragments go to the neighbouring label with the longest border."""
    changed = True
    it = 0
    S4 = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
    while changed and it < 6:
        changed = False
        it += 1
        objs = ndi.find_objects(lab_img)
        for i in ids:
            if i - 1 >= len(objs) or objs[i - 1] is None:
                continue
            sl = objs[i - 1]
            sl = (slice(max(0, sl[0].start - 1), min(H, sl[0].stop + 1)), slice(max(0, sl[1].start - 1), min(W, sl[1].stop + 1)))
            sub = lab_img[sl] == i
            cl, n = ndi.label(sub, structure=S4)
            if n <= 1:
                continue
            sizes = ndi.sum(sub, cl, index=np.arange(1, n + 1))
            keep = 1 + int(np.argmax(sizes))
            view = lab_img[sl]
            mview = mask[sl]
            for c in range(1, n + 1):
                if c == keep:
                    continue
                frag = cl == c
                ring = ndi.binary_dilation(frag, structure=S4) & ~frag & mview
                nb = view[ring]
                nb = nb[(nb != i) & (nb > 0)]
                if len(nb) == 0:
                    continue          # an island fragment of the same unit: leave it
                tgt = np.bincount(nb).argmax()
                view[frag] = tgt
                changed = True
    return lab_img


def main():
    r = np.load(cpath("rivers.npz"))
    land = r["land"].copy()
    lake = r["lake"]
    land[:, :WALL] = False
    land[:, W - WALL:] = False
    b = np.load(cpath("base.npz"))
    meta = json.load(open(cpath("base_meta.json")))
    adm = meta["admin"]
    ctr = meta["countries"]
    a_lab = b["a_lab"]
    have = a_lab > 0
    idx = ndi.distance_transform_edt(~have, return_distances=False, return_indices=True)
    a_lab = np.where(land, a_lab[idx[0], idx[1]], 0)
    yy, xx = np.mgrid[0:H, 0:W]
    lon, lat = xy2ll(xx + 0.5, yy + 0.5)

    # ---- units: start from admin-1 ---------------------------------------------------------------
    units = {}     # uid -> dict(tag, name, a3, src)
    unit = np.zeros((H, W), np.int32)
    next_uid = [1]

    def new_unit(mask, tag, name, a3, keep=False):
        u = next_uid[0]
        next_uid[0] += 1
        unit[mask] = u
        units[u] = dict(tag=tag, name=name, a3=a3, keep=keep)
        return u

    tag_of = {"LAO": "LAO", "KHM": "CAM", "THA": "SIA", "MMR": "FIL", "MYS": "FIL", "CHN": "PRC", "HKG": "FIL", "MAC": "FIL", "USA": "USA", "PGA": "FIL"}
    hk_mask = np.zeros((H, W), bool)
    by_name = {}
    for i, d in enumerate(adm):
        m = a_lab == i + 1
        if not m.any():
            continue
        a3 = d["a3"]
        nm = fold(d["name"] or d["name_en"] or "")
        nm = RENAME.get(nm, nm)
        if a3 == "HKG":
            hk_mask |= m
            continue
        if a3 == "VNM":
            cy = lat[m].mean()
            tag = "VIN" if cy > 17.05 else "RVN"
            if tag == "RVN":
                nm = RVN_NAMES.get(nm, nm)
        elif a3 in tag_of:
            tag = tag_of[a3]
        else:
            # stray labels (e.g. India/Indonesia slivers): give them to the nearest valid neighbour later
            tag = "?"
        if a3 == "LAO" and nm in ("Sam Neua", "Phongsaly"):
            tag = "PTL"
        u = new_unit(m, tag, nm, a3, keep=nm in ("Da Nang", "Macau", "Hanoi", "Saigon", "Haiphong", "Bangkok Metropolis", "Vientiane") or a3 == "USA")
        by_name[(tag, nm)] = u
    if hk_mask.any():
        by_name[("FIL", "Hong Kong")] = new_unit(hk_mask, "FIL", "Hong Kong", "HKG", keep=True)

    # China: county raster, used later to give split states natural borders
    cn_lab, cn_names = raster_geojson(DATA + "/gb/CHN-ADM2.geojson")
    have_c = cn_lab > 0
    idxc = ndi.distance_transform_edt(~have_c, return_distances=False, return_indices=True)
    cn_full = cn_lab[idxc[0], idxc[1]]

    # DMZ: the part of Quang Tri north of the 17th parallel belongs to the North
    qt = by_name.get(("RVN", "Quang Tri"))
    qb = by_name.get(("VIN", "Quang Binh"))
    if qt and qb:
        dmz = np.interp(lon, [106.00, 106.76, 106.83, 106.95, 107.05, 107.20], [16.96, 16.96, 16.99, 17.02, 17.01, 17.02])
        m = (unit == qt) & (lat > dmz)
        print("DMZ: moving", int(m.sum()), "px of Quang Tri to Quang Binh")
        unit[m] = qb

    # stamped islands
    stamps = {
        "Pattle Island (Crescent Group)": ("RVN", "Crescent Group", None),
        "Woody Island (Amphitrite Group)": ("PRC", "Amphitrite Group", None),
        "Con Co": ("VIN", None, "Quang Binh"),
        "Bach Long Vi": ("VIN", None, "Haiphong"),
        "Phu Quy": ("RVN", None, "Binh Thuan"),
        "Tho Chu": ("RVN", None, "Kien Giang"),
    }
    lab_land, _ = ndi.label(land, structure=np.ones((3, 3)))
    for nm, la, lo, rad in meta["notable"]:
        x, y = ll2xy(lo, la)
        comp = lab_land[int(y), int(x)]
        if comp == 0:
            print("  stamp missing:", nm)
            continue
        m = lab_land == comp
        if m.sum() > 400:
            print("  stamp merged with a larger island, skipped:", nm)
            continue
        tag, sname, attach = stamps[nm]
        if attach:
            unit[m] = by_name[(tag, attach)]
        else:
            key = (tag, sname)
            if key in by_name:
                unit[m] = by_name[key]
            else:
                by_name[key] = new_unit(m, tag, sname, "", keep=True)
    # remaining Spratly label pixels not on a stamp
    # stray '?' units -> nearest proper unit
    bad = [u for u, d in units.items() if d["tag"] == "?"]
    if bad:
        badm = np.isin(unit, bad)
        print("stray-label px reassigned:", int(badm.sum()))
        good = (unit > 0) & ~badm
        idx = ndi.distance_transform_edt(~good, return_distances=False, return_indices=True)
        unit[badm] = unit[idx[0], idx[1]][badm]
        for u in bad:
            del units[u]
    assert (unit[land] > 0).all()

    def a0(tag):
        return A0_CORE * PERIPHERY.get(tag, 1.0)

    # ---- filler: one unit per filler area (Burma split in three, Malaya, Hong Kong, Macau) ---------------------
    fil = [u for u, d in units.items() if d["tag"] == "FIL"]
    film = np.isin(unit, fil)
    hk = unit == by_name.get(("FIL", "Hong Kong"), -1)
    mac = np.isin(unit, [u for u, d in units.items() if d["a3"] == "MAC"])
    mys = np.isin(unit, [u for u, d in units.items() if d["a3"] == "MYS"])
    for u in fil:
        del units[u]
    unit[film] = 0
    groups = [("Hong Kong", hk), ("Macau", mac & ~hk), ("Malaya", mys & ~hk & ~mac)]
    rest = film & ~hk & ~mac & ~mys
    groups += [("Upper Burma", rest & (lat >= 21.0)), ("Lower Burma", rest & (lat < 21.0) & (lat >= 16.3)), ("Tenasserim", rest & (lat < 16.3))]
    for nm, m in groups:
        if m.any():
            by_name[("FIL", nm)] = new_unit(m, "FIL", nm, "", keep=True)
    print("filler units:", [(nm, int(m.sum())) for nm, m in groups])

    # ---- Viet Cong base areas: carved out of South Vietnamese states (owners change by scenario) -------------------
    rvn = np.isin(unit, [u for u, d in units.items() if d["tag"] == "RVN"])
    tn = by_name.get(("RVN", "Tay Ninh"))
    wzc = (unit == tn) & (lat > 11.47) if tn else np.zeros((H, W), bool)
    umin = rvn & (((lon - 104.98) / 0.30) ** 2 + ((lat - 9.42) / 0.30) ** 2 < 1.0)
    for nm, m in (("War Zone C", wzc), ("U Minh Forest", umin & ~wzc)):
        if m.sum() > 200:
            by_name[("RVN", nm)] = new_unit(m, "RVN", nm, "VNM", keep=True)
            print(f"  carved {nm}: {int(m.sum())} px")
        else:
            print(f"  could not carve {nm}")

    # ---- merge small units ------------------------------------------------------------------------
    S4 = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
    for _round in range(6):
        areas = np.bincount(unit.ravel(), minlength=next_uid[0])
        merged = 0
        # adjacency (shared border lengths)
        pairs = {}
        for dy, dx in ((0, 1), (1, 0)):
            a = unit[: H - dy, : W - dx]
            c = unit[dy:, dx:]
            ok = (a != c) & (a > 0) & (c > 0)
            pa, pc = a[ok], c[ok]
            key = np.minimum(pa, pc).astype(np.int64) * 100000 + np.maximum(pa, pc)
            uq, cn = np.unique(key, return_counts=True)
            for k, n in zip(uq, cn):
                pairs[int(k)] = pairs.get(int(k), 0) + int(n)
        nbrs = {}
        for k, n in pairs.items():
            a, c = divmod(k, 100000)
            nbrs.setdefault(a, {})[c] = n
            nbrs.setdefault(c, {})[a] = n
        for u in sorted(units, key=lambda u: areas[u]):
            d = units[u]
            if d.get("keep") or areas[u] == 0:
                continue
            if areas[u] / a0(d["tag"]) >= 2.6:
                continue
            cands = [(n, v) for v, n in nbrs.get(u, {}).items() if v in units and units[v]["tag"] == d["tag"] and areas[v] > 0]
            if not cands:
                continue
            # prefer a neighbour that is itself not huge; otherwise the longest border
            cands.sort(key=lambda t: (-(t[0] / (1 + 0.00002 * areas[t[1]]))))
            v = cands[0][1]
            unit[unit == u] = v
            areas[v] += areas[u]
            areas[u] = 0
            if d["name"] == "Phnom Penh":
                units[v]["name"] = "Phnom Penh"
            del units[u]
            merged += 1
        if merged == 0:
            break
    print("units after merging:", len(units))

    # ---- split large units ------------------------------------------------------------------------
    places = load_places()
    areas = np.bincount(unit.ravel(), minlength=next_uid[0])
    rng = np.random.default_rng(7)
    for u in list(units):
        d = units[u]
        core = d["tag"] in ("VIN", "RVN", "LAO", "PTL", "CAM", "SIA")
        if d["tag"] in ("FIL", "USA") or d.get("keep") and d["name"] in ("War Zone C", "U Minh Forest"):
            continue
        n = areas[u] / a0(d["tag"])
        if n <= (22 if core else 27):
            continue
        k = int(np.ceil(n / (13.0 if core else 17.0)))
        ys, xs = np.where(unit == u)
        pts = np.stack([xs, ys], 1).astype(np.float64)
        # seeds: biggest cities inside, then farthest points
        inside = [p for p in places if unit[int(p["y"]), int(p["x"])] == u]
        inside.sort(key=lambda p: -p["pop"])
        seeds = []
        for p in inside:
            c = np.array([p["x"], p["y"]])
            if all(np.hypot(*(c - s)) > 2.2 * np.sqrt(a0(d["tag"]) * 13 / np.pi) * 0.75 for s in seeds):
                seeds.append(c)
            if len(seeds) >= k:
                break
        while len(seeds) < k:
            if not seeds:
                seeds.append(pts.mean(0))
                continue
            dmin = np.min([np.hypot(pts[:, 0] - s[0], pts[:, 1] - s[1]) for s in seeds], axis=0)
            seeds.append(pts[int(np.argmax(dmin))])
        seeds = np.array(seeds)
        for it in range(12):
            dist = np.stack([np.hypot(pts[:, 0] - s[0], pts[:, 1] - s[1]) for s in seeds], 1)
            asg = dist.argmin(1)
            for j in range(k):
                if (asg == j).any():
                    seeds[j] = 0.5 * seeds[j] + 0.5 * pts[asg == j].mean(0) if it < 6 else pts[asg == j].mean(0)
        dist = np.stack([np.hypot(pts[:, 0] - s[0], pts[:, 1] - s[1]) for s in seeds], 1)
        asg = dist.argmin(1)
        if d["tag"] == "PRC":
            # snap the split to county borders: every county goes to the seed nearest to its centroid
            cl = cn_full[ys, xs]
            for cval in np.unique(cl):
                sel = cl == cval
                if sel.sum() < 40:
                    continue
                c = pts[sel].mean(0)
                asg[sel] = int(np.argmin(np.hypot(seeds[:, 0] - c[0], seeds[:, 1] - c[1])))
            # re-centre the seeds on the county groups and assign once more for balance
            for j in range(k):
                if (asg == j).any():
                    seeds[j] = pts[asg == j].mean(0)
            for cval in np.unique(cl):
                sel = cl == cval
                if sel.sum() < 40:
                    continue
                c = pts[sel].mean(0)
                asg[sel] = int(np.argmin(np.hypot(seeds[:, 0] - c[0], seeds[:, 1] - c[1])))
        new_ids = []
        for j in range(k):
            m = np.zeros((H, W), bool)
            sel = asg == j
            if not sel.any():
                continue
            m[ys[sel], xs[sel]] = True
            nu = new_unit(m, d["tag"], d["name"], d["a3"])
            units[nu]["parent"] = d["name"]
            new_ids.append(nu)
        del units[u]
        largest_component_fix(unit, land, new_ids)
        # names: biggest city in each part; the part holding the unit's biggest city keeps the unit name (core countries)
        ucx, ucy = pts[:, 0].mean(), pts[:, 1].mean()
        used = set()
        top_city = inside[0]["name"] if inside else None
        for nu in new_ids:
            m = unit == nu
            if not m.any():
                del units[nu]
                continue
            cs = [p for p in inside if m[int(p["y"]), int(p["x"])]]
            cs.sort(key=lambda p: -p["pop"])
            yy_, xx_ = np.where(m)
            cx, cy = xx_.mean(), yy_.mean()
            ang = np.degrees(np.arctan2(-(cy - ucy), cx - ucx))
            direction = "East" if -45 <= ang < 45 else "North" if 45 <= ang < 135 else "South" if -135 <= ang < -45 else "West"
            if cs and core and cs[0]["name"] == top_city and d["name"] not in used:
                nm = d["name"]
            elif cs and cs[0]["name"] not in used:
                nm = cs[0]["name"]
            elif d["tag"] == "PRC" and county_name(cn_names[int(np.bincount(cn_full[m]).argmax()) - 1]) not in used and len(county_name(cn_names[int(np.bincount(cn_full[m]).argmax()) - 1])) >= 3:
                nm = county_name(cn_names[int(np.bincount(cn_full[m]).argmax()) - 1])
            else:
                nm = f"{d['name']} ({direction})"
                c2 = 2
                while nm in used:
                    nm = f"{d['name']} ({direction} {c2})"
                    c2 += 1
            used.add(nm)
            units[nu]["name"] = nm
    print("units after splitting:", len(units))

    # make all units 4-connected where possible (island parts are allowed)
    largest_component_fix(unit, land, list(units))

    # ---- renumber: states ordered by country then north->south ---------------------------------------
    order_tag = ["VIN", "RVN", "LAO", "PTL", "CAM", "SIA", "PRC", "USA", "FIL"]
    info = []
    for u, d in units.items():
        m = unit == u
        if not m.any():
            continue
        ys, xs = np.where(m)
        info.append((order_tag.index(d["tag"]), ys.mean(), u))
    info.sort()
    state = np.zeros((H, W), np.int32)
    states = []
    for sid, (_, _, u) in enumerate(info, start=1):
        m = unit == u
        state[m] = sid
        ys, xs = np.where(m)
        d = units[u]
        states.append(dict(id=sid, tag=d["tag"], name=d["name"], area=int(m.sum()), cx=float(xs.mean()), cy=float(ys.mean()),
                           a0=float(a0(d["tag"])), parent=d.get("parent")))
    # unique names
    seen = {}
    for s in states:
        base = s["name"]
        if base in seen:
            seen[base] += 1
            s["name"] = f"{base} ({s['tag']})" if seen[base] == 2 else f"{base} {seen[base]}"
        else:
            seen[base] = 1
    # the walls sealing the west and east edges against the horizontal wrap-around (stage 4 makes their provinces):
    # impassable land with no owner, like the filler, in two states numbered after all the others so no state id moves.
    # They were lakes until December 2026, but ships sail through lakes, and a fleet with a task force in a lake crashed
    # the game (1.20).
    for nm, x0, x1 in (("West Map Edge", 0, WALL), ("East Map Edge", W - WALL, W)):
        states.append(dict(id=len(states) + 1, tag="FIL", name=nm, area=int(H * WALL), cx=float((x0 + x1 - 1) / 2), cy=float((H - 1) / 2),
                           a0=float(a0("FIL")), parent=None, wall=True))
    print("states:", len(states))
    import collections
    c = collections.Counter(s["tag"] for s in states)
    est = collections.Counter()
    for s in states:
        est[s["tag"]] += s["area"] / s["a0"]
    for t in order_tag:
        print(f"  {t}: {c[t]:3d} states, ~{est[t]:.0f} provinces")
    print("  total est. land provinces:", round(sum(est.values())))
    sm = sorted(states, key=lambda s: s["area"] / s["a0"])
    print("  smallest:", [(s["name"], round(s["area"] / s["a0"], 1)) for s in sm[:10]])
    print("  largest:", [(s["name"], round(s["area"] / s["a0"], 1)) for s in sm[-8:]])

    np.savez_compressed(cpath("states.npz"), state=state, land=land, lake=lake)
    json.dump(dict(states=states, places=places), open(cpath("states.json"), "w"), ensure_ascii=False, indent=1)

    # debug view
    from PIL import Image
    rngc = np.random.default_rng(3)
    base_col = {"VIN": (200, 60, 60), "RVN": (230, 200, 60), "LAO": (120, 170, 220), "PTL": (190, 90, 160), "CAM": (150, 110, 200), "SIA": (90, 180, 120),
                "PRC": (210, 120, 110), "USA": (60, 90, 170), "FIL": (150, 150, 140)}
    lut = np.zeros((len(states) + 1, 3), np.uint8)
    for s in states:
        j = rngc.integers(-28, 28, 3)
        lut[s["id"]] = np.clip(np.array(base_col[s["tag"]]) + j, 0, 255)
    img = lut[state]
    img[~land] = (40, 60, 110)
    img[lake] = (70, 120, 200)
    edge = (state != np.roll(state, 1, 0)) | (state != np.roll(state, 1, 1))
    img[edge & land] = (img[edge & land] * 0.55).astype(np.uint8)
    Image.fromarray(img).save(cpath("dbg_states.png"))


if __name__ == "__main__":
    main()
