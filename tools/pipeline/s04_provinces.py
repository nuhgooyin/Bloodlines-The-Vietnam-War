"""Stage 4: provinces.

Land provinces are grown inside each state (rivers act as barriers so borders follow them), cfg.PROV_DENSITY times
smaller in area than the provinces stage 3 sized the states for (about the base game's size in pixels),
sea provinces get denser towards the coast, Tonle Sap is a lake, and the west/east map edges are
sealed with thin strips of impassable land (two ownerless states from stage 3) so nothing can cross the horizontal
wrap-around. They were lakes until December 2026: ships sail through lakes, and the game crashed on a fleet in one.

Output cache/provinces.npz: prov (int32 raster of province ids, 1..N), plus cache/provinces.json.
"""
import json
import numpy as np
from scipy import ndimage as ndi
from skimage.segmentation import watershed
from cfg import *

S4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
rng = np.random.default_rng(20261205)
LIN = LIN_DENSITY                  # lengths tuned for the 25 km provinces are divided by this (cfg.PROV_DENSITY)


def smooth_noise(shape, sigma, amp, seed):
    r = np.random.default_rng(seed)
    n = ndi.gaussian_filter(r.standard_normal(shape), sigma)
    n /= (n.std() + 1e-9)
    return (n * amp).astype(np.float32)


def border_counts(lab):
    """dict {(a,b): shared 4-border length} for a<b, both > 0."""
    out = {}
    for dy, dx in ((0, 1), (1, 0)):
        a = lab[: lab.shape[0] - dy, : lab.shape[1] - dx]
        c = lab[dy:, dx:]
        ok = (a != c) & (a > 0) & (c > 0)
        pa, pc = a[ok].astype(np.int64), c[ok].astype(np.int64)
        key = np.minimum(pa, pc) * 1000003 + np.maximum(pa, pc)
        uq, cn = np.unique(key, return_counts=True)
        for k, n in zip(uq, cn):
            a_, c_ = divmod(int(k), 1000003)
            out[(a_, c_)] = out.get((a_, c_), 0) + int(n)
    return out


def pick_seeds(comp, n, edt):
    ys, xs = np.where(comp)
    if n <= 1:
        j = int(np.argmax(edt[ys, xs]))
        return [(ys[j], xs[j])]
    w = 0.55 + 0.45 * np.clip(edt[ys, xs] / (7.0 / LIN), 0, 1)
    j = int(np.argmax(edt[ys, xs]))
    seeds = [(ys[j], xs[j])]
    dmin = np.hypot(ys - ys[j], xs - xs[j])
    for _ in range(n - 1):
        j = int(np.argmax(dmin * w))
        seeds.append((ys[j], xs[j]))
        dmin = np.minimum(dmin, np.hypot(ys - ys[j], xs - xs[j]))
    return seeds


def grow(comp, seeds, penalty, noise):
    """Watershed partition of comp from seed points. Returns label image (1..n) on comp."""
    markers = np.zeros(comp.shape, np.int32)
    for i, (y, x) in enumerate(seeds, start=1):
        markers[y, x] = i
    sm = np.ones(comp.shape, bool)
    for (y, x) in seeds:
        sm[y, x] = False
    D = ndi.distance_transform_edt(sm).astype(np.float32)
    img = D + penalty + noise
    return watershed(img, markers, mask=comp, connectivity=1)


def partition(comp, n, penalty, noise, lloyd=3):
    edt = ndi.distance_transform_edt(np.pad(comp, 1))[1:-1, 1:-1]
    seeds = pick_seeds(comp, n, edt)
    lab = grow(comp, seeds, penalty, noise)
    for _ in range(lloyd):
        if n <= 1:
            break
        new = []
        cms = ndi.center_of_mass(comp, lab, index=np.arange(1, len(seeds) + 1))
        for i, (cy, cx) in enumerate(cms, start=1):
            m = lab == i
            if not m.any():
                continue
            ys, xs = np.where(m)
            # the pixel of the region that is closest to its centroid, biased to the interior
            score = np.hypot(ys - cy, xs - cx) - 0.5 * np.minimum(edt[ys, xs], 6 / LIN)
            j = int(np.argmin(score))
            new.append((ys[j], xs[j]))
        seeds = new
        lab = grow(comp, seeds, penalty, noise)
    return lab


