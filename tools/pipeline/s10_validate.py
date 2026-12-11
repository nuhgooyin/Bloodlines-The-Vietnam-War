"""Stage 10: independent checker. Reads the mod back from disk and cross-checks every file against the others,
looking for the problems Hearts of Iron IV reports (or crashes on) at start-up."""
import os
import re
import sys
import glob
import struct
import collections
import numpy as np
from scipy import ndimage as ndi

import cfg  # noqa: E402
import ideology  # noqa: E402
from cfg import MOD as BUILT_MOD  # noqa: E402
from war_data import VANILLA_LAWS, HOSTS, FREE_WORLD, US_COMMITMENT, US_BUILDUP_LEVEL, US_PLANE_ROLES  # noqa: E402
from scen_data import D54, D63, D68  # noqa: E402
MOD = sys.argv[1] if len(sys.argv) > 1 else BUILT_MOD
errors, warnings, notes = [], [], []


def err(m):
    errors.append(m)


def warn(m):
    warnings.append(m)


def read_bmp(path):
    b = open(path, "rb").read()
    assert b[:2] == b"BM", path
    off = struct.unpack("<I", b[10:14])[0]
    hsz, w, h, planes, bpp, comp, imgsz, xp, yp, used, imp = struct.unpack("<IiiHHIIiiII", b[14:54])
    info = dict(w=w, h=h, bpp=bpp, comp=comp, used=used, imp=imp, off=off, size=len(b))
    if bpp == 8:
        rowsz = (w + 3) // 4 * 4
        a = np.frombuffer(b[off:off + rowsz * h], np.uint8).reshape(h, rowsz)[:, :w][::-1]
        pal = np.frombuffer(b[14 + hsz:14 + hsz + 1024], np.uint8).reshape(-1, 4)[:, [2, 1, 0]]
        return a, pal, info
    rowsz = (w * 3 + 3) // 4 * 4
    a = np.frombuffer(b[off:off + rowsz * h], np.uint8).reshape(h, rowsz)[:, :w * 3].reshape(h, w, 3)[::-1, :, ::-1]
    return a, None, info


def blocks(text, key):
    """Yield the brace-balanced bodies of `key = { ... }` occurrences."""
    for m in re.finditer(r"\b" + re.escape(key) + r"\s*=\s*\{", text):
        i = m.end()
        depth = 1
        while depth and i < len(text):
            c = text[i]
            depth += c == "{"
            depth -= c == "}"
            i += 1
        yield text[m.end():i - 1]


def strip_comments(t):
    return re.sub(r"#[^\n]*", "", t)


def parse(text):
    """Minimal Paradox-script parser: a list of (key, op, value) where value is a string or a nested list."""
    toks = re.findall(r'"[^"]*"|[{}=<>]|[^\s{}=<>"]+', strip_comments(text))
    pos = 0

    def block():
        nonlocal pos
        items = []
        while pos < len(toks):
            t = toks[pos]
            if t == "}":
                pos += 1
                return items
            if pos + 1 < len(toks) and toks[pos + 1] in ("=", "<", ">"):
                key, op = t.strip('"'), toks[pos + 1]
                pos += 2
                if pos < len(toks) and toks[pos] == "{":
                    pos += 1
                    items.append((key, op, block()))
                else:
                    items.append((key, op, toks[pos].strip('"') if pos < len(toks) else ""))
                    pos += 1
            elif t == "{":
                pos += 1
                items.append((None, None, block()))
            else:
                items.append((None, None, t.strip('"')))
                pos += 1
        return items
    return block()


def vals(items, key):
    return [v for k, _, v in items if k == key]


def one(items, key, default=None):
    v = vals(items, key)
    return v[-1] if v else default


DATE_RE = re.compile(r"^\d{3,4}\.\d{1,2}\.\d{1,2}(\.\d{1,2})?$")


def dkey(s):
    return tuple(int(x) for x in s.split(".")[:3])


def dated(items):
    """Base statements plus dated blocks in date order: [(None, items), ((y, m, d), items), ...]"""
    base = [it for it in items if not (it[0] and DATE_RE.match(it[0]))]
    out = [(None, base)]
    for k, _, v in sorted([it for it in items if it[0] and DATE_RE.match(it[0])], key=lambda it: dkey(it[0])):
        out.append((dkey(k), v))
    return out


def upto(items, date):
    """Statements in force at a start date: the base block plus every dated block on or before it, in order."""
    out = []
    for dk, its in dated(items):
        if dk is None or dk <= date:
            out += its
    return out


def check_retime():
    """Every country file has one marker block per bookmark; as shipped (no manifest) each holds exactly the fallback
    list that the script's SPEC carries, so --undo restores the shipped files byte for byte."""
    import importlib.util
    script = next((p_ for p_ in (os.path.join(MOD, "tools", "retime_tech.py"), os.path.join(os.path.dirname(MOD), "retime_tech.py"))
                   if os.path.isfile(p_)), None)
    if not script:
        err("retime_tech.py is missing (next to the mod folder, or in its tools folder)")
        return
    sys.dont_write_bytecode = True  # no __pycache__ next to the shipped script
    spec_ = importlib.util.spec_from_file_location("retime_tech_shipped", script)
    rt = importlib.util.module_from_spec(spec_)
    try:
        spec_.loader.exec_module(rt)
    except Exception as e:  # noqa: BLE001 - any failure to import is a build error
        err(f"retime_tech.py does not load: {e}")
        return
    S = rt.SPEC
    for k_ in ("anchors", "pace", "lags", "floor", "fallback", "mod_name", "mod_title", "version"):
        if k_ not in S:
            err(f"retime_tech.py SPEC has no {k_}")
            return
    if any(ph in (rt.__doc__ or "") for ph in ("@CALENDAR@", "@PACE@", "@MOD_NAME@")):
        err("retime_tech.py still has build placeholders in its help text")
    desc_text = open(os.path.join(MOD, "descriptor.mod"), encoding="utf-8").read()
    if S["mod_title"] not in desc_text or f'version="{S["version"]}"' not in desc_text:
        err("retime_tech.py SPEC does not match descriptor.mod (title or version)")
    retimed = os.path.isfile(os.path.join(MOD, rt.MANIFEST))
    seen = collections.Counter()
    for fn in glob.glob(os.path.join(MOD, "history", "countries", "*.txt")):
        t = open(fn, encoding="utf-8").read().replace("\r\n", "\n")
        tag = os.path.basename(fn).split(" - ")[0]
        n_open, n_close = t.count(rt.MARK_OPEN), t.count(rt.MARK_CLOSE)
        found = [(m.group(2), m.group(3), m.group(4)) for m in rt.BLOCK_RE.finditer(t)]
        if n_open != n_close or n_open != len(found):
            err(f"{os.path.basename(fn)}: unpaired starting-technology markers")
        for tg, yr, body in found:
            key = f"{tg} {yr}"
            seen[key] += 1
            if tg != tag:
                err(f"{os.path.basename(fn)}: marker for {tg}")
            if key not in S["fallback"]:
                err(f"{os.path.basename(fn)}: marker {key} is not in retime_tech.py's SPEC")
                continue
            if not retimed:
                ind = re.match(r"[ \t]*", body).group(0) if body else ""
                want = "".join(ind + x + "\n" for x in rt.fallback_lines(S, key))
                if body != want:
                    err(f"{os.path.basename(fn)}: block {key} differs from the list retime_tech.py --undo would restore")
    for key in S["fallback"]:
        if seen[key] != 1:
            err(f"starting-technology block {key} appears {seen[key]} times")
    for tag in S["lags"]:
        if set(S["lags"][tag]) != {"land", "armor", "air", "naval", "industry", "electronics"}:
            err(f"retime_tech.py SPEC lags for {tag} have the wrong groups")
    # history parses with the blocks in the right place: the 1954 block in the base section, the others dated
    for fn in glob.glob(os.path.join(MOD, "history", "countries", "*.txt")):
        items = parse(open(fn, encoding="utf-8").read())
        base_t = [v for k, _, v in items if k == "set_technology"] + [v for k, _, v in items if k == "if"]
        if not base_t:
            err(f"{os.path.basename(fn)}: no starting technologies in the base section")
    notes.append(f"starting-technology blocks: {sum(seen.values())} in {len(glob.glob(os.path.join(MOD, 'history', 'countries', '*.txt')))} files"
                 + (" (re-dated by retime_tech.py)" if retimed else " (as shipped)"))


