"""The war layer (0.4.3; event choices 0.4.4): historical mode, foreign aid, the war's decisions and events, and the start-up state that goes
with each bookmark. Called by s08_write.py with its helpers; writes its own files and returns the localisation, the
on_action lines and the start-up calls for s08 to merge into its own files.

How historical mode works
  Every decision has an ai_will_do that is 0 while the country's rule says "historical" (the game's Historical Focus
  setting, unless the country's own game rule overrides it). Instead, on_weekly_<TAG> takes the decision for an AI
  country in the week after its historical date, as long as the decision could be taken then (so a player who changes
  history changes what follows). Decisions with no historical date ("never") are left alone in historical mode. In free
  mode the AI weighs each decision against the situation. Every decision and event writes a line to game.log.
"""
from scen_data import D54, D63, D68, DATES, KINDS, TEMPLATES, split_units, POP_AFTER, COUP_IDEOLOGY, LEADER_CHARS, RECRUIT
import ideology
from war_data import (LAWS, NLF_START_MANPOWER, RULE_TAGS, RULE_OF, USA_EXTRA_OPTIONS, AID_PAIRS, AID_AMOUNTS, AID_PP_COST, AID_START,
                      AID_HISTORY, AID_NAMES, AID_IDEA_TEXT, US_BUILDUP, WITHDRAWAL_STATES, WITHDRAWAL_DAYS, VIETNAMIZATION_GIFT, ELECTIONS,
                      US_BOMBING_WEARINESS, PTL_SUPPORT, SIHANOUK_TRAIL, CATEGORIES, RULE_TEXT, BATTALION_MANPOWER,
                      NUMBER_WORDS, FREE_WORLD, FREE_WORLD_CLOSED, RVN_ARMY, US_COMMITMENT, US_COMMITMENT_COOLDOWN, US_OVER_CEILING,
                      US_TOTAL_WAR_SUPPORT, US_PUSHBACK, US_SCALE_BACK_SUPPORT, US_COMMITMENT_HIST, US_SCALE_BACK_HIST, US_BUILDUP_LEVEL,
                      US_TASK_FORCE_NAMES, US_TASK_FORCE_DESIGNS, US_GUARD, US_PLANE_ROLES)
import forces
LEADER_IDEOLOGY = {k: v[1] for k, v in LEADER_CHARS.items()}   # character: sub-ideology of its leader role

YEAR = {D54: "1954", D63: "1963", D68: "1968"}
DEM = {"USA_john_f_kennedy", "USA_lyndon_b_johnson", "USA_hubert_humphrey", "USA_george_mcgovern"}
PRESIDENTS = ["USA_dwight_d_eisenhower", "USA_john_f_kennedy", "USA_lyndon_b_johnson", "USA_richard_nixon", "USA_barry_goldwater",
              "USA_hubert_humphrey", "USA_george_mcgovern", "USA_gerald_ford"]


def fmt(lines, depth=0):
    """Indent script lines by brace depth (lines may hold several lines each and balanced braces)."""
    out = []
    for raw in lines:
        for ln in str(raw).split("\n"):
            s = ln.strip()
            if not s:
                continue
            opens, closes = s.count("{"), s.count("}")
            if s.startswith("}"):
                depth -= 1
                out.append("\t" * depth + s)
                depth += opens - closes + 1
            else:
                out.append("\t" * depth + s)
                depth += opens - closes
    assert depth == 0 or True
    return out


def done(key):
    return "IC_done_" + key[3:]


def veq(var, n):
    return f"check_variable = {{ var = {var} value = {n} compare = equals }}"


def log(text):
    return f'log = "[GetDateText]: {text}"'


def set_pops(pop):
    """set_popularities for a regime change (every ideology group, adding up to 100)."""
    assert sum(pop.values()) == 100, pop
    return "set_popularities = { " + " ".join(f"{k} = {v}" for k, v in pop.items()) + " }"


def manpower(tag, tname):
    cols, sup = KINDS[TEMPLATES[tag][tname]]
    return sum(BATTALION_MANPOWER[u] for c in cols for u in c) + sum(BATTALION_MANPOWER[u] for u in sup)


class Dec:
    """One decision: who, where, when, and what it does."""

    def __init__(self, key, tag, cat, icon, name, desc, visible=(), available=(), effect=(), cost=25, hist=None, repeat=None, ai=(),
                 ai_base=1, enforce=None, once=True, enforce_extra=()):
        self.__dict__.update(locals())
        del self.__dict__["self"]


