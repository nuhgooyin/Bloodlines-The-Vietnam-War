"""Stage 13: check the mod against the installed game's own files (Hearts of Iron IV 1.20.x).

    python3 s13_check_game.py <mod folder> <game folder (or its text-file copy)>

Everything the mod names that the game must know: technologies, sub-units, equipment, ideas and their pictures, sprites,
traits, ideologies and leader sub-ideologies, opinion modifiers, state categories, buildings, resources, terrain,
graphical cultures, on_actions, define keys, map files, modifiers, and every effect and trigger key in the mod's
scripts (against the game's own documentation). Errors are things the game will reject; warnings need a look."""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retime as R  # the same small Paradox-script parser the shipped tool uses
import cfg  # noqa: E402

errors, warnings, notes = [], [], []


def err(m):
    errors.append(m)


def warn(m):
    warnings.append(m)


def read(path):
    return R.read_text(path)[0]


def files(root, *pats):
    out = []
    for p in pats:
        out += glob.glob(os.path.join(root, p), recursive=True)
    return sorted(set(out))


def parse_file(path):
    try:
        return R.parse(read(path))
    except RecursionError:
        warn(f"could not parse {path}")
        return []


def low(k):
    return k.lower() if isinstance(k, str) else k


def blocks(items, key):
    return [v for k, _, v in items if low(k) == key and isinstance(v, list)]


def values(items, key):
    return [R.uq(v) for k, _, v in items if low(k) == key and not isinstance(v, list)]


def walk(items, fn, path=()):
    for k, op, v in items:
        fn(k, op, v, path)
        if isinstance(v, list):
            walk(v, fn, path + (k,))


