"""Air forces and navies (0.4.3), for both the base game and the DLC that change them.

Air: with By Blood Alone the planes are airframes with designs (create_equipment_variant, by the country that builds
them: the United States or China); without it the old plane types (fighter_equipment_2 ...). Navy: with Man the Guns
the ships are hulls with designs; without it the old ship types (destroyer_2 ...). Each country's history picks the
branch with has_dlc, as the base game's own history files do. Designs and technologies were checked against the 1.20
game files (hull slots, module categories, the technologies that unlock them); s13 checks them again.

Calendar: the mod's technology calendar puts 1954 at about the base game's 1937, 1963 at 1941 and 1968 at 1943, so the
aircraft and ships use the base game's 1936-1944 types (tiers 1-3).
"""
from scen_data import D54, D63, D68, DATES

YEAR = {D54: "1954", D63: "1963", D68: "1968"}

# ------------------------------------------------------------------ plane designs (By Blood Alone), by maker and the bookmark they first appear in
PLANES = {
    "USA": {
        D54: [("F-86 Sabre", "small_plane_airframe_1", dict(fixed_main_weapon_slot="heavy_mg_4x", engine_type_slot="engine_2_1x")),
              ("AD Skyraider", "small_plane_cas_airframe_1", dict(fixed_main_weapon_slot="bomb_locks", fixed_auxiliary_weapon_slot_1="heavy_mg_2x",
                                                                  engine_type_slot="engine_2_1x")),
              ("T-28 Trojan", "small_plane_cas_airframe_1", dict(fixed_main_weapon_slot="bomb_locks", fixed_auxiliary_weapon_slot_1="light_mg_2x",
                                                                 engine_type_slot="engine_1_1x")),
              ("B-26 Invader", "medium_plane_airframe_1", dict(fixed_main_weapon_slot="medium_bomb_bay", engine_type_slot="engine_2_2x")),
              ("B-29 Superfortress", "large_plane_airframe_1", dict(fixed_main_weapon_slot="large_bomb_bay", engine_type_slot="engine_2_4x"))],
        D63: [("F-100 Super Sabre", "small_plane_airframe_2", dict(fixed_main_weapon_slot="aircraft_cannon_1_2x", fixed_auxiliary_weapon_slot_1="heavy_mg_2x",
                                                                   engine_type_slot="engine_3_1x")),
              ("F-5 Freedom Fighter", "small_plane_airframe_2", dict(fixed_main_weapon_slot="aircraft_cannon_1_2x", engine_type_slot="engine_3_1x")),
              ("A-1 Skyraider", "small_plane_cas_airframe_2", dict(fixed_main_weapon_slot="bomb_locks", fixed_auxiliary_weapon_slot_1="heavy_mg_2x",
                                                                   fixed_auxiliary_weapon_slot_2="bomb_locks", engine_type_slot="engine_3_1x")),
              ("B-57 Canberra", "medium_plane_airframe_2", dict(fixed_main_weapon_slot="medium_bomb_bay", engine_type_slot="engine_3_2x")),
              ("B-52 Stratofortress", "large_plane_airframe_2", dict(fixed_main_weapon_slot="large_bomb_bay", fixed_auxiliary_weapon_slot_1="large_bomb_bay",
                                                                     engine_type_slot="engine_3_4x"))],
        D68: [("F-4 Phantom II", "small_plane_airframe_3", dict(fixed_main_weapon_slot="aircraft_cannon_1_2x", fixed_auxiliary_weapon_slot_1="heavy_mg_4x",
                                                                engine_type_slot="engine_4_1x")),
              ("A-4 Skyhawk", "small_plane_cas_airframe_3", dict(fixed_main_weapon_slot="bomb_locks", fixed_auxiliary_weapon_slot_1="aircraft_cannon_1_2x",
                                                                 fixed_auxiliary_weapon_slot_2="bomb_locks", engine_type_slot="engine_4_1x")),
              ("F-105 Thunderchief", "medium_plane_airframe_2", dict(fixed_main_weapon_slot="medium_bomb_bay", fixed_auxiliary_weapon_slot_1="aircraft_cannon_1_2x",
                                                                     engine_type_slot="engine_4_2x"))],
    },
    "PRC": {
        D54: [("MiG-15", "small_plane_airframe_1", dict(fixed_main_weapon_slot="aircraft_cannon_1_2x", engine_type_slot="engine_2_1x")),
              ("Il-28", "medium_plane_airframe_1", dict(fixed_main_weapon_slot="medium_bomb_bay", engine_type_slot="engine_2_2x"))],
        D63: [("MiG-17", "small_plane_airframe_2", dict(fixed_main_weapon_slot="aircraft_cannon_1_2x", engine_type_slot="engine_3_1x"))],
        D68: [("MiG-21", "small_plane_airframe_3", dict(fixed_main_weapon_slot="aircraft_cannon_1_2x", engine_type_slot="engine_4_1x"))],
    },
}
# technologies the designs need, added with them (the starting technologies of the calendar may already hold them)
PLANE_TECH_BBA = {
    "USA": {D54: ["iw_small_airframe", "basic_small_airframe", "iw_medium_airframe", "basic_medium_airframe", "iw_large_airframe", "basic_large_airframe",
                  "early_bombs", "aa_lmg", "aa_hmg", "engines_1", "engines_2"],
            D63: ["improved_small_airframe", "improved_medium_airframe", "improved_large_airframe", "aa_cannon_1", "engines_3"],
            D68: ["advanced_small_airframe", "engines_4"]},
    "PRC": {D54: ["iw_small_airframe", "basic_small_airframe", "iw_medium_airframe", "basic_medium_airframe", "early_bombs", "aa_lmg", "aa_cannon_1",
                  "engines_1", "engines_2"],
            D63: ["improved_small_airframe", "engines_3"],
            D68: ["advanced_small_airframe", "engines_4"]},
}
PLANE_TECH_LEGACY = {
    "USA": {D54: ["early_fighter", "fighter1", "CAS1", "early_bomber", "tactical_bomber1", "strategic_bomber1"],
            D63: ["fighter2", "CAS2", "tactical_bomber2", "strategic_bomber2"], D68: ["fighter3", "CAS3"]},
    "PRC": {D54: ["early_fighter", "fighter1", "early_bomber", "tactical_bomber1"], D63: ["fighter2"], D68: ["fighter3"]},
}
# design -> the old plane type that stands for it without By Blood Alone
LEGACY_PLANE = {"F-86 Sabre": "fighter_equipment_1", "AD Skyraider": "CAS_equipment_1", "T-28 Trojan": "CAS_equipment_1", "B-26 Invader": "tac_bomber_equipment_1",
                "B-29 Superfortress": "strat_bomber_equipment_1", "F-100 Super Sabre": "fighter_equipment_2", "F-5 Freedom Fighter": "fighter_equipment_2",
                "A-1 Skyraider": "CAS_equipment_2", "B-57 Canberra": "tac_bomber_equipment_2", "B-52 Stratofortress": "strat_bomber_equipment_2",
                "F-4 Phantom II": "fighter_equipment_3", "A-4 Skyhawk": "CAS_equipment_3", "F-105 Thunderchief": "tac_bomber_equipment_2",
                "MiG-15": "fighter_equipment_1", "Il-28": "tac_bomber_equipment_1", "MiG-17": "fighter_equipment_2", "MiG-21": "fighter_equipment_3"}