def build(c):
    """c: s08's helpers (see s08_write.py). Writes the war layer's files; returns dict(loc, on_actions, setup)."""
    S = c.sid
    ISLAND_STATE, SAIGON = S("U.S. Pacific Bases"), S("Saigon")
    L = []                                     # localisation (key, text)

    def loc(k, v):
        L.append((k, v))
    on = {}                                    # on_action name -> effect lines

    def on_add(name, lines):
        on.setdefault(name, []).extend(lines)
    effects = []                               # scripted effects file
    files = {}

    # =========================================================================================== game rules and triggers
    rules = ["# The Vietnam War's own game rules: which countries follow history. DEFAULT follows the game's Historical Focus",
             "# setting (in the game rules screen too). Read through the IC_hist_<TAG> triggers in common/scripted_triggers.", ""]
    for t in RULE_TAGS:
        # a rule takes name, group, icon and required_dlc; only its options take desc (1.20.1 rejects a rule-level desc)
        rules += [f"IC_{t}_ai = {{", f'\tname = "IC_RULE_{t}"', '\tgroup = "IC_RULE_GROUP"',
                  "\tdefault = {", "\t\tname = DEFAULT", '\t\ttext = "IC_RULE_OPTION_DEFAULT"', '\t\tdesc = "IC_RULE_OPTION_DEFAULT_DESC"', "\t}"]
        for opt in ["HISTORICAL", "DYNAMIC"] + (USA_EXTRA_OPTIONS if t == "USA" else []):
            rules += ["\toption = {", f"\t\tname = {opt}", f'\t\ttext = "IC_RULE_OPTION_{opt}"', f'\t\tdesc = "IC_RULE_OPTION_{opt}_DESC"', "\t}"]
        rules += ["}", ""]
        loc(f"IC_RULE_{t}", {"USA": "United States", "VIN": "North Vietnam (with the Viet Cong and the Pathet Lao)", "RVN": "South Vietnam",
                              "PRC": "China (with the Khmer Rouge)", "CAM": "Cambodia", "LAO": "Laos", "SIA": "Thailand"}[t])
    loc("IC_RULE_GROUP", RULE_TEXT["group"][0])
    for opt in ["DEFAULT", "HISTORICAL", "DYNAMIC"] + USA_EXTRA_OPTIONS:
        loc(f"IC_RULE_OPTION_{opt}", RULE_TEXT[opt][0])
        loc(f"IC_RULE_OPTION_{opt}_DESC", RULE_TEXT[opt][1])
    files["common/game_rules/indochina_game_rules.txt"] = "\n".join(rules) + "\n"

    trg = ["# Historical mode, per country: true when the country's game rule says historical, or says default and the game's",
           "# Historical Focus setting is on.", ""]
    for t in RULE_TAGS:
        trg += fmt([f"IC_hist_{t} = {{", "OR = {", f"has_game_rule = {{ rule = IC_{t}_ai option = HISTORICAL }}",
                    f"AND = {{ has_game_rule = {{ rule = IC_{t}_ai option = DEFAULT }} is_historical_focus_on = yes }}", "}", "}"])
    for t, r in RULE_OF.items():
        trg += [f"IC_hist_{t} = {{", f"\tIC_hist_{r} = yes", "}"]
    trg += ["IC_USA_hawk = {", "\thas_game_rule = { rule = IC_USA_ai option = HAWK }", "}",
            "IC_USA_dove = {", "\thas_game_rule = { rule = IC_USA_ai option = DOVE }", "}", "",
            "# the United States is fighting in Vietnam (country scope: USA)",
            "IC_usa_fighting_in_vietnam = {", "\tOR = {", "\t\thas_war_with = NLF", "\t\thas_war_with = VIN", "\t}", "}",
            "# South Vietnam is at war with the communists (any scope)",
            "IC_south_at_war = {", "\tcountry_exists = RVN", "\tRVN = {", "\t\tOR = {", "\t\t\thas_war_with = NLF", "\t\t\thas_war_with = VIN", "\t\t}",
            "\t}", "}",
            "# American bombers over the North (any scope)",
            "IC_north_bombed = {", "\tcountry_exists = VIN", "\tVIN = {", "\t\tOR = {", "\t\t\thas_idea = IC_under_the_bombs", "\t\t\thas_idea = IC_christmas_bombing",
            "\t\t}", "\t}", "}", ""]
    files["common/scripted_triggers/indochina_triggers.txt"] = "\n".join(trg) + "\n"

    # =========================================================================================== AI strategies
    # The base game's strategies are replaced (they name places this map lacks); these are the mod's own. Without them the
    # American AI kept its army on the island after committing its forces (December 2026): fronts in South Vietnam ask
    # for its units, and so do the theatres of Saigon, Da Nang and Qui Nhon. The Thai volunteers likewise.
    theatres = [(SAIGON, 60), (S("Da Nang"), 40), (S("Binh Dinh"), 30)]
    strat = ["# The war layer's AI strategies (war.py).", "",
             "IC_usa_fight_in_vietnam = {", "\tallowed = { original_tag = USA }", "\tenable = { IC_usa_fighting_in_vietnam = yes }",
             "\tabort_when_not_enabled = yes",
             "\tai_strategy = { type = front_unit_request tag = NLF value = 200 }",
             "\tai_strategy = { type = front_unit_request tag = VIN value = 150 }",
             "\tai_strategy = { type = front_unit_request tag = PTL value = 50 }"]
    strat += [f"\tai_strategy = {{ type = theatre_distribution_demand_increase id = {sid} value = {v} }}" for sid, v in theatres]
    strat += ["}", "",
              "IC_sia_fight_in_vietnam = {", "\tallowed = { original_tag = SIA }",
              "\tenable = { country_exists = RVN OR = { has_war_with = NLF has_war_with = VIN } }", "\tabort_when_not_enabled = yes",
              "\tai_strategy = { type = front_unit_request tag = NLF value = 60 }",
              "\tai_strategy = { type = front_unit_request tag = VIN value = 40 }", "}", ""]
    # The Anti-communist Forces (the American faction, see FREE_WORLD below) take in South Vietnam and Thailand by decision
    # only: the AI does not invite the region's other countries or ask to join, which would bring them into the war.
    cobras = done("IC_sia_send_the_cobras")
    strat += ["# The Anti-communist Forces are joined by decision only: the AI neither invites nor asks.",
              "IC_usa_free_world_closed = {", "\tallowed = { original_tag = USA }", "\tenable = { always = yes }"]
    strat += [f"\tai_strategy = {{ type = alliance id = {t} value = -200 }}" for t in FREE_WORLD_CLOSED]
    strat += ["}", "", "IC_usa_free_world_closed_sia = {", "\tallowed = { original_tag = USA }",
              f"\tenable = {{ NOT = {{ has_global_flag = {cobras} }} }}", "\tabort_when_not_enabled = yes",
              "\tai_strategy = { type = alliance id = SIA value = -200 }", "}", ""]
    for t in FREE_WORLD_CLOSED:
        strat += [f"IC_{t.lower()}_free_world_stay_out = {{", f"\tallowed = {{ original_tag = {t} }}", "\tenable = { always = yes }",
                  "\tai_strategy = { type = alliance id = USA value = -200 }", "}", ""]
    strat += ["IC_sia_free_world_stay_out = {", "\tallowed = { original_tag = SIA }", f"\tenable = {{ NOT = {{ has_global_flag = {cobras} }} }}",
              "\tabort_when_not_enabled = yes", "\tai_strategy = { type = alliance id = USA value = -200 }", "}", ""]
    # South Vietnam's AI (Dan, 11 Dec 2026: it left Saigon empty and did not train): a garrison in the capital, more units
    # while at war. The monthly checks on RVN back both up (war_data.RVN_ARMY).
    ra = RVN_ARMY
    strat += ["# South Vietnam's AI keeps part of its army in the Saigon state, fronts there or not.",
              "IC_rvn_hold_saigon = {", "\tallowed = { original_tag = RVN }", f"\tenable = {{ {SAIGON} = {{ is_controlled_by = RVN }} }}",
              "\tabort_when_not_enabled = yes", "\tai_strategy = {", "\t\ttype = put_unit_buffers", f"\t\tratio = {ra['saigon_buffer']}",
              f"\t\tstates = {{ {SAIGON} }}", "\t\tarea = asia", "\t\tsubtract_invasions_from_need = no", "\t\tsubtract_fronts_from_need = no",
              "\t}", "}", "",
              "# ... and trains units while at war.",
              "IC_rvn_build_army = {", "\tallowed = { original_tag = RVN }", "\tenable = { has_war = yes }", "\tabort_when_not_enabled = yes",
              "\tai_strategy = { type = force_build_armies value = 100 }",
              f"\tai_strategy = {{ type = ai_wanted_divisions_factor value = {ra['wanted_divisions']} }}", "}", ""]
    files["common/ai_strategy/indochina_ai_strategy.txt"] = "\n".join(strat) + "\n"

    # =========================================================================================== the Anti-communist Forces
    # The faction's template (no goals, no rules: it is there for the alliance) and its manifest, which only the Deeper
    # Factions DLC shows: the share of South Vietnam's states the faction holds, with no modifiers.
    fw = FREE_WORLD
    files["common/factions/templates/indochina_factions.txt"] = "\n".join([
        "# The Anti-communist Forces (war.py; war_data.FREE_WORLD): the United States and South Vietnam, and Thailand once it sends troops.",
        "# Created by script only (IC_free_world_form), dismantled when the United States leaves the war.",
        f"{fw['template']} = {{", "\tname = IC_free_world_faction", f"\tmanifest = {fw['manifest']}", f"\ticon = {fw['icon']}",
        "\tvisible = {", "\t\talways = no", "\t}", "\tgoals = {", "\t}", "\tdefault_rules = {", "\t}", "}"]) + "\n"
    files["common/factions/goals/indochina_faction_goals.txt"] = "\n".join([
        "# The manifest of the Anti-communist Forces (war.py): the share of South Vietnam's states held by the faction. No modifiers.",
        f"{fw['manifest']} = {{", f"\tname = {fw['manifest']}_name", f"\tdescription = {fw['manifest']}_desc", "\tis_manifest = yes",
        "\tratio_progress = {",
        "\t\ttotal_amount_collection = {", "\t\t\tinput = game:all_states", "\t\t\toperators = {", "\t\t\t\tlimit = { is_core_of = RVN }", "\t\t\t}",
        "\t\t\tname = IC_COLLECTION_SOUTH_VIETNAM", "\t\t}",
        "\t\tcompleted_amount_collection = {", "\t\t\tinput = game:scope", "\t\t\toperators = {", "\t\t\t\tfaction_members", "\t\t\t\tcontrolled_states",
        "\t\t\t\tlimit = { is_core_of = RVN }", "\t\t\t}", "\t\t\tname = IC_COLLECTION_SOUTH_VIETNAM_HELD", "\t\t}",
        "\t}", "}"]) + "\n"
    loc("IC_free_world_faction", fw["name"])
    loc(f"{fw['manifest']}_name", fw["manifest_name"])
    loc(f"{fw['manifest']}_desc", fw["manifest_desc"])
    loc("IC_COLLECTION_SOUTH_VIETNAM", "States of South Vietnam")
    loc("IC_COLLECTION_SOUTH_VIETNAM_HELD", f"States of South Vietnam held by the {fw['name']}")

    # =========================================================================================== national spirits
    ideas = {}     # key: (picture, modifiers dict, name, desc)

    def idea(key, pic, mods, name, desc):
        ideas[key] = (pic, mods, name, desc)
    AID_MODS = {"USA": [dict(experience_gain_army_factor=0.05, production_speed_buildings_factor=0.05),
                        dict(experience_gain_army_factor=0.10, training_time_army_factor=-0.10, production_speed_buildings_factor=0.10),
                        dict(experience_gain_army_factor=0.15, training_time_army_factor=-0.15, army_org_factor=0.05,
                             production_speed_buildings_factor=0.15, stability_factor=0.05)],
                "PRC": [dict(training_time_army_factor=-0.05, production_speed_buildings_factor=0.05),
                        dict(training_time_army_factor=-0.10, production_speed_buildings_factor=0.10, static_anti_air_damage_factor=0.10),
                        dict(training_time_army_factor=-0.15, production_speed_buildings_factor=0.15, static_anti_air_damage_factor=0.20,
                             static_anti_air_hit_chance_factor=0.10)]}
    for donor, pic in (("USA", "CHI_lend_lease_american"), ("PRC", "PRC_pla_ground_force")):
        for lv in (1, 2, 3):
            nm, ds = AID_IDEA_TEXT[donor][lv - 1]
            idea(f"IC_{'us' if donor == 'USA' else 'prc'}_aid_{lv}", pic, AID_MODS[donor][lv - 1], nm, ds + " (Changed by the donor's Foreign Aid decisions.)")
    # the American commitment (war_data.US_COMMITMENT): one spirit per step. The island can hold only 25 factories (the game's
    # limit for one state), so the rest of America's industry works through these: how much of it goes to the war is the step.
    for lv, cm in enumerate(US_COMMITMENT):
        more = ""
        if cm["ceiling"]:
            more += (f" Up to {cm['ceiling']} American units may serve in Indochina; more cost war support every month. The war costs "
                     f"{cm['weariness']:.1%} war support a month.")
        if cm["pushback"]:
            more += f" Congress pushes back if war support falls below {cm['pushback']:.0%}."
        idea(f"IC_us_commitment_{lv}", cm["pic"], cm["mods"], f"Vietnam: {cm['name']}",
             cm["desc"] + more + " (The American Commitment decisions change the step.)")
    idea("IC_french_corps", "FRA_generic_land_1", dict(political_power_gain=-0.15, stability_factor=-0.05), "The French Expeditionary Corps",
         "French Union troops still garrison the South. They fight well, but every French soldier is a gift to the communists' propaganda. "
         "France will take them home by 1957 at the latest.")
    idea("IC_the_sects", "generic_disjointed_gov", dict(stability_factor=-0.15, political_power_gain=-0.2), "The Sects",
         "The Binh Xuyen run Saigon's police and vice, the Hoa Hao and the Cao Dai rule their own provinces with their own armies. "
         "The government must break them or buy them.")
    idea("IC_sect_payments", "generic_foreign_capital", dict(consumer_goods_factor=0.05, political_power_gain=-0.1), "Payments to the Sects",
         "The sect leaders keep their fiefs and their armies fight for the government, at a price.")
    idea("IC_buddhist_protests", "generic_democratic_opposition", dict(stability_factor=-0.05, political_power_gain=-0.1), "The Buddhist Protests",
         "The shootings in Hue have brought the monks into the streets. They want an apology, compensation for the families and the "
         "right to fly their flag.")
    idea("IC_buddhist_crisis", "JAP_buddhist_socialism", dict(stability_factor=-0.15, war_support_factor=-0.1, political_power_gain=-0.15),
         "The Buddhist Crisis", "Monks and students march, strike and fast in every city. The Catholic-led regime has turned the towns against it.")
    idea("IC_without_the_nhus", "generic_disjointed_gov", dict(political_power_gain=-0.3, stability_factor=-0.05), "Without the Nhus",
         "Ngo Dinh Nhu and his wife have gone into exile. The Buddhists are calm, but Diem has lost the man who ran his party, his police "
         "and his special forces.")
    idea("IC_juntas", "generic_spy_coup", dict(stability_factor=-0.10, political_power_gain=-0.25, army_org_factor=-0.05, command_power_gain_mult=-0.2),
         "Revolving-Door Juntas", "Coup follows coup in Saigon. The generals purge each other while the war goes on without them.")
    idea("IC_vietnamization", "generic_army_asia_3", dict(training_time_army_factor=-0.15, experience_gain_army_factor=0.10, conscription_factor=0.10),
         "Vietnamization", "The Americans are handing the war to the ARVN: new rifles, helicopters, artillery and a bigger army.")
    idea("IC_land_to_the_tiller", "generic_agrarian_reform", dict(stability_factor=0.05, recruitable_population_factor=0.05), "Land to the Tiller",
         "The 1970 land reform gives a million hectares to the peasants who farm them, taking the Viet Cong's best argument away.")
    idea("IC_southern_collapse", "generic_army_problems", dict(army_morale_factor=-0.25, army_org_factor=-0.15, army_defence_factor=-0.1),
         "Collapse in the South", "Without American money the ARVN is short of everything. Units break and run, refugees jam the roads.")
    idea("IC_hanoi_support", "generic_communist_army", {}, "Hanoi's Support",
         "North Vietnamese advisers, weapons and recruits reach the Pathet Lao every month, more while they fight the royal government.")
    idea("IC_under_the_bombs", "generic_bomber_production_diverted",
         dict(industrial_capacity_factory=-0.15, production_speed_buildings_factor=-0.15, war_support_factor=0.05), "Under the Bombs",
         "American aircraft strike the North's bridges, railways, depots and factories. Every month something else is hit, "
         "and every month the people rebuild it.")
    idea("IC_christmas_bombing", "generic_bomber_production_diverted", dict(industrial_capacity_factory=-0.3, production_speed_buildings_factor=-0.3),
         "Linebacker II", "B-52s over Hanoi and Haiphong, night after night.")
    idea("IC_chinese_support_troops", "generic_anti_air",
         dict(static_anti_air_damage_factor=0.25, static_anti_air_hit_chance_factor=0.15, production_speed_buildings_factor=0.20, repair_speed_factor=0.20),
         "Chinese Support Troops", "Chinese anti-aircraft divisions, railway engineers and road builders free the People's Army to go south.")
    idea("IC_general_offensive", "generic_guerilla_warfare", dict(army_attack_factor=0.2, breakthrough_factor=0.2, army_morale_factor=0.1),
         "General Offensive, General Uprising", "Every unit attacks at once, in every city of the South.")
    idea("IC_cost_of_tet", "generic_army_problems", dict(army_org_factor=-0.15, army_attack_factor=-0.1, recruitable_population_factor=-0.2),
         "The Cost of Tet", "The uprising never came. The best southern cadres died in the cities and the ranks must be refilled.")
    idea("IC_northern_cadres", "generic_communist_army", dict(army_attack_factor=0.05, recruitable_population_factor=-0.1), "Northern Cadres",
         "Northern officers and soldiers fill the Viet Cong's battalions. They fight well, but the Party in Hanoi now decides what the "
         "southern movement does, and fewer villagers join it.")
    idea("IC_north_first", "generic_production_bonus",
         dict(stability_factor=0.05, war_support_factor=-0.1, production_speed_buildings_factor=0.1),
         "The North First", "Truong Chinh's Politburo puts the building of socialism in the North first. The war in the South goes on, "
         "but at a pace the North can bear, and Hanoi will listen to offers in Paris.")
    idea("IC_easter_offensive", "generic_armor", dict(army_attack_factor=0.15, breakthrough_factor=0.15), "The Easter Offensive",
         "Tanks and artillery, in the open: the People's Army attacks across the DMZ, in the highlands and towards Saigon at once.")
    idea("IC_final_offensive", "generic_morale_bonus", dict(army_attack_factor=0.2, breakthrough_factor=0.2, army_speed_factor=0.15),
         "The Ho Chi Minh Campaign", "The last offensive: drive for Saigon before the rains.")
    idea("IC_lao_neutrality", "generic_neutrality_drift_bonus", dict(stability_factor=0.05, political_power_gain=0.1), "Neutral Laos",
         "The 1962 Geneva agreement neutralises Laos under a coalition government. Foreign troops are to leave.")
    idea("IC_secret_war", "generic_spy_intel", dict(experience_gain_army_factor=0.10, army_core_defence_factor=0.10), "The Secret War",
         "The CIA arms, pays and flies Vang Pao's Hmong guerrillas from Long Tieng.")
    idea("IC_sihanouk_trail", "generic_supply_line", dict(political_power_gain=0.1, stability_factor=-0.05), "The Sihanouk Trail",
         "Chinese weapons for the Viet Cong come in through Sihanoukville and up the roads to the border, and Cambodia's officers take their cut.")
    every = NUMBER_WORDS[RECRUIT["cooldown_months"]]
    idea("IC_base_areas", "generic_guerilla_warfare", {}, "Base Areas",
         "The base areas in the South feed, hide and recruit the Viet Cong. Each area whose heart, the province at its centre, the Viet "
         f"Cong hold raises a Local Force battalion every {every} months for {RECRUIT['manpower']:,} manpower, while they fight Saigon "
         f"and field fewer than {RECRUIT['max_divisions']} units. An area whose heart is taken raises nothing until it is won back. "
         "The Viet Cong Base Areas decisions mark them on the map and show when each will raise its next battalion.")
    idea("IC_vc_base_areas", "generic_guerilla_warfare", {}, "Viet Cong Base Areas",
         "The Viet Cong hold base areas across the South. Each area whose heart, the province at its centre, they hold raises a Local "
         f"Force battalion every {every} months. Take the heart and the area raises nothing more until they win it back. The Viet "
         "Cong Base Areas decisions mark them on the map and show where each one stands.")
    I = ["ideas = {", "\tcountry = {"]
    for k, (pic, mods, nm, ds) in ideas.items():
        I += [f"\t\t{k} = {{", f"\t\t\tpicture = {pic}", "\t\t\tremoval_cost = -1"]
        if mods:
            I.append("\t\t\tmodifier = {")
            I += [f"\t\t\t\t{mk} = {mv:g}" for mk, mv in mods.items()]
            I.append("\t\t\t}")
        I.append("\t\t}")
        loc(k, nm)
        loc(k + "_desc", ds)
    I += ["\t}", "}"]
    files["common/ideas/indochina_war_ideas.txt"] = "\n".join(I) + "\n"

    # =========================================================================================== foreign aid
    eq_types = ("infantry_equipment", "artillery_equipment", "support_equipment", "motorized_equipment_1")
    for d_, r in AID_PAIRS:
        pre = "us" if d_ == "USA" else "prc"
        lines = [f"# {d_} -> {r}: show the aid level ({d_}'s variable IC_aid_{r}) as a national spirit of {r}. Country scope: {d_}.",
                 f"IC_refresh_aid_{r} = {{", "clamp_variable = { var = IC_aid_" + r + " min = 0 max = 3 }",
                 f"if = {{ limit = {{ country_exists = {r} }}", f"{r} = {{"]
        for lv in (1, 2, 3):
            lines.append(f"if = {{ limit = {{ has_idea = IC_{pre}_aid_{lv} }} remove_ideas = IC_{pre}_aid_{lv} }}")
        lines.append("}")
        for lv in (1, 2, 3):
            lines.append(f"if = {{ limit = {{ {veq('IC_aid_' + r, lv)} }} {r} = {{ add_ideas = IC_{pre}_aid_{lv} }} }}")
        lines += ["}", "}"]
        effects += fmt(lines) + [""]
        # monthly delivery and its cost
        dl = [f"# aid to {AID_NAMES[r]}", "if = {", "limit = {", f"country_exists = {r}", f"NOT = {{ has_war_with = {r} }}", f"check_variable = {{ IC_aid_{r} > 0 }}", "}"]
        for lv in (1, 2, 3):
            dl.append(f"if = {{ limit = {{ {veq('IC_aid_' + r, lv)} }}")
            dl.append(f"{r} = {{")
            for et, n in zip(eq_types, AID_AMOUNTS[(d_, r)][lv - 1]):
                if n:
                    dl.append(f"add_equipment_to_stockpile = {{ type = {et} amount = {n} producer = {d_} }}")
            dl.append("}")
            dl.append(f"if = {{ limit = {{ OR = {{ is_ai = no has_political_power > {AID_PP_COST * lv} }} }} add_political_power = -{AID_PP_COST * lv} }}")
            dl.append("}")
        dl.append("}")
        on_add(f"on_monthly_{d_}", fmt(dl))
        # historical schedule for an AI donor in historical mode
        sch = AID_HISTORY[(d_, r)]
        hl = [f"# {AID_NAMES[r]}: the historical level of aid", "if = {", "limit = {", "is_ai = yes", f"IC_hist_{d_} = yes", f"country_exists = {r}", "}"]
        if (d_, r) == ("USA", "CAM"):
            # Cambodia renounced American aid in November 1963 and took it again after Lon Nol's coup: follow the events, not the dates
            hl += ["if = { limit = { has_global_flag = IC_cam_refused_us_aid } set_variable = { IC_aid_CAM = 0 } }",
                   "else_if = { limit = { has_global_flag = IC_done_cam_lon_nol_coup }",
                   "if = { limit = { date > 1975.4.11 } set_variable = { IC_aid_CAM = 0 } }",
                   "else_if = { limit = { date > 1974.12.31 } set_variable = { IC_aid_CAM = 1 } }",
                   "else_if = { limit = { date > 1970.12.31 } set_variable = { IC_aid_CAM = 3 } }",
                   "else = { set_variable = { IC_aid_CAM = 2 } }", "}",
                   "else_if = { limit = { date > 1955.5.15 } set_variable = { IC_aid_CAM = 2 } }",
                   "else = { set_variable = { IC_aid_CAM = 1 } }"]
        else:
            steps = sorted(sch, key=lambda x: [int(v) for v in x[0].split(".")], reverse=True)
            first = True
            for dt, lv in steps:
                y, m, dd = [int(v) for v in dt.split(".")]
                if dt == D54:
                    hl.append(f"else = {{ set_variable = {{ IC_aid_{r} = {lv} }} }}")
                    continue
                prev = f"{y}.{m}.{dd - 1}" if dd > 1 else (f"{y}.{m - 1}.28" if m > 1 else f"{y - 1}.12.31")
                hl.append(f"{'if' if first else 'else_if'} = {{ limit = {{ date > {prev} }} set_variable = {{ IC_aid_{r} = {lv} }} }}")
                first = False
        hl += [f"IC_refresh_aid_{r} = yes", "}"]
        on_add(f"on_monthly_{d_}", fmt(hl))

    # =========================================================================================== shared effects
    def install(tok, party=None, role=None):
        """IC_install_<tok>: recruit (if needed) and promote. A leader of several parties is installed as the leader of
        one of them (role, a sub-ideology), whose group then rules (the game asks for the role in promote_character)."""
        o = [f"IC_install_{tok} = {{", f"if = {{ limit = {{ NOT = {{ has_character = {tok} }} }} recruit_character = {tok} }}"]
        if isinstance(LEADER_IDEOLOGY[tok], str):
            assert role is None, tok
            o.append(f"promote_character = {tok}")
        else:
            assert role in LEADER_IDEOLOGY[tok], (tok, role)
            o += [f"set_politics = {{ ruling_party = {ideology.GROUP_OF[role]} elections_allowed = no }}",
                  f"promote_character = {{ character = {tok} ideology = {role} }}"]
        if party == "D":
            o += ["set_party_name = { ideology = democratic long_name = USA_democratic_party_1963_long name = USA_democratic_party_1963 }",
                  "set_global_flag = IC_usa_dem_in_office"]
        elif party == "R":
            o += ["set_party_name = { ideology = democratic long_name = USA_democratic_party_long name = USA_democratic_party }",
                  "clr_global_flag = IC_usa_dem_in_office"]
        o += [log(f"[Root.GetName]: {tok} takes office"), "}"]
        return fmt(o) + [""]
    for tok in PRESIDENTS:
        if tok != "USA_dwight_d_eisenhower":
            effects += install(tok, "D" if tok in DEM else "R")
    for tok in ("VIN_le_duan", "VIN_truong_chinh", "SIA_thanom_kittikachorn"):
        effects += install(tok)
    effects += install("RVN_nguyen_van_thieu", role="authoritarian")   # chairman of the generals' National Leadership Council

    # the Anti-communist Forces (war_data.FREE_WORLD): the American faction that lets American and Thai units be created in, and
    # moved to, South Vietnam. Global flags: IC_free_world (formed by these effects, and not since dissolved; a player who
    # dismantles it by hand is not overruled by the monthly check), IC_free_world_created (the faction is the mod's own, not
    # one the United States already led), IC_free_world_sia (Thailand was added).
    tpl = FREE_WORLD["template"]
    effects += fmt([
        "# The United States and South Vietnam form the Anti-communist Forces (scope: the United States). The game creates, loads and",
        "# teleports units only into provinces held by their owner or an ally (same faction, or overlord and subject).",
        "IC_free_world_form = {",
        "if = {",
        "limit = {", "country_exists = RVN", "NOT = { is_in_faction_with = RVN }", "RVN = { is_in_faction = no }",
        "OR = { is_in_faction = no is_faction_leader = yes }", "}",
        "if = {", "limit = { is_in_faction = no }", f"create_faction_from_template = {tpl}", "set_global_flag = IC_free_world_created", "}",
        "add_to_faction = RVN", log("the United States and South Vietnam form the Anti-communist Forces"), "}",
        "if = { limit = { country_exists = RVN is_in_faction_with = RVN } set_global_flag = IC_free_world }", "}", "",
        "# Thailand joins the Anti-communist Forces once it fights beside them (scope: the United States, leading them with South Vietnam)",
        "IC_free_world_add_SIA = {",
        "if = {",
        "limit = {", "country_exists = SIA", "is_faction_leader = yes", "is_in_faction_with = RVN",
        "SIA = { is_in_faction = no OR = { has_war_with = NLF has_war_with = VIN } }", "}",
        "add_to_faction = SIA", "set_global_flag = IC_free_world_sia", log("Thailand joins the Anti-communist Forces"), "}", "}", "",
        "# The United States leaves the war: the Anti-communist Forces are dismantled (scope: the United States)",
        "IC_free_world_dissolve = {",
        "if = {", "limit = { has_global_flag = IC_free_world_created is_faction_leader = yes }", "dismantle_faction = yes", "}",
        "else_if = {", "limit = { is_faction_leader = yes }",
        "if = { limit = { has_global_flag = IC_free_world country_exists = RVN is_in_faction_with = RVN } remove_from_faction = RVN }",
        "if = { limit = { has_global_flag = IC_free_world_sia country_exists = SIA is_in_faction_with = SIA } remove_from_faction = SIA }", "}",
        "else_if = {", "limit = { has_global_flag = IC_free_world country_exists = RVN is_in_faction_with = RVN }", "leave_faction = yes", "}",
        "if = { limit = { has_global_flag = IC_free_world } " + log("the Anti-communist Forces are dissolved") + " }",
        "clr_global_flag = IC_free_world", "clr_global_flag = IC_free_world_created", "clr_global_flag = IC_free_world_sia", "}"]) + [""]

    # =========================================================================================== the American commitment
    # war_data.US_COMMITMENT: the steps, what each opens, and why. Country scope: the United States. Variables on it:
    # IC_us_commitment (the step, 0-4), IC_us_ceiling (units allowed in Indochina), IC_us_in_theatre (American units outside the
    # Pacific bases, counted weekly and after every change), IC_us_at_home (units at the bases).
    NLV = len(US_COMMITMENT)
    lvl = "IC_us_commitment"
    effects += fmt([
        "# Count the American units at the Pacific bases and everywhere else (Indochina, or at sea on the way there).",
        "IC_us_count_forces = {",
        "set_temp_variable = { ic_home = 0 }",
        f"{ISLAND_STATE} = {{ every_state_division = {{ limit = {{ OWNER = {{ tag = USA }} }} add_to_temp_variable = {{ ic_home = 1 }} }} }}",
        "set_variable = { IC_us_at_home = ic_home }",
        "set_variable = { IC_us_in_theatre = num_divisions }",
        "subtract_from_variable = { IC_us_in_theatre = ic_home }",
        "clamp_variable = { var = IC_us_in_theatre min = 0 }", "}"]) + [""]
    # the units above the ceiling go back to the Pacific bases (the capital), a state at a time in the order of the withdrawal:
    # the delta first, Saigon last. teleport_armies with no destination sends them to their capital. The count is taken again
    # after each state; should the move not show in it yet, the state's own count stands in for it.
    dd = ["# The American units above the ceiling return to the Pacific bases: the delta first, Saigon last.", "IC_us_drawdown = {",
          "IC_us_count_forces = yes", "if = {", "limit = { check_variable = { IC_us_in_theatre > IC_us_ceiling } }"]
    for st in [S(n) for n in WITHDRAWAL_STATES]:
        dd += ["if = {", f"limit = {{ check_variable = {{ IC_us_in_theatre > IC_us_ceiling }} divisions_in_state = {{ state = {st} size > 0 }} }}",
               "set_temp_variable = { ic_before = IC_us_in_theatre }", "set_temp_variable = { ic_n = 0 }",
               f"{st} = {{ every_state_division = {{ limit = {{ OWNER = {{ tag = USA }} }} add_to_temp_variable = {{ ic_n = 1 }} }} }}",
               f"{st} = {{ teleport_armies = {{ limit = {{ original_tag = USA }} }} }}", "IC_us_count_forces = yes",
               "if = { limit = { check_variable = { var = IC_us_in_theatre value = ic_before compare = equals } } "
               "subtract_from_variable = { IC_us_in_theatre = ic_n } add_to_variable = { IC_us_at_home = ic_n } }", "}"]
    dd += [log("[Root.GetName]: the units above the troop ceiling return to the Pacific bases"), "}", "}"]
    effects += fmt(dd) + [""]
    rf = ["# The step's national spirit and troop ceiling.", "IC_us_commitment_refresh = {",
          f"clamp_variable = {{ var = {lvl} min = 0 max = {NLV - 1} }}"]
    rf += [f"if = {{ limit = {{ has_idea = IC_us_commitment_{k} }} remove_ideas = IC_us_commitment_{k} }}" for k in range(NLV)]
    rf += [f"{'if' if k == 0 else 'else_if'} = {{ limit = {{ {veq(lvl, k)} }} add_ideas = IC_us_commitment_{k} "
           f"set_variable = {{ IC_us_ceiling = {cm['ceiling']} }} }}" for k, cm in enumerate(US_COMMITMENT)]
    rf += ["IC_us_count_forces = yes", "}"]
    effects += fmt(rf) + [""]
    # what each step sends to the Pacific bases, and recalls when it is left
    era_of = [(D68, "has_start_date > 1967.12.31"), (D63, "has_start_date > 1963.9.30"), (D54, None)]
    for d_, roles in US_PLANE_ROLES.items():          # a design flown at a bookmark must be made by its history (or an earlier one)
        for role, dz in roles.items():
            assert any(dz == n for d0 in DATES[:DATES.index(d_) + 1] for n, _, _ in forces.PLANES["USA"].get(d0, [])), (d_, dz)

    def planes_lines(planes, sign=1):
        o = ['if = { limit = { has_dlc = "By Blood Alone" }']
        for k, (d_, cond) in enumerate(era_of):
            o.append(f"{'if' if k == 0 else 'else_if' if cond else 'else'} = {{" + (f" limit = {{ {cond} }}" if cond else ""))
            for role, n in planes.items():
                dz = US_PLANE_ROLES[d_][role]
                o.append(f'add_equipment_to_stockpile = {{ type = {forces.AIRFRAME[dz]} amount = {sign * n} producer = USA variant_name = "{dz}" }}')
            o.append("}")
        o += ["}", "else = {"]
        for k, (d_, cond) in enumerate(era_of):
            o.append(f"{'if' if k == 0 else 'else_if' if cond else 'else'} = {{" + (f" limit = {{ {cond} }}" if cond else ""))
            for role, n in planes.items():
                o.append(f"add_equipment_to_stockpile = {{ type = {forces.LEGACY_PLANE[US_PLANE_ROLES[d_][role]]} amount = {sign * n} producer = USA }}")
            o.append("}")
        o.append("}")
        return o
    guard_units = split_units("USA", [(nm, US_GUARD["template"], 0, 0) for nm in US_GUARD["divisions"]])
    guard_ids = list(range(US_GUARD["first_id"], US_GUARD["first_id"] + len(guard_units)))
    guard_tdefs = []
    for tn in dict.fromkeys(u[1] for u in guard_units):
        guard_tdefs += [f'if = {{ limit = {{ NOT = {{ has_template = "{tn}" }} }}'] + [x for x in c.template_text("USA", tn) if x] + ["}"]
    guard_mp = sum(manpower("USA", u[1]) for u in guard_units)
    for lv in range(1, NLV):
        cm = US_COMMITMENT[lv]
        nc, nk, nd = cm["ships"]
        cv, ck, cd = US_TASK_FORCE_NAMES[lv]
        assert (len(cv), len(ck), len(cd)) == (nc, nk, nd), lv
        ships = list(zip(US_TASK_FORCE_DESIGNS, (cv, ck, cd)))
        ar = [f"# {cm['name']}: what the step sends to the Pacific bases", f"IC_us_arrive_{lv} = {{", "# carriers, cruisers and destroyers",
              'if = { limit = { has_dlc = "Man the Guns" }']
        for dz, names in ships:
            nm_, hull, _, legacy, _ = forces.SHIPS[dz]
            ar += [f'create_ship = {{ type = {hull} equipment_variant = "{nm_}" creator = USA name = "{n}" }}' for n in names]
        ar += ["}", "else = {"]
        for dz, names in ships:
            ar += [f'create_ship = {{ type = {forces.SHIPS[dz][3]} name = "{n}" }}' for n in names]
        ar += ["}", "# air wings, the first time only (aircraft are not recalled)",
               f"if = {{ limit = {{ NOT = {{ has_global_flag = IC_us_planes_{lv} }} }}", f"set_global_flag = IC_us_planes_{lv}"]
        ar += planes_lines(cm["planes"]) + ["}"]
        if lv == NLV - 1:     # Total War: the National Guard is called up, to the Pacific bases
            ar += ["# the National Guard"] + guard_tdefs
            for (nm, tn, _, _), uid in zip(guard_units, guard_ids):
                ar.append(f'capital_scope = {{ create_unit = {{ division = "name = \\"{nm}\\" division_template = \\"{tn}\\" '
                          f'start_experience_factor = 0.1 start_equipment_factor = 1.0" owner = USA id = {uid} allow_spawning_on_enemy_provs = no }} }}')
            ar.append(f"add_manpower = -{guard_mp}")
        ar.append("}")
        effects += fmt(ar) + [""]
        dp = [f"# {cm['name']}: the step's carrier task force goes home", f"IC_us_depart_{lv} = {{"]
        for archetype, n in zip(("ship_hull_carrier", "ship_hull_cruiser", "ship_hull_light"), cm["ships"]):
            dp.append(f"destroy_ships = {{ type = {archetype} count = {n} }}")
        if lv == NLV - 1:
            dp += ["# the National Guard is stood down"] + [f"delete_unit = {{ id = {uid} disband = yes }}" for uid in guard_ids]
        dp.append("}")
        effects += fmt(dp) + [""]
    up = ["# One step up: what it sends, its spirit and ceiling.", "IC_us_commitment_up = {",
          f"if = {{ limit = {{ check_variable = {{ {lvl} < {NLV - 1} }} }}", f"add_to_variable = {{ {lvl} = 1 }}"]
    up += [f"{'if' if lv == 1 else 'else_if'} = {{ limit = {{ {veq(lvl, lv)} }} IC_us_arrive_{lv} = yes "
           f"{log('[Root.GetName]: the American commitment rises to ' + US_COMMITMENT[lv]['name'])} }}" for lv in range(1, NLV)]
    up += ["IC_us_commitment_refresh = yes", f"set_country_flag = {{ flag = IC_commitment_changed days = {US_COMMITMENT_COOLDOWN} value = 1 }}", "}", "}"]
    effects += fmt(up) + [""]
    down = ["# One step down: the step's task force goes home, its spirit and ceiling give way to the lower step's, and the units",
            "# above the new ceiling return to the Pacific bases.", "IC_us_commitment_down = {",
            f"if = {{ limit = {{ check_variable = {{ {lvl} > 0 }} }}"]
    down += [f"{'if' if lv == NLV - 1 else 'else_if'} = {{ limit = {{ {veq(lvl, lv)} }} IC_us_depart_{lv} = yes "
             f"{log('[Root.GetName]: the American commitment falls to ' + US_COMMITMENT[lv - 1]['name'])} }}" for lv in range(NLV - 1, 0, -1)]
    down += [f"subtract_from_variable = {{ {lvl} = 1 }}", "IC_us_commitment_refresh = yes", "IC_us_drawdown = yes",
             f"set_country_flag = {{ flag = IC_commitment_changed days = {US_COMMITMENT_COOLDOWN} value = 1 }}", "}", "}"]
    effects += fmt(down) + [""]
    effects += fmt(["# Back to Advisers (the United States leaves the war; its troops have gone home): every step's task force goes home.",
                    "IC_us_commitment_reset = {"]
                   + [f"if = {{ limit = {{ check_variable = {{ {lvl} > {lv - 1} }} }} IC_us_depart_{lv} = yes }}" for lv in range(NLV - 1, 0, -1)]
                   + [f"set_variable = {{ {lvl} = 0 }}", "IC_us_commitment_refresh = yes",
                      log("[Root.GetName]: the American commitment returns to Advisers"), "}"]) + [""]

    # the United States (and Thailand, if the AI runs it) leave the war: peace with every communist enemy, troops home
    effects += fmt([
        "# The United States leaves the war in Vietnam (Paris accords or a unilateral withdrawal). Thailand goes too unless a player runs it.",
        "# The Anti-communist Forces are dismantled first, so the peace and the journey home concern the United States alone.",
        "IC_us_leave_the_war = {",
        "if = { limit = { country_exists = USA } USA = { IC_free_world_dissolve = yes } }",
        "every_country = {", "limit = {", "has_war_with = USA", "OR = { original_tag = VIN original_tag = NLF original_tag = PTL original_tag = KHR }", "}",
        "white_peace = { tag = USA }", "}",
        "if = { limit = { country_exists = SIA SIA = { is_ai = yes } }",
        "every_country = {", "limit = {", "has_war_with = SIA", "OR = { original_tag = VIN original_tag = NLF original_tag = PTL original_tag = KHR }", "}",
        "white_peace = { tag = SIA }", "}", "}",
        "every_state = {", "limit = { OR = { is_owned_by = RVN is_owned_by = NLF is_owned_by = VIN is_owned_by = LAO is_owned_by = PTL is_owned_by = CAM is_owned_by = KHR } }",
        "teleport_armies = { limit = { OR = { original_tag = USA AND = { original_tag = SIA is_ai = yes } } } }", "}",
        "set_global_flag = IC_us_left_war", "clr_global_flag = IC_us_withdrawing",
        "if = { limit = { country_exists = VIN VIN = { has_idea = IC_under_the_bombs } } VIN = { remove_ideas = IC_under_the_bombs } }",
        "clr_global_flag = IC_rolling_thunder_on",
        "if = { limit = { country_exists = USA } USA = { IC_us_commitment_reset = yes } }",
        log("the United States leaves the war"), "}"]) + [""]

    # the French leave (decision or the 1957 deadline)
    effects += fmt(["IC_french_leave = {",
                    "if = { limit = { has_idea = IC_french_corps } remove_ideas = IC_french_corps }",
                    'delete_units = { division_template = "French Mobile Group" disband = no }',
                    "set_global_flag = IC_done_rvn_send_the_french_home",
                    "add_stability = 0.05", "add_war_support = 0.02",
                    log("[Root.GetName]: the French Expeditionary Corps leaves"), "}"]) + [""]

    # the generals' coup succeeds (event, either the American-backed one or one of their own)
    effects += fmt(["IC_rvn_coup_succeeds = {",
                    "# the generals rule: military rule, with Duong Van Minh at the head of the Revolutionary Council",
                    f"set_politics = {{ ruling_party = {ideology.GROUP_OF[COUP_IDEOLOGY['RVN_duong_van_minh']]} elections_allowed = no }}",
                    set_pops(POP_AFTER["RVN_coup"]),
                    "if = { limit = { NOT = { has_character = RVN_duong_van_minh } } recruit_character = RVN_duong_van_minh }",
                    "add_country_leader_role = {", "character = RVN_duong_van_minh", "promote_leader = yes",
                    "country_leader = {", f"ideology = {COUP_IDEOLOGY['RVN_duong_van_minh']}", 'expire = "1990.1.1.1"', "traits = { }", "}", "}",
                    "if = { limit = { has_character = RVN_ngo_dinh_diem } retire_character = RVN_ngo_dinh_diem }",
                    "if = { limit = { has_idea = IC_buddhist_crisis } remove_ideas = IC_buddhist_crisis }",
                    "if = { limit = { has_idea = IC_buddhist_protests } remove_ideas = IC_buddhist_protests }",
                    "if = { limit = { has_idea = IC_without_the_nhus } remove_ideas = IC_without_the_nhus }",
                    "add_ideas = IC_juntas",
                    "set_country_flag = { flag = IC_junta_years days = 540 value = 1 }",
                    "set_party_name = { ideology = military long_name = RVN_military_party_coup_long name = RVN_military_party_coup }",
                    "add_stability = 0.05",
                    "set_global_flag = IC_done_rvn_coup",
                    "news_event = { id = indochina.11 hours = 6 }",
                    log("[Root.GetName]: the generals overthrow Diem"), "}"]) + [""]
    loc("RVN_military_party_coup", "Revolutionary Council")
    loc("RVN_military_party_coup_long", "Military Revolutionary Council")

    # the Paris accords are signed
    effects += fmt(["IC_paris_accords_signed = {",
                    "set_global_flag = IC_done_usa_paris_peace_accords",
                    "USA = { IC_us_leave_the_war = yes add_war_support = 0.1 add_stability = 0.05 }",
                    "if = { limit = { country_exists = RVN } RVN = { add_stability = -0.05 } }",
                    "news_event = { id = indochina.41 hours = 6 }",
                    log("the Paris Peace Accords are signed"), "}"]) + [""]

    # Tet: one more local-force battalion in each base area the Viet Cong still hold
    tet_loads = []
    for pk in c.pockets.values():
        tet_loads.append(f"if = {{ limit = {{ NLF = {{ controls_province = {pk['heart']} }} }} NLF = {{ load_oob = \"NLF_recruit_{pk['key']}\" }} }}")

    # =========================================================================================== orders of battle used at runtime
    rvn_ok = c.rvn_safe
    oobs = {}

    def oob(tag, name, units, ok):
        units = split_units(tag, units)          # divisions become their brigades or regiments
        o = []
        for tn in dict.fromkeys(u[1] for u in units):
            o += c.template_text(tag, tn)
        used = {}
        o += ["units = {"] + c.units_text(tag, "war", units, ok, used, name) + ["}", ""]
        c.w(f"history/units/{name}.txt", "\n".join(o), crlf=True)
        oobs[name] = sum(manpower(tag, u[1]) for u in units)
    def spawn(tag, units, fallback=None):
        """Effect lines (in the scope of tag) that create the units when the effect runs, each in the state of its historical
        position if the owner or one of its allies holds it, else in Saigon, else in any South Vietnamese state they hold,
        else at home (the capital). A load_oob places units in fixed provinces, and the game drops a unit placed in enemy
        territory: in a 1963 game the 1965 build-up landed in Viet Cong provinces and never appeared (December 2026). And
        create_unit takes only a province whose controller is the owner or an ally (the same faction, or overlord and
        subject): holding the state with military access is not enough (see FREE_WORLD). Returns (lines, manpower)."""
        fallback = fallback or SAIGON
        units = split_units(tag, units)
        out = []
        for tn in dict.fromkeys(u[1] for u in units):
            out += [f'if = {{ limit = {{ NOT = {{ has_template = "{tn}" }} }}'] + [x for x in c.template_text(tag, tn) if x] + ["}"]
        held = f"controller = {{ OR = {{ tag = {tag} is_in_faction_with = {tag} }} }}"
        for nm, tn, la, lo in units:
            st = c.state_at(la, lo)
            cu = (f'create_unit = {{ division = "name = \\"{nm}\\" division_template = \\"{tn}\\" start_experience_factor = {c.xp[tag]} '
                  f'start_equipment_factor = 1.0" owner = {tag} allow_spawning_on_enemy_provs = no }}')
            out += [f"if = {{ limit = {{ {st} = {{ {held} }} }} {st} = {{ {cu} }} }}",
                    f"else_if = {{ limit = {{ {fallback} = {{ {held} }} }} {fallback} = {{ {cu} }} }}",
                    f"else_if = {{ limit = {{ any_state = {{ is_core_of = RVN {held} }} }} random_state = {{ limit = {{ is_core_of = RVN {held} }} {cu} }} }}",
                    f"else = {{ capital_scope = {{ {cu} }} }}"]
        return out, sum(manpower(tag, u[1]) for u in units)
    spawns = {}
    for k, (dt, units) in enumerate(US_BUILDUP, start=1):
        spawns[f"USA_buildup_{k}"] = spawn("USA", units)
    spawns["SIA_cobras"] = spawn("SIA", [("Queen's Cobras Regiment", "RTA Volunteer Regiment", 10.95, 107.00)])
    spawns["SIA_black_panthers"] = spawn("SIA", [("Black Panther Division", "RTA Volunteer Division", 10.95, 107.00)])
    xk = S("Xieng Khouang")
    oob("LAO", "LAO_secret_war", [("Vang Pao's Special Guerrilla Units", "Special Guerrilla Unit", 19.11, 102.92),
                                  ("Sam Thong Special Guerrilla Unit", "Special Guerrilla Unit", 19.05, 103.05)],
        lambda pid: c.state_of(pid) == xk)
    oob("LAO", "LAO_secret_war_vientiane", [("Vang Pao's Special Guerrilla Units", "Special Guerrilla Unit", 18.95, 102.45),
                                            ("Sam Thong Special Guerrilla Unit", "Special Guerrilla Unit", 18.95, 102.45)], c.lao_safe)
    PD, PA = "PAVN Infantry Division", "PAVN Armoured Regiment"
    oob("VIN", "VIN_easter_offensive", [("320B Infantry Division", PD, 17.05, 106.95), ("711th Infantry Division", PD, 17.48, 106.55),
                                        ("202nd Armoured Regiment", PA, 17.30, 106.70)], c.vin_safe)
    oob("VIN", "VIN_final_offensive", [("10th Infantry Division", PD, 17.05, 106.95), ("968th Infantry Division", PD, 17.48, 106.55),
                                       ("3rd Corps Infantry Division", PD, 17.70, 106.40), ("203rd Armoured Brigade", PA, 17.30, 106.70)], c.vin_safe)

    # =========================================================================================== decisions
    W = "IC_vietnam_war_category"
    A = "IC_aid_category"
    SG = "IC_saigon_category"
    LA = "IC_laos_category"
    CA = "IC_cambodia_category"
    BA = "IC_base_areas_category"
    UC = "IC_us_commitment_category"
    us_war = "IC_usa_fighting_in_vietnam = yes"
    decs = []
    # requirements of the commitment decisions, with readable tooltips. A historical AI follows the dates whatever its war support.
    cooldown = f"custom_trigger_tooltip = {{ tooltip = IC_us_cooldown_tt NOT = {{ has_country_flag = IC_commitment_changed }} }}"
    loc("IC_us_cooldown_tt", f"The commitment has not changed in the last {US_COMMITMENT_COOLDOWN} days")

    up_done = set()

    def up_tt(lv):
        cm = US_COMMITMENT[lv]
        if lv in up_done:
            return [f"custom_effect_tooltip = IC_us_up_{lv}_tt", "hidden_effect = { IC_us_commitment_up = yes }"]
        up_done.add(lv)
        nc, nk, nd = cm["ships"]
        tf = (f"a carrier task force ({nc} carrier, {nk} cruiser, {nd} destroyers)" if nc == 1
              else f"{NUMBER_WORDS[nc]} carrier task forces ({nc} carriers, {nk} cruisers, {nd} destroyers)")
        guard = (f", {NUMBER_WORDS[len(US_GUARD['divisions'])]} National Guard divisions" if lv == len(US_COMMITMENT) - 1 else "")
        loc(f"IC_us_up_{lv}_tt", f"The American commitment rises to §Y{cm['name']}§!: up to §Y{cm['ceiling']}§! American units in Indochina; "
                                 f"{tf}{guard} and, the first time, §Y{sum(cm['planes'].values())}§! aircraft sent to the Pacific bases; more of "
                                 "America's industry for the war.")
        return [f"custom_effect_tooltip = IC_us_up_{lv}_tt", "hidden_effect = { IC_us_commitment_up = yes }"]
    loc("IC_us_down_tt", "The American commitment falls one step: the step's carrier task force goes home (and the National Guard, "
                         "if called up), and the American units above the lower ceiling return to the Pacific bases.")
    down_eff = ["custom_effect_tooltip = IC_us_down_tt", "hidden_effect = { IC_us_commitment_down = yes }"]

    def ws_req(lv):
        loc(f"IC_us_ws_{lv}_tt", f"War support above {US_COMMITMENT[lv]['escalate']:.0%}")
        return (f"custom_trigger_tooltip = {{ tooltip = IC_us_ws_{lv}_tt OR = {{ has_war_support > {US_COMMITMENT[lv]['escalate']:g} "
                f"hidden_trigger = {{ is_ai = yes IC_hist_USA = yes }} }} }}")
    at_war_step = f"custom_trigger_tooltip = {{ tooltip = IC_us_level_1_tt check_variable = {{ IC_us_commitment > 0 }} }}"
    loc("IC_us_level_1_tt", f"American commitment: {US_COMMITMENT[1]['name']} or more")

    def D(*a, **k):
        decs.append(Dec(*a, **k))

    # ---------------------------------------------------------------- United States
    D("IC_usa_operation_momentum", "USA", W, "generic_intelligence_operation", "Operation Momentum",
      "Arm the Hmong of Xieng Khouang under Vang Pao, paid and supplied by the CIA and flown by Air America: a secret army for the secret war in Laos.",
      visible=["country_exists = LAO", "country_exists = PTL"], available=["PTL = { has_war_with = LAO }"], cost=50, hist="1961.1.20",
      effect=["if = { limit = { LAO = { controls_state = %d } } LAO = { load_oob = \"LAO_secret_war\" } }" % xk,
              "else = { LAO = { load_oob = \"LAO_secret_war_vientiane\" } }",
              "LAO = {", "if = { limit = { NOT = { has_character = LAO_vang_pao } } recruit_character = LAO_vang_pao }",
              "if = { limit = { NOT = { has_idea = IC_secret_war } } add_ideas = IC_secret_war }",
              "add_equipment_to_stockpile = { type = infantry_equipment amount = 1000 producer = USA }", "}"],
      ai_base=2, ai=["factor = 0.3 IC_USA_dove = yes"])
    D("IC_usa_green_light_coup", "USA", W, "generic_political_discourse", "Green-Light the Generals",
      "Diem and his brother Nhu have lost the cities and are losing the war. Tell the plotting generals in Saigon that Washington will not stand in their way.",
      visible=["country_exists = RVN", "RVN = { has_country_leader = { character = RVN_ngo_dinh_diem ruling_only = yes } }",
               f"NOT = {{ has_global_flag = {done('IC_usa_stand_by_diem')} }}"],
      available=["RVN = { OR = { has_idea = IC_buddhist_crisis has_stability < 0.3 } }"], cost=50, hist="1963.10.5",
      effect=["RVN = { set_country_flag = { flag = IC_coup_pending days = 60 value = 1 } country_event = { id = indochina.10 days = 27 } }"],
      ai=["factor = 3 RVN = { has_stability < 0.2 }", "factor = 3 has_global_flag = IC_pagoda_raids"])
    D("IC_usa_stand_by_diem", "USA", W, "generic_civil_support", "Stand by Diem",
      "Sink or swim with Ngo Dinh Diem. The plotters will get no encouragement from the embassy, and Saigon a vote of confidence.",
      visible=["country_exists = RVN", "RVN = { has_country_leader = { character = RVN_ngo_dinh_diem ruling_only = yes } }",
               f"NOT = {{ has_global_flag = {done('IC_usa_green_light_coup')} }}"],
      available=["RVN = { OR = { has_idea = IC_buddhist_crisis has_stability < 0.3 } }"], cost=50,
      effect=["RVN = { add_stability = 0.05 add_political_power = 50 }", "add_war_support = -0.02"],
      ai_base=0.5, ai=["factor = 3 RVN = { has_stability > 0.25 }"])
    D("IC_usa_tonkin_resolution", "USA", W, "generic_naval", "The Gulf of Tonkin Resolution",
      "After the clashes in the Gulf of Tonkin, Congress gives the President a free hand to use armed force in Southeast Asia.",
      visible=["country_exists = RVN", f"NOT = {{ has_global_flag = {done('IC_usa_commit_combat_forces')} }}"],
      available=["IC_south_at_war = yes"], hist="1964.8.7",
      effect=["add_war_support = 0.1", "news_event = { id = indochina.44 hours = 6 }"],
      ai_base=1, ai=["factor = 3 RVN = { surrender_progress > 0.05 }", "factor = 5 IC_USA_hawk = yes", "factor = 0.2 IC_USA_dove = yes"])
    D("IC_usa_commit_combat_forces", "USA", UC, "generic_military", "Commit U.S. Combat Forces",
      "Advisers are no longer enough. Send American combat troops to fight for South Vietnam: Washington and Saigon form the "
      f"Anti-communist Forces, the forces at the Pacific bases land at Saigon, and the commitment rises to {US_COMMITMENT[1]['name']} "
      f"(up to {US_COMMITMENT[1]['ceiling']} American units in Indochina, a carrier task force and air wings, more of America's industry for the war).",
      visible=["country_exists = RVN", "NOT = { has_war_with = NLF }", "NOT = { has_war_with = VIN }", "NOT = { has_global_flag = IC_us_left_war }"],
      available=["IC_south_at_war = yes", f"OR = {{ has_global_flag = {done('IC_usa_tonkin_resolution')} has_war_support > 0.5 }}"],
      cost=50, hist="1965.3.8",
      effect=["RVN = { give_military_access = USA }",
              "if = { limit = { country_exists = NLF RVN = { has_war_with = NLF } } add_to_war = { targeted_alliance = RVN enemy = NLF hostility_reason = asked_to_join } }",
              "else = { add_to_war = { targeted_alliance = RVN enemy = VIN hostility_reason = asked_to_join } }",
              "IC_free_world_form = yes",
              f"{ISLAND_STATE} = {{ teleport_armies = {{ to_state = {SAIGON} limit = {{ original_tag = USA }} }} }}",
              f"if = {{ limit = {{ check_variable = {{ IC_us_commitment < 1 }} }} {' '.join(up_tt(1))} }}"],
      ai_base=0.2, ai=["factor = 5 RVN = { surrender_progress > 0.1 }", "factor = 3 RVN = { has_stability < 0.3 }", "factor = 10 IC_USA_hawk = yes",
                       "factor = 0 IC_USA_dove = yes NOT = { RVN = { surrender_progress > 0.4 } }"])
    step_text = {
        2: ("IC_usa_escalate", "generic_army_support", "Escalate the War",
            "Westmoreland wants the war taken to the enemy. Congress must be persuaded and the public kept behind it."),
        3: ("IC_usa_full_commitment", "generic_military", "Full Commitment",
            "Give Westmoreland what he asks for, and the bombers what they need."),
        4: ("IC_usa_total_war", "generic_break_treaty", "Total War",
            "Call up the reserves and the National Guard, put the economy on a war footing and lift the restrictions on the bombing "
            "of the North. No president has dared it; the public will not bear it for long."),
    }
    for lv in range(2, len(US_COMMITMENT)):
        cm = US_COMMITMENT[lv]
        key, icon, nm, lead = step_text[lv]
        brings = [f"up to {cm['ceiling']} American units in Indochina"]
        brings += {2: ["the first two waves of the build-up"], 3: ["the last two waves of the build-up", "heavier strikes on the North"],
                   4: [f"{NUMBER_WORDS[len(US_GUARD['divisions'])]} National Guard divisions at the Pacific bases",
                       "unrestricted bombing of the North"]}[lv]
        nc = cm["ships"][0]
        brings += ["another carrier task force" if nc == 1 else f"{NUMBER_WORDS[nc]} more carrier task forces", "more aircraft at the Pacific bases",
                   "industry on a war footing" if lv == len(US_COMMITMENT) - 1 else "more of America's industry for the war"]
        tail = (f" Congress will push back if war support falls below {cm['pushback']:.0%}." + (f" The call-up costs {-US_TOTAL_WAR_SUPPORT:.0%} war support."
                if lv == len(US_COMMITMENT) - 1 else ""))
        hist = US_COMMITMENT_HIST.get(lv)
        D(key, "USA", UC, icon, nm, f"{lead} The commitment rises to {cm['name']}: " + ", ".join(brings[:-1]) + " and " + brings[-1] + "." + tail,
          visible=[us_war, veq("IC_us_commitment", lv - 1)], available=[ws_req(lv), cooldown], cost=cm["cost"], hist=hist, once=False,
          effect=up_tt(lv) + [f"set_global_flag = {done(key)}"] + ([f"add_war_support = {US_TOTAL_WAR_SUPPORT:g}"]
                                                                                     if lv == len(US_COMMITMENT) - 1 else []),
          enforce=[(hist, [f"NOT = {{ has_global_flag = {done(key)} }}"])] if hist else None,
          ai_base={2: 0.5, 3: 0.3, 4: 0.05}[lv],
          ai=[f"factor = 3 RVN = {{ surrender_progress > {0.05 * lv:g} }}", "factor = 5 IC_USA_hawk = yes", "factor = 0 IC_USA_dove = yes",
              f"factor = 0.3 has_war_support < {cm['escalate'] + 0.1:g}"])
    D("IC_usa_scale_back", "USA", UC, "generic_political_discourse", "Scale Back the War",
      "Bring the commitment down a step: the step's carrier task force goes home, the American units above the lower ceiling return "
      "to the Pacific bases, and the public breathes a little easier.",
      visible=[us_war, "check_variable = { IC_us_commitment > 1 }"], available=[cooldown], cost=0, once=False,
      effect=down_eff + [f"add_war_support = {US_SCALE_BACK_SUPPORT:g}"],
      enforce=[(dt, [veq("IC_us_commitment", lv)]) for dt, lv in US_SCALE_BACK_HIST],
      ai_base=0.05, ai=["factor = 10 has_war_support < 0.25", "factor = 5 IC_USA_dove = yes", "factor = 0 IC_USA_hawk = yes has_war_support > 0.15"])
    bu = []
    for k, (dt, units) in enumerate(US_BUILDUP, start=1):
        lines_, mp_ = spawns[f"USA_buildup_{k}"]
        bu += [f"{'if' if k == 1 else 'else_if'} = {{", f"limit = {{ check_variable = {{ IC_us_buildup < {k} }} }}"] + lines_ + [f"add_manpower = -{mp_}", "}"]
    assert len(US_BUILDUP_LEVEL) == len(US_BUILDUP)
    wave_ok = "OR = { " + " ".join(f"AND = {{ {veq('IC_us_buildup', k)} check_variable = {{ IC_us_commitment > {lv - 1} }} }}"
                                   for k, lv in enumerate(US_BUILDUP_LEVEL)) + " }"
    by_step = {}
    for k, lv in enumerate(US_BUILDUP_LEVEL, start=1):
        by_step.setdefault(lv, []).append(NUMBER_WORDS[k])
    loc("IC_us_wave_step_tt", "The next wave needs the step it belongs to: " + "; ".join(
        f"wave{'s' if len(ws_) > 1 else ''} {' and '.join(ws_)}, {US_COMMITMENT[lv]['name']}" for lv, ws_ in sorted(by_step.items())))
    D("IC_usa_send_reinforcements", "USA", UC, "generic_army_support", "Send More Troops",
      "General Westmoreland asks for more men. Each request brings the next wave of the build-up: American divisions and brigades, "
      "and the Korean, Australian and New Zealand contingents Washington pays for. The manpower comes from the draft. Each wave "
      "needs its step of the American commitment, and counts against its troop ceiling.",
      visible=[us_war, "check_variable = { IC_us_buildup < %d }" % len(US_BUILDUP), f"NOT = {{ has_global_flag = {done('IC_usa_vietnamization')} }}"],
      available=["has_manpower > 30000", f"custom_trigger_tooltip = {{ tooltip = IC_us_wave_step_tt {wave_ok} }}"], cost=50, repeat=90, once=False,
      effect=bu + ["add_to_variable = { IC_us_buildup = 1 }", "add_war_support = -0.02"],
      enforce=[(dt, [f"check_variable = {{ IC_us_buildup < {k} }}"]) for k, (dt, _) in enumerate(US_BUILDUP, start=1)],
      ai_base=1, ai=["factor = 0 has_war_support < 0.3 NOT = { IC_USA_hawk = yes }", "factor = 3 RVN = { surrender_progress > 0.1 }",
                     "factor = 3 IC_USA_hawk = yes", "factor = 0.2 IC_USA_dove = yes"])
    D("IC_usa_rolling_thunder", "USA", W, "generic_air", "Operation Rolling Thunder",
      "Bomb the North: bridges, railways, depots, power stations and factories. Hanoi will rebuild, and American opinion will notice.",
      visible=["country_exists = VIN", "NOT = { IC_north_bombed = yes }"],
      available=[f"has_global_flag = {done('IC_usa_tonkin_resolution')}", at_war_step,
                 "OR = { VIN = { has_war_with = RVN } VIN = { has_war_with = USA } AND = { country_exists = NLF NLF = { has_war_with = RVN } } }"],
      cost=50, hist="1965.3.2",
      effect=["VIN = { add_ideas = IC_under_the_bombs }", "set_global_flag = IC_rolling_thunder_on", "add_war_support = -0.02"],
      ai_base=1, ai=["factor = 5 IC_USA_hawk = yes", "factor = 0 IC_USA_dove = yes"])
    D("IC_usa_bombing_halt", "USA", W, "generic_political_discourse", "Halt the Bombing",
      "Stop Rolling Thunder to bring Hanoi to the table and quiet the protests at home.",
      visible=["has_global_flag = IC_rolling_thunder_on"], hist="1968.11.1",
      effect=["if = { limit = { country_exists = VIN VIN = { has_idea = IC_under_the_bombs } } VIN = { remove_ideas = IC_under_the_bombs } }",
              "clr_global_flag = IC_rolling_thunder_on", "add_war_support = 0.03", "add_stability = 0.02"],
      ai_base=0.2, ai=["factor = 10 has_war_support < 0.3", "factor = 10 IC_USA_dove = yes", "factor = 0 IC_USA_hawk = yes"])
    D("IC_usa_linebacker", "USA", W, "generic_air", "Operation Linebacker",
      "Answer the offensive in the South with the bombers: mine Haiphong and strike the North's railways for six months.",
      visible=["country_exists = VIN", f"has_global_flag = {done('IC_usa_vietnamization')}", "NOT = { IC_north_bombed = yes }"],
      available=["VIN = { has_war_with = USA }", at_war_step], cost=50, hist="1972.5.10",
      effect=["VIN = { add_timed_idea = { idea = IC_under_the_bombs days = 165 } }", "add_war_support = -0.02"],
      ai_base=0.3, ai=["factor = 10 VIN = { OR = { has_idea = IC_easter_offensive has_idea = IC_final_offensive } }", "factor = 5 IC_USA_hawk = yes",
                       "factor = 0 IC_USA_dove = yes"])
    D("IC_usa_linebacker_two", "USA", W, "generic_air", "Linebacker II",
      "Eleven nights of B-52 raids on Hanoi and Haiphong, to force a settlement before Congress cuts off the money.",
      visible=[f"has_global_flag = {done('IC_usa_linebacker')}", "has_global_flag = IC_paris_talks"],
      available=["VIN = { has_war_with = USA }", "NOT = { IC_north_bombed = yes }", at_war_step], cost=50, hist="1972.12.18",
      effect=["VIN = {", "add_timed_idea = { idea = IC_christmas_bombing days = 12 }",
              "random_owned_controlled_state = { damage_building = { type = industrial_complex damage = 2 } }",
              "random_owned_controlled_state = { damage_building = { type = infrastructure damage = 2 } }",
              "random_owned_controlled_state = { damage_building = { type = arms_factory damage = 1 } }", "set_country_flag = IC_christmas_bombed", "}",
              "add_war_support = -0.03", "add_stability = -0.02"],
      ai_base=0.3, ai=["factor = 3 IC_USA_hawk = yes", "factor = 0 IC_USA_dove = yes"])
    D("IC_usa_interdict_the_trail", "USA", W, "generic_air", "Bomb the Ho Chi Minh Trail",
      "Send the bombers against the trail through Laos. For three months the Viet Cong receive half the men and weapons the North sends them.",
      visible=["country_exists = NLF"], available=[us_war, at_war_step, "NLF = { NOT = { has_country_flag = IC_trail_interdicted } }"],
      repeat=90, once=False, effect=["NLF = { set_country_flag = { flag = IC_trail_interdicted days = 90 value = 1 } }"],
      enforce=[("1965.4.3", ["NOT = { has_global_flag = IC_done_usa_paris_peace_accords }"])],
      ai_base=5, ai=["factor = 0.3 IC_USA_dove = yes"])
    D("IC_usa_vietnamization", "USA", W, "generic_political_address", "Vietnamization",
      "Hand the war to the South Vietnamese. The ARVN gets the Americans' weapons and training; every two months another American unit goes home.",
      visible=["country_exists = RVN", f"has_global_flag = {done('IC_usa_commit_combat_forces')}"], available=[us_war], cost=50, hist="1969.6.8",
      effect=["RVN = {", "add_ideas = IC_vietnamization"] +
             [f"add_equipment_to_stockpile = {{ type = {et} amount = {VIETNAMIZATION_GIFT[k]} producer = USA }}"
              for k, et in (("inf", "infantry_equipment"), ("art", "artillery_equipment"), ("sup", "support_equipment"), ("mot", "motorized_equipment_1"))] +
             ["}", "set_global_flag = IC_us_withdrawing", "add_war_support = 0.05"],
      ai_base=0.2, ai=["factor = 10 has_war_support < 0.3", "factor = 5 IC_USA_dove = yes", "factor = 0 IC_USA_hawk = yes has_war_support > 0.15"])
    D("IC_usa_cambodian_incursion", "USA", W, "generic_military", "The Cambodian Incursion",
      "With Lon Nol's blessing, strike the sanctuaries across the Cambodian border: the depots and headquarters the Viet Cong have used for years.",
      visible=["country_exists = CAM", f"has_global_flag = {done('IC_cam_lon_nol_coup')}"],
      available=[us_war, "CAM = { has_war_with = VIN }"], cost=50, hist="1970.4.29",
      effect=["if = { limit = { country_exists = NLF } NLF = { set_country_flag = { flag = IC_trail_interdicted days = 180 value = 1 } add_manpower = -5000 } }",
              "if = { limit = { country_exists = VIN } VIN = { add_equipment_to_stockpile = { type = infantry_equipment amount = -2000 } "
              "add_equipment_to_stockpile = { type = artillery_equipment amount = -100 } } }",
              "clr_global_flag = IC_sihanouk_trail_open", "add_war_support = -0.05"],
      ai_base=0.5, ai=["factor = 3 IC_USA_hawk = yes", "factor = 0 IC_USA_dove = yes"])
    D("IC_usa_paris_peace_accords", "USA", W, "generic_political_discourse", "Offer Terms in Paris",
      "Offer Hanoi a cease-fire: the last Americans leave and the prisoners come home; the North's troops stay where they are and Saigon fights on alone.",
      visible=["has_global_flag = IC_paris_talks", us_war, f"NOT = {{ has_global_flag = {done('IC_usa_paris_peace_accords')} }}"],
      available=[f"OR = {{ has_global_flag = {done('IC_usa_vietnamization')} has_war_support < 0.3 }}", "NOT = { has_country_flag = IC_accords_offered }"],
      cost=50, repeat=90, once=False, hist="1973.1.27",
      effect=["set_country_flag = { flag = IC_accords_offered days = 60 value = 1 }", "VIN = { country_event = { id = indochina.40 } }"],
      ai_base=0.3, ai=["factor = 10 has_war_support < 0.3", "factor = 10 IC_USA_dove = yes", "factor = 0.1 IC_USA_hawk = yes"])
    D("IC_usa_bring_the_boys_home", "USA", W, "generic_break_treaty", "Bring the Boys Home",
      "Leave now, without a treaty. The troops come home, the Anti-communist Forces are dissolved, the war is Saigon's alone, and America's word will count for less.",
      visible=[us_war, "NOT = { has_global_flag = IC_us_left_war }"], available=["OR = { has_war_support < 0.25 IC_USA_dove = yes }"], cost=0,
      effect=["IC_us_leave_the_war = yes", "add_war_support = 0.05", "add_stability = -0.05",
              "if = { limit = { country_exists = RVN } RVN = { add_stability = -0.15 add_war_support = -0.1 } }",
              "if = { limit = { check_variable = { IC_aid_RVN > 1 } } add_to_variable = { IC_aid_RVN = -1 } IC_refresh_aid_RVN = yes }",
              "news_event = { id = indochina.43 hours = 6 }"],
      ai_base=0.2, ai=["factor = 0 has_war_support > 0.15 NOT = { IC_USA_dove = yes }", "factor = 10 IC_USA_dove = yes has_war_support < 0.3",
                       "factor = 0 IC_USA_hawk = yes"])
    D("IC_usa_return_to_vietnam", "USA", W, "generic_military", "Return to Vietnam",
      f"Saigon is falling. Break the promise to stay out and send the troops back in: the Anti-communist Forces are formed again and the "
      f"commitment returns to {US_COMMITMENT[1]['name']}.",
      visible=["has_global_flag = IC_us_left_war", "IC_south_at_war = yes"], available=["OR = { has_war_support > 0.4 AND = { IC_USA_hawk = yes has_war_support > 0.3 } }"],
      cost=100, repeat=180, once=False,
      effect=["clr_global_flag = IC_us_left_war",
              "if = { limit = { RVN = { has_war_with = VIN } } add_to_war = { targeted_alliance = RVN enemy = VIN hostility_reason = asked_to_join } }",
              "else = { add_to_war = { targeted_alliance = RVN enemy = NLF hostility_reason = asked_to_join } }",
              "IC_free_world_form = yes", "IC_free_world_add_SIA = yes",
              f"{ISLAND_STATE} = {{ teleport_armies = {{ to_state = {SAIGON} limit = {{ original_tag = USA }} }} }}", "add_war_support = -0.05",
              f"if = {{ limit = {{ check_variable = {{ IC_us_commitment < 1 }} }} {' '.join(up_tt(1))} }}"],
      ai_base=0.2, ai=["factor = 0 NOT = { RVN = { surrender_progress > 0.5 } } NOT = { IC_USA_hawk = yes }",
                       "factor = 10 IC_USA_hawk = yes RVN = { surrender_progress > 0.25 }", "factor = 0 IC_USA_dove = yes"])

    # ---------------------------------------------------------------- North Vietnam
    D("IC_vin_found_the_nlf", "VIN", W, "generic_military", "Found the National Liberation Front",
      "The 1956 elections never came. Arm the southern cadres and launch the insurgency from War Zone C and the U Minh forest.",
      visible=["NOT = { has_global_flag = indochina_nlf_founded }", "NOT = { country_exists = NLF }", "country_exists = RVN",
               f"RVN = {{ owns_state = {S('War Zone C')} owns_state = {S('U Minh Forest')} }}"],
      available=["date > 1959.5.1"], cost=25, hist="1960.12.20",
      effect=["set_global_flag = indochina_nlf_founded", "RVN = { release = NLF }",
              "NLF = { declare_war_on = { target = RVN type = annex_everything } }"] + c.found_control +
             ["NLF = { give_military_access = VIN }", "VIN = { give_military_access = NLF }",
              "NLF = {", "if = { limit = { NOT = { has_idea = IC_peoples_war } } add_ideas = IC_peoples_war }",
              "if = { limit = { NOT = { has_idea = IC_ho_chi_minh_trail } } add_ideas = IC_ho_chi_minh_trail }",
              "if = { limit = { NOT = { has_idea = IC_base_areas } } add_ideas = IC_base_areas }",
              "add_ideas = { service_by_requirement war_economy }", "}",
              "RVN = { if = { limit = { NOT = { has_idea = IC_vc_base_areas } } add_ideas = IC_vc_base_areas } }",
              "if = { limit = { country_exists = USA } USA = { if = { limit = { NOT = { has_idea = IC_vc_base_areas } } add_ideas = IC_vc_base_areas } } }",
              "NLF = { load_oob = \"NLF_founding\" }"],
      ai=["factor = 3 RVN = { has_stability < 0.4 }"])
    D("IC_vin_open_southern_front", "VIN", W, "generic_military", "Open the Southern Front",
      "Send the People's Army of Vietnam down the trail and enter the war in the South alongside the Viet Cong.",
      visible=["country_exists = NLF", "country_exists = RVN", "NOT = { has_war_with = RVN }"], available=["NLF = { has_war_with = RVN }"],
      hist="1964.8.2",
      effect=["add_to_war = { targeted_alliance = NLF enemy = RVN hostility_reason = asked_to_join }", "NLF = { give_military_access = VIN }"],
      ai=["factor = 3 NLF = { surrender_progress > 0.2 }", "factor = 3 country_exists = USA USA = { has_war_with = NLF }"])
    D("IC_vin_general_offensive", "VIN", W, "generic_operation", "General Offensive, General Uprising",
      "Strike every city of the South at once during the Tet truce. If the people rise, the war ends this year; if not, the Viet Cong will pay for it.",
      visible=["country_exists = NLF", "country_exists = RVN"], available=["date > 1967.7.1", "has_war_with = RVN", "NLF = { has_war_with = RVN }"],
      cost=50, hist="1968.1.30",
      effect=["add_timed_idea = { idea = IC_general_offensive days = 60 }",
              "NLF = { add_timed_idea = { idea = IC_general_offensive days = 60 } add_manpower = 20000 }"] + tet_loads +
             ["news_event = { id = indochina.20 hours = 6 }",
              "if = { limit = { country_exists = USA USA = { IC_usa_fighting_in_vietnam = yes } } USA = { country_event = { id = indochina.21 days = 3 } } }",
              "RVN = { country_event = { id = indochina.22 days = 7 } }", "NLF = { country_event = { id = indochina.23 days = 75 } }"],
      ai=["factor = 2 country_exists = USA USA = { has_war_with = VIN }"])
    D("IC_vin_paris_talks", "VIN", W, "generic_political_discourse", "Talks in Paris",
      "Agree to talk with the Americans in Paris, and keep fighting while the talks go on.",
      visible=["country_exists = USA", "NOT = { has_global_flag = IC_paris_talks }"],
      available=["USA = { IC_usa_fighting_in_vietnam = yes }",
                 f"OR = {{ has_global_flag = IC_us_seeks_talks has_global_flag = {done('IC_vin_general_offensive')} USA = {{ has_war_support < 0.35 }} "
                 "has_country_flag = IC_north_first }"],
      hist="1968.5.13",
      effect=["set_global_flag = IC_paris_talks", "add_political_power = 50", "USA = { add_war_support = 0.03 }"],
      ai=["factor = 3 has_war_support < 0.5", "factor = 3 has_country_flag = IC_north_first"])
    D("IC_vin_easter_offensive", "VIN", W, "generic_operation", "The Nguyen Hue Offensive",
      "With the Americans leaving, attack in the open: tanks across the DMZ, in the highlands and up Route 13 towards Saigon.",
      visible=["country_exists = RVN"], available=["has_war_with = RVN", f"OR = {{ has_global_flag = {done('IC_usa_vietnamization')} has_global_flag = IC_us_left_war date > 1971.6.1 }}"],
      cost=50, hist="1972.3.30",
      effect=["add_timed_idea = { idea = IC_easter_offensive days = 120 }", "VIN = { load_oob = \"VIN_easter_offensive\" }",
              f"add_manpower = -{oobs['VIN_easter_offensive']}", "add_war_support = -0.02"],
      ai=["factor = 3 NOT = { USA = { has_war_with = VIN } }", "factor = 0.3 has_country_flag = IC_north_first"])
    D("IC_vin_final_offensive", "VIN", W, "generic_operation", "The Ho Chi Minh Campaign",
      "The Americans are gone and will not come back. Take Ban Me Thuot, cut the South in two and drive on Saigon.",
      visible=["country_exists = RVN"],
      available=["has_war_with = RVN", "OR = { has_global_flag = IC_us_left_war NOT = { USA = { has_war_with = VIN } } }",
                 "OR = { date > 1974.6.1 RVN = { surrender_progress > 0.2 } }"], cost=50, hist="1975.3.4",
      effect=["add_timed_idea = { idea = IC_final_offensive days = 150 }", "VIN = { load_oob = \"VIN_final_offensive\" }",
              f"add_manpower = -{oobs['VIN_final_offensive']}",
              "if = { limit = { country_exists = USA USA = { check_variable = { IC_aid_RVN < 2 } } } RVN = { add_timed_idea = { idea = IC_southern_collapse days = 90 } } }"],
      ai_base=2, ai=["factor = 0.5 has_country_flag = IC_north_first"])

    # ---------------------------------------------------------------- China
    D("IC_prc_support_troops", "PRC", W, "generic_army_support", "Send Support Troops",
      "Resist America, aid Vietnam: send anti-aircraft divisions, railway engineers and road builders to the North, so its own army can go south.",
      visible=["country_exists = VIN", "NOT = { VIN = { has_idea = IC_chinese_support_troops } }"],
      available=["VIN = { OR = { has_war_with = USA has_idea = IC_under_the_bombs } }"], cost=50, hist="1965.6.9",
      effect=["VIN = { add_ideas = IC_chinese_support_troops }", "add_manpower = -20000"], ai_base=2)
    D("IC_prc_withdraw_support_troops", "PRC", W, "generic_break_treaty", "Bring the Support Troops Home",
      "The bombing has stopped and relations with Hanoi have cooled. Bring the engineers and gunners home.",
      visible=["country_exists = VIN", "VIN = { has_idea = IC_chinese_support_troops }"], cost=0, hist="1970.7.1",
      effect=["VIN = { remove_ideas = IC_chinese_support_troops }", "add_manpower = 20000"],
      ai_base=0.1, ai=["factor = 20 NOT = { VIN = { has_war_with = USA } }"])
    D("IC_prc_resist_america", "PRC", W, "generic_military", "Resist America, Aid Vietnam!",
      "American and South Vietnamese troops stand on North Vietnamese soil. As in Korea, the People's Liberation Army will not wait for them at the Yalu.",
      visible=["country_exists = VIN", "VIN = { OR = { has_war_with = RVN has_war_with = USA } }", "NOT = { has_war_with = USA }"],
      available=["VIN = { any_owned_state = { OR = { is_controlled_by = USA is_controlled_by = RVN } } }"], cost=100,
      effect=["VIN = { give_military_access = PRC }",
              "if = { limit = { VIN = { has_war_with = RVN } } add_to_war = { targeted_alliance = VIN enemy = RVN hostility_reason = asked_to_join } }",
              "else = { add_to_war = { targeted_alliance = VIN enemy = USA hostility_reason = asked_to_join } }",
              "add_war_support = 0.1", "news_event = { id = indochina.61 hours = 6 }"],
      ai_base=10)
    # ---------------------------------------------------------------- Thailand
    D("IC_sia_send_the_cobras", "SIA", W, "generic_military", "Send the Queen's Cobras",
      "Send a volunteer regiment to fight beside the Americans in South Vietnam, paid for by Washington. Thailand joins the Anti-communist Forces.",
      visible=["IC_south_at_war = yes"], available=["country_exists = USA", "USA = { IC_usa_fighting_in_vietnam = yes }"], cost=50, hist="1967.9.20",
      effect=["RVN = { give_military_access = SIA }",
              "if = { limit = { NOT = { has_war_with = VIN } NOT = { has_war_with = NLF } }",
              "if = { limit = { RVN = { has_war_with = VIN } } add_to_war = { targeted_alliance = RVN enemy = VIN hostility_reason = asked_to_join } }",
              "else = { add_to_war = { targeted_alliance = RVN enemy = NLF hostility_reason = asked_to_join } }", "}",
              "if = { limit = { country_exists = USA } USA = { IC_free_world_add_SIA = yes } }",
              ] + spawns["SIA_cobras"][0] + [f"add_manpower = -{spawns['SIA_cobras'][1]}"],
      ai_base=0.5, ai=["factor = 3 country_exists = USA USA = { check_variable = { IC_aid_SIA > 1 } }"])
    D("IC_sia_black_panthers", "SIA", W, "generic_military", "The Black Panther Division",
      "Replace the Cobras with a full volunteer division.",
      visible=[f"has_global_flag = {done('IC_sia_send_the_cobras')}", "NOT = { has_global_flag = IC_us_left_war }"],
      available=["OR = { has_war_with = VIN has_war_with = NLF }"], hist="1968.7.15",
      effect=['delete_units = { division_template = "RTA Volunteer Regiment" disband = yes }',
              "if = { limit = { country_exists = USA } USA = { IC_free_world_add_SIA = yes } }"] + spawns["SIA_black_panthers"][0]
             + [f"add_manpower = -{spawns['SIA_black_panthers'][1]}"])   # the Cobras go home (disbanded) and the division comes

    # ---------------------------------------------------------------- South Vietnam
    D("IC_rvn_break_the_sects", "RVN", SG, "generic_police_action", "Break the Sects",
      "Send the army against the Binh Xuyen in Saigon, then against the Hoa Hao and Cao Dai warlords. Their armies are disbanded.",
      visible=["has_idea = IC_the_sects"], cost=50, hist="1955.4.28",
      effect=["remove_ideas = IC_the_sects", 'delete_units = { division_template = "Sect Army" disband = yes }', "add_stability = 0.1",
              "add_war_support = 0.05", "add_manpower = 5000"], ai_base=2)
    D("IC_rvn_buy_off_the_sects", "RVN", SG, "generic_fundraising", "Buy the Sects",
      "Pay the sect leaders: they keep their fiefs and their armies fight for the government.",
      visible=["has_idea = IC_the_sects"], cost=100,
      effect=["remove_ideas = IC_the_sects", "add_timed_idea = { idea = IC_sect_payments days = 365 }", "add_stability = 0.05"],
      ai_base=0.5, ai=["factor = 2 has_political_power > 150"])
    D("IC_rvn_proclaim_the_republic", "RVN", SG, "generic_political_rally", "Proclaim the Republic",
      "Depose Bao Dai by referendum and proclaim the Republic of Vietnam, with Diem as its president.",
      visible=["has_cosmetic_tag = RVN_SOV"], available=["NOT = { has_idea = IC_the_sects }"], cost=50, hist="1955.10.26",
      effect=["drop_cosmetic_tag = yes",
              "# Diem leads both parties (characters file): the Republic makes his authoritarian democracy the ruling one",
              "if = { limit = { has_character = RVN_ngo_dinh_diem }",
              "set_politics = { ruling_party = authoritarian_democracy elections_allowed = no }", set_pops(POP_AFTER["RVN_republic"]),
              "promote_character = { character = RVN_ngo_dinh_diem ideology = authoritarianism }", "}",
              "add_stability = 0.05", "add_war_support = 0.03"], ai_base=3)
    D("IC_rvn_send_the_french_home", "RVN", SG, "generic_break_treaty", "Send the French Home",
      "Ask France to withdraw the Expeditionary Corps. The Americans will train the army instead.",
      visible=["has_idea = IC_french_corps"], hist="1956.4.28", effect=["IC_french_leave = yes"],
      ai=["factor = 3 NOT = { has_idea = IC_the_sects }"])
    D("IC_rvn_reconcile_the_buddhists", "RVN", SG, "generic_civil_support", "Reconcile with the Buddhists",
      "Free the arrested monks, lift the flag ban and meet the Buddhists' demands. Diem keeps power, if not face.",
      visible=["OR = { has_idea = IC_buddhist_crisis has_idea = IC_buddhist_protests }"], cost=100,
      effect=["if = { limit = { has_idea = IC_buddhist_crisis } remove_ideas = IC_buddhist_crisis }",
              "if = { limit = { has_idea = IC_buddhist_protests } remove_ideas = IC_buddhist_protests }",
              "add_stability = 0.05", "set_global_flag = IC_buddhists_reconciled"],
      ai=["factor = 2 has_political_power > 120"])
    D("IC_rvn_national_leadership_council", "RVN", SG, "generic_political_address", "The National Leadership Council",
      "The young generals end the coups: Nguyen Van Thieu as head of state, Nguyen Cao Ky as prime minister, and a new constitution to follow.",
      visible=["has_idea = IC_juntas"], available=["NOT = { has_country_flag = IC_junta_years }"], cost=50, hist="1965.6.19",
      effect=["remove_ideas = IC_juntas", "# the generals' council is a junta: military rule, whatever came before",
              "set_politics = { ruling_party = military elections_allowed = no }",
              "IC_install_RVN_nguyen_van_thieu = yes",
              "set_party_name = { ideology = military long_name = RVN_military_party_nlc_long name = RVN_military_party_nlc }", "add_stability = 0.1"],
      ai_base=3)
    loc("RVN_military_party_nlc", "Leadership Council")
    loc("RVN_military_party_nlc_long", "National Leadership Council")
    D("IC_rvn_second_republic", "RVN", SG, "generic_political_rally", "The Second Republic",
      "The new constitution calls for an elected president and assembly. Thieu runs with Ky as his running mate, and the "
      "generals' council gives way to the Second Republic: elections, a legislature and a press, under a president who is "
      "still a general.",
      visible=["has_government = military", "has_character = RVN_nguyen_van_thieu", f"has_global_flag = {done('IC_rvn_national_leadership_council')}"],
      available=["date > 1967.3.31"], cost=50, hist="1967.9.3",
      effect=["# a constitution, an assembly and an elected president: Thieu's Second Republic is an authoritarian democracy (Dan, 10 Dec 2026)",
              "set_politics = { ruling_party = authoritarian_democracy elections_allowed = no }", set_pops(POP_AFTER["RVN_second_republic"]),
              "promote_character = { character = RVN_nguyen_van_thieu ideology = authoritarianism }",
              "set_party_name = { ideology = authoritarian_democracy long_name = RVN_authoritarian_democracy_party_1968_long "
              "name = RVN_authoritarian_democracy_party_1968 }",
              "add_stability = 0.05"],
      ai_base=2, ai=["factor = 2 has_stability > 0.4"])
    D("IC_rvn_general_mobilization", "RVN", SG, "generic_nationalism", "General Mobilization",
      "After Tet, call up every man from eighteen to thirty-eight.",
      available=["OR = { has_war_with = NLF has_war_with = VIN }", f"OR = {{ has_global_flag = {done('IC_vin_general_offensive')} has_war_support > 0.5 }}"],
      cost=50, hist="1968.6.19", effect=["add_ideas = service_by_requirement", "add_war_support = 0.05", "add_stability = -0.05"],
      ai=["factor = 3 surrender_progress > 0.1"])
    D("IC_rvn_land_to_the_tiller", "RVN", SG, "generic_welfare", "Land to the Tiller",
      "Give the land to the peasants who farm it, with the landlords paid by the state and by American aid.",
      visible=["NOT = { has_idea = IC_juntas }", "NOT = { has_cosmetic_tag = RVN_SOV }"], available=["date > 1969.1.1"], cost=100, hist="1970.3.26",
      effect=["add_ideas = IC_land_to_the_tiller", "if = { limit = { country_exists = NLF } NLF = { add_manpower = -10000 } }"], ai_base=2)

    # ---------------------------------------------------------------- Laos
    D("IC_ptl_armed_struggle", "PTL", LA, "generic_guerilla_base", "Return to the Armed Struggle",
      "The royal government has jailed Souphanouvong and tried to disarm our battalions. Take to the hills again.",
      visible=["country_exists = LAO", "NOT = { has_war_with = LAO }", f"NOT = {{ has_global_flag = {done('IC_lao_geneva_neutralisation')} }}"],
      available=["date > 1958.6.1"], hist="1959.5.19",
      effect=["declare_war_on = { target = LAO type = annex_everything }", "give_military_access = VIN", "add_war_support = 0.1"],
      ai=["factor = 3 LAO = { has_stability < 0.4 }"])
    D("IC_lao_geneva_neutralisation", "LAO", LA, "generic_political_discourse", "Neutralise Laos at Geneva",
      "Accept the great powers' settlement: a neutral Laos under a coalition government of the three princes.",
      visible=["country_exists = PTL", "has_war_with = PTL"], available=["date > 1961.5.16"], cost=50, hist="1962.7.23",
      effect=["white_peace = { tag = PTL }", "add_ideas = IC_lao_neutrality"],
      ai=["factor = 3 surrender_progress > 0.2"])
    D("IC_ptl_leave_the_coalition", "PTL", LA, "generic_break_treaty", "Leave the Coalition",
      "Quinim Pholsena is dead and the neutralists have split. The coalition is finished.",
      visible=[f"has_global_flag = {done('IC_lao_geneva_neutralisation')}", "country_exists = LAO", "NOT = { has_war_with = LAO }"],
      available=["date > 1962.12.1"], hist="1963.4.1",
      effect=["declare_war_on = { target = LAO type = annex_everything }",
              "if = { limit = { LAO = { has_idea = IC_lao_neutrality } } LAO = { remove_ideas = IC_lao_neutrality } }"])

    # ---------------------------------------------------------------- Cambodia
    D("IC_cam_renounce_us_aid", "CAM", CA, "generic_break_treaty", "Renounce American Aid",
      "The Americans plot with our enemies. Cambodia will do without their money and their advisers.",
      visible=["country_exists = USA", "USA = { check_variable = { IC_aid_CAM > 0 } }", "NOT = { has_cosmetic_tag = CAM_KHR }"], hist="1963.11.20",
      effect=["USA = { set_variable = { IC_aid_CAM = 0 } IC_refresh_aid_CAM = yes }", "set_global_flag = IC_cam_refused_us_aid", "add_stability = 0.05"],
      ai_base=0.3)
    D("IC_cam_sihanouk_trail", "CAM", CA, "generic_trucks", "The Sihanouk Trail",
      "Let Chinese arms for the Viet Cong land at Sihanoukville and cross Cambodia to the border sanctuaries, for a share of the cargo.",
      visible=["country_exists = VIN", "NOT = { has_cosmetic_tag = CAM_KHR }", "NOT = { has_war_with = VIN }"],
      available=["OR = { VIN = { has_war_with = RVN } AND = { country_exists = NLF NLF = { has_war_with = RVN } } }"], hist="1966.5.1",
      effect=["give_military_access = VIN", "if = { limit = { country_exists = NLF } give_military_access = NLF }", "add_ideas = IC_sihanouk_trail",
              "set_global_flag = IC_sihanouk_trail_open", "add_political_power = 50"],
      ai_base=0.5, ai=["factor = 2 RVN = { surrender_progress > 0.1 }"])
    D("IC_cam_lon_nol_coup", "CAM", CA, "generic_military", "Lon Nol's Coup",
      "While Sihanouk is abroad, the National Assembly deposes him and General Lon Nol takes power. Cambodia becomes the Khmer Republic, closes "
      "its border to the North Vietnamese and opens it to American and South Vietnamese troops.",
      visible=["NOT = { has_global_flag = indochina_lon_nol_coup }"],
      available=["OR = { date > 1970.3.17 AND = { has_idea = IC_sihanouk_trail has_stability < 0.35 date > 1968.1.1 } }"], cost=25, hist="1970.3.18",
      effect=c.lon_nol_effect + ["if = { limit = { has_idea = IC_sihanouk_trail } remove_ideas = IC_sihanouk_trail }", "clr_global_flag = IC_sihanouk_trail_open",
                                 "clr_global_flag = IC_cam_refused_us_aid"],
      ai_base=0.3, ai=["factor = 3 has_stability < 0.35"])
    D("IC_prc_back_khmer_rouge", "PRC", CA, "generic_military", "Back the Khmer Rouge Uprising",
      "Pol Pot's Communist Party of Kampuchea is ready to take up arms against Sihanouk. Give it Beijing's blessing and weapons, and the "
      "Khmer Rouge rise in the northeastern hills.",
      visible=["NOT = { has_global_flag = indochina_khmer_rouge_rose }", "NOT = { country_exists = KHR }", "country_exists = CAM",
               f"CAM = {{ owns_state = {S('Ratanakiri')} }}"],
      available=["date > 1968.1.16"], cost=25, hist="1968.1.17",
      effect=["indochina_khmer_rouge_uprising = yes", "KHR = { add_equipment_to_stockpile = { type = infantry_equipment_1 amount = 1000 producer = PRC } }"],
      ai_base=0.3, ai=["factor = 3 CAM = { has_stability < 0.5 }"])

    # ---------------------------------------------------------------- foreign aid
    for d_, r in AID_PAIRS:
        rn = AID_NAMES[r]
        extra = ["NOT = { has_global_flag = IC_cam_refused_us_aid }"] if r == "CAM" else []
        war_r = {"RVN": "IC_south_at_war = yes", "LAO": "LAO = { OR = { has_war_with = PTL has_war_with = VIN } }",
                 "SIA": "SIA = { OR = { has_war_with = VIN has_war_with = NLF has_war_with = PTL } }",
                 "CAM": "CAM = { OR = { has_war_with = VIN has_war_with = KHR } }", "VIN": "VIN = { OR = { has_war_with = RVN has_war_with = USA } }"}[r]
        D(f"IC_{d_.lower()}_aid_{r}_up", d_, A, "generic_trucks" if d_ == "USA" else "generic_army_support", f"More Aid to {rn}",
          f"Raise the aid to {rn} by one level (of three): more equipment every month, for more political power.",
          visible=[f"country_exists = {r}", f"check_variable = {{ IC_aid_{r} < 3 }}"] + extra,
          available=[f"NOT = {{ has_war_with = {r} }}"], cost=25, repeat=60, once=False,
          effect=[f"add_to_variable = {{ IC_aid_{r} = 1 }}", f"IC_refresh_aid_{r} = yes"],
          ai_base=0.5, ai=["factor = 0 has_political_power < 50", f"factor = 4 {war_r}"] +
                          (["factor = 0.2 IC_USA_dove = yes", "factor = 2 IC_USA_hawk = yes"] if d_ == "USA" else []))
        D(f"IC_{d_.lower()}_aid_{r}_down", d_, A, "generic_break_treaty", f"Less Aid to {rn}",
          f"Cut the aid to {rn} by one level.",
          visible=[f"country_exists = {r}", f"check_variable = {{ IC_aid_{r} > 0 }}"], cost=0, repeat=60, once=False,
          effect=[f"add_to_variable = {{ IC_aid_{r} = -1 }}", f"IC_refresh_aid_{r} = yes"],
          ai_base=0.05, ai=["factor = 40 has_political_power < 0", f"factor = 0.2 {war_r}"] +
                           (["factor = 5 IC_USA_dove = yes has_global_flag = IC_us_left_war"] if d_ == "USA" else []))
        D(f"IC_{r.lower()}_ask_for_aid", r, A, "generic_fundraising", f"Ask {'Washington' if d_ == 'USA' else 'Beijing'} for More Aid",
          f"Send a delegation to {'Washington' if d_ == 'USA' else 'Beijing'} to ask for more weapons and money.",
          visible=[f"country_exists = {d_}", f"{d_} = {{ check_variable = {{ IC_aid_{r} < 3 }} }}"],
          available=["NOT = { has_country_flag = IC_asked_for_aid }", f"NOT = {{ has_war_with = {d_} }}"], cost=25, repeat=180, once=False,
          effect=["set_country_flag = { flag = IC_asked_for_aid days = 180 value = 1 }",
                  f"{d_} = {{ country_event = {{ id = indochina.{30 if d_ == 'USA' else 33} }} }}"],
          ai_base=0.3, ai=[f"factor = 5 {war_r}"])

    # ---------------------------------------------------------------- write the decisions, their effects and the enforcement
    cats = {}
    for d in decs:
        cats.setdefault(d.cat, []).append(d)
    dec_lines = []
    weekly = {}
    for cat, ds in cats.items():
        dec_lines.append(f"{cat} = {{")
        for d in ds:
            vis = ([f"NOT = {{ has_global_flag = {done(d.key)} }}"] if d.once else []) + list(d.visible)
            body = [f"{d.key} = {{", f"icon = {d.icon}", f"allowed = {{ original_tag = {d.tag} }}"]
            body += ["visible = {"] + vis + ["}"] if vis else []
            body += ["available = {"] + list(d.available) + ["}"] if d.available else []
            body += [f"cost = {d.cost}"]
            if d.once:
                body.append("fire_only_once = yes")
            if d.repeat:
                body.append(f"days_re_enable = {d.repeat}")
            body += ["complete_effect = {", f"IC_do_{d.key[3:]} = yes", "}",
                     "ai_will_do = {", f"base = {d.ai_base:g}", f"modifier = {{ factor = 0 IC_hist_{d.tag} = yes }}"]
            body += [f"modifier = {{ {m} }}" for m in d.ai] + ["}", "}"]
            dec_lines += fmt(body, 1) + [""]
            eff = [f"IC_do_{d.key[3:]} = {{"] + list(d.effect)
            if d.once:
                eff.append(f"set_global_flag = {done(d.key)}")
            eff += [log(f"[Root.GetName]: {d.key}"), "}"]
            effects += fmt(eff) + [""]
            loc(d.key, d.name)
            loc(d.key + "_desc", d.desc)
            # historical mode: an AI country takes it in the week after the historical date
            runs = d.enforce or ([(d.hist, [])] if d.hist else [])
            for dt, more in runs:
                lim = ["is_ai = yes", f"IC_hist_{d.tag} = yes", f"date > {dt}"]
                if d.once:
                    lim.append(f"NOT = {{ has_global_flag = {done(d.key)} }}")
                lim += vis[1:] if d.once else vis
                lim += list(d.available) + list(more)
                weekly.setdefault(d.tag, []).extend(fmt([f"# {d.name} ({dt})", "if = {", "limit = {"] + lim + ["}", f"IC_do_{d.key[3:]} = yes", "}"]))
        dec_lines += ["}", ""]
    # ---------------------------------------------------------------- Viet Cong base areas on the map (Dan, 10 Dec 2026)
    # Information only, never taken: a decision per South Vietnamese state with base areas, its icon on the map over the state
    # (the game targets decisions at states, not provinces), its tooltip the status of each area there. The Viet Cong and North
    # Vietnam see every area; South Vietnam and the United States those whose heart the Viet Cong hold. The recruiting itself is
    # on_monthly_NLF (s08); the months until each area's next battalion are the global variables IC_ba_wait_<area>.
    by_state = {}
    for pk in c.pockets.values():
        by_state.setdefault(c.state_of(pk["heart"]), []).append(pk)
    ba_lines = [f"{BA} = {{"]
    st_loc = {"GONE": "The Viet Cong are gone.",
              "PEACE": "§YQuiet§!: the Viet Cong are not at war with Saigon, so nothing is raised.",
              "LOST": "§RNot held§!: the heart is not in Viet Cong hands, so nothing is raised here.",
              "WAIT3": "§YHeld§!: next battalion in three months.", "WAIT2": "§YHeld§!: next battalion in two months.",
              "WAIT1": "§YHeld§!: next battalion next month.",
              "CAP": f"§YHeld and ready§!, but the Viet Cong already field {RECRUIT['max_divisions']} units.",
              "MANPOWER": f"§YHeld and ready§!, but the Viet Cong have less than {RECRUIT['manpower']:,} manpower.",
              "READY": "§GHeld and ready§!: a battalion within the month."}
    assert RECRUIT["cooldown_months"] == 3, "the WAIT texts count down from three months"
    for k_, v_ in st_loc.items():
        loc(f"IC_BA_ST_{k_}", v_)
    loc("IC_BA_HINT_VC", "Hold the hearts: an area whose heart is taken raises nothing until it is won back.")
    loc("IC_BA_HINT_ENEMY", "Take an area's heart to stop it raising battalions.")
    sl = ["# The status of each Viet Cong base area, for the Viet Cong Base Areas decisions (war.py). The first text whose trigger", "# holds is shown.", "",
          "defined_text = {", "\tname = IC_ba_hint",
          "\ttext = { trigger = { OR = { original_tag = NLF original_tag = VIN } } localization_key = IC_BA_HINT_VC }",
          "\ttext = { localization_key = IC_BA_HINT_ENEMY }", "}", ""]
    for sid_, pks in sorted(by_state.items()):
        key = f"IC_base_area_{sid_}"
        held = " ".join(f"NLF = {{ controls_province = {pk['heart']} }}" for pk in pks)
        ba_lines += fmt([f"{key} = {{", "icon = generic_guerilla_base",
                         "allowed = { OR = { original_tag = NLF original_tag = VIN original_tag = RVN original_tag = USA } }",
                         "state_target = yes", f"targets = {{ {sid_} }}", f"target_trigger = {{ FROM = {{ state = {sid_} }} }}",
                         "target_root_trigger = { country_exists = NLF }", "on_map_mode = map_and_decisions_view",
                         "visible = {", "country_exists = NLF", f"OR = {{ original_tag = NLF original_tag = VIN {held} }}", "}",
                         "available = { hidden_trigger = { always = no } }", "cost = 0", "ai_will_do = { base = 0 }", "}"], 1) + [""]
        names_ = [pk["name"] for pk in pks]
        loc(key, names_[0] if len(names_) == 1 else ", ".join(names_[:-1]) + " and " + names_[-1])
        loc(key + "_desc", f"Viet Cong base area{'s' if len(pks) > 1 else ''} in [FROM.GetName]. While the Viet Cong hold an area's heart, the "
                           f"province at its centre, it raises a Local Force battalion every {every} months for {RECRUIT['manpower']:,} "
                           "manpower.\\n\\n" + "\\n".join(f"§Y{pk['name']}§!: [IC_ba_status_{pk['key']}]" for pk in pks) + "\\n\\n[IC_ba_hint]")
        for pk in pks:
            v = f"global.IC_ba_wait_{pk['key']}"
            sl += ["defined_text = {", f"\tname = IC_ba_status_{pk['key']}",
                   "\ttext = { trigger = { NOT = { country_exists = NLF } } localization_key = IC_BA_ST_GONE }",
                   "\ttext = { trigger = { NLF = { NOT = { has_war_with = RVN } } } localization_key = IC_BA_ST_PEACE }",
                   f"\ttext = {{ trigger = {{ NLF = {{ NOT = {{ controls_province = {pk['heart']} }} }} }} localization_key = IC_BA_ST_LOST }}",
                   f"\ttext = {{ trigger = {{ check_variable = {{ {v} > 2 }} }} localization_key = IC_BA_ST_WAIT3 }}",
                   f"\ttext = {{ trigger = {{ check_variable = {{ {v} > 1 }} }} localization_key = IC_BA_ST_WAIT2 }}",
                   f"\ttext = {{ trigger = {{ check_variable = {{ {v} > 0 }} }} localization_key = IC_BA_ST_WAIT1 }}",
                   f"\ttext = {{ trigger = {{ NLF = {{ NOT = {{ num_divisions < {RECRUIT['max_divisions']} }} }} }} localization_key = IC_BA_ST_CAP }}",
                   f"\ttext = {{ trigger = {{ NLF = {{ NOT = {{ has_manpower > {RECRUIT['manpower'] - 1} }} }} }} localization_key = IC_BA_ST_MANPOWER }}",
                   "\ttext = { localization_key = IC_BA_ST_READY }", "}", ""]
    dec_lines += ba_lines + ["}", ""]
    files["common/scripted_localisation/indochina_base_areas.txt"] = "\n".join(sl) + "\n"
    # ---------------------------------------------------------------- the American commitment's status, for its category's text
    cl = ["# The American commitment's status, for the American Commitment decisions (war.py). The first text whose trigger holds is shown.", "",
          "defined_text = {", "\tname = IC_us_level_name"]
    for k, cm in enumerate(US_COMMITMENT):
        cl.append(f"\ttext = {{ trigger = {{ USA = {{ {veq('IC_us_commitment', k)} }} }} localization_key = IC_US_LEVEL_{k} }}")
        loc(f"IC_US_LEVEL_{k}", cm["name"])
    cl += ["}", "", "defined_text = {", "\tname = IC_us_ceiling_status",
           "\ttext = { trigger = { USA = { check_variable = { IC_us_in_theatre > IC_us_ceiling } } } localization_key = IC_US_OVER_CEILING }",
           "\ttext = { localization_key = IC_US_EMPTY }", "}", "", "defined_text = {", "\tname = IC_us_pushback_line",
           "\ttext = { trigger = { USA = { has_country_flag = IC_congress_grace } } localization_key = IC_US_PUSHBACK_GRACE }"]
    loc("IC_US_OVER_CEILING", " §R(over the ceiling: war support falls every month)§!")
    loc("IC_US_EMPTY", "")
    loc("IC_US_PUSHBACK_GRACE", "Congress has had its say: it will not push back again for a while.")
    for k, cm in enumerate(US_COMMITMENT):
        if cm["pushback"]:
            cl.append(f"\ttext = {{ trigger = {{ USA = {{ {veq('IC_us_commitment', k)} }} }} localization_key = IC_US_PUSHBACK_{k} }}")
            loc(f"IC_US_PUSHBACK_{k}", f"Congress pushes back if war support falls below §Y{cm['pushback']:.0%}§!.")
    cl += ["\ttext = { localization_key = IC_US_PUSHBACK_NONE }", "}"]
    loc("IC_US_PUSHBACK_NONE", "Congress does not push back at this step.")
    files["common/scripted_localisation/indochina_us_commitment.txt"] = "\n".join(cl) + "\n"
    files["common/decisions/indochina_war.txt"] = "\n".join(dec_lines) + "\n"
    cat_txt = []
    allowed = {W: ["USA", "VIN", "PRC", "SIA"], A: ["USA", "PRC", "RVN", "LAO", "SIA", "CAM", "VIN"], SG: ["RVN"], LA: ["LAO", "PTL"], CA: ["PRC", "CAM"],
               BA: ["NLF", "VIN", "RVN", "USA"], UC: ["USA"]}
    icons = {W: "generic_political_actions", A: "generic_arms_trade", SG: "power_struggle", LA: "generic_foreign_policy", CA: "generic_foreign_policy",
             BA: "generic_communist_revolution", UC: "usa_intervention_mandate"}
    cat_visible = {BA: ["country_exists = NLF"]}
    priority = {W: 100, UC: 95, BA: 80}
    for k, (nm, ds) in CATEGORIES.items():
        cat_txt += fmt([f"{k} = {{", f"icon = {icons[k]}", "allowed = {", "OR = {"] + [f"original_tag = {t}" for t in allowed[k]] + ["}", "}"]
                       + (["visible = {"] + cat_visible[k] + ["}"] if k in cat_visible else [])
                       + [f"priority = {priority.get(k, 90)}", "}"]) + [""]
        loc(k, nm)
        loc(k + "_desc", ds)
    files["common/decisions/categories/indochina_categories.txt"] = "\n".join(cat_txt) + "\n"

    # =========================================================================================== periodic scripts
    # the United States: war weariness, the withdrawal, the elections, two historical events
    wst = [S(n) for n in WITHDRAWAL_STATES]
    wd = ["# Vietnamization: every few weeks the American divisions in one more state go home (the delta first, Saigon last)",
          "if = {", "limit = {", "has_global_flag = IC_us_withdrawing", "NOT = { has_country_flag = IC_withdrawal_pause }", "}",
          f"set_country_flag = {{ flag = IC_withdrawal_pause days = {WITHDRAWAL_DAYS} value = 1 }}"]
    for k, st in enumerate(wst):
        wd.append(f"{'if' if k == 0 else 'else_if'} = {{ limit = {{ divisions_in_state = {{ state = {st} size > 0 }} }} "
                  f"delete_unit = {{ state = {st} disband = yes }} {log('[Root.GetName]: American troops leave state ' + str(st))} }}")
    wd += ["else = { clr_global_flag = IC_us_withdrawing set_global_flag = IC_withdrawal_complete }", "}"]
    on_add("on_monthly_USA", fmt(wd))
    for t_ in ("RVN", "USA"):
        on_add(f"on_monthly_{t_}", fmt(["# the note on the Viet Cong base areas goes once the Viet Cong are gone", "if = {",
                                        "limit = { has_idea = IC_vc_base_areas NOT = { country_exists = NLF } }", "remove_ideas = IC_vc_base_areas", "}"]))
    on_add("on_monthly_USA", fmt(["# fighting in Vietnam without the Anti-communist Forces (a game saved before they existed, or a war entered without",
                                  "# committing the forces): form them once. A player who dismantles them later is left to it (the flag stays).",
                                  "if = {", "limit = {", us_war, "NOT = { has_global_flag = IC_us_left_war }", "NOT = { has_global_flag = IC_free_world }",
                                  "IC_south_at_war = yes", "}", "IC_free_world_form = yes", "IC_free_world_add_SIA = yes", "}"]))
    on_add("on_monthly_USA", fmt(["# while the AI fights in Vietnam, the divisions it raises at the Pacific bases (its capital) land at Saigon:",
                                  "# the island is off the map, and the AI left its new divisions there (December 2026). The teleport needs",
                                  "# the Anti-communist Forces: the game moves units only to provinces held by their owner or an ally. They go",
                                  "# only if all of them fit under the troop ceiling (the teleport takes every unit at the bases).",
                                  "IC_us_count_forces = yes", "set_temp_variable = { ic_room = IC_us_ceiling }",
                                  "subtract_from_temp_variable = { ic_room = IC_us_in_theatre }", "subtract_from_temp_variable = { ic_room = IC_us_at_home }",
                                  "if = {", "limit = {", "is_ai = yes", us_war, "NOT = { has_global_flag = IC_us_withdrawing }", "check_variable = { ic_room > -1 }",
                                  "NOT = { has_global_flag = IC_us_left_war }", f"divisions_in_state = {{ state = {ISLAND_STATE} size > 0 }}",
                                  "country_exists = RVN", "is_in_faction_with = RVN",
                                  f"{SAIGON} = {{ controller = {{ OR = {{ tag = USA is_in_faction_with = USA }} }} }}", "}",
                                  f"{ISLAND_STATE} = {{ teleport_armies = {{ to_state = {SAIGON} limit = {{ original_tag = USA }} }} }}",
                                  log("[Root.GetName]: new divisions from the Pacific bases land at Saigon"), "}"]))
    # the American commitment: the war's cost at each step, the troop ceiling, Congress (war_data.US_COMMITMENT)
    lvl = "IC_us_commitment"
    on_add("on_weekly_USA", fmt(["# the American units in Indochina and at the Pacific bases, for the American Commitment decisions",
                                 "IC_us_count_forces = yes"]))
    over_k, over_max = US_OVER_CEILING
    pb = US_PUSHBACK
    on_add("on_monthly_USA", fmt(
        ["# a war fought without committing the forces (declared by a player) is Limited War",
         "if = {", "limit = {", us_war, "check_variable = { IC_us_commitment < 1 }", "}", "IC_us_commitment_up = yes", "}",
         "# units above the troop ceiling cost war support every month",
         "IC_us_count_forces = yes",
         "if = {", "limit = {", us_war, "check_variable = { IC_us_in_theatre > IC_us_ceiling }", "}",
         "set_temp_variable = { ic_over = IC_us_in_theatre }", "subtract_from_temp_variable = { ic_over = IC_us_ceiling }",
         f"multiply_temp_variable = {{ ic_over = {-over_k:g} }}", f"clamp_temp_variable = {{ var = ic_over min = {-over_max:g} max = 0 }}",
         "add_war_support = ic_over", log("[Root.GetName]: American units above the troop ceiling cost war support"), "}",
         "# Congress pushes back when war support falls below the step's line (not on a historical AI: history decides its steps)",
         "if = {", "limit = {", us_war, "NOT = { AND = { is_ai = yes IC_hist_USA = yes } }", "NOT = { has_country_flag = IC_congress_grace }",
         "OR = {"] + [f"AND = {{ {veq(lvl, k)} has_war_support < {cm['pushback']:g} }}" for k, cm in enumerate(US_COMMITMENT) if cm["pushback"]] +
        ["}", "}", "set_country_flag = { flag = IC_congress_grace days = 30 value = 1 }", "country_event = { id = indochina.51 }", "}"]))
    on_add("on_monthly_USA", fmt(["# war weariness: more at each step of the commitment, more again while the North is bombed", "if = {",
                                  f"limit = {{ {us_war} }}"] +
                                 [f"{'if' if k == 0 else 'else_if'} = {{ limit = {{ {veq(lvl, k)} }} add_war_support = -{cm['weariness']:g} }}"
                                  for k, cm in enumerate(US_COMMITMENT)] +
                                 [f"if = {{ limit = {{ IC_north_bombed = yes }} add_war_support = -{US_BOMBING_WEARINESS:g} }}",
                                  "if = { limit = { has_war_support < 0.3 NOT = { has_global_flag = IC_antiwar_movement } }",
                                  "set_global_flag = IC_antiwar_movement", "country_event = { id = indochina.50 }", "}", "}"]))
    ev_weekly = {t: [] for t in ("USA", "VIN", "SIA", "RVN")}
    for n, (yr, (dt, (r_tok, r_nm), (d_tok, d_nm), win)) in enumerate(sorted(ELECTIONS.items()), start=1):
        y, m, dd = [int(v) for v in dt.split(".")]
        ev_weekly["USA"] += fmt([f"# the {yr} presidential election", "if = {", "limit = {", f"date > {y}.{m}.{dd - 1}", f"date < {y}.12.31",
                                 f"NOT = {{ has_global_flag = IC_election_{yr} }}", "}", f"set_global_flag = IC_election_{yr}",
                                 f"country_event = {{ id = indochina.{n} }}", "}"])
    ev_weekly["USA"] += fmt(["# Kennedy is shot in Dallas (historical mode only)", "if = {", "limit = {", "IC_hist_USA = yes", "date > 1963.11.21",
                             "NOT = { has_global_flag = IC_kennedy_shot }", "has_country_leader = { character = USA_john_f_kennedy ruling_only = yes }", "}",
                             "set_global_flag = IC_kennedy_shot", "country_event = { id = indochina.5 }", "}",
                             "# Watergate (historical mode only)", "if = {", "limit = {", "IC_hist_USA = yes", "date > 1974.8.8",
                             "NOT = { has_global_flag = IC_watergate }", "has_country_leader = { character = USA_richard_nixon ruling_only = yes }", "}",
                             "set_global_flag = IC_watergate", "country_event = { id = indochina.6 }", "}"])
    ev_weekly["VIN"] += fmt(["# Ho Chi Minh dies", "if = {", "limit = {", "date > 1969.9.1", "NOT = { has_global_flag = IC_ho_died }",
                             "has_country_leader = { character = VIN_ho_chi_minh ruling_only = yes }", "}",
                             "set_global_flag = IC_ho_died", "country_event = { id = indochina.7 }", "}"])
    ev_weekly["SIA"] += fmt(["# Sarit dies", "if = {", "limit = {", "date > 1963.12.7", "NOT = { has_global_flag = IC_sarit_died }",
                             "has_country_leader = { character = SIA_sarit_thanarat ruling_only = yes }", "}",
                             "set_global_flag = IC_sarit_died", "country_event = { id = indochina.8 }", "}"])
    ev_weekly["RVN"] += fmt(["# the Buddhist crisis: the Hue shootings of 8 May 1963, under Diem", "if = {", "limit = {", "date > 1963.5.7",
                             "NOT = { has_global_flag = IC_buddhist_crisis_began }", "has_country_leader = { character = RVN_ngo_dinh_diem ruling_only = yes }", "}",
                             "set_global_flag = IC_buddhist_crisis_began", "country_event = { id = indochina.13 }", "}",
                             "# the joint communique of 16 June 1963, if the protests go on",
                             "if = {", "limit = {", "date > 1963.6.15", "NOT = { has_global_flag = IC_communique_event }", "has_idea = IC_buddhist_protests",
                             "has_country_leader = { character = RVN_ngo_dinh_diem ruling_only = yes }", "}",
                             "set_global_flag = IC_communique_event", "country_event = { id = indochina.14 }", "}",
                             "# Nhu's pagoda raids of 21 August 1963, if the crisis goes on",
                             "if = {", "limit = {", "date > 1963.8.20", "NOT = { has_global_flag = IC_raids_event }", "has_idea = IC_buddhist_crisis",
                             "has_country_leader = { character = RVN_ngo_dinh_diem ruling_only = yes }", "}",
                             "set_global_flag = IC_raids_event", "country_event = { id = indochina.15 }", "}"])
    ev_weekly["RVN"] += fmt(["# France takes its last troops home by 1957 at the latest", "if = {", "limit = {", "date > 1956.12.31", "has_idea = IC_french_corps", "}",
                             "IC_french_leave = yes", "country_event = { id = indochina.9 }", "}"])
    for t in set(weekly) | set(ev_weekly):
        on_add(f"on_weekly_{t}", ev_weekly.get(t, []) + weekly.get(t, []))
    # South Vietnam, free mode: the generals may move on their own against an unpopular Diem
    on_add("on_monthly_RVN", fmt(["# free mode: the generals may overthrow a failing Diem without American encouragement", "if = {", "limit = {",
                                  "NOT = { IC_hist_RVN = yes }", "date > 1962.12.31",
                                  "has_country_leader = { character = RVN_ngo_dinh_diem ruling_only = yes }", "has_stability < 0.2",
                                  "has_idea = IC_buddhist_crisis", "NOT = { has_country_flag = IC_coup_pending }", "}",
                                  "random = {", "chance = 10", "set_country_flag = { flag = IC_coup_pending days = 60 value = 1 }",
                                  "country_event = { id = indochina.10 days = 7 }", "}", "}"]))
    # South Vietnam's AI army (war_data.RVN_ARMY): a regiment raised in Saigon whenever the capital is left empty, and new
    # regiments from manpower and rifles the AI leaves unused. They start empty and fill up from South Vietnam's own manpower
    # pool and stockpile, as trained units do: nothing is created for free.
    tmpl = ra["template"]
    tdef = [f'if = {{ limit = {{ NOT = {{ has_template = "{tmpl}" }} }}'] + [x for x in c.template_text("RVN", tmpl) if x] + ["}"]

    def raise_unit(strength):
        return (f'create_unit = {{ division = "division_template = \\"{tmpl}\\" start_experience_factor = 0 '
                f'start_equipment_factor = {strength} start_manpower_factor = {strength}" owner = RVN allow_spawning_on_enemy_provs = no }}')

    def raise_in_rear(strength):
        cu = raise_unit(strength)
        return [f"if = {{ limit = {{ {SAIGON} = {{ is_controlled_by = RVN }} }} {SAIGON} = {{ {cu} }} }}",
                "else_if = { limit = { any_state = { is_core_of = RVN is_controlled_by = RVN } } "
                f"random_state = {{ limit = {{ is_core_of = RVN is_controlled_by = RVN }} {cu} }} }}",
                f"else = {{ capital_scope = {{ {cu} }} }}"]
    on_add("on_monthly_RVN", fmt([
        "# the AI: a regiment for an empty Saigon", "if = {", "limit = {", "is_ai = yes", "has_war = yes",
        f"{SAIGON} = {{ is_controlled_by = RVN }}", f"NOT = {{ divisions_in_state = {{ state = {SAIGON} size > 0 }} }}",
        f"NOT = {{ USA = {{ divisions_in_state = {{ state = {SAIGON} size > 0 }} }} }}", f"has_manpower > {ra['garrison_manpower']}", "}"]
        + tdef + [f"{SAIGON} = {{ {raise_unit(ra['start_strength'])} }}",
                  log("[Root.GetName]: a regiment is raised to hold Saigon"), "}",
                  "# the AI: unused manpower and rifles become new regiments", "if = {", "limit = {", "is_ai = yes", "has_war = yes",
                  f"has_manpower > {ra['raise_manpower']}", f"has_equipment = {{ infantry_equipment > {ra['raise_rifles']} }}",
                  f"num_divisions < {ra['max_units']}", "}"]
        + tdef + raise_in_rear(ra["start_strength"])
        + ["if = {", "limit = {", f"has_manpower > {ra['rich_manpower']}", f"has_equipment = {{ infantry_equipment > {ra['rich_rifles']} }}", "}"]
        + raise_in_rear(ra["start_strength"]) + ["}", log("[Root.GetName]: new regiments from unused manpower and rifles"), "}"]))
    # North Vietnam under the bombs
    on_add("on_monthly_VIN", fmt(["# American bombing: something is hit every month, more at the higher steps of the American commitment",
                                  "if = {", "limit = { IC_north_bombed = yes }",
                                  "random_owned_controlled_state = { damage_building = { type = infrastructure damage = 1 } }",
                                  "random_owned_controlled_state = { damage_building = { type = industrial_complex damage = 1 } }",
                                  "random_owned_controlled_state = { damage_building = { type = arms_factory damage = 1 } }",
                                  f"if = {{ limit = {{ country_exists = USA USA = {{ check_variable = {{ IC_us_commitment > 2 }} }} }}",
                                  "random_owned_controlled_state = { damage_building = { type = infrastructure damage = 1 } }", "}",
                                  f"if = {{ limit = {{ country_exists = USA USA = {{ check_variable = {{ IC_us_commitment > 3 }} }} }}",
                                  "random_owned_controlled_state = { damage_building = { type = industrial_complex damage = 1 } }",
                                  "random_owned_controlled_state = { damage_building = { type = arms_factory damage = 1 } }", "}", "}"]))
    # the Pathet Lao: Hanoi's support
    on_add("on_monthly_PTL", fmt(["# Hanoi's support for the Pathet Lao", "if = {", "limit = { has_idea = IC_hanoi_support country_exists = VIN NOT = { has_war_with = VIN } }",
                                  "if = { limit = { has_war_with = LAO }", f"add_manpower = {PTL_SUPPORT['manpower_war']}",
                                  f"add_equipment_to_stockpile = {{ type = infantry_equipment amount = {PTL_SUPPORT['equipment_war']} producer = VIN }}", "}",
                                  "else = {", f"add_manpower = {PTL_SUPPORT['manpower_peace']}",
                                  f"add_equipment_to_stockpile = {{ type = infantry_equipment amount = {PTL_SUPPORT['equipment_peace']} producer = VIN }}", "}", "}"]))
    # the Viet Cong: the Sihanouk trail
    on_add("on_monthly_NLF", fmt(["# the Sihanouk trail: Chinese weapons through Sihanoukville while Cambodia allows it", "if = {",
                                  "limit = { has_global_flag = IC_sihanouk_trail_open country_exists = CAM NOT = { CAM = { has_cosmetic_tag = CAM_KHR } } }",
                                  f"add_equipment_to_stockpile = {{ type = infantry_equipment amount = {SIHANOUK_TRAIL['equipment']} producer = PRC }}",
                                  f"add_equipment_to_stockpile = {{ type = artillery_equipment amount = {SIHANOUK_TRAIL['artillery']} producer = PRC }}", "}"]))

    # =========================================================================================== start-up state per bookmark
    done_by = {D54: [], D63: ["IC_vin_found_the_nlf", "IC_rvn_break_the_sects", "IC_rvn_proclaim_the_republic", "IC_rvn_send_the_french_home",
                              "IC_ptl_armed_struggle", "IC_lao_geneva_neutralisation", "IC_ptl_leave_the_coalition", "IC_usa_operation_momentum"]}
    done_by[D68] = done_by[D63] + ["IC_usa_green_light_coup", "IC_rvn_national_leadership_council", "IC_rvn_second_republic", "IC_usa_tonkin_resolution",
                                   "IC_usa_commit_combat_forces", "IC_usa_rolling_thunder", "IC_vin_open_southern_front", "IC_prc_support_troops",
                                   "IC_cam_renounce_us_aid", "IC_cam_sihanouk_trail", "IC_sia_send_the_cobras"]
    buddhist_flags = ["IC_buddhist_crisis_began", "IC_communique_event", "IC_raids_event", "IC_pagoda_raids"]
    flags_by = {D54: [], D63: ["IC_election_1960", "IC_usa_dem_in_office"] + buddhist_flags,
                D68: ["IC_election_1960", "IC_election_1964", "IC_usa_dem_in_office", "IC_kennedy_shot", "IC_sarit_died", "IC_done_rvn_coup",
                      "IC_rolling_thunder_on", "IC_cam_refused_us_aid", "IC_sihanouk_trail_open"] + buddhist_flags}
    ideas_by = {D54: {"RVN": ["IC_french_corps", "IC_the_sects"], "PTL": ["IC_hanoi_support"]},
                D63: {"RVN": ["IC_buddhist_crisis"], "PTL": ["IC_hanoi_support"], "LAO": ["IC_secret_war"]},
                D68: {"PTL": ["IC_hanoi_support"], "LAO": ["IC_secret_war"], "VIN": ["IC_under_the_bombs", "IC_chinese_support_troops"],
                      "CAM": ["IC_sihanouk_trail"]}}
    for d_ in (D63, D68):                       # the Viet Cong exist: the note on their base areas
        ideas_by[d_].setdefault("USA", []).append("IC_vc_base_areas")
        ideas_by[d_].setdefault("RVN", []).append("IC_vc_base_areas")
    damage68 = [("Hanoi", "infrastructure", 1), ("Hanoi", "industrial_complex", 1), ("Haiphong", "infrastructure", 1), ("Haiphong", "dockyard", 1),
                ("Thai Nguyen", "arms_factory", 1), ("Thai Nguyen", "industrial_complex", 1), ("Phu Tho", "industrial_complex", 1),
                ("Nam Dinh", "industrial_complex", 1), ("Thanh Hoa", "infrastructure", 1), ("Nghe An", "infrastructure", 1),
                ("Ha Tinh", "infrastructure", 2), ("Quang Binh", "infrastructure", 2)]
    setup = {}
    for d_ in DATES:
        o = [f"# the war layer's start: {YEAR[d_]}", f"IC_war_setup_{YEAR[d_]} = {{"]
        o += [f"set_global_flag = {done(k)}" for k in done_by[d_]] + [f"set_global_flag = {f}" for f in flags_by[d_]]
        for (dn, r), lv in AID_START[d_].items():
            o.append(f"if = {{ limit = {{ country_exists = {dn} }} {dn} = {{ set_variable = {{ IC_aid_{r} = {lv} }} IC_refresh_aid_{r} = yes }} }}")
        o.append(f"if = {{ limit = {{ country_exists = USA }} USA = {{ set_variable = {{ IC_us_buildup = {len(US_BUILDUP) if d_ == D68 else 0} }} }} }}")
        # the American commitment: Advisers, or Full Commitment in 1968 with its forces in place (its steps' aircraft count as sent,
        # and the historical AI does not take the steps again)
        start_lv = 3 if d_ == D68 else 0
        o.append(f"if = {{ limit = {{ country_exists = USA }} USA = {{ set_variable = {{ IC_us_commitment = {start_lv} }} IC_us_commitment_refresh = yes }} }}")
        o += [f"set_global_flag = IC_us_planes_{k}" for k in range(1, start_lv + 1)]
        o += [f"set_global_flag = {done(k_)}" for k_ in ("IC_usa_escalate", "IC_usa_full_commitment")[:max(0, start_lv - 1)]]
        for t, ids in ideas_by[d_].items():
            o.append(f"if = {{ limit = {{ country_exists = {t} }} {t} = {{ add_ideas = {{ {' '.join(ids)} }} }} }}")
        if d_ in NLF_START_MANPOWER:
            o.append(f"if = {{ limit = {{ country_exists = NLF }} NLF = {{ add_manpower = {NLF_START_MANPOWER[d_]} }} }}")
        if d_ == D68:
            o.append("# three years of Rolling Thunder")
            o += [f"{S(n)} = {{ damage_building = {{ type = {b} damage = {v} }} }}" for n, b, v in damage68]
        o += [log(f"the war layer's {YEAR[d_]} start is set up"), "}"]
        effects += fmt(o) + [""]
        # on_startup runs without a scope and a scripted effect needs one (1.20.1: "IC_war_setup_1954: Invalid Scope", and
        # the setup never ran); the United States always exists, and every line inside names its own country
        setup[d_] = [f"USA = {{ IC_war_setup_{YEAR[d_]} = yes }}"]
    files["common/scripted_effects/indochina_war_effects.txt"] = "# The war layer's effects (war.py): decisions (IC_do_*), aid, leaders, start-up.\n\n" + "\n".join(effects) + "\n"

    # =========================================================================================== events
    E, P = events(c, loc)
    files["events/indochina_war.txt"] = E
    files["interface/indochina_events.gfx"] = P
    for path, text in files.items():
        c.w(path, text, crlf=True)
    return dict(loc=L, on_actions=on, setup=setup, oobs=oobs, decisions=[d.key for d in decs])