def main():
    M = os.path.join(MOD, "map")
    # ---------------- provinces.bmp / definition.csv -----------------------------------------------
    rgb, _, info = read_bmp(os.path.join(M, "provinces.bmp"))
    H, W = rgb.shape[:2]
    if info["bpp"] != 24:
        err("provinces.bmp is not 24-bit")
    if W % 256 or H % 256:
        err(f"provinces.bmp size {W}x{H} is not a multiple of 256")
    if W * H > 13238272:
        err("provinces.bmp exceeds the maximum area")
    raw = open(os.path.join(M, "definition.csv"), "rb").read()
    if b"\r\n" not in raw or raw.replace(b"\r\n", b"").count(b"\n"):
        err("definition.csv must use CRLF line endings throughout")
    rows = [r.split(";") for r in raw.decode().split("\r\n") if r]
    if rows[0] != ["0", "0", "0", "0", "land", "false", "unknown", "0"]:
        err("definition.csv first line must be the 0 province")
    defs = {}
    col2id = {}
    valid_terr = {"plains", "forest", "hills", "mountain", "jungle", "marsh", "desert", "urban", "ocean", "lakes"}
    for k, r in enumerate(rows[1:], start=1):
        if len(r) != 8:
            err(f"definition.csv line {k + 1}: wrong column count")
            continue
        pid = int(r[0])
        if pid != k:
            err(f"definition.csv ids not sequential at {pid}")
        c = (int(r[1]), int(r[2]), int(r[3]))
        if c in col2id:
            err(f"duplicate colour {c} for provinces {col2id[c]} and {pid}")
        col2id[c] = pid
        if r[4] not in ("land", "sea", "lake"):
            err(f"province {pid}: bad type {r[4]}")
        if r[6] not in valid_terr:
            err(f"province {pid}: bad terrain {r[6]}")
        if r[4] == "sea" and r[6] != "ocean":
            err(f"sea province {pid} must have ocean terrain")
        if r[4] == "lake" and r[6] != "lakes":
            err(f"lake province {pid} must have lakes terrain")
        if r[4] == "sea" and r[7] != "0":
            err(f"sea province {pid} must have continent 0")
        if r[4] == "land" and r[7] == "0":
            err(f"land province {pid} needs a continent")
        defs[pid] = dict(type=r[4], coastal=r[5] == "true", terrain=r[6], continent=int(r[7]))
    N = len(defs)
    key = rgb[..., 0].astype(np.int64) << 16 | rgb[..., 1].astype(np.int64) << 8 | rgb[..., 2]
    uq = np.unique(key)
    lut = {(c[0] << 16 | c[1] << 8 | c[2]): pid for c, pid in col2id.items()}
    missing = [int(u) for u in uq if int(u) not in lut]
    if missing:
        err(f"{len(missing)} colours in provinces.bmp are not in definition.csv, e.g. {missing[:3]}")
    unused = set(lut) - set(int(u) for u in uq)
    if unused:
        err(f"{len(unused)} provinces in definition.csv are not painted")
    keys_sorted = np.array(sorted(lut))
    idvals = np.array([lut[k_] for k_ in keys_sorted])
    prov = idvals[np.searchsorted(keys_sorted, key)]
    # the game's "one-pixel province color" check: a pixel with no 4-neighbour of its own province (joined only at a corner)
    q_ = np.pad(prov, 1, constant_values=-1)
    c_ = q_[1:-1, 1:-1]
    iso = (q_[:-2, 1:-1] != c_) & (q_[2:, 1:-1] != c_) & (q_[1:-1, :-2] != c_) & (q_[1:-1, 2:] != c_)
    if iso.any():
        ys_, xs_ = np.where(iso)
        err(f"provinces.bmp: {len(xs_)} one-pixel province islands (joined to their province only at a corner), "
            f"e.g. at {list(zip(xs_.tolist(), ys_.tolist()))[:4]}")
    areas = np.bincount(prov.ravel(), minlength=N + 1)
    small = [(i, int(areas[i])) for i in range(1, N + 1) if areas[i] < 8]
    if small:
        err(f"provinces under 8 px: {small[:10]}")
    objs = ndi.find_objects(prov)
    for i, sl in enumerate(objs, start=1):
        if sl is None:
            continue
        if (sl[1].stop - sl[1].start) > W / 8 or (sl[0].stop - sl[0].start) > H / 8:
            err(f"province {i} bounding box {(sl[1].stop - sl[1].start, sl[0].stop - sl[0].start)} exceeds 1/8 of the map (TOO LARGE BOX)")
    # X crossings, including across the horizontal wrap
    pw = np.concatenate([prov, prov[:, :1]], axis=1)
    a, b, c, d = pw[:-1, :-1], pw[:-1, 1:], pw[1:, :-1], pw[1:, 1:]
    x = (a != b) & (a != c) & (a != d) & (b != c) & (b != d) & (c != d)
    if x.any():
        ys, xs = np.where(x)
        err(f"{len(ys)} X-crossings, e.g. at {list(zip(xs[:5].tolist(), ys[:5].tolist()))}")
    # connectivity
    multi = 0
    S4 = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
    for i, sl in enumerate(objs, start=1):
        _, n = ndi.label(prov[sl] == i, structure=S4)
        if n > 1:
            multi += 1
            if defs[i]["type"] != "land":
                warn(f"{defs[i]['type']} province {i} is split into {n} parts")
    notes.append(f"{N} provinces ({sum(1 for v in defs.values() if v['type'] == 'land')} land, {sum(1 for v in defs.values() if v['type'] == 'sea')} sea, "
                 f"{sum(1 for v in defs.values() if v['type'] == 'lake')} lake); {multi} land provinces include a detached islet")
    # adjacency
    adj = collections.defaultdict(set)
    for dy, dx in ((0, 1), (1, 0)):
        p1 = prov[: H - dy, : W - dx]
        p2 = prov[dy:, dx:]
        ok = p1 != p2
        for u, v in np.unique(np.stack([p1[ok], p2[ok]], 1), axis=0):
            adj[int(u)].add(int(v))
            adj[int(v)].add(int(u))
    # the game wraps the map east-west: what touches across the wrap must be impassable (checked once the states are read)
    wrap_provs = sorted(set(int(v) for v in np.unique(np.concatenate([prov[:, -1], prov[:, 0]]))))
    # no lake may touch the sea. Ships sail from the sea into a lake, and a task force in a lake has no sea zone: the AI
    # formed a fleet of task forces lying in the old wall lakes at the map's east edge, and 1.20.1 and 1.20.2 crashed
    # setting its home base (December 2026). The base game has two lake-sea contacts on its whole map.
    lake_sea = sorted((pid, j) for pid, dd in defs.items() if dd["type"] == "lake" for j in adj[pid] if defs[j]["type"] == "sea")
    if lake_sea:
        err(f"{len(lake_sea)} lake-sea contacts (ships can sail into those lakes), e.g. {lake_sea[:5]}")
    for pid, dd in defs.items():
        is_coast = dd["type"] == "land" and any(defs[j]["type"] == "sea" for j in adj[pid])
        if dd["type"] == "land" and is_coast != dd["coastal"]:
            warn(f"province {pid}: coastal flag is {dd['coastal']} but geometry says {is_coast}")

    # ---------------- other bitmaps -------------------------------------------------------------------
    hmap, _, hi = read_bmp(os.path.join(M, "heightmap.bmp"))
    terr, tpal, ti = read_bmp(os.path.join(M, "terrain.bmp"))
    rivers, rpal, ri = read_bmp(os.path.join(M, "rivers.bmp"))
    trees, _, tri = read_bmp(os.path.join(M, "trees.bmp"))
    cities, _, ci = read_bmp(os.path.join(M, "cities.bmp"))
    nrm, _, ni = read_bmp(os.path.join(M, "world_normal.bmp"))
    for nm, inf, bpp in (("heightmap", hi, 8), ("terrain", ti, 8), ("rivers", ri, 8), ("trees", tri, 8), ("cities", ci, 8), ("world_normal", ni, 24)):
        if inf["bpp"] != bpp:
            err(f"{nm}.bmp must be {bpp}-bit")
    for nm, arr in (("heightmap", hmap), ("terrain", terr), ("rivers", rivers), ("cities", cities)):
        if arr.shape != (H, W):
            err(f"{nm}.bmp is {arr.shape[::-1]}, expected {(W, H)}")
    tp = np.array([{"land": 1, "sea": 2, "lake": 3}[defs[i]["type"]] for i in range(1, N + 1)])
    typ = np.concatenate([[0], tp])[prov]
    # the edge walls (impassable land at the wrap, checked below) keep the look of what lies under them, sea included
    wallpx = np.isin(prov, [p for p in wrap_provs if defs[p]["type"] == "land"])
    land = (typ == 1) & ~wallpx
    sea = typ == 2
    bad = int((land & (hmap <= 95)).sum())
    if bad:
        warn(f"{bad} land pixels are at or below sea level in heightmap.bmp")
    bad = int((sea & (hmap >= 95)).sum())
    if bad:
        err(f"{bad} sea pixels are not below sea level in heightmap.bmp")
    used_t = set(np.unique(terr).tolist())
    known_t = set(range(0, 23)) | {27, 31}
    if used_t - known_t:
        err(f"terrain.bmp uses undefined palette indices {sorted(used_t - known_t)}")
    if int((sea & (terr != 15)).sum()):
        err("terrain.bmp: sea pixels must use the ocean index 15")
    if int((land & (terr == 15)).sum()):
        warn(f"terrain.bmp: {int((land & (terr == 15)).sum())} land pixels use the ocean index")
    exp_pal = [(86, 124, 27), (0, 86, 6), (112, 74, 31), (206, 169, 99), (6, 200, 11), (255, 0, 24), (134, 84, 30), (252, 255, 0), (73, 59, 15), (75, 147, 174),
               (174, 0, 255), (92, 83, 76), (255, 0, 240), (240, 255, 0), (55, 90, 220), (8, 31, 130), (255, 255, 255), (132, 255, 0), (255, 126, 0), (114, 137, 105),
               (58, 131, 82), (255, 0, 127), (0, 82, 82)]
    if [tuple(int(v) for v in t) for t in tpal[:23]] != exp_pal:
        err("terrain.bmp palette differs from the game's")
    exp_r = [(0, 255, 0), (255, 0, 0), (255, 252, 0), (0, 225, 255), (0, 200, 255), (0, 150, 255), (0, 100, 255), (0, 0, 255), (0, 0, 225), (0, 0, 200), (0, 0, 150), (0, 0, 100)]
    if [tuple(int(v) for v in t) for t in rpal[:12]] != exp_r:
        err("rivers.bmp palette differs from the game's")
    rm = rivers < 12
    if int((rm & ~land).sum()):
        err(f"{int((rm & ~land).sum())} river pixels are not on land")
    nb = ndi.convolve(rm.astype(np.uint8), np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]]), mode="constant")
    if (nb[rivers == 0] != 1).any():
        err("a river source pixel does not have exactly one river neighbour")
    if (nb[(rivers == 1) | (rivers == 2)] != 2).any():
        err("a flow-in/flow-out pixel does not have exactly two river neighbours")
    sq = rm[:-1, :-1] & rm[:-1, 1:] & rm[1:, :-1] & rm[1:, 1:]
    if sq.any():
        err(f"{int(sq.sum())} 2x2 river blocks (rivers must be one pixel wide)")
    lab, n = ndi.label(rm, structure=S4)
    src = ndi.sum(rivers == 0, lab, index=np.arange(1, n + 1))
    if (src != 1).any():
        err(f"{int((src != 1).sum())} river systems do not have exactly one source")
    sizes = ndi.sum(rm, lab, index=np.arange(1, n + 1))
    notes.append(f"{n} river systems, longest {int(sizes.max())} px, {int((rivers == 1).sum())} confluences")
    ew, eh = int(round(W * 75 / 256)), int(round(H * 75 / 256))
    if trees.shape != (eh, ew):
        warn(f"trees.bmp is {trees.shape[::-1]}, expected about {(ew, eh)}")
    for nm in ("colormap_rgb_cityemissivemask_a.dds", "colormap_water_0.dds", "colormap_water_1.dds", "colormap_water_2.dds"):
        b = open(os.path.join(M, "terrain", nm), "rb").read(32)
        if b[:4] != b"DDS ":
            err(f"{nm}: not a DDS file")
        h_, w_ = struct.unpack("<II", b[12:20])
        notes.append(f"{nm}: {w_}x{h_}")

    # ---------------- bookmarks (dates first: everything below is checked per start date) -------------------
    bm_items = []
    for fn in glob.glob(os.path.join(MOD, "common", "bookmarks", "*.txt")):
        for _, _, bms in [it for it in parse(open(fn, encoding="utf-8").read()) if it[0] == "bookmarks"]:
            bm_items += [v for k, _, v in bms if k == "bookmark"]
    DATES = sorted(dkey(one(b, "date")) for b in bm_items)
    if not DATES:
        err("no bookmarks found")
    notes.append("bookmarks: " + ", ".join(".".join(str(x) for x in d) for d in DATES))

    # ---------------- states ----------------------------------------------------------------------------
    states = {}
    used_tags = set()
    prov_state = {}
    cats = {"wasteland", "enclave", "tiny_island", "small_island", "pastoral", "rural", "town", "large_town", "city", "large_city", "metropolis", "megalopolis"}
    # building slots of the base game's categories (cfg.py, checked against the game by s13), then the mod's own
    cat_slots = dict(cfg.CATEGORY_SLOTS)
    BUILDING_CAP = dict(cfg.BUILDING_CAP)
    for fn in glob.glob(os.path.join(MOD, "common", "state_category", "*.txt")):
        for _, _, body in [it for it in parse(open(fn, encoding="utf-8").read()) if it[0] == "state_categories"]:
            cats |= {k for k, _, v in body if k}
            for k, _, v in body:
                if k and isinstance(v, list) and one(v, "local_building_slots") is not None:
                    cat_slots[k] = int(one(v, "local_building_slots"))
    for fn in glob.glob(os.path.join(MOD, "history", "states", "*.txt")):
        top = parse(open(fn, encoding="utf-8").read())
        st = one(top, "state")
        sid = int(one(st, "id"))
        provs = [int(v) for _, _, v in one(st, "provinces", [])]
        cat = one(st, "state_category")
        impass = one(st, "impassable") == "yes"
        hist = one(st, "history", [])
        if cat not in cats:
            err(f"state {sid}: unknown category {cat}")
        if sid in states:
            err(f"duplicate state id {sid}")
        owners = {d: one(upto(hist, d), "owner") for d in DATES}
        for d, o in owners.items():
            if o is None and not impass:
                err(f"state {sid} has no owner on {d} and is not impassable")
        base = [it for it in hist if not (it[0] and DATE_RE.match(it[0]))]
        vps = [(int(v[0][2]), float(v[1][2])) for v in vals(base, "victory_points")]
        # buildings in force on each start date: the base block, then every dated block up to it (absolute levels)
        build = {}
        for d in DATES:
            sb, pb = {}, {}
            for b in vals(upto(hist, d), "buildings"):
                for k, _, v in b:
                    if k and k.isdigit() and isinstance(v, list):
                        for k2, _, v2 in v:
                            pb.setdefault(int(k), {})[k2] = int(v2)
                    elif k:
                        sb[k] = int(v)
            build[d] = (sb, pb)
        for d0, d1 in zip(DATES[:-1], DATES[1:]):
            fell = [f"{k} {v}->{build[d1][0].get(k, 0)}" for k, v in build[d0][0].items() if build[d1][0].get(k, 0) < v]
            fell += [f"{p} {k} {v}->{build[d1][1].get(p, {}).get(k, 0)}" for p, bb in build[d0][1].items() for k, v in bb.items()
                     if build[d1][1].get(p, {}).get(k, 0) < v]
            if fell:
                warn(f"state {sid}: buildings fall between {'.'.join(map(str, d0))} and {'.'.join(map(str, d1))}: {fell}")
        # the game's limits (1.20.1): at most 15 levels of any building (NBuildings.MAX_BUILDING_LEVELS; a higher level is
        # a "malformed token"), the caps of 00_buildings.txt, and at most as many factories, military factories and
        # dockyards as the category has slots, never more than 25 (NBuildings.MAX_SHARED_SLOTS). More crashed the game.
        for d in DATES:
            sb, pb = build[d]
            for k, v in list(sb.items()) + [(k2, v2) for bb in pb.values() for k2, v2 in bb.items()]:
                cap = min(BUILDING_CAP.get(k, cfg.MAX_BUILDING_LEVELS), cfg.MAX_BUILDING_LEVELS)
                if v > cap:
                    err(f"state {sid} on {'.'.join(map(str, d))}: {k} {v} is above the game's cap of {cap}")
            shared = sum(sb.get(k, 0) for k in ("industrial_complex", "arms_factory", "dockyard"))
            slots = min(cfg.MAX_SHARED_SLOTS, cat_slots.get(cat, cfg.MAX_SHARED_SLOTS))
            if shared > slots:
                err(f"state {sid} on {'.'.join(map(str, d))}: {shared} factories and dockyards for {slots} slots ({cat})")
        navals = sorted({p for d in DATES for p, bb in build[d][1].items() if bb.get("naval_base", 0) > 0})
        manpower = int(one(st, "manpower", 0))
        states[sid] = dict(provs=provs, owners=owners, vps=vps, navals=navals, impassable=impass, file=os.path.basename(fn),
                           build=build, manpower=manpower)
        for d in DATES:
            its = upto(hist, d)
            used_tags.update(t for t in vals(its, "owner") + vals(its, "add_core_of") + vals(its, "add_claim_by"))
        for p in provs:
            if p not in defs:
                err(f"state {sid}: province {p} does not exist")
                continue
            if defs[p]["type"] != "land":
                err(f"state {sid}: province {p} is {defs[p]['type']}, not land")
            if p in prov_state:
                err(f"province {p} is in states {prov_state[p]} and {sid}")
            prov_state[p] = sid
        for p, v in vps:
            if p not in provs:
                err(f"state {sid}: victory point province {p} is not in the state")
        for p in navals:
            if p not in provs:
                err(f"state {sid}: naval base province {p} is not in the state")
            elif not any(defs[j]["type"] == "sea" for j in adj[p]):
                err(f"state {sid}: naval base province {p} is not coastal")
        if impass and any(owners.values()):
            warn(f"state {sid} is impassable but owned")
    if sorted(states) != list(range(1, len(states) + 1)):
        err("state ids are not sequential from 1")
    stateless = [p for p, dd in defs.items() if dd["type"] == "land" and p not in prov_state]
    if stateless:
        err(f"{len(stateless)} land provinces are not in any state, e.g. {stateless[:5]}")
    # the edge walls against the wrap: impassable land (or a lake that touches no sea)
    open_wrap = [p for p in wrap_provs if not (defs[p]["type"] == "lake" or
                                               (defs[p]["type"] == "land" and p in prov_state and states[prov_state[p]]["impassable"]))]
    if open_wrap:
        err(f"provinces at the east/west wrap that are not impassable: {open_wrap[:10]}")
    notes.append(f"{len(states)} states ({sum(1 for s in states.values() if s['impassable'])} impassable)")
    # supply areas: unused by the supply system, but the base game still ships one and the engine expects at least one;
    # a mod that replaces the folder must bring its own (an empty folder was a suspect for the 1.20.1 crash at game start)
    if 'replace_path="map/supplyareas"' in open(os.path.join(MOD, "descriptor.mod"), encoding="utf-8").read():
        sa_files = glob.glob(os.path.join(MOD, "map", "supplyareas", "*.txt"))
        if not sa_files:
            err("descriptor.mod replaces map/supplyareas but the mod has no supply area: the game needs at least one")
        for fn in sa_files:
            for sa in vals(parse(open(fn, encoding="utf-8").read()), "supply_area"):
                bad = [v for _, _, v in one(sa, "states", []) if int(v) not in states]
                if bad:
                    err(f"{os.path.basename(fn)}: supply area names states that do not exist: {bad}")
    # the tutorial: the game reads tutorial/tutorial.txt by name at every start and looks up its places; the base game's
    # (Eritrea, state 550) crashed 1.20.1 at the start of both launches of 9 December 2026. The mod ships its own.
    tut = os.path.join(MOD, "tutorial", "tutorial.txt")
    if not os.path.isfile(tut):
        err("tutorial/tutorial.txt missing: the game would read the base game's, whose places are not on this map")
    else:
        import tutorial as TUT
        tst, tpv, ttg = TUT.places(open(tut, encoding="utf-8").read())
        mod_tags = set()
        for fn in glob.glob(os.path.join(MOD, "common", "country_tags", "*.txt")):
            mod_tags |= set(re.findall(r"^\s*([A-Z][A-Z0-9]{2})\s*=", open(fn, encoding="utf-8-sig").read(), re.M))
        if tst - set(states) or tpv - set(defs) or ttg - mod_tags:
            err(f"tutorial/tutorial.txt names places not on this map: states {sorted(tst - set(states))}, "
                f"provinces {sorted(tpv - set(defs))}, countries {sorted(ttg - mod_tags)}")
        notes.append(f"tutorial: states {sorted(tst)}, provinces {sorted(tpv)}, countries {sorted(ttg)}")
    # the credits: the base game's credits screen reads its first 35 entries whether the file has them or not (a
    # 17-line file once crashed the main menu, 9 December 2026)
    cred = os.path.join(MOD, "interface", "credits.txt")
    if os.path.isfile(cred):
        raw = open(cred, "rb").read()
        n_cred = sum(1 for x in raw.decode("utf-8-sig").splitlines() if x.strip())
        if n_cred < 35:
            err(f"interface/credits.txt has {n_cred} entries; the game's credits screen reads 35")
        if not raw.startswith(b"\xef\xbb\xbf"):
            err("interface/credits.txt must be UTF-8 with a BOM (the game says so in its log)")

    # ---------------- strategic regions -------------------------------------------------------------------
    prov_reg = {}
    regs = {}
    for fn in glob.glob(os.path.join(M, "strategicregions", "*.txt")):
        t = strip_comments(open(fn, encoding="utf-8").read())
        rid = int(re.search(r"\bid\s*=\s*(\d+)", t).group(1))
        provs = [int(v) for v in next(blocks(t, "provinces")).split()]
        regs[rid] = provs
        n_per = len(list(blocks(t, "period")))
        if n_per != 12:
            warn(f"strategic region {rid} has {n_per} weather periods")
        for p in provs:
            if p not in defs:
                err(f"strategic region {rid}: province {p} does not exist")
            if p in prov_reg:
                err(f"province {p} is in strategic regions {prov_reg[p]} and {rid}")
            prov_reg[p] = rid
    if sorted(regs) != list(range(1, len(regs) + 1)):
        err("strategic region ids are not sequential from 1")
    noreg = [p for p in defs if p not in prov_reg]
    if noreg:
        err(f"{len(noreg)} provinces are not in any strategic region, e.g. {noreg[:5]}")
    for sid, s in states.items():
        rs = set(prov_reg.get(p) for p in s["provs"])
        if len(rs) != 1:
            err(f"state {sid} spans strategic regions {rs}")
    notes.append(f"{len(regs)} strategic regions")
    # no lake in a sea region: the base game has none, and its naval AI takes any province of a sea region as a place for
    # a fleet; a task force in a lake has no sea zone (1.20.1 crashed setting a new fleet's home base, December 2026).
    # Sea regions have a naval terrain, the others none (the base game's lake-only Caspian region has none).
    for fn in glob.glob(os.path.join(M, "strategicregions", "*.txt")):
        t = strip_comments(open(fn, encoding="utf-8").read())
        rid = int(re.search(r"\bid\s*=\s*(\d+)", t).group(1))
        kinds = collections.Counter(defs[p]["type"] for p in regs.get(rid, []) if p in defs)
        naval = re.search(r"\bnaval_terrain\s*=", t) is not None
        if kinds["lake"] and (naval or kinds["sea"]):
            err(f"strategic region {rid} puts lakes in with the sea: {dict(kinds)}")
        if naval != bool(kinds["sea"]):
            err(f"strategic region {rid}: naval_terrain {'set' if naval else 'missing'} with {dict(kinds)}")
    wp = collections.Counter()
    for ln in open(os.path.join(M, "weatherpositions.txt")).read().split():
        f = ln.split(";")
        if int(f[0]) not in regs:
            err(f"weatherpositions: unknown region {f[0]}")
        wp[(int(f[0]), f[4])] += 1
    for rid in regs:
        if not wp[(rid, "small")] or not wp[(rid, "large")]:
            warn(f"strategic region {rid} lacks a small or large weather position")

    # ---------------- buildings.txt -------------------------------------------------------------------------
    def px(X, Z):
        return int(np.floor(X)), int(np.floor(H - Z))
    per_state = collections.defaultdict(collections.Counter)
    per_prov = collections.defaultdict(collections.Counter)
    nb_lines = 0
    for ln in open(os.path.join(M, "buildings.txt")).read().split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        nb_lines += 1
        f = ln.split(";")
        if len(f) != 7:
            err(f"buildings.txt: bad line {ln!r}")
            continue
        sid, kind, X, Y, Z, rot, sp = int(f[0]), f[1], float(f[2]), float(f[3]), float(f[4]), float(f[5]), int(f[6])
        if sid not in states:
            err(f"buildings.txt: unknown state {sid}")
            continue
        x_, y_ = px(X, Z)
        if not (0 <= x_ < W and 0 <= y_ < H):
            err(f"buildings.txt: position outside the map: {ln}")
            continue
        p = int(prov[y_, x_])
        if kind == "floating_harbor":
            # as in the base game (all 2334 rows of 1.20.1): the position lies in the sea, and the last field is the land
            # province served
            if defs.get(p, {}).get("type") != "sea":
                err(f"buildings.txt: floating harbour of state {sid} is not in the sea (province {p})")
            elif prov_state.get(sp) != sid:
                err(f"buildings.txt: floating harbour of state {sid} serves province {sp}, which is not in that state")
            elif p not in adj[sp]:
                err(f"buildings.txt: floating harbour of province {sp} lies in sea province {p}, which does not touch it")
            else:
                per_prov[sp][kind] += 1
            continue
        if prov_state.get(p) != sid:
            err(f"buildings.txt: {kind} of state {sid} sits in province {p} (state {prov_state.get(p)})")
            continue
        per_state[sid][kind] += 1
        per_prov[p][kind] += 1
        if kind in ("naval_base", "naval_base_spawn"):
            if sp not in defs or defs[sp]["type"] != "sea":
                err(f"buildings.txt: {kind} in province {p} points at {sp}, which is not a sea province")
            elif sp not in adj[p]:
                err(f"buildings.txt: {kind} in province {p}: sea province {sp} is not adjacent")
        if Y < 9.4 or Y > 25.6:
            err(f"buildings.txt: odd height {Y} in {ln}")
    need_state = {"arms_factory": 6, "industrial_complex": 6, "air_base": 1, "anti_air_building": 3, "synthetic_refinery": 1, "fuel_silo": 1, "radar_station": 1,
                  "stronghold_network": 1, "nuclear_reactor_spawn": 1, "rocket_site_spawn": 1}
    need_prov = ["supply_node", "bunker", "special_project_facility_spawn", "dam_spawn", "landmark_spawn", "locks_spawn"]
    need_coast = ["naval_base_spawn", "naval_headquarters", "coastal_bunker", "naval_supply_hub", "floating_harbor"]
    # the base game (1.20.1) gives the buildings with a spawn point no positions of their own
    for k_ in ("naval_base", "nuclear_reactor", "rocket_site", "naval_facility"):
        if any(per_state[sid][k_] for sid in states):
            err(f"buildings.txt: {k_} has positions of its own; it takes its spawn point's")
    for sid, s in states.items():
        for k_, n_ in need_state.items():
            if per_state[sid][k_] < n_:
                err(f"buildings.txt: state {sid} has {per_state[sid][k_]} {k_} positions, needs {n_}")
        if any(defs[p]["coastal"] for p in s["provs"]) and per_state[sid]["dockyard"] < 1:
            err(f"buildings.txt: coastal state {sid} has no dockyard position")
        for p in s["provs"]:
            for k_ in need_prov:
                if per_prov[p][k_] < 1:
                    err(f"buildings.txt: province {p} has no {k_} position")
            if any(defs[j]["type"] == "sea" for j in adj[p]):
                for k_ in need_coast:
                    if per_prov[p][k_] < 1:
                        err(f"buildings.txt: coastal province {p} has no {k_} position")
    notes.append(f"buildings.txt: {nb_lines} positions")

    # ---------------- unitstacks ------------------------------------------------------------------------------
    us = collections.defaultdict(set)
    bad_us = 0
    for ln in open(os.path.join(M, "unitstacks.txt")).read().split("\n"):
        if not ln.strip():
            continue
        f = ln.split(";")
        pid, typ_ = int(f[0]), int(f[1])
        x_, y_ = px(float(f[2]), float(f[4]))
        if not (0 <= x_ < W and 0 <= y_ < H) or prov[y_, x_] != pid:
            bad_us += 1
        us[pid].add(typ_)
    if bad_us:
        err(f"unitstacks.txt: {bad_us} positions are outside their province")
    miss = [p for p in defs if len(us[p]) < 39]
    if miss:
        warn(f"unitstacks.txt: {len(miss)} provinces lack some of the 39 stack types")

    # ---------------- supply / railways / adjacencies ---------------------------------------------------------------
    nodes = []
    for ln in open(os.path.join(M, "supply_nodes.txt")).read().split("\n"):
        if ln.strip():
            lvl, p = ln.split()[:2]
            p = int(p)
            nodes.append(p)
            if p not in prov_state:
                err(f"supply node on province {p}, which is not a land province in a state")
            if int(lvl) != 1:
                err("supply node level must be 1")
    if len(set(nodes)) != len(nodes):
        err("duplicate supply nodes")
    nl = 0
    for ln in open(os.path.join(M, "railways.txt")).read().split("\n"):
        if not ln.strip():
            continue
        f = [int(v) for v in ln.split()]
        lvl, cnt, ps = f[0], f[1], f[2:]
        nl += 1
        if cnt != len(ps):
            err(f"railways.txt: count mismatch in {ln!r}")
        if not 1 <= lvl <= 5:
            err(f"railways.txt: bad level in {ln!r}")
        for p in ps:
            if p not in prov_state:
                err(f"railways.txt: province {p} is not a land province in a state")
        for a_, b_ in zip(ps[:-1], ps[1:]):
            if b_ not in adj[a_]:
                err(f"railways.txt: provinces {a_} and {b_} are not adjacent")
    notes.append(f"{len(nodes)} supply nodes, {nl} railway links")
    al = open(os.path.join(M, "adjacencies.csv")).read().replace("\r", "").strip().split("\n")
    if al[-1] != "-1;-1;-1;-1;-1;-1;-1;-1;-1":
        err("adjacencies.csv must end with the -1 terminator line")
    for ln in al[1:-1]:
        f = ln.split(";")
        a_, b_, kind, th = int(f[0]), int(f[1]), f[2], int(f[3])
        if kind == "sea":
            if defs[a_]["type"] != defs[b_]["type"]:
                err(f"adjacencies.csv: {a_} and {b_} are different province types")
            if b_ in adj[a_]:
                err(f"adjacencies.csv: {a_} and {b_} already border each other")
            if defs[th]["type"] != "sea" or th not in adj[a_] or th not in adj[b_]:
                warn(f"adjacencies.csv: through province {th} does not touch both {a_} and {b_}")
    notes.append(f"{len(al) - 2} straits")

    # ---------------- countries, characters, armies, start-up script --------------------------------------------------
    tags = {}
    for fn in glob.glob(os.path.join(MOD, "common", "country_tags", "*.txt")):
        for tag, path in re.findall(r'^(\w{3})\s*=\s*"([^"]+)"', strip_comments(open(fn).read()), flags=re.M):
            tags[tag] = path
            if not os.path.exists(os.path.join(MOD, "common", path)):
                err(f"country tag {tag}: missing common/{path}")
    for tag in used_tags:
        if tag not in tags:
            err(f"tag {tag} is used in state history but not defined in common/country_tags")
    cosmetic = [k for k, _, v in parse(open(os.path.join(MOD, "common", "countries", "cosmetic.txt")).read()) if k]
    real = [t for t in tags if not re.match(r"D\d\d", t)]

    def exists(tag, d):
        return any(s["owners"][d] == tag for s in states.values())
    # characters
    chars = {}
    for fn in glob.glob(os.path.join(MOD, "common", "characters", "*.txt")):
        for _, _, body in [it for it in parse(open(fn, encoding="utf-8").read()) if it[0] == "characters"]:
            for tok, _, c in body:
                if tok in chars:
                    err(f"character {tok} defined twice")
                chars[tok] = c
    GROUP = dict(ideology.GROUP_OF)   # sub-ideology -> group, as the mod's ideologies file defines them
    ideo_txt = open(os.path.join(MOD, "common", "ideologies", "00_ideologies.txt"), encoding="utf-8").read()
    for g in ideology.ORDER:
        if not re.search(r"^\t" + g + r" = \{", ideo_txt, flags=re.M):
            err(f"common/ideologies/00_ideologies.txt does not define {g}")
    for t, g in GROUP.items():
        if not re.search(r"^\t\t\t" + t + r" = \{", ideo_txt, flags=re.M):
            err(f"common/ideologies/00_ideologies.txt does not define the sub-ideology {t}")
    for tok, c in chars.items():
        for cl in vals(c, "country_leader"):
            if one(cl, "ideology") not in GROUP:
                err(f"character {tok}: unknown ideology {one(cl, 'ideology')}")
    # regime changes (coups, the Republic): a leader put in charge must head the party the same effect makes the ruling
    # one, or the country is left with a made-up leader (the Saigon junta is military rule, Lon Nol's republic an
    # authoritarian democracy)
    def regime_parts(items, roles, parties):
        for k, _, v in items:
            if not isinstance(v, list):
                continue
            if k == "add_country_leader_role" and one(v, "promote_leader") == "yes":
                roles.append((one(v, "character"), one(one(v, "country_leader", []), "ideology")))
            elif k == "promote_character" and one(v, "ideology"):
                roles.append((one(v, "character"), one(v, "ideology")))
            elif k == "set_politics":
                parties.append(one(v, "ruling_party"))
            regime_parts(v, roles, parties)
    n_regime = 0
    for fn in glob.glob(os.path.join(MOD, "common", "scripted_effects", "*.txt")) + glob.glob(os.path.join(MOD, "common", "decisions", "*.txt")):
        for name, _, body in parse(open(fn, encoding="utf-8").read()):
            if not isinstance(body, list):
                continue
            for sub_name, _, sub in ([(name, None, body)] if "scripted_effects" in fn else [(k, None, v) for k, _, v in body if isinstance(v, list)]):
                roles, parties = [], []
                regime_parts(sub, roles, parties)
                for who, sub_ideo in roles:
                    n_regime += 1
                    if GROUP.get(sub_ideo) not in parties:
                        err(f"{sub_name}: puts {who} in charge with the leader role {sub_ideo} ({GROUP.get(sub_ideo)}) without "
                            f"making {GROUP.get(sub_ideo)} the ruling party")
    notes.append(f"regime changes checked: {n_regime} leaders put in charge by scripted effects and decisions")
    # portraits: civilian for leaders, army for generals; every file named must exist at the game's size
    from PIL import Image as PILImage
    PSIZE = {"large": (156, 210), "small": (65, 67)}
    psize, n_pic, n_sil = {}, 0, 0
    for tok, c in chars.items():
        pb = one(c, "portraits")
        if not isinstance(pb, list):
            warn(f"character {tok} has no portraits: the game gives it random generic ones")
            continue
        need = (["civilian"] if vals(c, "country_leader") else []) + (["army"] if vals(c, "field_marshal") or vals(c, "corps_commander") else [])
        for role in need:
            if not isinstance(one(pb, role), list):
                err(f"character {tok}: no {role} portraits")
        for role, _, rb in pb:
            if role not in ("civilian", "army", "navy") or not isinstance(rb, list):
                err(f"character {tok}: unexpected portraits entry {role}")
                continue
            for size in PSIZE:
                if one(rb, size) is None:
                    err(f"character {tok}: no {role} {size} portrait (the game would show a placeholder there)")
            for size, _, path in rb:
                if size not in PSIZE or not isinstance(path, str):
                    err(f"character {tok}: unexpected {role} portrait entry {size}")
                    continue
                full = os.path.join(MOD, *path.split("/"))
                if not os.path.exists(full):
                    err(f"character {tok}: {role} {size} portrait {path} does not exist")
                    continue
                if full not in psize:
                    psize[full] = PILImage.open(full).size
                if psize[full] != PSIZE[size]:
                    err(f"{path} is {psize[full][0]}x{psize[full][1]}, the game's {size} portrait is {PSIZE[size][0]}x{PSIZE[size][1]}")
        large = one(one(pb, "civilian") or one(pb, "army") or [], "large") or ""
        if "unknown_" in large:
            n_sil += 1
        else:
            n_pic += 1
    notes.append(f"portraits: {n_pic} pictures, {n_sil} silhouettes")
    UNIT_TYPES = {"infantry", "artillery_brigade", "cavalry", "motorized", "engineer", "recon", "artillery", "anti_air", "anti_tank",
                  "field_hospital", "logistics_company", "marine", "paratrooper"}
    MOD_UNITS = set()
    for fn in glob.glob(os.path.join(MOD, "common", "units", "*.txt")):
        for _, _, body in [it for it in parse(open(fn, encoding="utf-8").read()) if it[0] == "sub_units"]:
            for k, _, v in body:
                MOD_UNITS.add(k)
                for need_key in ("type", "group", "combat_width", "need", "max_strength", "max_organisation", "manpower", "supply_consumption"):
                    if one(v, need_key) is None:
                        err(f"unit {k} has no {need_key}")
    UNIT_TYPES |= MOD_UNITS
    # national spirits defined by the mod
    IDEAS = set()
    for fn in glob.glob(os.path.join(MOD, "common", "ideas", "*.txt")):
        for _, _, body in [it for it in parse(open(fn, encoding="utf-8").read()) if it[0] == "ideas"]:
            for _, _, grp in body:
                IDEAS |= {k for k, _, v in grp if k}

    def read_oob(name):
        path = os.path.join(MOD, "history", "units", name + ".txt")
        if not os.path.exists(path):
            return None
        top = parse(open(path, encoding="utf-8").read())
        tmpl = {}
        for t in vals(top, "division_template"):
            nm = one(t, "name")
            types_ = [k for k, _, v in one(t, "regiments", [])] + [k for k, _, v in one(t, "support", [])]
            bad = [x for x in types_ if x not in UNIT_TYPES]
            if bad:
                err(f"{name}: template {nm} uses unknown unit types {bad}")
            tmpl[nm] = types_
        divs = [(one(dv, "name"), int(one(dv, "location")), one(dv, "division_template")) for un in vals(top, "units") for dv in vals(un, "division")]
        return dict(templates=tmpl, divisions=divs)
    # the units are brigades and regiments since December 2026 (scen_data.SPLIT): no template of more than six line battalions
    n_units = 0
    for fn in sorted(glob.glob(os.path.join(MOD, "history", "units", "*.txt"))):
        top = parse(open(fn, encoding="utf-8").read())
        big = {one(t, "name"): len(one(t, "regiments", [])) for t in vals(top, "division_template") if len(one(t, "regiments", [])) > 6}
        used_big = [dv for un in vals(top, "units") for dv in vals(un, "division") if one(dv, "division_template") in big]
        n_units += sum(1 for un in vals(top, "units") for dv in vals(un, "division"))
        if used_big:
            err(f"history/units/{os.path.basename(fn)}: {len(used_big)} units are division-sized ({big}); the mod's units are brigades and regiments")
    notes.append(f"history/units: {n_units} units in all files (start-up and decisions)")
    hist = {}

    def else_outside_if(items, parent, where):
        """History files take else and else_if inside the if block, as the base game writes them; a sibling else after
        the if is an error there ("Else/else if not following an if") and its contents are not run."""
        for k, _, v in items:
            if k in ("else", "else_if") and parent != "if":
                err(f"{where}: {k} outside an if block (history files need it inside the if)")
            if isinstance(v, list):
                else_outside_if(v, k, where)
    for fn in glob.glob(os.path.join(MOD, "history", "countries", "*.txt")):
        hist[os.path.basename(fn)[:3]] = parse(open(fn, encoding="utf-8").read())
        else_outside_if(hist[os.path.basename(fn)[:3]], None, "history/countries/" + os.path.basename(fn))
    for tag in real:
        if tag not in hist:
            err(f"no history/countries file for {tag}")
    # start-up script: per date, the effects of the branches whose date limits hold
    oa = parse(open(os.path.join(MOD, "common", "on_actions", "00_on_actions.txt"), encoding="utf-8").read())
    startup = [e for blk in vals(one(oa, "on_actions", []), "on_startup") for e in vals(blk, "effect")]
    # on_startup runs without a scope: a scripted effect called there outside a country or state scope is refused
    # ("IC_war_setup_1954: Invalid Scope", 1.20.1) and never runs
    se_names = set()
    for fn in glob.glob(os.path.join(MOD, "common", "scripted_effects", "*.txt")):
        se_names |= set(re.findall(r"^(\w+)\s*=\s*\{", strip_comments(open(fn, encoding="utf-8").read()), flags=re.M))

    def unscoped_calls(items, scoped):
        for k, op, v in items:
            if not isinstance(k, str):
                continue
            if k in se_names and not scoped:
                err(f"on_startup calls the scripted effect {k} without a scope: the game refuses it (Invalid Scope)")
            if isinstance(v, list):
                inner = scoped or k in real or k.isdigit() or k.startswith(("every_", "random_", "any_")) or k in ("ROOT", "FROM", "PREV", "THIS")
                unscoped_calls(v, inner)
    for e in startup:
        unscoped_calls(e, False)

    def branch_items(items, d):
        """Flatten if-blocks whose date limits hold on date d."""
        out = []
        for k, op, v in items:
            if k == "if":
                lim = one(v, "limit", [])
                ok = True
                for k2, op2, v2 in lim:
                    if k2 == "date":
                        if op2 == ">" and not d > dkey(v2):
                            ok = False
                        if op2 == "<" and not d < dkey(v2):
                            ok = False
                    if k2 == "country_exists" and not exists(v2, d):
                        ok = False
                if ok:
                    out += branch_items([it for it in v if it[0] != "limit"], d)
            else:
                out.append((k, op, v))
        return out
    loaded_oobs = set()
    growth = {d: collections.Counter() for d in DATES}
    # railway graph and supply nodes for the connection check
    rail_adj = collections.defaultdict(set)
    for ln in open(os.path.join(M, "railways.txt")).read().split("\n"):
        if ln.strip():
            ps = [int(v) for v in ln.split()][2:]
            for a_, b_ in zip(ps[:-1], ps[1:]):
                rail_adj[a_].add(b_)
                rail_adj[b_].add(a_)
    for d in DATES:
        ds = ".".join(str(x) for x in d)
        eff = [it for e in startup for it in branch_items(e, d)]
        access = collections.defaultdict(set)   # taker -> givers
        wars = []                               # list of [attackers, defenders]
        control = {sid: s["owners"][d] for sid, s in states.items()}
        pcontrol = {}                           # province -> controller where it differs from the state's

        def pc(pid):
            return pcontrol.get(pid, control.get(prov_state.get(pid)))
        loads = []
        for k, _, v in eff:
            if k and k.isdigit() and isinstance(v, list):          # state scope: population growth since 1954
                sid = int(k)
                if sid not in states:
                    err(f"{ds} start-up: state {sid} does not exist")
                    continue
                for k2, _, v2 in v:
                    if k2 == "add_manpower":
                        growth[d][sid] += int(v2)
                    else:
                        warn(f"{ds} start-up: unexpected {k2} in state {sid}")
                continue
            if not (k and re.match(r"^[A-Z]{3}$", k) and isinstance(v, list)):
                continue
            if k not in tags:
                err(f"{ds} start-up: unknown tag {k}")
                continue
            if not exists(k, d):
                err(f"{ds} start-up: {k} does not exist on this date")
            for k2, _, v2 in v:
                if k2 == "give_military_access":
                    access[v2].add(k)
                elif k2 == "declare_war_on":
                    tgt = one(v2, "target")
                    if not exists(tgt, d):
                        err(f"{ds}: {k} declares war on {tgt}, which does not exist")
                    wars.append([{k}, {tgt}])
                elif k2 == "add_to_war":
                    side, enemy = one(v2, "targeted_alliance"), one(v2, "enemy")
                    hit = False
                    for w_ in wars:
                        for a, b in ((0, 1), (1, 0)):
                            if side in w_[a] and enemy in w_[b]:
                                w_[a].add(k)
                                hit = True
                    if not hit:
                        err(f"{ds}: {k} joins a war between {side} and {enemy} that does not exist")
                elif k2 == "set_state_controller":
                    sid = int(v2)
                    own = states[sid]["owners"][d]
                    if not any((k in w_[0] and own in w_[1]) or (k in w_[1] and own in w_[0]) for w_ in wars):
                        err(f"{ds}: {k} takes control of state {sid} but is not at war with its owner {own}")
                    control[sid] = k
                elif k2 == "set_province_controller":
                    pid = int(v2)
                    if pid not in prov_state:
                        err(f"{ds}: {k} takes province {pid}, which is not a land province in a state")
                        continue
                    own = states[prov_state[pid]]["owners"][d]
                    if not any((k in w_[0] and own in w_[1]) or (k in w_[1] and own in w_[0]) for w_ in wars):
                        err(f"{ds}: {k} takes province {pid} but is not at war with its owner {own}")
                    if states[prov_state[pid]]["impassable"]:
                        err(f"{ds}: {k} takes province {pid} in an impassable state")
                    pcontrol[pid] = k
                elif k2 == "load_oob":
                    loads.append((k, v2))
        for tag in real:
            if not exists(tag, d):
                continue
            its = upto(hist.get(tag, []), d)
            cap = one(its, "capital")
            if cap is None or int(cap) not in states or states[int(cap)]["owners"][d] != tag:
                err(f"{ds}: {tag} capital state {cap} is not owned by {tag}")
            # leader of the ruling party
            party = one(one(its, "set_politics", []), "ruling_party")
            pool = []
            for k, _, v in its:
                if k == "recruit_character":
                    if v not in chars:
                        err(f"{ds}: {tag} recruits unknown character {v}")
                    pool.append(v)
                elif k == "retire_character":
                    if v not in pool:
                        err(f"{ds}: {tag} retires {v}, who was never recruited")
                    else:
                        pool.remove(v)
            leaders = [c for c in pool if c in chars and any(GROUP.get(one(cl, "ideology")) == party for cl in vals(chars[c], "country_leader"))]
            if len(leaders) != 1:
                err(f"{ds}: {tag} has {len(leaders)} {party} leaders: {leaders}")
            pops = one(its, "set_popularities", [])
            if pops and sum(float(v) for _, _, v in pops) != 100:
                err(f"{ds}: {tag} popularities do not add up to 100")
            if pops and {k for k, _, _ in pops} - set(ideology.ORDER):
                err(f"{ds}: {tag} popularity for an unknown ideology group: {sorted({k for k, _, _ in pops} - set(ideology.ORDER))}")
            if party not in ideology.ORDER:
                err(f"{ds}: {tag} ruling party {party} is not an ideology group")
            # history order of battle
            oname = one(its, "oob")
            tmpl_here = {}
            if oname:
                o = read_oob(oname)
                if o is None:
                    err(f"{ds}: {tag} order of battle {oname} not found")
                else:
                    loaded_oobs.add(oname)
                    tmpl_here = dict(o["templates"])
                    for nm, loc, tn in o["divisions"]:
                        sid = prov_state.get(loc)
                        if sid is None or states[sid]["owners"][d] != tag or pc(loc) != tag:
                            err(f"{ds}: {tag} division {nm} is in province {loc}, which {tag} does not own and control")
                        if tn not in tmpl_here:
                            err(f"{ds}: {tag} division {nm} uses undefined template {tn}")
            for t_, name in [x for x in loads if x[0] == tag]:
                o = read_oob(name)
                if o is None:
                    err(f"{ds}: start-up loads missing order of battle {name}")
                    continue
                loaded_oobs.add(name)
                tmpl_all = dict(tmpl_here, **o["templates"])
                for nm, loc, tn in o["divisions"]:
                    sid = prov_state.get(loc)
                    ctl = pc(loc)
                    if ctl != tag and ctl not in access[tag]:
                        err(f"{ds}: {tag} division {nm} ({name}) is in province {loc}, controlled by {ctl}, which gives {tag} no access")
                    if tn not in tmpl_all:
                        err(f"{ds}: {tag} division {nm} ({name}) uses undefined template {tn}")
        notes.append(f"{ds}: " + ", ".join(f"{t}" for t in real if exists(t, d)) + f"; {len(wars)} wars, {sum(1 for s in control if control[s] != states[s]['owners'][d])} occupied states, "
                     f"{len(pcontrol)} occupied provinces")
        # population on this date: the state files' July 1954 figure plus the start-up script's growth
        pop = {sid: s["manpower"] + growth[d][sid] for sid, s in states.items()}
        for sid, v in pop.items():
            if not states[sid]["impassable"] and v < 1:
                err(f"{ds}: state {sid} has population {v}")
        by_owner = collections.Counter()
        for sid, v in pop.items():
            if states[sid]["owners"][d]:
                by_owner[states[sid]["owners"][d]] += v
        notes.append(f"{ds} population (millions): " + ", ".join(f"{t} {v / 1e6:.2f}" for t, v in by_owner.most_common()))
        # supply: every hub must reach its controller's capital by railway through provinces that country controls,
        # or by sea through naval bases it controls (one of them railway-linked to the capital)
        capprov = {}
        for tag in real:
            if exists(tag, d):
                cs = one(upto(hist.get(tag, []), d), "capital")
                if cs and int(cs) in states:
                    vp_ = sorted(states[int(cs)]["vps"], key=lambda x: -x[1])
                    capprov[tag] = vp_[0][0] if vp_ else states[int(cs)]["provs"][0]

        def reach(start, tag):
            seen_, stack_ = {start}, [start]
            while stack_:
                a_ = stack_.pop()
                for b_ in rail_adj[a_]:
                    if b_ not in seen_ and pc(b_) == tag:
                        seen_.add(b_)
                        stack_.append(b_)
            return seen_
        # hubs at the capitals of countries that do not exist yet (the Viet Cong before 1963, the Khmer Rouge) are theirs
        future = {}
        for tag in real:
            if not exists(tag, d):
                cs = one(upto(hist.get(tag, []), d), "capital")
                if cs:
                    future[int(cs)] = tag
        cut = collections.defaultdict(list)
        reserved = []
        for h in nodes:
            tag = pc(h)
            if tag is None or tag not in capprov:
                continue
            if prov_state.get(h) in future:
                reserved.append(f"{h} ({future[prov_state[h]]})")
                continue
            cap_ = capprov[tag]
            if h == cap_ or prov_state.get(h) == prov_state.get(cap_):
                continue
            home = reach(cap_, tag)
            if h in home:
                continue
            ports = {p for sid, s in states.items() for p, bb in s["build"][d][1].items() if bb.get("naval_base", 0) > 0 and pc(p) == tag}
            mine = reach(h, tag)
            if ports & home and ports & mine:
                continue
            cut[tag].append(h)
        for tag, hs in sorted(cut.items()):
            names_ = [f"{h} ({states[prov_state[h]]['file'].split('-', 1)[1][:-4]})" for h in hs]
            msg = f"{ds}: {tag} supply hubs not connected to the capital by rail or sea: {', '.join(names_)}"
            (warn if tag in ("NLF", "PTL", "KHR") else err)(msg)
        if reserved:
            notes.append(f"{ds} supply hubs kept for countries that do not exist yet: {', '.join(reserved)}")
        notes.append(f"{ds} supply hubs: " + ", ".join(f"{t} {sum(1 for h in nodes if pc(h) == t) - len(cut.get(t, []))}/{sum(1 for h in nodes if pc(h) == t)}"
                                                   for t in real if any(pc(h) == t for h in nodes)) + " connected")
    # decisions and the scripted effects they call
    dec_text = ""
    for fn in glob.glob(os.path.join(MOD, "common", "decisions", "*.txt")):
        dec_text += strip_comments(open(fn, encoding="utf-8").read()) + "\n"
    eff_text = ""
    for fn in glob.glob(os.path.join(MOD, "common", "scripted_effects", "*.txt")):
        eff_text += strip_comments(open(fn, encoding="utf-8").read()) + "\n"
    script = dec_text + eff_text
    eff_names = set(re.findall(r"^(\w+)\s*=\s*\{", eff_text, flags=re.M))
    trg_names = set()
    for fn in glob.glob(os.path.join(MOD, "common", "scripted_triggers", "*.txt")):
        trg_names |= set(re.findall(r"^(\w+)\s*=\s*\{", strip_comments(open(fn, encoding="utf-8").read()), flags=re.M))
    ev_text_all = "".join(strip_comments(open(f, encoding="utf-8").read()) for f in glob.glob(os.path.join(MOD, "events", "*.txt")))
    oa_all = "".join(strip_comments(open(f, encoding="utf-8").read()) for f in glob.glob(os.path.join(MOD, "common", "on_actions", "*.txt")))
    for call in set(re.findall(r"\b((?:indochina|IC)_\w+)\s*=\s*yes", dec_text + eff_text + ev_text_all + oa_all)):
        if call not in eff_names and call not in trg_names:
            err(f"script calls undefined scripted effect or trigger {call}")
    cores_of = collections.defaultdict(set)
    for fn in glob.glob(os.path.join(MOD, "history", "states", "*.txt")):
        t = strip_comments(open(fn, encoding="utf-8").read())
        sid = int(re.search(r"\bid\s*=\s*(\d+)", t).group(1))
        for tag in re.findall(r"add_core_of\s*=\s*(\w+)", t):
            cores_of[tag].add(sid)
    handed = collections.defaultdict(set)      # provinces the decisions hand to a country
    for tag, body in re.findall(r"\b(\w{3})\s*=\s*\{((?:\s*set_province_controller\s*=\s*\d+)+)\s*\}", script):
        handed[tag] |= {int(x) for x in re.findall(r"\d+", body)}
    for tag, provs in handed.items():
        for pid in provs:
            if pid not in prov_state:
                err(f"a decision hands {tag} province {pid}, which is not a land province in a state")
    tmpl_by_tag = collections.defaultdict(set)
    for fn in glob.glob(os.path.join(MOD, "history", "units", "*.txt")):
        nm_ = os.path.basename(fn)[:-4]
        tmpl_by_tag[nm_[:3]] |= set(read_oob(nm_)["templates"])
    for tag, name in re.findall(r'\b(\w{3})\s*=\s*\{\s*load_oob\s*=\s*"([^"]+)"', script):
        o = read_oob(name)
        loaded_oobs.add(name)
        if o is None:
            err(f"a decision loads missing order of battle {name}")
            continue
        for nm, loc, tn in o["divisions"]:
            host = states.get(prov_state.get(loc), {}).get("owners", {}).get(DATES[0])
            if prov_state.get(loc) not in cores_of[tag] and loc not in handed[tag] and host not in HOSTS.get(tag, ()):
                err(f"{name}: {tag} division {nm} is in province {loc}, outside the states {tag} has cores on or is sent to")
            if tn not in o["templates"] and tn not in tmpl_by_tag[tag]:
                err(f"{name}: division {nm} uses template {tn}, which no {tag} order of battle defines")
    # units created at runtime (create_unit): a template the country has (an order of battle, or a division_template effect
    # in the scripts), an owner that exists, and a state chosen by who holds it then (December 2026: load_oob dropped units
    # placed in enemy territory)
    made_tmpl = set(re.findall(r'division_template\s*=\s*\{\s*name\s*=\s*"([^"]+)"', script + ev_text_all))
    n_cu = 0
    for body in re.findall(r"create_unit\s*=\s*\{(.*?)allow_spawning_on_enemy_provs", script + ev_text_all, flags=re.S):
        n_cu += 1
        tn_ = re.search(r'division_template\s*=\s*\\"([^"\\]+)\\"', body)
        ow_ = re.search(r"\bowner\s*=\s*(\w+)", body)
        if not tn_ or not ow_:
            err(f"create_unit without a template or owner: {body[:120]}")
            continue
        if ow_.group(1) not in tags:
            err(f"create_unit for unknown country {ow_.group(1)}")
        if tn_.group(1) not in made_tmpl and tn_.group(1) not in tmpl_by_tag[ow_.group(1)]:
            err(f"create_unit: template {tn_.group(1)} is neither in a {ow_.group(1)} order of battle nor made by a division_template effect")
    if n_cu:
        notes.append(f"{n_cu} units created at runtime (create_unit)")
    for t_ in re.findall(r"\brelease\s*=\s*(\w+)", script):
        if t_ not in tags:
            err(f"a decision releases unknown tag {t_}")
        elif not cores_of[t_]:
            err(f"a decision releases {t_}, which has no cores to be released on")
    hist_text = "".join(strip_comments(open(f, encoding="utf-8").read()) for f in glob.glob(os.path.join(MOD, "history", "countries", "*.txt")))
    oa_text = strip_comments(open(os.path.join(MOD, "common", "on_actions", "00_on_actions.txt"), encoding="utf-8").read())
    startup_provs = set(int(x) for x in re.findall(r"set_province_controller\s*=\s*(\d+)", oa_text))
    for key, _, blk in one(parse(oa_text), "on_actions", []):
        m_ = re.match(r"on_(?:daily|weekly|monthly)_([A-Z]{3})$", key or "")
        if not m_:
            continue
        tag = m_.group(1)
        flat = re.sub(r"\s+", " ", str(blk))
        for name in re.findall(r"'load_oob', '=', '([^']+)'", flat):
            o = read_oob(name)
            loaded_oobs.add(name)
            if o is None:
                err(f"{key} loads missing order of battle {name}")
                continue
            for nm, loc, tn in o["divisions"]:
                if loc not in startup_provs and loc not in handed[tag] and prov_state.get(loc) not in cores_of[tag]:
                    err(f"{name}: {tag} division {nm} is in province {loc}, which {tag} never holds")
                if tn not in o["templates"] and tn not in tmpl_by_tag[tag]:
                    err(f"{name}: division {nm} uses template {tn}, which no {tag} order of battle defines")
        for pid in re.findall(r"'controls_province', '=', '(\d+)'", flat):
            if int(pid) not in startup_provs and int(pid) not in handed[tag]:
                err(f"{key} checks province {pid}, which {tag} never holds")
    for idea in set(re.findall(r"\b(?:has_idea|add_ideas|remove_ideas)\s*=\s*(\w+)", script + oa_text + hist_text)) | \
            {x for blk_ in re.findall(r"add_ideas\s*=\s*\{([^}]*)\}", script + oa_text + hist_text) for x in blk_.split()}:
        if idea not in IDEAS and idea not in VANILLA_LAWS:
            err(f"national spirit {idea} is used but not defined in common/ideas")
    for c in re.findall(r"set_cosmetic_tag\s*=\s*(\w+)", script + hist_text):
        if c not in cosmetic:
            err(f"cosmetic tag {c} is used but not defined in common/countries/cosmetic.txt")
    for c in re.findall(r"\b(?:character|retire_character|promote_character)\s*=\s*(\w+)", script):
        if c not in chars:
            err(f"a decision refers to unknown character {c}")
    for c in set(re.findall(r"\b(?:recruit_character|retire_character)\s*=\s*(\w+)", hist_text)):
        if c not in chars:
            err(f"country history refers to unknown character {c}")
    for sid in re.findall(r"owns_state\s*=\s*(\d+)", script):
        if int(sid) not in states:
            err(f"decision refers to unknown state {sid}")
    cat_keys = set()
    for fn in glob.glob(os.path.join(MOD, "common", "decisions", "categories", "*.txt")):
        cat_keys |= set(re.findall(r"^(\w+)\s*=\s*\{", strip_comments(open(fn, encoding="utf-8").read()), flags=re.M))
    for k in re.findall(r"^(\w+)\s*=\s*\{", dec_text, flags=re.M):
        if k not in cat_keys:
            err(f"decisions are filed under category {k}, which is not defined")
    for name in re.findall(r'\bset_(?:air|naval)_oob\s*=\s*"([^"]+)"', hist_text):
        if not os.path.exists(os.path.join(MOD, "history", "units", name + ".txt")):
            err(f"country history sets missing air or naval order of battle {name}")
        loaded_oobs.add(name)
    for fn in glob.glob(os.path.join(MOD, "history", "units", "*.txt")):
        if os.path.basename(fn)[:-4] not in loaded_oobs:
            warn(f"order of battle {os.path.basename(fn)} is never loaded")
    # bookmarks
    for b in bm_items:
        d = dkey(one(b, "date"))
        dc = one(b, "default_country")
        if not exists(dc, d):
            err(f"bookmark {one(b, 'name')}: default country {dc} does not exist on that date")
        for k, _, v in b:
            if k and re.match(r"^[A-Z]{3}$", k) and not exists(k, d):
                err(f"bookmark {one(b, 'name')} lists {k}, which does not exist on that date")
    # flags (the base game has its own for LAO, CAM, SIA and USA)
    for tag in real + cosmetic:
        if tag in ("LAO", "CAM", "SIA", "USA"):
            continue
        for sub in ("", "medium", "small"):
            for sfx in [""] + ["_" + g for g in ideology.ORDER]:
                if not os.path.exists(os.path.join(MOD, "gfx", "flags", sub, tag + sfx + ".tga")):
                    err(f"missing flag gfx/flags/{sub + '/' if sub else ''}{tag}{sfx}.tga")
    notes.append(f"{len(chars)} characters, {len(loaded_oobs)} orders of battle")

    # ---------------- localisation ---------------------------------------------------------------------------------------
    need = set()
    for sid, s in states.items():
        need.add(f"STATE_{sid}")
        need |= {f"VICTORY_POINTS_{p}" for p, _ in s["vps"]}
    need |= {f"STRATEGICREGION_{rid}" for rid in regs}
    for tag in real + cosmetic:
        need |= {tag, tag + "_DEF", tag + "_ADJ"}
        for g in ideology.ORDER:
            need |= {f"{tag}_{g}", f"{tag}_{g}_DEF", f"{tag}_{g}_ADJ"}
    for tag in real:
        need |= {f"{tag}_{g}_party" for g in ideology.ORDER} | {f"{tag}_{g}_party_long" for g in ideology.ORDER}
    need |= ideology.need_keys()
    need |= set(chars)
    for b in bm_items:
        need |= {one(b, "name"), one(b, "desc")}
        for k, _, v in b:
            if isinstance(v, list) and one(v, "history"):
                need.add(one(v, "history"))
    for k in re.findall(r"^\t(\w+)\s*=\s*\{", strip_comments(dec_text), flags=re.M):
        need |= {k, k + "_desc"}
    need |= cat_keys
    need |= IDEAS | {i + "_desc" for i in IDEAS} | MOD_UNITS | {u + "_desc" for u in MOD_UNITS}
    for p in re.findall(r"set_party_name\s*=\s*\{([^}]*)\}", script):
        need |= set(re.findall(r"\b(?:long_name|name)\s*=\s*(\w+)", p))
    for t in hist.values():
        for its in [x for _, x in dated(t)]:
            for p in vals(its, "set_party_name"):
                need |= {one(p, "name"), one(p, "long_name")}
    # events: titles, descriptions, options; game rules: names, groups, descriptions, options
    for fn in glob.glob(os.path.join(MOD, "events", "*.txt")):
        t = strip_comments(open(fn, encoding="utf-8").read())
        need |= set(re.findall(r"\b(?:title|desc)\s*=\s*([\w.]+)", t))
        need |= set(re.findall(r"\bname\s*=\s*([\w]+\.\d+\.[a-z])\b", t))
    for fn in glob.glob(os.path.join(MOD, "common", "game_rules", "*.txt")):
        t = strip_comments(open(fn, encoding="utf-8").read())
        need |= set(re.findall(r'\b(?:name|desc|group|text)\s*=\s*"(\w+)"', t))
    for fn in glob.glob(os.path.join(MOD, "localisation", "**", "*.yml"), recursive=True):
        b = open(fn, "rb").read()
        if b[:3] != b"\xef\xbb\xbf":
            err(f"{os.path.relpath(fn, MOD)}: localisation files need a UTF-8 BOM")
        t = b[3:].decode("utf-8")
        if not t.startswith("l_english:"):
            err(f"{os.path.relpath(fn, MOD)}: must start with l_english:")
        keys = set(re.findall(r"^ (\S+?):", t, flags=re.M))
        miss = sorted(need - keys) if "indochina_map" in os.path.basename(fn) else []  # the mod's own files hold every key
        if miss:
            err(f"{os.path.relpath(fn, MOD)}: {len(miss)} missing keys, e.g. {miss[:6]}")
        try:
            t.encode("latin-1")
        except UnicodeEncodeError:
            warn(f"{os.path.relpath(fn, MOD)} contains characters outside Latin-1 that the game font may not show")

    # ---- scripted localisation and the base areas' map icons ----------------------------------------------------
    sl_names, sl_keys = set(), set()
    for fn in glob.glob(os.path.join(MOD, "common", "scripted_localisation", "*.txt")):
        t = strip_comments(open(fn, encoding="utf-8").read())
        sl_names |= set(re.findall(r"\bname\s*=\s*(\w+)", t))
        sl_keys |= set(re.findall(r"\blocalization_key\s*=\s*(\w+)", t))
    loc_all = {}
    for fn in glob.glob(os.path.join(MOD, "localisation", "english", "**", "*.yml"), recursive=True):
        loc_all.update(dict(re.findall(r'^ (\S+?):\d* "(.*)"\s*$', open(fn, encoding="utf-8-sig").read(), flags=re.M)))
    for k in sorted(sl_keys - set(loc_all)):
        err(f"scripted localisation names the text {k}, which is not written")
    for k, v in loc_all.items():
        for ref in re.findall(r"\[(IC_\w+)\]", v):
            if ref not in sl_names:
                err(f"localisation {k} uses [{ref}], which no scripted localisation defines")
    # every base area (its recruiting OOB names its heart) has its status text, its countdown in the monthly script, and
    # the map icon of its state listing it
    oa_text = open(os.path.join(MOD, "common", "on_actions", "00_on_actions.txt"), encoding="utf-8").read()
    n_ba = 0
    for fn in sorted(glob.glob(os.path.join(MOD, "history", "units", "NLF_recruit_*.txt"))):
        key = os.path.basename(fn)[len("NLF_recruit_"):-4]
        heart = int(re.search(r"\blocation\s*=\s*(\d+)", open(fn, encoding="utf-8").read()).group(1))
        sid = prov_state.get(heart)
        ba_key = f"IC_base_area_{sid}"
        n_ba += 1
        if f"IC_ba_status_{key}" not in sl_names:
            err(f"base area {key}: no status text IC_ba_status_{key}")
        if f"global.IC_ba_wait_{key} < 1" not in oa_text or f"subtract_from_variable = {{ global.IC_ba_wait_{key} = 1 }}" not in oa_text:
            err(f"base area {key}: the monthly script does not count down global.IC_ba_wait_{key}")
        if not re.search(r"^\t" + ba_key + r" = \{[^\n]*\n(?:\t\t[^\n]*\n)*?\t\ttargets = \{ " + str(sid) + r" \}", dec_text, flags=re.M):
            err(f"base area {key}: no map decision {ba_key} targeting state {sid}, the state of its heart {heart}")
        if f"[IC_ba_status_{key}]" not in loc_all.get(ba_key + "_desc", ""):
            err(f"base area {key}: the tooltip of {ba_key} does not show its status")
    n_icons = len(set(re.findall(r"^\tIC_base_area_(\d+) = ", dec_text, flags=re.M)))
    notes.append(f"base areas on the map: {n_ba} areas, {n_icons} state icons")

    # ---- the Anti-communist Forces: units created in, loaded into or teleported to the provinces of another country --------
    # The game puts such a unit only in a province held by its owner or an ally (same faction, or overlord and subject):
    # military access and a shared war are not enough (1.20.1; the American build-up never appeared and the troops sent
    # from the Pacific bases went back to them, December 2026). So every create_unit is guarded by an allied-controller
    # check (is_in_faction_with) or goes to the owner's capital, every teleport to a state comes after the faction is
    # formed (or is guarded likewise), the 1968 start forms it before the American and Thai armies are loaded, and the
    # United States dismantles it before making peace.
    def fw_parse(sub):
        return parse("\n".join(open(f, encoding="utf-8").read() for f in sorted(glob.glob(os.path.join(MOD, *sub)))))
    tpl = one(fw_parse(("common", "factions", "templates", "*.txt")), FREE_WORLD["template"])
    man = one(fw_parse(("common", "factions", "goals", "*.txt")), FREE_WORLD["manifest"])
    if not isinstance(tpl, list):
        err(f"the faction template {FREE_WORLD['template']} is not defined (common/factions/templates)")
    else:
        if one(tpl, "manifest") != FREE_WORLD["manifest"]:
            err(f"{FREE_WORLD['template']}: manifest {one(tpl, 'manifest')}, expected {FREE_WORLD['manifest']}")
        if one(tpl, "name") not in loc_all:
            err(f"{FREE_WORLD['template']}: its name {one(tpl, 'name')} is not localised")
    if not isinstance(man, list):
        err(f"the faction manifest {FREE_WORLD['manifest']} is not defined (common/factions/goals)")
    else:
        if one(man, "is_manifest") != "yes" or not one(man, "ratio_progress"):
            err(f"{FREE_WORLD['manifest']}: a manifest needs is_manifest = yes and a ratio_progress (the game rejects it otherwise)")
        for k in ("name", "description"):
            if one(man, k) not in loc_all:
                err(f"{FREE_WORLD['manifest']}: its {k} {one(man, k)} is not localised")
    if "create_faction_from_template = " + FREE_WORLD["template"] not in eff_text:
        err(f"no script creates the faction {FREE_WORLD['template']}")

    def has_key(items, key):
        return any(k == key or (isinstance(v, list) and has_key(v, key)) for k, _, v in items)
    fw_count = collections.Counter()

    def values_of(items, key):
        out = set()
        for k, _, v in items:
            if k == key and isinstance(v, str):
                out.add(v)
            elif isinstance(v, list):
                out |= values_of(v, key)
        return out

    def walk_fw(items, where, formed, scope, held=frozenset()):
        for k, _, v in items:
            if k in ("IC_free_world_form", "IC_free_world_add_SIA"):
                formed = True
            elif k == "teleport_armies" and isinstance(v, list) and (one(v, "to_state") or one(v, "to_province")):
                fw_count["teleports"] += 1
                if not formed:
                    err(f"{where}: teleport_armies to {one(v, 'to_state') or one(v, 'to_province')} before the Anti-communist Forces are formed "
                        "(the units would go back to their capital)")
            elif k == "create_unit":
                fw_count["created units"] += 1
                if not formed and (not isinstance(v, list) or one(v, "owner") not in held):
                    err(f"{where}: create_unit in a state not checked for an allied controller (is_in_faction_with), "
                        "nor held by the owner (is_controlled_by), nor the capital")
            elif k == "load_oob" and scope in ("USA", "SIA"):
                fw_count["start-up armies"] += 1
                if not formed:
                    err(f"{where}: {scope} loads {v} before the Anti-communist Forces are formed")
            if isinstance(v, list) and k != "limit":
                lim = one(v, "limit")
                guard = formed or k == "capital_scope" or (isinstance(lim, list) and has_key(lim, "is_in_faction_with"))
                own = held | (values_of(lim, "is_controlled_by") if isinstance(lim, list) else set())
                walk_fw(v, where, guard, k if k and re.fullmatch(r"[A-Z]{3}", k) else scope, frozenset(own))
                if k not in ("if", "else_if", "else") and has_key(v, "IC_free_world_form"):
                    formed = True
    for sub in (("common", "scripted_effects", "*.txt"), ("common", "decisions", "*.txt"), ("common", "on_actions", "*.txt"), ("events", "*.txt")):
        for fn in sorted(glob.glob(os.path.join(MOD, *sub))):
            for k, _, v in parse(open(fn, encoding="utf-8").read()):
                if isinstance(v, list):
                    walk_fw(v, f"{os.path.relpath(fn, MOD)}: {k}", False, None)
    leave = one(parse(eff_text), "IC_us_leave_the_war")
    if not isinstance(leave, list):
        err("IC_us_leave_the_war is not defined")
    else:
        idx = [i for i, (k, _, v) in enumerate(leave) if k == "IC_free_world_dissolve" or (isinstance(v, list) and has_key(v, "IC_free_world_dissolve"))]
        wp = [i for i, (k, _, v) in enumerate(leave) if k == "white_peace" or (isinstance(v, list) and has_key(v, "white_peace"))]
        if not idx or (wp and idx[0] > wp[0]):
            err("IC_us_leave_the_war: the Anti-communist Forces must be dismantled before the peace")
    notes.append("Anti-communist Forces: " + ", ".join(f"{n} {k}" for k, n in sorted(fw_count.items())) + " placed only where an ally holds")

    # ---- the American commitment (war_data.US_COMMITMENT): its steps, what each sends and recalls, who changes it ------------
    effs = {k: v for k, _, v in parse(eff_text) if k and isinstance(v, list)}
    decs_all = {}
    for _, _, cat in parse(dec_text):
        if isinstance(cat, list):
            decs_all.update({k: v for k, _, v in cat if k and isinstance(v, list)})
    nlv = len(US_COMMITMENT)
    ideas_txt = "".join(strip_comments(open(f, encoding="utf-8").read()) for f in glob.glob(os.path.join(MOD, "common", "ideas", "*.txt")))
    def flat(items):
        """A block as one line of words: keys and values, the operators other than =."""
        return " ".join(" ".join(x for x in (k, op if op != "=" else None, flat(v) if isinstance(v, list) else v) if x) for k, op, v in items)
    for k in range(nlv):
        if not re.search(r"^\t\tIC_us_commitment_%d = \{" % k, ideas_txt, flags=re.M):
            err(f"commitment step {k}: no national spirit IC_us_commitment_{k}")
        if not re.search(r"value = %d compare = equals \} \} add_ideas = IC_us_commitment_%d set_variable = \{ IC_us_ceiling = %d \}"
                         % (k, k, US_COMMITMENT[k]["ceiling"]), eff_text):
            err(f"commitment step {k}: IC_us_commitment_refresh does not give its spirit and its ceiling of {US_COMMITMENT[k]['ceiling']}")
    to_arch = lambda t: next((a for p_, a in (("ship_hull_carrier", "ship_hull_carrier"), ("ship_hull_cruiser", "ship_hull_cruiser"),   # noqa: E731
                                                 ("ship_hull_light", "ship_hull_light"), ("carrier", "ship_hull_carrier"),
                                                 ("heavy_cruiser", "ship_hull_cruiser"), ("light_cruiser", "ship_hull_cruiser"),
                                                 ("destroyer", "ship_hull_light")) if t.startswith(p_)), None)
    usa_hist = parse(open(glob.glob(os.path.join(MOD, "history", "countries", "USA*.txt"))[0], encoding="utf-8").read())
    made_by = {}                         # design -> the first bookmark whose history makes it
    for d_, (dk, its) in zip((D54, D63, D68), dated(usa_hist)):
        def mk(items, d_=d_):
            for k, _, v in items:
                if k == "create_equipment_variant" and isinstance(v, list):
                    made_by.setdefault(one(v, "name"), d_)
                elif isinstance(v, list):
                    mk(v)
        mk(its)
    era_order = [D54, D63, D68]
    n_ships = n_planes = 0
    for lv in range(1, nlv):
        ar, dp = effs.get(f"IC_us_arrive_{lv}"), effs.get(f"IC_us_depart_{lv}")
        if ar is None or dp is None:
            err(f"commitment step {lv}: IC_us_arrive_{lv} or IC_us_depart_{lv} is not defined")
            continue
        recalled = collections.Counter()
        for k, _, v in dp:
            if k == "destroy_ships" and isinstance(v, list):
                recalled[one(v, "type")] += int(one(v, "count"))
        # each branch (Man the Guns or not) sends what the step recalls
        for k, _, v in ar:
            if k in ("if", "else") and isinstance(v, list) and any(kk == "create_ship" for kk, _, _ in v):
                sent = collections.Counter(to_arch(one(x, "type")) for kk, _, x in v if kk == "create_ship")
                n_ships += sum(sent.values())
                if sent != recalled:
                    err(f"commitment step {lv}: sends {dict(sent)} but recalls {dict(recalled)}")
                for kk, _, x in v:
                    if kk == "create_ship" and one(x, "equipment_variant") and made_by.get(one(x, "equipment_variant")) != D54:
                        err(f"commitment step {lv}: ship design {one(x, 'equipment_variant')} is not made by every bookmark's history")
        # aircraft of the designs the game's start provides
        def planes(items, era):
            nonlocal n_planes
            for k, _, v in items:
                if not isinstance(v, list):
                    continue
                lim = one(v, "limit") if k in ("if", "else_if") else None
                e = era
                if isinstance(lim, list):
                    m = re.search(r"has_start_date > (\d+\.\d+\.\d+)", flat(lim))
                    if m:
                        e = D68 if dkey(m.group(1)) >= dkey("1967.12.31") else D63 if dkey(m.group(1)) >= dkey("1963.9.30") else D54
                if k == "add_equipment_to_stockpile" and one(v, "variant_name"):
                    n_planes += 1
                    dz = one(v, "variant_name")
                    if dz not in made_by:
                        err(f"commitment step {lv}: design {dz} is not made by the history")
                    elif era_order.index(made_by[dz]) > era_order.index(e):
                        err(f"commitment step {lv}: design {dz} is sent in games started in {e}, whose history does not make it (from {made_by[dz]})")
                planes(v, e)
        planes(ar, D54)
    up, down, reset = (flat(effs.get(n, [])) for n in ("IC_us_commitment_up", "IC_us_commitment_down", "IC_us_commitment_reset"))
    for lv in range(1, nlv):
        if f"IC_us_arrive_{lv} yes" not in up:
            err(f"IC_us_commitment_up does not send step {lv}'s forces")
        if f"IC_us_depart_{lv} yes" not in down or f"IC_us_depart_{lv} yes" not in reset:
            err(f"IC_us_commitment_down or _reset does not recall step {lv}'s forces")
    if "IC_us_drawdown yes" not in down:
        err("IC_us_commitment_down does not send the units above the lower ceiling home")
    if "IC_us_commitment_reset yes" not in flat(effs.get("IC_us_leave_the_war", [])):
        err("IC_us_leave_the_war does not bring the commitment back to the first step")
    # the units are counted at the Pacific bases, which are the capital the drawdown sends them to
    cap = re.search(r"^capital = (\d+)", open(glob.glob(os.path.join(MOD, "history", "countries", "USA*.txt"))[0], encoding="utf-8").read(), flags=re.M)
    if not cap or f"{cap.group(1)} = {{ every_state_division" not in eff_text:
        err("IC_us_count_forces does not count the units in the United States' capital state (the Pacific bases)")
    for d_, lv in ((D54, 0), (D63, 0), (D68, 3)):
        su = flat(effs.get(f"IC_war_setup_{d_[:4]}", []))
        if f"set_variable IC_us_commitment {lv}" not in su or "IC_us_commitment_refresh yes" not in su:
            err(f"IC_war_setup_{d_[:4]}: the commitment does not start at step {lv}")
    # who changes the step: Commit and Return go up from the first, one decision per step up, Scale Back, Congress
    def do_text(key):
        return flat(effs.get("IC_do_" + key[3:], []))
    for key in ("IC_usa_commit_combat_forces", "IC_usa_return_to_vietnam"):
        if "IC_us_commitment_up yes" not in do_text(key):
            err(f"{key} does not raise the commitment")
    for lv in range(2, nlv):
        steps = [k for k, v in decs_all.items() if f"var IC_us_commitment value {lv - 1} compare equals" in flat(one(v, "visible", []))
                 and "IC_us_commitment_up yes" in do_text(k)]
        if len(steps) != 1:
            err(f"commitment step {lv}: {len(steps)} decisions take it (expected one)")
        elif f"has_war_support > {US_COMMITMENT[lv]['escalate']:g}" not in flat(one(decs_all[steps[0]], "available", [])):
            err(f"{steps[0]}: does not ask for {US_COMMITMENT[lv]['escalate']:.0%} war support")
    if "IC_us_commitment_down yes" not in do_text("IC_usa_scale_back"):
        err("IC_usa_scale_back does not lower the commitment")
    reinf = flat(one(decs_all.get("IC_usa_send_reinforcements", []), "available", []))
    for k, lv in enumerate(US_BUILDUP_LEVEL):
        if f"var IC_us_buildup value {k} compare equals check_variable IC_us_commitment > {lv - 1}" not in reinf:
            err(f"Send More Troops: wave {k + 1} does not need step {lv} ({US_COMMITMENT[lv]['name']})")
    for key in ("IC_usa_rolling_thunder", "IC_usa_linebacker", "IC_usa_linebacker_two", "IC_usa_interdict_the_trail"):
        if "IC_us_commitment > 0" not in flat(one(decs_all.get(key, []), "available", [])):
            err(f"{key}: the bombing campaign does not need the war to be America's (step 1 or more)")
    ev51 = [v for k, _, v in parse(ev_text_all) if k == "country_event" and one(v, "id") == "indochina.51"]
    if not ev51 or not any("IC_us_commitment_down yes" in flat(o) for o in vals(ev51[0], "option")):
        err("Congress (indochina.51): no event, or no option that lowers the commitment")
    oa_flat = flat(parse(oa_all))
    for k, cm in enumerate(US_COMMITMENT):
        if cm["pushback"] and f"var IC_us_commitment value {k} compare equals has_war_support < {cm['pushback']:g}" not in oa_flat:
            err(f"commitment step {k}: Congress does not push back below {cm['pushback']:.0%} war support")
    notes.append(f"American commitment: {nlv} steps (ceilings " + ", ".join(str(c_["ceiling"]) for c_ in US_COMMITMENT) +
                 f"), {n_ships} ships sent and recalled, {n_planes} aircraft deliveries of designs each bookmark makes")

    # ---- starting-technology markers and the shipped retime_tech.py ---------------------------------------------
    check_retime()

    print("=" * 78)
    for n_ in notes:
        print("  info:", n_)
    for w_ in warnings[:40]:
        print("  WARNING:", w_)
    if len(warnings) > 40:
        print(f"  ... and {len(warnings) - 40} more warnings")
    for e in errors[:200]:
        print("  ERROR:", e)
    if len(errors) > 200:
        print(f"  ... and {len(errors) - 200} more errors")
    print(f"RESULT: {len(errors)} errors, {len(warnings)} warnings")
    return len(errors)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
