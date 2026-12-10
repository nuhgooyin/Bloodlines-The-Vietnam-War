"""The ideologies: the six groups of Bloodlines 0.2 on the 1.20 game.

0.2 replaced the base game's four ideology groups with six of its own. Four of them are kept here under the base game's
keys, renamed: the base game's laws, peace-conference AI, scripted effects and ideas test democratic, communism, fascism
and neutrality by name, and would fail (or log errors) if those keys disappeared. The two groups the base game has no
counterpart for, authoritarian democracy and military rule, are added as groups of their own.

    key (in the files)          shown as                    who
    democratic                  Constitutional Republic     the United States
    authoritarian_democracy     Authoritarian Democracy     Diem's Republic, Thieu's Second Republic (1967), Lon Nol's Khmer Republic
    communism                   Marxism-Leninism            North Vietnam, the Viet Cong, the Pathet Lao, China, the Khmer Rouge
    fascism                     Nationalism                 none at the start (the nationalist parties: Dai Viet, VNQDD...)
    military                    Military Rule               Thailand, the South Vietnamese juntas (the coup, the generals' council)
    neutrality                  Constitutional Monarchy     Laos, Sihanouk's Cambodia, Bao Dai's State of Vietnam

The anti-communist groups use the base game's democratic AI (ai_democratic): the base game's fascist AI would
antagonise the United States and refuse to ally with it (NDefines.NAI.FASCISTS_ANTAGONIZE_DEMOCRACIES and the like).
"""

ORDER = ["democratic", "authoritarian_democracy", "communism", "fascism", "military", "neutrality"]
BASE_GAME = {"democratic", "communism", "fascism", "neutrality"}      # keys the base game defines (and its scripts test)
NEW = [g for g in ORDER if g not in BASE_GAME]

# key: (adjective, noun, regime) as the politics screen and tooltips show them
NAMES = {
    "democratic": ("Constitutional Republic", "Representative Democracy", "Constitutional Republic"),
    "authoritarian_democracy": ("Authoritarian Democracy", "Authoritarian Democracy", "Authoritarian Democracy"),
    "communism": ("Marxist-Leninist", "Marxism-Leninism", "Socialist State"),
    "fascism": ("Nationalist", "Nationalism", "Nationalist Regime"),
    "military": ("Military", "Military Rule", "Military Junta"),
    "neutrality": ("Constitutional Monarchy", "Monarchism", "Constitutional Monarchy"),
}
# colours from 0.2 (its nationalism was pure black, which the ideology map mode cannot shade)
COLOR = {"democratic": (0, 102, 255), "authoritarian_democracy": (0, 0, 204), "communism": (153, 0, 0),
         "fascism": (35, 35, 35), "military": (150, 75, 0), "neutrality": (102, 0, 102)}
# the icon 0.2 drew for each group (gfx/interface/ideologies/<name>_group.dds on master)
ICON_02 = {"democratic": "constitutional_republic", "authoritarian_democracy": "authoritarian_democracy",
           "communism": "marxism_leninism", "fascism": "nationalism", "military": "military",
           "neutrality": "constitutional_monarchy"}
# the base game's icon each new group shows until 0.2's are put in (s14 does that for Bloodlines)
ICON_STAND_IN = {"authoritarian_democracy": "democratic", "military": "neutrality"}