MAKER = {n: t for t, by in PLANES.items() for d, ls in by.items() for n, _, _ in ls}
AIRFRAME = {n: a for t, by in PLANES.items() for d, ls in by.items() for n, a, _ in ls}

# ------------------------------------------------------------------ air forces: state (air base) -> [(design, planes)]
AIR = {
    "USA": {D54: {"U.S. Pacific Bases": [("F-86 Sabre", 100), ("AD Skyraider", 50), ("B-26 Invader", 50), ("B-29 Superfortress", 30)]},
            D63: {"U.S. Pacific Bases": [("F-100 Super Sabre", 150), ("A-1 Skyraider", 75), ("B-57 Canberra", 50), ("B-52 Stratofortress", 40)]},
            D68: {"U.S. Pacific Bases": [("F-4 Phantom II", 300), ("A-4 Skyhawk", 150), ("F-105 Thunderchief", 150), ("B-52 Stratofortress", 60)]}},
    "RVN": {D54: {"Saigon": [("T-28 Trojan", 10)]},
            D63: {"Bien Hoa": [("A-1 Skyraider", 50)], "Da Nang": [("T-28 Trojan", 25)]},
            D68: {"Bien Hoa": [("A-1 Skyraider", 60)], "Da Nang": [("A-1 Skyraider", 40)], "Saigon": [("F-5 Freedom Fighter", 20)]}},
    "VIN": {D68: {"Hanoi": [("MiG-17", 40)], "Bac Giang": [("MiG-21", 20)]}},
    "PRC": {D54: {"Canton": [("MiG-15", 100)], "Kunming": [("Il-28", 30)]},
            D63: {"Canton": [("MiG-17", 100)], "Nanning": [("MiG-17", 50)], "Kunming": [("Il-28", 50)]},
            D68: {"Canton": [("MiG-17", 100)], "Nanning": [("MiG-21", 50)], "Kunming": [("MiG-17", 50), ("Il-28", 60)]}},
    "SIA": {D54: {"Bangkok Metropolis": [("F-86 Sabre", 20), ("T-28 Trojan", 20)]},
            D63: {"Bangkok Metropolis": [("F-86 Sabre", 25)], "Nakhon Ratchasima": [("T-28 Trojan", 20)]},
            D68: {"Bangkok Metropolis": [("F-5 Freedom Fighter", 25)], "Udon Thani": [("T-28 Trojan", 30)]}},
    "LAO": {D63: {"Vientiane": [("T-28 Trojan", 6)]}, D68: {"Vientiane": [("T-28 Trojan", 25)]}},
    "CAM": {D63: {"Phnom Penh": [("T-28 Trojan", 10)]}, D68: {"Phnom Penh": [("MiG-17", 10), ("T-28 Trojan", 10)]}},
}

