"""Stage 2: close narrow estuaries, then build a clean 4-connected river network.

Output (cache/rivers.npz):
  land, lake         - final masks (estuaries closed)
  riv                - uint8 image, 255 = no river, otherwise the rivers.bmp palette index
  riv_acc            - upstream length (px) for each river pixel, 0 elsewhere
"""
import numpy as np
import cv2
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from cfg import *
from s01_base import shapes_in_bbox

N4 = ((-1, 0), (1, 0), (0, -1), (0, 1))


def cells_between(p0, p1):
    """4-connected list of integer cells crossed going from p0 to p1 (x, y floats)."""
    x0, y0 = p0
    x1, y1 = p1
    n = int(np.ceil(max(abs(x1 - x0), abs(y1 - y0)) * 3)) + 1
    t = np.linspace(0.0, 1.0, n + 1)
    xs = np.floor(x0 + (x1 - x0) * t).astype(np.int64)
    ys = np.floor(y0 + (y1 - y0) * t).astype(np.int64)
    out = [(int(xs[0]), int(ys[0]))]
    for x, y in zip(xs[1:], ys[1:]):
        px, py = out[-1]
        if x == px and y == py:
            continue
        if x != px and y != py:
            out.append((int(x), py))
        out.append((int(x), int(y)))
    return out


def polyline_cells(px, py):
    cells = []
    for i in range(len(px) - 1):
        c = cells_between((px[i], py[i]), (px[i + 1], py[i + 1]))
        if cells and c and cells[-1] == c[0]:
            c = c[1:]
        cells.extend(c)
    # remove immediate back-tracking duplicates
    out = []
    for c in cells:
        if out and out[-1] == c:
            continue
        out.append(c)
    return out


def read_gmt(fn):
    segs, cur = [], []
    for ln in open(fn):
        if ln.startswith(">") or ln.startswith("#"):
            if len(cur) > 1:
                segs.append(np.array(cur))
            cur = []
        else:
            p = ln.split()
            if len(p) >= 2:
                cur.append((float(p[0]), float(p[1])))
    if len(cur) > 1:
        segs.append(np.array(cur))
    return segs