# ============================================================================================== events
# picture key: (vanilla report picture used by this build, Bloodlines 0.2 picture s14 puts in its place)
PICTURES = {
    "election": ("report_event_usa_election_generic", "report_event_1960_uselection"),
    "election_nixon": ("report_event_usa_election_generic", "report_event_USA_RichardNixonElection"),
    "funeral_usa": ("report_event_usa_funeral", "report_event_jfk_assasinated"),
    "scandal": ("report_event_journalists_speech", None),
    "funeral_asia": ("report_event_generic_funeral", "report_event_tonducthangleader"),
    "funeral": ("report_event_generic_funeral", None),
    "french_leave": ("report_event_soldiers_marching", None),
    "coup": ("report_event_chinese_soldiers_fighting", "report_event_1963_southcoup"),
    "tet_usa": ("report_event_chinese_soldiers_fighting", "report_event_us_embassy_attack_tet"),
    "tet": ("report_event_chinese_soldiers_fighting", "report_event_tet_offensive"),
    "rvn_rally": ("report_event_soldiers_marching", "report_event_VIN_generalstaff"),
    "nlf_losses": ("report_event_dead_soldiers", "report_event_VIN_vietconguprising"),
    "aid_usa": ("report_event_generic_lend_lease", "report_event_usmilitaryaide1"),
    "aid_prc": ("report_event_generic_lend_lease", "report_event_prcmilitaryaide1"),
    "talks": ("report_event_generic_sign_treaty1", "report_event_parispeaceaccords"),
    "war_goes_on": ("report_event_chinese_soldiers", "report_event_warcontinues1"),
    "protest": ("report_event_gathering_protest", "report_event_uncle_sam"),
    "buddhist_protest": ("report_event_india_protests2", "report_event_1963_buddhist_crisis"),
    "communique": ("report_event_generic_sign_treaty1", None),
    "buddhists": ("report_event_JAP_communists_arrested", "report_event_VIN_buddhistcrackdown"),
    "congress": ("report_event_generic_parliament", None),
}
VANILLA_PIC_PATH = "gfx/event_pictures/{}.dds"
# option keys: <event>.a, .b, .c, then .e: .d is the event's description and .t its title
OPTION_LETTERS = "abcefghijklmnopqrsuvwxyz"


