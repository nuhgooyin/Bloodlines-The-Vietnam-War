"""Stage 11: preview images of the finished map (political, terrain, in-game look)."""
import os
import json
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont
from cfg import *

OUT = os.path.join(BUILD, "previews")


def font(sz, bold=False):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def edges(lab):
    e = np.zeros(lab.shape, bool)
    e[:, 1:] |= lab[:, 1:] != lab[:, :-1]
    e[1:, :] |= lab[1:, :] != lab[:-1, :]
    return e


def main():
    os.makedirs(OUT, exist_ok=True)
    Wd = np.load(cpath("world.npz"))
    prov, land, sea, lake, wall, riv = Wd["prov"], Wd["land"], Wd["sea"], Wd["lake"], Wd["wall"], Wd["riv"]
    wj = json.load(open(cpath("world.json")))
    P = wj["provinces"]
    sc = json.load(open(cpath("scenario.json")))
    states = sc["states"]
    TAGS = sc["tags"]
    N = len(P)
    S = 2                                           # supersample for crisp borders
    st_lut = np.zeros(N + 1, np.int32)
    for p in P:
        st_lut[p["id"]] = p["state"] if p["type"] == "land" else 0
    st = st_lut[prov]

    def up(a):
        return np.repeat(np.repeat(a, S, axis=0), S, axis=1)
    provU, stU = up(prov), up(st)
    landU, lakeU, wallU = up(land), up(lake & ~wall), up(wall)
    pe = edges(provU)
    se = ndi.binary_dilation(edges(stU), iterations=1)
    rivU = up(riv)

    # ---------- political, one map per start date ------------------------------------------------------------
    from scen_data import DATES, D54
    oobj = json.load(open(cpath("oob.json")))
    f_small, f_mid, f_big, f_title = font(15), font(19, True), font(30, True), font(44, True)
    tag_list = list(TAGS)
    tag_idx = {t: i + 1 for i, t in enumerate(tag_list)}
    rng = np.random.default_rng(5)
    jitter = {s["id"]: rng.integers(-9, 10) for s in states}
    seaU = ~landU
    big = (rivU >= 7) & (rivU < 12)
    small = (rivU >= 3) & (rivU < 7)
    yyU, xxU = np.mgrid[0:H * S, 0:W * S]
    hatch = ((xxU + yyU) % 10) < 4
    sheet = []
    for d in DATES:
        own_lut = np.zeros(len(states) + 1, np.int32)
        ctl_lut = np.zeros(len(states) + 1, np.int32)
        col = np.zeros((len(states) + 1, 3), np.float64)
        for s in states:
            o = s["owners"][d]
            c = s["controllers"].get(d, o)
            own_lut[s["id"]] = tag_idx.get(o, 0) if o else 0
            ctl_lut[s["id"]] = tag_idx.get(c, 0) if c else 0
            if o:
                base = np.array(TAGS[o]["color"], float) * 0.72 + 255 * 0.28
                col[s["id"]] = np.clip(base + jitter[s["id"]], 0, 255)
            else:
                col[s["id"]] = (150, 150, 146)
        ownU = own_lut[stU]
        ctlU = ctl_lut[stU]
        img = col[stU]
        # Viet Cong base areas: provinces held inside South Vietnamese states
        pk_lut = np.zeros(len(P) + 1, bool)
        for pk in sc.get("pockets", {}).values():
            if d in pk["dates"]:
                pk_lut[pk["provinces"]] = True
        pocketU = pk_lut[provU] & landU
        ctlU = np.where(pocketU, tag_idx["NLF"], ctlU)
        occ = (ctlU != ownU) & (ctlU > 0) & landU
        if occ.any():
            ccol = np.zeros((len(tag_list) + 1, 3))
            for t, i in tag_idx.items():
                ccol[i] = np.array(TAGS[t]["color"], float) * 0.85
            m = occ & hatch
            img[m] = ccol[ctlU[m]]
        img[seaU] = (196, 214, 228)
        img[lakeU] = (150, 185, 215)
        img[pe & landU] = img[pe & landU] * 0.86
        img[pe & seaU & ~wallU] = (176, 197, 214)
        img[small & landU] = img[small & landU] * 0.45 + np.array([60, 110, 190]) * 0.55
        img[ndi.binary_dilation(big, iterations=1) & landU] = (40, 90, 180)
        img[se & landU] = img[se & landU] * 0.52
        pe_pk = ndi.binary_dilation(edges(pocketU.astype(np.int32)), iterations=1) & landU
        img[pe_pk] = np.array(TAGS["NLF"]["color"], float) * 0.6
        ce_d = ndi.binary_dilation(edges(ownU), iterations=2)
        if d == D54:
            ce = ce_d
        img[ce_d & landU] = (25, 25, 25)
        img[wallU] = (120, 120, 120)
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        dr = ImageDraw.Draw(im)
        busy = []
        for pid, (v, nm) in sc["vps"].items():
            p = P[int(pid) - 1]
            x, y = p["px"] * S + S // 2, p["py"] * S + S // 2
            r = 3 if v < 5 else 5 if v < 15 else 7
            x1 = x + r + 3 + dr.textlength(nm, font=f_mid if v >= 15 else f_small) if v >= 5 else x + r
            busy.append((x - r - 2, y - 12, x1 + 2, y + 12))
        for tag, t in TAGS.items():
            m_all = ownU[::S, ::S] == tag_idx[tag]
            area = int(m_all.sum())
            if area < 900:
                continue
            txt = ("State of Vietnam" if (tag == "RVN" and d == D54) else t["name"]).upper()
            fnt = f_big if area > 4000 else f_mid
            tw, th = dr.textlength(txt, font=fnt), (34 if fnt is f_big else 22)
            lab, _ = ndi.label(m_all)
            cnt = np.bincount(lab.ravel())
            cnt[0] = 0
            m = lab == cnt.argmax()
            dt = ndi.distance_transform_edt(m)
            ii = ndi.uniform_filter(m.astype(np.float32), size=(int(th / S) + 2, int(tw / S) + 2), mode="constant")
            yy, xx = np.nonzero(m)
            gx, gy, size = xx.mean(), yy.mean(), float(np.sqrt(m.sum()))
            dmax = float(dt.max())
            best, anchor = -1e9, None
            for y0 in range(4, H - 4, 5):
                for x0 in range(4, W - 4, 5):
                    if not m[y0, x0]:
                        continue
                    bx0, by0, bx1, by1 = x0 * S - tw / 2, y0 * S - th / 2, x0 * S + tw / 2, y0 * S + th / 2
                    if bx0 < 30 or bx1 > W * S - 30 or by0 < 30 or by1 > H * S - 30:
                        continue
                    hit = sum(1 for (a0, b0, a1, b1) in busy if bx0 < a1 and bx1 > a0 and by0 < b1 and by1 > b0)
                    off = float(np.hypot(x0 - gx, y0 - gy)) / size
                    score = 120.0 * ii[y0, x0] + 45.0 * dt[y0, x0] / dmax - 70.0 * off - 400.0 * hit
                    if score > best:
                        best, anchor = score, (x0, y0)
            if anchor is None:
                continue
            cx, cy = anchor
            dr.text((cx * S - tw / 2, cy * S - th / 2), txt, font=fnt, fill=(20, 20, 20), stroke_width=3, stroke_fill=(255, 255, 255))
        for pid, (v, nm) in sc["vps"].items():
            p = P[int(pid) - 1]
            x, y = p["px"] * S + S // 2, p["py"] * S + S // 2
            r = 3 if v < 5 else 5 if v < 15 else 7
            dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255), outline=(0, 0, 0), width=2)
            if v >= 5:
                f = f_mid if v >= 15 else f_small
                tx = x + r + 3
                if tx + dr.textlength(nm, font=f) > W * S - 8:
                    tx = x - r - 4 - dr.textlength(nm, font=f)
                dr.text((tx, y - 9), nm, font=f, fill=(0, 0, 0), stroke_width=2, stroke_fill=(255, 255, 255))
        # divisions: one small box per division, in the colour of its country
        per = {}
        for tag, dd, nm, tn, pid, kind in oobj["placements"]:
            if dd != d or kind == "founding":
                continue
            per.setdefault(pid, []).append(tag)
        for pid, tl in per.items():
            p = P[pid - 1]
            x, y = p["px"] * S + S // 2, p["py"] * S + S // 2 + 14
            for k, tag in enumerate(tl):
                x0 = x - 7 * len(tl) + 14 * k
                c = tuple(int(v) for v in TAGS[tag]["color"])
                dr.rectangle([x0, y - 5, x0 + 12, y + 5], fill=c, outline=(0, 0, 0), width=2)
                dr.line([x0, y - 5, x0 + 12, y + 5], fill=(0, 0, 0), width=1)
                dr.line([x0, y + 5, x0 + 12, y - 5], fill=(0, 0, 0), width=1)
        title = {"1954.7.22": "22 July 1954", "1963.10.1": "1 October 1963", "1968.1.1": "1 January 1968"}[d]
        dr.rectangle([24, 24, 60 + dr.textlength(title, font=f_title), 92], fill=(255, 255, 255), outline=(0, 0, 0), width=3)
        dr.text((42, 34), title, font=f_title, fill=(0, 0, 0))
        im = im.resize((W * S * 3 // 4, H * S * 3 // 4), Image.LANCZOS)
        yr = d[:4]
        im.save(os.path.join(OUT, f"preview_political_{yr}.png"), optimize=True)
        sheet.append(im)
    # side by side, for a quick look
    tw_, th_ = 1000, int(1000 * H / W)
    cs = Image.new("RGB", (3 * tw_ + 40, th_ + 20), (255, 255, 255))
    for i, im in enumerate(sheet):
        cs.paste(im.resize((tw_, th_), Image.LANCZOS), (10 + i * (tw_ + 10), 10))
    cs.save(os.path.join(OUT, "preview_three_scenarios.png"), optimize=True)

    # ---------- terrain -----------------------------------------------------------------------------------
    colr = {"plains": (205, 214, 134), "forest": (92, 150, 86), "hills": (186, 158, 104), "mountain": (128, 108, 96), "jungle": (38, 122, 66),
            "marsh": (104, 170, 176), "urban": (214, 66, 66), "ocean": (196, 214, 228), "lakes": (150, 185, 215)}
    lut = np.zeros((N + 1, 3), np.float64)
    for p in P:
        lut[p["id"]] = colr[p["terrain"]]
    img = lut[provU]
    img[pe & landU] = img[pe & landU] * 0.84
    img[pe & seaU & ~wallU] = (176, 197, 214)
    img[small & landU] = (70, 120, 200)
    img[ndi.binary_dilation(big, iterations=1) & landU] = (40, 90, 180)
    img[se & landU] = img[se & landU] * 0.6
    img[ce & landU] = (25, 25, 25)
    img[wallU] = (120, 120, 120)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    x0, y0 = 30, H * S - 330
    d.rectangle([x0 - 12, y0 - 12, x0 + 250, y0 + 300], fill=(255, 255, 255), outline=(0, 0, 0), width=2)
    for i, (k, c) in enumerate([(k, c) for k, c in colr.items() if k not in ("ocean", "lakes")]):
        d.rectangle([x0, y0 + i * 40, x0 + 44, y0 + i * 40 + 28], fill=c, outline=(0, 0, 0))
        d.text((x0 + 58, y0 + i * 40 + 1), k, font=font(24), fill=(0, 0, 0))
    im = im.resize((W * S * 3 // 4, H * S * 3 // 4), Image.LANCZOS)
    im.save(os.path.join(OUT, "preview_terrain.png"), optimize=True)

    # ---------- in-game look (colour map + water colour) ------------------------------------------------------
    look = Image.open(cpath("dbg_map_look.png")).resize((W, H), Image.BICUBIC)
    look.save(os.path.join(OUT, "preview_colourmap.png"), optimize=True)

    # ---------- contact sheet for a quick look ------------------------------------------------------------------
    print("previews written to", OUT)


if __name__ == "__main__":
    main()
