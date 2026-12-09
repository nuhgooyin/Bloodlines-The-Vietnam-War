"""Population of every land province for each bookmark, from the period census tables in hist_data.py.

Each census unit (a province of its day) is tied to today's admin-1 units (the *_MAP tables). Its people are split
into towns (placed where they are) and the rest, which is spread over the unit's provinces by area x terrain weight.
"""
import collections
import json
import numpy as np
from scipy import ndimage as ndi

import hist_data as HD
from cfg import cpath
from s03_states import fold

DATES = HD.DATES
# towns that are census units of their own (or most of one): never placed again as towns
CITY_TOWNS = {"Hanoi", "Haiphong", "Saigon", "Da Nang", "Hue", "Da Lat", "Cam Ranh", "Vung Tau", "Phnom Penh", "Bangkok"}


def _interp(y, pts):
    """Exponential interpolation (or extrapolation from the nearest pair) through [(year, value), ...]."""
    pts = sorted(pts)
    if y <= pts[0][0]:
        (y0, v0), (y1, v1) = pts[0], pts[1]
    elif y >= pts[-1][0]:
        (y0, v0), (y1, v1) = pts[-2], pts[-1]
    else:
        for (y0, v0), (y1, v1) in zip(pts[:-1], pts[1:]):
            if y0 <= y <= y1:
                break
    r = np.log(v1 / v0) / (y1 - y0)
    return float(v0 * np.exp(r * (y - y0)))


def rvn_table():
    """1968 population of every South Vietnamese unit (persons), missing 1968 figures filled from the region totals in
    proportion to the 1967 and 1969 figures (the 1967 figure alone where 1969 is missing too)."""
    out = {}
    for reg, tot in HD.RVN_REGION_TOTAL.items():
        rows = [r for r in HD.RVN_ROWS if r[1] == reg]
        known = sum(r[4] for r in rows if r[4] is not None)
        miss = [r for r in rows if r[4] is None]
        base = {r[0]: (r[3] + r[5]) / 2 if r[5] is not None else r[3] for r in miss}
        rest = tot[1] - known
        for r in rows:
            out[r[0]] = (r[4] if r[4] is not None else rest * base[r[0]] / sum(base.values())) * 1000.0
    return out