# ------------------------------------------------------------------ ship designs (Man the Guns): name, hull, modules, and the old type without it
SHIPS = {
    "fletcher": ("Fletcher Class", "ship_hull_light_2", "destroyer", "destroyer_2",
                 dict(fixed_ship_battery_slot="dp_light_battery_2", fixed_ship_anti_air_slot="ship_anti_air_1", fixed_ship_fire_control_system_slot="ship_fire_control_system_0",
                      fixed_ship_radar_slot="ship_sonar_1", fixed_ship_engine_slot="light_ship_engine_2", fixed_ship_torpedo_slot="ship_torpedo_1",
                      mid_1_custom_slot="ship_torpedo_1", rear_1_custom_slot="ship_depth_charge_1")),
    "gearing": ("Gearing Class", "ship_hull_light_3", "destroyer", "destroyer_3",
                dict(fixed_ship_battery_slot="dp_light_battery_2", fixed_ship_anti_air_slot="ship_anti_air_1", fixed_ship_fire_control_system_slot="ship_fire_control_system_0",
                     fixed_ship_radar_slot="ship_sonar_2", fixed_ship_engine_slot="light_ship_engine_2", fixed_ship_torpedo_slot="ship_torpedo_1",
                     front_1_custom_slot="empty", mid_1_custom_slot="ship_torpedo_2", rear_1_custom_slot="ship_depth_charge_2")),
    "baltimore": ("Baltimore Class", "ship_hull_cruiser_2", "heavy_cruiser", "heavy_cruiser_2",
                  dict(fixed_ship_battery_slot="ship_medium_battery_2", fixed_ship_anti_air_slot="ship_anti_air_1", fixed_ship_fire_control_system_slot="ship_fire_control_system_0",
                       fixed_ship_radar_slot="empty", fixed_ship_engine_slot="cruiser_ship_engine_2", fixed_ship_armor_slot="ship_armor_cruiser_3",
                       fixed_ship_secondaries_slot="dp_ship_secondaries_1", mid_1_custom_slot="ship_anti_air_1", mid_2_custom_slot="ship_anti_air_1",
                       rear_1_custom_slot="ship_medium_battery_2")),
    "cleveland": ("Cleveland Class", "ship_hull_cruiser_3", "light_cruiser", "light_cruiser_3",
                  dict(fixed_ship_battery_slot="ship_light_medium_battery_2", fixed_ship_anti_air_slot="ship_anti_air_1",
                       fixed_ship_fire_control_system_slot="ship_fire_control_system_1", fixed_ship_radar_slot="empty", fixed_ship_engine_slot="cruiser_ship_engine_2",
                       fixed_ship_armor_slot="ship_armor_cruiser_2", front_1_custom_slot="ship_anti_air_1", mid_1_custom_slot="ship_torpedo_1",
                       mid_2_custom_slot="dp_ship_secondaries_2", rear_1_custom_slot="ship_light_medium_battery_2", rear_2_custom_slot="ship_anti_air_1")),
    "essex": ("Essex Class", "ship_hull_carrier_2", "carrier", "carrier_2",
              dict(fixed_ship_deck_slot_1="ship_deck_space", fixed_ship_deck_slot_2="ship_deck_space", fixed_ship_anti_air_slot="ship_anti_air_2",
                   fixed_ship_radar_slot="empty", fixed_ship_engine_slot="carrier_ship_engine_2", fixed_ship_secondaries_slot="dp_ship_secondaries_1",
                   front_1_custom_slot="ship_deck_space", mid_1_custom_slot="ship_deck_space")),
    "balao": ("Balao Class", "ship_hull_submarine_2", "submarine", "submarine_2",
              dict(fixed_ship_torpedo_slot="ship_torpedo_sub_2", fixed_ship_engine_slot="sub_ship_engine_2", rear_1_custom_slot="ship_torpedo_sub_2")),
    "tang": ("Tang Class", "ship_hull_submarine_3", "submarine", "submarine_3",
             dict(fixed_ship_torpedo_slot="ship_torpedo_sub_2", fixed_ship_engine_slot="sub_ship_engine_3", front_1_custom_slot="empty",
                  rear_1_custom_slot="ship_torpedo_sub_2")),
    "patrol": ("Patrol Escort", "ship_hull_light_1", "destroyer", "destroyer_1",
               dict(fixed_ship_battery_slot="ship_light_battery_1", fixed_ship_anti_air_slot="empty", fixed_ship_fire_control_system_slot="ship_fire_control_system_0",
                    fixed_ship_radar_slot="empty", fixed_ship_engine_slot="light_ship_engine_1", fixed_ship_torpedo_slot="ship_torpedo_1",
                    mid_1_custom_slot="empty", rear_1_custom_slot="empty")),
    "p4": ("P-4 Torpedo Boat", "ship_hull_light_1", "destroyer", "destroyer_1",
           dict(fixed_ship_battery_slot="ship_light_battery_1", fixed_ship_anti_air_slot="empty", fixed_ship_fire_control_system_slot="ship_fire_control_system_0",
                fixed_ship_radar_slot="empty", fixed_ship_engine_slot="light_ship_engine_1", fixed_ship_torpedo_slot="ship_torpedo_1",
                mid_1_custom_slot="empty", rear_1_custom_slot="empty")),
    "gordy": ("Gordy Class", "ship_hull_light_2", "destroyer", "destroyer_2",
              dict(fixed_ship_battery_slot="dp_light_battery_2", fixed_ship_anti_air_slot="ship_anti_air_1", fixed_ship_fire_control_system_slot="ship_fire_control_system_0",
                   fixed_ship_radar_slot="ship_sonar_1", fixed_ship_engine_slot="light_ship_engine_2", fixed_ship_torpedo_slot="ship_torpedo_1",
                   mid_1_custom_slot="ship_torpedo_1", rear_1_custom_slot="ship_depth_charge_1")),
    "whiskey": ("Whiskey Class", "ship_hull_submarine_2", "submarine", "submarine_2",
                dict(fixed_ship_torpedo_slot="ship_torpedo_sub_1", fixed_ship_engine_slot="sub_ship_engine_2", rear_1_custom_slot="empty")),
}
# technologies for the hulls and modules (Man the Guns) and for the old ship types, per design
SHIP_TECH_MTG = {
    "fletcher": ["basic_ship_hull_light", "basic_dp_light_battery", "gw_artillery", "electronic_mechanical_engineering", "sonar", "basic_torpedo", "basic_depth_charges"],
    "gearing": ["improved_ship_hull_light", "basic_ship_hull_light", "basic_dp_light_battery", "gw_artillery", "electronic_mechanical_engineering", "improved_sonar",
                "basic_torpedo", "improved_ship_torpedo_launcher", "improved_depth_charges"],
    "baltimore": ["basic_ship_hull_cruiser", "basic_heavy_battery", "gw_artillery", "electronic_mechanical_engineering", "basic_heavy_armor_scheme",
                  "basic_dp_light_battery"],
    "cleveland": ["improved_ship_hull_cruiser", "basic_ship_hull_cruiser", "basic_light_battery", "gw_artillery", "basic_fire_control_system",
                  "basic_cruiser_armor_scheme", "basic_torpedo", "basic_dp_light_battery"],
    "essex": ["improved_ship_hull_carrier", "basic_ship_hull_carrier", "interwar_antiair", "basic_dp_light_battery"],
    "balao": ["basic_ship_hull_submarine", "improved_ship_torpedo_launcher"],
    "tang": ["improved_ship_hull_submarine", "basic_ship_hull_submarine", "improved_ship_torpedo_launcher"],
    "patrol": ["early_ship_hull_light", "basic_battery", "electronic_mechanical_engineering", "basic_torpedo"],
    "p4": ["early_ship_hull_light", "basic_battery", "electronic_mechanical_engineering", "basic_torpedo"],
    "gordy": ["basic_ship_hull_light", "basic_dp_light_battery", "gw_artillery", "electronic_mechanical_engineering", "sonar", "basic_torpedo", "basic_depth_charges"],
    "whiskey": ["basic_ship_hull_submarine", "basic_torpedo"],
}
# ship kinds the game accepts as pride of the fleet (the base game uses battleships, battlecruisers and heavy cruisers;
# 1.20.1 took the American carriers too and refused destroyers)
POTF_OK = {"carrier", "battleship", "battle_cruiser", "heavy_cruiser"}
SHIP_TECH_LEGACY = {"destroyer_1": "early_destroyer", "destroyer_2": "basic_destroyer", "destroyer_3": "improved_destroyer", "heavy_cruiser_2": "basic_heavy_cruiser",
                    "light_cruiser_3": "improved_light_cruiser", "carrier_2": "basic_carrier", "submarine_2": "basic_submarine", "submarine_3": "improved_submarine"}