def events(c, loc):
    E = ["add_namespace = indochina", ""]
    used = set()

    def ev(n, title, desc, pic, options, tag_trigger=None, news=False, immediate=None, major=False):
        eid = f"indochina.{n}"
        loc(f"{eid}.t", title)
        loc(f"{eid}.d", desc)
        o = ["news_event = {" if news else "country_event = {", f"id = {eid}", f"title = {eid}.t", f"desc = {eid}.d"]
        if news:
            o.append(f"picture = {pic}")
        else:
            o.append(f"picture = GFX_IC_event_{pic}")
            used.add(pic)
        if major:
            o.append("major = yes")
        o.append("is_triggered_only = yes")
        if tag_trigger:
            o += ["trigger = {"] + tag_trigger + ["}"]
        o += ["immediate = {", log(f"event {eid}")] + list(immediate or []) + ["}"]
        for k, opt in enumerate(options):
            oname, eff, ai = opt[:3]
            ok = f"{eid}.{OPTION_LETTERS[k]}"
            loc(ok, oname)
            o += ["option = {", f"name = {ok}"]
            if len(opt) > 3 and opt[3]:            # the option's own trigger: shown only when it holds
                o += ["trigger = {"] + list(opt[3]) + ["}"]
            if ai:
                o += ["ai_chance = {"] + ai + ["}"]
            o += list(eff) + ["}"]
        o.append("}")
        E.extend(fmt(o) + [""])

    def hist_pick(tag, mine):
        """ai_chance for an option: the historical one always in historical mode."""
        return [f"base = 50", f"modifier = {{ factor = {'100' if mine else '0'} IC_hist_{tag} = yes }}"]

    # ---- US elections (1-4)
    texts = {
        1960: ("Kennedy against Nixon", "The closest election of the century: Vice-President Richard Nixon for the Republicans, Senator John F. Kennedy of "
                                         "Massachusetts for the Democrats. Both promise to stand firm against communism in Asia."),
        1964: ("The 1964 Election", "Senator Barry Goldwater offers a choice, not an echo: total victory in Vietnam. The Democrats promise to keep "
                                    "American boys out of an Asian war."),
        1968: ("The 1968 Election", "A year of assassinations, riots and Tet. Richard Nixon promises an honourable end to the war; Vice-President "
                                    "Hubert Humphrey carries the weight of the Johnson years."),
        1972: ("The 1972 Election", "Senator George McGovern says: come home, America. President Nixon says peace is at hand."),
    }
    elect_ai = {1960: ([], []),
                1964: (["modifier = { factor = 0.2 IC_USA_hawk = yes }"], ["modifier = { factor = 5 IC_USA_hawk = yes }"]),
                1968: (["modifier = { factor = 3 IC_USA_dove = yes }"], ["modifier = { factor = 3 IC_USA_hawk = yes }"]),
                1972: (["modifier = { factor = 5 IC_USA_dove = yes }"], ["modifier = { factor = 0.2 IC_USA_dove = yes }"])}
    for n, (yr, (dt, (r_tok, r_nm), (d_tok, d_nm), win)) in enumerate(sorted(ELECTIONS.items()), start=1):
        if yr == 1960:
            dem = ["IC_install_USA_john_f_kennedy = yes"]
            rep = ["IC_install_USA_richard_nixon = yes"]
        elif yr == 1964:
            dem = ["if = { limit = { has_country_leader = { character = USA_lyndon_b_johnson ruling_only = yes } } IC_install_USA_lyndon_b_johnson = yes }",
                   "else = { IC_install_USA_john_f_kennedy = yes }"]
            rep = ["if = { limit = { has_country_leader = { character = USA_richard_nixon ruling_only = yes } } IC_install_USA_richard_nixon = yes set_global_flag = IC_nixon_two_terms }",
                   "else = { IC_install_USA_barry_goldwater = yes }"]
        elif yr == 1968:
            dem = ["if = { limit = { has_country_leader = { character = USA_lyndon_b_johnson ruling_only = yes } NOT = { has_global_flag = IC_johnson_withdrew } } "
                   "IC_install_USA_lyndon_b_johnson = yes }", "else = { IC_install_USA_hubert_humphrey = yes }"]
            rep = ["if = { limit = { has_global_flag = IC_nixon_two_terms } IC_install_USA_barry_goldwater = yes }", "else = { IC_install_USA_richard_nixon = yes }"]
        else:
            dem = ["if = { limit = { has_country_leader = { character = USA_hubert_humphrey ruling_only = yes } } IC_install_USA_hubert_humphrey = yes }",
                   "else = { IC_install_USA_george_mcgovern = yes }"]
            rep = ["if = { limit = { OR = { has_global_flag = IC_nixon_two_terms has_country_leader = { character = USA_barry_goldwater ruling_only = yes } } } "
                   "IC_install_USA_barry_goldwater = yes }", "else = { IC_install_USA_richard_nixon = yes }"]
        rep_extra = ["add_war_support = 0.1"] if yr == 1964 else []
        dem_extra = ["add_war_support = -0.05", "set_global_flag = IC_us_seeks_talks"] if yr == 1972 else []
        ev(n, texts[yr][0], texts[yr][1], "election_nixon" if yr in (1968, 1972) else "election",
           [("The Democrats win", dem + dem_extra, hist_pick("USA", win == "D") + elect_ai[yr][0]),
            ("The Republicans win", rep + rep_extra, hist_pick("USA", win == "R") + elect_ai[yr][1])])
    # ---- deaths and resignations (5-8)
    ev(5, "Kennedy Shot in Dallas", "President Kennedy has been assassinated in Dallas. Lyndon Johnson takes the oath of office aboard Air Force One.",
       "funeral_usa", [("A nation mourns", ["IC_install_USA_lyndon_b_johnson = yes", "retire_character = USA_john_f_kennedy", "add_stability = -0.03",
                                            "add_war_support = 0.02"], [])])
    ev(6, "Nixon Resigns", "Facing impeachment over Watergate, President Nixon resigns. Gerald Ford becomes president.",
       "scandal", [("Our long national nightmare is over", ["IC_install_USA_gerald_ford = yes", "retire_character = USA_richard_nixon", "add_stability = -0.1",
                                                            "add_war_support = -0.05"], [])])
    ev(7, "Uncle Ho Is Dead", "Ho Chi Minh has died in Hanoi. His testament asks the nation to fight on until the South is free, but the "
                              "Politburo must decide who leads it and what comes first: Le Duan, the party's first secretary, who has always "
                              "put the South first, or Truong Chinh, who would build socialism in the North before anything else.",
       "funeral_asia",
       [("Le Duan: the South first", ["IC_install_VIN_le_duan = yes", "retire_character = VIN_ho_chi_minh", "add_war_support = 0.05",
                                      "add_stability = -0.03"],
         ["base = 70", "modifier = { factor = 100 IC_hist_VIN = yes }"]),
        ("Truong Chinh: the North first", ["IC_install_VIN_truong_chinh = yes", "retire_character = VIN_ho_chi_minh", "add_stability = 0.03",
                                           "add_timed_idea = { idea = IC_north_first days = 730 }", "set_country_flag = IC_north_first"],
         ["base = 30", "modifier = { factor = 0 IC_hist_VIN = yes }", "modifier = { factor = 2 has_war_support < 0.4 }"])])
    ev(8, "Sarit Is Dead", "Field Marshal Sarit Thanarat has died. Thanom Kittikachorn succeeds him as prime minister.",
       "funeral", [("Thanom takes over", ["IC_install_SIA_thanom_kittikachorn = yes", "retire_character = SIA_sarit_thanarat"], [])])
    # ---- South Vietnam (9-12)
    ev(9, "The French Leave", "The last soldiers of the French Expeditionary Corps have sailed from Saigon. A century of French rule is over.",
       "french_leave", [("Vietnam for the Vietnamese", [], [])])
    ev(10, "The Generals' Coup", "Tanks are in the streets of Saigon and the palace is surrounded. Generals Duong Van Minh, Tran Van Don and Le Van Kim "
                                 "demand that President Diem resign.",
       "coup", [("The generals take power", ["IC_rvn_coup_succeeds = yes"],
                 ["base = 80", "modifier = { factor = 100 IC_hist_RVN = yes }", "modifier = { factor = 0.3 has_stability > 0.3 }"]),
                ("Diem holds out", ["add_stability = -0.1", "add_war_support = -0.05", "set_global_flag = IC_diem_survived_coup",
                                    "if = { limit = { country_exists = USA } USA = { country_event = { id = indochina.12 } } }"],
                 ["base = 20", "modifier = { factor = 0 IC_hist_RVN = yes }"])],
       tag_trigger=["has_country_leader = { character = RVN_ngo_dinh_diem ruling_only = yes }"])
    ev(11, "Diem Overthrown", "President Ngo Dinh Diem and his brother Nhu have been killed after a military coup in Saigon. A council of generals "
                              "under Duong Van Minh takes power.", "GFX_news_event_saf_coup",
       [("The war goes on", [], [])], news=True, major=True)
    ev(12, "Diem Survives", "The coup in Saigon has failed, and Diem knows who encouraged the plotters. Washington must make its peace "
                            "with him or keep up the pressure.", "coup",
       [("Work with him after all", ["add_war_support = -0.02", "if = { limit = { country_exists = RVN } RVN = { add_stability = 0.03 } }"],
         ["base = 50", "modifier = { factor = 3 IC_USA_hawk = yes }", "modifier = { factor = 0.3 IC_USA_dove = yes }"]),
        ("Cut aid until he reforms", ["if = { limit = { check_variable = { IC_aid_RVN > 0 } } add_to_variable = { IC_aid_RVN = -1 } IC_refresh_aid_RVN = yes }",
                                      "if = { limit = { country_exists = RVN } RVN = { add_stability = -0.05 } }"],
         ["base = 50", "modifier = { factor = 3 IC_USA_dove = yes }", "modifier = { factor = 0.3 IC_USA_hawk = yes }"])])
    # ---- Tet (20-23)
    ev(13, "Vesak in Hue", "Government troops have fired on Buddhists protesting a ban on their flags in Hue on the Buddha's birthday. The "
                           "monks want an apology, compensation for the families and the right to fly their flag. The government says a Viet "
                           "Cong grenade did the killing.", "buddhist_protest",
       [("Blame the Viet Cong", ["add_ideas = IC_buddhist_protests"],
         ["base = 60", "modifier = { factor = 100 IC_hist_RVN = yes }"]),
        ("Lift the flag ban and compensate the families", ["add_political_power = -50", "set_global_flag = IC_buddhists_reconciled"],
         ["base = 40", "modifier = { factor = 0 IC_hist_RVN = yes }", "modifier = { factor = 1.5 has_political_power > 100 }"])])
    ev(14, "The Joint Communique", "After weeks of marches and hunger strikes, the government and the Buddhist leaders have agreed a joint "
                                   "communique: the flag ban lifted, the arrested freed, the families compensated. Ngo Dinh Nhu calls it a "
                                   "surrender.", "communique",
       [("Sign it and stall", ["remove_ideas = IC_buddhist_protests", "add_ideas = IC_buddhist_crisis"],
         ["base = 50", "modifier = { factor = 100 IC_hist_RVN = yes }"]),
        ("Sign it and keep it", ["remove_ideas = IC_buddhist_protests", "add_political_power = -75", "add_stability = -0.03",
                                 "set_global_flag = IC_buddhists_reconciled"],
         ["base = 50", "modifier = { factor = 0 IC_hist_RVN = yes }", "modifier = { factor = 1.5 has_political_power > 75 }"])],
       tag_trigger=["has_idea = IC_buddhist_protests"])
    ev(15, "Nhu's Plan", "Ngo Dinh Nhu wants to end the protests in a single night: martial law, then his Special Forces into Xa Loi and the "
                         "other pagodas to arrest the monks. The Americans will be furious.", "buddhists",
       [("Let Nhu clear the pagodas", ["add_stability = -0.05", "add_war_support = -0.03", "set_global_flag = IC_pagoda_raids"],
         ["base = 40", "modifier = { factor = 100 IC_hist_RVN = yes }"]),
        ("Rein him in", ["add_political_power = -50"],
         ["base = 30", "modifier = { factor = 0 IC_hist_RVN = yes }"]),
        ("Send the Nhus abroad", ["remove_ideas = IC_buddhist_crisis", "add_timed_idea = { idea = IC_without_the_nhus days = 365 }",
                                  "set_global_flag = IC_buddhists_reconciled"],
         ["base = 30", "modifier = { factor = 0 IC_hist_RVN = yes }", "modifier = { factor = 2 has_stability < 0.3 }"])],
       tag_trigger=["has_idea = IC_buddhist_crisis"])
    ev(20, "The Tet Offensive", "In the first hours of the lunar new year, Viet Cong and North Vietnamese troops attacked more than a hundred towns "
                                "across South Vietnam, and fought their way into the grounds of the American embassy in Saigon.",
       "GFX_news_event_chinese_soldiers_march", [("The war has come to the cities", [], [])], news=True, major=True)
    ev(21, "Tet", "Three years of official optimism and the enemy is in the embassy compound. Walter Cronkite says the war is a stalemate. "
                  "General Westmoreland asks for another 206,000 men.", "tet_usa",
       [("Send Westmoreland his men", ["add_war_support = 0.03", "add_stability = -0.05", "set_global_flag = IC_us_stays_the_course"],
         ["base = 30", "modifier = { factor = 0 IC_hist_USA = yes }", "modifier = { factor = 5 IC_USA_hawk = yes }", "modifier = { factor = 0 IC_USA_dove = yes }"]),
        ("Time to find a way out", ["add_stability = 0.02", "set_global_flag = IC_us_seeks_talks",
                                    "if = { limit = { has_country_leader = { character = USA_lyndon_b_johnson ruling_only = yes } } set_global_flag = IC_johnson_withdrew }"],
         ["base = 70", "modifier = { factor = 100 IC_hist_USA = yes }"])],
       immediate=["add_war_support = -0.1"])
    ev(22, "The South Stands", "The uprising the communists expected never came. Shocked and angry, South Vietnamese rally to the government.",
       "rvn_rally", [("They did not rise", ["add_war_support = 0.1", "add_stability = 0.05"], [])])
    ev(23, "The Cost of Tet", "The general offensive has bled the southern main forces white. The battalions must be refilled: quickly, "
                              "with soldiers from the North, or slowly, from the villages of the South.",
       "nlf_losses",
       [("Northern regulars fill the ranks", ["add_timed_idea = { idea = IC_cost_of_tet days = 180 }", "add_manpower = -5000",
                                              "if = { limit = { NOT = { has_idea = IC_northern_cadres } } add_ideas = IC_northern_cadres }",
                                              "if = { limit = { country_exists = VIN } VIN = { add_manpower = -10000 } }"],
         ["base = 60", "modifier = { factor = 100 IC_hist_NLF = yes }"]),
        ("Rebuild from the villages", ["add_timed_idea = { idea = IC_cost_of_tet days = 365 }", "add_manpower = -15000"],
         ["base = 40", "modifier = { factor = 0 IC_hist_NLF = yes }"])])
    # ---- aid requests (30-35)
    for base, donor, pic in ((30, "USA", "aid_usa"), (33, "PRC", "aid_prc")):
        recips = [r for d_, r in AID_PAIRS if d_ == donor]
        agree = []
        for k, r in enumerate(recips):
            agree.append(f"{'if' if k == 0 else 'else_if'} = {{ limit = {{ FROM = {{ original_tag = {r} }} }} "
                         f"add_to_variable = {{ IC_aid_{r} = 1 }} IC_refresh_aid_{r} = yes }}")
        agree += ["if = { limit = { FROM = { original_tag = CAM } } clr_global_flag = IC_cam_refused_us_aid }"] if donor == "USA" else []
        cap = "Washington" if donor == "USA" else "Beijing"
        ev(base, "A Request for Aid", f"[From.GetName] asks for more weapons and money.", pic,
           [("Agree", agree + ["FROM = { country_event = { id = indochina.%d } }" % (base + 1)],
             ["base = 50", f"modifier = {{ factor = 0 IC_hist_{donor} = yes }}", "modifier = { factor = 0 has_political_power < 30 }",
              "modifier = { factor = 3 FROM = { OR = { has_war_with = VIN has_war_with = NLF has_war_with = PTL has_war_with = KHR has_war_with = RVN } } }"]
             + (["modifier = { factor = 0.2 IC_USA_dove = yes }"] if donor == "USA" else [])),
            ("Refuse", ["FROM = { country_event = { id = indochina.%d } }" % (base + 2)], ["base = 50"])])
        ev(base + 1, f"{cap} Agrees", f"{cap} will send more.", pic, [("Good", [], [])])
        ev(base + 2, f"{cap} Refuses", f"{cap} says it is doing enough already.", pic, [("We will manage", [], [])])
    # ---- the end of the American war (40-44)
    ev(40, "The Americans Offer Terms", "In Paris, Kissinger offers a cease-fire: the Americans leave within sixty days and the prisoners are exchanged. "
                                        "Our troops stay where they stand in the South, and Thieu stays in Saigon.", "talks",
       [("Sign", ["IC_paris_accords_signed = yes"], ["base = 70", "modifier = { factor = 100 IC_hist_VIN = yes }",
                                                     "modifier = { factor = 3 has_country_flag = IC_north_first }"]),
        ("Fight on", ["FROM = { country_event = { id = indochina.42 } }"], ["base = 30", "modifier = { factor = 0 IC_hist_VIN = yes }"])])
    ev(41, "The Paris Peace Accords", "The United States, both Vietnams and the Provisional Revolutionary Government have signed an agreement on "
                                      "ending the war and restoring peace in Vietnam. The last American troops are going home. The war between "
                                      "Vietnamese goes on.", "GFX_news_event_generic_sign_treaty1", [("Peace with honour?", [], [])], news=True, major=True)
    ev(42, "Hanoi Says No", "Hanoi has rejected our terms.", "war_goes_on", [("Then the war goes on", [], [])])
    ev(43, "The Americans Go Home", "Washington has announced that all American forces will leave Vietnam, with or without a settlement.",
       "GFX_news_event_soldiers_marching", [("Saigon stands alone", [], [])], news=True, major=True)
    ev(44, "The Gulf of Tonkin Resolution", "After clashes between North Vietnamese torpedo boats and American destroyers, Congress has authorised the "
                                            "President to take all necessary measures in Southeast Asia.", "GFX_news_event_generic_usa_treaty",
       [("A blank cheque", [], [])], news=True, major=True)
    ev(50, "The Movement", "Hundreds of thousands march against the war in Washington and on the campuses. Draft cards burn and the casualty lists "
                           "lead the evening news.", "protest",
       [("The silent majority is still with us", ["add_stability = -0.03"], ["base = 50", "modifier = { factor = 100 IC_hist_USA = yes }"]),
        ("Crack down on the protests", ["add_stability = -0.06", "add_war_support = 0.03"],
         ["base = 20", "modifier = { factor = 0 IC_hist_USA = yes }", "modifier = { factor = 3 IC_USA_hawk = yes }", "modifier = { factor = 0 IC_USA_dove = yes }"]),
        ("Promise a way out", ["add_war_support = 0.05", "set_global_flag = IC_us_seeks_talks"],
         ["base = 20", "modifier = { factor = 0 IC_hist_USA = yes }", "modifier = { factor = 4 IC_USA_dove = yes }", "modifier = { factor = 0.2 IC_USA_hawk = yes }"]),
        ("End the draft", ["add_ideas = volunteer_only", "add_war_support = 0.08", "add_stability = 0.02"],
         ["base = 10", "modifier = { factor = 0 IC_hist_USA = yes }", "modifier = { factor = 3 IC_USA_dove = yes }", "modifier = { factor = 0 IC_USA_hawk = yes }"],
         ["NOT = { has_idea = volunteer_only }"])])
    pb = US_PUSHBACK
    ev(51, "Congress Pushes Back", "Congress has had enough. With the casualty lists growing and the polls falling, the leaders of both parties "
                                   "threaten to cut off the war's money unless the administration steps back from §Y[IC_us_level_name]§!: the "
                                   "carrier task force of the last escalation comes home, and so do the troops above a lower ceiling.", "congress",
       [("Accept the cuts", ["custom_effect_tooltip = IC_us_down_tt", "hidden_effect = { IC_us_commitment_down = yes }",
                             f"add_war_support = {pb['accept_war_support']:g}", f"add_stability = {pb['accept_stability']:g}",
                             f"set_country_flag = {{ flag = IC_congress_grace days = {pb['accept_grace']} value = 1 }}"],
         ["base = 60", "modifier = { factor = 5 IC_USA_dove = yes }", "modifier = { factor = 0.25 IC_USA_hawk = yes }",
          "modifier = { factor = 3 has_stability < 0.3 }"]),
        ("Defy Congress", [f"add_political_power = -{pb['defy_pp']}", f"add_stability = -{pb['defy_stability']:g}",
                           f"set_country_flag = {{ flag = IC_congress_grace days = {pb['defy_grace']} value = 1 }}"],
         ["base = 40", "modifier = { factor = 4 IC_USA_hawk = yes }", "modifier = { factor = 0 IC_USA_dove = yes }",
          "modifier = { factor = 0.2 has_stability < 0.3 }"],
         [f"has_political_power > {pb['defy_pp'] - 1}"])],
       tag_trigger=["check_variable = { IC_us_commitment > 1 }"])
    ev(61, "China Enters the War", "Chinese divisions are crossing into North Vietnam to fight the Americans and their allies.",
       "GFX_news_event_chinese_soldiers_mountain", [("Korea all over again", [], [])], news=True, major=True)
    # sprites: vanilla pictures in this build; s14 points them at Bloodlines' own pictures
    gfx = ["spriteTypes = {"]
    for k in sorted(used):
        gfx += ["\tspriteType = {", f'\t\tname = "GFX_IC_event_{k}"', f'\t\ttexturefile = "{VANILLA_PIC_PATH.format(PICTURES[k][0])}"', "\t}"]
    gfx.append("}")
    return "\n".join(E) + "\n", "\n".join(gfx) + "\n"
