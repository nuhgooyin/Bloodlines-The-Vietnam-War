"""Stage 12: run the shipped retime_tech.py against a mock Hearts of Iron IV installation and check what it writes.

The mock follows the base game's file layout and script style (row variables, paths, AI date conditions, DLC branch
gates, alternatives, doctrines, sub-technologies, never-researchable techs, CRLF and BOM files, a defines file, year
labels in the tech-tree interface file and one label given through localisation). The mod copy is the real build."""
import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys

from cfg import BUILD, MOD_NAME

T = "/tmp/retime_test"
fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


# =============================== the mock installation ==========================================================
FOLDER = {}


def tech(name, year, folder, leads=(), extra="", row=None):
    FOLDER[name] = folder
    paths = "".join(f"\n\t\tpath = {{ leads_to_tech = {c} research_cost_coeff = 1 }}" for c in leads)
    if year is None:
        return f"""
	{name} = {{{paths}
		research_cost = 1
		folder = {{ name = {folder} position = {{ x = 1 y = 1 }} }}
	}}
"""
    return f"""
	{name} = {{{paths}
		research_cost = 1.5
		start_year = {year}
		folder = {{
			name = {folder}
			position = {{ x = 2 y = @{row or year} }}
		}}
		categories = {{ {name}_cat }}{extra}
		ai_will_do = {{
			factor = 1
			modifier = {{ factor = 2 date > {year}.6.1 }}
			modifier = {{
				factor = 0.25
				date < "{year - 1}.1.1"
			}}
		}}
	}}
"""


def techfile(*techs):
    rows = "\n".join(f"\t@{y} = {i * 2}" for i, y in enumerate((1918, 1922, 1933, 1936, 1938, 1939, 1940, 1941, 1942, 1943)))
    return "technologies = {\n" + rows + "\n" + "".join(techs) + "}\n"