def main():
    b = np.load(cpath("base.npz"))
    land = b["land"].copy()
    lake = b["lake"].copy()

    # ---- close narrow estuaries / channels (<= 2 px wide) --------------------------------
    closed = ndi.binary_closing(np.pad(land | lake, 2, mode="edge"), structure=np.ones((3, 3)))[2:-2, 2:-2]
    added = closed & ~land & ~lake
    land |= added
    # only the open ocean stays sea: enclosed leftovers of closed estuaries become land
    sea = ~land & ~lake
    lab, n = ndi.label(sea)
    sizes = ndi.sum(sea, lab, index=np.arange(1, n + 1)).astype(int)
    enclosed = np.isin(lab, 1 + np.where(sizes < 3000)[0])
    added |= enclosed
    land |= enclosed
    # final tidy of specks
    lab, n = ndi.label(land, structure=np.ones((3, 3)))
    sizes = ndi.sum(land, lab, index=np.arange(1, n + 1)).astype(int)
    land &= ~np.isin(lab, 1 + np.where(sizes < 14)[0])
    added &= land
    sea = ~land & ~lake
    print("estuary closing added", int(added.sum()), "px; land now", int(land.sum()))

    inb = lambda x, y: 0 <= x < W and 0 <= y < H

    # ---- rasterise Natural Earth rivers -----------------------------------------------------
    ne_mask = np.zeros((H, W), bool)
    ne_rank = np.full((H, W), 99, np.int16)
    for shp, rec in shapes_in_bbox(NEV + "/10m_physical/ne_10m_rivers_lake_centerlines", margin=0.3):
        pts = np.asarray(shp.points)
        parts = list(shp.parts) + [len(pts)]
        sr = int(rec.get("scalerank") or 9)
        for a, c in zip(parts[:-1], parts[1:]):
            x, y = ll2xy(pts[a:c, 0], pts[a:c, 1])
            for cx, cy in polyline_cells(x, y):
                if inb(cx, cy):
                    ne_mask[cy, cx] = True
                    ne_rank[cy, cx] = min(ne_rank[cy, cx], sr)
    d_ne = ndi.distance_transform_edt(~ne_mask)

    # ---- WDBII rivers (classes 1-3), dropping parts that duplicate Natural Earth ------------
    w_mask = np.zeros((H, W), bool)
    w_cls = np.full((H, W), 9, np.int16)
    for cls in (1, 2, 3):
        for seg in read_gmt(DATA + f"/gmt/riv_{cls}.txt"):
            x, y = ll2xy(seg[:, 0], seg[:, 1])
            cells = [c for c in polyline_cells(x, y) if inb(*c)]
            if not cells:
                continue
            d = np.array([d_ne[cy, cx] for cx, cy in cells])
            far = d > 3.2
            if not far.any():
                continue
            keep = far.copy()
            # extend each far-run towards the Natural Earth river until adjacent to it
            idx = np.where(far)[0]
            runs = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1)
            for r in runs:
                i = r[-1] + 1
                while i < len(cells) and d[i] >= 1.0 and d[i] <= d[i - 1] + 0.01:
                    keep[i] = True
                    i += 1
                i = r[0] - 1
                while i >= 0 and d[i] >= 1.0 and d[i] <= d[i + 1] + 0.01:
                    keep[i] = True
                    i -= 1
            for (cx, cy), k in zip(cells, keep):
                if k:
                    w_mask[cy, cx] = True
                    w_cls[cy, cx] = min(w_cls[cy, cx], cls)

    # ---- hand-added rivers that matter for the scenario but are missing from both data sets ---------
    EXTRA_RIVERS = [
        # Ben Hai: the river the 1954 demarcation line followed (lat, lon)
        [(16.96, 106.76), (16.99, 106.83), (17.02, 106.95), (17.01, 107.05), (17.02, 107.16)],
    ]
    for line in EXTRA_RIVERS:
        x, y = ll2xy([q[1] for q in line], [q[0] for q in line])
        for cx, cy in polyline_cells(x, y):
            if inb(cx, cy):
                w_mask[cy, cx] = True
                w_cls[cy, cx] = min(w_cls[cy, cx], 2)

    # ---- WDBII "double-lined" rivers (class 0): both banks are given, use the centre line ------
    from skimage.morphology import skeletonize
    SS0 = 4
    bank = np.zeros((H * SS0, W * SS0), np.uint8)
    for seg in read_gmt(DATA + "/gmt/riv_0f.txt"):
        x, y = ll2xy(seg[:, 0], seg[:, 1])
        ptsb = np.round(np.stack([x, y], 1) * SS0).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(bank, [ptsb], False, 1, 1)
    bank = cv2.morphologyEx(bank, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (SS0 * 4 + 1, SS0 * 4 + 1)))
    wide = bank.reshape(H, SS0, W, SS0).mean(axis=(1, 3)) >= 0.3
    c0 = skeletonize(wide) & (d_ne > 2.5)
    c0 &= land
    print("class-0 centre-line px:", int(c0.sum()))
    w_mask |= c0
    w_cls[c0] = 1

    # closed estuaries that continue a river are part of that river
    near_riv = ndi.binary_dilation(ne_mask | w_mask, structure=np.ones((3, 3)), iterations=3)
    elab, en = ndi.label(added, structure=np.ones((3, 3)))
    if en:
        touch = ndi.maximum(near_riv, elab, index=np.arange(1, en + 1)).astype(bool)
        est = np.isin(elab, 1 + np.where(touch)[0])
    else:
        est = np.zeros_like(added)
    print("estuary px used as river corridor:", int(est.sum()))
    M = (ne_mask | w_mask | est) & land
    # do not run rivers inside the edge walls
    M[:, :WALL] = False
    M[:, W - WALL:] = False
    print("river mask px:", int(M.sum()), "(NE", int((ne_mask & land).sum()), ", WDBII", int((w_mask & land & ~ne_mask).sum()), ")")

    # ---- river systems that stop short of the coast (closed estuaries) get a straight link to the sea ----
    elev = b["elev"]
    d_sea0, sea_idx = ndi.distance_transform_edt(~sea, return_indices=True)
    for _pass in range(2):
        corr0 = ndi.binary_dilation(M, structure=np.ones((3, 3))) & land
        seaadj0 = ndi.binary_dilation(sea, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]]) & corr0
        clab0, nc0 = ndi.label(corr0, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
        objs0 = ndi.find_objects(clab0)
        n_link = 0
        for ci in range(1, nc0 + 1):
            sl = objs0[ci - 1]
            sub = clab0[sl] == ci
            if (seaadj0[sl] & sub).any():
                continue
            mm = sub & M[sl]
            if not mm.any():
                continue
            emin = elev[sl][mm].min()
            cand = np.where(mm & (elev[sl] <= emin + 8), d_sea0[sl], 1e9)
            j = np.unravel_index(np.argmin(cand), cand.shape)
            if cand[j] > 60:
                continue
            py_, px_ = j[0] + sl[0].start, j[1] + sl[1].start
            ty, tx = sea_idx[0][py_, px_], sea_idx[1][py_, px_]
            for cx, cy in cells_between((px_ + 0.5, py_ + 0.5), (tx + 0.5, ty + 0.5)):
                if inb(cx, cy) and land[cy, cx]:
                    M[cy, cx] = True
            n_link += 1
        print("coast links added:", n_link)
        if n_link == 0:
            break
    M[:, :WALL] = False
    M[:, W - WALL:] = False

    # ---- shortest-path forest inside a 1px corridor -----------------------------------------
    corridor = ndi.binary_dilation(M, structure=np.ones((3, 3))) & land
    corridor[:, :WALL] = False
    corridor[:, W - WALL:] = False
    water_adj = ndi.binary_dilation(sea, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]]) & corridor
    lake_adj = ndi.binary_dilation(lake, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]]) & corridor
    edge = np.zeros((H, W), bool)
    edge[0, :] = edge[-1, :] = True
    edge[:, WALL] = edge[:, W - WALL - 1] = True
    edge &= corridor
    clab, nc = ndi.label(corridor, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    roots = np.zeros((H, W), bool)
    objs = ndi.find_objects(clab)
    for ci in range(1, nc + 1):
        sl = objs[ci - 1]
        sub = clab[sl] == ci
        s_roots = water_adj[sl] & sub
        if s_roots.any():
            roots[sl] |= s_roots
            continue
        l_roots = lake_adj[sl] & sub
        if l_roots.any():
            roots[sl] |= l_roots
            continue
        # no outlet inside the corridor: the river leaves at its lowest point (ties: closest to the sea)
        ev = np.where(sub & M[sl], np.round(elev[sl]) + d_sea0[sl] * 1e-3, 1e9)
        j = np.unravel_index(np.argmin(ev), ev.shape)
        r = np.zeros_like(sub); r[j] = True
        roots[sl] |= r

    ys, xs = np.where(corridor)
    nid = np.full((H, W), -1, np.int64)
    nid[ys, xs] = np.arange(len(ys))
    nn = len(ys)
    cost = np.where(M, 1.0, 4.0)
    rows, cols, wts = [], [], []
    for dy, dx in N4:
        y2, x2 = ys + dy, xs + dx
        ok = (y2 >= 0) & (y2 < H) & (x2 >= 0) & (x2 < W)
        ok[ok] &= corridor[y2[ok], x2[ok]]
        rows.append(nid[ys[ok], xs[ok]])
        cols.append(nid[y2[ok], x2[ok]])
        wts.append(cost[ys[ok], xs[ok]])          # cost of stepping *from* a pixel towards the root
    # virtual root node = nn
    ry, rx = np.where(roots)
    rows.append(nid[ry, rx]); cols.append(np.full(len(ry), nn)); wts.append(np.full(len(ry), 0.001))
    G = coo_matrix((np.concatenate(wts), (np.concatenate(rows), np.concatenate(cols))), shape=(nn + 1, nn + 1)).tocsr()
    # distances *to* the root: run dijkstra on the transposed graph from the root
    dist, pred = dijkstra(G.T.tocsr(), directed=True, indices=nn, return_predecessors=True)
    parent = np.full((H, W, 2), -1, np.int32)        # downstream neighbour (y, x)
    D = np.full((H, W), np.inf)
    D[ys, xs] = dist[:nn]
    p = pred[:nn]
    has = (p >= 0) & (p < nn)
    parent[ys[has], xs[has], 0] = ys[p[has]]
    parent[ys[has], xs[has], 1] = xs[p[has]]

    # ---- insert paths, longest first ----------------------------------------------------------
    pid = np.full((H, W), -1, np.int32)
    paths = []      # dict(cells=[(y,x)...] source->end, join=(path, index) or None, kind)
    order = np.argsort(-np.where(M & np.isfinite(D), D, -1), axis=None)
    MIN_NEW = 9
    for flat in order:
        y, x = divmod(int(flat), W)
        if not M[y, x] or not np.isfinite(D[y, x]):
            break
        if pid[y, x] >= 0:
            continue
        chain = []
        cy, cx = y, x
        join = None
        ok = True
        while True:
            # F-neighbours of the current pixel
            fn = [(cy + dy, cx + dx) for dy, dx in N4 if 0 <= cy + dy < H and 0 <= cx + dx < W and pid[cy + dy, cx + dx] >= 0]
            if fn:
                if len(fn) == 1:
                    chain.append((cy, cx))
                    join = fn[0]
                # with 2+ neighbours the pixel is ambiguous: stop one short, without a junction
                break
            chain.append((cy, cx))
            py_, px_ = parent[cy, cx]
            if py_ < 0:
                break               # reached a root
            cy, cx = int(py_), int(px_)
        if len(chain) < MIN_NEW:
            continue
        k = len(paths)
        if join is not None:
            jp = pid[join]
            jpath = paths[jp]
            ji = jpath["index"][join]
            if ji == 0 and jpath["join"] is None and False:
                pass
            if ji == 0:
                # joining exactly at a source pixel: this is simply the upstream continuation of that river
                new = chain + jpath["cells"]
                jpath["cells"] = new
                jpath["index"] = {c: i for i, c in enumerate(new)}
                for c in chain:
                    pid[c] = jp
                continue
            if jpath["join"] is not None and ji == len(jpath["cells"]) - 1:
                # would touch another tributary's junction pixel: end one pixel short instead
                chain = chain[:-1]
                join = None
                if len(chain) < MIN_NEW:
                    continue
        for c in chain:
            pid[c] = k
        paths.append(dict(cells=chain, index={c: i for i, c in enumerate(chain)}, join=(int(pid[join]), join) if join is not None else None))
    print("river paths:", len(paths), " main stems:", sum(1 for p_ in paths if p_["join"] is None), " tributaries:", sum(1 for p_ in paths if p_["join"] is not None))

    # ---- extensions: reach the coast (or the next river) where the source data stops short -----
    from collections import deque
    water = sea | lake
    w_adj = ndi.binary_dilation(water, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]]) & land
    CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)

    def near_edge(y, x):
        return x <= WALL + 1 or x >= W - WALL - 2 or y <= 1 or y >= H - 2

    def special(c):
        """True if river pixel c is a path start or a junction end (must not be joined onto)."""
        pk = paths[pid[c]]
        i = pk["index"][c]
        return i == 0 or (pk["join"] is not None and i == len(pk["cells"]) - 1)

    def drains_to(j, k):
        """True if path j (following its joins downstream) ends up in path k."""
        seen_p = set()
        while j is not None and j not in seen_p:
            if j == k:
                return True
            seen_p.add(j)
            jn_ = paths[j]["join"]
            j = int(pid[jn_[1]]) if jn_ is not None else None
        return False

    def bfs(k, start, maxr, allow_join):
        sy, sx = start
        y0, y1, x0, x1 = max(0, sy - maxr), min(H, sy + maxr + 1), max(0, sx - maxr), min(W, sx + maxr + 1)
        prev = {}
        dq = deque([start])
        seen = {start}
        while dq:
            cy, cx = dq.popleft()
            nbs = sorted(((cy + dy, cx + dx) for dy, dx in N4), key=lambda q: d_sea0[q] if (y0 <= q[0] < y1 and x0 <= q[1] < x1) else 1e9)
            for q in nbs:
                if not (y0 <= q[0] < y1 and x0 <= q[1] < x1) or q in seen or not land[q] or pid[q] >= 0:
                    continue
                if q[1] < WALL or q[1] >= W - WALL:
                    continue
                rn = [(q[0] + dy, q[1] + dx) for dy, dx in N4 if 0 <= q[0] + dy < H and 0 <= q[1] + dx < W and pid[q[0] + dy, q[1] + dx] >= 0]
                rn = [r for r in rn if r != start]
                seen.add(q)
                if rn:
                    if allow_join and len(rn) == 1 and pid[rn[0]] != k and not special(rn[0]) and (cy, cx) != start and not drains_to(int(pid[rn[0]]), k):
                        prev[q] = (cy, cx)
                        return q, rn[0], prev
                    continue        # touching a river: not usable as a through pixel
                prev[q] = (cy, cx)
                if w_adj[q]:
                    return q, None, prev
                dq.append(q)
        return None, None, prev

    def backtrack(goal, start, prev):
        out = []
        q = goal
        while q != start:
            out.append(q)
            q = prev[q]
        out.reverse()
        return out

    n_ext = n_join = n_leaf = 0
    order_k = sorted(range(len(paths)), key=lambda k: -len(paths[k]["cells"]))
    for k in order_k:                                  # pass A: downstream ends of main stems
        p_ = paths[k]
        if p_["join"] is not None:
            continue
        end = p_["cells"][-1]
        if w_adj[end] or near_edge(*end) or d_sea0[end] > 70:
            continue
        goal, jn, prev = bfs(k, end, 60, True)
        if goal is None:
            continue
        for c in backtrack(goal, end, prev):
            p_["cells"].append(c)
            p_["index"][c] = len(p_["cells"]) - 1
            pid[c] = k
        if jn is not None:
            p_["join"] = (int(pid[jn]), jn)
            n_join += 1
        n_ext += 1
    for k in order_k:                                  # pass B: low-lying upstream ends = delta distributaries
        p_ = paths[k]
        st = p_["cells"][0]
        if w_adj[st] or near_edge(*st) or elev[st] > 12 or d_sea0[st] > 45 or d_ne[st] > 1.5 or p_["join"] is None:
            continue
        goal, jn, prev = bfs(k, st, 50, False)
        if goal is None:
            continue
        ext = backtrack(goal, st, prev)
        ext.reverse()
        p_["cells"] = ext + p_["cells"]
        p_["index"] = {c: i for i, c in enumerate(p_["cells"])}
        for c in ext:
            pid[c] = k
        if p_["join"] is not None:
            p_["dist"] = True
        n_leaf += 1
    print(f"extensions: {n_ext} mouths ({n_join} joined another river), {n_leaf} delta branches")

    # ---- upstream length (flow proxy) ----------------------------------------------------------
    bonus_ne = {1: 4000, 2: 3500, 3: 2500, 4: 2000, 5: 1200, 6: 900, 7: 400, 8: 150, 9: 60}
    bonus_w = {1: 300, 2: 120, 3: 40}
    rank_d = ndi.minimum_filter(ne_rank, size=5)
    wcls_d = ndi.minimum_filter(w_cls, size=5)
    contrib = [dict() for _ in paths]        # trunk -> {tributary id: (index on trunk, total)}
    acc_img = np.zeros((H, W), np.float32)
    for it in range(8):
        for k, p_ in enumerate(paths):
            cells = p_["cells"]
            sy, sx = cells[0]
            start = 0.0
            if near_edge(sy, sx) or sy <= 2 or sy >= H - 3 or sx <= WALL + 2 or sx >= W - WALL - 3:
                start = bonus_ne.get(int(rank_d[sy, sx]), 0) if rank_d[sy, sx] < 99 else bonus_w.get(int(wcls_d[sy, sx]), 0)
            a = start + np.arange(1, len(cells) + 1, dtype=np.float64)
            for ji, t in contrib[k].values():
                a[ji:] += t
            p_["acc"] = a
            if p_["join"] is not None and not p_.get("dist"):
                jc = p_["join"][1]
                jp = int(pid[jc])
                contrib[jp][k] = (paths[jp]["index"][jc], float(a[-1]))
    for p_ in paths:
        for (cy, cx), v in zip(p_["cells"], p_["acc"]):
            acc_img[cy, cx] = v

    # ---- keep river systems to a moderate size (very long rivers can slow the game down) -------------
    LIMIT = 2400
    def children_of():
        ch = [[] for _ in paths]
        for k, p_ in enumerate(paths):
            if p_["join"] is not None:
                ch[int(pid[p_["join"][1]])].append(k)
        return ch
    def detach(k):
        p_ = paths[k]
        jy, jx = p_["cells"].pop()          # the junction pixel disappears, leaving a one-pixel gap
        pid[jy, jx] = -1
        del p_["index"][(jy, jx)]
        p_["join"] = None
        p_["dist"] = False
        p_["detached"] = True
    n_det = n_split = 0
    for _guard in range(400):
        ch = children_of()
        size = [0] * len(paths)
        order = sorted(range(len(paths)), key=lambda k: -len(paths))
        # sizes bottom-up via DFS
        def sz(k):
            size[k] = len(paths[k]["cells"]) + sum(sz(c) for c in ch[k])
            return size[k]
        roots = [k for k, p_ in enumerate(paths) if p_["join"] is None]
        for r_ in roots:
            sz(r_)
        big = [r_ for r_ in roots if size[r_] > LIMIT]
        if not big:
            break
        r_ = max(big, key=lambda k: size[k])
        desc = []
        stack = list(ch[r_])
        while stack:
            k = stack.pop()
            desc.append(k)
            stack.extend(ch[k])
        cand = [k for k in desc if 150 <= size[k] <= LIMIT and len(paths[k]["cells"]) > 12]
        if cand:
            detach(max(cand, key=lambda k: size[k]))
            n_det += 1
            continue
        # no tributary worth detaching: cut the main stem in two
        p_ = paths[r_]
        cells = p_["cells"]
        if len(cells) < 60:
            break
        m = len(cells) // 2
        # do not cut on a junction pixel or next to one
        def has_join(i):
            return any(paths[c]["join"][1] in (cells[i - 1], cells[i], cells[i + 1], cells[i + 2]) for c in ch[r_])
        while m < len(cells) - 20 and has_join(m):
            m += 1
        gy, gx = cells[m]
        pid[gy, gx] = -1
        up, down = cells[:m], cells[m + 1:]
        acc_all = p_["acc"]
        p_["cells"] = up
        p_["index"] = {c: i for i, c in enumerate(up)}
        p_["acc"] = acc_all[:m]
        p_["cut"] = True                 # its downstream end is now a free end
        k2 = len(paths)
        paths.append(dict(cells=down, index={c: i for i, c in enumerate(down)}, join=None, acc=acc_all[m + 1:]))
        for c in down:
            pid[c] = k2
        n_split += 1
    print(f"river systems limited to {LIMIT} px: {n_det} tributaries detached, {n_split} main stems cut")
    acc_img[pid < 0] = 0

    # ---- palette indices ------------------------------------------------------------------------
    riv = np.full((H, W), 255, np.uint8)
    thr = [(60, 3), (150, 4), (350, 5), (800, 6), (1700, 7), (3200, 8), (1e12, 9)]
    for k, p_ in enumerate(paths):
        if p_.get("dist"):
            continue
        prev = 3
        for (cy, cx), a in zip(p_["cells"], p_["acc"]):
            idx = next(v for t, v in thr if a < t)
            sr = int(rank_d[cy, cx])
            floor = 8 if sr <= 2 else 7 if sr <= 4 else 6 if sr <= 6 else 4 if sr <= 7 else 3
            idx = max(idx, min(floor, idx + 2))
            idx = max(idx, prev)
            prev = idx
            riv[cy, cx] = idx
    for k, p_ in enumerate(paths):
        if not p_.get("dist"):
            continue
        jc = p_["join"][1]
        base = int(riv[jc]) if riv[jc] < 12 and riv[jc] >= 3 else 5
        for (cy, cx) in p_["cells"]:
            riv[cy, cx] = max(4, base - 1)
    for k, p_ in enumerate(paths):
        if p_["join"] is not None:
            ey, ex = p_["cells"][-1]
            riv[ey, ex] = 2 if p_.get("dist") else 1      # yellow = branches off the trunk, red = flows in
        else:
            sy, sx = p_["cells"][0]
            riv[sy, sx] = 0                               # one green source per river system

    # sanity statistics
    rm = riv < 12
    nb = ndi.convolve(rm.astype(np.uint8), np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]]), mode="constant")
    print("river px:", int(rm.sum()), " sources:", int((riv == 0).sum()), " flow-in:", int((riv == 1).sum()), " flow-out:", int((riv == 2).sum()))
    print("  yellow neighbour hist:", np.bincount(nb[riv == 2], minlength=5).tolist())
    print("  green neighbour hist:", np.bincount(nb[riv == 0], minlength=5).tolist())
    print("  red neighbour hist:", np.bincount(nb[riv == 1], minlength=5).tolist())
    print("  blue neighbour hist:", np.bincount(nb[(riv >= 3) & (riv < 12)], minlength=5).tolist())
    print("  width hist:", {int(k): int(v) for k, v in zip(*np.unique(riv[rm], return_counts=True))})
    lens = sorted((len(p_["cells"]) for p_ in paths), reverse=True)
    print("  longest paths:", lens[:10])

    np.savez_compressed(cpath("rivers.npz"), land=land, lake=lake, riv=riv, riv_acc=acc_img)

    # debug picture
    from PIL import Image
    S = 2
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = (40, 60, 110)
    img[land] = (228, 226, 208)
    img[lake] = (70, 120, 200)
    pal = {0: (0, 200, 0), 1: (255, 0, 0), 2: (255, 200, 0), 3: (120, 190, 255), 4: (80, 160, 255), 5: (40, 120, 255), 6: (0, 80, 240), 7: (0, 30, 200), 8: (0, 0, 150), 9: (40, 0, 110)}
    for k, c in pal.items():
        img[riv == k] = c
    Image.fromarray(img).save(cpath("dbg_rivers.png"))


if __name__ == "__main__":
    main()