_DD = ["Maddox", "Turner Joy", "Mason", "Ingersoll", "Morton", "Edson", "Higbee", "Rowan", "Richard B. Anderson", "Hamner", "Frank Knox", "Brinkley Bass",
       "Ozbourn", "Benner", "Gurke", "Orleck", "Hanson", "Shelton", "Mullany", "Collett", "Berkeley", "Joseph Strauss", "Henry W. Tucker", "Rupertus"]


def _dd(n, start=0):
    return [f"USS {x}" for x in _DD[start:start + n]]


# ------------------------------------------------------------------ navies: (fleet, base state, [(task force, [(ship name, design)])])
NAVY = {
    "USA": {
        D54: ("Seventh Fleet", "U.S. Pacific Bases", [
            ("Task Force 77", [("USS Essex", "essex"), ("USS Boxer", "essex"), ("USS Helena", "baltimore")] + [(n, "fletcher") for n in _dd(6)]),
            ("Submarine Force, Pacific", [(f"USS {n}", "balao") for n in ("Tang", "Trigger", "Wahoo", "Trout")])]),
        D63: ("Seventh Fleet", "U.S. Pacific Bases", [
            ("Task Force 77", [("USS Hancock", "essex"), ("USS Ticonderoga", "essex"), ("USS Kitty Hawk", "essex"), ("USS Providence", "cleveland"),
                               ("USS Oklahoma City", "cleveland")] + [(n, "gearing") for n in _dd(10)]),
            ("Submarine Force, Pacific", [(f"USS {n}", "tang") for n in ("Tang", "Trigger", "Wahoo", "Trout")])]),
        D68: ("Seventh Fleet", "U.S. Pacific Bases", [
            ("Task Force 77", [("USS Enterprise", "essex"), ("USS Kitty Hawk", "essex"), ("USS Coral Sea", "essex"), ("USS Ranger", "essex"),
                               ("USS Canberra", "cleveland"), ("USS Boston", "cleveland"), ("USS Newport News", "cleveland")] + [(n, "gearing") for n in _dd(14)]),
            ("Task Force 115 (Market Time)", [(n, "gearing") for n in _dd(6, 14)]),
            ("Submarine Force, Pacific", [(f"USS {n}", "tang") for n in ("Tang", "Trigger", "Wahoo", "Trout")])]),
    },
    "RVN": {d: ("Vietnamese Navy", "Saigon", [("Sea Force", [(f"RVNS {n}", "patrol") for n in names])])
            for d, names in ((D54, ("Chi Lang", "Van Kiep", "Ky Hoa")),
                             (D63, ("Chi Lang", "Van Kiep", "Ky Hoa", "Dong Da", "Ngoc Hoi", "Chi Linh")),
                             (D68, ("Tran Hung Dao", "Tran Quang Khai", "Tran Binh Trong", "Tran Khanh Du", "Ly Thuong Kiet", "Ngo Quyen", "Van Kiep",
                                    "Chi Linh", "Dong Da", "Ky Hoa")))},
    "VIN": {D63: ("Vietnam People's Navy", "Haiphong", [("135th Torpedo Boat Group", [(f"T-{n}", "p4") for n in (333, 336, 339, 123)])]),
            D68: ("Vietnam People's Navy", "Haiphong", [("135th Torpedo Boat Group", [(f"T-{n}", "p4") for n in (333, 336, 339, 123, 146, 165)])])},
    "PRC": {d: ("South Sea Fleet", "Zhanjiang", [("Destroyer Flotilla", [(n, "gordy") for n in dds]), ("Submarine Flotilla", [(n, "whiskey") for n in subs])])
            for d, dds, subs in ((D54, ("Anshan", "Fushun", "Changchun", "Taiyuan"), ("New China 11", "New China 12")),
                                 (D63, ("Anshan", "Fushun", "Changchun", "Taiyuan"), ("New China 11", "New China 12", "New China 13", "New China 14")),
                                 (D68, ("Anshan", "Fushun", "Changchun", "Taiyuan", "Jinan", "Xining"),
                                  ("New China 11", "New China 12", "New China 13", "New China 14", "New China 15", "New China 16")))},
    "SIA": {d: ("Royal Thai Navy", "Bangkok Metropolis", [("Royal Fleet", [(f"HTMS {n}", "patrol") for n in names])])
            for d, names in ((D54, ("Tachin", "Prasae", "Maeklong", "Phuket")), (D63, ("Tachin", "Prasae", "Maeklong", "Phuket", "Pin Klao")),
                             (D68, ("Tachin", "Prasae", "Maeklong", "Phuket", "Pin Klao", "Tapi")))},
    "CAM": {D68: ("Royal Khmer Navy", "Koh Kong (South)", [("Ream Flotilla", [("E 311", "patrol"), ("E 312", "patrol")])])},
}