def unit_tables():
    """country -> dict(units={unit: {date: persons}}, map={unit: {adm1: share or None}}, tags=..., a3=..., cities={unit: (lat, lon)})"""
    C = {}
    # ---- North Vietnam
    u = {k: {d: v * HD.DRV_NATIONAL[d] / HD.DRV_1960_TOTAL for d in DATES} for k, v in HD.DRV_1960.items()}
    C["VIN"] = dict(units=u, map=HD.DRV_MAP, tags={"VIN"}, a3="VNM",
                    cities={"Hanoi (city)": (21.03, 105.85), "Haiphong (city)": (20.86, 106.68)})
    # ---- South Vietnam
    t68 = rvn_table()
    nat68 = sum(t68.values())
    u = {}
    for d in DATES:
        if d == "1968.1.1":
            for k, v in t68.items():
                u.setdefault(k, {})[d] = v
            continue
        fixed = {k: v[d] for k, v in HD.RVN_CITY_BY_DATE.items()}
        rest_target = HD.RVN_NATIONAL[d] - sum(fixed.values())
        rest68 = sum(v for k, v in t68.items() if k not in fixed)
        for k, v in t68.items():
            u.setdefault(k, {})[d] = fixed[k] if k in fixed else v * rest_target / rest68
    C["RVN"] = dict(units=u, map=HD.RVN_MAP, tags={"RVN"}, a3="VNM",
                    cities={"Saigon": (10.78, 106.70), "Da Nang": (16.07, 108.21), "Hue": (16.46, 107.59), "Da Lat": (11.94, 108.44),
                            "Cam Ranh": (11.92, 109.16), "Vung Tau": (10.35, 107.08)})
    # ---- Laos
    s62 = sum(HD.LAOS_1962.values())
    u = {k: {d: v * HD.LAOS_NATIONAL[d] / s62 for d in DATES} for k, v in HD.LAOS_1962.items()}
    C["LAOS"] = dict(units=u, map=HD.LAOS_MAP, tags={"LAO", "PTL"}, a3="LAO", cities={})
    # ---- Cambodia: 1962 census to the 1971 estimate; 1954 back from 1962 at the 1950-62 growth rate
    u = {}
    for k, v in HD.CAM_1962.items():
        v71 = HD.CAM_1971.get(k, HD.CAM_1971["Kampot"] * v / HD.CAM_1962["Kampot"])
        u[k] = {}
        for d in DATES:
            y = HD.YEAR[d]
            u[k][d] = v * np.exp(-HD.CAM_1954_GROWTH * (HD.CAM_CENSUS_YEAR - y)) if y < HD.CAM_CENSUS_YEAR else \
                _interp(y, [(HD.CAM_CENSUS_YEAR, v), (HD.CAM_EST_YEAR, v71)])
    C["CAM"] = dict(units=u, map=HD.CAM_MAP, tags={"CAM"}, a3="KHM",
                    cities={"Phnom Penh": (11.56, 104.92), "Kep": (10.48, 104.32), "Sihanoukville": (10.63, 103.50)})
    # ---- Thailand: 1960 and 1970 censuses; 1954 = 1960 shares scaled to the national figure taken back at the 1960-70 rate
    y0, y1 = HD.THA_CENSUS_YEARS
    n60 = sum(a for a, b in HD.THA_1960_1970.values()) * 1000.0
    n70 = sum(b for a, b in HD.THA_1960_1970.values()) * 1000.0
    n54 = _interp(HD.YEAR["1954.7.22"], [(y0, n60), (y1, n70)])
    u = {}
    for k, (a, b) in HD.THA_1960_1970.items():
        u[k] = {"1954.7.22": a * 1000.0 * n54 / n60}
        for d in DATES[1:]:
            u[k][d] = _interp(HD.YEAR[d], [(y0, a * 1000.0), (y1, b * 1000.0)])
    m = {k: ({x: None for x in HD.THA_SPLITS[k]} if k in HD.THA_SPLITS else {k: 1}) for k in HD.THA_1960_1970}
    C["SIA"] = dict(units=u, map=m, tags={"SIA"}, a3="THA", cities={})
    # ---- China: the provinces' census figures times their share on the map
    u, m = {}, {}
    for k, (c53, c64, c82, share, adms) in HD.PRC_CENSUS.items():
        pts = list(zip(HD.PRC_CENSUS_YEARS, (c53, c64, c82)))
        u[k] = {d: share * _interp(HD.YEAR[d], pts) for d in DATES}
        m[k] = {a: None for a in adms}
    C["PRC"] = dict(units=u, map=m, tags={"PRC"}, a3="CHN", cities={})
    return C