NSB = '\n\t\tallow_branch = {\n\t\t\thas_dlc = "No Step Back"\n\t\t}'
NOT_NSB = '\n\t\tallow_branch = { NOT = { has_dlc = "No Step Back" } }'
MOCK = {
    "common/technologies/infantry.txt": (techfile(
        tech("infantry_weapons", 1918, "infantry_folder", ["infantry_weapons1", "infantry_at", "improved_infantry_weapons", "support_weapons", "motorised_infantry", "special_forces_a", "special_forces_b"]),
        tech("improved_infantry_weapons", 1936, "infantry_folder", ["improved_infantry_weapons_2"]),
        tech("improved_infantry_weapons_2", 1940, "infantry_folder"),
        tech("infantry_weapons1", 1939, "infantry_folder", ["infantry_weapons2"]),
        tech("infantry_weapons2", 1942, "infantry_folder"),
        tech("infantry_at", 1938, "infantry_folder", ["infantry_at2"]),
        tech("infantry_at2", 1943, "infantry_folder"),
        tech("support_weapons", 1936, "infantry_folder", ["support_weapons2", "night_vision"]),
        tech("support_weapons2", 1939, "infantry_folder"),
        tech("motorised_infantry", 1936, "infantry_folder"),
        tech("special_forces_a", 1940, "infantry_folder", ["sf_child", "ranger_training"], "\n\t\txor = { special_forces_b }"),
        tech("special_forces_b", 1940, "infantry_folder", [], "\n\t\txor = { special_forces_a }"),
        tech("sf_child", 1941, "infantry_folder"),
        tech("ranger_training", 1938, "infantry_folder"),
        tech("secret_test", 1938, "infantry_folder", [], "\n\t\tallow = {\n\t\t\talways = no\n\t\t}"),
        tech("night_vision", 1940, "infantry_folder", [], "\n\t\tsub_technologies = {\n\t\t\tnight_vision_a\n\t\t\tnight_vision_b\n\t\t}"),
        tech("night_vision_a", 1941, "infantry_folder"),
        tech("night_vision_b", 1941, "infantry_folder"),
        tech("paratroopers", 1936, "infantry_folder", [], "\n\t\tallow = { NOT = { has_country_flag = no_paras } }"),
        tech("marines", 1936, "infantry_folder"),
    ), "bom-crlf"),
    "common/technologies/support.txt": (techfile(
        tech("tech_support", 1936, "support_folder", ["tech_engineers", "tech_recon"]),
        tech("tech_engineers", 1936, "support_folder", ["tech_engineers2"]),
        tech("tech_engineers2", 1939, "support_folder"),
        tech("tech_recon", 1936, "support_folder", ["tech_recon2", "ranger_training"]),
        tech("tech_recon2", 1939, "support_folder"),
        tech("tech_field_hospital", 1936, "support_folder"),
        tech("tech_logistics_company", 1936, "support_folder"),
    ), ""),
    "common/technologies/artillery.txt": (techfile(
        tech("gw_artillery", 1918, "artillery_folder", ["interwar_artillery"]),
        tech("interwar_artillery", 1936, "artillery_folder", ["artillery1"]),
        tech("artillery1", 1938, "artillery_folder", ["artillery2"]),
        tech("artillery2", 1940, "artillery_folder", ["artillery3"]),
        tech("artillery3", 1942, "artillery_folder"),
    ), "crlf"),
    "common/technologies/NSB_armor.txt": (techfile(
        tech("gwtank_chassis", 1918, "armour_folder", ["basic_light_tank_chassis"], NSB),
        tech("basic_light_tank_chassis", 1936, "armour_folder", ["improved_light_tank_chassis"]),
        tech("improved_light_tank_chassis", 1940, "armour_folder"),
    ), ""),
    "common/technologies/armor.txt": (techfile(
        tech("gwtank", 1918, "armour_folder", ["basic_light_tank"], NOT_NSB),
        tech("basic_light_tank", 1936, "armour_folder"),
    ), ""),
    "common/technologies/industry.txt": (techfile(
        tech("basic_machine_tools", 1936, "industry_folder", ["improved_machine_tools"]),
        tech("improved_machine_tools", 1940, "industry_folder"),
        tech("concentrated_industry", 1936, "industry_folder", [], "\n\t\tXOR = {\n\t\t\tdispersed_industry\n\t\t}"),
        tech("dispersed_industry", 1936, "industry_folder", [], "\n\t\tXOR = { concentrated_industry }"),
        tech("construction1", 1936, "industry_folder", ["construction2"]),
        tech("construction2", 1939, "industry_folder"),
    ), ""),
    "common/technologies/electronic_mechanical_engineering.txt": (techfile(
        tech("electronic_engineering", 1936, "electronics_folder", ["radio", "mechanical_computing"]),
        tech("mechanical_computing", None, "electronics_folder", ["computing_machine"]),
        tech("computing_machine", 1941, "electronics_folder"),
        tech("radio", 1938, "electronics_folder", ["radio_detection"]),
        tech("radio_detection", 1939, "electronics_folder"),
    ), ""),
    "common/technologies/air_techs.txt": (techfile(
        tech("early_fighter", 1933, "air_techs_folder", ["fighter1"]),
        tech("fighter1", 1936, "air_techs_folder", ["fighter2"]),
        tech("fighter2", 1940, "air_techs_folder"),
    ), ""),
    "common/technologies/naval.txt": (techfile(
        tech("early_destroyer", 1922, "naval_folder", ["basic_destroyer"]),
        tech("basic_destroyer", 1936, "naval_folder", ["improved_destroyer"]),
        tech("improved_destroyer", 1940, "naval_folder"),
    ), ""),
    "common/technologies/land_doctrine.txt": ("""technologies = {
	mobile_warfare = {
		doctrine = yes
		xor = { superior_firepower }
		path = { leads_to_tech = delay research_cost_coeff = 1 }
		folder = { name = land_doctrine_folder position = { x = 0 y = 0 } }
		categories = { land_doctrine }
	}
	superior_firepower = {
		doctrine = yes
		xor = { mobile_warfare }
		folder = { name = land_doctrine_folder position = { x = 4 y = 0 } }
	}
	delay = {
		doctrine = yes
		folder = { name = land_doctrine_folder position = { x = 0 y = 2 } }
	}
}
""", ""),
    "common/technologies/secret.txt": (techfile(tech("rocket_engines", 1940, "secret_weapons_folder")), ""),
    "common/units/equipment/infantry.txt": ("""equipments = {
	infantry_equipment = {
		year = 1918
		is_archetype = yes
		picture = archetype_infantry_equipment
		reliability = 0.9
	}
	infantry_equipment_0 = { year = 1918 archetype = infantry_equipment }
	infantry_equipment_1 = {
		year = 1936
		archetype = infantry_equipment
		parent = infantry_equipment_0
	}
	infantry_equipment_2 = { year = 1939 archetype = infantry_equipment parent = infantry_equipment_1 }
	infantry_equipment_3 = { year = 1942 archetype = infantry_equipment parent = infantry_equipment_2 }
}
""", "crlf"),
    "common/units/equipment/artillery.txt": ("""equipments = {
	artillery_equipment = { year = 1918 is_archetype = yes }
	artillery_equipment_1 = { year = 1934 archetype = artillery_equipment }
}
""", ""),
    "common/units/equipment/modules/00_tank_modules.txt": ("modules = { tank_light_main_armament = { year = 1936 } }\n", ""),
    "interface/countrytechtreeview.gui": ("""guiTypes = {
	containerWindowType = {
		name = "infantry_folder"
		position = { x = 0 y = 0 }
		instantTextBoxType = {
			name = "year1"
			position = { x = 5 y = 40 }
			font = "hoi_20bs"
			text = "1918"
			maxWidth = 60
		}
		instantTextBoxType = { name = "year2" position = { x = 5 y = 140 } text = "1936" }
		instantTextBoxType = { name = "year3" position = { x = 5 y = 240 } text = 1938 }
		buttonType = { name = "year5" position = { x = 5 y = 440 } buttonText = "1942" }
		instantTextBoxType = { name = "year4" position = { x = 5 y = 340 } text = "TECH_YEAR_1940" }
		instantTextBoxType = { name = "title" position = { x = 1936 y = 4 } text = "INFANTRY_FOLDER_TITLE" }
		iconType = { name = "bg" spriteType = "GFX_tech_bg_1936" position = { x = 0 y = 1936 } }
		instantTextBoxType = { name = "count" text = "2000" }
	}
}
""", "bom"),
    "interface/topbar.gui": ('guiTypes = { instantTextBoxType = { name = "y" text = "1936" } }\n', ""),
    "localisation/english/technology_l_english.yml": ('l_english:\n TECH_YEAR_1940:0 "1940"\n INFANTRY_FOLDER_TITLE:0 "Infantry"\n BOOKMARK_YEAR:0 "1936"\n', "bom"),
    "common/defines/00_defines.lua": ("""NDefines = {

NGame = {
	START_DATE = "1936.1.1.12",
	END_DATE = "1949.1.1.1",
},

NTechnology = {
	MAX_SUBTECHS = 3,							-- Max number of sub technologies a technology can have.
	BASE_RESEARCH_POINTS_SAVED = 30.0,		-- Base amount of research points a country can save per slot.
	BASE_YEAR_AHEAD_PENALTY_FACTOR = 2,		-- Base year ahead penalty
	BASE_TECH_COST = 100,					-- Base cost for a tech. multiplied with tech cost
	MIN_RESEARCH_SPEED = 0.1,
},

}
""", ""),
    "launcher-settings.json": ('{\n "gameId": "hoi4",\n "version": "v1.20.1.0 (724a)",\n "rawVersion": "1.20.1"\n}\n', ""),
}
YEARS = {}  # tech -> base-game year, read back from MOCK
for rel, (txt, _) in MOCK.items():
    if rel.startswith("common/technologies"):
        for m in re.finditer(r"^\t(\w+) = \{\n(?:(?!\t\}\n).*\n)*?\t\tstart_year = (\d{4})", txt, re.M):
            YEARS[m.group(1)] = int(m.group(2))