# Sub-ideologies (leader ideologies). 0.2's, with names and descriptions of their own; every one of the base game's
# stays defined (its scripts name some of them) but is never given to a generated leader.
NEW_TYPES = {
    "marxist_leninist": ("communism", "Marxism-Leninism",
                         "A vanguard party rules in the name of the workers and peasants, plans the economy and leads the "
                         "struggle against imperialism, as Lenin taught and Moscow and Hanoi practise."),
    "maoism": ("communism", "Maoism",
               "Mao Zedong Thought: revolution carried by the peasantry, people's war from the countryside to the cities, "
               "and continuing class struggle under socialism."),
    "nationalist": ("fascism", "Nationalism",
                    "The nation above every party and class: independence, unity and a strong state to defend them."),
    "vietnamese_nationalism": ("fascism", "Vietnamese Nationalism",
                               "The non-communist nationalism of the Dai Viet and the VNQDD: an independent Vietnam, free of "
                               "both the French and the communists."),
    "khmer_nationalism": ("fascism", "Khmer Nationalism",
                          "Cambodia for the Khmers: the old kingdom's borders, its Buddhist identity, and no Vietnamese "
                          "troops on its soil, whoever sends them."),
    "ultra_nationalist": ("fascism", "Ultranationalism",
                          "Nationalism without limits: the nation's interest above all others, pursued by any means."),
    "authoritarianism": ("authoritarian_democracy", "Authoritarianism",
                         "A republic with a constitution, an assembly and elections, run by one man and his family, who "
                         "decide who may stand and who may speak."),
    "dictatorship": ("military", "Military Dictatorship",
                     "One general rules by decree; the army is the state."),
    "authoritarian": ("military", "Military Authoritarianism",
                      "A council of officers governs and promises elections when the country is ready for them."),
    "militarism": ("military", "Militarism",
                   "The armed forces stand above the government: strength abroad, order at home."),
    "royalists": ("neutrality", "Royalism",
                  "The crown is the nation's guardian: the king reigns, his ministers govern, and the old order holds."),
}
# the base game's sub-ideologies, by group (1.20)
BASE_TYPES = {
    "democratic": ["conservatism", "liberalism", "socialism", "populism"],
    "communism": ["marxism", "leninism", "stalinism", "anti_revisionism", "anarchist_communism", "buddhist_socialism"],
    "fascism": ["nazism", "gen_nazism", "fascism_ideology", "falangism", "rexism", "emperor_fascism"],
    "neutrality": ["despotism", "oligarchism", "anarchism", "moderatism", "centrism", "japan_militarism_ideology"],
}
# base-game sub-ideologies a generated leader may still get (the rest are left to the base game's scripts)
BASE_RANDOM = {"conservatism", "liberalism", "socialism", "anarchist_communism", "despotism", "oligarchism", "moderatism", "centrism"}

GROUP_OF = {t: g for g, ts in BASE_TYPES.items() for t in ts}
GROUP_OF.update({t: v[0] for t, v in NEW_TYPES.items()})


def _types(group):
    out = []
    for t in [t for t, v in NEW_TYPES.items() if v[0] == group] + BASE_TYPES.get(group, []):
        if t in NEW_TYPES or t in BASE_RANDOM:
            out += [f"\t\t\t{t} = {{", "\t\t\t}"]
        else:
            out += [f"\t\t\t{t} = {{", "\t\t\t\tcan_be_randomly_selected = no", "\t\t\t}"]
    return out