def compute(P, prov, states, places, prov_at, exclude_states=()):
    """{province id: {date: persons}} for every land province of the census countries (none in exclude_states)."""
    st_by_id = {s["id"]: s for s in states}
    meta = json.load(open(cpath("base_meta.json")))
    adm = meta["admin"]
    a_lab = np.load(cpath("base.npz"))["a_lab"]
    names = [None] + [fold(d["name"]) for d in adm]
    a3s = [None] + [d["a3"] for d in adm]
    N = len(P)
    tags = [None] + [st_by_id[p["state"]]["tag"] if p["type"] == "land" else None for p in P]
    area = np.array([0] + [p["area"] for p in P], dtype=np.float64)
    wt = np.array([0.0] + [p["area"] * HD.TERRAIN_WEIGHT.get(p["terrain"], 1.0) if p["type"] == "land" and p["state"] not in exclude_states else 0.0
                           for p in P])
    out = collections.defaultdict(lambda: {d: 0.0 for d in DATES})
    report = {}
    for cname, C in unit_tables().items():
        # today's admin-1 of every province of the country (by majority of its pixels among this country's units;
        # border slivers take the nearest unit of the country)
        ids = [i + 1 for i, a in enumerate(a3s[1:]) if a == C["a3"]]
        lab = np.where(np.isin(a_lab, ids), a_lab, 0)
        idx = ndi.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
        lab = lab[idx[0], idx[1]]
        mine = np.array([t in C["tags"] for t in tags])
        sel = mine[prov]
        key = prov[sel].astype(np.int64) * (len(names) + 1) + lab[sel]
        kv, kc = np.unique(key, return_counts=True)
        best = {}
        by_adm = collections.defaultdict(dict)      # admin-1 -> {province: share of the province's pixels}
        npx = collections.Counter()
        for k_, c_ in zip(kv.tolist(), kc.tolist()):
            npx[k_ // (len(names) + 1)] += c_
        for k_, c_ in zip(kv.tolist(), kc.tolist()):
            p_, l_ = divmod(k_, len(names) + 1)
            if wt[p_] > 0:
                by_adm[names[l_]][p_] = c_ / npx[p_]
            if c_ > best.get(p_, (0, 0))[0]:
                best[p_] = (c_, l_)
        pid_adm = {p_: names[l_] for p_, (c_, l_) in best.items()}
        # check the unit maps against the admin-1 names present
        for un, mp in C["map"].items():
            for a in mp:
                if a not in by_adm:
                    raise SystemExit(f"population: {cname} unit {un} maps to {a!r}, which has no province of {sorted(C['tags'])}")
        # towns: assigned to the unit that sends the most people to their admin-1
        contrib = collections.defaultdict(dict)
        for un, mp in C["map"].items():
            fixed = sum(v for v in mp.values() if v is not None)
            for a, v in mp.items():
                contrib[a][un] = C["units"][un][DATES[2]] * (v if v is not None else (1 - fixed) / max(1, sum(1 for x in mp.values() if x is None)))
        towns = collections.defaultdict(list)       # unit -> [(pid, people c. 1960)]
        for pl in places:
            if pl["name"] not in HD.TOWNS_1960 or pl["name"] in CITY_TOWNS or not pl.get("prov") or pl["prov"] not in pid_adm:
                continue
            pop, _ = HD.TOWNS_1960[pl["name"]]
            a = pid_adm[pl["prov"]]
            if not contrib.get(a):
                continue
            un = max(contrib[a], key=contrib[a].get)
            if un in C["cities"]:
                continue
            towns[un].append((pl["prov"], pop * 1000.0))
        for d in DATES:
            for un, mp in C["map"].items():
                total = C["units"][un][d]
                if un in C["cities"]:
                    la, lo = C["cities"][un]
                    pid = None
                    for t_ in C["tags"]:
                        pid = pid or prov_at(la, lo, tag=t_, maxr=40)
                    assert pid, (cname, un)
                    out[pid][d] += total
                    continue
                # towns take their c. 1960 share of the unit (as of the 1960s figure), at most 60 %
                ref = C["units"][un][DATES[1]]
                tw = towns.get(un, [])
                fr = [min(0.6, p_ / ref) for _, p_ in tw]
                if sum(fr) > 0.6:
                    fr = [f * 0.6 / sum(fr) for f in fr]
                for (pid, _), f in zip(tw, fr):
                    out[pid][d] += f * total
                rural = total * (1 - sum(fr))
                fixed = {a: v for a, v in mp.items() if v is not None}
                free = [a for a, v in mp.items() if v is None]
                parts = {a: rural * v for a, v in fixed.items()}
                if free:
                    rest = rural * (1 - sum(fixed.values()))
                    fw = {a: sum(wt[p] * f_ for p, f_ in by_adm.get(a, {}).items()) for a in free}
                    for a in free:
                        parts[a] = rest * fw[a] / sum(fw.values()) if sum(fw.values()) else 0.0
                for a, ppl in parts.items():
                    pids = list(by_adm.get(a, {}))
                    if not pids:
                        continue
                    ws = np.array([wt[p] * by_adm[a][p] for p in pids])
                    ws = ws / ws.sum() if ws.sum() else np.full(len(pids), 1.0 / len(pids))
                    for p, w_ in zip(pids, ws):
                        out[p][d] += ppl * w_
        report[cname] = {d: sum(C["units"][un][d] for un in C["units"]) for d in DATES}
    return dict(out), report