# =============================== what the game knows ============================================================
class Game:
    def __init__(self, root):
        self.root = root
        doc = os.path.join(root, "documentation")
        self.effects = self.doc_names(os.path.join(doc, "effects_documentation.md"))
        self.triggers = self.doc_names(os.path.join(doc, "triggers_documentation.md"))
        self.modifiers = self.doc_names(os.path.join(doc, "modifiers_documentation.md"))
        self.modifier_patterns = [re.compile("^" + re.sub(r"<[^>]+>", r"\\w+", m) + "$") for m in self.modifiers if "<" in m]
        for fn in files(root, "common/modifier_definitions/*.txt"):
            self.modifiers |= {k for k, _, v in parse_file(fn) if k and isinstance(v, list)}
        self.techs = {}
        for fn in files(root, "common/technologies/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "technologies" and isinstance(v, list):
                    self.techs.update({tk: tv for tk, _, tv in v if tk and not tk.startswith("@") and isinstance(tv, list)})
        self.equipment = set()
        for fn in files(root, "common/units/equipment/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "equipments" and isinstance(v, list):
                    self.equipment |= {ek for ek, _, ev in v if ek and isinstance(ev, list)}
                elif low(k) == "duplicate_archetypes" and isinstance(v, list):   # small_plane_cas_airframe_1 and the like
                    for dk, _, dv in v:
                        if isinstance(dv, list):
                            self.equipment.add(dk)
                            for b in blocks(dv, "variant_name"):
                                self.equipment |= {x for x, _, _ in b if x}
        self.modules = set()
        for fn in files(root, "common/units/equipment/modules/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "equipment_modules" and isinstance(v, list):
                    self.modules |= {mk for mk, _, mv in v if mk and isinstance(mv, list)}
        self.subunits = self.sub_units(root)
        self.ideas, self.idea_pics = self.read_ideas(root)
        self.sprites = set()
        for fn in files(root, "interface/**/*.gfx", "gfx/**/*.gfx", "integrated_dlc/**/*.gfx", "dlc/**/*.gfx"):
            self.sprites |= set(re.findall(r'\bname\s*=\s*"?([\w\-\.]+)"?', read(fn)))
        self.traits, self.trait_types = set(), {}
        for fn in files(root, "common/country_leader/*.txt", "common/unit_leader/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "leader_traits" and isinstance(v, list):
                    for tk, _, tv in v:
                        if tk and isinstance(tv, list):
                            self.traits.add(tk)
                            ty = values(tv, "type")
                            if ty:
                                self.trait_types[tk] = set(" ".join(ty).split())
        self.ideologies, self.ideology_types = {}, set()
        for fn in files(root, "common/ideologies/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "ideologies" and isinstance(v, list):
                    for ik, _, iv in v:
                        if ik and isinstance(iv, list):
                            types = {tk for b in blocks(iv, "types") for tk, _, tv in b if tk}
                            self.ideologies[ik] = types
                            self.ideology_types |= types
        self.opinion = set()
        for fn in files(root, "common/opinion_modifiers/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "opinion_modifiers" and isinstance(v, list):
                    self.opinion |= {ok for ok, _, ov in v if ok}
        self.state_categories = set()
        for fn in files(root, "common/state_category/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "state_categories" and isinstance(v, list):
                    self.state_categories |= {sk for sk, _, sv in v if sk}
        self.buildings = set()
        for fn in files(root, "common/buildings/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) in ("buildings", "spawn_points") and isinstance(v, list):
                    self.buildings |= {bk for bk, _, bv in v if bk and isinstance(bv, list)}
                    walk(v, lambda kk, op, vv, p: self.buildings.add(R.uq(vv)) if low(kk) == "spawn_point" and isinstance(vv, str) else None)
        self.resources = set()
        for fn in files(root, "common/resources/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "resources" and isinstance(v, list):
                    self.resources |= {rk for rk, _, rv in v if rk}
        self.terrain = set()
        for fn in files(root, "common/terrain/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "categories" and isinstance(v, list):
                    self.terrain |= {tk for tk, _, tv in v if tk}
        gc = os.path.join(root, "common", "graphicalculturetype.txt")
        self.cultures = set(re.findall(r"\b(\w+_(?:gfx|2d))\b", read(gc))) if os.path.isfile(gc) else set()
        self.on_actions = set()
        for fn in files(root, "common/on_actions/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "on_actions" and isinstance(v, list):
                    self.on_actions |= {ok for ok, _, ov in v if ok}
        self.defines = self.lua_keys(files(root, "common/defines/*.lua"))
        self.scripted_effects = self.top_keys(files(root, "common/scripted_effects/*.txt"))
        self.scripted_triggers = self.top_keys(files(root, "common/scripted_triggers/*.txt"))
        self.map_files = {os.path.relpath(p, os.path.join(root, "map")).replace(os.sep, "/") for p in files(root, "map/*")
                          if os.path.isfile(p) and not os.path.basename(p).startswith(".")}
        lst = os.path.join(root, "game_all_files.lst")  # names of the image and sound files, when only text was copied
        self.all_files = set(open(lst).read().split("\n")) if os.path.isfile(lst) else set()

    @staticmethod
    def doc_names(path):
        if not os.path.isfile(path):
            return set()
        names = set()
        for sec in re.split(r"^## ", read(path), flags=re.M)[1:]:
            if not sec.startswith("Table"):
                names |= set(re.findall(r"^\* \[([^\]]+)\]\(#", sec, re.M))
        return names

    @staticmethod
    def sub_units(root):
        out = set()
        for fn in files(root, "common/units/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "sub_units" and isinstance(v, list):
                    out |= {sk for sk, _, sv in v if sk and isinstance(sv, list)}
        return out

    @staticmethod
    def read_ideas(root):
        ideas, pics = {}, {}
        for fn in files(root, "common/ideas/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "ideas" and isinstance(v, list):
                    for cat, _, cv in v:
                        if isinstance(cv, list):
                            for ik, _, iv in cv:
                                if ik and isinstance(iv, list):
                                    ideas[ik] = cat
                                    p = values(iv, "picture")
                                    if p:
                                        pics[ik] = p[-1]
        return ideas, pics

    @staticmethod
    def top_keys(fns):
        out = set()
        for fn in fns:
            out |= {k for k, _, v in parse_file(fn) if k}
        return out

    @staticmethod
    def lua_keys(fns):
        """{"NGame.START_DATE", "NFrontend.CAMERA_MAX_HEIGHT", ...}: each key under its innermost table."""
        out = set()
        for fn in fns:
            stack = []
            for line in re.sub(r"--[^\n]*", "", read(fn)).splitlines():
                opens, closes = line.count("{"), line.count("}")
                m = re.match(r"\s*(\w+)\s*=\s*\{", line)
                if m and opens > closes:
                    stack.append(m.group(1))
                    continue
                km = re.match(r"\s*(\w+)\s*=", line)
                if km and stack:
                    out.add(f"{stack[-1]}.{km.group(1)}")
                for _ in range(closes - opens):
                    if stack:
                        stack.pop()
        return out

    def sprite(self, name):
        return name in self.sprites

    def modifier(self, name):
        return name in self.modifiers or any(p.match(name) for p in self.modifier_patterns)


# =============================== the script walker (effects and triggers) ========================================
SCOPES = {"root", "from", "prev", "this", "from.from", "prev.prev", "owner", "controller", "capital_scope", "overlord", "faction_leader"}
FLOW = {"if", "else_if", "else"}
EFFECT_CONTAINERS = FLOW | {"hidden_effect", "effect_tooltip", "random_list", "random", "while_loop_effect", "for_each_scope_loop", "for_loop_effect",
                            "for_each_loop", "custom_effect_tooltip"}
TRIGGER_CONTAINERS = FLOW | {"and", "or", "not", "nor", "nand", "hidden_trigger", "custom_trigger_tooltip", "count_triggers"}
ARG_KEYS = {"limit", "tooltip", "random_select_amount", "include_invisible", "display_individual_scopes", "amount", "chance", "days", "value"}


def is_scope(k, game, mod_tags):
    if not isinstance(k, str):
        return False
    lk = k.lower()
    return (lk in SCOPES or k in mod_tags or re.fullmatch(r"[A-Z][A-Z0-9]{2}", k) is not None or k.isdigit() or
            lk.startswith(("event_target:", "var:", "sp:", "character:", "mio:", "global.", "root.", "from.", "prev.")) or
            re.fullmatch(r"(every|random|any|all)_\w+", lk) is not None)


class Walker:
    def __init__(self, game, mod_effects, mod_triggers, mod_tags):
        self.g = game
        self.eff = {x.lower() for x in game.effects | game.scripted_effects | mod_effects}
        self.trg = {x.lower() for x in game.triggers | game.scripted_triggers | mod_triggers}
        self.tags = mod_tags
        self.unknown = collections.Counter()
        self.where = {}
        self.seen = 0

    def note(self, k, where, kind):
        key = (kind, k)
        self.unknown[key] += 1
        self.where.setdefault(key, where)

    def effects(self, items, where):
        for k, _, v in items:
            if k is None:
                continue
            self.seen += 1
            lk = k.lower()
            if lk in ARG_KEYS and lk == "limit":
                if isinstance(v, list):
                    self.triggers(v, where)
                continue
            if lk in EFFECT_CONTAINERS or is_scope(k, self.g, self.tags):
                if isinstance(v, list):
                    if lk == "random_list":
                        for _, _, w in v:
                            if isinstance(w, list):
                                self.effects(w, where)
                    else:
                        self.effects(v, where)
                continue
            if lk in ARG_KEYS:
                continue
            if lk not in self.eff:
                self.note(k, where, "effect")

    def triggers(self, items, where):
        for k, _, v in items:
            if k is None:
                continue
            self.seen += 1
            lk = k.lower()
            if lk in TRIGGER_CONTAINERS or is_scope(k, self.g, self.tags) or lk == "limit":
                if isinstance(v, list):
                    self.triggers(v, where)
                continue
            if lk in ARG_KEYS or lk in ("factor", "add", "base"):
                continue
            if lk not in self.trg and not re.fullmatch(r"(democratic|communism|fascism|neutrality|authoritarian_democracy|military)", lk):
                self.note(k, where, "trigger")

    def ai(self, items, where):
        for k, _, v in items:
            if isinstance(k, str) and k.lower() == "modifier" and isinstance(v, list):
                self.triggers([x for x in v if not (isinstance(x[0], str) and x[0].lower() in ("factor", "add", "base"))], where)


# =============================== checks =========================================================================
# =============================== orders of battle against technologies, by bookmark ================================
def _date(s):
    p = [int(x) for x in str(s).split(".") if x.isdigit()][:3]
    return tuple(p + [1] * (3 - len(p)))


def _limit_ok(limit, date, dlc):
    """A history or on_startup limit at a bookmark: dates and DLC are judged, global flags are unset, the rest is taken
    as true (country_exists and the like)."""
    ok = True
    for k, op, v in limit:
        kl = low(k)
        if kl == "date":
            ok &= (date > _date(v)) if op == ">" else (date < _date(v)) if op == "<" else (date == _date(v))
        elif kl == "has_dlc":
            ok &= dlc.get(R.uq(v), False)
        elif kl == "not" and isinstance(v, list):
            ok &= not _limit_ok(v, date, dlc)
        elif kl == "has_global_flag":
            ok = False
    return ok


def _run(items, date, dlc, out, tag=None, tags=()):
    """Run a country history (or on_startup's effect) at a bookmark: dated blocks up to it, if / else, the country's
    technologies and orders of battle (the last oob, set_naval_oob and set_air_oob win), and load_oob in tag scopes."""
    for k, op, v in items:
        kl = low(k)
        if not isinstance(kl, str):
            continue
        if re.fullmatch(r"\d+\.\d+\.\d+(\.\d+)?", kl) and isinstance(v, list):
            if _date(kl) <= date:
                _run(v, date, dlc, out, tag, tags)
        elif kl == "set_technology" and isinstance(v, list):
            out.setdefault("techs", set()).update(x for x, _, _ in v if x)
        elif kl in ("oob", "set_naval_oob", "set_air_oob") and not isinstance(v, list):
            out[kl] = R.uq(v)
        elif kl == "load_oob" and not isinstance(v, list) and tag:
            out.setdefault("loads", []).append((tag, R.uq(v)))
        elif kl == "if" and isinstance(v, list):
            lim = blocks(v, "limit")
            body = [x for x in v if low(x[0]) not in ("limit", "else", "else_if")]
            if _limit_ok(lim[0] if lim else [], date, dlc):
                _run(body, date, dlc, out, tag, tags)
            elif blocks(v, "else"):
                _run(blocks(v, "else")[0], date, dlc, out, tag, tags)
        elif k in tags and isinstance(v, list):
            _run(v, date, dlc, out, k, tags)
        elif kl in ("effect", "hidden_effect") and isinstance(v, list):
            _run(v, date, dlc, out, tag, tags)


def oob_needs(path):
    """(equipment, maker, what) for each piece of equipment an order of battle makes someone build or own."""
    needs = []

    def f(k, op, v, p):
        if not (isinstance(v, list) and k):
            return
        kl = low(k)
        if kl == "add_equipment_to_stockpile":
            needs.append(((values(v, "type") or [None])[0], (values(v, "producer") or [""])[0], "stockpile"))
        elif kl == "add_equipment_production":
            for e in blocks(v, "equipment"):
                needs.append(((values(e, "type") or [None])[0], (values(e, "creator") or [""])[0], "production line"))
        elif p[:1] == ("air_wings",) and len(p) == 2:
            needs.append((k, (values(v, "creator") or values(v, "owner") or [""])[0], "air wing"))
        elif kl == "equipment" and p and low(p[-1]) == "ship":
            for ek, _, ev in v:
                if ek and isinstance(ev, list):
                    needs.append((ek, (values(ev, "creator") or values(ev, "owner") or [""])[0], "ship"))
    walk(parse_file(path), f)
    return needs


def oob_tech_check(mod, game_root, G, tags):
    enables = collections.defaultdict(set)
    for tk, tv in G.techs.items():
        for b in blocks(tv, "enable_equipments"):
            for x, _, y in b:
                enables[x or y].add(tk)
    dates = []
    for fn in files(mod, "common/bookmarks/*.txt"):
        walk(parse_file(fn), lambda k, op, v, p: dates.append(_date(v)) if low(k) == "date" and not isinstance(v, list) else None)
    dates = sorted(set(dates))
    hist = {os.path.basename(fn)[:3]: fn for fn in files(mod, "history/countries/*.txt")}
    # the tech script's own settings and lists, as shipped with this build
    spec = None
    for cand in (os.path.join(mod, "tools", "retime_tech.py"), os.path.join(os.path.dirname(mod), "retime_tech.py")):
        if os.path.isfile(cand):
            m = re.search(r'SPEC = json\.loads\(r"""\n(.*?)\n"""\)', read(cand), re.S)
            if m:
                import json
                spec = json.loads(m.group(1))
                break
    era_out = None
    if spec:
        rtechs = R.read_techs(sorted(files(game_root, "common/technologies/*.txt")))
        era_out = R.era_blocks(spec, rtechs, spec["anchors"])[0]
    else:
        warn("retime_tech.py with its settings not found next to the mod: orders of battle checked as shipped only")
    startup = [v for fn in files(mod, "common/on_actions/*.txt") for k, _, v in parse_file(fn) if low(k) == "on_actions" and isinstance(v, list)]
    startup = [b for oa in startup for b in blocks(oa, "on_startup")]
    loaded_at_bookmark = set()
    n = 0
    for dlc in ({"Man the Guns": True, "By Blood Alone": False}, {"Man the Guns": True, "By Blood Alone": True}):
        for era in ((False, True) if era_out else (False,)):
            for d in dates:
                st = {}
                for t, fn in hist.items():
                    text = read(fn)
                    if era:
                        text = R.rewrite_blocks(text, era_out)[0]
                    out = {}
                    _run(R.parse(text), d, dlc, out, t, tags)
                    st[t] = out
                loads = [(t, st[t][k]) for t in st for k in ("oob", "set_naval_oob", "set_air_oob") if st[t].get(k)]
                for b in startup:
                    o = {}
                    _run(b, d, dlc, o, None, tags)
                    loads += o.get("loads", [])
                for t, name in loads:
                    path = os.path.join(mod, "history", "units", name + ".txt")
                    loaded_at_bookmark.add(name)
                    if not os.path.isfile(path):
                        err(f"{t} at {d}: order of battle {name} does not exist")
                        continue
                    for eq, maker, what in oob_needs(path):
                        n += 1
                        if eq not in enables:
                            continue
                        if maker not in st:
                            err(f"history/units/{name}.txt: {what} of {eq} made by {maker or '(nobody)'}, not a country of the mod")
                        elif not enables[eq] & st[maker].get("techs", set()):
                            err(f"history/units/{name}.txt ({'after retime_tech.py' if era else 'as shipped'}, "
                                f"{'.'.join(map(str, d))}, {'with' if dlc['By Blood Alone'] else 'without'} By Blood Alone): "
                                f"{what} of {eq} made by {maker}, who has none of {sorted(enables[eq])} then")
    # orders of battle loaded during play (decisions, events, the monthly recruiting): at least by the last bookmark
    last = {}
    for t, fn in hist.items():
        text = read(fn)
        out = {}
        _run(R.parse(R.rewrite_blocks(text, era_out)[0] if era_out else text), dates[-1], {"Man the Guns": True}, out, t, tags)
        last[t] = out.get("techs", set())
    later = 0
    for fn in files(mod, "history/units/*.txt"):
        name = os.path.basename(fn)[:-4]
        if name in loaded_at_bookmark or name.endswith(("_bba", "_legacy", "_mtg")):
            continue
        later += 1
        for eq, maker, what in oob_needs(fn):
            if eq in enables and maker in last and not enables[eq] & last[maker]:
                err(f"history/units/{name}.txt: {what} of {eq} made by {maker}, who has none of {sorted(enables[eq])} even at the last bookmark")
    notes.append(f"orders of battle against technologies: {n} needs at {len(dates)} bookmarks (as shipped"
                 f"{' and after retime_tech.py' if era_out else ''}, with and without By Blood Alone); {later} loaded during play")


def check(mod, game_root):
    G = Game(game_root)
    notes.append(f"game: {len(G.effects)} effects, {len(G.triggers)} triggers, {len(G.modifiers)} modifiers documented; "
                 f"{len(G.techs)} technologies, {len(G.equipment)} equipment, {len(G.subunits)} sub-units, {len(G.sprites)} sprites")
    M = Game(mod)  # the same reader over the mod's own files
    # the ideologies in play: a mod file replaces the game's file of the same name (the mod's 00_ideologies.txt does)
    ideo_files = {os.path.relpath(f, game_root): f for f in files(game_root, "common/ideologies/*.txt")}
    ideo_files.update({os.path.relpath(f, mod): f for f in files(mod, "common/ideologies/*.txt")})
    IDEO = {}
    for fn in ideo_files.values():
        for k, _, v in parse_file(fn):
            if low(k) == "ideologies" and isinstance(v, list):
                for ik, _, iv in v:
                    if ik and isinstance(iv, list):
                        IDEO[ik] = {tk for b in blocks(iv, "types") for tk, _, tv in b if tk}
    IDEO_TYPES = set().union(*IDEO.values()) if IDEO else set()
    notes.append(f"ideologies in play: {', '.join(sorted(IDEO))} ({len(IDEO_TYPES)} sub-ideologies)")
    tags = set()
    for fn in files(mod, "common/country_tags/*.txt"):
        tags |= {k for k, _, v in parse_file(fn) if k and re.fullmatch(r"[A-Z][A-Z0-9]{2}", k)}
    mod_scripted_eff = M.scripted_effects
    mod_scripted_trg = M.scripted_triggers
    W = Walker(G, mod_scripted_eff, mod_scripted_trg, tags)
    ideas_all = {**G.ideas, **M.ideas}
    sprites = G.sprites | M.sprites
    subunits = G.subunits | M.subunits
    techs = set(G.techs) | set(M.techs)

    # ---- technologies, equipment, sub-units, ideas --------------------------------------------------------------
    def refs(path, items):
        def f(k, op, v, p):
            lk = low(k)
            if lk == "set_technology" and isinstance(v, list):
                for tk, _, tv in v:
                    if tk and tk.lower() != "popup" and tk not in techs:
                        err(f"{path}: technology {tk} does not exist")
            elif lk == "has_tech" and isinstance(v, str) and R.uq(v) not in techs:
                err(f"{path}: has_tech {v}: no such technology")
            elif lk in ("add_ideas", "remove_ideas", "has_idea", "add_timed_idea", "add_idea", "remove_idea"):
                names = [R.uq(x) for kk, _, x in v if isinstance(x, str) and (kk is None or kk == "idea")] if isinstance(v, list) else [R.uq(v)]
                for n in names:
                    if n and n not in ideas_all:
                        err(f"{path}: idea {n} does not exist")
            elif lk == "add_equipment_to_stockpile" and isinstance(v, list):
                for tk in values(v, "type"):
                    if tk not in G.equipment and tk not in M.equipment:
                        err(f"{path}: equipment {tk} does not exist")
            elif lk in ("regiments", "support") and isinstance(v, list):
                for sk, _, sv in v:
                    if sk and sk not in subunits:
                        err(f"{path}: sub-unit {sk} does not exist")
            elif lk == "add_opinion_modifier" and isinstance(v, list):
                for m in values(v, "modifier"):
                    if m not in G.opinion and m not in M.opinion:
                        err(f"{path}: opinion modifier {m} does not exist")
            elif lk in ("picture", "icon", "pictures") and isinstance(v, str) and R.uq(v).startswith("GFX_") and R.uq(v) not in sprites:
                err(f"{path}: sprite {R.uq(v)} does not exist")
        walk(items, f)

    script_files = files(mod, "history/countries/*.txt", "history/units/*.txt", "common/on_actions/*.txt", "common/decisions/**/*.txt",
                         "common/scripted_effects/*.txt", "events/*.txt", "common/national_focus/*.txt", "common/ideas/*.txt",
                         "common/bookmarks/*.txt", "common/characters/*.txt", "common/ai_templates/*.txt")
    for fn in script_files:
        refs(os.path.relpath(fn, mod), parse_file(fn))
    # the AI strategies: types the game documents (common/ai_strategy/_documentation.md), targets that exist
    doc_ = os.path.join(game_root, "common", "ai_strategy", "_documentation.md")
    strat_types = set(re.findall(r"^- `(\w+)`", read(doc_), flags=re.M)) if os.path.isfile(doc_) else set()
    for fn in files(mod, "common/ai_strategy/*.txt"):
        for sk, _, sv in parse_file(fn):
            if not isinstance(sv, list):
                continue
            for k, _, v in sv:
                if k == "ai_strategy" and isinstance(v, list):
                    ty = next((R.uq(x) for kk, _, x in v if kk == "type"), None)
                    if strat_types and ty not in strat_types:
                        err(f"{os.path.relpath(fn, mod)}: {sk}: AI strategy type {ty} is not one the game documents")
                    for kk, _, x in v:
                        if kk == "tag" and x not in tags:
                            err(f"{os.path.relpath(fn, mod)}: {sk}: tag {x} is not a country of the mod")
                        if kk == "id" and isinstance(x, str) and re.fullmatch(r"[A-Z][A-Z0-9]{2}", R.uq(x)) and R.uq(x) not in tags:
                            err(f"{os.path.relpath(fn, mod)}: {sk}: id {x} is not a country of the mod")
    if files(mod, "common/ai_strategy/*.txt") and not strat_types:
        warn("AI strategies: the game's common/ai_strategy/_documentation.md was not found, types not checked")
    # factions (the Anti-communist Forces): the templates the script creates exist, and their manifest, goals, rules and icon
    fac = {}
    for part in ("templates", "goals", "rules"):
        fac[part] = Game.top_keys(files(game_root, f"common/factions/{part}/*.txt") + files(mod, f"common/factions/{part}/*.txt"))
        fac[part] -= {"faction_icon_pool"}
    for fn in files(mod, "common/factions/templates/*.txt"):
        for tk, _, tv in parse_file(fn):
            if not isinstance(tv, list):
                continue
            where = f"{os.path.relpath(fn, mod)}: {tk}"
            for m in values(tv, "manifest"):
                if m not in fac["goals"]:
                    err(f"{where}: manifest {m} is not a faction goal")
            for b in blocks(tv, "goals"):
                for g, _, _ in b:
                    if g and g not in fac["goals"]:
                        err(f"{where}: goal {g} is not a faction goal")
            for b in blocks(tv, "default_rules"):
                for r_, _, _ in b:
                    if r_ and r_ not in fac["rules"]:
                        err(f"{where}: rule {r_} is not a faction rule")
            for ic in values(tv, "icon"):
                if R.uq(ic) not in sprites:
                    err(f"{where}: icon {ic} is not a sprite")
    n_fac = 0
    for fn in script_files:
        def fct(k, op, v, p_, fn=fn):
            nonlocal n_fac
            if low(k) == "create_faction_from_template":
                t_ = R.uq(v) if isinstance(v, str) else next((R.uq(x) for kk, _, x in v if kk == "template"), None)
                n_fac += 1
                if t_ not in fac["templates"]:
                    err(f"{os.path.relpath(fn, mod)}: create_faction_from_template {t_}: no such faction template")
        walk(parse_file(fn), fct)
    notes.append(f"factions: {n_fac} created from templates ({len(fac['templates'])} templates, {len(fac['goals'])} goals known)")
    # the AI templates: each for one of the mod's countries, each role once per country (the game's rule)
    seen_roles = set()
    for fn in files(mod, "common/ai_templates/*.txt"):
        for rk, _, rv in parse_file(fn):
            if not isinstance(rv, list):
                continue
            role = next((R.uq(v) for k, _, v in rv if k == "role"), None)
            for k, _, v in rv:
                if k == "available_for" and isinstance(v, list):
                    for _, _, tg in v:
                        if tg not in tags:
                            err(f"{os.path.relpath(fn, mod)}: {rk} is for {tg}, which is not a country of the mod")
                        elif (tg, role) in seen_roles:
                            err(f"{os.path.relpath(fn, mod)}: {tg} has two AI templates for the role {role}")
                        seen_roles.add((tg, role))

    # ---- idea pictures and decision icons -----------------------------------------------------------------------
    for idea, pic in M.idea_pics.items():
        if pic and f"GFX_idea_{pic}" not in sprites and pic not in sprites:
            err(f"idea {idea}: picture {pic} has no sprite GFX_idea_{pic}")
    for fn in files(mod, "common/decisions/*.txt"):
        for cat, _, cv in parse_file(fn):
            if isinstance(cv, list):
                for dk, _, dv in cv:
                    if isinstance(dv, list):
                        for ic in values(dv, "icon"):
                            if f"GFX_decision_{ic}" not in sprites and ic not in sprites:
                                err(f"{os.path.relpath(fn, mod)}: decision {dk} icon {ic} has no sprite GFX_decision_{ic}")
    for fn in files(mod, "common/decisions/categories/*.txt"):
        for ck, _, cv in parse_file(fn):
            if isinstance(cv, list):
                for ic in values(cv, "icon"):
                    if f"GFX_decision_category_{ic}" not in sprites and ic not in sprites:
                        err(f"{os.path.relpath(fn, mod)}: category {ck} icon {ic} has no sprite GFX_decision_category_{ic}")

    # ---- modifiers in ideas, spirits and units -----------------------------------------------------------------------
    for fn in files(mod, "common/ideas/*.txt"):
        def f(k, op, v, p, fn=fn):
            if low(k) == "modifier" and isinstance(v, list) and "ideas" in [low(x) for x in p[:1]]:
                for mk, _, mv in v:
                    if mk and not G.modifier(mk) and mk not in M.modifiers:
                        err(f"{os.path.relpath(fn, mod)}: modifier {mk} is not one the game knows")
        walk(parse_file(fn), f)

    # ---- characters: traits, ideologies, portraits ---------------------------------------------------------------------
    for fn in files(mod, "common/characters/*.txt"):
        def f(k, op, v, p, fn=fn):
            lk = low(k)
            if lk == "traits" and isinstance(v, list):
                role = low(p[-1]) if p else None
                ok_types = {"field_marshal": {"field_marshal", "land", "all"}, "corps_commander": {"corps_commander", "land", "all"}}.get(role)
                for _, _, tv in v:
                    if isinstance(tv, str) and tv not in G.traits and tv not in M.traits:
                        err(f"{os.path.relpath(fn, mod)}: trait {tv} does not exist")
                    elif isinstance(tv, str) and ok_types and tv in G.trait_types and not (G.trait_types[tv] & ok_types):
                        err(f"{os.path.relpath(fn, mod)}: trait {tv} is a {'/'.join(sorted(G.trait_types[tv]))} trait, not for a {role}")
            elif lk == "ideology" and isinstance(v, str) and "country_leader" in [low(x) for x in p] and v not in IDEO_TYPES:
                err(f"{os.path.relpath(fn, mod)}: leader ideology {v} is not a sub-ideology in play")
            elif lk in ("large", "small") and isinstance(v, str) and R.uq(v).lower().endswith((".png", ".dds", ".tga")):
                pth = R.uq(v)
                if not os.path.isfile(os.path.join(mod, pth)) and pth not in G.all_files:
                    err(f"{os.path.relpath(fn, mod)}: portrait {pth} missing")
        walk(parse_file(fn), f)

    # ---- politics -----------------------------------------------------------------------------------------------
    ideos = set(IDEO)
    for g in sorted(ideos):   # the politics screen draws each group's icon by name
        if f"GFX_ideology_{g}_group" not in sprites:
            err(f"ideology {g} has no icon: no sprite GFX_ideology_{g}_group")
    for fn in files(mod, "history/countries/*.txt", "events/*.txt", "common/national_focus/*.txt", "common/decisions/*.txt",
                    "common/scripted_effects/*.txt", "common/on_actions/*.txt"):
        def f(k, op, v, p, fn=fn):
            lk = low(k)
            if lk == "ruling_party" and isinstance(v, str) and v not in ideos:
                err(f"{os.path.relpath(fn, mod)}: ruling_party {v} is not an ideology")
            elif lk == "set_popularities" and isinstance(v, list):
                for ik, _, _ in v:
                    if ik and ik not in ideos:
                        err(f"{os.path.relpath(fn, mod)}: popularity for unknown ideology {ik}")
            elif lk in ("add_popularity", "set_party_name") and isinstance(v, list):
                for ik in values(v, "ideology"):
                    if ik not in ideos:
                        err(f"{os.path.relpath(fn, mod)}: {k} for unknown ideology {ik}")
            elif lk == "promote_character" and isinstance(v, list):
                for ik in values(v, "ideology"):
                    if ik not in IDEO_TYPES:
                        err(f"{os.path.relpath(fn, mod)}: promote_character with unknown sub-ideology {ik}")
            elif lk == "ideology" and isinstance(v, str) and "country_leader" in [low(x) for x in p] and v not in IDEO_TYPES:
                err(f"{os.path.relpath(fn, mod)}: leader role with unknown sub-ideology {v}")
        walk(parse_file(fn), f)

    # ---- states: categories, buildings, resources ---------------------------------------------------------------
    cats = G.state_categories | M.state_categories
    blds = G.buildings | M.buildings
    vb_ = os.path.join(game_root, "map", "buildings.txt")
    if os.path.isfile(vb_):  # position types the game itself uses (floating_harbor is built in)
        blds |= {line.split(";")[1] for line in read(vb_).splitlines() if line.count(";") >= 6}
    res = G.resources | M.resources
    for fn in files(mod, "history/states/*.txt"):
        for sk, _, sv in parse_file(fn):
            if low(sk) != "state" or not isinstance(sv, list):
                continue
            for c in values(sv, "state_category"):
                if c not in cats:
                    err(f"{os.path.basename(fn)}: state category {c} unknown")
            for r in blocks(sv, "resources"):
                for rk, _, _ in r:
                    if rk not in res:
                        err(f"{os.path.basename(fn)}: resource {rk} unknown")

            def f(k, op, v, p, fn=fn):
                if p and low(p[-1]) == "buildings" and k and not k.isdigit() and k not in blds:
                    err(f"{os.path.basename(fn)}: building {k} unknown")
                if p and len(p) >= 2 and p[-2] == "buildings" and p[-1].isdigit() and k and k not in blds:
                    err(f"{os.path.basename(fn)}: province building {k} unknown")
            walk(sv, f)
    # the building limits s10 checks offline (cfg.py) must be the game's own: a state above them crashed 1.20.1 at start
    dpath = os.path.join(game_root, "common", "defines", "00_defines.lua")
    dtext = read(dpath) if os.path.isfile(dpath) else ""
    for name, mine in (("MAX_BUILDING_LEVELS", cfg.MAX_BUILDING_LEVELS), ("MAX_SHARED_SLOTS", cfg.MAX_SHARED_SLOTS)):
        m_ = re.search(r"\b%s\s*=\s*(\d+)" % name, dtext)
        if not m_:
            warn(f"defines: {name} not found in the game's 00_defines.lua")
        elif int(m_.group(1)) != mine:
            err(f"defines: the game's NBuildings.{name} is {m_.group(1)}, cfg.py says {mine}")
    # the unit defines the mod scales for brigade-sized units (cfg.UNIT_DEFINES_BASE) must start from the game's values
    for name, mine in cfg.UNIT_DEFINES_BASE.items():
        m_ = re.search(r"\b%s\s*=\s*(-?\d+)" % name.split(".")[1], dtext)
        if not m_:
            warn(f"defines: {name} not found in the game's 00_defines.lua")
        elif int(m_.group(1)) != mine:
            warn(f"defines: the game's {name} is {m_.group(1)}, cfg.UNIT_DEFINES_BASE says {mine}: the mod scales the wrong base value")
    # the supply defines the mod scales for its province density (cfg.SUPPLY_DEFINES_BASE) must start from the game's values
    for name, (mine, _) in cfg.SUPPLY_DEFINES_BASE.items():
        m_ = re.search(r"\b%s\s*=\s*([0-9.]+)" % name, dtext)
        if not m_:
            warn(f"defines: NSupply.{name} not found in the game's 00_defines.lua")
        elif abs(float(m_.group(1)) - mine) > 1e-9:
            warn(f"defines: the game's NSupply.{name} is {m_.group(1)}, cfg.SUPPLY_DEFINES_BASE says {mine}: the mod scales the wrong base value")
    caps = {}
    for fn in files(game_root, "common/buildings/*.txt"):
        for k, _, v in parse_file(fn):
            if low(k) == "buildings" and isinstance(v, list):
                for bk, _, bv in v:
                    if isinstance(bv, list):
                        for lc in blocks(bv, "level_cap"):
                            for ck in ("state_max", "province_max"):
                                for cv in values(lc, ck):
                                    caps[bk] = int(cv)
    for b, mine in cfg.BUILDING_CAP.items():
        if b in caps and caps[b] != mine:
            err(f"buildings: the game caps {b} at {caps[b]}, cfg.py says {mine}")
    gslots = {}
    for fn in files(game_root, "common/state_category/*.txt"):
        for k, _, v in parse_file(fn):
            if low(k) == "state_categories" and isinstance(v, list):
                for ck, _, cv in v:
                    if isinstance(cv, list):
                        for s_ in values(cv, "local_building_slots"):
                            gslots[ck] = int(s_)
    for c, mine in cfg.CATEGORY_SLOTS.items():
        if c in gslots and gslots[c] != mine:
            err(f"state category {c}: the game gives {gslots[c]} building slots, cfg.py says {mine}")
    notes.append(f"building limits: {cfg.MAX_BUILDING_LEVELS} levels, {cfg.MAX_SHARED_SLOTS} shared slots, {len(caps)} capped buildings, "
                 f"{len(gslots)} categories checked")
    bfile = os.path.join(mod, "map", "buildings.txt")
    if os.path.isfile(bfile):
        if read(bfile).endswith("\n"):
            err("map/buildings.txt ends with a newline: the game reads the empty last line as a bad entry")
        used = collections.Counter(line.split(";")[1] for line in read(bfile).splitlines() if line.count(";") >= 6)
        for b in used:
            if b not in blds:
                err(f"map/buildings.txt: building type {b} unknown ({used[b]} lines)")

    # ---- map: terrain, files ------------------------------------------------------------------------------------------
    dfile = os.path.join(mod, "map", "definition.csv")
    if os.path.isfile(dfile):
        terr = collections.Counter(line.split(";")[6] for line in read(dfile).splitlines() if line.count(";") >= 7)
        for t in terr:
            if t not in G.terrain:
                err(f"map/definition.csv: terrain {t} unknown ({terr[t]} provinces)")
    have_map = {os.path.relpath(p, os.path.join(mod, "map")).replace(os.sep, "/") for p in files(mod, "map/*") if os.path.isfile(p)}
    vanilla_map = {p for p in G.all_files if p.startswith("map/") and p.count("/") == 1} | {"map/" + x for x in G.map_files}
    generic = {"positions.txt", "cities.txt", "colors.txt", "seasons.txt"}  # empty or not tied to provinces: the game's own serve
    for p in sorted(vanilla_map):
        name = p.split("/", 1)[1]
        if name not in have_map and not name.startswith(".") and name not in generic and not name.endswith((".bmp", ".dds", ".png", ".tga")):
            warn(f"map/{name} is in the game but not in the mod (the game's own is used)")
    vb = os.path.join(game_root, "map", "buildings.txt")
    if os.path.isfile(vb) and os.path.isfile(bfile):
        vt = {line.split(";")[1] for line in read(vb).splitlines() if line.count(";") >= 6}
        mt = {line.split(";")[1] for line in read(bfile).splitlines() if line.count(";") >= 6}
        for t in sorted(vt - mt):
            err(f"map/buildings.txt: no positions for {t} (the game has them)")
        for t in sorted(mt - vt):
            warn(f"map/buildings.txt: positions for {t}, which the game's own map does not have")

    # ---- countries: graphical culture ------------------------------------------------------------------------------------
    for fn in files(mod, "common/countries/*.txt"):
        for k, _, v in parse_file(fn):
            if low(k) in ("graphical_culture", "graphical_culture_2d") and isinstance(v, str) and G.cultures and R.uq(v) not in G.cultures:
                err(f"{os.path.relpath(fn, mod)}: graphical culture {v} unknown")

    # ---- on_actions and defines ------------------------------------------------------------------------------------------
    for fn in files(mod, "common/on_actions/*.txt"):
        for k, _, v in parse_file(fn):
            if low(k) == "on_actions" and isinstance(v, list):
                for ok, _, ov in v:
                    if ok and ok not in G.on_actions and not re.fullmatch(r"on_(daily|weekly|monthly)_[A-Z][A-Z0-9]{2}", ok):
                        warn(f"{os.path.relpath(fn, mod)}: on_action {ok} is not used by the game's own files")
    for fn in files(mod, "common/defines/*.lua"):
        text = re.sub(r"--[^\n]*", "", read(fn))
        for t, k in re.findall(r"NDefines(?:_Graphics)?\.(\w+)\.(\w+)\s*=", text):
            if f"{t}.{k}" not in G.defines:
                err(f"{os.path.relpath(fn, mod)}: define {t}.{k} does not exist in the game")
        for k in re.findall(r"\bf\.(\w+)\s*=", text):  # the camera block: local f = NDefines_Graphics.NFrontend
            if f"NFrontend.{k}" not in G.defines:
                err(f"{os.path.relpath(fn, mod)}: define NFrontend.{k} does not exist in the game")

    # ---- every sprite the mod names ------------------------------------------------------------------------------------
    for fn in script_files + files(mod, "interface/*.gui", "common/units/*.txt"):
        for s_ in set(re.findall(r'"?\b(GFX_[\w\-\.]+)"?', read(fn))):
            if s_ not in sprites:
                err(f"{os.path.relpath(fn, mod)}: sprite {s_} does not exist")

    # ---- effects and triggers in the scripts ---------------------------------------------------------------------------
    for fn in files(mod, "common/on_actions/*.txt"):
        for k, _, v in parse_file(fn):
            if low(k) == "on_actions" and isinstance(v, list):
                for ok, _, ov in v:
                    if isinstance(ov, list):
                        for b in blocks(ov, "effect"):
                            W.effects(b, os.path.relpath(fn, mod))
                        for b in blocks(ov, "trigger"):
                            W.triggers(b, os.path.relpath(fn, mod))
    for fn in files(mod, "common/scripted_effects/*.txt"):
        for k, _, v in parse_file(fn):
            if isinstance(v, list):
                W.effects(v, os.path.relpath(fn, mod))
    for fn in files(mod, "common/decisions/*.txt"):
        for cat, _, cv in parse_file(fn):
            if isinstance(cv, list):
                for dk, _, dv in cv:
                    if isinstance(dv, list):
                        for key in ("allowed", "visible", "available", "cancel_trigger", "target_trigger", "target_root_trigger", "remove_trigger"):
                            for b in blocks(dv, key):
                                W.triggers(b, f"{os.path.relpath(fn, mod)}:{dk}")
                        for key in ("complete_effect", "remove_effect", "timeout_effect", "cancel_effect"):
                            for b in blocks(dv, key):
                                W.effects(b, f"{os.path.relpath(fn, mod)}:{dk}")
                        for b in blocks(dv, "ai_will_do"):
                            W.ai(b, f"{os.path.relpath(fn, mod)}:{dk}")
    for fn in files(mod, "common/scripted_localisation/*.txt"):   # the triggers that pick a text (the base areas' status)
        for k, _, v in parse_file(fn):
            if low(k) == "defined_text" and isinstance(v, list):
                for t in blocks(v, "text"):
                    for b in blocks(t, "trigger"):
                        W.triggers(b, f"{os.path.relpath(fn, mod)}:{(values(v, 'name') or ['?'])[0]}")
    for fn in files(mod, "events/*.txt"):
        for ek, _, ev in parse_file(fn):
            if isinstance(ev, list):
                eid = (values(ev, "id") or ["?"])[0]
                where = f"{os.path.relpath(fn, mod)}:{eid}"
                for b in blocks(ev, "trigger"):
                    W.triggers(b, where)
                for b in blocks(ev, "immediate") + blocks(ev, "after"):
                    W.effects(b, where)
                for o in blocks(ev, "option"):
                    W.effects([x for x in o if low(x[0]) not in ("name", "ai_chance", "trigger", "original_recipient_only")], where)
                    for b in blocks(o, "trigger"):
                        W.triggers(b, where)
                    for b in blocks(o, "ai_chance"):
                        W.ai(b, where)
                for b in blocks(ev, "mean_time_to_happen"):
                    W.ai(b, where)
    for fn in files(mod, "common/national_focus/*.txt"):
        for tk, _, tv in parse_file(fn):
            if isinstance(tv, list):
                for fk, _, fv in tv:
                    if low(fk) in ("focus", "shared_focus") and isinstance(fv, list):
                        fid = (values(fv, "id") or ["?"])[0]
                        where = f"{os.path.relpath(fn, mod)}:{fid}"
                        for key in ("available", "bypass", "allow_branch", "cancel"):
                            for b in blocks(fv, key):
                                W.triggers(b, where)
                        for key in ("completion_reward", "select_effect"):
                            for b in blocks(fv, key):
                                W.effects(b, where)
                        for b in blocks(fv, "ai_will_do"):
                            W.ai(b, where)
    for fn in files(mod, "common/ideas/*.txt"):
        for k, _, v in parse_file(fn):
            if low(k) == "ideas" and isinstance(v, list):
                for cat, _, cv in v:
                    if isinstance(cv, list):
                        for ik, _, iv in cv:
                            if isinstance(iv, list):
                                for key in ("allowed", "available", "visible", "cancel", "allowed_to_remove"):
                                    for b in blocks(iv, key):
                                        W.triggers(b, f"{os.path.relpath(fn, mod)}:{ik}")
                                for key in ("on_add", "on_remove"):
                                    for b in blocks(iv, key):
                                        W.effects(b, f"{os.path.relpath(fn, mod)}:{ik}")
    HISTORY_KEYS = {"capital", "oob", "set_naval_oob", "set_air_oob", "set_research_slots", "set_convoys", "set_stability", "set_war_support",
                    "set_technology", "set_politics", "set_popularities", "recruit_character", "retire_character", "add_ideas", "set_cosmetic_tag",
                    "drop_cosmetic_tag", "set_party_name", "add_political_power", "give_guarantee", "set_autonomy", "starting_train_buffer"}
    for fn in files(mod, "history/countries/*.txt"):
        for k, _, v in parse_file(fn):
            if isinstance(k, str) and re.fullmatch(r"\d{3,4}\.\d{1,2}\.\d{1,2}(\.\d+)?", k) and isinstance(v, list):
                W.effects([x for x in v if low(x[0]) not in HISTORY_KEYS], os.path.relpath(fn, mod))
            elif low(k) not in HISTORY_KEYS:
                W.effects([(k, _, v)], os.path.relpath(fn, mod))
    for fn in files(mod, "common/scripted_triggers/*.txt"):
        for k, _, v in parse_file(fn):
            if isinstance(v, list):
                W.triggers(v, f"{os.path.relpath(fn, mod)}:{k}")
    notes.append(f"script keys checked against the game's documentation: {W.seen}")

    # ---- designs (create_equipment_variant) and the air and naval orders of battle that use them ----------------------------
    made = collections.defaultdict(set)      # tag -> design names
    for fn in files(mod, "history/countries/*.txt"):
        tag = os.path.basename(fn)[:3]
        def f(k, op, v, p, fn=fn, tag=tag):
            if low(k) == "create_equipment_variant" and isinstance(v, list):
                ty, nm = (values(v, "type") or [None])[0], R.uq((values(v, "name") or [""])[0])
                made[tag].add(nm)
                if ty not in G.equipment:
                    err(f"{os.path.relpath(fn, mod)}: design {nm} is a {ty}, which is not equipment of the game")
                for b in blocks(v, "modules"):
                    for sk, _, mv in b:
                        if isinstance(mv, str) and mv != "empty" and mv not in G.modules:
                            err(f"{os.path.relpath(fn, mod)}: design {nm}: module {mv} does not exist")
        walk(parse_file(fn), f)
    n_wing = n_ship = 0
    for fn in files(mod, "history/units/*.txt"):
        rel = os.path.relpath(fn, mod)
        def f(k, op, v, p, rel=rel):
            nonlocal n_wing, n_ship
            if not (isinstance(v, list) and k):
                return
            if p[:1] == ("air_wings",) and len(p) == 2:
                n_wing += 1
                if k not in G.equipment:
                    err(f"{rel}: air wing of {k}, which is not equipment of the game")
                cr, vn = (values(v, "creator") or [None])[0], (values(v, "version_name") or [None])[0]
                if vn and R.uq(vn) not in made.get(R.uq(cr or ""), set()):
                    err(f"{rel}: air wing design {vn} by {cr} is not created in {cr}'s history")
            elif low(k) == "ship" and values(v, "pride_of_the_fleet") == ["yes"]:
                # the base game makes only battleships, battlecruisers and heavy cruisers the pride of the fleet;
                # 1.20.1 refused destroyers ("Setting a ship that can't become potf as potf") and took carriers
                dfn = (values(v, "definition") or [None])[0]
                if dfn not in ("battleship", "battle_cruiser", "heavy_cruiser", "carrier"):
                    err(f"{rel}: pride of the fleet is a {dfn}, which cannot be one")
            if low(k) == "equipment" and p and low(p[-1]) == "ship":
                n_ship += 1
                for ek, _, ev in v:
                    if ek not in G.equipment:
                        err(f"{rel}: ship of {ek}, which is not equipment of the game")
                    if isinstance(ev, list):
                        vn, ow = (values(ev, "version_name") or [None])[0], (values(ev, "owner") or [None])[0]
                        if vn and R.uq(vn) not in made.get(R.uq(ow or ""), set()):
                            err(f"{rel}: ship design {vn} is not created in {ow}'s history")
        walk(parse_file(fn), f)
    notes.append(f"{sum(len(x) for x in made.values())} designs; {n_wing} air wings and {n_ship} ships checked")
    # ships created and destroyed, and planes added, while the game runs (the American commitment, war.py): the equipment
    # exists, a design is one the creator's history makes, and ships are destroyed by an archetype (ship_hull_light ...)
    archetypes = set()
    for fn in files(game_root, "common/units/equipment/*.txt"):
        for k, _, v in parse_file(fn):
            if low(k) == "equipments" and isinstance(v, list):
                archetypes |= {ek for ek, _, ev in v if ek and isinstance(ev, list) and values(ev, "is_archetype") == ["yes"]}
    n_rt = 0
    for fn in files(mod, "common/scripted_effects/*.txt", "common/decisions/**/*.txt", "events/*.txt", "common/on_actions/*.txt"):
        rel = os.path.relpath(fn, mod)
        def f(k, op, v, p, rel=rel):
            nonlocal n_rt
            if not isinstance(v, list):
                return
            lk = low(k or "")
            if lk == "create_ship":
                n_rt += 1
                ty, vn = (values(v, "type") or [None])[0], (values(v, "equipment_variant") or [None])[0]
                cr = R.uq((values(v, "creator") or ["USA"])[0])
                if ty not in G.equipment:
                    err(f"{rel}: create_ship of {ty}, which is not equipment of the game")
                if vn and R.uq(vn) not in made.get(cr, set()):
                    err(f"{rel}: create_ship design {vn} is not created in {cr}'s history")
            elif lk == "destroy_ships":
                n_rt += 1
                ty = (values(v, "type") or [None])[0]
                if ty not in archetypes:
                    err(f"{rel}: destroy_ships of {ty}, which is not a ship archetype of the game ({sorted(a for a in archetypes if a.startswith('ship_hull'))[:5]} ...)")
            elif lk == "add_equipment_to_stockpile":
                vn, pr = (values(v, "variant_name") or [None])[0], (values(v, "producer") or [None])[0]
                if vn and pr:
                    n_rt += 1
                    if R.uq(vn) not in made.get(R.uq(pr), set()):
                        err(f"{rel}: equipment design {vn} by {pr} is not created in {pr}'s history")
        walk(parse_file(fn), f)
    notes.append(f"ships created or destroyed and designs added while the game runs: {n_rt} checked")

    # ---- formats the first launch (1.20.1) showed up ---------------------------------------------------------------------
    # sub-unit terrain blocks take only the keys the base game uses (it spells defence with a c: "defense" was an
    # "unexpected token")
    def terrain_blocks(root_):
        for fn in files(root_, "common/units/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "sub_units" and isinstance(v, list):
                    for sk, _, sv in v:
                        if isinstance(sv, list):
                            for tk, _, tv in sv:
                                if tk in G.terrain and isinstance(tv, list):
                                    yield fn, sk, tk, tv
    terr_keys = {x for _, _, _, tv in terrain_blocks(game_root) for x, _, _ in tv if x}
    for fn, sk, tk, tv in terrain_blocks(mod):
        for x, _, _ in tv:
            if x and x not in terr_keys:
                err(f"{os.path.relpath(fn, mod)}: {sk}, {tk}: {x} is not a key the game uses in a sub-unit's terrain block")
    # game rules: a rule takes the base game's rule keys, an option its option keys (a rule-level desc was rejected)
    rule_keys, opt_keys = set(), set()
    for fn in files(game_root, "common/game_rules/*.txt"):
        for rk, _, rv in parse_file(fn):
            if rk and isinstance(rv, list):
                rule_keys |= {x for x, _, _ in rv if x}
                opt_keys |= {x for b in blocks(rv, "option") + blocks(rv, "default") for x, _, _ in b if x}
    for fn in files(mod, "common/game_rules/*.txt"):
        for rk, _, rv in parse_file(fn):
            if rk and isinstance(rv, list):
                for x in sorted({x for x, _, _ in rv if x} - rule_keys):
                    err(f"{os.path.relpath(fn, mod)}: rule {rk} uses {x}, which the game's rules do not take")
                for x in sorted({x for b in blocks(rv, "option") + blocks(rv, "default") for x, _, _ in b if x} - opt_keys):
                    err(f"{os.path.relpath(fn, mod)}: an option of {rk} uses {x}, which the game's options do not take")
    # old-style planes (without By Blood Alone): whoever makes them (creator, else the owner) needs a technology that
    # unlocks that plane in its history ("does not have any equipment variant ... Could not set pool equipment")
    enables = collections.defaultdict(set)
    for tk, tv in G.techs.items():
        for b in blocks(tv, "enable_equipments"):
            for x, _, y in b:
                enables[x or y].add(tk)
    has_tech = collections.defaultdict(set)
    for fn in files(mod, "history/countries/*.txt"):
        tag_ = os.path.basename(fn)[:3]
        walk(parse_file(fn), lambda k, op, v, p, t_=tag_: has_tech[t_].add(k) if p and low(p[-1]) == "set_technology" and k else None)
    n_legacy = 0
    for fn in files(mod, "history/units/*.txt"):
        rel = os.path.relpath(fn, mod)
        for k, _, v in parse_file(fn):
            if low(k) != "air_wings" or not isinstance(v, list):
                continue
            for _, _, sv in v:
                for ek, _, ev in (sv if isinstance(sv, list) else []):
                    if ek in enables and isinstance(ev, list):
                        n_legacy += 1
                        maker = R.uq((values(ev, "creator") or values(ev, "owner") or [""])[0])
                        if not enables[ek] & has_tech[maker]:
                            err(f"{rel}: {ek} made by {maker}, whose history has none of {sorted(enables[ek])}")
    notes.append(f"old-style air wings checked: {n_legacy}; terrain keys {sorted(terr_keys)}")

    # ---- game rules: every has_game_rule names a rule and one of its options ---------------------------------------------
    rules = {}
    for root_ in (game_root, mod):
        for fn in files(root_, "common/game_rules/*.txt"):
            for rk, _, rv in parse_file(fn):
                if rk and isinstance(rv, list):
                    rules[rk] = {R.uq(x) for b in blocks(rv, "option") + blocks(rv, "default") for x in values(b, "name")}
    n_rule = 0
    for fn in files(mod, "common/**/*.txt", "events/*.txt", "history/**/*.txt"):
        def f(k, op, v, p, fn=fn):
            nonlocal n_rule
            if low(k) == "has_game_rule" and isinstance(v, list):
                n_rule += 1
                r_, o_ = (values(v, "rule") or [None])[0], (values(v, "option") or [None])[0]
                if r_ not in rules:
                    err(f"{os.path.relpath(fn, mod)}: has_game_rule names unknown rule {r_}")
                elif R.uq(o_) not in rules[r_]:
                    err(f"{os.path.relpath(fn, mod)}: game rule {r_} has no option {o_}")
        walk(parse_file(fn), f)
    notes.append(f"{n_rule} game-rule checks, {sum(1 for r_ in rules if r_.startswith('IC_'))} rules of the mod")

    # ---- the mod's own sprites: their pictures exist ----------------------------------------------------------------------
    for fn in files(mod, "interface/*.gfx"):
        for name_, tex in re.findall(r'name\s*=\s*"([^"]+)"\s*texturefile\s*=\s*"([^"]+)"', read(fn), flags=re.I):
            if not os.path.isfile(os.path.join(mod, tex)) and tex not in G.all_files:
                err(f"{os.path.relpath(fn, mod)}: sprite {name_} points at {tex}, which neither the mod nor the game has")

    # ---- the mod's own battalions: their icons. The game looks them up by the battalion's name (division designer, unit
    # view, tooltips); without them the icons are blank and error.log has "Couldnt find texticon: unit_<name>_icon_small".
    n_icons = 0
    for key in sorted(M.subunits - G.subunits):
        for spr in (f"GFX_unit_{key}_icon_medium", f"GFX_unit_{key}_icon_medium_white", f"GFX_unit_{key}_icon_small",
                    f"GFX_nato_unit_{key}_icon_small"):
            n_icons += 1
            if spr not in sprites:
                err(f"battalion {key}: no sprite {spr} (interface/*.gfx)")
    if M.subunits - G.subunits:
        notes.append(f"battalions of the mod's own: {len(M.subunits - G.subunits)}, {n_icons} icon sprites")

    # ---- loading-screen tips: a mod that replaces some must replace every one of the game's, or the game's still show --------
    game_tips = set()
    for fn in files(game_root, "localisation/english/*.yml"):
        game_tips |= set(re.findall(r"^\s*(LOADING_TIP_\d+):", read(fn), flags=re.M))
    mod_tips = set()
    for fn in files(mod, "localisation/**/*.yml"):
        mod_tips |= set(re.findall(r"^\s*(LOADING_TIP_\d+):", read(fn), flags=re.M))
    if mod_tips and game_tips - mod_tips:
        err(f"the mod replaces {len(mod_tips)} loading-screen tips but not {len(game_tips - mod_tips)} of the game's, e.g. {sorted(game_tips - mod_tips)[:3]}")
    if mod_tips:
        notes.append(f"loading-screen tips: the mod's in all {len(game_tips)} of the game's slots")

    # ---- events: every event fired exists ----------------------------------------------------------------------------------
    ev_ids = set()
    for fn in files(mod, "events/*.txt"):
        for ek, _, ev in parse_file(fn):
            if isinstance(ev, list) and low(ek) in ("country_event", "news_event", "state_event", "unit_leader_event", "operative_leader_event"):
                ev_ids |= set(values(ev, "id"))
    n_fire = 0
    for fn in script_files + files(mod, "common/scripted_triggers/*.txt"):
        def f(k, op, v, p, fn=fn):
            nonlocal n_fire
            if low(k) in ("country_event", "news_event", "state_event"):
                ids = values(v, "id") if isinstance(v, list) else [v]
                for i_ in ids:
                    n_fire += 1
                    if R.uq(i_) not in ev_ids:
                        err(f"{os.path.relpath(fn, mod)}: fires event {i_}, which the mod does not define")
        walk(parse_file(fn), f)
    notes.append(f"{len(ev_ids)} events, fired from {n_fire} places")
    for (kind, k), n in sorted(W.unknown.items()):
        warn(f"{W.where[(kind, k)]}: '{k}' is not a documented {kind} ({n}x)")

    # ---- name lists and division names ---------------------------------------------------------------------------------
    vtypes = set()
    for fn in files(game_root, "common/units/names_divisions/*.txt"):
        for k, _, v in parse_file(fn):
            if isinstance(v, list):
                for b in blocks(v, "division_types"):
                    vtypes |= {R.uq(x) for _, _, x in b if isinstance(x, str)}
    for fn in files(mod, "common/units/names_divisions/*.txt"):
        rel = os.path.relpath(fn, mod)
        for k, _, v in parse_file(fn):
            if not isinstance(v, list):
                continue
            keys = {low(x[0]) for x in v if x[0]}
            for need in ("name", "for_countries", "division_types", "fallback_name"):
                if need not in keys:
                    err(f"{rel}: {k} has no {need}")
            for b in blocks(v, "for_countries"):
                for _, _, t in b:
                    if isinstance(t, str) and t not in tags:
                        err(f"{rel}: {k} is for {t}, not a country of the mod")
            for b in blocks(v, "division_types"):
                for _, _, t in b:
                    if isinstance(t, str) and R.uq(t) not in vtypes:
                        err(f"{rel}: {k} division type {t} is not one the game uses")
            for fb in values(v, "fallback_name"):
                if "%d" not in fb and "%s" not in fb:
                    err(f"{rel}: {k} fallback name {fb} has no %d or %s")
            for b in blocks(v, "can_use"):
                W.triggers(b, f"{rel}:{k}")
    for fn in files(mod, "common/names/*.txt"):
        rel = os.path.relpath(fn, mod)
        for k, _, v in parse_file(fn):
            if k and k != "default" and k not in tags:
                err(f"{rel}: names for {k}, not a country of the mod")
            if isinstance(v, list):
                bad = {x[0] for x in v if x[0] and low(x[0]) not in ("male", "female", "surnames", "callsigns")}
                if bad:
                    err(f"{rel}: {k} has unknown keys {sorted(bad)}")

    # ---- orders of battle against the technologies each country has at each bookmark, as shipped and after retime_tech.py --
    # Every stockpile and production line (producer / creator), old-style plane and old-style ship (creator, else owner)
    # needs a technology that unlocks its equipment for that country at that date; otherwise the game says "does not have
    # any equipment variant" and leaves it out. The tech script replaces the short starting lists with longer ones dated by
    # each country's lag, so the check runs on both (1.20.1, December 2026: Thailand's 1954 rifles were missing after it).
    oob_tech_check(mod, game_root, G, tags)

    # ---- the tutorial: the game reads tutorial/tutorial.txt by name and looks up its places (crash, December 2026) -----------
    tut_mod = os.path.join(mod, "tutorial", "tutorial.txt")
    tut = tut_mod if os.path.isfile(tut_mod) else os.path.join(game_root, "tutorial", "tutorial.txt")
    if os.path.isfile(tut):
        import tutorial as TUT
        st_, pv_, tg_ = TUT.places(read(tut))
        mod_states = set()
        for fn in files(mod, "history/states/*.txt"):
            for k, _, v in parse_file(fn):
                if low(k) == "state" and isinstance(v, list):
                    mod_states |= {int(x) for x in values(v, "id") if str(x).isdigit()}
        mod_provs = set()
        if os.path.isfile(dfile):
            mod_provs = {int(line.split(";")[0]) for line in read(dfile).splitlines() if line.split(";")[0].isdigit()} - {0}
        who = "the mod's" if tut == tut_mod else "the game's (the mod ships none)"
        for s_ in sorted(st_ - mod_states):
            err(f"tutorial/tutorial.txt ({who}): state {s_} does not exist on this map")
        for p_ in sorted(pv_ - mod_provs):
            err(f"tutorial/tutorial.txt ({who}): province {p_} does not exist on this map")
        for t_ in sorted(tg_ - tags):
            err(f"tutorial/tutorial.txt ({who}): country {t_} is not in the mod")
        game_tut = os.path.join(game_root, "tutorial", "tutorial.txt")
        if os.path.isfile(game_tut) and read(game_tut).replace("\r\n", "\n") != TUT.BASE:
            warn(f"the game's tutorial/tutorial.txt is no longer the one tutorial.py keeps (base game {TUT.BASE_VERSION}): "
                 "copy it into tutorial.BASE and check build()'s replacements")
        notes.append(f"tutorial ({who}): {len(st_)} states, {len(pv_)} provinces, {len(tg_)} countries, all on the map"
                     if not (st_ - mod_states or pv_ - mod_provs or tg_ - tags) else "tutorial: see errors")

    # ---- base-game files for countries the mod does not have: the game gives them to everyone unless the mod empties them ---
    for folder, key in (("common/ai_navy/goals", "available_for"), ("common/ai_navy/fleet", "available_for"),
                        ("common/ai_navy/taskforce", "available_for"), ("common/units/names_railway_guns", "for_countries")):
        for fn in files(game_root, folder + "/*.txt"):
            rel = folder + "/" + os.path.basename(fn)
            lists = []
            walk(parse_file(fn), lambda k, op, v, p: lists.append({R.uq(y) for x, _, y in v if x is None and isinstance(y, str)})
                 if low(k) == key and isinstance(v, list) else None)
            if lists and all(lst and not (lst & tags) for lst in lists) and not os.path.isfile(os.path.join(mod, rel)):
                err(f"{rel}: the game's file names only countries the mod does not have ({sorted(set().union(*lists))}); "
                    "the game would give it to every country: the mod should ship an empty file of that name")

    # ---- base-game AI strategies, if the mod keeps them: the areas and strategic regions they name must exist ---------------
    replaced = set(re.findall(r'replace_path\s*=\s*"([^"]+)"', read(os.path.join(mod, "descriptor.mod")))) if os.path.isfile(
        os.path.join(mod, "descriptor.mod")) else set()
    mod_areas = set()
    for fn in files(mod, "common/ai_areas/*.txt"):
        for k, _, v in parse_file(fn):
            if low(k) == "areas" and isinstance(v, list):
                mod_areas |= {x for x, _, _ in v if x}
    n_regions = len(files(mod, "map/strategicregions/*.txt"))
    for folder in ("common/ai_strategy", "common/ai_strategy_plans"):
        if folder in replaced:
            continue
        for fn in files(game_root, folder + "/*.txt"):
            def f(k, op, v, p, fn=fn):
                if isinstance(v, list) and values(v, "type"):
                    ty, ids = values(v, "type")[0], values(v, "id")
                    if ty == "area_priority":
                        for a in ids:
                            if a not in mod_areas:
                                err(f"{os.path.relpath(fn, game_root)}: AI area {a} does not exist in the mod (its ai_areas replace the game's)")
                    elif ty in ("naval_avoid_region", "naval_convoy_raid_region", "strategic_air_importance") and ids:
                        for r_ in ids:
                            if r_.isdigit() and int(r_) > n_regions:
                                err(f"{os.path.relpath(fn, game_root)}: strategic region {r_} does not exist on this map")
            walk(parse_file(fn), f)

    # ---- the descriptor ----------------------------------------------------------------------------------------------------
    d = os.path.join(mod, "descriptor.mod")
    if os.path.isfile(d):
        t = read(d)
        m = re.search(r'supported_version\s*=\s*"([^"]+)"', t)
        gv = re.search(r'"rawVersion"\s*:\s*"([\d.]+)"', read(os.path.join(game_root, "launcher-settings.json"))) if os.path.isfile(
            os.path.join(game_root, "launcher-settings.json")) else None
        if m and gv and not gv.group(1).startswith(m.group(1).rstrip("*").rstrip(".")):
            err(f"descriptor.mod supports {m.group(1)}, the game is {gv.group(1)}")
        for rp in re.findall(r'replace_path\s*=\s*"([^"]+)"', t):
            if not os.path.isdir(os.path.join(game_root, rp)) and not any(p.startswith(rp + "/") for p in G.all_files):
                notes.append(f"descriptor.mod: replace_path {rp} is not in the game files checked (harmless)")
    return G, M


def main():
    import cfg
    mod = sys.argv[1] if len(sys.argv) > 1 else cfg.MOD
    game = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("HOI4_GAME", os.path.join(cfg.ROOT, "vanilla"))
    check(mod, game)
    print("=" * 78)
    for n in notes:
        print("  info:", n)
    for w_ in warnings[:150]:
        print("  WARNING:", w_)
    if len(warnings) > 150:
        print(f"  ... and {len(warnings) - 150} more warnings")
    for e in errors[:150]:
        print("  ERROR:", e)
    if len(errors) > 150:
        print(f"  ... and {len(errors) - 150} more errors")
    print(f"RESULT: {len(errors)} errors, {len(warnings)} warnings")
    return len(errors)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