def _variant(name, type_, modules, extra=""):
    o = ["\t\tcreate_equipment_variant = {", f'\t\t\tname = "{name}"', f"\t\t\ttype = {type_}"]
    if extra:
        o.append(f"\t\t\t{extra}")
    o.append("\t\t\tmodules = {")
    o += [f"\t\t\t\t{k} = {v}" for k, v in modules.items()]
    o += ["\t\t\t}", "\t\t}"]
    return o


def history_lines(tag, d_):
    """The lines for tag's history block of bookmark d_ (dedent by the caller): DLC-branched air and naval forces,
    the designs they use and the technologies the designs need."""
    o = []
    y = YEAR[d_]
    navy = NAVY.get(tag, {}).get(d_)
    if navy:
        designs = list(dict.fromkeys(dz for _, ships in navy[2] for _, dz in ships))
        mtg_t = sorted({t for dz in designs for t in SHIP_TECH_MTG[dz]})
        leg_t = sorted({SHIP_TECH_LEGACY[SHIPS[dz][3]] for dz in designs})
        o += ["# navy: hulls and designs with Man the Guns, the old ship types without", "if = {", '\tlimit = { has_dlc = "Man the Guns" }',
              "\tset_technology = {"] + [f"\t\t{t} = 1" for t in mtg_t] + ["\t}"]
        before = {dz for d0 in DATES[:DATES.index(d_)] for _, ships in NAVY.get(tag, {}).get(d0, ("", "", []))[2] for _, dz in ships}
        for dz in designs:
            if dz in before:          # made by an earlier block of the history, which also runs
                continue
            nm, hull, _, _, mods = SHIPS[dz]
            o += [x[1:] for x in _variant(nm, hull, mods, "parent_version = 0")]
        # history files take the else inside the if block (as the base game writes them); a sibling else is an error there
        o += ([f'\tset_naval_oob = "{tag}_{y}_naval_mtg"', "\telse = {", "\t\tset_technology = {"] + [f"\t\t\t{t} = 1" for t in leg_t] +
              ["\t\t}", f'\t\tset_naval_oob = "{tag}_{y}_naval_legacy"', "\t}", "}"])
    air = AIR.get(tag, {}).get(d_)
    makes = PLANES.get(tag, {}).get(d_)
    if air or makes:
        o += ["# air force: airframes and designs with By Blood Alone, the old plane types without", "if = {", '\tlimit = { has_dlc = "By Blood Alone" }']
        if tag in PLANE_TECH_BBA:
            o += ["\tset_technology = {"] + [f"\t\t{t} = 1" for t in PLANE_TECH_BBA[tag][d_]] + ["\t}"]
        for nm, frame, mods in makes or []:
            o += [x[1:] for x in _variant(nm, frame, mods)]
        if air:
            o.append(f'\tset_air_oob = "{tag}_{y}_air_bba"')
        legacy = []
        if tag in PLANE_TECH_LEGACY:
            legacy += ["\t\tset_technology = {"] + [f"\t\t\t{t} = 1" for t in PLANE_TECH_LEGACY[tag][d_]] + ["\t\t}"]
        if air:
            legacy.append(f'\t\tset_air_oob = "{tag}_{y}_air_legacy"')
        if legacy:
            o += ["\telse = {"] + legacy + ["\t}"]
        o.append("}")
    return o


