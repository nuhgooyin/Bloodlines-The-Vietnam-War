#!/usr/bin/env python3
"""Technology calendar for Bloodlines: The Vietnam War (Indochina map) (Hearts of Iron IV): 1945-1975 instead of 1918-1946.

The base game dates its technology tree from 1918 to 1946. This mod starts in 1954, 1963 and 1968, when every one
of those dates is long past, so nothing would ever be "ahead of time". This script reads the technology files of the
game you have installed and writes re-dated copies into the mod. Nothing in the game folder is changed.

    python3 retime_tech.py

finds the game (Steam on macOS, Windows or Linux) and the mod (the bloodlinesthevietnamwar folder this script is in, or in
Documents/Paradox Interactive/Hearts of Iron IV/mod) by itself. On Windows a double-click works. In the mod it changes:

  technologies     each technology's year (start_year: researching it before then costs extra) and the dates the
                   AI uses to time its research, on the calendar below. Names, effects and costs stay the same.
  equipment        the year shown for each model
  technology tree  the year labels down the side of each folder
  research pace    each technology takes 2.5 times the base game's days, and each year ahead of time costs 1/2.5
                   of the base game's penalty: the calendar is 2.5 times longer, so a year of research covers as
                   much of the tree as a year in the base game (--pace 1 keeps the base game's speed)
  starting techs   each country starts each bookmark with the technologies current by then, less a few years for
                   poorer or smaller armies; the insurgents get small arms, support companies and artillery only

    base game  1918  1936  1937  1938  1939  1940  1941  1942  1943  1944  1945  1946
    this mod   1945  1950  1953  1955  1958  1960  1963  1965  1968  1970  1973  1975

Run it again after a game update and after installing a new version of the mod (which comes without the copies).

    python3 retime_tech.py --undo     back to the base game's dates and the mod's own short starting lists
    python3 retime_tech.py --dry-run  show what would change, write nothing
    python3 retime_tech.py --game "<Hearts of Iron IV folder>" --mod "<bloodlinesthevietnamwar folder>"
    python3 retime_tech.py --pace 1   keep the base game's research speed
    python3 retime_tech.py --no-era   keep the mod's own short starting lists

Needs Python 3.8 or later and nothing else. The mod's build scripts use this same file.
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys

SPEC = json.loads(r"""
{
 "mod_name": "bloodlinesthevietnamwar",
 "mod_title": "Bloodlines: The Vietnam War",
 "version": "0.4.4",
 "anchors": [[1918, 1945], [1936, 1950], [1946, 1975]],
 "pace": 2.5,
 "lags": {
  "VIN": {"land": 3, "armor": 8, "air": 8, "naval": 12, "industry": 12, "electronics": 8},
  "RVN": {"land": 3, "armor": 6, "air": 6, "naval": 8, "industry": 12, "electronics": 10},
  "LAO": {"land": 6, "armor": 10, "air": 10, "naval": 12, "industry": 12, "electronics": 12},
  "PTL": {"land": 6, "armor": null, "air": null, "naval": null, "industry": null, "electronics": null},
  "CAM": {"land": 6, "armor": 10, "air": 10, "naval": 12, "industry": 12, "electronics": 12},
  "SIA": {"land": 5, "armor": 8, "air": 8, "naval": 8, "industry": 10, "electronics": 10},
  "PRC": {"land": 2, "armor": 4, "air": 4, "naval": 6, "industry": 6, "electronics": 6},
  "USA": {"land": 0, "armor": 0, "air": 0, "naval": 0, "industry": 0, "electronics": 0},
  "NLF": {"land": 6, "armor": null, "air": null, "naval": null, "industry": null, "electronics": null},
  "KHR": {"land": 6, "armor": null, "air": null, "naval": null, "industry": null, "electronics": null}
 },
 "floor": {
  "VIN": ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "RVN": ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "LAO": ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "PTL": ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "CAM": ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "SIA": ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "PRC": ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "USA": ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery", "motorised_infantry"],
  "NLF": ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "KHR": ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"]
 },
 "exclude": {
  "VIN": [],
  "RVN": [],
  "LAO": [],
  "PTL": ["motoris", "mechanis", "paratroop", "marine", "amphib", "armored_car", "armoured_car"],
  "CAM": [],
  "SIA": [],
  "PRC": [],
  "USA": [],
  "NLF": ["motoris", "mechanis", "paratroop", "marine", "amphib", "armored_car", "armoured_car"],
  "KHR": ["motoris", "mechanis", "paratroop", "marine", "amphib", "armored_car", "armoured_car"]
 },
 "fallback": {
  "VIN 1954": ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "VIN 1963": ["infantry_weapons2", "support_weapons", "interwar_artillery"],
  "VIN 1968": ["improved_infantry_weapons", "artillery1"],
  "RVN 1954": ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "RVN 1963": ["infantry_weapons2", "support_weapons", "interwar_artillery"],
  "RVN 1968": ["improved_infantry_weapons", "artillery1"],
  "LAO 1954": ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "LAO 1963": ["infantry_weapons2", "support_weapons", "interwar_artillery"],
  "LAO 1968": ["improved_infantry_weapons", "artillery1"],
  "PTL 1954": ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "PTL 1963": ["infantry_weapons2", "support_weapons", "interwar_artillery"],
  "PTL 1968": ["improved_infantry_weapons", "artillery1"],
  "CAM 1954": ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "CAM 1963": ["infantry_weapons2", "support_weapons", "interwar_artillery"],
  "CAM 1968": ["improved_infantry_weapons", "artillery1"],
  "SIA 1954": ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "SIA 1963": ["infantry_weapons2", "support_weapons", "interwar_artillery"],
  "SIA 1968": ["improved_infantry_weapons", "artillery1"],
  "PRC 1954": ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "PRC 1963": ["infantry_weapons2", "support_weapons", "interwar_artillery"],
  "PRC 1968": ["improved_infantry_weapons", "artillery1"],
  "USA 1954": ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery", "infantry_weapons2", "support_weapons", "interwar_artillery", "motorised_infantry", "marines", "paratroopers", "tech_field_hospital", "tech_logistics_company"],
  "USA 1963": ["improved_infantry_weapons", "artillery1"],
  "USA 1968": ["artillery2"],
  "NLF 1954": ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "NLF 1963": ["infantry_weapons2", "support_weapons", "interwar_artillery"],
  "NLF 1968": ["improved_infantry_weapons", "artillery1"],
  "KHR 1954": ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"],
  "KHR 1963": ["infantry_weapons2", "support_weapons", "interwar_artillery"],
  "KHR 1968": ["improved_infantry_weapons", "artillery1"]
 }
}
""")  # written by the mod's build

MARK_OPEN = "# >>> IC_ERA_TECHS"
MARK_CLOSE = "# <<< IC_ERA_TECHS"
MANIFEST = "retime_tech_manifest.json"
REPORT = "retime_tech_report.txt"
PACE_FILE = "common/defines/zz_indochina_research_pace.lua"
YEAR_LOC_FILE = "localisation/english/replace/zz_indochina_tech_years_l_english.yml"
GROUPS = ("land", "armor", "air", "naval", "industry", "electronics")
GROUP_NAMES = {"land": "small arms, support, artillery", "armor": "armour", "air": "air", "naval": "naval",
               "industry": "industry", "electronics": "electronics"}


# =============================== the calendar ==================================================================
def to_new_year(y, anchors):
    """A base-game year (fractions allowed) on this mod's calendar: straight lines between the anchors, and the
    nearest line carried on past either end."""
    a = sorted(tuple(p) for p in anchors)
    if y <= a[0][0]:
        (x0, y0), (x1, y1) = a[0], a[1]
    elif y >= a[-1][0]:
        (x0, y0), (x1, y1) = a[-2], a[-1]
    else:
        i = max(k for k in range(len(a) - 1) if a[k][0] <= y)
        (x0, y0), (x1, y1) = a[i], a[i + 1]
    return y0 + (y - x0) * (y1 - y0) / float(x1 - x0)


def new_year(y, anchors):
    """Whole years, halves rounded up (1937 -> 1952.5 -> 1953)."""
    return int(to_new_year(y, anchors) + 0.5)


def new_date(y, m, d, anchors):
    f = to_new_year(y + (m - 1) / 12.0 + (d - 1) / 365.0, anchors)
    year = int(f)
    return year, min(12, int((f - year) * 12 + 1e-9) + 1), 1


def calendar_text(anchors, first=1918, last=1946, indent="    "):
    years = [first] + list(range(1936, last + 1))
    a = indent + "base game  " + "  ".join(str(y) for y in years)
    b = indent + "this mod   " + "  ".join(str(new_year(y, anchors)) for y in years)
    return a + "\n" + b


def in_range(y):
    return 1900 <= y <= 1960


# =============================== reading and writing text files =================================================
def read_text(path):
    with open(path, "rb") as f:
        data = f.read()
    bom = data.startswith(b"\xef\xbb\xbf")
    return data[3:].decode("utf-8", "surrogateescape") if bom else data.decode("utf-8", "surrogateescape"), bom


def write_text(path, text, bom=False):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8", "surrogateescape"))


# =============================== re-dating ======================================================================
START_RE = re.compile(r"(\bstart_year\s*=\s*)(\d{4})\b")
DATE_RE = re.compile(r'(\bdate\s*(?:[<>]=?|=)\s*"?)(\d{4})\.(\d{1,2})\.(\d{1,2})((?:\.\d{1,2})?)\b')
EQUIP_RE = re.compile(r"(\byear\s*=\s*)(\d{4})\b")
GUI_YEAR_RE = re.compile(r'(\b(?:text|buttonText)\s*=\s*)(?:"(\d{4})"|(\d{4})(?=[\s}]))')
GUI_KEY_RE = re.compile(r'\b(?:text|buttonText)\s*=\s*"([A-Za-z_][A-Za-z0-9_.\-]*)"')
LOC_LINE_RE = re.compile(r'^\s*([A-Za-z0-9_.\-]+):\d*\s*"(\d{4})"\s*(?:#.*)?$', re.M)


def redate_tech(text, anchors):
    """start_year and every 'date > 1939.1.1' style condition in a technology file. Returns (text, years, dates)."""
    n = [0, 0]

    def year(m):
        y = int(m.group(2))
        if not in_range(y):
            return m.group(0)
        n[0] += 1
        return m.group(1) + str(new_year(y, anchors))

    def date(m):
        y, mo, d = int(m.group(2)), int(m.group(3)), int(m.group(4))
        if not in_range(y):
            return m.group(0)
        n[1] += 1
        ny, nm, nd = new_date(y, mo, d, anchors)
        return "%s%d.%d.%d%s" % (m.group(1), ny, nm, nd, m.group(5))
    text = START_RE.sub(year, text)
    text = DATE_RE.sub(date, text)
    return text, n[0], n[1]


def redate_equipment(text, anchors):
    n = [0]

    def year(m):
        y = int(m.group(2))
        if not in_range(y):
            return m.group(0)
        n[0] += 1
        return m.group(1) + str(new_year(y, anchors))
    return EQUIP_RE.sub(year, text), n[0]


def redate_gui(text, anchors):
    """Year labels in a technology-tree interface file: text = "1936" (or text = 1936) and nothing else."""
    n = [0]

    def lab(m):
        quoted, bare = m.group(2), m.group(3)
        y = int(quoted or bare)
        if not 1900 <= y <= 1950:
            return m.group(0)
        n[0] += 1
        ny = str(new_year(y, anchors))
        return m.group(1) + ('"%s"' % ny if quoted else ny)
    return GUI_YEAR_RE.sub(lab, text), n[0]


# =============================== a small Paradox-script parser (for the technology graph) =======================
TOKEN_RE = re.compile(r'"(?:[^"\\\n]|\\.)*"|#[^\n]*|[{}]|[<>!]=|==|[=<>]|[^\s{}=<>!"#]+|!')
OPS = {"=", "<", ">", "<=", ">=", "!=", "=="}


def parse(text):
    """A list of (key, op, value); value is a token or a nested list. Bare values have key None."""
    toks = [t for t in TOKEN_RE.findall(text) if not t.startswith("#")]
    pos = [0]

    def block():
        items = []
        while pos[0] < len(toks):
            t = toks[pos[0]]
            if t == "}":
                pos[0] += 1
                return items
            if t == "{":
                pos[0] += 1
                items.append((None, None, block()))
            elif pos[0] + 1 < len(toks) and toks[pos[0] + 1] in OPS:
                key, op = t, toks[pos[0] + 1]
                pos[0] += 2
                if pos[0] < len(toks) and toks[pos[0]] == "{":
                    pos[0] += 1
                    items.append((key, op, block()))
                elif pos[0] < len(toks):
                    items.append((key, op, toks[pos[0]]))
                    pos[0] += 1
            else:
                items.append((None, None, t))
                pos[0] += 1
        return items
    return block()


def dump(items):
    out = []
    for k, op, v in items:
        vs = "{ " + dump(v) + " }" if isinstance(v, list) else v
        out.append(vs if k is None else "%s %s %s" % (k, op, vs))
    return " ".join(out)


def uq(s):
    return s[1:-1] if isinstance(s, str) and len(s) > 1 and s[0] == s[-1] == '"' else s


def folder_group(folder):
    f = (folder or "").lower()
    if "doctrine" in f:
        return "doctrine"
    for g, keys in (("armor", ("armor", "armour", "tank")), ("naval", ("naval", "navy", "ship")), ("air", ("air",)),
                    ("land", ("infantry", "support", "artillery", "land")), ("industry", ("industry", "production")),
                    ("electronics", ("electronic", "engineering", "computing"))):
        if any(k in f for k in keys):
            return g
    return "other"


def always_no(block):
    return any(isinstance(k, str) and k.lower() == "always" and isinstance(v, str) and v.lower() == "no" for k, _, v in block)


def describe(name, body, fname):
    t = dict(name=name, file=fname, year=None, folder=None, leads=[], subs=[], gates=[], skip=None)
    for k, _, v in body:
        k = k.lower() if isinstance(k, str) else k  # script keys are not case-sensitive (the base game writes XOR)
        if k == "start_year" and isinstance(v, str) and v.isdigit():
            t["year"] = int(v)
        elif k == "folder" and isinstance(v, list) and t["folder"] is None:
            nm = [x for kk, _, x in v if isinstance(kk, str) and kk.lower() == "name" and isinstance(x, str)]
            t["folder"] = uq(nm[0]) if nm else None
        elif k == "path" and isinstance(v, list):
            t["leads"] += [uq(x) for kk, _, x in v if isinstance(kk, str) and kk.lower() == "leads_to_tech" and isinstance(x, str)]
        elif k == "xor":
            t["skip"] = t["skip"] or "one of several alternatives (xor)"
        elif k == "doctrine" and isinstance(v, str) and v.lower() == "yes":
            t["skip"] = "doctrine"
        elif k in ("allow", "allow_branch") and isinstance(v, list):
            if always_no(v):
                t["skip"] = t["skip"] or "never researchable (%s = { always = no })" % k
            elif v:
                t["gates"].append(dump(v))
        elif k == "sub_technologies" and isinstance(v, list):
            t["subs"] += [uq(x) for kk, _, x in v if kk is None and isinstance(x, str)]
    t["group"] = folder_group(t["folder"])
    return t


def read_techs(files):
    techs = {}
    for fn in files:
        try:
            items = parse(read_text(fn)[0])
        except RecursionError:
            continue
        for k, _, v in items:
            if isinstance(k, str) and k.lower() == "technologies" and isinstance(v, list):
                for tk, _, tv in v:
                    if tk and not tk.startswith("@") and isinstance(tv, list):
                        techs[tk] = describe(tk, tv, os.path.basename(fn))
    return techs


def era_set(techs, anchors, lags, cutoff, floor, exclude=()):
    """What a country has at a start year: every technology dated no later than (start year - its folder's lag),
    reached from a root or from something it already has (one researched parent is enough, as in the game), that
    is not a doctrine, an alternative (xor), a sub-technology, never researchable, or named like one of exclude.
    A technology without a start year is never ahead of time: it comes as soon as a parent does (a root at once).
    Returns {name: gate set}: the allow / allow_branch conditions (e.g. owning a DLC) under which it is given."""
    parents = {}
    for t in techs.values():
        for c in t["leads"]:
            parents.setdefault(c, []).append(t["name"])
    subs = {c for t in techs.values() for c in t["subs"]}
    have = {n: frozenset() for n in floor if n in techs}
    order = sorted(techs.values(), key=lambda t: (t["year"] or 0, t["name"]))
    changed = True
    while changed:
        changed = False
        for t in order:
            n = t["name"]
            if n in have or t["skip"] or n in subs or any(x in n for x in exclude):
                continue
            lag = lags.get(t["group"])
            if lag is None or (t["year"] is not None and new_year(t["year"], anchors) > cutoff - lag):
                continue
            got = [have[p] for p in parents.get(n, []) if p in have]
            if parents.get(n) and not got:
                continue
            have[n] = (min(got, key=len) if got else frozenset()) | frozenset(t["gates"])
            changed = True
    return have


# =============================== the mod's starting-technology blocks ===========================================
BLOCK_RE = re.compile(r"^([ \t]*)# >>> IC_ERA_TECHS (\w+) (\d{4})[^\n]*\n(.*?)^[ \t]*# <<< IC_ERA_TECHS\b[^\n]*$", re.M | re.S)


def tech_lines(names, techs=None, anchors=None):
    """set_technology block, one technology a line; with techs, each line notes the technology's new year."""
    if not names:
        return ["# nothing new at this date"]
    out = ["set_technology = {"]
    for n in names:
        if techs and n in techs and techs[n]["year"]:
            out.append("\t%s = 1\t# %d" % (n, new_year(techs[n]["year"], anchors)))
        else:
            out.append("\t%s = 1" % n)
    return out + ["}"]


def fallback_lines(spec, key):
    """What the mod ships between the markers (and what --undo puts back)."""
    return tech_lines(spec["fallback"][key])


def marker_lines(tag, year, indent, body):
    head = "%s %s %s - starting technologies; retime_tech.py rewrites everything down to the closing line" % (MARK_OPEN, tag, year)
    return [indent + head] + [indent + x for x in body] + [indent + "%s %s %s" % (MARK_CLOSE, tag, year)]


def era_blocks(spec, techs, anchors):
    """{"TAG YEAR": lines} for every block in the spec, each with what is new since the tag's previous block."""
    out, info = {}, {}
    by_tag = {}
    for key in spec["fallback"]:
        tag, year = key.split()
        by_tag.setdefault(tag, []).append(int(year))
    for tag, years in by_tag.items():
        lags = spec["lags"][tag]
        floor = [n for n in spec["floor"][tag] if n in techs]
        prev = {}
        for y in sorted(years):
            # the mod's own short lists up to this date stay in: its orders of battle are built on them (Thailand's 1954
            # army stocks rifles that need infantry_weapons1, which its five-year lag alone would leave out)
            floor_y = floor + [n for yy in sorted(years) if yy <= y for n in spec["fallback"]["%s %d" % (tag, yy)]
                               if n in techs and n not in floor]
            have = era_set(techs, anchors, lags, y, floor_y, spec.get("exclude", {}).get(tag, ()))
            new = {n: g for n, g in have.items() if n not in prev}
            key = "%s %d" % (tag, y)

            def sk(n):
                t = techs[n]
                return (GROUPS.index(t["group"]) if t["group"] in GROUPS else 9, t["year"] or 0, n)
            plain = sorted([n for n, g in new.items() if not g], key=sk)
            gated = {}
            for n, g in new.items():
                if g:
                    gated.setdefault(g, []).append(n)
            lines = tech_lines(plain, techs, anchors) if plain or not gated else []
            for g in sorted(gated, key=lambda g: sorted(g)):
                lines += ["if = {", "\tlimit = { " + " ".join(sorted(g)) + " }"]
                lines += ["\t" + x for x in tech_lines(sorted(gated[g], key=sk), techs, anchors)] + ["}"]
            out[key] = lines
            info[key] = (len(have), len(new), sum(len(v) for v in gated.values()))
            prev = have
    return out, info


def rewrite_blocks(text, wanted):
    """Replace what sits between each pair of markers with wanted["TAG YEAR"] (lines). Returns (text, keys found)."""
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    found, parts, last = [], [], 0
    for m in BLOCK_RE.finditer(t):
        key = "%s %s" % (m.group(2), m.group(3))
        found.append(key)
        if key not in wanted:
            continue
        parts.append(t[last:m.start(4)])
        parts.append("".join(m.group(1) + x + "\n" for x in wanted[key]))
        last = m.end(4)
    parts.append(t[last:])
    return "".join(parts).replace("\n", nl), found


# =============================== finding the game and the mod ===================================================
def steam_roots():
    home = os.path.expanduser("~")
    cands = []
    if sys.platform == "darwin":
        cands.append(os.path.join(home, "Library", "Application Support", "Steam"))
    elif os.name == "nt":
        for env in ("PROGRAMFILES(X86)", "PROGRAMFILES"):
            if os.environ.get(env):
                cands.append(os.path.join(os.environ[env], "Steam"))
        cands.append("C:\\Program Files (x86)\\Steam")
    else:
        cands += [os.path.join(home, ".steam", "steam"), os.path.join(home, ".local", "share", "Steam"),
                  os.path.join(home, ".var", "app", "com.valvesoftware.Steam", ".local", "share", "Steam")]
    roots = []
    for c in cands:
        if os.path.isdir(c):
            roots.append(c)
        vdf = os.path.join(c, "steamapps", "libraryfolders.vdf")
        if os.path.isfile(vdf):
            for m in re.finditer(r'"path"\s+"([^"]+)"', read_text(vdf)[0]):
                roots.append(m.group(1).replace("\\\\", "\\"))
    seen, out = set(), []
    for r in roots:
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


def game_data(folder, depth=3):
    """The folder holding common/technologies at or below folder (the macOS app keeps it inside the bundle)."""
    if not folder or not os.path.isdir(folder):
        return None
    if os.path.isdir(os.path.join(folder, "common", "technologies")):
        return folder
    if depth == 0:
        return None
    try:
        subs = sorted(os.listdir(folder))
    except OSError:
        return None
    for s in subs:
        p = os.path.join(folder, s)
        if os.path.isdir(p) and not s.startswith(".") and s.lower() not in ("dlc", "mod", "gfx", "music", "sound", "map"):
            g = game_data(p, depth - 1)
            if g:
                return g
    return None


def find_game(arg):
    if arg:
        return game_data(os.path.expanduser(arg))
    cands = [os.path.join(r, "steamapps", "common", "Hearts of Iron IV") for r in steam_roots()]
    if sys.platform == "darwin":
        cands += ["/Applications/Hearts of Iron IV", os.path.expanduser("~/Applications/Hearts of Iron IV")]
    elif os.name == "nt":
        cands += ["C:\\GOG Games\\Hearts of Iron IV", "C:\\Program Files\\Paradox Interactive\\Hearts of Iron IV"]
    for c in cands:
        g = game_data(c)
        if g:
            return g
    return None


def is_mod(folder, spec):
    return bool(folder) and os.path.isdir(os.path.join(folder, "history", "countries")) and \
        os.path.isfile(os.path.join(folder, "descriptor.mod")) and \
        spec.get("mod_title", "") in read_text(os.path.join(folder, "descriptor.mod"))[0]


def find_mod(arg, spec):
    if arg:
        p = os.path.expanduser(arg)
        return p if is_mod(p, spec) else None
    here = os.path.dirname(os.path.abspath(__file__))
    name = spec.get("mod_name", "indochina_map")
    home = os.path.expanduser("~")
    docs = [os.path.join(home, "Documents"), os.path.join(home, "OneDrive", "Documents"), os.path.join(home, ".local", "share")]
    cands = [os.path.join(here, name), here, os.path.dirname(here)] + [os.path.join(d, "Paradox Interactive", "Hearts of Iron IV", "mod", name) for d in docs]
    for c in cands:
        if is_mod(c, spec):
            return c
    return None


def game_version(game):
    for fn in ("launcher-settings.json",):
        p = os.path.join(game, fn)
        if os.path.isfile(p):
            try:
                d = json.loads(read_text(p)[0])
                return str(d.get("rawVersion") or d.get("version") or "unknown")
            except ValueError:
                pass
    return "unknown"


# =============================== the run ========================================================================
def lua_num(x):
    s = ("%.4f" % x).rstrip("0").rstrip(".")
    return s or "0"


def define_value(lua, table, key):
    """A number from the game's defines: inside the table if it can be found, else the first line setting the key."""
    lua = re.sub(r"--[^\n]*", "", lua)
    m = re.search(r"^\s*%s\s*=\s*\{(.*?)^\s*\}" % re.escape(table), lua, re.M | re.S)
    v = re.search(r"^\s*%s\s*=\s*(-?\d+(?:\.\d+)?)" % re.escape(key), m.group(1) if m else lua, re.M)
    if not v and m:
        v = re.search(r"^\s*%s\s*=\s*(-?\d+(?:\.\d+)?)" % re.escape(key), lua, re.M)
    return float(v.group(1)) if v else None


def compute(game, spec, pace, era, log):
    """Everything this run writes: ({relative path: (text, bom)}, {history file: text}, report lines, problems)."""
    anchors = spec["anchors"]
    out, rep, problems = {}, [], []

    tech_files = sorted(glob.glob(os.path.join(game, "common", "technologies", "*.txt")))
    ny = nd = 0
    for fn in tech_files:
        text, bom = read_text(fn)
        new, a, b = redate_tech(text, anchors)
        ny, nd = ny + a, nd + b
        out["common/technologies/" + os.path.basename(fn)] = (new, bom)
    log("  technologies: %d files, %d years and %d AI dates moved" % (len(tech_files), ny, nd))
    rep.append("Technology files: %d, start years moved: %d, AI research dates moved: %d" % (len(tech_files), ny, nd))

    ne = 0
    eq_files = sorted(glob.glob(os.path.join(game, "common", "units", "equipment", "*.txt")))
    for fn in eq_files:
        text, bom = read_text(fn)
        new, a = redate_equipment(text, anchors)
        if a:
            ne += a
            out["common/units/equipment/" + os.path.basename(fn)] = (new, bom)
    log("  equipment: %d model years moved" % ne)
    rep.append("Equipment model years moved: %d" % ne)

    ng, keys = 0, set()
    for fn in sorted(glob.glob(os.path.join(game, "interface", "*.gui"))):
        if "tech" not in os.path.basename(fn).lower():
            continue
        text, bom = read_text(fn)
        new, a = redate_gui(text, anchors)
        keys |= {k for k in GUI_KEY_RE.findall(text) if not k.isdigit()}
        if a:
            ng += a
            out["interface/" + os.path.basename(fn)] = (new, bom)
    nk = 0
    if keys:
        lines = []
        for fn in sorted(glob.glob(os.path.join(game, "localisation", "english", "**", "*.yml"), recursive=True)):
            if os.sep + "replace" + os.sep in fn:
                continue
            for m in LOC_LINE_RE.finditer(read_text(fn)[0]):
                if m.group(1) in keys and 1900 <= int(m.group(2)) <= 1950:
                    lines.append(' %s:0 "%d"' % (m.group(1), new_year(int(m.group(2)), anchors)))
        if lines:
            nk = len(lines)
            out[YEAR_LOC_FILE] = ("l_english:\n" + "\n".join(sorted(set(lines))) + "\n", True)
    log("  technology tree: %d year labels moved" % (ng + nk))
    rep.append("Technology tree year labels moved: %d in interface files, %d in localisation" % (ng, nk))
    if ng + nk == 0:
        problems.append("No year labels found in the technology-tree interface files: the folders keep the base game's years.")

    if pace and abs(pace - 1) > 1e-9:
        dpath = os.path.join(game, "common", "defines", "00_defines.lua")
        lua = read_text(dpath)[0] if os.path.isfile(dpath) else ""
        cost = define_value(lua, "NTechnology", "BASE_TECH_COST")
        ahead = define_value(lua, "NTechnology", "BASE_YEAR_AHEAD_PENALTY_FACTOR")
        lines = ["-- Written by retime_tech.py (Indochina map): research pace for the 1945-1975 technology calendar.",
                 "-- The calendar is %s times the base game's, so each technology costs %s times the days and each" % (lua_num(pace), lua_num(pace)),
                 "-- year ahead of time %s of the base game's penalty. Delete this file (or run retime_tech.py --pace 1)" % ("1/" + lua_num(pace)),
                 "-- for the base game's research speed."]
        if cost is not None:
            lines.append("NDefines.NTechnology.BASE_TECH_COST = %s\t\t\t\t-- base game: %s" % (lua_num(cost * pace), lua_num(cost)))
        if ahead is not None:
            lines.append("NDefines.NTechnology.BASE_YEAR_AHEAD_PENALTY_FACTOR = %s\t-- base game: %s" % (lua_num(ahead / pace), lua_num(ahead)))
        if cost is None and ahead is None:
            problems.append("The game's defines have no NTechnology.BASE_TECH_COST or BASE_YEAR_AHEAD_PENALTY_FACTOR: research pace left alone.")
        else:
            out[PACE_FILE] = ("\n".join(lines) + "\n", False)
            log("  research pace: technologies x%s days%s" % (lua_num(pace), ", ahead-of-time penalty /" + lua_num(pace) if ahead is not None else ""))
            rep.append("Research pace: " + "; ".join(x.split("\t")[0].replace("NDefines.NTechnology.", "") for x in lines[4:]))

    techs = read_techs(tech_files)
    named = sorted({n for v in list(spec["fallback"].values()) + list(spec["floor"].values()) for n in v})
    missing = [n for n in named if n not in techs]
    if missing:
        problems.append("The mod names technologies your game does not have (left out): " + ", ".join(missing))
    blocks, info = (era_blocks(spec, techs, anchors) if era else ({k: fallback_lines(spec, k) for k in spec["fallback"]}, {}))
    skipped = {}
    for t in techs.values():
        if t["skip"]:
            skipped[t["skip"].split(" (")[0]] = skipped.get(t["skip"].split(" (")[0], 0) + 1
    rep.append("Technologies read: %d (%s)" % (len(techs), ", ".join("%d %s" % (v, k) for k, v in sorted(skipped.items())) or "none skipped"))
    return out, blocks, info, techs, rep, problems


def prune(mod, path):
    """Remove the folders a removed file leaves empty, up to (not including) the mod folder."""
    d, top = os.path.dirname(os.path.abspath(path)), os.path.abspath(mod)
    while d.startswith(top + os.sep) and os.path.isdir(d) and not os.listdir(d):
        os.rmdir(d)
        d = os.path.dirname(d)


def run(game, mod, spec, pace=None, era=True, undo=False, dry=False, log=print):
    anchors = spec["anchors"]
    pace = spec.get("pace", 1.0) if pace is None else pace
    mpath = os.path.join(mod, MANIFEST)
    old = {}
    if os.path.isfile(mpath):
        try:
            old = json.loads(read_text(mpath)[0])
        except ValueError:
            old = {}
    old_files = set(old.get("files", []))
    hist = sorted(glob.glob(os.path.join(mod, "history", "countries", "*.txt")))

    if undo:
        removed = 0
        for rel in sorted(old_files):
            p = os.path.join(mod, *rel.split("/"))
            if os.path.isfile(p) and not dry:
                os.remove(p)
                prune(mod, p)
                removed += 1
        back = {k: fallback_lines(spec, k) for k in spec["fallback"]}
        nb = 0
        for fn in hist:
            text, bom = read_text(fn)
            new, found = rewrite_blocks(text, back)
            nb += len(found)
            if new != text and not dry:
                write_text(fn, new, bom)
        for p in (mpath, os.path.join(mod, REPORT)):
            if os.path.isfile(p) and not dry:
                os.remove(p)
        log("Removed %d re-dated files and put back the mod's own starting technologies (%d blocks)." % (removed, nb))
        return dict(removed=removed, blocks=nb)

    log("Game: %s (version %s)" % (game, game_version(game)))
    log("Mod:  %s" % mod)
    log("Calendar:\n" + calendar_text(anchors, indent="  "))
    out, blocks, info, techs, rep, problems = compute(game, spec, pace, era, log)

    kept = []
    for rel in sorted(out):
        p = os.path.join(mod, *rel.split("/"))
        if os.path.exists(p) and rel not in old_files:
            kept.append(rel)
            del out[rel]
    if kept:
        problems.append("Left alone because the mod has its own copy: " + ", ".join(kept))

    hist_new, nb, absent = {}, 0, set(spec["fallback"])
    for fn in hist:
        text, bom = read_text(fn)
        new, found = rewrite_blocks(text, blocks)
        nb += len(found)
        absent -= set(found)
        if new != text:
            hist_new[fn] = (new, bom)
    if nb == 0:
        problems.append("No starting-technology markers in history/countries: is this mod folder version %s?" % spec.get("version"))
    elif absent:
        problems.append("Starting-technology blocks not found: " + ", ".join(sorted(absent)))

    rep.append("")
    rep.append("Starting technologies (all / new at this bookmark / given only with a DLC or condition):")
    for key in sorted(info, key=lambda k: (k.split()[0], k.split()[1])):
        rep.append("  %-9s %4d / %3d / %3d" % (key, info[key][0], info[key][1], info[key][2]))
    if era:
        log("  starting technologies: %d blocks in %d country files" % (len(blocks), len(hist_new) or len(hist)))
    for p in problems:
        log("  NOTE: " + p)
    if dry:
        log("Dry run: nothing written.")
        return dict(files=len(out), blocks=nb, problems=problems)

    for rel in sorted(old_files - set(out)):
        p = os.path.join(mod, *rel.split("/"))
        if os.path.isfile(p):
            os.remove(p)
            prune(mod, p)
    for rel, (text, bom) in out.items():
        write_text(os.path.join(mod, *rel.split("/")), text, bom)
    for fn, (text, bom) in hist_new.items():
        write_text(fn, text, bom)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    man = dict(mod_version=spec.get("version"), game_version=game_version(game), run=stamp, pace=pace, era=era,
               anchors=anchors, files=sorted(out))
    write_text(mpath, json.dumps(man, indent=1) + "\n")
    report = ["retime_tech.py report, %s, mod %s, game %s" % (stamp, spec.get("version"), game_version(game)), "",
              "Calendar:", calendar_text(anchors, indent="  "), ""] + rep + [""] + ["NOTE: " + p for p in problems]
    lagt = ["", "Years behind the bookmark per folder group (blank: none of that group):",
            "  %-5s" % "" + "".join("%13s" % g for g in GROUPS)]
    for tag in sorted(spec["lags"]):
        lagt.append("  %-5s" % tag + "".join("%13s" % ("" if spec["lags"][tag].get(g) is None else spec["lags"][tag][g]) for g in GROUPS))
    write_text(os.path.join(mod, REPORT), "\n".join(report + lagt) + "\n")
    log("Wrote %d files into the mod and updated %d country files. Details: %s" % (len(out), len(hist_new), REPORT))
    return dict(files=len(out), blocks=nb, problems=problems)


def pause():
    """Keep the window open when the script was started by double-clicking it on Windows."""
    if os.name == "nt" and "PROMPT" not in os.environ and sys.stdin and sys.stdin.isatty():
        input("\nPress Enter to close.")


def main():
    ap = argparse.ArgumentParser(description="Put the base game's technology tree on the Indochina map mod's 1945-1975 calendar.")
    ap.add_argument("--game", help="the Hearts of Iron IV game folder (found by itself for Steam)")
    ap.add_argument("--mod", help="the %s mod folder (found by itself next to this script or in Documents)" % SPEC.get("mod_name", "indochina_map"))
    ap.add_argument("--pace", type=float, default=None, help="research slow-down to match the longer calendar (default %s; 1 = base game)" % SPEC.get("pace"))
    ap.add_argument("--no-era", action="store_true", help="keep the mod's own short starting-technology lists")
    ap.add_argument("--undo", action="store_true", help="remove the re-dated copies and put back the mod's own starting lists")
    ap.add_argument("--dry-run", action="store_true", help="show what would change, write nothing")
    a = ap.parse_args()
    if sys.version_info < (3, 8):
        print("This script needs Python 3.8 or later.")
        pause()
        sys.exit(1)
    mod = find_mod(a.mod, SPEC)
    if not mod:
        print("No %s mod folder found%s.\nPut this script next to the %s folder, or name it: --mod <folder>" %
              (SPEC.get("mod_name"), " at " + a.mod if a.mod else "", SPEC.get("mod_name")))
        pause()
        sys.exit(1)
    if a.undo:
        run(None, mod, SPEC, undo=True, dry=a.dry_run)
        pause()
        return
    game = find_game(a.game)
    if not game:
        print("Hearts of Iron IV not found%s. Name the game folder (the one with common, history and interface in it):\n"
              '  python3 retime_tech.py --game "/path/to/Hearts of Iron IV"\n'
              "In Steam: right-click Hearts of Iron IV > Manage > Browse local files shows it." % (" at " + a.game if a.game else ""))
        pause()
        sys.exit(1)
    if os.path.abspath(game).startswith(os.path.abspath(mod)):
        print("That is the mod folder, not the game folder.")
        pause()
        sys.exit(1)
    run(game, mod, SPEC, pace=a.pace, era=not a.no_era, dry=a.dry_run)
    pause()


if __name__ == "__main__":
    main()