def make_game(root):
    for rel, (txt, style) in MOCK.items():
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        data = (txt.replace("\n", "\r\n") if "crlf" in style else txt).encode("utf-8")
        with open(p, "wb") as f:
            f.write((b"\xef\xbb\xbf" if "bom" in style else b"") + data)


def snapshot(root, skip=()):
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            rel = os.path.relpath(p, root)
            if rel not in skip:
                out[rel] = hashlib.sha1(open(p, "rb").read()).hexdigest()
    return out


def load_script(path):
    sys.dont_write_bytecode = True  # no __pycache__ next to the shipped script
    spec = importlib.util.spec_from_file_location("retime_tech_under_test", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def blocks_of(mod, rt):
    """{"TAG YEAR": text between the markers} over all country files."""
    out = {}
    for fn in os.listdir(os.path.join(mod, "history", "countries")):
        t = open(os.path.join(mod, "history", "countries", fn), encoding="utf-8").read().replace("\r\n", "\n")
        for m in rt.BLOCK_RE.finditer(t):
            out[f"{m.group(2)} {m.group(3)}"] = m.group(4)
    return out


def parse_blocks(body, rt):
    """(plain techs, {limit text: techs}) from a block, by parsing it as script."""
    items = rt.parse(body)
    plain, gated = set(), {}
    for k, _, v in items:
        if k == "set_technology":
            plain |= {kk for kk, _, vv in v if kk}
        elif k == "if":
            lim = [vv for kk, _, vv in v if kk == "limit"][0]
            key = rt.dump(lim)
            for kk, _, vv in v:
                if kk == "set_technology":
                    gated.setdefault(key, set()).update(x for x, _, _ in vv if x)
    return plain, gated


def main():
    shutil.rmtree(T, ignore_errors=True)
    game = os.path.join(T, "Hearts of Iron IV")
    make_game(game)
    work = os.path.join(T, "mod")
    os.makedirs(work)
    shutil.copytree(os.path.join(BUILD, MOD_NAME), os.path.join(work, MOD_NAME))
    shutil.copy(os.path.join(BUILD, "retime_tech.py"), work)
    mod = os.path.join(work, MOD_NAME)
    rt = load_script(os.path.join(work, "retime_tech.py"))
    S, A = rt.SPEC, rt.SPEC["anchors"]
    before = snapshot(mod)
    logs = []

    # ---- the calendar itself --------------------------------------------------------------------------------------
    for y_old, y_new in ((1918, 1945), (1936, 1950), (1937, 1953), (1939, 1958), (1941, 1963), (1943, 1968), (1946, 1975)):
        check(rt.new_year(y_old, A) == y_new, f"calendar: {y_old} -> {rt.new_year(y_old, A)}, wanted {y_new}")
    check(rt.new_date(1939, 1, 1, A) == (1957, 7, 1), f"date 1939.1.1 -> {rt.new_date(1939, 1, 1, A)}")
    check(all(rt.new_year(y, A) <= rt.new_year(y + 1, A) for y in range(1900, 1960)), "calendar not monotonic")

    # ---- locating: the game nested inside an app bundle, and the mod next to the script --------------------------
    nest = os.path.join(T, "nested", "Hearts of Iron IV", "hoi4.app", "Contents", "Resources")
    os.makedirs(os.path.join(nest, "common", "technologies"))
    check(rt.game_data(os.path.join(T, "nested", "Hearts of Iron IV")) == nest, "game folder inside an app bundle not found")
    check(rt.find_mod(mod, S) == mod, "find_mod with --mod")
    check(rt.find_mod(game, S) is None, "the game folder taken for the mod")

    # ---- a dry run writes nothing -----------------------------------------------------------------------------------
    rt.run(game, mod, S, dry=True, log=logs.append)
    check(snapshot(mod) == before, "dry run changed files")

    # ---- the run --------------------------------------------------------------------------------------------------
    res = rt.run(game, mod, S, log=logs.append)
    check(not res["problems"], f"problems reported: {res['problems']}")
    for rel, (txt, style) in MOCK.items():
        if rel.startswith("common/technologies/"):
            p = os.path.join(mod, *rel.split("/"))
            check(os.path.isfile(p), f"{rel} not written")
            raw = open(p, "rb").read()
            check(raw.startswith(b"\xef\xbb\xbf") == ("bom" in style), f"{rel}: BOM not kept")
            check((b"\r\n" in raw) == ("crlf" in style), f"{rel}: line endings not kept")
            out = raw.decode("utf-8-sig")
            for m in re.finditer(r"^\t(\w+) = \{\n(?:(?!\t\}\n).*\n)*?\t\tstart_year = (\d{4})", out.replace("\r\n", "\n"), re.M):
                old_y = YEARS[m.group(1)]
                check(int(m.group(2)) == rt.new_year(old_y, A), f"{m.group(1)}: start_year {m.group(2)}, wanted {rt.new_year(old_y, A)}")
                ny, nm, nd = rt.new_date(old_y, 6, 1, A)
                check(f"date > {ny}.{nm}.{nd}" in out, f"{m.group(1)}: AI date not moved")
            if "@1918 = 0" in txt:
                check(re.search(r"^\t@1918 = 0", out.replace("\r\n", "\n"), re.M) is not None, f"{rel}: row variables changed")
            check(out.replace("\r\n", "\n").count("{") == txt.count("{") and out.replace("\r\n", "\n").count("}") == txt.count("}"), f"{rel}: braces changed")
    eq = open(os.path.join(mod, "common", "units", "equipment", "infantry.txt"), encoding="utf-8").read().replace("\r\n", "\n")
    check(re.findall(r"year = (\d+)", eq) == [str(rt.new_year(y, A)) for y in (1918, 1918, 1936, 1939, 1942)], f"equipment years: {re.findall(r'year = (\\d+)', eq)}")
    check(not os.path.exists(os.path.join(mod, "common", "units", "equipment", "modules")), "equipment modules copied")
    gui = open(os.path.join(mod, "interface", "countrytechtreeview.gui"), "rb").read()
    check(gui.startswith(b"\xef\xbb\xbf"), "gui BOM lost")
    gui = gui.decode("utf-8-sig")
    check('text = "1945"' in gui and 'text = "1950"' in gui and "text = 1955" in gui and 'buttonText = "1965"' in gui, "gui year labels not moved")
    check('text = "TECH_YEAR_1940"' in gui and "x = 1936" in gui and "y = 1936" in gui and "GFX_tech_bg_1936" in gui and 'text = "2000"' in gui,
          "gui changed beyond the labels")
    check(not os.path.exists(os.path.join(mod, "interface", "topbar.gui")), "non-tech gui copied")
    loc = open(os.path.join(mod, *rt.YEAR_LOC_FILE.split("/")), "rb").read()
    check(loc.startswith(b"\xef\xbb\xbf") and b'TECH_YEAR_1940:0 "1960"' in loc and b"BOOKMARK_YEAR" not in loc and b"INFANTRY_FOLDER_TITLE" not in loc,
          f"year label localisation: {loc!r}")
    pace = open(os.path.join(mod, *rt.PACE_FILE.split("/")), encoding="utf-8").read()
    check("BASE_TECH_COST = 250\t" in pace and "BASE_YEAR_AHEAD_PENALTY_FACTOR = 0.8\t" in pace, f"pace defines: {pace}")

    # ---- starting technologies ------------------------------------------------------------------------------------
    B = blocks_of(mod, rt)
    check(set(B) == set(S["fallback"]), "starting-technology blocks missing after the run")
    got = {k: parse_blocks(v, rt) for k, v in B.items()}
    never = {"special_forces_a", "special_forces_b", "sf_child", "secret_test", "night_vision_a", "night_vision_b", "concentrated_industry",
             "dispersed_industry", "mobile_warfare", "superior_firepower", "delay", "rocket_engines"}
    group = {n: rt.folder_group(f) for n, f in FOLDER.items()}
    group.update(mobile_warfare="doctrine", superior_firepower="doctrine", delay="doctrine")
    check(group["early_fighter"] == "air" and group["early_destroyer"] == "naval" and group["gwtank"] == "armor" and group["tech_recon"] == "land"
          and group["construction1"] == "industry" and group["radio"] == "electronics" and group["rocket_engines"] == "other", "folder groups")
    # the mod's own short lists up to each date are always in (its orders of battle are built on them); the lag rule is
    # for everything else
    fb_cum = {}
    for key in got:
        tag, year = key.split()
        fb_cum[key] = {n for k2, ns in S["fallback"].items() if k2.split()[0] == tag and int(k2.split()[1]) <= int(year) for n in ns}
    for key, (plain, gated) in got.items():
        tag, year = key.split()
        allg = set().union(*gated.values()) if gated else set()
        every = plain | allg
        check(not (every & never), f"{key}: gives {sorted(every & never)}")
        lags = S["lags"][tag]
        for n in every:
            if n in YEARS and n not in S["floor"][tag] and n not in fb_cum[key]:
                lag = lags.get(group[n])
                check(lag is not None and rt.new_year(YEARS[n], A) <= int(year) - lag, f"{key}: {n} ({rt.new_year(YEARS[n], A)}) is past its date")
        for lim, ns in gated.items():
            for n in ns:
                if n.startswith(("gwtank_chassis", "basic_light_tank_chassis", "improved_light_tank_chassis")):
                    check(lim == 'has_dlc = "No Step Back"', f"{key}: {n} under {lim}")
                if n in ("gwtank", "basic_light_tank"):
                    check(lim == 'NOT = { has_dlc = "No Step Back" }', f"{key}: {n} under {lim}")
                if n == "paratroopers":
                    check(lim == "NOT = { has_country_flag = no_paras }", f"{key}: paratroopers under {lim}")
    cum = {}
    for key in sorted(got, key=lambda k: (k.split()[0], k.split()[1])):
        tag = key.split()[0]
        plain, gated = got[key]
        cum[tag] = cum.get(tag, set()) | plain | (set().union(*gated.values()) if gated else set())
        cum[key] = set(cum[tag])
    check("mechanical_computing" in cum["USA 1954"] and "computing_machine" not in cum["USA 1954"] and "computing_machine" in cum["USA 1963"],
          "a technology without a year should come with its parent")
    check({"improved_infantry_weapons", "support_weapons", "interwar_artillery", "basic_machine_tools", "electronic_engineering", "fighter1",
           "basic_destroyer", "paratroopers", "basic_light_tank_chassis", "basic_light_tank"} <= cum["USA 1954"], f"USA 1954: {sorted(cum['USA 1954'])}")
    for key in got:
        missing = {n for n in fb_cum[key] if n in group} - cum[key]
        check(not missing, f"{key}: the mod's own list is not all in: {sorted(missing)}")
    check(not (({"infantry_weapons1", "infantry_at"} - fb_cum["USA 1954"]) & cum["USA 1954"]), "USA 1954 has 1955+ technologies")
    check({"infantry_weapons1", "infantry_at", "ranger_training", "night_vision", "improved_light_tank_chassis", "radio_detection", "fighter2",
           "improved_destroyer", "artillery2"} <= cum["USA 1963"], f"USA 1963: {sorted(cum['USA 1963'])}")
    check(not (({"infantry_weapons2", "artillery3"} - fb_cum["USA 1963"]) & cum["USA 1963"]), "USA 1963 has 1965 technologies")
    check({"infantry_weapons2", "infantry_at2", "artillery3"} <= cum["USA 1968"], "USA 1968 incomplete")
    for t_ in ("NLF", "PTL", "KHR"):
        for y in ("1954", "1963", "1968"):
            bad = {n for n in cum[f"{t_} {y}"] if group.get(n) not in ("land",)}
            check(not bad, f"{t_} {y} has non-land technologies {sorted(bad)}")
    for t_ in ("NLF", "PTL", "KHR"):
        check(not ({"motorised_infantry", "paratroopers"} & cum[f"{t_} 1968"]), f"{t_} has vehicles or paratroopers")
    check({"motorised_infantry", "paratroopers"} <= cum["RVN 1968"], "RVN 1968 lacks motorised infantry or paratroopers")
    check("improved_infantry_weapons" not in cum["NLF 1954"] and "infantry_at" in cum["NLF 1963"] and "artillery3" not in cum["NLF 1968"],
          f"NLF lag wrong: {sorted(cum['NLF 1968'])}")
    check(cum["USA 1954"] >= set(S["floor"]["USA"]) and cum["NLF 1954"] >= set(S["floor"]["NLF"]), "floor missing")
    usa = open(os.path.join(mod, "history", "countries", "USA - United States.txt"), encoding="utf-8").read()
    check("\tinfantry_weapons1 = 1\t# 1958" in usa.replace("\r\n", "\n"), "new year not noted next to the technology")

    # ---- the whole mod still validates ----------------------------------------------------------------------------
    r = subprocess.run([sys.executable, "s10_validate.py", mod], capture_output=True, text=True)
    check("RESULT: 0 errors" in r.stdout, "validator on the re-dated mod: " + r.stdout[-800:] + r.stderr[-800:])

    # ---- running again changes nothing (but the time stamps) ---------------------------------------------------------
    skip = {rt.MANIFEST, rt.REPORT}
    first = snapshot(mod, skip)
    rt.run(game, mod, S, log=logs.append)
    check(snapshot(mod, skip) == first, "second run changed files")

    # ---- --pace 1 and --no-era -------------------------------------------------------------------------------------
    rt.run(game, mod, S, pace=1, era=False, log=logs.append)
    check(not os.path.exists(os.path.join(mod, *rt.PACE_FILE.split("/"))), "--pace 1 left the pace file")
    nb = blocks_of(mod, rt)
    check(all(nb[k] == "".join(re.match(r"[ \t]*", nb[k]).group(0) + x + "\n" for x in rt.fallback_lines(S, k)) for k in nb), "--no-era did not restore the lists")
    check(os.path.isfile(os.path.join(mod, "common", "technologies", "infantry.txt")), "--no-era dropped the re-dated files")

    # ---- --undo: back to the shipped mod, byte for byte ---------------------------------------------------------------
    rt.run(game, mod, S, log=logs.append)
    rt.run(None, mod, S, undo=True, log=logs.append)
    after = snapshot(mod)
    check(after == before, "undo left differences: " + str(sorted(set(after.items()) ^ set(before.items()))[:6]))

    # ---- the mod's own copy of a game file is never overwritten ----------------------------------------------------------
    own = os.path.join(mod, "common", "units", "equipment", "infantry.txt")
    os.makedirs(os.path.dirname(own), exist_ok=True)
    open(own, "w").write("# the mod's own\n")
    res = rt.run(game, mod, S, log=logs.append)
    check(open(own).read() == "# the mod's own\n" and any("own copy" in p for p in res["problems"]), "the mod's own file was overwritten")
    rt.run(None, mod, S, undo=True, log=logs.append)
    check(os.path.isfile(own), "undo removed the mod's own file")
    os.remove(own)
    for d in (os.path.dirname(own), os.path.dirname(os.path.dirname(own))):
        if os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)

    # ---- technologies the game does not have are reported -------------------------------------------------------------
    S2 = dict(S, floor=dict(S["floor"], USA=S["floor"]["USA"] + ["not_a_technology"]))
    res = rt.run(game, mod, S2, dry=True, log=logs.append)
    check(any("not_a_technology" in p for p in res["problems"]), "missing technology not reported")

    # ---- the command line, as Dan will run it ---------------------------------------------------------------------------
    r = subprocess.run([sys.executable, os.path.join(work, "retime_tech.py"), "--game", game, "--dry-run"], capture_output=True, text=True, cwd=T)
    check(r.returncode == 0 and "Dry run" in r.stdout and "1945  1950  1953" in r.stdout, "command line: " + r.stdout[-600:] + r.stderr[-600:])
    r = subprocess.run([sys.executable, os.path.join(work, "retime_tech.py"), "--game", game], capture_output=True, text=True, cwd=T)
    check(r.returncode == 0 and "Wrote" in r.stdout, "command line run: " + r.stdout[-600:] + r.stderr[-600:])
    r = subprocess.run([sys.executable, os.path.join(work, "retime_tech.py"), "--undo"], capture_output=True, text=True, cwd=T)
    check(r.returncode == 0 and snapshot(mod) == before, "command line undo: " + r.stdout[-600:] + r.stderr[-600:])
    r = subprocess.run([sys.executable, os.path.join(work, "retime_tech.py"), "--game", os.path.join(T, "nowhere")], capture_output=True, text=True, cwd=T)
    check(r.returncode == 1 and "not found" in r.stdout, "bad game folder not reported")

    print("\n".join("  log: " + x for x in logs[:14]))
    for f_ in fails:
        print("  FAIL:", f_)
    print(f"RESULT: {len(fails)} failures")
    return len(fails)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