def write(w, sid, naval_base):
    """Write the air and naval orders of battle. sid(state name) -> id; naval_base(state id, date) -> naval base province."""
    files = []
    for tag, by in AIR.items():
        for d_, states in by.items():
            for kind in ("bba", "legacy"):
                o = ["air_wings = {"]
                for st, wings in states.items():
                    o.append(f"\t{sid(st)} = {{   # {st}")
                    for dz, n in wings:
                        if kind == "bba":
                            o.append(f'\t\t{AIRFRAME[dz]} = {{ owner = "{tag}" amount = {n} creator = "{MAKER[dz]}" version_name = "{dz}" }}')
                        else:
                            o.append(f'\t\t{LEGACY_PLANE[dz]} = {{ owner = "{tag}" creator = "{MAKER[dz]}" amount = {n} }}   # {dz}')
                    o.append("\t}")
                o.append("}")
                name = f"{tag}_{YEAR[d_]}_air_{kind}"
                w(f"history/units/{name}.txt", "\n".join(o) + "\n", crlf=True)
                files.append(name)
    for tag, by in NAVY.items():
        for d_, (fleet, base_state, tfs) in by.items():
            base = naval_base(sid(base_state), d_)
            # pride of the fleet: the first big ship (the game refuses destroyers and smaller: "a ship that can't become potf")
            big = [sn for _, ships in tfs for sn, dz in ships if SHIPS[dz][2] in POTF_OK]
            for kind in ("mtg", "legacy"):
                o = ["units = {", "\tfleet = {", f'\t\tname = "{fleet}"', f"\t\tnaval_base = {base}"]
                for tf, ships in tfs:
                    o += ["\t\ttask_force = {", f'\t\t\tname = "{tf}"', f"\t\t\tlocation = {base}"]
                    for k, (sn, dz) in enumerate(ships):
                        nm, hull, definition, legacy, _ = SHIPS[dz]
                        eq = (f'{hull} = {{ amount = 1 owner = {tag} version_name = "{nm}" }}' if kind == "mtg" else f"{legacy} = {{ amount = 1 owner = {tag} }}")
                        pride = " pride_of_the_fleet = yes" if big and sn == big[0] else ""
                        o.append(f'\t\t\tship = {{ name = "{sn}"{pride} definition = {definition} equipment = {{ {eq} }} }}')
                    o.append("\t\t}")
                o += ["\t}", "}"]
                name = f"{tag}_{YEAR[d_]}_naval_{kind}"
                w(f"history/units/{name}.txt", "\n".join(o) + "\n", crlf=True)
                files.append(name)
    return files


def summary():
    """Planes and ships per country and bookmark, for the README."""
    rows = []
    for tag in ("USA", "RVN", "VIN", "PRC", "SIA", "LAO", "CAM"):
        cells = []
        for d_ in DATES:
            planes = sum(n for wings in AIR.get(tag, {}).get(d_, {}).values() for _, n in wings)
            ships = sum(len(s) for _, s in NAVY.get(tag, {}).get(d_, ("", "", []))[2])
            cells.append(f"{planes:>4} planes {ships:>3} ships")
        rows.append(f"{tag:<5}" + "   ".join(cells))
    return rows
