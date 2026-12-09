#!/usr/bin/env python3
"""Leader and general portraits for Bloodlines: The Vietnam War (Hearts of Iron IV).

Put one picture per person in the "portraits" folder next to this script (tools/portraits), named after the person
("Ho Chi Minh.jpg") or after the character key ("VIN_ho_chi_minh.png"). WHO_NEEDS_A_PICTURE.txt in that folder
lists everyone. Extra words or a year in the name are fine ("Ho_Chi_Minh_1946.jpg"); jpg, png, webp, bmp, tif, dds and
tga all work, at any size. Then run

    python add_portraits.py

or double-click this file. Each picture is cropped to the game's two portrait sizes (156 x 210 for the leader and
general screens, 65 x 67 for advisor slots), given a sepia tone and a soft vignette so that pictures from different
sources match, and saved in the mod as gfx/leaders/indochina/<key>.png and gfx/advisors/indochina/<key>.png.
common/characters/indochina_characters.txt is then rewritten to point at them. Everyone without a picture keeps the
silhouette. A picture that is already a game portrait (156 x 210, or a multiple of it, as in other Hearts of Iron IV
mods) is used as it is: scaled, cut around the head for the small size, no toning or frame (--restyle tones it too).
Run it again whenever you add or change a picture, and after installing a new version of the mod.

    python add_portraits.py [mod folder] [pictures folder] [--colour] [--no-placeholders] [--list]

  --colour            keep the pictures' colours instead of the sepia tone
  --no-placeholders   leave people without a picture to the game's generic portraits instead of the silhouette
  --list              only list who needs a picture
  --restyle           tone and frame game portraits too

Needs Python 3 and Pillow (python -m pip install pillow). The mod's build scripts use this same file.
"""
import argparse
import os
import re
import sys
import unicodedata

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageOps
except ImportError:                                     # reported by main()
    Image = None

LARGE = (156, 210)                  # leader and general screens
SMALL = (65, 67)                    # advisor slots, officer corps, division commanders
LARGE_DIR = "gfx/leaders/indochina"
SMALL_DIR = "gfx/advisors/indochina"
PLACEHOLDER = {"civilian": "unknown_civilian", "army": "unknown_army"}
EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif", ".dds", ".tga")
CHAR_FILE = os.path.join("common", "characters", "indochina_characters.txt")
MOD_FOLDER = "bloodlinesthevietnamwar"        # the mod folder next to this script, if the script is not inside the mod
TITLE = "Bloodlines: The Vietnam War"
PICTURES = "portraits"    # the pictures folder next to this script
LOC_FILE = os.path.join("localisation", "english", "replace", "indochina_map_l_english.yml")
ROLE = {"country_leader": "leader", "field_marshal": "field marshal", "corps_commander": "general"}
WORK = 4                            # pictures are prepared at 4x the large size, then scaled down
HEAD = (0.14, 0.12, 0.86)          # the small portrait: x from, y from, x to, as fractions of the large one
SEPIA = dict(black=(26, 20, 14), mid=(146, 120, 88), white=(244, 230, 202))


def _lanczos():
    return getattr(Image, "Resampling", Image).LANCZOS


def norm(s):
    s = s.replace("Đ", "D").replace("đ", "d")             # Vietnamese D with stroke has no decomposition
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", s.lower())


# ---- pictures -----------------------------------------------------------------------------------------------------

def finish(img):
    """Soft vignette and a thin dark frame, the same for photos and silhouettes."""
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).ellipse([-0.25 * w, -0.12 * h, 1.25 * w, 1.25 * h], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(0.115 * w))
    dark = Image.new("RGB", (w, h), (24, 20, 16))
    img = Image.composite(img, Image.blend(img, dark, 0.55), mask)
    ImageDraw.Draw(img).rectangle([0, 0, w - 1, h - 1], outline=(30, 26, 22), width=2 if w > 100 else 1)
    return img


def two_sizes(work):
    """A picture at WORK x the large size -> (large, small) portraits."""
    W, H = work.size
    large = finish(work.resize(LARGE, _lanczos()))
    x0, y0, x1 = HEAD[0] * W, HEAD[1] * H, HEAD[2] * W
    y1 = y0 + (x1 - x0) * SMALL[1] / SMALL[0]
    small = finish(work.crop((int(x0), int(y0), int(x1), int(y1))).resize(SMALL, _lanczos()))
    return large, small