def main():
    st = np.load(cpath("states.npz"))
    state = st["state"]
    land = st["land"]
    lake = st["lake"].copy()
    meta = json.load(open(cpath("states.json")))
    states = meta["states"]
    riv = np.load(cpath("rivers.npz"))["riv"]
    wall = np.zeros((H, W), bool)
    wall[:, :WALL] = True
    wall[:, W - WALL:] = True
    lake &= ~wall
    sea = ~land & ~lake & ~wall

    river = riv < 12
    big_river = (riv >= 7) & (riv < 12)
    penalty_full = np.where(big_river, 34.0 / LIN, np.where(river, 15.0 / LIN, 0.0)).astype(np.float32)
    noise_full = smooth_noise((H, W), 3.0 / LIN, 2.2 / LIN, 1) + smooth_noise((H, W), 9.0 / LIN, 3.5 / LIN, 2)

    prov = np.zeros((H, W), np.int32)
    ptab = []          # dicts: id, type, state
    next_id = [1]
    objs = ndi.find_objects(state)

    def add(mask_full_slice, sl, typ, sid):
        pid = next_id[0]
        next_id[0] += 1
        prov[sl][mask_full_slice] = pid
        ptab.append(dict(id=pid, type=typ, state=sid))
        return pid

    # ---------------- land ---------------------------------------------------------------------
    for s in states:
        sid = s["id"]
        if s.get("wall"):
            continue                       # the edge walls are made below
        sl = objs[sid - 1]
        if sl is None:
            continue
        sl = (slice(max(0, sl[0].start - 1), min(H, sl[0].stop + 1)), slice(max(0, sl[1].start - 1), min(W, sl[1].stop + 1)))
        smask = state[sl] == sid
        a0 = s["a0"] if s["tag"] == "FIL" else s["a0"] / PROV_DENSITY      # the filler keeps the layout's province size
        cl, nc = ndi.label(smask, structure=S4)
        sizes = ndi.sum(smask, cl, index=np.arange(1, nc + 1)).astype(int)
        order = np.argsort(-sizes)
        main_c = [c + 1 for c in order if sizes[c] >= max(40, 0.22 * a0) or c == order[0]]
        small_c = [c + 1 for c in order if (c + 1) not in main_c]
        pen = penalty_full[sl]
        noi = noise_full[sl]
        local = np.zeros(smask.shape, np.int32)     # local province labels 1..k
        k = 0
        for c in main_c:
            comp = cl == c
            n = max(1, int(round(sizes[c - 1] / a0)))
            # very large provinces (filler) must stay well inside the 1/8-of-map bounding-box limit
            ys_, xs_ = np.nonzero(comp)
            n = max(n, int(np.ceil((ys_.max() - ys_.min() + 1) / 190.0)), int(np.ceil((xs_.max() - xs_.min() + 1) / 170.0)))
            lab = partition(comp, n, pen, noi)
            # merge undersized provinces into the neighbour with the longest border, smallest first, until none is left
            # (three rounds were enough for 25 km provinces; denser ones left some of a few pixels, December 2026)
            for _ in range(400):
                areas = np.bincount(lab.ravel(), minlength=lab.max() + 1)
                tiny = [i for i in range(1, lab.max() + 1) if 0 < areas[i] < 0.30 * a0]
                if not tiny or (areas[1:] > 0).sum() <= 1:
                    break
                bc = border_counts(lab)
                done = False
                for i in sorted(tiny, key=lambda i: areas[i]):
                    cand = [(n_, b if a == i else a) for (a, b), n_ in bc.items() if a == i or b == i]
                    if not cand:
                        continue
                    tgt = max(cand)[1]
                    lab[lab == i] = tgt
                    done = True
                    break
                if not done:
                    break
            for i in np.unique(lab[lab > 0]):
                k += 1
                local[lab == i] = k
        # small detached bits: near the mainland part -> absorbed by the nearest province, otherwise their own province
        if small_c:
            if k > 0:
                idx = ndi.distance_transform_edt(local == 0, return_distances=True, return_indices=True)
                dist, (iy, ix) = idx[0], idx[1]
            for c in small_c:
                comp = cl == c
                if k > 0 and dist[comp].min() <= 7.0 and sizes[c - 1] < 0.5 * a0:
                    ys, xs = np.where(comp)
                    j = int(np.argmin(dist[ys, xs]))
                    local[comp] = local[iy[ys[j], xs[j]], ix[ys[j], xs[j]]]
                else:
                    k += 1
                    local[comp] = k
        for i in range(1, k + 1):
            m = local == i
            if m.any():
                add(m, sl, "land", sid)
    n_land = next_id[0] - 1
    print("land provinces:", n_land)

    # ---------------- sea ----------------------------------------------------------------------
    d_coast = ndi.distance_transform_edt(sea)
    spacing = np.clip(30.0 + 0.55 * d_coast, 30.0, 92.0) / SEA_DENSITY ** 0.5
    step = 5
    cand = [(y, x) for y in range(2, H, step) for x in range(WALL + 1, W - WALL, step) if sea[y, x]]
    cand = np.array(cand)
    jit = rng.integers(-2, 3, cand.shape)
    cand = np.clip(cand + jit, [0, WALL], [H - 1, W - WALL - 1])
    cand = cand[sea[cand[:, 0], cand[:, 1]]]
    # prefer candidates away from the shoreline, then fill
    pri = np.where(d_coast[cand[:, 0], cand[:, 1]] >= 9, 0, 1)
    perm = np.lexsort((rng.random(len(cand)), pri))
    cand = cand[perm]
    cell = 30
    grid = {}
    seeds = []
    for y, x in cand:
        r = spacing[y, x]
        gy, gx = y // cell, x // cell
        ok = True
        rr = int(np.ceil(92 / cell)) + 1
        for ay in range(gy - rr, gy + rr + 1):
            for ax in range(gx - rr, gx + rr + 1):
                for (sy, sx, sr) in grid.get((ay, ax), ()):
                    if (sy - y) ** 2 + (sx - x) ** 2 < (0.5 * (r + sr)) ** 2 * 1.0:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            grid.setdefault((gy, gx), []).append((y, x, r))
            seeds.append((y, x))
    print("sea seeds:", len(seeds))
    markers = np.zeros((H, W), np.int32)
    sm = np.ones((H, W), bool)
    for i, (y, x) in enumerate(seeds, start=1):
        markers[y, x] = i
        sm[y, x] = False
    D = ndi.distance_transform_edt(sm).astype(np.float32)
    sea_lab = watershed(D + smooth_noise((H, W), 6.0, 3.0, 5), markers, mask=sea, connectivity=1)
    # sea pixels not reached from any seed (enclosed pockets): label them separately
    rest = sea & (sea_lab == 0)
    if rest.any():
        rl, rn = ndi.label(rest, structure=S4)
        for i in range(1, rn + 1):
            sea_lab[rl == i] = sea_lab.max() + 1
    # merge tiny sea provinces
    for _ in range(6):
        areas = np.bincount(sea_lab.ravel(), minlength=sea_lab.max() + 1)
        tiny = [i for i in range(1, sea_lab.max() + 1) if 0 < areas[i] < 260 / SEA_DENSITY]
        if not tiny:
            break
        bc = border_counts(sea_lab)
        nbr = {}
        for (a, b), n_ in bc.items():
            nbr.setdefault(a, []).append((n_, b))
            nbr.setdefault(b, []).append((n_, a))
        merged = set()
        for i in sorted(tiny, key=lambda i: areas[i]):
            if i in merged or i not in nbr:
                continue
            cands = [(n_, j) for n_, j in nbr[i] if j not in merged]
            if not cands:
                continue
            tgt = max(cands)[1]
            sea_lab[sea_lab == i] = tgt
            merged.add(i)
            merged.add(tgt)
    # isolated sea pockets (no sea neighbour, tiny) are filled in as land of the nearest province
    areas = np.bincount(sea_lab.ravel(), minlength=sea_lab.max() + 1)
    pockets = [i for i in range(1, sea_lab.max() + 1) if 0 < areas[i] < 120]
    if pockets:
        pm = np.isin(sea_lab, pockets)
        idxp = ndi.distance_transform_edt(~((prov > 0) & land), return_distances=False, return_indices=True)
        prov[pm] = prov[idxp[0], idxp[1]][pm]
        sea_lab[pm] = 0
        land = land | pm
        sea = sea & ~pm
        print("sea pockets filled as land:", len(pockets), int(pm.sum()), "px")
    sea_objs = ndi.find_objects(sea_lab)
    big = 0
    for i, sl in enumerate(sea_objs, start=1):
        if sl is None:
            continue
        m = sea_lab[sl] == i
        if not m.any():
            continue
        if (sl[1].stop - sl[1].start) > W // 8 - 6 or (sl[0].stop - sl[0].start) > H // 8 - 6:
            big += 1
        add(m, sl, "sea", 0)
    n_sea = next_id[0] - 1 - n_land
    print("sea provinces:", n_sea, " over the bounding-box limit:", big)

    # ---------------- lakes ---------------------------------------------------------------------
    ll, ln = ndi.label(lake, structure=S4)
    for i in range(1, ln + 1):
        m = ll == i
        add(m, (slice(0, H), slice(0, W)), "lake", 0)
    # edge walls (impassable land, the two wall states of stage 3), chunked so no province is taller than 1/8 of the map
    chunk = 171
    wall_ids = []
    wall_state = {s["name"]: s["id"] for s in states if s.get("wall")}
    wall_state = {"W": wall_state["West Map Edge"], "E": wall_state["East Map Edge"]}
    for side, x0, x1, off in (("W", 0, WALL, 0), ("E", W - WALL, W, 85)):
        cuts = sorted(set([0, H] + [c for c in range(off if off else chunk, H, chunk) if 20 < c < H - 20]))
        for a, c in zip(cuts[:-1], cuts[1:]):
            m = np.zeros((H, W), bool)
            m[a:c, x0:x1] = True
            wall_ids.append(add(m, (slice(0, H), slice(0, W)), "land", wall_state[side]))
    assert (prov > 0).all(), int((prov == 0).sum())
    N = next_id[0] - 1
    print("lake provinces:", N - n_land - n_sea - len(wall_ids), " wall provinces:", len(wall_ids), " total:", N)

    # ---------------- X-crossings ----------------------------------------------------------------
    def find_x(p):
        a, b_, c, d = p[:-1, :-1], p[:-1, 1:], p[1:, :-1], p[1:, 1:]
        return (a != b_) & (a != c) & (a != d) & (b_ != c) & (b_ != d) & (c != d)
    ptype = {p_["id"]: p_["type"] for p_ in ptab}
    pstate = {p_["id"]: p_["state"] for p_ in ptab}
    for it in range(40):
        ys, xs = np.where(find_x(prov))
        if len(ys) == 0:
            break
        for y, x in zip(ys, xs):
            blk = prov[y:y + 2, x:x + 2]
            if len(set(blk.ravel().tolist())) < 4:
                continue
            # try each pixel: recolour it as a 4-neighbour inside the block that has the same type (and state for land)
            opts = [((0, 0), (0, 1)), ((0, 0), (1, 0)), ((0, 1), (0, 0)), ((0, 1), (1, 1)), ((1, 0), (0, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((1, 1), (1, 0))]
            rng.shuffle(opts)
            same_type_possible = any(ptype[int(blk[py, px])] == ptype[int(blk[qy, qx])] for (py, px), (qy, qx) in opts)
            for (py, px), (qy, qx) in opts:
                a_id, b_id = int(blk[py, px]), int(blk[qy, qx])
                if ptype[a_id] != ptype[b_id]:
                    # checkerboard of land and sea: let a sea pixel become land (only when nothing else works)
                    if same_type_possible or not (ptype[a_id] == "sea" and ptype[b_id] == "land"):
                        continue
                if a_id in wall_ids or b_id in wall_ids:
                    continue
                Y, X = y + py, x + px
                # do not disconnect province a: the pixel must not be a bridge (cheap local test) and a must stay large
                nb = [(Y + dy, X + dx) for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)) if 0 <= Y + dy < H and 0 <= X + dx < W]
                same = [q for q in nb if prov[q] == a_id]
                if len(same) != 1 and not (len(same) == 2 and abs(same[0][0] - same[1][0]) == 1 and abs(same[0][1] - same[1][1]) == 1 and prov[same[0][0] + same[1][0] - Y, same[0][1] + same[1][1] - X] == a_id):
                    continue
                prov[Y, X] = b_id
                break
    left = int(find_x(prov).sum())
    print("X-crossings left:", left, "after", it + 1, "passes")

    # ---------------- one-pixel islands -------------------------------------------------------------
    # A pixel with no 4-neighbour of its own province (joined to it only at a corner) is reported by the game as a
    # "one-pixel province colour". Give it to the neighbouring province of the same type (and state, for land) that
    # surrounds it most, as long as that makes no new X-crossing.
    def isolated(p):
        q = np.pad(p, 1, constant_values=-1)
        c = q[1:-1, 1:-1]
        return (q[:-2, 1:-1] != c) & (q[2:, 1:-1] != c) & (q[1:-1, :-2] != c) & (q[1:-1, 2:] != c)
    for it2 in range(10):
        ys, xs = np.where(isolated(prov))
        if len(ys) == 0:
            break
        for Y, X in zip(ys, xs):
            a_id = int(prov[Y, X])
            if a_id in wall_ids:
                continue
            nb = [int(prov[Y + dy, X + dx]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                  if (dy or dx) and 0 <= Y + dy < H and 0 <= X + dx < W]
            # same type first (same state first, for land), then the water around a stray land pixel on the coast
            cands = [b for b in dict.fromkeys(nb) if b != a_id and b not in wall_ids]
            cands.sort(key=lambda b: (ptype[b] != ptype[a_id], ptype[b] == "land" and pstate.get(b) != pstate.get(a_id), -nb.count(b)))
            for b_id in cands:
                prov[Y, X] = b_id
                if find_x(prov[max(0, Y - 1):Y + 2, max(0, X - 1):X + 2]).any():
                    prov[Y, X] = a_id
                    continue
                break
    print("one-pixel islands left:", int(isolated(prov).sum()), " X-crossings:", int(find_x(prov).sum()))

    # masks follow the province types from here on
    tlut = np.zeros(N + 1, np.uint8)
    for p_ in ptab:
        tlut[p_["id"]] = {"land": 1, "sea": 2, "lake": 3}[p_["type"]]
    tp = tlut[prov]
    land = (tp == 1) & ~wall               # the masks keep the walls apart: they keep the look of what lies under them
    sea = tp == 2
    lake = (tp == 3) & ~wall

    # ---------------- statistics & checks ---------------------------------------------------------
    areas = np.bincount(prov.ravel(), minlength=N + 1)
    for p_ in ptab:
        p_["area"] = int(areas[p_["id"]])
    la = np.array([p_["area"] for p_ in ptab if p_["type"] == "land"])
    sa = np.array([p_["area"] for p_ in ptab if p_["type"] == "sea"])
    print(f"land area px: min {la.min()} median {np.median(la):.0f} max {la.max()};  sea: min {sa.min()} median {np.median(sa):.0f} max {sa.max()}")
    print("land provinces under 60 px:", int((la < 60).sum()), " under 8 px:", int((la < 8).sum()))

    np.savez_compressed(cpath("provinces.npz"), prov=prov, land=land, lake=lake, sea=sea, wall=wall)
    json.dump(dict(provinces=ptab, wall_ids=wall_ids, n_land=n_land, n_sea=n_sea), open(cpath("provinces.json"), "w"))

    # debug picture
    from PIL import Image
    lut = rng.integers(60, 250, (N + 1, 3)).astype(np.uint8)
    for p_ in ptab:
        if p_["type"] == "sea":
            lut[p_["id"]] = (rng.integers(10, 60), rng.integers(40, 110), rng.integers(120, 230))
        elif p_["type"] == "lake":
            lut[p_["id"]] = (20, 160, 230)
    img = lut[prov]
    img[river & land] = (0, 0, 120)
    sb = np.zeros((H, W), bool)
    stf = np.where(land, state, 0)
    sb[:, 1:] |= stf[:, 1:] != stf[:, :-1]
    sb[1:, :] |= stf[1:, :] != stf[:-1, :]
    img[sb & land] = (0, 0, 0)
    Image.fromarray(img).save(cpath("dbg_provinces.png"))


if __name__ == "__main__":
    main()