# Each group's body after its types: the base game's 1.20 values for its four keys (AI flag and colour aside),
# 0.2's for the new two, tempered where noted.
BODY = {
    "democratic": """		dynamic_faction_names = {
			"FACTION_NAME_DEMOCRATIC_1"
			"FACTION_NAME_DEMOCRATIC_2"
			"FACTION_NAME_DEMOCRATIC_3"
			"FACTION_NAME_DEMOCRATIC_4"
			"FACTION_NAME_DEMOCRATIC_5"
			"FACTION_NAME_DEMOCRATIC_6"
		}
		rules = {
			can_create_collaboration_government = no
			can_declare_war_on_same_ideology = no
			can_force_government = yes
			can_send_volunteers = no
			can_puppet = no
			can_lower_tension = yes
			can_only_justify_war_on_threat_country = yes
			can_guarantee_other_ideologies = yes
		}
		can_host_government_in_exile = yes
		war_impact_on_world_tension = 0.25
		faction_impact_on_world_tension = 0.1
		modifiers = {
			generate_wargoal_tension = 1.00
			join_faction_tension = 0.80
			lend_lease_tension = 0.50
			send_volunteers_tension = 0.50
			guarantee_tension = 0.25
			civilian_intel_to_others = 20.0
			army_intel_to_others = 5.0
			navy_intel_to_others = 20.0
			airforce_intel_to_others = 5
			embargo_cost_factor = -0.5
			embargo_threshold_factor = -0.5
		}
		faction_modifiers = {
			faction_trade_opinion_factor = 0.50
		}
		ai_democratic = yes
		ai_ideology_wanted_units_factor = 1.10
		ai_give_core_state_control_threshold = 0""",
    # 0.2's group, less bound by the democracies' rules: it may send volunteers and need not wait for a threat to justify a war
    "authoritarian_democracy": """		dynamic_faction_names = {
			"FACTION_NAME_DEMOCRATIC_1"
			"FACTION_NAME_DEMOCRATIC_2"
			"FACTION_NAME_DEMOCRATIC_3"
			"FACTION_NAME_DEMOCRATIC_4"
			"FACTION_NAME_DEMOCRATIC_5"
			"FACTION_NAME_DEMOCRATIC_6"
		}
		rules = {
			can_create_collaboration_government = no
			can_force_government = yes
			can_send_volunteers = yes
			can_puppet = no
			can_guarantee_other_ideologies = yes
		}
		can_host_government_in_exile = yes
		war_impact_on_world_tension = 0.5
		faction_impact_on_world_tension = 0.25
		modifiers = {
			generate_wargoal_tension = 0.75
			join_faction_tension = 0.60
			lend_lease_tension = 0.40
			send_volunteers_tension = 0.40
			guarantee_tension = 0.25
			civilian_intel_to_others = 15.0
			army_intel_to_others = 7.5
			navy_intel_to_others = 15.0
			airforce_intel_to_others = 7.5
		}
		faction_modifiers = {
		}
		ai_democratic = yes
		ai_ideology_wanted_units_factor = 1.20
		ai_give_core_state_control_threshold = 10""",
    "communism": """		dynamic_faction_names = {
			"FACTION_NAME_COMMUNIST_1"
			"FACTION_NAME_COMMUNIST_2"
			"FACTION_NAME_COMMUNIST_3"
			"FACTION_NAME_COMMUNIST_4"
			"FACTION_NAME_COMMUNIST_5"
		}
		war_impact_on_world_tension = 0.75
		faction_impact_on_world_tension = 0.5
		ai_communist = yes
		ai_ideology_wanted_units_factor = 1.20
		rules = {
			can_force_government = yes
			can_send_volunteers = yes
			can_puppet = yes
		}
		can_collaborate = yes
		modifiers = {
			civilian_intel_to_others = 10.0
			army_intel_to_others = 7.5
			navy_intel_to_others = 12.5
			airforce_intel_to_others = 7.5
			hidden_modifier = { join_faction_tension = -0.1 }
			embargo_threshold_factor = 0.5
			lend_lease_tension = 0.50
		}
		faction_modifiers = {
		}
		ai_give_core_state_control_threshold = 10""",
    # the base game's fascism without its fascist AI (which would turn a nationalist ally against the United States)
    "fascism": """		dynamic_faction_names = {
			"FACTION_NAME_FASCIST_1"
			"FACTION_NAME_FASCIST_2"
			"FACTION_NAME_FASCIST_3"
			"FACTION_NAME_FASCIST_4"
			"FACTION_NAME_FASCIST_5"
		}
		war_impact_on_world_tension = 1.0
		faction_impact_on_world_tension = 1.0
		rules = {
			can_force_government = yes
			can_send_volunteers = yes
			can_puppet = yes
		}
		can_collaborate = yes
		modifiers = {
			justify_war_goal_when_in_major_war_time = -0.80
			civilian_intel_to_others = 15.0
			army_intel_to_others = 10.0
			navy_intel_to_others = 10.0
			airforce_intel_to_others = 10.0
			hidden_modifier = { join_faction_tension = -0.1 }
			embargo_cost_factor = 1
			lend_lease_tension = 0.50
		}
		ai_democratic = yes
		ai_ideology_wanted_units_factor = 1.65
		ai_give_core_state_control_threshold = 10000""",
    # 0.2 gave military rule the fascist AI too; the juntas of this war were the United States' allies
    "military": """		dynamic_faction_names = {
			"FACTION_NAME_NONALIGNED_1"
			"FACTION_NAME_NONALIGNED_2"
			"FACTION_NAME_NONALIGNED_3"
			"FACTION_NAME_NONALIGNED_4"
			"FACTION_NAME_NONALIGNED_5"
		}
		war_impact_on_world_tension = 0.5
		faction_impact_on_world_tension = 0.25
		rules = {
			can_force_government = yes
			can_send_volunteers = yes
			can_puppet = yes
		}
		modifiers = {
			generate_wargoal_tension = 0.5
			join_faction_tension = 0.4
			lend_lease_tension = 0.5
			send_volunteers_tension = 0.4
			guarantee_tension = 0.4
			civilian_intel_to_others = 15.0
			army_intel_to_others = 10.0
			navy_intel_to_others = 15.0
			airforce_intel_to_others = 10.0
		}
		faction_modifiers = {
		}
		ai_democratic = yes
		ai_ideology_wanted_units_factor = 1.40
		ai_give_core_state_control_threshold = 10000""",
    "neutrality": """		dynamic_faction_names = {
			"FACTION_NAME_NONALIGNED_1"
			"FACTION_NAME_NONALIGNED_2"
			"FACTION_NAME_NONALIGNED_3"
			"FACTION_NAME_NONALIGNED_4"
			"FACTION_NAME_NONALIGNED_5"
		}
		war_impact_on_world_tension = 0.25
		faction_impact_on_world_tension = 0.1
		rules = {
			can_force_government = yes
			can_puppet = yes
			can_send_volunteers = no
		}
		modifiers = {
			generate_wargoal_tension = 0.5
			join_faction_tension = 0.4
			lend_lease_tension = 0.6
			send_volunteers_tension = 0.4
			guarantee_tension = 0.4
			drift_defence_factor = -0.3
			civilian_intel_to_others = 20.0
			army_intel_to_others = 10.0
			navy_intel_to_others = 20.0
			airforce_intel_to_others = 10.0
		}
		faction_modifiers = {
		}
		ai_neutral = yes
		ai_ideology_wanted_units_factor = 1.15
		ai_give_core_state_control_threshold = 10000""",
}