def prepare(path, colour=False):
    """A picture file -> the portrait at WORK x the large size: cropped to shape (keeping the middle across and the
    top, where heads are), contrast stretched and, unless colour, toned sepia."""
    img = ImageOps.exif_transpose(Image.open(path))
    if img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info):
        img = img.convert("RGBA")                       # a cut-out: put it on a plain backdrop
        img = Image.alpha_composite(Image.new("RGBA", img.size, (118, 102, 82, 255)), img)
    img = img.convert("RGB")
    W, H = LARGE[0] * WORK, LARGE[1] * WORK
    w, h = img.size
    if w / h > W / H:                                   # too wide: keep the middle
        nw = max(1, int(round(h * W / H)))
        x = (w - nw) // 2
        img = img.crop((x, 0, x + nw, h))
    else:                                               # too tall: keep the top
        nh = max(1, int(round(w * H / W)))
        top = min(int(round(h * 0.04)), h - nh)
        img = img.crop((0, top, w, top + nh))
    img = ImageOps.autocontrast(img.resize((W, H), _lanczos()), cutoff=1)
    if not colour:
        img = ImageOps.colorize(ImageOps.grayscale(img), **SEPIA)
    return img


def game_portrait(path):
    """A picture already made as a game portrait (156 x 210, or a multiple of it): used as it is."""
    try:
        w, h = Image.open(path).size
    except Exception:  # noqa: BLE001 - unreadable files are reported by apply
        return False
    return abs(w * LARGE[1] - h * LARGE[0]) <= 0.02 * max(w, h) * LARGE[0] and w >= LARGE[0]


def as_is(path):
    """(large, small) from a game portrait: scaled, the small one cut around the head, no toning or frame."""
    img = Image.open(path)
    img = img.convert("RGBA") if img.mode in ("RGBA", "LA", "PA", "P") else img.convert("RGB")
    large = img.resize(LARGE, _lanczos())
    x0, y0, x1 = HEAD[0] * LARGE[0], HEAD[1] * LARGE[1], HEAD[2] * LARGE[0]
    y1 = y0 + (x1 - x0) * SMALL[1] / SMALL[0]
    small = large.crop((int(x0), int(y0), int(round(x1)), int(round(y1)))).resize(SMALL, _lanczos())
    return large, small


def placeholder(kind):
    """A neutral head-and-shoulders silhouette, nobody in particular: with a collar and tie for politicians
    ("civilian"), with a peaked cap for generals ("army")."""
    W, H = LARGE[0] * WORK, LARGE[1] * WORK             # 624 x 840
    img = Image.new("RGB", (W, H))
    dr = ImageDraw.Draw(img)
    for y in range(H):                                  # backdrop, lighter at the top
        t = y / H
        dr.line([(0, y), (W, y)], fill=(int(132 - 56 * t), int(116 - 50 * t), int(96 - 43 * t)))
    sil, edge = (38, 32, 26), (76, 66, 54)
    cx = W / 2

    def sym(pts):                                       # left half -> closed outline, mirrored
        return [(cx - x, y) for x, y in pts] + [(cx + x, y) for x, y in reversed(pts)]
    dr.polygon(sym([(58, 400), (62, 530), (72, 558), (150, 580), (220, 598), (262, 614), (292, 634), (314, 660), (330, 698),
                    (342, 760), (350, 850)]), fill=sil)                                     # neck and shoulders
    dr.ellipse([cx - 120, 172, cx + 120, 482], fill=sil)                                   # head
    if kind == "army":
        dr.ellipse([cx - 166, 112, cx + 166, 232], fill=sil)                               # crown of the cap
        dr.polygon([(cx - 166, 172), (cx + 166, 172), (cx + 124, 270), (cx - 124, 270)], fill=sil)
        dr.chord([cx - 144, 232, cx + 144, 316], 0, 180, fill=sil)                         # visor
        dr.arc([cx - 144, 232, cx + 144, 316], 0, 180, fill=edge, width=7)
        dr.line([(cx - 124, 270), (cx + 124, 270)], fill=edge, width=5)
        dr.ellipse([cx - 17, 196, cx + 17, 232], fill=(150, 128, 92))                      # cap badge
        for s in (-1, 1):                                                                  # shoulder boards
            dr.polygon([(cx + s * 120, 586), (cx + s * 262, 616), (cx + s * 258, 646), (cx + s * 116, 614)], fill=edge)
        dr.polygon([(cx - 70, 556), (cx, 600), (cx + 70, 556), (cx + 70, 566), (cx, 612), (cx - 70, 566)], fill=edge)   # collar
    else:
        dr.polygon([(cx - 68, 552), (cx, 660), (cx + 68, 552)], fill=(156, 142, 120))      # shirt collar
        dr.polygon([(cx - 16, 596), (cx + 16, 596), (cx + 12, 790), (cx - 12, 790)], fill=sil)   # tie
        for s in (-1, 1):                                                                  # lapels
            dr.line([(cx + s * 70, 556), (cx + s * 132, 800)], fill=edge, width=6)
    return img.filter(ImageFilter.GaussianBlur(2))


