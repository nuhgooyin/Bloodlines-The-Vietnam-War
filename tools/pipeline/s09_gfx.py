"""Stage 9: bitmaps, colour maps and flags."""
import os
import json
import struct
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
from cfg import *
from s05_attributes import T_PLAINS, T_FOREST, T_HILLS, T_MOUNTAIN, T_JUNGLE, T_MARSH, T_URBAN, T_FARM

PAL = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "palettes.npz"))


def bmp8(path, idx, palette):
    """8-bit indexed BMP, bottom-up, 256-entry colour table, biClrUsed = 0 (as the game expects)."""
    h, w_ = idx.shape
    rowsz = (w_ + 3) // 4 * 4
    pal = np.zeros((256, 4), np.uint8)
    p = np.asarray(palette, np.uint8)[:256]
    pal[: len(p), 0] = p[:, 2]
    pal[: len(p), 1] = p[:, 1]
    pal[: len(p), 2] = p[:, 0]
    data = np.zeros((h, rowsz), np.uint8)
    data[:, :w_] = idx[::-1]
    off = 14 + 40 + 1024
    with open(path, "wb") as f:
        f.write(b"BM" + struct.pack("<IHHI", off + data.size, 0, 0, off))
        f.write(struct.pack("<IiiHHIIiiII", 40, w_, h, 1, 8, 0, data.size, 2834, 2834, 0, 0))
        f.write(pal.tobytes())
        f.write(data.tobytes())


def bmp24(path, rgb):
    h, w_, _ = rgb.shape
    rowsz = (w_ * 3 + 3) // 4 * 4
    data = np.zeros((h, rowsz), np.uint8)
    data[:, : w_ * 3] = rgb[::-1, :, ::-1].reshape(h, w_ * 3)
    with open(path, "wb") as f:
        f.write(b"BM" + struct.pack("<IHHI", 54 + data.size, 0, 0, 54))
        f.write(struct.pack("<IiiHHIIiiII", 40, w_, h, 1, 24, 0, data.size, 2834, 2834, 0, 0))
        f.write(data.tobytes())


