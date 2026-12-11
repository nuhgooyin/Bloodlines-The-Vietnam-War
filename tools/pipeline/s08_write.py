"""Stage 8: write every text file of the mod (map data, history, common, localisation)."""
import os
import json
import math
import shutil
import numpy as np
from scipy import ndimage as ndi
from cfg import *
from scen_data import *
from s06_scenario import island_coords
import retime
import war
import ideology
import tutorial
import forces
from war_data import LAWS, US_COMMITMENT, US_COMMITMENT_COOLDOWN, US_COMMITMENT_HIST, US_SCALE_BACK_HIST

VERSION = "0.4.4"
MOD_TITLE = "Indochina Map (Vietnam War)"
BUILDING_KEYS = ("industrial_complex", "arms_factory", "dockyard", "air_base", "anti_air_building")
rng = np.random.default_rng(1965)


def w(path, text, crlf=False, bom=False):
    full = os.path.join(MOD, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    if crlf:
        text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    data = text.encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    with open(full, "wb") as f:
        f.write(data)


def safe(name):
    return "".join(ch if ch.isalnum() or ch in " -_()" else "" for ch in name).strip()


def fps(pts, k, first=None):
    """Farthest-point sample k indices from pts (n,2)."""
    n = len(pts)
    if n == 0:
        return []
    if n <= k:
        return list(range(n)) + [int(i) for i in rng.integers(0, n, k - n)]
    i0 = int(rng.integers(0, n)) if first is None else first
    out = [i0]
    d = np.hypot(pts[:, 0] - pts[i0, 0], pts[:, 1] - pts[i0, 1])
    for _ in range(k - 1):
        j = int(np.argmax(d))
        out.append(j)
        d = np.minimum(d, np.hypot(pts[:, 0] - pts[j, 0], pts[:, 1] - pts[j, 1]))
    return out


def main():
    Wd = np.load(cpath("world.npz"))
    prov = Wd["prov"]
    wj = json.load(open(cpath("world.json")))
    P = wj["provinces"]
    sc = json.load(open(cpath("scenario.json")))
    states = sc["states"]
    regions = sc["regions"]
    TAGS = sc["tags"]
    hm = np.load(cpath("heightmap.npy"))
    N = len(P)
    types = [None] + [p["type"] for p in P]
    st_by_id = {s["id"]: s for s in states}

    if os.path.isdir(MOD):
        shutil.rmtree(MOD)
    os.makedirs(MOD)

    def world(x, y):
        """pixel (col,row) -> game X, Z."""
        return x + 0.5, H - (y + 0.5)

    def height(x, y):
        return max(float(hm[int(y), int(x)]), 95.0) / 10.0

    # =============================== map/ =========================================================
    lines = ["0;0;0;0;land;false;unknown;0"]
    for p in P:
        r, g, b = p["rgb"]
        lines.append(f"{p['id']};{r};{g};{b};{p['type']};{'true' if p['coastal'] else 'false'};{p['terrain']};{p['continent']}")
    w("map/definition.csv", "\n".join(lines) + "\n", crlf=True)

    w("map/default.map", '''definitions = "definition.csv"
provinces = "provinces.bmp"
positions = "positions.txt"
terrain = "terrain.bmp"
rivers = "rivers.bmp"
heightmap = "heightmap.bmp"
tree_definition = "trees.bmp"
continent = "continent.txt"
adjacency_rules = "adjacency_rules.txt"
adjacencies = "adjacencies.csv"
#climate = "climate.txt"
ambient_object = "ambient_object.txt"
seasons = "seasons.txt"

# Define which indices in trees.bmp palette which should count as trees for automatic terrain assignment
tree = { 3 4 7 10 }
''', crlf=True)
    w("map/continent.txt", "continents = {\n\teurope\n\tnorth_america\n\tsouth_america\n\taustralia\n\tafrica\n\tasia\n\tmiddle_east\n}\n", crlf=True)
    w("map/adjacency_rules.txt", "")
    # the decorative map frame, moved and scaled to this map's size
    fs = 100.0 * W / 5632.0
    w("map/ambient_object.txt", f'''type={{
	type="frame_border_entity"
	use_animation=no
	scale={fs:.6f}
	always_visible=yes
	object={{
		name="frame_border_entity_top"
		position={{
			0.000 0.000 {H + 137 * W / 5632.0:.3f}
		}}
		rotation={{
			0.000 0.000 0.000
		}}
	}}
}}
type={{
	type="frame_border_bottom_entity"
	use_animation=no
	scale={fs:.6f}
	always_visible=yes
	object={{
		name="frame_border_bottom_entity_bottom"
		position={{
			0.000 0.000 {-138 * W / 5632.0:.3f}
		}}
		rotation={{
			0.000 0.000 0.000
		}}
	}}
}}
''', crlf=True)
    adj_lines = ["From;To;Type;Through;start_x;start_y;stop_x;stop_y;adjacency_rule_name;Comment"]
    for s in sc["straits"]:
        adj_lines.append(f"{s['a']};{s['b']};sea;{s['through']};-1;-1;-1;-1;;{s['name']}")
    adj_lines.append("-1;-1;-1;-1;-1;-1;-1;-1;-1")
    w("map/adjacencies.csv", "\n".join(adj_lines) + "\n", crlf=True)

    # supply nodes / railways (one line per link, highest level wins)
    w("map/supply_nodes.txt", "".join(f"1 {pid} \n" for pid in sc["supply_nodes"]), crlf=True)
    links = {}
    for r in sc["railways"]:
        for a, b in zip(r["provinces"][:-1], r["provinces"][1:]):
            k = (min(a, b), max(a, b))
            links[k] = max(links.get(k, 0), r["level"])
    w("map/railways.txt", "".join(f"{lvl} 2 {a} {b} \n" for (a, b), lvl in sorted(links.items())), crlf=True)

    # ---- per-province pixel lists ------------------------------------------------------------------
    objs = ndi.find_objects(prov)
    bnd = np.zeros((H, W), bool)
    bnd[:, 1:] |= prov[:, 1:] != prov[:, :-1]
    bnd[:, :-1] |= prov[:, 1:] != prov[:, :-1]
    bnd[1:, :] |= prov[1:, :] != prov[:-1, :]
    bnd[:-1, :] |= prov[1:, :] != prov[:-1, :]
    inner = ndi.distance_transform_edt(~bnd)
    pix = {}
    for p in P:
        sl = objs[p["id"] - 1]
        ys, xs = np.where(prov[sl] == p["id"])
        ys = ys + sl[0].start
        xs = xs + sl[1].start
        pix[p["id"]] = (ys, xs)

    def interior(pid, mind=1.5):
        ys, xs = pix[pid]
        d = inner[ys, xs]
        sel = d >= mind
        if sel.sum() < 6:
            sel = d >= min(mind, d.max())
        return ys[sel], xs[sel]

    # coast pixel pairs for coastal provinces: (land pixel, sea pixel, sea province)
    def coast_pairs(pid):
        ys, xs = pix[pid]
        out = []
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            y2, x2 = ys + dy, xs + dx
            ok = (y2 >= 0) & (y2 < H) & (x2 >= 0) & (x2 < W)
            q = prov[y2[ok], x2[ok]]
            m = np.array([types[int(v)] == "sea" for v in q], bool) if len(q) else np.zeros(0, bool)
            for yy_, xx_, y3, x3, sp in zip(ys[ok][m], xs[ok][m], y2[ok][m], x2[ok][m], q[m]):
                out.append((int(yy_), int(xx_), int(y3), int(x3), int(sp)))
        return out

    # ---- buildings.txt -------------------------------------------------------------------------------
    B = []

    def bl(state, kind, x, y, rot=None, sea=0, water=False):
        X, Z = world(x, y)
        Y = 9.5 if water else height(x, y)
        if rot is None:
            rot = float(rng.uniform(-math.pi, math.pi))
        B.append(f"{state};{kind};{X:.2f};{Y:.2f};{Z:.2f};{rot:.2f};{sea}")

    port_pos = {}
    coast_sea = {}   # coastal province -> the sea province it shares the longest coast with
    for s in states:
        sid = s["id"]
        ys = np.concatenate([interior(pid)[0] for pid in s["provinces"]])
        xs = np.concatenate([interior(pid)[1] for pid in s["provinces"]])
        if len(ys) > 900:
            sel = rng.choice(len(ys), 900, replace=False)
            ys, xs = ys[sel], xs[sel]
        pts = np.stack([xs, ys], 1).astype(np.float64)
        kinds = ["arms_factory"] * 6 + ["industrial_complex"] * 6 + ["anti_air_building"] * 3 + ["air_base", "synthetic_refinery", "fuel_silo", "radar_station",
                                                                                               "stronghold_network", "nuclear_reactor_spawn", "rocket_site_spawn"]
        idx = fps(pts, len(kinds))
        for kind, j in zip(kinds, idx):
            bl(sid, kind, pts[j, 0], pts[j, 1])
        # provincial buildings
        dock_done = False
        for pid in s["provinces"]:
            p = P[pid - 1]
            iy, ix = interior(pid, 1.0)
            ppts = np.stack([ix, iy], 1).astype(np.float64)
            kinds_p = ["bunker", "special_project_facility_spawn", "dam_spawn", "landmark_spawn", "locks_spawn"]
            # supply node sits on the province centre
            bl(sid, "supply_node", p["px"], p["py"])
            c0 = int(np.argmin(np.hypot(ppts[:, 0] - p["px"], ppts[:, 1] - p["py"])))
            jdx = fps(ppts, len(kinds_p) + 1, first=c0)[1:]
            for kind, j in zip(kinds_p, jdx):
                bl(sid, kind, ppts[j, 0], ppts[j, 1])
            if p["coastal"]:
                cp = coast_pairs(pid)
                if not cp:
                    continue
                # the sea province with the longest shared coast
                cnt = {}
                for c in cp:
                    cnt[c[4]] = cnt.get(c[4], 0) + 1
                sp = max(cnt, key=cnt.get)
                coast_sea[pid] = sp
                cps = [c for c in cp if c[4] == sp]
                best = min(cps, key=lambda c: (c[0] - p["py"]) ** 2 + (c[1] - p["px"]) ** 2)
                ly, lx, sy_, sx_, _ = best
                rot = math.atan2(-(sy_ - ly), (sx_ - lx))
                # 1.20.1: the naval base (and naval facility) stand on the naval_base_spawn position, as in the base game
                bl(sid, "naval_base_spawn", lx, ly, rot=rot, sea=sp)
                bl(sid, "floating_harbor", sx_, sy_, rot=rot, sea=pid, water=True)   # the base game: the land province served
                port_pos[pid] = (lx, ly, rot)
                others = cp if len(cp) < 3 else [cp[int(i)] for i in rng.choice(len(cp), 2, replace=False)]
                o1, o2 = others[0], others[-1]
                bl(sid, "coastal_bunker", o1[1], o1[0])
                bl(sid, "naval_supply_hub", o2[1], o2[0])
                # naval headquarters (No Compromise, No Surrender): one per coastal province, on the coast next to the port
                near = sorted(cp, key=lambda c: (c[0] - ly) ** 2 + (c[1] - lx) ** 2)
                hq = near[1] if len(near) > 1 else near[0]
                bl(sid, "naval_headquarters", hq[1], hq[0], rot=rot)
                if not dock_done:
                    bl(sid, "dockyard", lx, ly, rot=rot)
                    dock_done = True
    w("map/buildings.txt", "\n".join(B), crlf=True)   # no newline at the end: the game reads an empty last line as a bad entry
    print("buildings.txt lines:", len(B))

    # ---- unitstacks.txt ------------------------------------------------------------------------------
    U = []
    for p in P:
        pid = p["id"]
        cx, cy = p["px"], p["py"]
        ys, xs = pix[pid]
        ins = set(zip(xs.tolist(), ys.tolist())) if p["area"] < 4000 else None

        def inside(x, y):
            xi, yi = int(round(x)), int(round(y))
            if not (0 <= xi < W and 0 <= yi < H):
                return False
            return prov[yi, xi] == pid

        def put(t, dx, dy, rot):
            x, y = cx + dx, cy + dy
            if not inside(x, y):
                x, y = cx, cy
            X, Z = world(x, y)
            Y = 9.5 if p["type"] != "land" else height(x, y)
            U.append(f"{pid};{t};{X:.2f};{Y:.2f};{Z:.2f};{rot:.2f};0.00")
        r = min(3.0, max(0.8, inner[cy, cx] * 0.5))
        put(0, 0, 0, 0.0)
        for k in range(8):
            ang = k * math.pi / 4
            put(1 + k, r * math.cos(ang), -r * math.sin(ang), ang)
        put(9, 0.6 * r, 0, 0.0)
        put(10, -0.6 * r, 0, 0.0)
        for k in range(8):
            ang = k * math.pi / 4
            put(11 + k, r * math.cos(ang), -r * math.sin(ang), ang)
        if pid in port_pos:
            lx, ly, rot = port_pos[pid]
            X, Z = world(lx, ly)
            U.append(f"{pid};19;{X:.2f};9.50;{Z:.2f};{rot:.2f};0.00")
            U.append(f"{pid};20;{X:.2f};9.50;{Z:.2f};{rot:.2f};0.00")
        else:
            put(19, 0, 0.4 * r, 0.0)
            put(20, 0, 0.4 * r, 0.0)
        put(21, -0.4 * r, 0.4 * r, 0.0)
        for k in range(8):
            ang = k * math.pi / 4
            put(22 + k, r * math.cos(ang), -r * math.sin(ang), ang)
        for k in range(8):
            ang = k * math.pi / 4
            put(30 + k, r * math.cos(ang), -r * math.sin(ang), ang)
        put(38, 0, -0.5 * r, 0.0)
    w("map/unitstacks.txt", "\n".join(U) + "\n", crlf=True)
    print("unitstacks.txt lines:", len(U))

    # ---- weatherpositions.txt ------------------------------------------------------------------------
    WP = []
    for rg in regions:
        best = min(rg["provinces"], key=lambda i: (P[i - 1]["cx"] - rg["cx"]) ** 2 + (P[i - 1]["cy"] - rg["cy"]) ** 2)
        p = P[best - 1]
        X, Z = world(p["px"], p["py"])
        Y = 9.5 if p["type"] != "land" else height(p["px"], p["py"])
        WP.append(f"{rg['id']};{X:.2f};{Y:.2f};{Z:.2f};small")
        WP.append(f"{rg['id']};{X:.2f};{Y:.2f};{Z:.2f};large")
    w("map/weatherpositions.txt", "\n".join(WP) + "\n", crlf=True)

    # ---- strategic regions -----------------------------------------------------------------------------
    month_len = [30, 27, 30, 29, 30, 29, 30, 30, 29, 30, 29, 30]
    for rg in regions:
        clim = sc["climate"][rg["climate"]]
        t = ["strategic_region={", f"\tid={rg['id']}", f"\tname=\"STRATEGICREGION_{rg['id']}\"", "\tprovinces={", "\t\t" + " ".join(str(i) for i in sorted(rg["provinces"])) + " ", "\t}"]
        if rg["naval_terrain"]:
            t.append(f"\tnaval_terrain = {rg['naval_terrain']}")
        t.append("\tweather={")
        for m, (tmin, tmax, nop, rl, rh, mud) in enumerate(clim):
            if rg["kind"] == "sea":
                mud = 0.0
            t += ["\t\tperiod={", f"\t\t\tbetween={{ 0.{m} {month_len[m]}.{m} }}", f"\t\t\ttemperature={{ {tmin:.1f} {tmax:.1f} }}", f"\t\t\tno_phenomenon={nop:.3f}",
                  f"\t\t\train_light={rl:.3f}", f"\t\t\train_heavy={rh:.3f}", "\t\t\tsnow=0.000", "\t\t\tblizzard=0.000", "\t\t\tarctic_water=0.000", f"\t\t\tmud={mud:.3f}",
                  "\t\t\tsandstorm=0.000", "\t\t\tmin_snow_level=0.000", "\t\t}"]
        t += ["\t}", "}"]
        w(f"map/strategicregions/{rg['id']}-{safe(rg['name'])}.txt", "\n".join(t) + "\n", crlf=True)

    # supply areas: the supply system no longer uses them, but the base game (1.20.1) still ships one placeholder area and
    # the engine expects at least one. This mod replaces the folder (the base game's names states it does not have), so it
    # ships one of its own, like the base game's.
    w("map/supplyareas/1-SupplyArea.txt", 'supply_area={\n\tid=1\n\tname="SUPPLYAREA_1"\n\tvalue=12\n\tstates={\n\t\t1\n\t}\n}\n', crlf=True)

    # tutorial: the game reads tutorial/tutorial.txt by name at every game start, whatever replace_path says, and looks up
    # the places in it; the base game's names Eritrea (state 550), which this map does not have, and 1.20.1 crashed at
    # the start of both launches of 9 December 2026 (see tutorial.py). Its places become Quang Tri, the province across
    # the Ben Hai, Quang Tri's port and the sea from Da Nang.
    by_name = {s["name"]: s for s in states}
    for nm_ in ("Quang Tri", "Quang Binh", "Da Nang"):
        assert nm_ in by_name, f"tutorial: no state {nm_}"
    qt, qb, dn = by_name["Quang Tri"], by_name["Quang Binh"], by_name["Da Nang"]
    qt_vp = int(max(qt["vps"], key=lambda x: x[1])[0])
    qb_vp = int(max(qb["vps"], key=lambda x: x[1])[0])
    qb_other = min(int(p_) for p_ in qb["provinces"] if int(p_) != qb_vp)
    qt_port = min(int(p_) for p_ in qt["naval"] if int(p_) in coast_sea)   # naval: {"province": levels} (JSON keys)
    dn_port = min(int(p_) for p_ in dn["naval"] if int(p_) in coast_sea)
    transit = list(dict.fromkeys([coast_sea[dn_port], coast_sea[qt_port]]))
    w("tutorial/tutorial.txt", tutorial.build(qt["id"], qt_vp, qt_port, qb_vp, qb_other, transit, "VIN"))

    # Base-game files that name only countries this mod does not have. The game reads an unknown tag in their
    # available_for / for_countries as nobody named, and then gives the file to every country: each country got every
    # navy goal seven times ("Found duplicate goal type ... for country ...") and every railway gun name list was a
    # fallback ("Multiple name groups found for railway guns"). An empty file of the same name takes the base game's out;
    # the base game's generic and American files stay. s13_check_game.py checks this list against the game's folders.
    EMPTIED = (f"common/ai_navy/goals/goals_{t_}.txt" for t_ in ("ENG", "FRA", "GER", "ITA", "JAP", "SOV"))
    EMPTIED = list(EMPTIED) + [f"common/ai_navy/fleet/{t_}_fleet_templates.txt" for t_ in ("ENG", "FRA", "GER", "ITA", "JAP", "SOV")]
    EMPTIED += [f"common/ai_navy/taskforce/{t_}_taskforce_templates.txt" for t_ in ("ENG", "FRA", "GER", "ITA", "JAP", "SOV")]
    EMPTIED += [f"common/units/names_railway_guns/{t_}_railway_gun_names.txt"
                for t_ in ("BEL", "ENG", "FIN", "FRA", "GER", "ITA", "JAP", "ROM", "SOV", "SWE")]
    for rel_ in EMPTIED:
        w(rel_, "# Emptied by the mod: the base game's file of this name is for countries this mod does not have.\n")

    # =============================== scenario helpers ==================================================
    (ILAT, ILON), _ = island_coords()
    st_by_name = {s["name"]: s for s in states}
    owner_at = {s["id"]: s["owners"] for s in states}
    ctrl_at = {s["id"]: {d: s["controllers"].get(d, s["owners"][d]) for d in DATES} for s in states}
    YEAR = {D54: "1954", D63: "1963", D68: "1968"}
    POCKETS = sc["pockets"]

    def active_pockets(d_):
        return [pk for pk in POCKETS.values() if d_ in pk["dates"]]
    pk_prov = {d_: {i for pk in active_pockets(d_) for i in pk["provinces"]} for d_ in (D63, D68, FOUNDING)}

    def pctrl(d_, pid):
        """Controller of a province on a start date: the Viet Cong in their base areas, otherwise the state's controller."""
        if pid in pk_prov.get(d_, ()):
            return "NLF"
        return ctrl_at[P[pid - 1]["state"]][d_]

    def exists(tag, d):
        return any(s["owners"][d] == tag for s in states)

    land_ids = np.array([p["id"] for p in P if p["type"] == "land"])
    land_xy = np.array([[P[i - 1]["cx"], P[i - 1]["cy"]] for i in land_ids])

    def place(lat, lon, ok, used, cap=2):
        """Nearest land province that passes ok(province id), at most `cap` divisions per province."""
        if lat == ISLAND:
            lat, lon = ILAT, ILON
        x, y = [float(v) for v in ll2xy(lon, lat)]
        under = int(prov[min(H - 1, max(0, int(y))), min(W - 1, max(0, int(x)))])
        if types[under] == "land" and ok(under) and used.get(under, 0) < cap:
            used[under] = used.get(under, 0) + 1
            return under
        order = np.argsort((land_xy[:, 0] - x) ** 2 + (land_xy[:, 1] - y) ** 2)
        for k in order:
            pid = int(land_ids[k])
            if ok(pid) and used.get(pid, 0) < cap:
                used[pid] = used.get(pid, 0) + 1
                return pid
        raise RuntimeError(f"no province for unit at {lat},{lon}")

    # =============================== history/states ====================================================
    def cores_claims(s):
        base = s["owners"][D54]
        cores, claims = [], []
        if base:
            cores.append(base)
        if base == "PTL":
            cores.append("LAO")
        if base == "LAO":
            cores.append("PTL")
        if base == "RVN":
            claims.append("VIN")
        if base == "VIN":
            claims.append("RVN")
        if s["name"] in ("War Zone C", "U Minh Forest"):
            cores.append("NLF")
        if s["name"] == "Crescent Group":
            claims.append("PRC")
        if s["name"] == "Amphitrite Group":
            claims.append("RVN")
        if s["name"] == "Ratanakiri":
            cores.append("KHR")
        return cores, claims

    for s in states:
        cores, claims = cores_claims(s)
        t = ["state={", f"\tid={s['id']}", f"\tname=\"STATE_{s['id']}\"", f"\tmanpower = {s['manpower']}", f"\tstate_category = {s['category']}"]
        if s.get("impassable"):
            t.append("\timpassable = yes")
        if s["resources"]:
            t.append("\tresources={")
            for k, v in s["resources"].items():
                t.append(f"\t\t{k}={v}")
            t.append("\t}")
        t.append("\thistory={")
        if s["owners"][D54]:
            t.append(f"\t\towner = {s['owners'][D54]}")
        for c in cores:
            t.append(f"\t\tadd_core_of = {c}")
        for c in claims:
            t.append(f"\t\tadd_claim_by = {c}")
        for pid, v, nm in sorted(s["vps"], key=lambda x: -x[1]):
            t.append(f"\t\tvictory_points = {{ {pid} {v} }}")
        # buildings: the July 1954 levels here, absolute levels in the dated blocks where they changed
        dated = s.get("dated") or {}
        b54 = dated.get(D54, {})
        t.append("\t\tbuildings = {")
        t.append(f"\t\t\tinfrastructure = {b54.get('infrastructure', s['infrastructure'])}")
        for k in BUILDING_KEYS:
            if b54.get(k):
                t.append(f"\t\t\t{k} = {b54[k]}")
        for pid, lv in s["naval"].items():
            if lv[0]:
                t.append(f"\t\t\t{pid} = {{ naval_base = {lv[0]} }}")
        t.append("\t\t}")
        prev = s["owners"][D54]
        for k_, d in enumerate((D63, D68), start=1):
            items = []
            if s["owners"][d] != prev:
                items.append(f"owner = {s['owners'][d]}")
                prev = s["owners"][d]
            if d == D63 and s["owners"][D54] == "RVN" and "NLF" not in cores:
                items.append("add_core_of = NLF")
            bnow, bwas = dated.get(d, {}), dated.get(DATES[k_ - 1], {})
            bl = [f"{k} = {bnow[k]}" for k in ("infrastructure",) + BUILDING_KEYS if bnow.get(k, 0) != bwas.get(k, 0)]
            bl += [f"{pid} = {{ naval_base = {lv[k_]} }}" for pid, lv in s["naval"].items() if lv[k_] != lv[k_ - 1]]
            if bl:
                items += ["buildings = {"] + ["\t" + x for x in bl] + ["}"]
            if items:
                t.append(f"\t\t{d} = {{")
                t += ["\t\t\t" + i for i in items]
                t.append("\t\t}")
        t += ["\t}", "\tprovinces={", "\t\t" + " ".join(str(i) for i in s["provinces"]) + " ", "\t}", f"\tlocal_supplies={s.get('local_supplies', 0.0):.1f}", "}"]
        w(f"history/states/{s['id']}-{safe(s['name'])}.txt", "\n".join(t) + "\n", crlf=True)

    # =============================== countries ==========================================================
    tag_lines, color_lines = [], []
    for tag, d in TAGS.items():
        fname = d["file"]
        tag_lines.append(f'{tag} = "countries/{fname}.txt"')
        r, g, b = d["color"]
        gc = "asian" if d["culture"] == "asian" else "western_european"
        w(f"common/countries/{fname}.txt", f"graphical_culture = {gc}_gfx\ngraphical_culture_2d = {gc}_2d\n\ncolor = {{ {r} {g} {b} }}\n", crlf=True)
        color_lines.append(f"{tag} = {{\n\tcolor = rgb {{ {r} {g} {b} }}\n\tcolor_ui = rgb {{ {min(255, r + 25)} {min(255, g + 25)} {min(255, b + 25)} }}\n}}\n")
    w("common/country_tags/00_countries.txt", "\n".join(tag_lines) + "\n", crlf=True)
    dyn = ["dynamic_tags = yes # any tags after this is used for temporary civil wars"]
    for i in range(1, 11):
        dyn.append(f'D{i:02d} = "countries/D{i:02d}.txt"')
        w(f"common/countries/D{i:02d}.txt", "graphical_culture = asian_gfx\ngraphical_culture_2d = asian_2d\n\ncolor = { 120 120 120 }\n", crlf=True)
    w("common/country_tags/zz_dynamic_countries.txt", "\n".join(dyn) + "\n", crlf=True)
    w("common/countries/colors.txt", "\n".join(color_lines), crlf=True)
    r, g, b = TAGS["RVN"]["color"]
    cos = f"RVN_SOV = {{\n\tcolor = rgb {{ {r} {g} {b} }}\n\tcolor_ui = rgb {{ {min(255, r + 25)} {min(255, g + 25)} {min(255, b + 25)} }}\n}}\n"
    r, g, b = TAGS["CAM"]["color"]
    cos += f"CAM_KHR = {{\n\tcolor = rgb {{ {r} {g} {b} }}\n\tcolor_ui = rgb {{ {min(255, r + 25)} {min(255, g + 25)} {min(255, b + 25)} }}\n}}\n"
    w("common/countries/cosmetic.txt", cos, crlf=True)

    viet_m = "An Binh Chau Cuong Dung Duc Giang Hai Hieu Hoa Hung Huy Khai Khanh Lam Long Minh Nam Phong Phuc Quan Quang Son Tai Thang Thanh Tien Toan Trung Tuan Vinh"
    viet_f = "Anh Chi Dao Hang Hoa Huong Lan Linh Mai My Ngoc Nhung Phuong Thao Thu Trang Tuyet Van Xuan Yen"
    viet_s = "Nguyen Tran Le Pham Hoang Huynh Phan Vu Vo Dang Bui Do Ho Ngo Duong Ly"
    lao_m = "Bounmy Khamphay Somchai Sisavath Khamtai Phoumi Bounnhang Thongsing Kaysone Nouhak Sisomphone Khamsouk Vong Phomma Singkapo"
    lao_f = "Bouaphanh Chanthaly Khamla Malaythong Noy Phonsavanh Sengdao Souphaphone Vanida"
    lao_s = "Vongsa Phomvihane Sayavong Siphandone Vongvichit Souvannavong Inthavong Keomany Xayavong Phommachanh Sisoulith"
    names = []
    khm_m = "Sok Chan Dara Vanna Sophal Sovann Rith Samnang Visal Kosal Chhay Vuthy Pheap Sarin Thol Vong Mean Yorn Nhim Phal"
    khm_f = "Sokha Chenda Sophea Bopha Channary Kanha Leakena Malis Rany Sreymom Thida Vanny"
    khm_s = "Sok Chea Keo Kim Lim Meas Nhem Ouk Pen Prak Sam Seng Tep Yim Chhim Mok Khieu Ieng"
    for tag, m, f_, s_ in (("RVN", viet_m, viet_f, viet_s), ("NLF", viet_m, viet_f, viet_s), ("PTL", lao_m, lao_f, lao_s), ("KHR", khm_m, khm_f, khm_s)):
        names.append(f"{tag} = {{\n\tmale = {{\n\t\tnames = {{ {m} }}\n\t}}\n\tfemale = {{\n\t\tnames = {{ {f_} }}\n\t}}\n\tsurnames = {{ {s_} }}\n"
                     f"\tcallsigns = {{ Tiger Dragon Eagle Cobra Falcon Lotus Bamboo }}\n}}\n")
    w("common/names/zz_indochina_names.txt", "\n".join(names), crlf=True)

    # ---- characters ---------------------------------------------------------------------------------------
    C = ["characters = {"]
    for tok, (nm, ideo) in LEADER_CHARS.items():
        C += [f"\t{tok} = {{", f"\t\tname = {tok}"]
        for one_ in ((ideo,) if isinstance(ideo, str) else ideo):   # a leader of several parties has one role each
            C += ["\t\tcountry_leader = {", f"\t\t\tideology = {one_}", '\t\t\texpire = "1990.1.1.1"', "\t\t\tid = -1", "\t\t}"]
        C.append("\t}")
    for tok, (nm, tag, role, dts, (sk, at, de, pl, lo)) in GENERALS.items():
        C += [f"\t{tok} = {{", f"\t\tname = {tok}", f"\t\t{role} = {{", f"\t\t\ttraits = {{ {' '.join(GENERAL_TRAITS.get(tok, []))} }}".replace("{  }", "{ }"),
              f"\t\t\tskill = {sk}", f"\t\t\tattack_skill = {at}",
              f"\t\t\tdefense_skill = {de}", f"\t\t\tplanning_skill = {pl}", f"\t\t\tlogistics_skill = {lo}", "\t\t}", "\t}"]
    C.append("}")
    w("common/characters/indochina_characters.txt", "\n".join(C) + "\n", crlf=True)

    # ---- ideologies: Bloodlines 0.2's six groups, four of them on the base game's keys (ideology.py) ------------------
    w("common/ideologies/00_ideologies.txt", ideology.ideologies_file(), crlf=True)
    w("interface/indochina_ideologies.gfx", ideology.sprites_gfx(), crlf=True)

    # ---- orders of battle ------------------------------------------------------------------------------------
    XP = {"VIN": 0.5, "NLF": 0.4, "PTL": 0.3, "USA": 0.35, "RVN": 0.2, "SIA": 0.15, "PRC": 0.3, "LAO": 0.1, "CAM": 0.1, "KHR": 0.2}
    af_at = {(tag, d_): sum((s.get("dated") or {}).get(d_, {}).get("arms_factory", 0) for s in states if s["owners"][d_] == tag)
             for tag in TAGS for d_ in DATES}
    oob_files = {}          # (tag, date) -> history OOB name
    field_files = {}        # (tag, date) -> start-up OOB name
    placements = []         # for the previews and the README: (tag, date, unit, template, province, kind)

    def template_text(tag, tname):
        cols, sup = KINDS[TEMPLATES[tag][tname]]
        o = ["division_template = {", f'\tname = "{tname}"', "\tregiments = {"]
        for x, col in enumerate(cols):
            for y, ut in enumerate(col):
                o.append(f"\t\t{ut} = {{ x = {x} y = {y} }}")
        o.append("\t}")
        if sup:
            o.append("\tsupport = {")
            for y, ut in enumerate(sup):
                o.append(f"\t\t{ut} = {{ x = 0 y = {y} }}")
            o.append("\t}")
        o += ["}", ""]
        return o

    def units_text(tag, d_, units, ok, used, kind, cap=2):
        o = []
        for nm, tn, la, lo in units:
            pid = place(la, lo, ok, used, cap)
            placements.append((tag, d_, nm, tn, pid, kind))
            o += ["\tdivision = {", f'\t\tname = "{nm}"', f"\t\tlocation = {pid}", f'\t\tdivision_template = "{tn}"',
                  f"\t\tstart_experience_factor = {XP[tag]}", "\t\tstart_equipment_factor = 1.0", "\t}"]
        return o

    def local_force_text(d_, pks, used, kind):
        """One to three local-force battalions in each base area, starting from its heart."""
        o = []
        for pk in pks:
            npk = len(pk["provinces"]) / PROV_DENSITY     # in provinces of 25 km, which these thresholds were set for
            n = 1 if npk <= 2 else 2 if npk <= 5 else 3
            lo, la = [float(v) for v in xy2ll(P[pk["heart"] - 1]["cx"], P[pk["heart"] - 1]["cy"])]
            units = [(pk["name"] + " Local Force" + ("" if k == 0 else f" {k + 1}"), "Local Force Battalion", la, lo) for k in range(n)]
            o += units_text("NLF", d_, units, lambda pid, mem=frozenset(pk["provinces"]): pid in mem, used, kind, cap=3)
        return o

    def effect_text(tag, d_, stock):
        o = ["instant_effect = {"]
        for key, eq in (("inf", "infantry_equipment_1"), ("art", "artillery_equipment_1"), ("sup", "support_equipment_1"), ("mot", "motorized_equipment_1")):
            if stock.get(key):
                o.append(f"\tadd_equipment_to_stockpile = {{ type = {eq} amount = {stock[key]} producer = {tag} }}")
        af = af_at[(tag, d_)]
        lines_ = []
        if af:
            n_inf = max(1, int(round(af * 0.5)))
            n_art = max(1, int(round(af * 0.25))) if af >= 2 else 0
            n_sup = 1 if af >= 3 else 0
            n_mot = int(round(af * 0.15)) if tag == "USA" else 0
            lines_ = [("infantry_equipment_1", n_inf), ("artillery_equipment_1", n_art), ("support_equipment_1", n_sup), ("motorized_equipment_1", n_mot)]
        for eq, n in lines_:
            if n:
                o += ["\tadd_equipment_production = {", "\t\tequipment = {", f"\t\t\ttype = {eq}", f'\t\t\tcreator = "{tag}"', "\t\t}",
                      f"\t\trequested_factories = {n}", "\t\tprogress = 0.5", "\t\tefficiency = 50", "\t}"]
        o += ["}", ""]
        return o

    for tag, by_date in OOB.items():
        for d_, spec in by_date.items():
            home, field = spec.get("home", []), spec.get("field", [])
            used_t = []
            for _, tn, _, _ in home + field:
                if tn not in used_t:
                    used_t.append(tn)
            used = {}

            def ok_home(pid, tag=tag, d_=d_):
                return owner_at[P[pid - 1]["state"]][d_] == tag and pctrl(d_, pid) == tag

            def ok_field(pid, d_=d_, allowed=tuple(spec.get("field_ok", []))):
                return pctrl(d_, pid) in allowed
            name = f"{tag}_{YEAR[d_]}"
            if spec.get("startup_only"):
                if tag == "NLF" and "Local Force Battalion" not in used_t:
                    used_t.append("Local Force Battalion")
                o = []
                for tn in used_t:
                    o += template_text(tag, tn)
                body = units_text(tag, d_, field, ok_field, used, "field")
                if tag == "NLF":
                    body += local_force_text(d_, active_pockets(d_), used, "field")
                o += ["units = {"] + body + ["}", ""] + effect_text(tag, d_, spec.get("stock", {}))
                w(f"history/units/{name}.txt", "\n".join(o), crlf=True)
                field_files[(tag, d_)] = name
                continue
            o = []
            for tn in used_t:
                o += template_text(tag, tn)
            o += ["units = {"] + units_text(tag, d_, home, ok_home, used, "home") + ["}", ""] + effect_text(tag, d_, spec.get("stock", {}))
            w(f"history/units/{name}.txt", "\n".join(o), crlf=True)
            oob_files[(tag, d_)] = name
            if field:
                o = ["units = {"] + units_text(tag, d_, field, ok_field, used, "field") + ["}", ""]
                w(f"history/units/{name}_field.txt", "\n".join(o), crlf=True)
                field_files[(tag, d_)] = name + "_field"

    # ---- history/countries ----------------------------------------------------------------------------------
    def promote_line(tok, party):
        """promote_character; a leader of several parties needs the sub-ideology of the role (the game's rule)."""
        ideo = LEADER_CHARS[tok][1]
        if isinstance(ideo, str):
            assert ideology.GROUP_OF[ideo] == party, (tok, ideo, party)
            return f"promote_character = {tok}"
        role = [t for t in ideo if ideology.GROUP_OF[t] == party]
        assert len(role) == 1, (tok, party)
        return f"promote_character = {{ character = {tok} ideology = {role[0]} }}"

    def politics_lines(tag, d_, ind):
        party, pop, stab, ws = POLITICS[tag][d_]
        last = LAST_ELECTION.get(tag, {}).get(d_, "1950.1.1")
        o = [f"set_stability = {stab}", f"set_war_support = {ws}", "set_politics = {", f"\truling_party = {party}", f'\tlast_election = "{last}"',
             "\telection_frequency = 48", f"\telections_allowed = {'yes' if party == 'democratic' else 'no'}", "}", "set_popularities = {"]
        o += [f"\t{k} = {v}" for k, v in pop.items()]
        o.append("}")
        for ideo in PARTY_DATED.get(tag, {}).get(d_, {}):
            o.append(f"set_party_name = {{ ideology = {ideo} long_name = {tag}_{ideo}_party_{YEAR[d_]}_long name = {tag}_{ideo}_party_{YEAR[d_]} }}")
        return [ind + x for x in o]

    # Starting technologies sit between markers: the short lists below as shipped, the era sets once retime_tech.py
    # has run on the player's machine (it needs the installed game's technology files, which the mod cannot ship).
    era_spec = dict(mod_name=MOD_NAME, mod_title=MOD_TITLE, version=VERSION, anchors=ERA_ANCHORS, pace=ERA_PACE,
                    lags={t_: ERA_LAGS[t_] for t_ in TAGS}, floor={t_: ERA_FLOOR + ERA_FLOOR_TAG.get(t_, []) for t_ in TAGS},
                    exclude={t_: ERA_EXCLUDE.get(t_, []) for t_ in TAGS}, fallback={})
    for tag in TAGS:
        tech = TECH_USA if tag == "USA" else TECH
        prev = []
        for d_ in DATES:
            era_spec["fallback"][f"{tag} {YEAR[d_]}"] = [x for x in tech[d_] if x not in prev]
            prev = tech[d_]
    for tag, d in TAGS.items():
        h = [f"capital = {d['capital_state']}", ""]
        if (tag, D54) in oob_files:
            h.append(f'oob = "{oob_files[(tag, D54)]}"')
        h += [f"set_research_slots = {RESEARCH_SLOTS[tag]}", f"set_convoys = {CONVOYS[tag]}", "add_political_power = 50", ""]
        h += retime.marker_lines(tag, YEAR[D54], "", retime.fallback_lines(era_spec, f"{tag} {YEAR[D54]}")) + [""]
        h += politics_lines(tag, D54, "")
        h.append(f"recruit_character = {LEADERS[tag][D54]}")
        h.append(promote_line(LEADERS[tag][D54], POLITICS[tag][D54][0]))   # head of the ruling party (Diem leads two)
        gens = {tok: g for tok, g in GENERALS.items() if g[1] == tag}
        for tok, g in gens.items():
            if D54 in g[3]:
                h.append(f"recruit_character = {tok}")
        if tag == "RVN":
            h.append("set_cosmetic_tag = RVN_SOV")
        if tag == "NLF":
            h.append("add_ideas = { IC_peoples_war IC_ho_chi_minh_trail IC_base_areas }")
        if tag in LAWS:
            h.append(f"add_ideas = {{ {' '.join(LAWS[tag][D54])} }}   # conscription and economy laws")
        h += forces.history_lines(tag, D54)
        h.append("")
        prev = D54
        for d_ in (D63, D68):
            b = []
            if (tag, d_) in oob_files:
                b.append(f'\toob = "{oob_files[(tag, d_)]}"')
            b.append("\tadd_political_power = 100")
            b += retime.marker_lines(tag, YEAR[d_], "\t", retime.fallback_lines(era_spec, f"{tag} {YEAR[d_]}"))
            b += politics_lines(tag, d_, "\t")
            if LEADERS[tag][d_] != LEADERS[tag][prev]:
                # as the base game does it (ARG 1939): recruit, promote, then retire. Retiring first left the ruling party
                # without a leader, and the game made up a generic one (the 1963 and 1968 US and South Vietnamese leaders)
                b += [f"\trecruit_character = {LEADERS[tag][d_]}", "\t" + promote_line(LEADERS[tag][d_], POLITICS[tag][d_][0]),
                      f"\tretire_character = {LEADERS[tag][prev]}"]
            elif POLITICS[tag][d_][0] != POLITICS[tag][prev][0]:
                # the same leader heads the new ruling party (Diem: the State of Vietnam, then his Republic)
                b.append("\t" + promote_line(LEADERS[tag][d_], POLITICS[tag][d_][0]))
            for tok, g in gens.items():
                was = any(x in g[3] for x in DATES[:DATES.index(d_)])
                if d_ in g[3] and prev not in g[3]:
                    b.append(f"\trecruit_character = {tok}")
                elif d_ not in g[3] and prev in g[3]:
                    b.append(f"\tretire_character = {tok}")
            if tag == "RVN" and d_ == D63:
                b.append("\tdrop_cosmetic_tag = yes")
            if tag in LAWS and LAWS[tag][d_] != LAWS[tag][prev]:
                b.append(f"\tadd_ideas = {{ {' '.join(x for x, y in zip(LAWS[tag][d_], LAWS[tag][prev]) if x != y)} }}")
            b += ["\t" + x for x in forces.history_lines(tag, d_)]
            h += [f"{d_} = {{"] + b + ["}", ""]
            prev = d_
        w(f"history/countries/{tag} - {d['file']}.txt", "\n".join(h), crlf=True)

    # =============================== bookmarks ===========================================================
    bm = ["bookmarks = {"]
    for d_, B_ in BOOKMARKS.items():
        bm += ["\tbookmark = {", f'\t\tname = "{B_["key"]}_NAME"', f'\t\tdesc = "{B_["key"]}_DESC"', f"\t\tdate = {d_}.12",
               f'\t\tpicture = "{"GFX_select_date_1936" if d_ == D54 else "GFX_select_date_1939"}"', '\t\tdefault_country = "RVN"']
        if d_ == D54:
            bm.append("\t\tdefault = yes")
        bm.append("")
        for t_ in B_["countries"]:
            bm += [f'\t\t"{t_}" = {{', f'\t\t\thistory = "{t_}_{YEAR[d_]}_DESC"', f"\t\t\tideology = {POLITICS[t_][d_][0]}", "\t\t\tideas = { }", "\t\t\tfocuses = { }", "\t\t}"]
        bm += ['\t\t"---" = {', f'\t\t\thistory = "OTHER_{YEAR[d_]}_DESC"', "\t\t}", "", "\t\teffect = {", "\t\t\trandomize_weather = 22345 # <- Obligatory in every bookmark !", "\t\t}", "\t}"]
    bm.append("}")
    w("common/bookmarks/the_vietnam_war.txt", "\n".join(bm) + "\n", crlf=True)

    # =============================== start-up script: wars, occupation, troops abroad ============================
    def sid(nm):
        return st_by_name[nm]["id"]

    def access(giver, *takers):
        return f"{giver} = {{ " + " ".join(f"give_military_access = {t_}" for t_ in takers) + " }"

    def join(tag, side, enemy):
        return f"{tag} = {{ add_to_war = {{ targeted_alliance = {side} enemy = {enemy} hostility_reason = asked_to_join }} }}"

    def control(d_):
        """The Viet Cong base areas, province by province (ten to a line)."""
        ids = sorted(pk_prov[d_])
        return ["NLF = { " + " ".join(f"set_province_controller = {x}" for x in ids[i:i + 10]) + " }" for i in range(0, len(ids), 10)]

    def growth(d_):
        """add_manpower for every state whose population differs from July 1954 (six states to a line)."""
        it = [f"{s['id']} = {{ add_manpower = {s['pop'][d_] - s['pop'][D54]} }}" for s in states
              if s.get("pop") and s["pop"][d_] != s["pop"][D54]]
        return [" ".join(it[i:i + 6]) for i in range(0, len(it), 6)]

    def corridor(d_):
        """Roads a country still holds inside states it has lost (see s06), ten provinces to a line."""
        out = []
        for t_, ids in sorted(sc.get("corridors", {}).get(d_, {}).items()):
            ids = sorted(ids)
            out += [f"{t_} = {{ " + " ".join(f"set_province_controller = {x}" for x in ids[i:i + 10]) + " }" for i in range(0, len(ids), 10)]
        return out

    def loads(d_):
        return [f'{t_} = {{ load_oob = "{n_}" }}' for (t_, dd), n_ in field_files.items() if dd == d_]
    s63 = ["set_global_flag = indochina_nlf_founded", access("RVN", "USA"), access("LAO", "USA"), access("SIA", "USA"),
           "NLF = { declare_war_on = { target = RVN type = annex_everything } }",
           "PTL = { declare_war_on = { target = LAO type = annex_everything } }",
           access("NLF", "VIN"), access("VIN", "NLF"), access("PTL", "VIN", "NLF")] + control(D63) + corridor(D63) + loads(D63)
    s68 = ["set_global_flag = indochina_nlf_founded", access("RVN", "USA", "SIA"), access("LAO", "USA", "SIA"), access("SIA", "USA"),
           access("NLF", "VIN"), access("PTL", "VIN", "NLF"), access("CAM", "VIN", "NLF"), access("VIN", "NLF", "PTL"),
           "VIN = { declare_war_on = { target = RVN type = annex_everything } }",
           join("NLF", "VIN", "RVN"), join("PTL", "VIN", "RVN"), join("USA", "RVN", "VIN"), join("SIA", "RVN", "VIN"), join("LAO", "RVN", "VIN"),
           # the Anti-communist Forces before the armies are loaded: the game places units only where their owner or an ally
           # (same faction) holds the province, and the American and Thai divisions stand in South Vietnam (war.py)
           "USA = { IC_free_world_form = yes IC_free_world_add_SIA = yes }"
           ] + control(D68) + corridor(D68) + loads(D68)
    # =============================== the war layer (war.py): rules, aid, decisions, events, start-up state ==============
    wzc, umf = sid("War Zone C"), sid("U Minh Forest")
    found_ids = sorted(pk_prov[FOUNDING])
    found_control = ["NLF = { " + " ".join(f"set_province_controller = {x}" for x in found_ids[i:i + 10]) + " }" for i in range(0, len(found_ids), 10)]
    rk = sid("Ratanakiri")
    lng = ideology.GROUP_OF[COUP_IDEOLOGY["CAM_lon_nol"]]   # the Khmer Republic's ruling party: authoritarian democracy
    lon_nol = ["set_global_flag = indochina_lon_nol_coup", "set_cosmetic_tag = CAM_KHR",
               f"set_politics = {{ ruling_party = {lng} elections_allowed = no }}",
               war.set_pops(POP_AFTER["CAM_lon_nol"]),
               f"add_country_leader_role = {{ character = CAM_lon_nol promote_leader = yes country_leader = {{ ideology = {COUP_IDEOLOGY['CAM_lon_nol']} expire = \"1990.1.1.1\" traits = {{ }} }} }}",
               "if = { limit = { has_character = CAM_norodom_sihanouk } retire_character = CAM_norodom_sihanouk }"]
    lon_nol += [f"if = {{ limit = {{ NOT = {{ has_character = {g} }} }} recruit_character = {g} }}" for g in COUP_GENERALS]
    lon_nol += [f"set_party_name = {{ ideology = {lng} long_name = CAM_{lng}_party_1970_long name = CAM_{lng}_party_1970 }}",
                "add_stability = -0.1", "add_war_support = 0.15",
                "if = { limit = { country_exists = USA } give_military_access = USA }", "if = { limit = { country_exists = RVN } give_military_access = RVN }",
                "# the Khmer Rouge rise now if they have not already",
                f"if = {{ limit = {{ NOT = {{ has_global_flag = indochina_khmer_rouge_rose }} NOT = {{ country_exists = KHR }} owns_state = {rk} }} indochina_khmer_rouge_uprising = yes }}",
                "# Cambodia joins South Vietnam's war",
                "if = { limit = { country_exists = VIN country_exists = RVN RVN = { has_war_with = VIN } } add_to_war = { targeted_alliance = RVN enemy = VIN hostility_reason = asked_to_join } }",
                "else_if = { limit = { country_exists = NLF country_exists = RVN RVN = { has_war_with = NLF } } add_to_war = { targeted_alliance = RVN enemy = NLF hostility_reason = asked_to_join } }"]

    def owner_is(pid, tag, d_):
        return owner_at[P[pid - 1]["state"]][d_] == tag

    def safe_for(tag):
        """Provinces a country holds at every bookmark it exists in (outside the Viet Cong base areas): for runtime orders of battle."""
        return lambda pid: all(owner_is(pid, tag, d_) and pctrl(d_, pid) == tag for d_ in DATES) and P[pid - 1]["type"] == "land"
    from types import SimpleNamespace
    ctx = SimpleNamespace(sid=sid, pockets=POCKETS, w=w, template_text=template_text, units_text=units_text, found_control=found_control,
                          lon_nol_effect=lon_nol, state_of=lambda pid: P[pid - 1]["state"], rvn_safe=safe_for("RVN"), lao_safe=safe_for("LAO"),
                          vin_safe=safe_for("VIN"), xp=XP,
                          state_at=lambda la, lo: P[place(la, lo, lambda pid: True, {}, 999) - 1]["state"])
    WAR = war.build(ctx)

    def naval_base(state_id, d_):
        """The province of a state's naval base on a date (the biggest)."""
        lv = [(v[DATES.index(d_)], int(pid)) for pid, v in st_by_id[state_id]["naval"].items()]
        best = max(lv)
        assert best[0] > 0, (state_id, d_)
        return best[1]
    AIRNAVAL = forces.write(w, sid, naval_base)
    setup_lines = {d_: ["\t\t\t\t\t" + x for x in WAR["setup"][d_]] for d_ in DATES}

    oa = ["on_actions = {", "\ton_startup = {", "\t\teffect = {", "\t\t\tif = {", "\t\t\t\tlimit = { NOT = { has_global_flag = indochina_scenario_set_up } }",
          "\t\t\t\tset_global_flag = indochina_scenario_set_up",
          "\t\t\t\t# 22 July 1954: peace everywhere; the United States can move troops through its friends",
          "\t\t\t\tif = {", "\t\t\t\t\tlimit = { date < 1963.9.30 }", "\t\t\t\t\t" + access("RVN", "USA"), "\t\t\t\t\t" + access("SIA", "USA")] + setup_lines[D54] + ["\t\t\t\t}",
          "\t\t\t\t# 1 October 1963: the Viet Cong at war with Saigon, the Pathet Lao with Vientiane",
          "\t\t\t\tif = {", "\t\t\t\t\tlimit = { date > 1963.9.30 date < 1967.12.31 country_exists = NLF }"] + ["\t\t\t\t\t" + x for x in s63] + ["\t\t\t\t}",
          "\t\t\t\t# 1 January 1968: one war from the Mekong delta to the Plain of Jars",
          "\t\t\t\tif = {", "\t\t\t\t\tlimit = { date > 1967.12.31 country_exists = NLF }"] + ["\t\t\t\t\t" + x for x in s68] + ["\t\t\t\t}",
          "\t\t\t\t# population: the state files hold July 1954; later bookmarks add the growth to each state (census tables)",
          "\t\t\t\tif = {", "\t\t\t\t\tlimit = { date > 1963.9.30 date < 1967.12.31 }"] + ["\t\t\t\t\t" + x for x in growth(D63)] + setup_lines[D63] + ["\t\t\t\t}",
          "\t\t\t\tif = {", "\t\t\t\t\tlimit = { date > 1967.12.31 }"] + ["\t\t\t\t\t" + x for x in growth(D68)] + setup_lines[D68] + ["\t\t\t\t}",
          "\t\t\t}", "\t\t}", "\t}"]
    mp, eq = TRAIL["manpower"], TRAIL["equipment"]
    mpi, eqi = int(mp * TRAIL_INTERDICTED), int(eq * TRAIL_INTERDICTED)

    def delivery(m, e):
        return [f"add_manpower = {m}", f"add_equipment_to_stockpile = {{ type = infantry_equipment_1 amount = {e} producer = VIN }}",
                "if = {", "\tlimit = { VIN = { has_war_with = RVN } }", f"\tadd_manpower = {m}",
                f"\tadd_equipment_to_stockpile = {{ type = infantry_equipment_1 amount = {e} producer = VIN }}", "}"]
    mon = ["# The Ho Chi Minh Trail: men and weapons from the North every month, twice as many once North Vietnam is at war",
           "# with Saigon, half as many for 90 days after each American bombing campaign.",
           "if = {", "\tlimit = { has_idea = IC_ho_chi_minh_trail country_exists = VIN }",
           "\tif = {", "\t\tlimit = { NOT = { has_country_flag = IC_trail_interdicted } }"] + ["\t\t" + x for x in delivery(mp, eq)] + [
           "\t}", "\telse = {"] + ["\t\t" + x for x in delivery(mpi, eqi)] + ["\t}", "}",
           "# Base areas: the months until each can raise its next battalion (global variables, so the Viet Cong Base Areas",
           "# decisions can show them to every country)"]
    mon += [f"if = {{ limit = {{ check_variable = {{ global.IC_ba_wait_{pk['key']} > 0 }} }} subtract_from_variable = {{ global.IC_ba_wait_{pk['key']} = 1 }} }}"
            for pk in POCKETS.values()]
    mon += ["# Local recruitment: a base area whose heart the Viet Cong still hold raises a local-force battalion,",
            f"# at most one every {RECRUIT['cooldown_months']} months, for {RECRUIT['manpower']} manpower. Cut-off units cannot be reinforced, so this is",
            "# how the pockets replace their losses.",
            "if = {", f"\tlimit = {{ has_war_with = RVN num_divisions < {RECRUIT['max_divisions']} }}"]
    for pk in POCKETS.values():
        mon += ["\tif = {", "\t\tlimit = {", f"\t\t\tcontrols_province = {pk['heart']}", f"\t\t\thas_manpower > {RECRUIT['manpower'] - 1}",
                f"\t\t\tcheck_variable = {{ global.IC_ba_wait_{pk['key']} < 1 }}", "\t\t}", f'\t\tload_oob = "NLF_recruit_{pk["key"]}"',
                f"\t\tadd_manpower = -{RECRUIT['manpower']}",
                f"\t\tset_variable = {{ global.IC_ba_wait_{pk['key']} = {RECRUIT['cooldown_months']} }}", "\t}"]
    mon.append("}")
    mon += WAR["on_actions"].pop("on_monthly_NLF", [])
    oa += ["\ton_monthly_NLF = {", "\t\teffect = {"] + ["\t\t\t" + x for x in mon] + ["\t\t}", "\t}"]
    for name_, lines_ in sorted(WAR["on_actions"].items()):
        oa += [f"\t{name_} = {{", "\t\teffect = {"] + ["\t\t\t" + x for x in lines_] + ["\t\t}", "\t}"]
    oa.append("}")
    w("common/on_actions/00_on_actions.txt", "\n".join(oa) + "\n", crlf=True)
    for pk in POCKETS.values():
        w(f"history/units/NLF_recruit_{pk['key']}.txt", "\n".join([
            "units = {", "\tdivision = {", f'\t\tname = "{pk["name"]} Local Force"', f"\t\tlocation = {pk['heart']}",
            '\t\tdivision_template = "Local Force Battalion"', "\t\tstart_experience_factor = 0.1", "\t\tstart_equipment_factor = 1.0",
            "\t}", "}", ""]), crlf=True)

    # =============================== orders of battle for the decisions (the decisions themselves are in war.py) =========
    # the Viet Cong of the 1954 bookmark's decision: two regiments in their base areas
    o = []
    for tn in ("Main Force Regiment", "Main Force Battalion", "Local Force Battalion"):
        o += template_text("NLF", tn)
    used = {}

    def ok_found(pid, a=(wzc, umf)):
        return P[pid - 1]["state"] in a
    o += ["units = {"] + units_text("NLF", D54, [("Q761 Main Force Regiment", "Main Force Regiment", 11.55, 106.05), ("U Minh Main Force Regiment", "Main Force Regiment", 9.42, 104.98),
                                                 ("Tay Ninh Battalion", "Main Force Battalion", 11.50, 106.25)], ok_found, used, "founding")
    o += local_force_text(D54, active_pockets(FOUNDING), used, "founding") + ["}", ""]
    o += ["instant_effect = {", "\tadd_equipment_to_stockpile = { type = infantry_equipment_1 amount = 800 producer = NLF }", "}", ""]
    w("history/units/NLF_founding.txt", "\n".join(o), crlf=True)

    # ---- Cambodia: the Khmer Rouge rise (China's decision, January 1968, or Lon Nol's coup, March 1970) -----------
    w("common/scripted_effects/zz_indochina_effects.txt", f'''# The Khmer Rouge rise in Ratanakiri and go to war with Cambodia. Used by China's decision and, if nobody
# has set it off by then, by Lon Nol's coup. Runs once (the flag).
indochina_khmer_rouge_uprising = {{
	set_global_flag = indochina_khmer_rouge_rose
	CAM = {{ release = KHR }}
	CAM = {{ every_owned_state = {{ add_core_of = KHR }} }}
	KHR = {{ declare_war_on = {{ target = CAM type = annex_everything }} }}
	KHR = {{ load_oob = "KHR_uprising" }}
	if = {{
		limit = {{ country_exists = VIN }}
		KHR = {{ give_military_access = VIN }}
	}}
}}
''', crlf=True)
    o = []
    for tn in TEMPLATES["KHR"]:
        o += template_text("KHR", tn)
    used = {}

    def ok_khr(pid, a=rk):
        return P[pid - 1]["state"] == a
    o += ["units = {"] + units_text("KHR", D68, KHR_UPRISING_OOB, ok_khr, used, "uprising") + ["}", ""]
    o += ["instant_effect = {", "\tadd_equipment_to_stockpile = { type = infantry_equipment_1 amount = 500 producer = KHR }", "}", ""]
    w("history/units/KHR_uprising.txt", "\n".join(o), crlf=True)

    # =============================== the guerrilla battalion and the Viet Cong's national spirits ============================
    w("common/units/indochina_guerrilla.txt", '''# Guerrilla battalion for the Viet Cong local and main forces. Available to everyone from the start (no technology needed).
sub_units = {
	ic_guerrilla = {
		sprite = infantry
		map_icon_category = infantry
		priority = 590
		ai_priority = 0
		active = yes
		type = {
			infantry
		}
		group = infantry
		categories = {
			category_front_line
			category_light_infantry
			category_all_infantry
			category_army
		}
		combat_width = 2
		max_strength = 20
		max_organisation = 70
		default_morale = 0.35
		manpower = 600
		training_time = 60
		weight = 0.4
		supply_consumption = 0.03
		need = {
			infantry_equipment = 60
		}
		jungle = {
			attack = 0.15
			defence = 0.3
			movement = 0.2
		}
		marsh = {
			attack = 0.1
			defence = 0.25
			movement = 0.2
		}
		forest = {
			attack = 0.05
			defence = 0.2
			movement = 0.1
		}
		hills = {
			defence = 0.15
			movement = 0.1
		}
		mountain = {
			defence = 0.15
			movement = 0.1
		}
		plains = {
			attack = -0.15
			defence = -0.1
		}
		urban = {
			attack = -0.1
		}
	}
}
''', crlf=True)
    # The battalion's icons: the game looks them up by the battalion's name (GFX_unit_<name>_icon_medium in the division
    # designer and the unit view, _icon_medium_white, and the text icons GFX_unit_<name>_icon_small and
    # GFX_nato_unit_<name>_icon_small in tooltips), so a battalion of the mod's own needs sprites of its own. The base
    # game's irregular infantry pictures. Without them: blank icons and "Couldnt find texticon: unit_ic_guerrilla_icon_small".
    w("interface/indochina_units.gfx", '''# Icons of the mod's guerrilla battalion (common/units/indochina_guerrilla.txt): the base game's irregular infantry.
spriteTypes = {
	spriteType = {
		name = "GFX_unit_ic_guerrilla_icon_medium"
		textureFile = "gfx/interface/counters/divisions_large/unit_irregular_infantry_icon.dds"
		noOfFrames = 2
	}
	spriteType = {
		name = "GFX_unit_ic_guerrilla_icon_medium_white"
		textureFile = "gfx/interface/counters/divisions_small/onmap_unit_irregular_infantry_icon.dds"
		noOfFrames = 2
	}
	spriteType = {
		name = "GFX_unit_ic_guerrilla_icon_small"
		texturefile = "gfx/texticons/unit_irregular_infantry_icon_small.dds"
		legacy_lazy_load = no
		noOfFrames = 2
	}
	spriteType = {
		name = "GFX_nato_unit_ic_guerrilla_icon_small"
		texturefile = "gfx/texticons/nato_unit_irregular_infantry_icon_small.dds"
		legacy_lazy_load = no
	}
}
''', crlf=True)
    w("common/ideas/indochina_ideas.txt", '''ideas = {
	country = {
		IC_peoples_war = {
			picture = generic_communism_drift_bonus
			removal_cost = -1
			modifier = {
				out_of_supply_factor = -0.5
				attrition = -0.5
				supply_consumption_factor = -0.25
				army_core_defence_factor = 0.15
				army_org_factor = 0.1
			}
		}
		# what it brings each month is in common/on_actions/00_on_actions.txt (on_monthly_NLF)
		IC_ho_chi_minh_trail = {
			picture = generic_manpower_bonus
			removal_cost = -1
		}
	}
}
''', crlf=True)

    # =============================== other common/ =======================================================
    w("common/state_category/zz_indochina_us_offmap.txt", "state_categories = {\n\tus_offmap = {\n\t\tcolor = { 50 80 160 }\n\t\tlocal_building_slots = 25\n\t}\n}\n", crlf=True)

    focus = '''focus_tree = {
	id = indochina_generic_focus
	country = {
		factor = 1
	}
	default = yes
	continuous_focus_position = { x = 50 y = 900 }

	focus = {
		id = IC_army_effort
		icon = GFX_goal_generic_allies_build_infantry
		x = 1
		y = 0
		cost = 10
		available_if_capitulated = yes
		completion_reward = {
			army_experience = 10
		}
	}
	focus = {
		id = IC_political_effort
		icon = GFX_goal_generic_demand_territory
		x = 3
		y = 0
		cost = 10
		available_if_capitulated = yes
		completion_reward = {
			add_political_power = 100
		}
	}
	focus = {
		id = IC_air_effort
		icon = GFX_goal_generic_build_airforce
		x = 5
		y = 0
		cost = 10
		available_if_capitulated = yes
		completion_reward = {
			air_experience = 10
		}
	}
	focus = {
		id = IC_naval_effort
		icon = GFX_goal_generic_construct_naval_dockyard
		x = 7
		y = 0
		cost = 10
		available_if_capitulated = yes
		completion_reward = {
			navy_experience = 10
		}
	}
	focus = {
		id = IC_national_unity
		icon = GFX_goal_generic_national_unity
		prerequisite = { focus = IC_political_effort }
		x = 3
		y = 1
		cost = 10
		available_if_capitulated = yes
		completion_reward = {
			add_stability = 0.05
		}
	}
}
'''
    w("common/national_focus/indochina_generic.txt", focus, crlf=True)
    w("common/ai_areas/default.txt", '''areas = {
	europe = {
		continents = { europe }
	}
	north_america = {
		continents = { north_america }
	}
	south_america = {
		continents = { south_america }
	}
	africa = {
		continents = { africa }
	}
	middle_east = {
		continents = { middle_east }
	}
	oceania = {
		continents = { australia }
	}
	asia = {
		continents = { asia }
	}
}
''', crlf=True)
    diff = ["difficulty_settings = {"]
    for t_ in ("VIN", "RVN", "USA", "NLF"):
        diff += ["\tdifficulty_setting = {", f'\t\tkey = "difficulty_adjustment_{t_.lower()}"', "\t\tmodifier = diff_strong_ai_generic", f"\t\tcountries = {{ {t_} }}", "\t\tmultiplier = 2.0", "\t}"]
    diff.append("}")
    w("common/difficulty_settings/00_difficulty.txt", "\n".join(diff) + "\n", crlf=True)

    cam_x, cam_z = world(*[float(v) for v in ll2xy(105.2, 14.6)])
    supply_lines = "\n".join(f"NDefines.NSupply.{k} = {v:.4f}\t\t-- base game {SUPPLY_DEFINES_BASE[k][0]}" for k, v in supply_defines().items())
    unit_lines = "\n".join(f"NDefines.{k} = {v * UNIT_SCALE}\t\t-- base game {v}" for k, v in UNIT_DEFINES_BASE.items())
    defines = f'''-- Indochina map: start date, map scale and menu camera
NDefines.NGame.START_DATE = "{D54}.12"
NDefines.NGame.END_DATE = "1980.1.1.1"
NDefines.NGame.HANDS_OFF_START_TAG = "VIN"
NDefines.NGame.MAP_SCALE_PIXEL_TO_KM = {KM_PER_PX:.3f}			-- one pixel of this map is about {KM_PER_PX:.2f} km (base game: 7.114)

-- Supply reach falls off per province crossed. The provinces here are about the base game's size in pixels but only about
-- {PROV_SPACING_KM / LIN_DENSITY:.0f} km across, so the per-province falloff is scaled by {LIN_DENSITY:.3f} to keep each supply hub's reach on
-- the map what it was with 25 km provinces.
{supply_lines}

-- The units are brigades and regiments, about a third of a division: commanders lead {UNIT_SCALE} times as many, and the stacking
-- penalty in a battle starts at {UNIT_SCALE} times as many units, so the same number of battalions behaves as with divisions.
{unit_lines}

-- The map is only {W} px wide and wraps horizontally: keep the camera low enough that it is never seen twice,
-- and point the main-menu camera at Indochina. Guarded so a renamed table can never break the defines.
if NDefines_Graphics ~= nil and NDefines_Graphics.NFrontend ~= nil then
	local f = NDefines_Graphics.NFrontend
	f.CAMERA_MAX_HEIGHT = 1250.0
	f.CAMERA_LOOKAT_X = {cam_x:.1f}
	f.CAMERA_LOOKAT_Z = {cam_z:.1f}
	f.CAMERA_START_X = {cam_x:.1f}
	f.CAMERA_START_Y = 520.0
	f.CAMERA_START_Z = {cam_z - 110:.1f}
	f.CAMERA_END_X = {cam_x:.1f}
	f.CAMERA_END_Y = 600.0
	f.CAMERA_END_Z = {cam_z - 110:.1f}
	f.FRONTEND_POS_X = {cam_x:.1f}
	f.FRONTEND_POS_Y = 600.0
	f.FRONTEND_POS_Z = {cam_z - 110:.1f}
	f.FRONTEND_LOOK_X = {cam_x:.1f}
	f.FRONTEND_LOOK_Z = {cam_z:.1f}
	f.MP_OPTIONS_POS_X = {cam_x:.1f}
	f.MP_OPTIONS_POS_Y = 620.0
	f.MP_OPTIONS_POS_Z = {cam_z - 110:.1f}
	f.MP_OPTIONS_LOOK_X = {cam_x:.1f}
	f.MP_OPTIONS_LOOK_Z = {cam_z:.1f}
end
'''
    w("common/defines/zz_indochina_map.lua", defines, crlf=True)

    # =============================== localisation =========================================================
    L = ["l_english:"]
    seen = {}
    clashes = []          # one key asked to carry two different texts: the game would show only one of them

    def loc(k, v):
        if k in seen:
            if seen[k] != v:
                clashes.append(k)
            return
        seen[k] = v
        v = v.replace('"', "'")
        L.append(f' {k}:0 "{v}"')
    for s in states:
        loc(f"STATE_{s['id']}", s["name"])
    for rg in regions:
        loc(f"STRATEGICREGION_{rg['id']}", rg["name"])
    for pid, (v, nm) in sc["vps"].items():
        loc(f"VICTORY_POINTS_{pid}", nm)

    def country_loc(tag, name, long, adj):
        for ideo in ideology.ORDER:
            loc(f"{tag}_{ideo}", name)
            loc(f"{tag}_{ideo}_DEF", long)
            loc(f"{tag}_{ideo}_ADJ", adj)
        loc(tag, name)
        loc(f"{tag}_DEF", long)
        loc(f"{tag}_ADJ", adj)
    for tag, d in TAGS.items():
        country_loc(tag, d["name"], d["long"], d["adj"])
    country_loc("RVN_SOV", "State of Vietnam", "the State of Vietnam", "Vietnamese")
    country_loc("CAM_KHR", "Khmer Republic", "the Khmer Republic", "Khmer")
    lng = ideology.GROUP_OF[COUP_IDEOLOGY["CAM_lon_nol"]]
    loc(f"CAM_{lng}_party_1970", COUP_PARTY[0])
    loc(f"CAM_{lng}_party_1970_long", COUP_PARTY[1])
    for k, v in ideology.loc_entries():   # the ideology groups (0.2's names), their modifiers and sub-ideologies
        loc(k, v)
    for k, v in WAR["loc"]:   # the war layer's rules, decisions, spirits and events
        loc(k, v)
    for k, (nm, ds) in list(IDEA_TEXT.items()) + list(UNIT_TEXT.items()):
        loc(k, nm)
        loc(k + "_desc", ds)
    for tag in TAGS:
        for ideo, (short, long_) in GENERIC_PARTY.items():
            short, long_ = PARTY.get(tag, {}).get(ideo, (short, long_))
            loc(f"{tag}_{ideo}_party", short)
            loc(f"{tag}_{ideo}_party_long", long_)
        for d_, by in PARTY_DATED.get(tag, {}).items():
            for ideo, (short, long_) in by.items():
                loc(f"{tag}_{ideo}_party_{YEAR[d_]}", short)
                loc(f"{tag}_{ideo}_party_{YEAR[d_]}_long", long_)
    for tok, (nm, _) in LEADER_CHARS.items():
        loc(tok, nm)
    for tok, g in GENERALS.items():
        loc(tok, g[0])
    for d_, B_ in BOOKMARKS.items():
        loc(f"{B_['key']}_NAME", B_["name"])
        loc(f"{B_['key']}_DESC", B_["desc"])
        for t_, txt in COUNTRY_DESC[d_].items():
            loc(f"{t_}_{YEAR[d_]}_DESC", txt)
        loc(f"OTHER_{YEAR[d_]}_DESC", OTHER_DESC[d_])
    loc("us_offmap", "Off-map Bases")
    for k, v in (("IC_army_effort", "Army Effort"), ("IC_political_effort", "Political Effort"), ("IC_air_effort", "Air Effort"), ("IC_naval_effort", "Naval Effort"), ("IC_national_unity", "National Unity")):
        loc(k, v)
        loc(k + "_desc", "Placeholder focus for the map sandbox.")
    for t_ in ("VIN", "RVN", "USA", "NLF"):
        loc(f"difficulty_adjustment_{t_.lower()}", f"Strengthen {TAGS[t_]['long']}")
    assert not clashes, f"localisation keys given two different texts: {sorted(set(clashes))}"
    text = "\n".join(L) + "\n"
    w("localisation/english/replace/indochina_map_l_english.yml", text, bom=True)
    w("localisation/replace/indochina_map_replace_l_english.yml", text, bom=True)

    # ---- portraits: silhouettes, or the pictures in PORTRAITS (portraits.py, shipped as add_portraits.py) ------------
    import portraits
    _, pnotes, pfailed = portraits.apply(MOD, PORTRAITS, quiet=True)
    for n in pnotes + list(pfailed.values()):
        print("portrait picture not used:", n)
    os.makedirs(os.path.join(BUILD, "indochina_portraits"), exist_ok=True)
    with open(os.path.join(BUILD, "indochina_portraits", "WHO_NEEDS_A_PICTURE.txt"), "wb") as f:
        f.write(portraits.who_text(MOD).replace("\n", "\r\n").encode("utf-8"))
    shutil.copyfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "portraits.py"), os.path.join(BUILD, "add_portraits.py"))

    # ---- technology calendar: retime.py, shipped as retime_tech.py with this build's spec written into it ------------
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "retime.py")).read()
    spec_line = "SPEC = {}  # @SPEC@ (filled in by the mod's build: calendar, pace, starting-technology lags and lists per country)"
    assert src.count(spec_line) == 1
    spec_txt = ["{"]
    for i_, (k_, v_) in enumerate(era_spec.items()):
        end_ = "," if i_ < len(era_spec) - 1 else ""
        if isinstance(v_, dict):
            spec_txt.append(f' {json.dumps(k_)}: {{')
            spec_txt += [f'  {json.dumps(kk)}: {json.dumps(vv)}' + ("," if j_ < len(v_) - 1 else "") for j_, (kk, vv) in enumerate(v_.items())]
            spec_txt.append(" }" + end_)
        else:
            spec_txt.append(f' {json.dumps(k_)}: {json.dumps(v_)}{end_}')
    spec_txt = "\n".join(spec_txt + ["}"])
    assert json.loads(spec_txt) == json.loads(json.dumps(era_spec))
    src = src.replace(spec_line, 'SPEC = json.loads(r"""\n' + spec_txt + '\n""")  # written by the mod\'s build')
    src = src.replace("@MOD_NAME@", MOD_NAME).replace("@PACE@", f"{ERA_PACE:g}").replace("@CALENDAR@", retime.calendar_text(ERA_ANCHORS, indent="    "))
    with open(os.path.join(BUILD, "retime_tech.py"), "w", newline="\n") as f:
        f.write(src)

    # =============================== AI templates ==========================================================
    # brigade and regiment-sized targets for every army (scen_data.AI_TEMPLATES); the base game's folder is replaced
    at = ["# What each AI aims for when it upgrades its division templates: brigades and regiments, like its starting units.",
          "# Written by the Indochina map pipeline (s08_write.py, scen_data.AI_TEMPLATES).", ""]
    for t_, roles in AI_TEMPLATES.items():
        for role, (regs, sup) in roles.items():
            key = f"IC_{role}_{t_}"
            at += [f"{key} = {{", f"\tavailable_for = {{ {t_} }}", f"\trole = {role}", "\tupgrade_prio = { base = 1 }",
                   f"\t{key}_brigade = {{", "\t\tupgrade_prio = { base = 1 }", "\t\ttarget_template = {"]
            if sup:
                at += ["\t\t\tsupport = {"] + [f"\t\t\t\t{k} = {v}" for k, v in sup.items()] + ["\t\t\t}"]
            at += ["\t\t\tregiments = {"] + [f"\t\t\t\t{k} = {v}" for k, v in regs.items()] + ["\t\t\t}", "\t\t}", "\t}", "}", ""]
    w("common/ai_templates/indochina_templates.txt", "\n".join(at), crlf=True)

    # =============================== descriptor ===========================================================
    # Folders this mod replaces with its own files (some left empty). The base game's AI strategies and strategy plans are
    # left out because they name places this map does not have: the generic default_area_priority (every country) asks
    # for the areas pacific, scandinavia and suez, and others steer navies away from strategic regions up to 232 (this
    # map has 43). Its general history (generic advisors) and focus inlay windows are for its own countries and focus
    # trees. The two first launches (1.20.1) ran with all of these empty up to the tutorial, which was their crash
    # (tutorial.py); the tutorial folder is replaced too, though the game reads tutorial/tutorial.txt by name anyway.
    # Its AI templates aim at full divisions (three of its files are for our USA, SIA and PRC): the mod ships its own.
    replace = ["history/states", "history/countries", "history/units", "history/general", "map/strategicregions", "map/supplyareas", "events",
               "common/on_actions", "common/national_focus", "common/focus_inlay_windows", "common/decisions", "common/decisions/categories",
               "common/bookmarks", "common/country_tags", "common/countries", "common/characters", "common/ai_areas", "common/ai_strategy",
               "common/ai_strategy_plans", "common/achievements", "common/difficulty_settings", "common/ai_templates", "tutorial",
               "tests", "scenario_tests", "scenario_tests/effects", "scenario_tests/tests", "scenario_tests/triggers"]
    desc = [f'version="{VERSION}"', "tags={", '\t"Map"', '\t"Historical"', "}", f'name="{MOD_TITLE}"', 'picture="thumbnail.png"',
            'supported_version="1.20.*"']
    desc += [f'replace_path="{r}"' for r in replace]
    w("descriptor.mod", "\n".join(desc) + "\n")
    with open(os.path.join(BUILD, MOD_NAME + ".mod"), "w") as f:
        f.write("\n".join(desc) + f'\npath="mod/{MOD_NAME}"\n')

    # ---- a plain list of every division, for checking and for the README -------------------------------------------
    rows = ["tag;date;unit;template;province;state;placement"]
    for tag, d_, nm, tn, pid, kind in placements:
        rows.append(f"{tag};{d_};{nm};{tn};{pid};{st_by_id[P[pid - 1]['state']]['name']};{kind}")
    with open(os.path.join(BUILD, "order_of_battle.csv"), "w") as f:
        f.write("\n".join(rows) + "\n")
    json.dump(dict(placements=placements, oob_files={f"{k[0]}|{k[1]}": v for k, v in oob_files.items()},
                   field_files={f"{k[0]}|{k[1]}": v for k, v in field_files.items()}), open(cpath("oob.json"), "w"))

    # ---- README -------------------------------------------------------------------------------------------
    n_wall = len(wj["wall_ids"])
    n_land = sum(1 for p in P if p["type"] == "land") - n_wall
    n_sea = sum(1 for p in P if p["type"] == "sea")
    n_div = {d_: sum(1 for x in placements if x[1] == d_ and x[5] not in ("founding", "uprising")) for d_ in DATES}
    grp = [("land", "land"), ("armor", "armour"), ("air", "air"), ("naval", "naval"), ("industry", "industry"), ("electronics", "electronics")]
    lag_rows = ["        " + "     " + "".join(f"{lab:>12}" for _, lab in grp)]
    for t_ in ("USA", "PRC", "VIN", "RVN", "SIA", "LAO", "CAM", "NLF", "PTL", "KHR"):
        lag_rows.append("        " + f"{t_:<5}" + "".join(f"{'-' if ERA_LAGS[t_][g] is None else ERA_LAGS[t_][g]:>12}" for g, _ in grp))
    lag_table = "\n".join(lag_rows)
    calendar = retime.calendar_text(ERA_ANCHORS, indent="        ")
    readme = f"""INDOCHINA MAP (VIETNAM WAR) - version {VERSION} - test build
Built for Hearts of Iron IV 1.20.x. Not yet launched in the game: treat the first run as a test.

INSTALL
  1. Copy both "{MOD_NAME}.mod" and the folder "{MOD_NAME}" into
        Documents/Paradox Interactive/Hearts of Iron IV/mod/
     If an older version is installed, delete its "{MOD_NAME}" folder first: copying over it
     would leave old state and army files behind, and the game would load both.
     add_portraits.py, retime_tech.py and the folder indochina_portraits go there too.
  2. Run retime_tech.py once (see TECHNOLOGY). Without it the mod works on the base game's
     1918-1946 technology dates.
  3. In the launcher, make a playset with only this mod enabled.
  4. Start the game with the launch option  -debug  (Steam: Properties > Launch options).
  5. Try each of the three bookmarks. If anything crashes or looks wrong, send back
        Documents/Paradox Interactive/Hearts of Iron IV/logs/error.log
     Expect a long error.log either way: base-game content that refers to countries and
     states that no longer exist is reported there. What matters is the first map, state,
     history and unit errors, and whatever is printed last before a crash.

LEADER PORTRAITS
  Every leader and general has a portrait slot. This build fills each with a neutral silhouette
  (collar and tie for politicians, peaked cap for generals). To use real pictures:
    1. Put one picture per person in the folder indochina_portraits, named after the person
       ("Ho Chi Minh.jpg") or the character key ("VIN_ho_chi_minh.png"). The folder's
       WHO_NEEDS_A_PICTURE.txt lists all {len(LEADER_CHARS) + len(GENERALS)}. Any size; jpg, png, webp, bmp or tif.
    2. Run add_portraits.py, which sits next to the {MOD_NAME} folder (Python 3 with Pillow:
       python -m pip install pillow; on Windows a double-click works). It crops each picture to
       the game's sizes (156x210 for the leader and general screens, 65x67 for advisor slots),
       tones it sepia so pictures from different sources match (--colour keeps the colours),
       saves it in {MOD_NAME}/gfx/leaders/indochina and gfx/advisors/indochina, and points
       the characters at it.
    3. Run it again whenever you add or change a picture, and after installing a new version of the
       mod, which comes with the silhouettes again.
  Wikimedia Commons has public-domain pictures of many of these people (official U.S. government
  portraits, for example). Check each picture's licence before you share the mod.

TECHNOLOGY: A 1945-1975 CALENDAR
  The base game dates its technology tree 1918-1946, so in 1954 every technology would already be
  "current". retime_tech.py moves the tree onto this mod's years. It needs the game's own technology
  files, which the mod cannot ship, so it reads them from your installation (nothing there changes)
  and writes re-dated copies into the {MOD_NAME} folder.
    1. Keep retime_tech.py next to the {MOD_NAME} folder (Python 3.8 or later, nothing else).
    2. macOS: open Terminal, type  python3  and a space, drag retime_tech.py into the window, press
       Return (if macOS asks whether Terminal may use your Documents folder, allow it).
       Windows: double-click it. It finds a Steam installation and the mod by itself;
       otherwise name the game folder:  python3 retime_tech.py --game "<Hearts of Iron IV folder>"
       (Steam: right-click Hearts of Iron IV > Manage > Browse local files opens it).
    3. Run it again after every game update and after installing a new version of the mod.
       python3 retime_tech.py --undo puts the base game's dates back.
  What it changes. Names, effects and research costs of the technologies stay the same.
    * each technology's year (researching it earlier costs extra), the dates the AI times its
      research by, and each equipment model's year:
{calendar}
    * the year labels down the side of each technology folder
    * research pace: each technology takes {ERA_PACE:g} times the base game's days and each year ahead of
      time costs 1/{ERA_PACE:g} of the penalty, so a year of research covers as much of the tree as a year
      in the base game (common/defines/zz_indochina_research_pace.lua; --pace 1 for the base game's speed)
    * starting technologies: what was current at the bookmark, less these years per group of folders
      (land = infantry, support and artillery; - = none of that group):
{lag_table}
      The insurgents get no vehicles, paratroopers or marines. Doctrines, alternatives the player
      chooses between, and branches of DLCs you do not own are left out. Everyone keeps the support
      companies and artillery their armies start with.
      --no-era keeps the mod's own short lists instead.
  retime_tech_report.txt in the mod folder says what was done and lists anything that did not fit
  your game version. Send it back with error.log if something looks wrong.

THE MAP
  {W} x {H} px, about {KM_PER_PX:.2f} km per pixel, {LON_LEFT:.1f}E-{LON_RIGHT:.1f}E, {LAT_BOT:.0f}N-{LAT_TOP:.0f}N, true to scale at {PHI0}N.
  {len(P)} provinces: {n_land} land (about {PROV_SPACING_KM / LIN_DENSITY:.0f} km across in Indochina and Thailand, larger in China),
  {n_sea} sea, 1 lake (Tonle Sap) and {n_wall} in the thin impassable strips sealing the west and east edges.
  {len(states)} states and {len(regions)} strategic regions with monsoon weather; {len(sc['vps'])} victory points,
  {len(sc['supply_nodes'])} supply nodes, {len(sc['straits'])} straits, railways, naval and air bases, about 160 rivers.
  Burma, Malaya, Hong Kong and Macau are impassable grey land with no owner. They are scenery only.
  The island in the south-east corner, "U.S. Pacific Bases", is not real geography: it stands in for
  Okinawa, the Philippines, Guam and Hawaii, and holds the American war economy and reserves.

THE THREE BOOKMARKS
  Geneva, 22 July 1954        Peace. Vietnam divided at the 17th parallel; the State of Vietnam
                              (South Vietnam under its 1954 name) led by Ngo Dinh Diem; the Pathet Lao
                              in Phongsaly and Sam Neua; the French Expeditionary Corps and the sect
                              armies still in the South. The whole war lies ahead (see THE WAR).
  Fall of Diem, 1 Oct 1963    The Viet Cong (own country, tag NLF) hold War Zone C and the U Minh forest
                              and {len(active_pockets(D63))} base areas ({len(pk_prov[D63])} provinces) scattered across the South;
                              they are at war with South Vietnam.
                              The Pathet Lao, holding the Plain of Jars and the trail, are at war with Laos.
                              North Vietnam and the United States are not at war yet: each has a decision
                              to enter. The Buddhist crisis is at its height and the generals are plotting.
  Vietnamization, 1 Jan 1968  One war: North Vietnam, the Viet Cong and the Pathet Lao against South Vietnam,
                              the United States, Thailand and Laos. Cambodia stays neutral but lets the
                              North Vietnamese through. American, Thai and North Vietnamese divisions
                              stand where they were deployed (Khe Sanh, the DMZ, the Central Highlands,
                              III Corps, the Delta, the base areas in Laos and Cambodia).
  Cambodia, any bookmark      China has a decision to back the Khmer Rouge uprising (their own country, tag
                              KHR, in Ratanakiri, at war with Cambodia); Cambodia has Lon Nol's coup, which
                              makes it the Khmer Republic and takes it into South Vietnam's war (the Khmer
                              Rouge rise with it if they have not already).
  Viet Cong base areas        Pockets of Viet Cong-held provinces inside South Vietnam, after period maps of
                              their war zones and base areas: {len(active_pockets(D63))} in 1963, {len(active_pockets(D68))} in 1968 ({len(pk_prov[D68])} provinces), and the
                              first {len(active_pockets(FOUNDING))} when North Vietnam founds the NLF in the 1954 game. Each starts with one
                              to three local-force battalions. What keeps them alive:
                              - the guerrilla battalion (ic_guerrilla): cheap, light on supply, strong
                                defending jungle, marsh and hills, weak in open country;
                              - People's War: half the out-of-supply and attrition penalties, a quarter less
                                supply used, a bonus defending core territory;
                              - Ho Chi Minh Trail: {TRAIL['manpower']} men and {TRAIL['equipment']} infantry equipment a month from the North, twice that once
                                North Vietnam is at war with Saigon; the US decision "Bomb the Ho Chi Minh
                                Trail" halves it for 90 days;
                              - local recruitment: a base area whose heart the Viet Cong still hold raises a
                                new local-force battalion every {RECRUIT['cooldown_months']} months at most ({RECRUIT['manpower']} manpower). Units
                                cut off from their capital get no reinforcements in this game, so this is
                                how pockets replace losses. The Viet Cong Base Areas decisions put an icon
                                on each state with base areas, and their tooltips show each area's status;
                                the spirits Base Areas (Viet Cong) and Viet Cong Base Areas (South Vietnam,
                                United States) explain the rule;
                              - more state supply in the countryside (shared by everyone in a state,
                                split by who holds its provinces).
  Units on the map: {n_div[D54]} (1954), {n_div[D63]} (1963), {n_div[D68]} (1968). They are brigades and regiments of
  3-4 battalions (about a third of a division; the game still calls them divisions): each division of the period is
  there as its brigades or regiments. The full list, with locations, is in order_of_battle.csv next to this file.

  Countries: North Vietnam VIN, South Vietnam RVN, Viet Cong NLF, Laos LAO, Pathet Lao PTL,
  Cambodia CAM, Thailand SIA, China PRC (Yunnan, Guangxi, Guangdong, Hainan) and the United States USA.
  The Khmer Rouge KHR exist only once their uprising starts.
  All are playable; the bookmark screen lists seven per date, the others can be picked on the map.
  Leaders per date (Diem, Thieu; Eisenhower, Kennedy, Johnson; Phibun, Sarit, Thanom; Ho, Mao,
  Souvanna Phouma, Souphanouvong, Sihanouk, Nguyen Huu Tho) and a few generals per country; events
  bring in the rest (Duong Van Minh, Nixon, Goldwater, Humphrey, McGovern, Ford, Le Duan, Truong Chinh,
  Lon Nol).
  Laws per country and date (conscription and economy: North Vietnam on extensive conscription from
  1954 and service by requirement and a war economy by 1968, South Vietnam from limited conscription
  to extensive, the Viet Cong and Khmer Rouge all-out, Cambodia and Laos on volunteers at first).

THE WAR: HISTORICAL MODE, DECISIONS AND EVENTS
  Each bookmark starts as history had it. From then on the war's big choices are decisions, open to
  whoever plays the country. With historical mode on, the AI makes them at their historical dates, so
  a game watched in observer mode plays out much as the war did; a player's own choices change what
  follows (the AI only takes a historical decision once it could really be taken).
  Historical mode is the game's own "Historical Focus" setting (game rules screen). The "Vietnam War"
  rules override it per country: Historical, Free, or follow the setting; the United States also has
  Hawk and Dove. Events that put a choice to a country offer its player the alternatives too; in
  historical mode the AI takes the historical option. Every decision and event writes a line to
  game.log, so a run can be checked.
  Foreign aid      The United States aids South Vietnam, Laos, Thailand and Cambodia, China aids North
                   Vietnam, each at a level of 0-3 (a national spirit on the receiver): equipment every
                   month, paid for in political power. Donors raise or cut it with decisions,
                   receivers ask for more (the donor gets an event). In historical mode an AI donor
                   follows the historical levels (American aid to Saigon cut in 1974-75, Cambodia's
                   refusal in 1963 and the return after Lon Nol's coup, China's increase in 1965).
  United States    Operation Momentum (1961), green-light the generals or stand by Diem (1963), the
                   Gulf of Tonkin Resolution (1964), commit combat forces (1965: the Pacific bases'
                   divisions land at Saigon), send more troops (four waves, 1965-67, with the Korean
                   and Australian contingents), Rolling Thunder (1965) and the bombing halt (1968),
                   bomb the trail, Vietnamization (1969: a state's American units go home every two
                   months, the delta first), the Cambodian incursion (1970), Linebacker and Linebacker II
                   (1972), terms in Paris (1973: the Americans leave the war); and, off history's path,
                   bring the boys home without a treaty, or go back in when Saigon is falling. How far
                   the United States goes is its commitment (below). War weariness costs war support
                   every month while Americans fight, more at each step of the commitment and more while
                   the North is bombed; when it falls below 30 % the antiwar movement forces a choice (the
                   silent majority, a crackdown, a promise of a way out that opens the Paris talks, or
                   the end of the draft). Presidential elections in 1960, 1964, 1968 and 1972 (events; in
                   historical mode Kennedy, Johnson, Nixon twice); Kennedy's assassination and Nixon's
                   resignation in historical mode. If a coup against Diem fails, Washington works with
                   him again or cuts his aid.
  North Vietnam    Found the NLF (1960), open the southern front (1964), the Tet general offensive
                   (1968: offensive spirits for 60 days, the Viet Cong raise more battalions, then pay for
                   it; the Americans lose heart, Saigon rallies), talks in Paris (1968), the Easter
                   offensive (1972) and the Ho Chi Minh Campaign (1975; South Vietnam collapses faster if
                   American aid has been cut). Ho Chi Minh dies in 1969: Le Duan leads and puts the
                   South first, as in history, or Truong Chinh puts the North first (more stability,
                   less war support, readier to talk). After Tet the Viet Cong refill their ranks with
                   northern regulars (as in history: quick, but Hanoi runs the movement) or from the
                   villages (slower). The bombing damages a factory or a railway every month; Chinese
                   support troops (1965-70) help with the repairs and the anti-aircraft guns.
  South Vietnam    Break the sects or buy them (1955), proclaim the Republic (1955), send the French
                   home (1956, by 1957 at the latest), the Buddhist crisis of 1963 (three events, each
                   with a way out: the Hue shootings in May, the joint communique in June, Nhu's plan to
                   raid the pagodas in August; or reconcile with the Buddhists by decision), the
                   generals' coup (an event after the Americans' green light, or on its own if Diem's
                   regime is collapsing; a Diem who defuses the crisis may never face it), the National
                   Leadership Council (Thieu, 1965), general mobilization (1968), Land to the Tiller (1970).
  China            Support troops for the North (1965) and their withdrawal (1970), the Khmer Rouge
                   uprising (1968), and, off history's path, entering the war if American or South
                   Vietnamese troops occupy North Vietnamese territory.
  Laos, Cambodia, Thailand
                   The Pathet Lao take up arms again (1959) and leave the coalition (1963); Laos accepts
                   neutralisation at Geneva (1962); Cambodia renounces American aid (1963), opens the
                   Sihanouk trail (1966) and gets Lon Nol's coup (1970); Thailand sends the Queen's Cobras
                   (1967) and the Black Panther Division (1968). The Pathet Lao get men and weapons from
                   Hanoi every month.

THE AMERICAN COMMITMENT
  The United States climbs a ladder of five steps (the American Commitment decisions): {", ".join(c_["name"] for c_ in US_COMMITMENT[:-1])}
  and the ahistorical {US_COMMITMENT[-1]["name"]}. 1954 and 1963 start at {US_COMMITMENT[0]["name"]}; 1968 at {US_COMMITMENT[3]["name"]}, with its forces in place.
  Committing the combat forces is the first step up. Each step up costs political power and needs war support
  ({", ".join(f'{c_["name"]} {c_["escalate"]:.0%}' for c_ in US_COMMITMENT if c_["escalate"])}) and {US_COMMITMENT_COOLDOWN} days since the last change. A step
  * is a national spirit: how much of America's industry works for the war (factory and dockyard output,
    consumer goods), standing for the factories the island cannot hold;
  * sends a carrier task force to the Pacific bases and, the first time, aircraft of the bookmark's designs;
  * sets the ceiling on American units outside the Pacific bases ({", ".join(f'{c_["name"]} {c_["ceiling"]}' for c_ in US_COMMITMENT[1:])};
    the Korean and Australian contingents count). Every unit above it costs war support every month;
  * opens the build-up waves (two at {US_COMMITMENT[2]["name"]}, two more at {US_COMMITMENT[3]["name"]}) and the bombing
    campaigns ({US_COMMITMENT[1]["name"]} or more; the strikes on the North grow heavier at {US_COMMITMENT[3]["name"]} and
    {US_COMMITMENT[4]["name"]}); {US_COMMITMENT[4]["name"]} calls up three National Guard divisions;
  * costs war support every month while Americans fight ({", ".join(f'{c_["weariness"]:.1%}' for c_ in US_COMMITMENT[1:])}).
  When war support falls below the step's line ({", ".join(f'{c_["name"]} {c_["pushback"]:.0%}' for c_ in US_COMMITMENT if c_["pushback"])}),
  Congress pushes back (an event): accept the cuts (one step down) or defy Congress (political power and
  stability; no new pushback for half a year). A step down, taken or forced, sends the step's task force
  home (and the National Guard), and the units above the lower ceiling return to the Pacific bases, the
  delta first and Saigon last. Leaving the war brings the commitment back to {US_COMMITMENT[0]["name"]}. In historical mode the
  AI takes the steps at the historical dates ({", ".join(f'{US_COMMITMENT[lv]["name"]} {dt}' for lv, dt in sorted(US_COMMITMENT_HIST.items()))};
  down again {" and ".join(dt for dt, _ in US_SCALE_BACK_HIST)}) and Congress leaves it alone.

AIR FORCES AND NAVIES
  Planes and ships per country (1954, 1963, 1968):
{chr(10).join("    " + r for r in forces.summary())}
  With By Blood Alone the planes are designs (F-86, F-100, F-4, A-1, A-4, B-52; MiG-15, -17 and -21,
  Il-28; by the United States and China); without it the base game's plane types of the same era.
  With Man the Guns the ships are hull designs (Essex, Gearing, Cleveland, Tang ...), without it the
  base game's ship types. American air and naval forces start at the Pacific bases.

HOW IT IS SET UP (for when you extend it)
  * Owners change by date in history/states (dated blocks); leaders, politics, technology and
    armies change in the dated blocks of history/countries. Starting technologies sit between
    "# >>> IC_ERA_TECHS" and "# <<< IC_ERA_TECHS" lines, which retime_tech.py rewrites.
  * The base game's AI research weights (common/ai_focuses) are kept; builds before 0.4.0 removed
    them, which can leave AI countries with nothing they want to research.
  * Wars, occupied states, military access and the troops standing in other countries' territory
    are created once at game start by common/on_actions/00_on_actions.txt. History files cannot
    declare these because the wars do not exist yet when the history is read.
  * The United States fights in a faction of the mod's own, the Anti-communist Forces (common/factions), formed by
    script when it commits its combat forces (and at the 1968 start), joined by Thailand with its volunteers
    and dismantled when the United States leaves the war. The game creates and moves units only into
    provinces held by their owner or an ally (same faction, or overlord and subject); military access and
    fighting the same war are not enough. Every other alliance is co-belligerence plus military access.
  * The war layer is written by the pipeline's war.py: decisions in common/decisions/indochina_war.txt
    (each calls a scripted effect IC_do_<name> in common/scripted_effects/indochina_war_effects.txt,
    which on_weekly_<TAG> also calls for an AI country in historical mode), events in
    events/indochina_war.txt (namespace indochina), game rules in common/game_rules, historical-mode
    triggers (IC_hist_<TAG>) in common/scripted_triggers, the war's national spirits in
    common/ideas/indochina_war_ideas.txt and the start-up state of each bookmark in
    IC_war_setup_<year>. The Khmer Rouge uprising is the scripted effect in zz_indochina_effects.txt.
  * Air forces and navies (forces.py): the history files pick the DLC branch with has_dlc; designs
    are created in the history of the country that builds them.
  * The Khmer Rouge fly the red flag with the yellow Angkor Wat that they adopted in 1976, so they
    can be told apart from the kingdom (in 1968 they still used the royal flag). The Khmer Republic
    uses its October 1970 flag from the day of the coup.

KNOWN LIMITS OF THIS BUILD
  * The war layer has not been played through yet: dates, costs and AI weights are first guesses.
  * The Soviet Union is not on the map: China is North Vietnam's only supplier.
  * Carriers start without aircraft on board; the planes are land-based at the Pacific bases.
  * Unit names and locations are historical where known; Chinese divisions are named after
    their garrison towns because their 1950s-60s locations are approximate. The South Korean and
    Australian contingents are American units (the United States paid for and supplied them).
  * Resources and state categories are single values for all three dates (population, factories,
    infrastructure and air and naval bases change by bookmark).
  * No focus trees beyond a five-focus placeholder: the war is driven by decisions and events.
  * Technology is the base game's tree under its own names: retime_tech.py moves the dates, so
    Infantry Equipment I, II and III stay, just in later years. No new technologies yet.
  * Unit speed and air range follow the real map scale (MAP_SCALE_PIXEL_TO_KM in
    common/defines/zz_indochina_map.lua) and may need tuning.

DATA SOURCES
  Natural Earth (public domain): coastline, borders, provinces, cities, colours and shaded relief.
  GSHHG / WDBII via GMT (LGPL / public domain): rivers.
  geoBoundaries (CC BY 4.0): Chinese counties and Burmese districts.
  KDE Marble "Atlas" elevation tiles (public domain): elevation.
  Population by province and bookmark (state manpower): North Vietnam's 1960 census and South Vietnam's
  provincial figures for 1967-70 (Statistisches Bundesamt, Laenderberichte Nord-Vietnam 1963 and 1969,
  Sued-Vietnam 1972), Laos 1962 (Laenderbericht Laos 1971), Cambodia's 1962 census and 1971 estimate and
  Thailand's 1960 and 1970 censuses (statoids.com), China's 1953 and 1964 censuses; town sizes c. 1960
  (the same reports and populstat.info) for victory points. Each state's figure is July 1954 in its
  history file; the start-up script adds the growth to 1963 and 1968.
"""
    w("README.txt", readme, crlf=True)
    with open(os.path.join(BUILD, "README.txt"), "wb") as f:
        f.write(readme.replace("\n", "\r\n").encode("utf-8"))
    print("text files written to", MOD, "; divisions:", n_div)


if __name__ == "__main__":
    main()