# ---- the mod's files ----------------------------------------------------------------------------------------------

def read_characters(mod):
    """[(key, roles)] in file order."""
    text = open(os.path.join(mod, CHAR_FILE), encoding="utf-8").read().replace("\r\n", "\n")
    out = []
    for m in re.finditer(r"^\t(\w+) = \{[ \t]*$", text, flags=re.M):
        end = text.find("\n\t}", m.end())
        body = text[m.end():end]
        out.append((m.group(1), [r for r in ROLE if re.search(r"\b" + r + r"\s*=", body)]))
    return out


def read_names(mod):
    """Localised names: characters and country tags."""
    path = os.path.join(mod, LOC_FILE)
    if not os.path.exists(path):
        return {}
    return dict(re.findall(r'^ (\w+):\d* "([^"]*)"', open(path, encoding="utf-8-sig").read(), flags=re.M))


def who_text(mod):
    names = read_names(mod)
    rows = [("Name", "Key", "Country", "Role")]
    for k, roles in read_characters(mod):
        rows.append((names.get(k, k), k, names.get(k.split("_")[0], k.split("_")[0]), ", ".join(ROLE[r] for r in roles)))
    wid = [max(len(r[i]) for r in rows) for i in range(3)]
    lines = [f"Portraits for {TITLE}", "",
             "Put one picture per person in this folder, named after the person or the key below",
             '("Ho Chi Minh.jpg" or "VIN_ho_chi_minh.png"), then run add_portraits.py, which sits next to',
             "this folder. Run it again after installing a new version of the mod.", ""]
    for r in rows:
        lines.append("  ".join(r[i].ljust(wid[i]) for i in range(3)) + "  " + r[3])
    return "\n".join(lines) + "\n"


def match_pictures(folder, keys, names):
    """({key: picture}, [notes on pictures not used]). A file matches a person by key or name: exactly, then with
    digits removed, then by containing the name (if only one name fits)."""
    found, notes = {}, []
    if not folder or not os.path.isdir(folder):
        return found, notes
    exact = {}
    for k in keys:
        exact[norm(k)] = k
        if names.get(k):
            exact.setdefault(norm(names[k]), k)
    longnames = [(norm(names[k]), k) for k in keys if names.get(k) and len(norm(names[k])) >= 5]
    cands = {}
    for fn in sorted(os.listdir(folder)):
        stem, ext = os.path.splitext(fn)
        if ext.lower() not in EXTS or not os.path.isfile(os.path.join(folder, fn)):
            continue
        n = norm(stem)
        hit = None
        if n in exact:
            hit = (0, exact[n])
        elif re.sub(r"\d+", "", n) in exact:
            hit = (1, exact[re.sub(r"\d+", "", n)])
        else:
            inside = {k for nm, k in longnames if nm in n}
            if len(inside) == 1:
                hit = (2, inside.pop())
            elif len(inside) > 1:
                notes.append(f"{fn}: fits more than one name ({', '.join(sorted(names[k] for k in inside))})")
                continue
        if hit is None:
            notes.append(f"{fn}: matches nobody")
        else:
            cands.setdefault(hit[1], []).append((hit[0], fn))
    for k, lst in cands.items():
        lst.sort()
        found[k] = os.path.join(folder, lst[0][1])
        for _, fn in lst[1:]:
            notes.append(f"{fn}: not used, {names.get(k, k)} already has {lst[0][1]}")
    return found, notes


def portrait_lines(civilian, army, indent="\t\t"):
    out = [indent + "portraits = {"]
    for role, stem in (("civilian", civilian), ("army", army)):
        out += [f"{indent}\t{role} = {{", f'{indent}\t\tlarge = "{LARGE_DIR}/{stem}.png"', f'{indent}\t\tsmall = "{SMALL_DIR}/{stem}.png"',
                indent + "\t}"]
    return out + [indent + "}"]


def strip_portraits(text):
    """Remove every 'portraits = { ... }' block, nested braces included."""
    while True:
        m = re.search(r"\n[ \t]*portraits[ \t]*=[ \t]*\{", text)
        if not m:
            return text
        depth, i = 1, m.end()
        while depth and i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        text = text[:m.start()] + text[i:]