def dds_argb(path, rgba):
    """Uncompressed A8R8G8B8 DDS without mipmaps."""
    h, w_, _ = rgba.shape
    hdr = struct.pack("<4s7I", b"DDS ", 124, 0x1 | 0x2 | 0x4 | 0x8 | 0x1000 | 0x20000, h, w_, w_ * 4, 0, 1)
    hdr += b"\x00" * 44
    hdr += struct.pack("<2I4s5I", 32, 0x41, b"\x00\x00\x00\x00", 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    hdr += struct.pack("<5I", 0x1000, 0, 0, 0, 0)
    assert len(hdr) == 128
    bgra = np.ascontiguousarray(rgba[:, :, [2, 1, 0, 3]])
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(bgra.tobytes())


def dds_dxt1(path, rgb):
    """DXT1 (BC1) DDS without mipmaps, the format the base game uses for the water colour maps."""
    h, w_, _ = rgb.shape
    assert h % 4 == 0 and w_ % 4 == 0
    blk = rgb.reshape(h // 4, 4, w_ // 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(h // 4, w_ // 4, 16, 3).astype(np.int32)
    cmax = blk.max(axis=2)
    cmin = blk.min(axis=2)

    def to565(c):
        return ((c[..., 0] >> 3) << 11) | ((c[..., 1] >> 2) << 5) | (c[..., 2] >> 3)

    def from565(v):
        r = (v >> 11) & 31
        g = (v >> 5) & 63
        b = v & 31
        return np.stack([(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)], -1)
    c0 = to565(cmax)
    c1 = to565(cmin)
    same = c0 == c1
    p0 = from565(c0).astype(np.float64)
    p1 = from565(c1).astype(np.float64)
    pal = np.stack([p0, p1, (2 * p0 + p1) / 3.0, (p0 + 2 * p1) / 3.0], axis=2)          # (bh, bw, 4, 3)
    d = ((blk[:, :, :, None, :] - pal[:, :, None, :, :]) ** 2).sum(-1)                  # (bh, bw, 16, 4)
    idx = d.argmin(-1).astype(np.uint32)
    idx[same] = 0
    bits = np.zeros(idx.shape[:2], np.uint32)
    for i in range(16):
        bits |= idx[:, :, i] << np.uint32(2 * i)
    out = np.zeros((h // 4, w_ // 4), dtype=[("c0", "<u2"), ("c1", "<u2"), ("bits", "<u4")])
    out["c0"] = c0
    out["c1"] = c1
    out["bits"] = bits
    linear = out.size * 8
    hdr = struct.pack("<4s7I", b"DDS ", 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000, h, w_, linear, 0, 0)
    hdr += b"\x00" * 44
    hdr += struct.pack("<2I4s5I", 32, 0x4, b"DXT1", 0, 0, 0, 0, 0)
    hdr += struct.pack("<5I", 0x1000, 0, 0, 0, 0)
    assert len(hdr) == 128
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(out.tobytes())


def tga32(path, rgba):
    h, w_, _ = rgba.shape
    hdr = bytes([0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0, w_ & 255, w_ >> 8, h & 255, h >> 8, 32, 8])
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(np.ascontiguousarray(rgba[::-1, :, [2, 1, 0, 3]]).tobytes())


def half(a):
    return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, *a.shape[2:]).mean(axis=(1, 3))


def main():
    Wd = np.load(cpath("world.npz"))
    prov, land, sea, lake, wall = Wd["prov"], Wd["land"], Wd["sea"], Wd["lake"], Wd["wall"]
    elev, terr, riv = Wd["elev"], Wd["terr"], Wd["riv"]
    wj = json.load(open(cpath("world.json")))
    P = wj["provinces"]
    sc = json.load(open(cpath("scenario.json")))
    hm = np.load(cpath("heightmap.npy"))
    hmf = np.load(cpath("heightmap_f.npy")).astype(np.float64)
    M = os.path.join(MOD, "map")
    os.makedirs(os.path.join(M, "terrain"), exist_ok=True)
    yy, xx = np.mgrid[0:H, 0:W]
    lon, lat = xy2ll(xx + 0.5, yy + 0.5)
    solid = hm > SEA_LEVEL

    # ---- provinces.bmp ----------------------------------------------------------------------------------
    lut = np.zeros((len(P) + 1, 3), np.uint8)
    for p in P:
        lut[p["id"]] = p["rgb"]
    bmp24(os.path.join(M, "provinces.bmp"), lut[prov])

    # ---- heightmap.bmp -----------------------------------------------------------------------------------
    grey = np.stack([np.arange(256)] * 3, 1)
    bmp8(os.path.join(M, "heightmap.bmp"), hm, grey)

    # ---- terrain.bmp -------------------------------------------------------------------------------------
    # every solid pixel needs a class: walls and lake shores take the nearest land class
    t = terr.copy()
    need = solid & (t == 0)
    if need.any():
        idx = ndi.distance_transform_edt(t == 0, return_distances=False, return_indices=True)
        t[need] = t[idx[0], idx[1]][need]
    tidx = np.full((H, W), 15, np.uint8)
    tidx[t == T_PLAINS] = 0
    tidx[t == T_FARM] = 5
    tidx[t == T_FOREST] = 4
    tidx[t == T_HILLS] = 17
    tidx[(t == T_MOUNTAIN)] = 20
    tidx[(t == T_MOUNTAIN) & (elev > 1900)] = 6
    tidx[t == T_JUNGLE] = 21
    tidx[t == T_MARSH] = 9
    tidx[t == T_URBAN] = 13
    tidx[~solid] = 15
    bmp8(os.path.join(M, "terrain.bmp"), tidx, PAL["terrain"])

    # ---- rivers.bmp ----------------------------------------------------------------------------------------
    ridx = np.where(solid, 255, 254).astype(np.uint8)
    rm = riv < 12
    ridx[rm] = riv[rm]
    bmp8(os.path.join(M, "rivers.bmp"), ridx, PAL["rivers"])

    # ---- cities.bmp: no decorative city meshes yet (all background) ----------------------------------------------
    bmp8(os.path.join(M, "cities.bmp"), np.full((H, W), 15, np.uint8), PAL["terrain"])

    # ---- trees.bmp --------------------------------------------------------------------------------------------
    tw, th = int(round(W * 75 / 256)), int(round(H * 75 / 256))
    ty = ((np.arange(th) + 0.5) * H / th).astype(int)
    tx = ((np.arange(tw) + 0.5) * W / tw).astype(int)
    tt = t[np.ix_(ty, tx)]
    tsolid = solid[np.ix_(ty, tx)] & ~wall[np.ix_(ty, tx)]
    tel = elev[np.ix_(ty, tx)]
    tlat = lat[np.ix_(ty, tx)]
    tdry = Wd["dry"][np.ix_(ty, tx)]
    rng = np.random.default_rng(99)
    n1 = ndi.gaussian_filter(rng.standard_normal((th, tw)), 2.5)
    n1 = (n1 - n1.min()) / (n1.max() - n1.min())
    n2 = rng.random((th, tw))
    noise = 0.55 * n1 + 0.45 * n2
    trees = np.zeros((th, tw), np.uint8)
    wet = tdry < -30
    tropical = (tlat < 23.5) & (tel < 1100)
    jung = tt == T_JUNGLE
    trees[jung & (noise > 0.34)] = 28
    trees[jung & (noise > 0.46)] = 29
    rough = (tt == T_HILLS) | (tt == T_MOUNTAIN)
    trees[rough & tropical & wet & (noise > 0.44)] = 28
    trees[rough & tropical & wet & (noise > 0.60)] = 29
    trees[rough & tropical & ~wet & (noise > 0.56)] = 28
    trees[rough & ~tropical & (noise > 0.52)] = 5
    trees[rough & ~tropical & (noise > 0.66)] = 6
    fo = tt == T_FOREST
    trees[fo & (noise > 0.40)] = 5
    trees[fo & (noise > 0.55)] = 6
    pl = (tt == T_PLAINS) | (tt == T_FARM)
    trees[pl & (tlat < 21) & (n2 > 0.955)] = 2
    trees[(tt == T_MARSH) & (n2 > 0.80)] = 3
    trees[~tsolid] = 0
    # keep river banks and cities clear
    rivt = ndi.maximum_filter(rm.astype(np.uint8), size=3)[np.ix_(ty, tx)] > 0
    trees[rivt | (tt == T_URBAN)] = 0
    bmp8(os.path.join(M, "trees.bmp"), trees, PAL["trees"])
    print("trees.bmp", trees.shape[::-1], "tree pixels:", int((trees > 0).sum()))

    # ---- world_normal.bmp (half resolution) ----------------------------------------------------------------------
    h2 = half(ndi.gaussian_filter(hmf, 0.6))
    gy, gx = np.gradient(h2)
    s99 = np.percentile(np.hypot(gx, gy)[half(solid.astype(float)) > 0.5], 99)
    k = 105.0 / max(s99, 1e-6)
    nrm = np.zeros((H // 2, W // 2, 3), np.uint8)
    nrm[..., 0] = np.clip(128.0 - k * gx, 1, 255)
    nrm[..., 1] = np.clip(128.0 + k * gy, 1, 255)
    nrm[..., 2] = 255
    water2 = half(solid.astype(float)) < 0.5
    nrm[water2] = (128, 128, 255)
    bmp24(os.path.join(M, "world_normal.bmp"), nrm)
    print("normal map scale k =", round(k, 2), " (99th pct slope", round(float(s99), 3), ")")

    # ---- colour map ---------------------------------------------------------------------------------------------
    ne = np.load(DATA + "/NE2_HR_LC_SR_crop.npy").astype(np.float64)       # 94..117E, 28..3N at 60 px/deg
    sx = (lon - 94.0) * 60.0 - 0.5
    sy = (28.0 - lat) * 60.0 - 0.5
    col = np.stack([ndi.map_coordinates(ne[..., c], [sy, sx], order=1, mode="nearest") for c in range(3)], -1) / 255.0
    # Natural Earth is white over water and its coast differs slightly from ours: spread land colours outwards
    ne_land = col.min(axis=-1) < 0.93
    idx = ndi.distance_transform_edt(~ne_land, return_distances=False, return_indices=True)
    col = col[idx[0], idx[1]]
    col = ndi.gaussian_filter(col, (0.6, 0.6, 0))
    # darker and more saturated, closer to the look of the base game's colour map
    col = np.clip(col, 0, 1) ** 1.9
    g = col.mean(axis=-1, keepdims=True)
    col = np.clip(g + (col - g) * 1.55, 0, 1) * 0.74
    # a light tint by terrain class so the terrain reads at a glance
    tint = {T_PLAINS: (0.50, 0.52, 0.26), T_FARM: (0.52, 0.55, 0.26), T_FOREST: (0.22, 0.36, 0.17), T_HILLS: (0.40, 0.40, 0.24), T_MOUNTAIN: (0.36, 0.33, 0.26),
            T_JUNGLE: (0.13, 0.33, 0.13), T_MARSH: (0.24, 0.38, 0.30), T_URBAN: (0.42, 0.40, 0.38)}
    tcol = np.zeros((H, W, 3))
    for kcls, c in tint.items():
        tcol[t == kcls] = c
    tcol = ndi.gaussian_filter(tcol, (4.5, 4.5, 0))
    wgt = ndi.gaussian_filter((t > 0).astype(float), 4.5)[..., None]
    shade = np.clip(col.mean(axis=-1, keepdims=True) / (ndi.gaussian_filter(col.mean(axis=-1), 6.0)[..., None] + 1e-6), 0.55, 1.5)
    col = np.where(wgt > 0.05, col * 0.70 + (tcol / np.maximum(wgt, 0.05)) * shade * 0.30, col)
    # the off-map US base island has no Natural Earth imagery: tropical green, darker on the slopes, a pale beach
    isl = np.load(cpath("us_island.npy"))
    if isl.any():
        lab_i, _ = ndi.label(solid)                       # the whole landmass, including the low ground of the bay
        ids_i = np.unique(lab_i[isl])
        isl = np.isin(lab_i, ids_i[ids_i > 0])
        rng_i = np.random.default_rng(7)
        nz = ndi.gaussian_filter(rng_i.standard_normal((H, W)), 3.0)
        nz = (nz - nz[isl].mean()) / (nz[isl].std() + 1e-9)
        el = np.clip(elev / 600.0, 0, 1)
        green = np.stack([0.16 + 0.05 * el + 0.02 * nz, 0.30 + 0.03 * el + 0.03 * nz, 0.12 + 0.03 * el + 0.015 * nz], -1)
        beach = isl & ~ndi.binary_erosion(isl, iterations=2)
        col[isl] = np.clip(green[isl], 0, 1)
        col[beach] = (0.58, 0.55, 0.40)
    # snow-free tropics: nothing else to do. Sea floor colour, blended in a few pixels off the coast
    d_out = ndi.distance_transform_edt(~solid)
    seabed = np.array([0.17, 0.25, 0.29])
    a = np.clip((d_out - 1.0) / 7.0, 0, 1)[..., None]
    col = col * (1 - a) + seabed * a
    col = np.clip(col, 0, 1)
    # city lights mask in the alpha channel
    lights = np.zeros((H, W))
    for pid, (v, nm) in sc["vps"].items():
        p = P[int(pid) - 1]
        if v >= 3:
            lights[p["py"], p["px"]] += v
    lights = ndi.gaussian_filter(lights, 2.2)
    lights = np.clip(lights / (lights.max() * 0.25 + 1e-9), 0, 1) ** 0.6
    rgba = np.concatenate([col, lights[..., None]], -1)
    cm = np.clip(np.round(half(rgba) * 255), 0, 255).astype(np.uint8)
    dds_argb(os.path.join(M, "terrain", "colormap_rgb_cityemissivemask_a.dds"), cm)

    # ---- water colour maps ---------------------------------------------------------------------------------------
    depth = np.clip(-elev, 0, 6000)
    depth[solid] = 0
    depth = ndi.gaussian_filter(depth, 7.0)
    stops_d = np.array([0, 30, 120, 600, 2000, 5000], float)
    stops_c = np.array([[52, 104, 112], [40, 90, 106], [30, 72, 96], [22, 54, 82], [16, 40, 66], [12, 30, 54]], float)
    wc = np.stack([np.interp(depth, stops_d, stops_c[:, c]) for c in range(3)], -1)
    w0 = half(wc)
    dds_dxt1(os.path.join(M, "terrain", "colormap_water_0.dds"), np.clip(np.round(w0), 0, 255).astype(np.uint8))
    w1 = half(w0)
    dds_dxt1(os.path.join(M, "terrain", "colormap_water_1.dds"), np.clip(np.round(w1), 0, 255).astype(np.uint8))
    w2 = half(w1)
    dds_dxt1(os.path.join(M, "terrain", "colormap_water_2.dds"), np.clip(np.round(w2), 0, 255).astype(np.uint8))

    # ---- flags -------------------------------------------------------------------------------------------------
    S = 8

    def canvas(w_, h_, rgb):
        img = Image.new("RGBA", (w_ * S, h_ * S), rgb + (255,))
        return img, ImageDraw.Draw(img)

    def star(dr, cx, cy, r, rgb, toward=None):
        """Five-pointed star, centre (cx, cy), outer radius r, one point up (or towards a point)."""
        a0 = -np.pi / 2 if toward is None else np.arctan2(toward[1] - cy, toward[0] - cx)
        pts = []
        for k in range(10):
            rr = r if k % 2 == 0 else r * 0.382
            a = a0 + k * np.pi / 5
            pts.append((cx + rr * np.cos(a), cy + rr * np.sin(a)))
        dr.polygon(pts, fill=rgb + (255,))

    def done(img, w_, h_):
        return np.asarray(img.resize((w_, h_), Image.LANCZOS))

    def flag_vin(w_, h_):           # Democratic Republic of Vietnam
        img, dr = canvas(w_, h_, (218, 37, 29))
        star(dr, w_ * S / 2, h_ * S / 2, 0.36 * h_ * S, (255, 222, 0))
        return done(img, w_, h_)

    def flag_rvn(w_, h_):           # Republic / State of Vietnam: yellow, three red stripes
        img, dr = canvas(w_, h_, (255, 205, 0))
        unit = h_ * S / 15.0
        for i in (5, 7, 9):
            dr.rectangle([0, i * unit, w_ * S, (i + 1) * unit - 1], fill=(218, 37, 29, 255))
        return done(img, w_, h_)

    def flag_nlf(w_, h_):           # National Liberation Front: red over blue, yellow star
        img, dr = canvas(w_, h_, (218, 37, 29))
        dr.rectangle([0, h_ * S / 2, w_ * S, h_ * S], fill=(0, 114, 198, 255))
        star(dr, w_ * S / 2, h_ * S / 2, 0.32 * h_ * S, (255, 222, 0))
        return done(img, w_, h_)

    def flag_ptl(w_, h_):           # Pathet Lao: red, blue, red with a white disc
        img, dr = canvas(w_, h_, (206, 17, 38))
        hh, ww = h_ * S, w_ * S
        dr.rectangle([0, hh / 4, ww, hh - hh / 4], fill=(0, 40, 104, 255))
        r = 0.2 * hh
        dr.ellipse([ww / 2 - r, hh / 2 - r, ww / 2 + r, hh / 2 + r], fill=(255, 255, 255, 255))
        return done(img, w_, h_)

    def flag_prc(w_, h_):           # People's Republic of China
        img, dr = canvas(w_, h_, (222, 41, 16))
        gx, gy = w_ * S / 30.0, h_ * S / 20.0
        big = (5 * gx, 5 * gy)
        star(dr, big[0], big[1], 3 * gy, (255, 222, 0))
        for sx, sy in ((10, 2), (12, 4), (12, 7), (10, 9)):
            star(dr, sx * gx, sy * gy, 1 * gy, (255, 222, 0), toward=big)
        return done(img, w_, h_)
    def angkor(dr, cx, base_y, wd, ht, rgb):
        """Three-towered Angkor Wat silhouette: platform, gallery and three spires (the middle one tallest)."""
        fill = rgb + (255,)
        b_h, g_h = 0.16 * ht, 0.16 * ht
        dr.rectangle([cx - wd / 2, base_y - b_h, cx + wd / 2, base_y], fill=fill)
        dr.rectangle([cx - 0.42 * wd, base_y - b_h - g_h, cx + 0.42 * wd, base_y - b_h], fill=fill)
        y0 = base_y - b_h - g_h
        for tx, th_, tw in ((cx - 0.30 * wd, 0.72 * ht, 0.17 * wd), (cx, ht, 0.22 * wd), (cx + 0.30 * wd, 0.72 * ht, 0.17 * wd)):
            top = base_y - th_
            body = y0 - 0.30 * (y0 - top)
            h_ = body - top
            pts = [(tx - tw / 2, y0), (tx - tw / 2, body), (tx - tw * 0.36, body - 0.30 * h_), (tx - tw * 0.20, body - 0.65 * h_), (tx, top),
                   (tx + tw * 0.20, body - 0.65 * h_), (tx + tw * 0.36, body - 0.30 * h_), (tx + tw / 2, body), (tx + tw / 2, y0)]
            dr.polygon(pts, fill=fill)

    def flag_khr(w_, h_):           # Khmer Rouge: red, yellow three-towered Angkor Wat (the 1976 Democratic Kampuchea flag)
        img, dr = canvas(w_, h_, (218, 37, 29))
        angkor(dr, w_ * S / 2, 0.74 * h_ * S, 0.56 * w_ * S, 0.52 * h_ * S, (255, 222, 0))
        return done(img, w_, h_)

    def flag_khmer_republic(w_, h_):  # Khmer Republic: blue, red canton with a white Angkor Wat, three white stars in the fly
        img, dr = canvas(w_, h_, (0, 46, 160))
        cw, ch = 0.5 * w_ * S, 0.5 * h_ * S
        dr.rectangle([0, 0, cw, ch], fill=(204, 0, 0, 255))
        angkor(dr, cw / 2, 0.86 * ch, 0.72 * cw, 0.72 * ch, (255, 255, 255))
        for fx in (0.625, 0.75, 0.875):
            star(dr, fx * w_ * S, 0.25 * h_ * S, 0.085 * h_ * S, (255, 255, 255))
        return done(img, w_, h_)
    FLAGS = {"VIN": flag_vin, "RVN": flag_rvn, "RVN_SOV": flag_rvn, "NLF": flag_nlf, "PTL": flag_ptl, "PRC": flag_prc,
             "KHR": flag_khr, "CAM_KHR": flag_khmer_republic}
    for tag, fn in FLAGS.items():
        for sub, (fw, fh) in (("", (82, 52)), ("medium", (41, 26)), ("small", (10, 7))):
            d = os.path.join(MOD, "gfx", "flags", sub)
            os.makedirs(d, exist_ok=True)
            img = fn(fw, fh)
            for suffix in ("", "_communism", "_democratic", "_fascism", "_neutrality"):
                tga32(os.path.join(d, f"{tag}{suffix}.tga"), img)
        Image.fromarray(fn(164, 104)).save(cpath(f"dbg_flag_{tag}.png"))

    # previews of the graphics
    Image.fromarray(cm[..., :3]).save(cpath("dbg_colormap.png"))
    Image.fromarray(np.clip(w0[..., :3], 0, 255).astype(np.uint8)).save(cpath("dbg_water.png"))
    comp = cm[..., :3].astype(float)
    wv = np.clip(w0[..., :3], 0, 255)
    sm = half(solid.astype(float))[..., None]
    Image.fromarray(np.clip(comp * sm + wv * (1 - sm), 0, 255).astype(np.uint8)).save(cpath("dbg_map_look.png"))
    lookim = Image.fromarray(np.clip(comp * sm + wv * (1 - sm), 0, 255).astype(np.uint8))
    th = lookim.resize((448, 512), Image.LANCZOS)
    canvas = Image.new("RGB", (512, 512), (14, 30, 48))
    canvas.paste(th, (32, 0))
    canvas.save(os.path.join(MOD, "thumbnail.png"))
    print("graphics written")


if __name__ == "__main__":
    main()