def ideologies_file():
    """common/ideologies/00_ideologies.txt: the same file name as the base game's, so it replaces it."""
    o = ["# The ideologies of Bloodlines: The Vietnam War (after 0.2). Generated by the pipeline (ideology.py).",
         "# democratic, communism, fascism and neutrality keep the base game's keys (its laws and scripts test them by name)",
         "# and are shown as Constitutional Republic, Marxism-Leninism, Nationalism and Constitutional Monarchy.",
         "ideologies = {"]
    for g in ORDER:
        r, gr, b = COLOR[g]
        o += [f"\t{g} = {{", "\t\ttypes = {"] + _types(g) + ["\t\t}", f"\t\tcolor = {{ {r} {gr} {b} }}", BODY[g], "\t}"]
    o.append("}")
    return "\n".join(o) + "\n"


def sprites_gfx(icon=None):
    """The politics screen's icons for the two new groups (the base game draws its own four). icon(g) gives the
    texture's file name without folder or extension; by default a base-game icon stands in."""
    icon = icon or (lambda g: f"{ICON_STAND_IN[g]}_group")
    o = ["spriteTypes = {"]
    for g in NEW:
        o += ["\tspriteType = {", f'\t\tname = "GFX_ideology_{g}_group"', f'\t\ttexturefile = "gfx/interface/ideologies/{icon(g)}.dds"', "\t}"]
    o.append("}")
    return "\n".join(o) + "\n"


def loc_entries():
    """(key, text) for the groups, the modifiers the game makes for each group, and the new sub-ideologies."""
    out = []
    for g in ORDER:
        adj, noun, regime = NAMES[g]
        out += [(g, adj), (g + "_noun", noun), (g + "_desc", regime),
                (g + "_drift", f"Daily {noun} Support"), (g + "_drift_tt", f" ${g}_drift$: $RIGHT|+=2$"),
                (g + "_drift_factor_tt", f"${g}_drift$: $RIGHT|+=2$"), (g + "_acceptance", f"Acceptance of {noun} Diplomacy"),
                (g + "_drift_from_guarantees", f"Foreign {noun} Growth from Guarantees")]
    for t, (g, name, desc) in NEW_TYPES.items():
        out += [(t, name), (t + "_desc", desc)]
    return out


def need_keys():
    """Localisation keys the game asks for (s10 checks they are written)."""
    return {k for k, _ in loc_entries()}