def apply(mod, pictures, colour=False, placeholders=True, quiet=False, restyle=False):
    """Make the portrait files and point the characters at them. Returns ({key: picture}, notes, {key: error})."""
    chars = read_characters(mod)
    keys = [k for k, _ in chars]
    names = read_names(mod)
    found, notes = match_pictures(pictures, keys, names)
    dirs = {}
    for rel in (LARGE_DIR, SMALL_DIR):
        d = os.path.join(mod, *rel.split("/"))
        os.makedirs(d, exist_ok=True)
        for fn in os.listdir(d):                        # these two folders are this script's: clear the last run
            if fn.lower().endswith(".png"):
                os.remove(os.path.join(d, fn))
        dirs[rel] = d
    failed = {}
    for k, src in sorted(found.items()):
        try:
            large, small = as_is(src) if not restyle and game_portrait(src) else two_sizes(prepare(src, colour))
        except Exception as e:                          # unreadable or unsupported file
            failed[k] = f"{os.path.basename(src)}: could not be read as a picture ({e.__class__.__name__})"
            continue
        large.save(os.path.join(dirs[LARGE_DIR], k + ".png"), optimize=True)
        small.save(os.path.join(dirs[SMALL_DIR], k + ".png"), optimize=True)
    for k in failed:
        del found[k]
    if placeholders and len(found) < len(keys):
        for kind, stem in PLACEHOLDER.items():
            large, small = two_sizes(placeholder(kind))
            large.save(os.path.join(dirs[LARGE_DIR], stem + ".png"), optimize=True)
            small.save(os.path.join(dirs[SMALL_DIR], stem + ".png"), optimize=True)

    path = os.path.join(mod, CHAR_FILE)
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    out = []
    for ln in strip_portraits(raw.decode("utf-8").replace("\r\n", "\n")).split("\n"):
        out.append(ln)
        m = re.match(r"^\t\tname = (\w+)[ \t]*$", ln)
        if m and m.group(1) in keys:
            k = m.group(1)
            if k in found:
                out += portrait_lines(k, k)
            elif placeholders:
                out += portrait_lines(PLACEHOLDER["civilian"], PLACEHOLDER["army"])
    text = "\n".join(out)
    open(path, "wb").write((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))

    if not quiet:
        status = {True: "picture", False: "silhouette" if placeholders else "generic"}
        for k, _ in chars:
            print(f"  {status[k in found]:10s}  {names.get(k, k):24s}  {k}")
        if notes or failed:
            print("\nPictures not used:")
            for n in notes:
                print("  " + n)
            for e in failed.values():
                print("  " + e)
        print(f"\n{len(found)} of {len(keys)} people have a picture. Portraits are in\n  {dirs[LARGE_DIR]}\n  {dirs[SMALL_DIR]}")
    return found, notes, failed


def pause():
    """Keep the window open when the script was started by double-clicking it on Windows."""
    if os.name == "nt" and "PROMPT" not in os.environ and sys.stdin and sys.stdin.isatty():
        input("\nPress Enter to close.")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    default_mod = next((d for d in (here, os.path.dirname(here), os.path.join(here, MOD_FOLDER)) if os.path.exists(os.path.join(d, CHAR_FILE))),
                       os.path.join(here, MOD_FOLDER))
    ap = argparse.ArgumentParser(description="Add leader and general portraits to the Indochina map mod.")
    ap.add_argument("mod", nargs="?", default=default_mod, help="the indochina_map mod folder")
    ap.add_argument("pictures", nargs="?", default=next((d for d in (os.path.join(here, PICTURES), os.path.join(here, "portraits")) if os.path.isdir(d)),
                    os.path.join(here, PICTURES)), help="folder with one picture per person")
    ap.add_argument("--colour", "--color", action="store_true", help="keep the pictures' colours instead of a sepia tone")
    ap.add_argument("--no-placeholders", action="store_true", help="leave people without a picture to the game's generic portraits")
    ap.add_argument("--list", action="store_true", help="only list who needs a picture")
    ap.add_argument("--restyle", action="store_true", help="tone and frame even pictures that are already game portraits (156 x 210)")
    a = ap.parse_args()
    if Image is None:
        print("This script needs Pillow. Install it with:\n  python -m pip install pillow")
        pause()
        sys.exit(1)
    if not os.path.exists(os.path.join(a.mod, CHAR_FILE)):
        print(f"No Indochina map mod in {a.mod} (it has no {CHAR_FILE}).\n"
              "Put this script next to the indochina_map folder, or name the mod folder: python add_portraits.py <mod folder>")
        pause()
        sys.exit(1)
    if a.list:
        print(who_text(a.mod))
    elif not os.path.isdir(a.pictures):
        os.makedirs(a.pictures)
        print(f"Made the folder {a.pictures}\nPut one picture per person in it and run this again. Who needs one:\n")
        print(who_text(a.mod))
    else:
        apply(a.mod, a.pictures, colour=a.colour, placeholders=not a.no_placeholders, restyle=a.restyle)
    pause()


if __name__ == "__main__":
    main()
