"""Scenario data for the three bookmarks: leaders, generals, politics, parties and orders of battle.

Coordinates are (lat, lon). A unit is placed in the nearest province its country owns and controls on that date
("home" units, loaded with the country history), or, for "field" units, in the nearest province controlled by one of
the countries listed in field_ok (loaded by the start-up script once wars and military access exist).
"""
D54, D63, D68 = "1954.7.22", "1963.10.1", "1968.1.1"
DATES = [D54, D63, D68]
ISLAND = "ISLAND"           # placeholder latitude: the off-map US base island

# ------------------------------------------------------------------ characters
# token: (name, ideology) for country leaders; the ideology is a sub-ideology (ideology.py), or a tuple of them for a
# leader of more than one party. Diem leads Bao Dai's State of Vietnam (constitutional monarchy, as prime minister) and,
# once he has proclaimed the Republic, its authoritarian democracy; Thieu the generals' junta (military rule) and, once
# elected president in 1967, the Second Republic (authoritarian democracy; Dan, 10 Dec 2026).
LEADER_CHARS = {
    "VIN_ho_chi_minh": ("Ho Chi Minh", "marxist_leninist"),
    "RVN_ngo_dinh_diem": ("Ngo Dinh Diem", ("despotism", "authoritarianism")),
    "RVN_nguyen_van_thieu": ("Nguyen Van Thieu", ("authoritarian", "authoritarianism")),   # the junta, then the Second Republic
    "LAO_souvanna_phouma": ("Souvanna Phouma", "moderatism"),
    "PTL_souphanouvong": ("Souphanouvong", "marxist_leninist"),
    "CAM_norodom_sihanouk": ("Norodom Sihanouk", "royalists"),
    "SIA_plaek_phibunsongkhram": ("Plaek Phibunsongkhram", "militarism"),
    "SIA_sarit_thanarat": ("Sarit Thanarat", "dictatorship"),
    "SIA_thanom_kittikachorn": ("Thanom Kittikachorn", "authoritarian"),
    "PRC_mao_zedong": ("Mao Zedong", "maoism"),
    "USA_dwight_d_eisenhower": ("Dwight D. Eisenhower", "conservatism"),
    "USA_john_f_kennedy": ("John F. Kennedy", "liberalism"),
    "USA_lyndon_b_johnson": ("Lyndon B. Johnson", "liberalism"),
    "NLF_nguyen_huu_tho": ("Nguyen Huu Tho", "marxist_leninist"),
    "KHR_pol_pot": ("Pol Pot", "maoism"),
    # leaders the war's events can bring in (elections, deaths, Watergate)
    "USA_richard_nixon": ("Richard Nixon", "conservatism"),
    "USA_barry_goldwater": ("Barry Goldwater", "conservatism"),
    "USA_hubert_humphrey": ("Hubert Humphrey", "liberalism"),
    "USA_george_mcgovern": ("George McGovern", "liberalism"),
    "USA_gerald_ford": ("Gerald Ford", "conservatism"),
    "VIN_le_duan": ("Le Duan", "marxist_leninist"),
    "VIN_truong_chinh": ("Truong Chinh", "maoism"),
}
# sub-ideologies the war's coups give to the generals who make them (add_country_leader_role); the coup makes that
# sub-ideology's group the ruling party: the Saigon generals' junta is military rule (Dan, 10 Dec 2026), Lon Nol's
# Khmer Republic an authoritarian democracy (Dan, 10 Dec 2026)
COUP_IDEOLOGY = {"RVN_duong_van_minh": "authoritarian", "CAM_lon_nol": "authoritarianism"}
LEADERS = {
    "VIN": {D54: "VIN_ho_chi_minh", D63: "VIN_ho_chi_minh", D68: "VIN_ho_chi_minh"},
    "RVN": {D54: "RVN_ngo_dinh_diem", D63: "RVN_ngo_dinh_diem", D68: "RVN_nguyen_van_thieu"},
    "LAO": {D54: "LAO_souvanna_phouma", D63: "LAO_souvanna_phouma", D68: "LAO_souvanna_phouma"},
    "PTL": {D54: "PTL_souphanouvong", D63: "PTL_souphanouvong", D68: "PTL_souphanouvong"},
    "CAM": {D54: "CAM_norodom_sihanouk", D63: "CAM_norodom_sihanouk", D68: "CAM_norodom_sihanouk"},
    "SIA": {D54: "SIA_plaek_phibunsongkhram", D63: "SIA_sarit_thanarat", D68: "SIA_thanom_kittikachorn"},
    "PRC": {D54: "PRC_mao_zedong", D63: "PRC_mao_zedong", D68: "PRC_mao_zedong"},
    "USA": {D54: "USA_dwight_d_eisenhower", D63: "USA_john_f_kennedy", D68: "USA_lyndon_b_johnson"},
    "NLF": {D54: "NLF_nguyen_huu_tho", D63: "NLF_nguyen_huu_tho", D68: "NLF_nguyen_huu_tho"},
    "KHR": {D54: "KHR_pol_pot", D63: "KHR_pol_pot", D68: "KHR_pol_pot"},
}
# generals: token: (name, tag, role, dates, (skill, attack, defense, planning, logistics))
GENERALS = {
    "VIN_vo_nguyen_giap": ("Vo Nguyen Giap", "VIN", "field_marshal", DATES, (5, 4, 4, 5, 5)),
    "VIN_van_tien_dung": ("Van Tien Dung", "VIN", "corps_commander", DATES, (4, 3, 3, 4, 4)),
    "VIN_hoang_van_thai": ("Hoang Van Thai", "VIN", "corps_commander", DATES, (3, 3, 3, 3, 3)),
    "RVN_nguyen_van_hinh": ("Nguyen Van Hinh", "RVN", "field_marshal", [D54], (2, 2, 2, 2, 2)),
    "RVN_duong_van_minh": ("Duong Van Minh", "RVN", "corps_commander", [D63], (3, 3, 2, 3, 2)),
    "RVN_nguyen_khanh": ("Nguyen Khanh", "RVN", "corps_commander", [D63], (2, 2, 2, 2, 2)),
    "RVN_cao_van_vien": ("Cao Van Vien", "RVN", "field_marshal", [D68], (3, 2, 3, 3, 3)),
    "RVN_ngo_quang_truong": ("Ngo Quang Truong", "RVN", "corps_commander", [D68], (4, 3, 4, 3, 3)),
    "USA_matthew_ridgway": ("Matthew Ridgway", "USA", "field_marshal", [D54], (4, 3, 4, 4, 3)),
    "USA_paul_d_harkins": ("Paul D. Harkins", "USA", "corps_commander", [D63], (2, 2, 2, 2, 3)),
    "USA_william_westmoreland": ("William Westmoreland", "USA", "field_marshal", [D68], (3, 3, 3, 4, 4)),
    "USA_creighton_abrams": ("Creighton Abrams", "USA", "corps_commander", [D68], (4, 4, 3, 4, 3)),
    "USA_robert_e_cushman": ("Robert E. Cushman", "USA", "corps_commander", [D68], (3, 3, 3, 3, 3)),
    "LAO_phoumi_nosavan": ("Phoumi Nosavan", "LAO", "field_marshal", [D63], (2, 2, 2, 2, 2)),
    "LAO_kong_le": ("Kong Le", "LAO", "corps_commander", [D63], (3, 3, 2, 2, 2)),
    "LAO_vang_pao": ("Vang Pao", "LAO", "corps_commander", [D63, D68], (3, 3, 3, 3, 2)),
    "LAO_ouane_rattikone": ("Ouane Rattikone", "LAO", "field_marshal", [D68], (2, 2, 2, 2, 2)),
    "PTL_kaysone_phomvihane": ("Kaysone Phomvihane", "PTL", "corps_commander", DATES, (3, 2, 3, 3, 2)),
    "PTL_khamtai_siphandone": ("Khamtai Siphandone", "PTL", "corps_commander", [D63, D68], (2, 2, 2, 2, 2)),
    "NLF_tran_van_tra": ("Tran Van Tra", "NLF", "corps_commander", [D63, D68], (3, 3, 2, 3, 2)),
    "CAM_lon_nol": ("Lon Nol", "CAM", "field_marshal", DATES, (2, 2, 2, 2, 2)),
    "SIA_praphas_charusathien": ("Praphas Charusathien", "SIA", "corps_commander", [D63, D68], (2, 2, 2, 2, 2)),
    "PRC_huang_yongsheng": ("Huang Yongsheng", "PRC", "corps_commander", [D63, D68], (3, 3, 3, 3, 3)),
    "KHR_son_sen": ("Son Sen", "KHR", "corps_commander", DATES, (2, 2, 2, 2, 2)),
    "KHR_ta_mok": ("Ta Mok", "KHR", "corps_commander", DATES, (2, 3, 2, 1, 1)),
    # from Bloodlines: The Vietnam War 0.2 (its portraits and names), on this mod's dates
    "VIN_nguyen_huu_an": ("Nguyen Huu An", "VIN", "corps_commander", [D63, D68], (3, 4, 2, 3, 2)),
    "NLF_le_duc_anh": ("Le Duc Anh", "NLF", "corps_commander", [D68], (3, 3, 3, 3, 2)),
    "RVN_huynh_van_cao": ("Huynh Van Cao", "RVN", "corps_commander", [D63], (2, 2, 2, 2, 2)),
    "RVN_tran_van_don": ("Tran Van Don", "RVN", "corps_commander", [D63], (3, 2, 3, 3, 2)),
    "RVN_le_quang_tung": ("Le Quang Tung", "RVN", "corps_commander", [D63], (2, 3, 1, 2, 1)),
    "RVN_nguyen_huu_co": ("Nguyen Huu Co", "RVN", "corps_commander", [D63], (2, 2, 2, 2, 2)),
    "RVN_ton_that_dinh": ("Ton That Dinh", "RVN", "corps_commander", [D63], (2, 2, 2, 2, 2)),
    "RVN_do_cao_tri": ("Do Cao Tri", "RVN", "corps_commander", [D63], (3, 3, 2, 2, 2)),
    "USA_frederick_weyand": ("Frederick Weyand", "USA", "corps_commander", [D68], (3, 3, 3, 3, 3)),
    "USA_william_rosson": ("William B. Rosson", "USA", "corps_commander", [D68], (2, 2, 2, 3, 2)),
    "PRC_lin_biao": ("Lin Biao", "PRC", "field_marshal", [D63, D68], (4, 4, 3, 4, 3)),
    "PRC_peng_dehuai": ("Peng Dehuai", "PRC", "field_marshal", [D54], (4, 4, 4, 3, 3)),
    "PRC_zhu_de": ("Zhu De", "PRC", "field_marshal", [D54], (3, 3, 3, 3, 3)),
    "PRC_chen_yi": ("Chen Yi", "PRC", "corps_commander", [D54], (3, 3, 3, 3, 2)),
    # Khmer Republic generals: no bookmark; Lon Nol's coup (decision) brings them in
    "CAM_sak_sutsakhan": ("Sak Sutsakhan", "CAM", "corps_commander", [], (2, 2, 2, 2, 2)),
    "CAM_dien_del": ("Dien Del", "CAM", "corps_commander", [], (2, 2, 2, 1, 2)),
}
COUP_GENERALS = ["CAM_sak_sutsakhan", "CAM_dien_del"]

# Traits (base-game unit-leader traits; corps commanders take corps_commander or land traits, field marshals
# field_marshal or land traits). s13 checks each one against the installed game.
GENERAL_TRAITS = {
    "VIN_vo_nguyen_giap": ["logistics_wizard", "brilliant_strategist"],
    "VIN_van_tien_dung": ["infantry_leader", "jungle_rat"],
    "VIN_hoang_van_thai": ["jungle_rat"],
    "VIN_nguyen_huu_an": ["jungle_rat", "trickster"],
    "NLF_tran_van_tra": ["jungle_rat", "swamp_fox"],
    "NLF_le_duc_anh": ["jungle_rat"],
    "RVN_nguyen_van_hinh": ["career_officer"],
    "RVN_duong_van_minh": ["politically_connected"],
    "RVN_nguyen_khanh": ["politically_connected"],
    "RVN_cao_van_vien": ["career_officer"],
    "RVN_ngo_quang_truong": ["infantry_leader", "jungle_rat"],
    "RVN_huynh_van_cao": ["politically_connected"],
    "RVN_tran_van_don": ["career_officer"],
    "RVN_le_quang_tung": ["commando"],
    "RVN_nguyen_huu_co": ["swamp_fox"],
    "RVN_ton_that_dinh": ["politically_connected"],
    "RVN_do_cao_tri": ["trait_reckless"],
    "USA_matthew_ridgway": ["inspirational_leader"],
    "USA_paul_d_harkins": ["career_officer"],
    "USA_william_westmoreland": ["offensive_doctrine", "career_officer"],
    "USA_creighton_abrams": ["armor_officer"],
    "USA_robert_e_cushman": ["jungle_rat"],
    "USA_frederick_weyand": ["infantry_leader"],
    "USA_william_rosson": ["organizer"],
    "LAO_phoumi_nosavan": ["politically_connected"],
    "LAO_kong_le": ["guerilla_fighter"],
    "LAO_vang_pao": ["hill_fighter", "guerilla_fighter"],
    "LAO_ouane_rattikone": ["politically_connected"],
    "PTL_kaysone_phomvihane": ["guerilla_fighter", "hill_fighter"],
    "PTL_khamtai_siphandone": ["hill_fighter"],
    "CAM_lon_nol": ["politically_connected"],
    "CAM_sak_sutsakhan": ["career_officer"],
    "CAM_dien_del": ["career_officer"],
    "SIA_praphas_charusathien": ["politically_connected"],
    "PRC_huang_yongsheng": ["infantry_leader"],
    "PRC_lin_biao": ["offensive_doctrine", "brilliant_strategist"],
    "PRC_peng_dehuai": ["offensive_doctrine", "war_hero"],
    "PRC_zhu_de": ["old_guard"],
    "PRC_chen_yi": ["infantry_leader"],
    "KHR_son_sen": ["guerilla_fighter", "harsh_leader"],
    "KHR_ta_mok": ["harsh_leader", "jungle_rat"],
}

# ------------------------------------------------------------------ politics
# Six ideology groups (ideology.py): democratic = constitutional republic, authoritarian_democracy, communism =
# Marxism-Leninism, fascism = nationalism, military, neutrality = constitutional monarchy. Popularities add up to 100.
def _pop(**kw):
    p = dict(democratic=0, authoritarian_democracy=0, communism=0, fascism=0, military=0, neutrality=0)
    p.update(kw)
    assert sum(p.values()) == 100, kw
    return p


POLITICS = {
    #       date: (ruling party, popularities, stability, war support)
    "VIN": {D54: ("communism", _pop(communism=80, fascism=8, democratic=6, neutrality=6), 0.70, 0.65),
            D63: ("communism", _pop(communism=80, fascism=8, democratic=6, neutrality=6), 0.70, 0.75),
            D68: ("communism", _pop(communism=85, fascism=6, democratic=5, neutrality=4), 0.65, 0.85)},
    # Bao Dai's State of Vietnam, then Diem's Republic (decision, October 1955), the generals (coup, November 1963), and
    # Thieu's Second Republic (decision, the election of September 1967)
    "RVN": {D54: ("neutrality", _pop(neutrality=40, authoritarian_democracy=20, communism=15, fascism=10, democratic=10, military=5), 0.30, 0.35),
            D63: ("authoritarian_democracy", _pop(authoritarian_democracy=45, military=15, communism=15, fascism=10, democratic=10, neutrality=5), 0.25, 0.40),
            D68: ("authoritarian_democracy", _pop(authoritarian_democracy=45, military=15, democratic=15, communism=15, fascism=10), 0.40, 0.45)},
    "LAO": {d: ("neutrality", _pop(neutrality=55, democratic=15, communism=15, military=10, fascism=5), s, ws) for d, s, ws in ((D54, 0.45, 0.35), (D63, 0.35, 0.45), (D68, 0.35, 0.50))},
    "PTL": {d: ("communism", _pop(communism=80, neutrality=10, fascism=10), 0.60, 0.70) for d in DATES},
    "CAM": {d: ("neutrality", _pop(neutrality=65, communism=15, democratic=10, fascism=10), s, 0.30) for d, s in ((D54, 0.65), (D63, 0.70), (D68, 0.55))},
    "SIA": {d: ("military", _pop(military=60, democratic=20, neutrality=15, communism=5), s, ws) for d, s, ws in ((D54, 0.60, 0.40), (D63, 0.65, 0.45), (D68, 0.60, 0.55))},
    "PRC": {d: ("communism", _pop(communism=90, democratic=5, neutrality=5), s, 0.60) for d, s in ((D54, 0.75), (D63, 0.65), (D68, 0.45))},
    "USA": {D54: ("democratic", _pop(democratic=90, fascism=6, communism=2, military=2), 0.80, 0.45),
            D63: ("democratic", _pop(democratic=90, fascism=6, communism=2, military=2), 0.75, 0.40),
            D68: ("democratic", _pop(democratic=85, fascism=11, communism=2, military=2), 0.55, 0.45)},
    "NLF": {d: ("communism", _pop(communism=80, democratic=12, fascism=8), 0.70, 0.90) for d in DATES},
    "KHR": {d: ("communism", _pop(communism=90, fascism=10), 0.50, 0.80) for d in DATES},
}
# popularities a regime change sets (decisions and events of the war layer)
POP_AFTER = {
    "RVN_republic": _pop(authoritarian_democracy=50, communism=15, neutrality=10, fascism=10, democratic=10, military=5),
    "RVN_coup": _pop(military=50, communism=15, authoritarian_democracy=10, fascism=10, democratic=10, neutrality=5),
    "RVN_second_republic": _pop(authoritarian_democracy=45, military=15, democratic=15, communism=15, fascism=10),
    "CAM_lon_nol": _pop(authoritarian_democracy=50, communism=15, neutrality=15, democratic=10, fascism=5, military=5),
}
LAST_ELECTION = {"USA": {D54: "1952.11.4", D63: "1960.11.8", D68: "1964.11.3"}}
RESEARCH_SLOTS = {"USA": 5, "PRC": 4, "VIN": 3, "SIA": 3, "RVN": 2, "LAO": 2, "CAM": 2, "PTL": 1, "NLF": 1, "KHR": 1}
CONVOYS = {"USA": 300, "PRC": 40, "SIA": 30, "RVN": 30, "VIN": 20, "CAM": 10, "LAO": 0, "PTL": 0, "NLF": 0, "KHR": 0}

# party names: (short, long) per ideology, and per-date overrides of the ruling party's name
PARTY = {
    "VIN": {"communism": ("Lao Dong", "Workers' Party of Vietnam"), "democratic": ("Democratic Party", "Democratic Party of Vietnam"),
            "fascism": ("VNQDD", "Viet Nam Quoc Dan Dang")},
    "RVN": {"neutrality": ("National Government", "Government of the State of Vietnam"),
            "authoritarian_democracy": ("Can Lao", "Personalist Labour Revolutionary Party"),
            "military": ("Revolutionary Council", "Military Revolutionary Council"),
            "fascism": ("Dai Viet", "Dai Viet Nationalist Party"), "democratic": ("Opposition", "Democratic opposition")},
    "LAO": {"neutrality": ("Royal Government", "Royal Lao Government"), "military": ("CDNI", "Committee for the Defence of National Interests")},
    "PTL": {"communism": ("Neo Lao Issara", "Lao Freedom Front")},
    "CAM": {"neutrality": ("Royal Government", "Royal Government of Cambodia"), "democratic": ("Democratic Party", "Democratic Party"),
            "communism": ("Pracheachon", "Pracheachon Group")},
    "SIA": {"military": ("Coup Group", "Coup Group of 1947"), "democratic": ("Democrat Party", "Democrat Party"),
            "neutrality": ("Royalists", "Royalist notables"), "communism": ("CPT", "Communist Party of Thailand")},
    "PRC": {"communism": ("CCP", "Communist Party of China"), "democratic": ("Democratic League", "China Democratic League")},
    "USA": {"democratic": ("Republican Party", "Republican Party"), "fascism": ("States' Rights", "States' Rights Democratic Party"),
            "communism": ("CPUSA", "Communist Party USA")},
    "NLF": {"communism": ("NLF", "National Liberation Front of South Vietnam"),
            "democratic": ("Democratic Party", "Democratic Party of South Vietnam")},
    "KHR": {"communism": ("CPK", "Communist Party of Kampuchea")},
}
# party name Cambodia takes after the Lon Nol coup decision (set by the decision, not by a date): authoritarian democracy
COUP_PARTY = ("Salvation Government", "Government of National Salvation")
PARTY_DATED = {   # tag: {date: {ideology: (short, long)}} applied with set_party_name in the dated history blocks
    "RVN": {D68: {"authoritarian_democracy": ("Second Republic", "Government of the Second Republic of Vietnam")}},
    "PTL": {D63: {"communism": ("Neo Lao Hak Xat", "Lao Patriotic Front")}, D68: {"communism": ("Neo Lao Hak Xat", "Lao Patriotic Front")}},
    "CAM": {D63: {"neutrality": ("Sangkum", "Sangkum Reastr Niyum")}, D68: {"neutrality": ("Sangkum", "Sangkum Reastr Niyum")}},
    "SIA": {D63: {"military": ("Military Government", "Military Government of Thailand")},
            D68: {"military": ("Military Government", "Military Government of Thailand")}},
    "USA": {D63: {"democratic": ("Democratic Party", "Democratic Party")},
            D68: {"democratic": ("Democratic Party", "Democratic Party"), "fascism": ("AIP", "American Independent Party")}},
}
GENERIC_PARTY = {"democratic": ("Democrats", "Democratic opposition"), "authoritarian_democracy": ("National Front", "National Unity Front"),
                 "communism": ("Communists", "Communist underground"), "fascism": ("Nationalists", "Nationalist movement"),
                 "military": ("Officers", "Officers' Council"), "neutrality": ("Royalists", "Royalist notables")}

# ------------------------------------------------------------------ technology
T54 = ["infantry_weapons", "infantry_weapons1", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"]
T63 = T54 + ["infantry_weapons2", "support_weapons", "interwar_artillery"]
T68 = T63 + ["improved_infantry_weapons", "artillery1"]
TECH = {d: t for d, t in ((D54, T54), (D63, T63), (D68, T68))}
US_SUPPORT = ["motorised_infantry", "marines", "paratroopers", "tech_field_hospital", "tech_logistics_company"]
TECH_USA = {D54: T63 + US_SUPPORT, D63: T68 + US_SUPPORT, D68: T68 + US_SUPPORT + ["artillery2"]}

# ---- technology calendar (retime_tech.py, shipped with the mod) ------------------------------------------------------
# The base game's tech tree runs 1918-1946. retime_tech.py re-dates the installed game's files onto this mod's calendar:
# straight lines through these (base-game year, mod year) points. 1936 -> 1950 and 2.5 years per base-game year after,
# so the 1954, 1963 and 1968 bookmarks sit where 1937.6, 1941.2 and 1943.2 would in the base game.
ERA_ANCHORS = [[1918, 1945], [1936, 1950], [1946, 1975]]
ERA_PACE = 2.5          # research takes 2.5x the days, ahead-of-time penalty /2.5: the same pace through the tree as the base game
# Starting technologies once the script has run: everything current at the bookmark, less these years per folder group
# (land = infantry, support and artillery folders). None: nothing of that group beyond the floor.
# The floor is what the start-date armies need (support companies, artillery; trucks for the Americans).
ERA_FLOOR = ["infantry_weapons", "tech_support", "tech_engineers", "tech_recon", "gw_artillery"]
ERA_FLOOR_TAG = {"USA": ["motorised_infantry"]}


def _lag(land, armor=None, air=None, naval=None, industry=None, electronics=None):
    return dict(land=land, armor=armor, air=air, naval=naval, industry=industry, electronics=electronics)


ERA_LAGS = {
    "USA": _lag(0, 0, 0, 0, 0, 0),        # the yardstick
    "PRC": _lag(2, 4, 4, 6, 6, 6),        # Soviet-supplied, building its own
    "VIN": _lag(3, 8, 8, 12, 12, 8),      # Soviet and Chinese small arms, artillery and AA; little armour, a small air force
    "RVN": _lag(3, 6, 6, 8, 12, 10),      # American-equipped
    "SIA": _lag(5, 8, 8, 8, 10, 10),
    "LAO": _lag(6, 10, 10, 12, 12, 12),
    "CAM": _lag(6, 10, 10, 12, 12, 12),
    "NLF": _lag(6),                       # insurgents: small arms, support companies and artillery only
    "PTL": _lag(6),
    "KHR": _lag(6),
}
# Technologies left out whatever their date (by name, any part): the insurgents get no vehicles, airborne or marines.
ERA_EXCLUDE = {t_: ["motoris", "mechanis", "paratroop", "marine", "amphib", "armored_car", "armoured_car"] for t_ in ("NLF", "PTL", "KHR")}

# ------------------------------------------------------------------ division templates
# kind: (columns of line battalions, support companies)
KINDS = {
    "inf9a": ([["infantry"] * 3] * 3 + [["artillery_brigade"]], ["engineer", "recon"]),
    "inf9": ([["infantry"] * 3] * 3, ["engineer", "recon"]),
    "inf3a": ([["infantry"] * 3, ["artillery_brigade"]], []),
    "inf4": ([["infantry"] * 2] * 2, []),
    "inf3": ([["infantry"] * 3], []),
    "inf2": ([["infantry"] * 2], []),
    "heavy": ([["artillery_brigade"] * 2] * 2 + [["infantry"] * 2], ["engineer"]),
    "cav6": ([["cavalry"] * 3] * 2, ["recon"]),
    "mot3": ([["motorized"] * 3], ["recon"]),
    # Viet Cong: ic_guerrilla is the mod's guerrilla battalion (common/units/indochina_guerrilla.txt)
    "g1": ([["ic_guerrilla"]], []),
    "g2": ([["ic_guerrilla"] * 2], []),
    "g2i2": ([["ic_guerrilla"] * 2, ["infantry"] * 2], []),
    "i6g3": ([["infantry"] * 3, ["infantry"] * 3, ["ic_guerrilla"] * 3], ["recon"]),
    # 0.4.3: designs per army. A US division was 15-20,000 men with several times the guns of its enemies; a PAVN
    # division was lighter; ARVN divisions had two artillery battalions.
    "us_div": ([["infantry"] * 3] * 3 + [["artillery_brigade"] * 3], ["engineer", "recon", "artillery", "field_hospital", "logistics_company"]),
    "us_mar": ([["marine"] * 3] * 3 + [["artillery_brigade"] * 3], ["engineer", "recon", "artillery", "field_hospital", "logistics_company"]),
    "us_abn": ([["paratrooper"] * 3] * 3 + [["artillery_brigade"] * 2], ["engineer", "recon", "artillery", "field_hospital"]),
    "us_bde": ([["infantry"] * 3, ["artillery_brigade"]], ["engineer", "recon"]),
    "us_abn_bde": ([["paratrooper"] * 3, ["artillery_brigade"]], ["engineer", "recon"]),
    "us_mar_rgt": ([["marine"] * 3, ["artillery_brigade"]], ["engineer", "recon"]),
    "us_acr": ([["motorized"] * 3], ["recon", "artillery", "engineer"]),
    "allied_div": ([["infantry"] * 3] * 3 + [["artillery_brigade"] * 2], ["engineer", "recon", "artillery"]),
    "allied_bde": ([["infantry"] * 3, ["artillery_brigade"]], ["engineer", "recon"]),
    "allied_mar_bde": ([["marine"] * 3, ["artillery_brigade"]], ["engineer", "recon"]),
    "arvn_div": ([["infantry"] * 3] * 3 + [["artillery_brigade"] * 2], ["engineer", "recon"]),
    "pavn_div": ([["infantry"] * 3] * 3 + [["artillery_brigade"]], ["engineer"]),
    "fr_gm": ([["infantry"] * 3, ["artillery_brigade"]], ["recon"]),
    # December 2026: brigade and regiment-sized units (see SPLIT below)
    "inf3s": ([["infantry"] * 3], ["artillery"]),                       # ARVN and PLA regiments: the division's guns as a support company
    "art2i1": ([["artillery_brigade"] * 2, ["infantry"]], []),           # PAVN artillery regiment
    "cav3": ([["cavalry"] * 3], ["recon"]),                            # Thai cavalry regiment
}
TEMPLATES = {
    "VIN": {"PAVN Infantry Division": "pavn_div", "PAVN Heavy Division": "heavy", "PAVN Regiment": "inf3", "PAVN Artillery Regiment": "art2i1",
            "PAVN Armoured Regiment": "heavy"},
    "NLF": {"Main Force Division": "i6g3", "Main Force Regiment": "g2i2", "Main Force Battalion": "g2", "Local Force Battalion": "g1"},
    "RVN": {"VNA Mobile Group": "inf3a", "VNA Light Group": "inf2", "ARVN Infantry Division": "arvn_div", "ARVN Airborne Division": "inf9",
            "ARVN Airborne Brigade": "inf3a", "ARVN Marine Brigade": "inf3a", "ARVN Ranger Group": "inf3", "ARVN Infantry Regiment": "inf3s",
            "French Mobile Group": "fr_gm", "Sect Army": "inf2"},
    "LAO": {"Lao National Army Group": "inf3", "FAR Mobile Group": "inf3a", "Neutralist Battalion Group": "inf3", "Special Guerrilla Unit": "inf3"},
    "PTL": {"Pathet Lao Battalion Group": "inf3", "Neutralist Battalion Group": "inf3"},
    "KHR": {"Khmer Rouge Battalion Group": "inf3"},
    "CAM": {"FARK Infantry Brigade": "inf3a"},
    "SIA": {"RTA Infantry Division": "inf9a", "RTA Cavalry Division": "cav6", "RTA Regiment": "inf3a", "RTA Volunteer Regiment": "inf3a", "RTA Volunteer Division": "inf9a",
            "RTA Cavalry Regiment": "cav3"},
    "PRC": {"PLA Infantry Division": "inf9a", "PLA Border Regiment": "inf3", "PLA Infantry Regiment": "inf3s"},
    "USA": {"Infantry Division": "us_div", "Marine Division": "us_mar", "Airmobile Division": "us_div", "Airborne Division": "us_abn",
            "Infantry Brigade": "us_bde", "Airborne Brigade": "us_abn_bde", "Marine Regiment": "us_mar_rgt", "Armored Cavalry Regiment": "us_acr",
            # the allied contingents the United States paid for and supplied: run as American units
            "ROK Infantry Division": "allied_div", "ROK Marine Brigade": "allied_mar_bde", "Australian Task Force": "allied_bde",
            "Airmobile Brigade": "us_bde", "ROK Infantry Regiment": "allied_bde"},
}


def u(name, tmpl, lat, lon):
    return (name, tmpl, lat, lon)


PD, PH, PR = "PAVN Infantry Division", "PAVN Heavy Division", "PAVN Regiment"
AD = "ARVN Infantry Division"
OOB = {
    "VIN": {
        D54: dict(home=[u("308th Infantry Division", PD, 21.00, 105.70), u("304th Infantry Division", PD, 19.80, 105.78), u("312th Infantry Division", PD, 21.40, 105.25),
                        u("316th Infantry Division", PD, 21.33, 103.92), u("320th Infantry Division", PD, 20.25, 105.97), u("325th Infantry Division", PD, 17.48, 106.55),
                        u("351st Heavy Division", PH, 21.59, 105.84), u("148th Independent Regiment", PR, 21.39, 103.02), u("Viet Bac Regiment", PR, 21.85, 106.76),
                        u("Interzone IV Regiment", PR, 18.67, 105.69)],
                  stock=dict(inf=3000, art=300, sup=150)),
        D63: dict(home=[u("308th Infantry Division", PD, 21.00, 105.70), u("304th Infantry Division", PD, 18.90, 105.55), u("312th Infantry Division", PD, 21.59, 105.84),
                        u("316th Infantry Division", PD, 21.33, 103.92), u("320th Infantry Division", PD, 20.25, 105.97), u("324th Infantry Division", PD, 18.67, 105.69),
                        u("325th Infantry Division", PD, 17.48, 106.55), u("330th Infantry Division", PD, 19.80, 105.78), u("338th Infantry Division", PD, 19.40, 105.60),
                        u("350th Infantry Division", PD, 21.05, 107.30), u("351st Heavy Division", PH, 21.03, 106.00),
                        u("Lao Cai Border Regiment", PR, 22.48, 103.97), u("Lang Son Border Regiment", PR, 21.85, 106.76)],
                  field=[u("Group 959", PR, 19.45, 103.18), u("Group 559", PR, 16.69, 106.22)], field_ok=["PTL"],
                  stock=dict(inf=6000, art=600, sup=300)),
        D68: dict(home=[u("308th Infantry Division", PD, 21.00, 105.70), u("312th Infantry Division", PD, 19.80, 105.78), u("320th Infantry Division", PD, 17.05, 106.95),
                        u("324B Infantry Division", PD, 17.15, 106.60), u("341st Infantry Division", PD, 17.48, 106.55), u("330th Infantry Division", PD, 18.67, 105.69),
                        u("338th Infantry Division", PD, 20.25, 105.97), u("350th Infantry Division", PD, 20.90, 106.70), u("351st Heavy Division", PH, 21.03, 105.85),
                        u("Lao Cai Border Regiment", PR, 22.48, 103.97), u("Lang Son Border Regiment", PR, 21.85, 106.76)],
                  field=[u("304th Infantry Division", PD, 16.60, 106.45), u("325C Infantry Division", PD, 16.80, 106.40), u("316th Infantry Division", PD, 20.30, 102.95),
                         u("2nd Infantry Division", PD, 15.00, 108.45), u("3rd Infantry Division", PD, 14.75, 108.80), u("1st Infantry Division", PD, 13.75, 107.20),
                         u("7th Infantry Division", PD, 11.85, 106.95), u("Group 559", PR, 16.69, 106.22)],
                  field_ok=["PTL", "NLF", "CAM"], stock=dict(inf=10000, art=1000, sup=500)),
    },
    # the Viet Cong are loaded whole by the start-up script (they own almost nothing when the history is read)
    "NLF": {
        D63: dict(field=[u("Q761 Main Force Regiment", "Main Force Regiment", 11.55, 106.05), u("Q762 Main Force Regiment", "Main Force Regiment", 11.50, 106.25),
                         u("U Minh Main Force Regiment", "Main Force Regiment", 9.42, 104.98), u("1st Main Force Regiment", "Main Force Regiment", 15.05, 108.65),
                         u("261st Main Force Battalion", "Main Force Battalion", 10.55, 105.75), u("514th Main Force Battalion", "Main Force Battalion", 10.20, 106.40),
                         u("Ca Mau Battalion", "Main Force Battalion", 9.10, 105.05), u("Chuong Thien Battalion", "Main Force Battalion", 9.80, 105.30),
                         u("Phuoc Long Battalion", "Main Force Battalion", 11.85, 106.95)],
                  field_ok=["NLF"], startup_only=True, stock=dict(inf=1500, art=0, sup=50)),
        D68: dict(field=[u("9th Main Force Division", "Main Force Division", 11.50, 106.15), u("5th Main Force Division", "Main Force Division", 11.70, 107.05),
                         u("U Minh Main Force Regiment", "Main Force Regiment", 9.42, 104.98), u("1st Main Force Regiment", "Main Force Regiment", 15.05, 108.65),
                         u("Dong Thap 1 Regiment", "Main Force Regiment", 10.60, 105.60), u("516th Main Force Battalion", "Main Force Battalion", 10.20, 106.40),
                         u("Ca Mau Battalion", "Main Force Battalion", 9.10, 105.05), u("Chuong Thien Battalion", "Main Force Battalion", 9.80, 105.30)],
                  field_ok=["NLF"], startup_only=True, stock=dict(inf=3000, art=100, sup=100)),
    },
    "RVN": {
        D54: dict(home=[u("Saigon Mobile Group", "VNA Mobile Group", 10.78, 106.70), u("Bien Hoa Mobile Group", "VNA Mobile Group", 10.95, 106.82),
                        u("My Tho Mobile Group", "VNA Mobile Group", 10.36, 106.36), u("Can Tho Mobile Group", "VNA Mobile Group", 10.03, 105.78),
                        u("Hue Mobile Group", "VNA Mobile Group", 16.46, 107.59), u("Da Nang Mobile Group", "VNA Mobile Group", 16.07, 108.21),
                        u("Quang Tri Mobile Group", "VNA Mobile Group", 16.75, 107.19), u("Ban Me Thuot Mobile Group", "VNA Mobile Group", 12.67, 108.04),
                        u("Nha Trang Light Group", "VNA Light Group", 12.25, 109.19), u("Dalat Light Group", "VNA Light Group", 11.94, 108.44),
                        # the French Expeditionary Corps, still in the South until April 1956 (an event sends it home)
                        u("French Union Forces, Saigon", "French Mobile Group", 10.80, 106.68), u("French Union Forces, Hue", "French Mobile Group", 16.40, 107.60),
                        u("French Union Forces, Highlands", "French Mobile Group", 12.70, 108.05), u("French Union Forces, Delta", "French Mobile Group", 10.05, 105.75),
                        # the sect armies, nominally on the government's side in 1954 (a decision breaks or buys them)
                        u("Binh Xuyen Forces", "Sect Army", 10.75, 106.66), u("Hoa Hao Army", "Sect Army", 10.38, 105.42),
                        u("Cao Dai Army", "Sect Army", 11.31, 106.10)],
                  stock=dict(inf=2000, art=200, sup=100)),
        D63: dict(home=[u("1st Infantry Division", AD, 16.46, 107.59), u("2nd Infantry Division", AD, 15.57, 108.47), u("25th Infantry Division", AD, 14.42, 109.00),
                        u("22nd Infantry Division", AD, 14.35, 108.00), u("23rd Infantry Division", AD, 12.67, 108.04), u("9th Infantry Division", AD, 10.30, 105.76),
                        u("5th Infantry Division", AD, 10.95, 106.82), u("7th Infantry Division", AD, 10.36, 106.36), u("21st Infantry Division", AD, 9.29, 105.72),
                        u("Airborne Brigade", "ARVN Airborne Brigade", 10.80, 106.66), u("Marine Brigade", "ARVN Marine Brigade", 10.85, 106.75),
                        u("Tay Ninh Ranger Battalions", "ARVN Ranger Group", 11.31, 106.10), u("Pleiku Ranger Battalions", "ARVN Ranger Group", 13.98, 108.00)],
                  stock=dict(inf=5000, art=500, sup=300)),
        D68: dict(home=[u("1st Infantry Division", AD, 16.46, 107.59), u("2nd Infantry Division", AD, 15.57, 108.47), u("22nd Infantry Division", AD, 13.77, 109.22),
                        u("23rd Infantry Division", AD, 12.67, 108.04), u("5th Infantry Division", AD, 10.98, 106.65), u("18th Infantry Division", AD, 10.93, 107.24),
                        u("25th Infantry Division", AD, 10.88, 106.42), u("7th Infantry Division", AD, 10.36, 106.36), u("9th Infantry Division", AD, 10.30, 105.76),
                        u("21st Infantry Division", AD, 9.29, 105.72), u("Airborne Division", "ARVN Airborne Division", 10.80, 106.66),
                        u("Marine Brigade", "ARVN Marine Brigade", 10.85, 106.75), u("1st Ranger Group", "ARVN Ranger Group", 16.07, 108.21),
                        u("2nd Ranger Group", "ARVN Ranger Group", 13.98, 108.00), u("3rd Ranger Group", "ARVN Ranger Group", 10.95, 106.82),
                        u("4th Ranger Group", "ARVN Ranger Group", 10.03, 105.78), u("5th Ranger Group", "ARVN Ranger Group", 10.78, 106.70)],
                  stock=dict(inf=8000, art=800, sup=500)),
    },
    "LAO": {
        D54: dict(home=[u("Vientiane Battalion Group", "Lao National Army Group", 17.97, 102.60), u("Luang Prabang Battalion Group", "Lao National Army Group", 19.89, 102.14),
                        u("Savannakhet Battalion Group", "Lao National Army Group", 16.55, 104.75), u("Pakse Battalion Group", "Lao National Army Group", 15.12, 105.80)],
                  stock=dict(inf=500, art=50, sup=20)),
        D63: dict(home=[u("Vientiane Mobile Group", "FAR Mobile Group", 17.97, 102.60), u("Luang Prabang Mobile Group", "FAR Mobile Group", 19.89, 102.14),
                        u("Savannakhet Mobile Group", "FAR Mobile Group", 16.55, 104.75), u("Pakse Mobile Group", "FAR Mobile Group", 15.12, 105.80),
                        u("Thakhek Mobile Group", "FAR Mobile Group", 17.40, 104.80), u("Kong Le's Neutralist Forces", "Neutralist Battalion Group", 19.35, 102.85),
                        u("Vang Pao's Special Guerrilla Units", "Special Guerrilla Unit", 19.11, 102.92)],
                  stock=dict(inf=1500, art=150, sup=50)),
        D68: dict(home=[u("Vientiane Mobile Group", "FAR Mobile Group", 17.97, 102.60), u("Luang Prabang Mobile Group", "FAR Mobile Group", 19.89, 102.14),
                        u("Savannakhet Mobile Group", "FAR Mobile Group", 16.55, 104.75), u("Pakse Mobile Group", "FAR Mobile Group", 15.12, 105.80),
                        u("Thakhek Mobile Group", "FAR Mobile Group", 17.40, 104.80), u("Sayaboury Mobile Group", "FAR Mobile Group", 19.25, 101.70),
                        u("Neutralist Armed Forces", "Neutralist Battalion Group", 19.35, 102.85), u("Long Tieng Special Guerrilla Unit", "Special Guerrilla Unit", 19.11, 102.92),
                        u("Vang Vieng Special Guerrilla Unit", "Special Guerrilla Unit", 18.95, 102.45)],
                  stock=dict(inf=2500, art=250, sup=100)),
    },
    "PTL": {
        D54: dict(home=[u("Sam Neua Battalion Group", "Pathet Lao Battalion Group", 20.42, 104.05), u("Phongsaly Battalion Group", "Pathet Lao Battalion Group", 21.68, 102.10)],
                  stock=dict(inf=200, art=0, sup=10)),
        D63: dict(home=[u("Sam Neua Battalion Group", "Pathet Lao Battalion Group", 20.42, 104.05), u("Phongsaly Battalion Group", "Pathet Lao Battalion Group", 21.68, 102.10),
                        u("Plain of Jars Battalion Group", "Pathet Lao Battalion Group", 19.45, 103.18), u("Khammouane Battalion Group", "Pathet Lao Battalion Group", 17.70, 105.40),
                        u("Tchepone Battalion Group", "Pathet Lao Battalion Group", 16.70, 106.10), u("Patriotic Neutralist Forces", "Neutralist Battalion Group", 19.55, 103.35)],
                  stock=dict(inf=800, art=50, sup=20)),
        D68: dict(home=[u("Sam Neua Battalion Group", "Pathet Lao Battalion Group", 20.42, 104.05), u("Phongsaly Battalion Group", "Pathet Lao Battalion Group", 21.68, 102.10),
                        u("Plain of Jars Battalion Group", "Pathet Lao Battalion Group", 19.45, 103.18), u("Khammouane Battalion Group", "Pathet Lao Battalion Group", 17.70, 105.40),
                        u("Tchepone Battalion Group", "Pathet Lao Battalion Group", 16.70, 106.10), u("Saravane Battalion Group", "Pathet Lao Battalion Group", 15.72, 106.42),
                        u("Attapeu Battalion Group", "Pathet Lao Battalion Group", 14.81, 106.83), u("Nam Bac Battalion Group", "Pathet Lao Battalion Group", 20.00, 102.90),
                        u("Borikhamxay Battalion Group", "Pathet Lao Battalion Group", 18.40, 104.90), u("Patriotic Neutralist Forces", "Neutralist Battalion Group", 19.55, 103.35)],
                  stock=dict(inf=1500, art=100, sup=50)),
    },
    "CAM": {
        D54: dict(home=[u("Phnom Penh Brigade", "FARK Infantry Brigade", 11.56, 104.92), u("Battambang Brigade", "FARK Infantry Brigade", 13.10, 103.20),
                        u("Siem Reap Brigade", "FARK Infantry Brigade", 13.36, 103.86), u("Kampot Brigade", "FARK Infantry Brigade", 10.61, 104.18)],
                  stock=dict(inf=600, art=60, sup=30)),
        D63: dict(home=[u("Phnom Penh Brigade", "FARK Infantry Brigade", 11.56, 104.92), u("Battambang Brigade", "FARK Infantry Brigade", 13.10, 103.20),
                        u("Siem Reap Brigade", "FARK Infantry Brigade", 13.36, 103.86), u("Kampot Brigade", "FARK Infantry Brigade", 10.61, 104.18),
                        u("Kompong Cham Brigade", "FARK Infantry Brigade", 12.00, 105.46), u("Stung Treng Brigade", "FARK Infantry Brigade", 13.52, 105.97)],
                  stock=dict(inf=1000, art=100, sup=50)),
        D68: dict(home=[u("Phnom Penh Brigade", "FARK Infantry Brigade", 11.56, 104.92), u("Battambang Brigade", "FARK Infantry Brigade", 13.10, 103.20),
                        u("Siem Reap Brigade", "FARK Infantry Brigade", 13.36, 103.86), u("Kampot Brigade", "FARK Infantry Brigade", 10.61, 104.18),
                        u("Kompong Cham Brigade", "FARK Infantry Brigade", 12.00, 105.46), u("Stung Treng Brigade", "FARK Infantry Brigade", 13.52, 105.97),
                        u("Kompong Som Brigade", "FARK Infantry Brigade", 10.63, 103.50), u("Ratanakiri Brigade", "FARK Infantry Brigade", 13.73, 106.99)],
                  stock=dict(inf=1500, art=150, sup=80)),
    },
    "SIA": {
        D54: dict(home=[u("1st Infantry Division", "RTA Infantry Division", 13.78, 100.53), u("2nd Infantry Division", "RTA Infantry Division", 14.05, 101.37),
                        u("3rd Infantry Division", "RTA Infantry Division", 14.97, 102.10), u("Phitsanulok Regiment", "RTA Regiment", 16.82, 100.26),
                        u("Chiang Mai Regiment", "RTA Regiment", 18.79, 98.98), u("Udon Regiment", "RTA Regiment", 17.41, 102.79), u("Ubon Regiment", "RTA Regiment", 15.23, 104.86),
                        u("Nakhon Si Thammarat Regiment", "RTA Regiment", 8.43, 99.96), u("Songkhla Regiment", "RTA Regiment", 7.20, 100.60)],
                  stock=dict(inf=2500, art=250, sup=150)),
        D63: dict(home=[u("1st Infantry Division", "RTA Infantry Division", 13.78, 100.53), u("2nd Infantry Division", "RTA Infantry Division", 14.05, 101.37),
                        u("3rd Infantry Division", "RTA Infantry Division", 14.97, 102.10), u("Cavalry Division", "RTA Cavalry Division", 14.53, 100.91),
                        u("Phitsanulok Regiment", "RTA Regiment", 16.82, 100.26), u("Chiang Mai Regiment", "RTA Regiment", 18.79, 98.98), u("Udon Regiment", "RTA Regiment", 17.41, 102.79),
                        u("Ubon Regiment", "RTA Regiment", 15.23, 104.86), u("Nakhon Si Thammarat Regiment", "RTA Regiment", 8.43, 99.96), u("Songkhla Regiment", "RTA Regiment", 7.20, 100.60)],
                  stock=dict(inf=3500, art=350, sup=200)),
        D68: dict(home=[u("1st Infantry Division", "RTA Infantry Division", 13.78, 100.53), u("2nd Infantry Division", "RTA Infantry Division", 14.05, 101.37),
                        u("3rd Infantry Division", "RTA Infantry Division", 14.97, 102.10), u("Cavalry Division", "RTA Cavalry Division", 14.53, 100.91),
                        u("Black Panther Division", "RTA Volunteer Division", 14.02, 99.53),
                        u("Phitsanulok Regiment", "RTA Regiment", 16.82, 100.26), u("Chiang Mai Regiment", "RTA Regiment", 18.79, 98.98), u("Udon Regiment", "RTA Regiment", 17.41, 102.79),
                        u("Ubon Regiment", "RTA Regiment", 15.23, 104.86), u("Nakhon Si Thammarat Regiment", "RTA Regiment", 8.43, 99.96), u("Songkhla Regiment", "RTA Regiment", 7.20, 100.60)],
                  field=[u("Queen's Cobras Regiment", "RTA Volunteer Regiment", 10.95, 107.00)], field_ok=["RVN"],
                  stock=dict(inf=5000, art=500, sup=300)),
    },
    "PRC": {d: dict(home=[u("Kunming Division", "PLA Infantry Division", 25.04, 102.71), u("Yuxi Division", "PLA Infantry Division", 24.35, 102.54),
                          u("Mengzi Division", "PLA Infantry Division", 23.37, 103.39), u("Dali Division", "PLA Infantry Division", 25.60, 100.27),
                          u("Simao Division", "PLA Infantry Division", 22.78, 100.97), u("Wenshan Division", "PLA Infantry Division", 23.37, 104.25),
                          u("Nanning Division", "PLA Infantry Division", 22.82, 108.32), u("Liuzhou Division", "PLA Infantry Division", 24.33, 109.41),
                          u("Guilin Division", "PLA Infantry Division", 25.27, 110.29), u("Canton Division", "PLA Infantry Division", 23.13, 113.26),
                          u("Shaoguan Division", "PLA Infantry Division", 24.80, 113.60), u("Zhanjiang Division", "PLA Infantry Division", 21.27, 110.36),
                          u("Haikou Division", "PLA Infantry Division", 20.04, 110.33), u("Sanya Division", "PLA Infantry Division", 18.25, 109.50)]
                    + ([] if d == D54 else [u("Hekou Border Regiment", "PLA Border Regiment", 22.51, 103.96), u("Pingxiang Border Regiment", "PLA Border Regiment", 22.10, 106.75),
                                            u("Dongxing Border Regiment", "PLA Border Regiment", 21.55, 107.97)])
                    + ([u("Bose Division", "PLA Infantry Division", 23.90, 106.62)] if d == D68 else []),
                    stock=dict(inf=s_, art=s_ // 10, sup=s_ // 20))
            for d, s_ in ((D54, 8000), (D63, 12000), (D68, 15000))},
    "USA": {
        D54: dict(home=[u("1st Cavalry Division", "Infantry Division", ISLAND, 0), u("7th Infantry Division", "Infantry Division", ISLAND, 0),
                        u("24th Infantry Division", "Infantry Division", ISLAND, 0), u("25th Infantry Division", "Infantry Division", ISLAND, 0),
                        u("1st Marine Division", "Marine Division", ISLAND, 0), u("3rd Marine Division", "Marine Division", ISLAND, 0)],
                  stock=dict(inf=20000, art=2000, sup=1500, mot=1000)),
        D63: dict(home=[u("1st Cavalry Division", "Infantry Division", ISLAND, 0), u("7th Infantry Division", "Infantry Division", ISLAND, 0),
                        u("25th Infantry Division", "Infantry Division", ISLAND, 0), u("1st Marine Division", "Marine Division", ISLAND, 0),
                        u("3rd Marine Division", "Marine Division", ISLAND, 0), u("173rd Airborne Brigade", "Airborne Brigade", ISLAND, 0)],
                  stock=dict(inf=25000, art=2500, sup=2000, mot=1500)),
        D68: dict(home=[u("2nd Infantry Division", "Infantry Division", ISLAND, 0), u("7th Infantry Division", "Infantry Division", ISLAND, 0),
                        u("82nd Airborne Division", "Airborne Division", ISLAND, 0), u("5th Marine Division", "Marine Division", ISLAND, 0)],
                  field=[u("3rd Marine Division", "Marine Division", 16.83, 107.10), u("26th Marine Regiment", "Marine Regiment", 16.65, 106.73),
                         u("1st Marine Division", "Marine Division", 16.05, 108.15), u("23rd Infantry Division (Americal)", "Infantry Division", 15.41, 108.70),
                         u("1st Cavalry Division (Airmobile)", "Airmobile Division", 13.95, 108.65), u("4th Infantry Division", "Infantry Division", 13.98, 108.00),
                         u("173rd Airborne Brigade", "Airborne Brigade", 14.65, 107.83), u("1st Infantry Division", "Infantry Division", 11.30, 106.62),
                         u("25th Infantry Division", "Infantry Division", 11.00, 106.50), u("101st Airborne Division", "Airborne Division", 11.25, 106.80),
                         u("199th Light Infantry Brigade", "Infantry Brigade", 10.93, 106.88), u("11th Armored Cavalry Regiment", "Armored Cavalry Regiment", 10.93, 107.24),
                         u("9th Infantry Division", "Infantry Division", 10.33, 106.27),
                         u("ROK Capital Division", "ROK Infantry Division", 13.85, 109.10), u("ROK 9th Infantry Division", "ROK Infantry Division", 12.55, 109.10),
                         u("ROK 2nd Marine Brigade", "ROK Marine Brigade", 15.88, 108.30), u("1st Australian Task Force", "Australian Task Force", 10.60, 107.22)],
                  field_ok=["RVN"], stock=dict(inf=40000, art=4000, sup=3000, mot=3000)),
    },
}

# ------------------------------------------------------------------ brigades and regiments (December 2026)
# With provinces about 14 km across, the standard unit is a brigade or regiment (3-4 battalions), about a third of a
# division: SPLIT turns every division of the orders of battle above (and of the war layer's) into its parts. A division
# becomes N units of the part template, named by SUBUNITS where its parts are known (a shorter list gives fewer parts),
# otherwise "1st Regiment, <division>" and so on. Parts start at the division's position; placement spreads them over
# the provinces around it (at most two units a province).
SPLIT = {   # division template -> (part template, number of parts)
    "PAVN Infantry Division": ("PAVN Regiment", 3),
    "PAVN Heavy Division": ("PAVN Artillery Regiment", 2),
    "Main Force Division": ("Main Force Regiment", 3),
    "ARVN Infantry Division": ("ARVN Infantry Regiment", 3),
    "ARVN Airborne Division": ("ARVN Airborne Brigade", 3),
    "RTA Infantry Division": ("RTA Regiment", 3),
    "RTA Volunteer Division": ("RTA Volunteer Regiment", 3),
    "RTA Cavalry Division": ("RTA Cavalry Regiment", 2),
    "PLA Infantry Division": ("PLA Infantry Regiment", 3),
    "Infantry Division": ("Infantry Brigade", 3),
    "Airmobile Division": ("Airmobile Brigade", 3),
    "Airborne Division": ("Airborne Brigade", 3),
    "Marine Division": ("Marine Regiment", 3),
    "ROK Infantry Division": ("ROK Infantry Regiment", 3),
}


def _of(div, parts):
    return [f"{p}, {div}" for p in parts]


_ARVN = {"1st": ("1st", "2nd", "3rd"), "2nd": ("4th", "5th", "6th"), "5th": ("7th", "8th", "9th"), "7th": ("10th", "11th", "12th"),
         "9th": ("14th", "15th", "16th"), "18th": ("43rd", "48th", "52nd"), "21st": ("31st", "32nd", "33rd"), "22nd": ("40th", "41st", "42nd"),
         "23rd": ("44th", "45th", "53rd"), "25th": ("46th", "49th", "50th")}
# (tag, division name) or (tag, division name, date) -> names of its parts; a dated entry wins on that date
SUBUNITS = {("RVN", f"{d} Infantry Division"): _of(f"{d} Infantry Division", [f"{r} Regiment" for r in rs]) for d, rs in _ARVN.items()}
SUBUNITS.update({
    ("RVN", "Airborne Division"): ["1st Airborne Brigade", "2nd Airborne Brigade", "3rd Airborne Brigade"],
    # PAVN: the regiments of the divisions where they are well attested
    ("VIN", "308th Infantry Division"): _of("308th Infantry Division", ["36th Regiment", "88th Regiment", "102nd Regiment"]),
    ("VIN", "304th Infantry Division"): _of("304th Infantry Division", ["9th Regiment", "57th Regiment", "66th Regiment"]),
    ("VIN", "304th Infantry Division", D68): _of("304th Infantry Division", ["9th Regiment", "24th Regiment", "66th Regiment"]),
    ("VIN", "312th Infantry Division"): _of("312th Infantry Division", ["141st Regiment", "165th Regiment", "209th Regiment"]),
    ("VIN", "312th Infantry Division", D68): _of("312th Infantry Division", ["1st Regiment", "2nd Regiment", "3rd Regiment"]),   # its regiments went south
    ("VIN", "316th Infantry Division"): _of("316th Infantry Division", ["98th Regiment", "174th Regiment", "176th Regiment"]),
    ("VIN", "316th Infantry Division", D68): _of("316th Infantry Division", ["1st Regiment", "2nd Regiment", "3rd Regiment"]),
    ("VIN", "320th Infantry Division"): _of("320th Infantry Division", ["48th Regiment", "52nd Regiment", "64th Regiment"]),
    ("VIN", "325th Infantry Division"): _of("325th Infantry Division", ["18th Regiment", "95th Regiment", "101st Regiment"]),
    ("VIN", "324th Infantry Division"): _of("324th Infantry Division", ["90th Regiment", "803rd Regiment", "812th Regiment"]),
    ("VIN", "324B Infantry Division"): _of("324B Infantry Division", ["90th Regiment", "803rd Regiment", "812th Regiment"]),
    ("VIN", "325C Infantry Division"): _of("325C Infantry Division", ["29th Regiment", "95C Regiment", "101D Regiment"]),
    ("VIN", "1st Infantry Division"): _of("1st Infantry Division", ["32nd Regiment", "66th Regiment", "174th Regiment"]),
    ("VIN", "3rd Infantry Division"): _of("3rd Infantry Division", ["2nd Regiment", "18th Regiment", "22nd Regiment"]),
    ("VIN", "7th Infantry Division"): _of("7th Infantry Division", ["141st Regiment", "165th Regiment", "209th Regiment"]),
    ("VIN", "351st Heavy Division"): ["45th Artillery Regiment", "675th Artillery Regiment"],
    ("NLF", "9th Main Force Division"): _of("9th Main Force Division", ["271st Regiment", "272nd Regiment", "273rd Regiment"]),
    ("NLF", "5th Main Force Division"): _of("5th Main Force Division", ["274th Regiment", "275th Regiment"]),
    # the US Army had regiments until 1957 (then battle groups, and brigades from 1963); the Marines always regiments
    ("USA", "1st Cavalry Division", D54): ["5th Cavalry Regiment", "7th Cavalry Regiment", "8th Cavalry Regiment"],
    ("USA", "7th Infantry Division", D54): ["17th Infantry Regiment", "31st Infantry Regiment", "32nd Infantry Regiment"],
    ("USA", "24th Infantry Division", D54): ["19th Infantry Regiment", "21st Infantry Regiment", "34th Infantry Regiment"],
    ("USA", "25th Infantry Division", D54): ["14th Infantry Regiment", "27th Infantry Regiment", "35th Infantry Regiment"],
    ("USA", "1st Marine Division"): ["1st Marine Regiment", "5th Marine Regiment", "7th Marine Regiment"],
    ("USA", "3rd Marine Division"): ["3rd Marine Regiment", "4th Marine Regiment", "9th Marine Regiment"],
    ("USA", "5th Marine Division"): ["27th Marine Regiment", "28th Marine Regiment"],       # its 26th is listed on its own (Khe Sanh)
    ("USA", "23rd Infantry Division (Americal)"): ["11th Light Infantry Brigade", "196th Light Infantry Brigade", "198th Light Infantry Brigade"],
    ("USA", "ROK Capital Division"): _of("ROK Capital Division", ["Cavalry Regiment", "1st Regiment", "26th Regiment"]),
    ("USA", "ROK 9th Infantry Division"): _of("ROK 9th Infantry Division", ["28th Regiment", "29th Regiment", "30th Regiment"]),
})
_ORD = ["1st", "2nd", "3rd", "4th", "5th"]


def split_units(tag, units, date=None):
    """The units with every division (SPLIT) replaced by its brigades or regiments."""
    out = []
    for nm, tn, la, lo in units:
        if tn not in SPLIT:
            out.append((nm, tn, la, lo))
            continue
        part, n = SPLIT[tn]
        assert part in TEMPLATES[tag], (tag, part)
        names = SUBUNITS.get((tag, nm, date)) or SUBUNITS.get((tag, nm))
        if not names:
            kind = "Brigade" if part.endswith("Brigade") else "Cavalry Regiment" if "Cavalry" in part else "Regiment"
            names = [f"{_ORD[k]} {kind}, {nm}" for k in range(n)]
        out += [(pn, part, la, lo) for pn in names]
    return out


# What each AI designs when it spends army experience on its templates (common/ai_templates): brigade or regiment-sized,
# like its starting units. The base game's folder is replaced, since its targets are full divisions (and three of its
# files are for our USA, SIA and PRC). role -> (line battalions, support companies).
AI_TEMPLATES = {
    "USA": dict(infantry=(dict(infantry=3, artillery_brigade=1), dict(engineer=1, recon=1)),
                marines=(dict(marine=3, artillery_brigade=1), dict(engineer=1, recon=1)),
                paratroopers=(dict(paratrooper=3, artillery_brigade=1), dict(engineer=1, recon=1))),
    "RVN": dict(infantry=(dict(infantry=3), dict(artillery=1))),
    "VIN": dict(infantry=(dict(infantry=3), {})),
    "NLF": dict(infantry=(dict(infantry=2, ic_guerrilla=2), {})),
    "PRC": dict(infantry=(dict(infantry=3), dict(artillery=1))),
    "SIA": dict(infantry=(dict(infantry=3, artillery_brigade=1), {})),
    "LAO": dict(infantry=(dict(infantry=3, artillery_brigade=1), {})),
    "CAM": dict(infantry=(dict(infantry=3, artillery_brigade=1), {})),
    "PTL": dict(infantry=(dict(infantry=3), {})),
    "KHR": dict(infantry=(dict(infantry=3), {})),
}

for _tag, _by_date in OOB.items():
    for _d, _spec in _by_date.items():
        for _k in ("home", "field"):
            if _spec.get(_k):
                _spec[_k] = split_units(_tag, _spec[_k], _d)

# ------------------------------------------------------------------ texts
BOOKMARKS = {
    D54: dict(key="INDOCHINA_1954", name="Geneva, 1954",
              desc="22 July 1954. The Geneva Accords end the French war in Indochina. Vietnam is divided at the 17th parallel until elections "
                   "promised for 1956, Ngo Dinh Diem has just taken office as prime minister of the State of Vietnam, the Pathet Lao regroup in two "
                   "northern provinces of Laos, and the United States prepares to take over from the departing French.",
              countries=["RVN", "VIN", "USA", "PRC", "SIA", "LAO", "CAM"]),
    D63: dict(key="INDOCHINA_1963", name="The Fall of Diem, 1963",
              desc="1 October 1963. The Buddhist crisis has turned Saigon against Ngo Dinh Diem, and his generals are plotting. The Viet Cong hold "
                   "the Mekong marshes and the jungle north of Saigon, the Laotian ceasefire has collapsed, and some 16,000 American advisers "
                   "are already in the South. Washington and Hanoi must each decide whether to send in their own armies.",
              countries=["RVN", "VIN", "NLF", "USA", "PRC", "SIA", "LAO"]),
    D68: dict(key="INDOCHINA_1968", name="Vietnamization, 1968",
              desc="1 January 1968. Nearly half a million Americans are fighting in South Vietnam and General Westmoreland says the end is coming "
                   "into view. In the border jungles and around Khe Sanh, Hanoi is massing its divisions for an offensive at the lunar new year "
                   "that will turn American opinion and set the course towards Vietnamization.",
              countries=["RVN", "VIN", "NLF", "USA", "PRC", "SIA", "LAO"]),
}
COUNTRY_DESC = {
    D54: {"VIN": "Victorious at Dien Bien Phu, the Democratic Republic of Vietnam takes over the North and expects the 1956 elections to deliver the South.",
          "RVN": "Bao Dai's State of Vietnam keeps the South. Its new prime minister, Ngo Dinh Diem, commands little beyond Saigon, a divided army and the hope of American aid.",
          "USA": "Eisenhower would not intervene to save Dien Bien Phu, but means to hold the line south of the 17th parallel. U.S. forces wait at their Pacific bases.",
          "PRC": "Mao's China armed the Viet Minh for Dien Bien Phu and now watches its long southern border.",
          "SIA": "Field Marshal Phibun's Thailand is the West's firmest friend in the region.",
          "LAO": "The Kingdom of Laos is independent, but the accords leave two northern provinces to the Pathet Lao.",
          "CAM": "King Sihanouk's Cambodia has won full independence and means to keep out of its neighbours' quarrels.",
          "PTL": "The Pathet Lao regroup in Phongsaly and Sam Neua under Prince Souphanouvong, with Hanoi's backing."},
    D63: {"VIN": "Hanoi supplies the insurgency in the South down the Ho Chi Minh Trail but has not yet committed its own army. A decision lets it open the southern front.",
          "RVN": "Diem's regime is besieged at home, at war with the Viet Cong, and its American allies are losing patience.",
          "NLF": "The National Liberation Front holds War Zone C and the U Minh forest and some twenty base areas across the South, from the Plain of Reeds to the hills of Quang Ngai.",
          "USA": "Kennedy has some 16,000 advisers in South Vietnam. A decision lets Washington commit combat forces.",
          "PRC": "China backs Hanoi with weapons and advisers and keeps a wary eye on the Americans.",
          "SIA": "Sarit's Thailand hosts American aircraft and fears the war spilling across the Mekong.",
          "LAO": "Souvanna Phouma's coalition has broken down and fighting has resumed on the Plain of Jars.",
          "PTL": "The Pathet Lao hold the Plain of Jars and the eastern hills along the trail.",
          "CAM": "Sihanouk's Cambodia stays neutral and leans ever further away from Washington."},
    D68: {"VIN": "PAVN divisions are closing on Khe Sanh and filling the base areas in Laos and Cambodia. The general offensive is weeks away.",
          "RVN": "President Nguyen Van Thieu leads the new Second Republic, with half a million American troops at his side.",
          "NLF": "From base areas scattered across the South, the Viet Cong are ready to strike the cities.",
          "USA": "Lyndon Johnson's war: some 485,000 troops in Vietnam and a public growing restless at home.",
          "PRC": "The Cultural Revolution rages; Chinese engineers and anti-aircraft gunners serve in North Vietnam. A decision lets Beijing back the Khmer Rouge uprising.",
          "SIA": "Thanom's Thailand hosts the American air war and has troops fighting in South Vietnam.",
          "LAO": "The secret war: royal troops and Vang Pao's Hmong guerrillas against the Pathet Lao and the North Vietnamese.",
          "PTL": "Backed by North Vietnamese divisions, the Pathet Lao hold the east of the country and the trail.",
          "CAM": "Sihanouk's neutrality wears thin as communist supplies move through Cambodia, and the Khmer Rouge are about to take up arms. From March 1970 a decision lets Lon Nol depose him."},
}
OTHER_DESC = {D54: "Also on the map: the Pathet Lao. Burma, Malaya, Hong Kong and Macau are impassable and take no part.",
              D63: "Also on the map: the Pathet Lao and Cambodia. Burma, Malaya, Hong Kong and Macau are impassable and take no part.",
              D68: "Also on the map: the Pathet Lao and Cambodia. Burma, Malaya, Hong Kong and Macau are impassable and take no part."}

# ------------------------------------------------------------------ Cambodia: the Khmer Rouge and the Khmer Republic
# The Khmer Rouge rise through a Chinese decision from 17 January 1968 (their first offensive), or at the latest with the
# Lon Nol coup. The coup is Cambodia's own decision from 18 March 1970.
KHR_UPRISING_OOB = [u("Northeast Zone Battalion Group", "Khmer Rouge Battalion Group", 13.75, 107.00),
                    u("Ratanakiri Battalion Group", "Khmer Rouge Battalion Group", 13.60, 107.30),
                    u("Lomphat Battalion Group", "Khmer Rouge Battalion Group", 13.50, 106.95)]
# (the decisions' texts are in war.py)

# ------------------------------------------------------------------ Viet Cong base areas (pockets inside South Vietnam)
# (key, name, circles [(lat, lon, radius km)], start dates or FOUNDING). A pocket is every South Vietnamese province whose
# centre lies inside one of its circles, leaving out towns (victory points of 5 or more) and ports; the province nearest
# the first circle's centre is always included and is the pocket's heart (local recruitment needs it). Outlines follow
# period maps of Viet Cong war zones and base areas only roughly; at ~14 km per province they are up to two dozen each.
FOUNDING = "founding"        # the pockets created by North Vietnam's "Found the National Liberation Front" decision
BASE_AREAS = [
    # III Corps, around Saigon
    ("war_zone_d", "War Zone D", [(11.20, 106.95, 22)], [FOUNDING, D63, D68]),
    ("iron_triangle", "Iron Triangle", [(11.10, 106.55, 10)], [D63, D68]),
    ("ho_bo", "Ho Bo and Boi Loi Woods", [(11.15, 106.38, 12)], [D63, D68]),
    ("rung_sat", "Rung Sat", [(10.52, 106.88, 15)], [D63, D68]),
    ("may_tao", "May Tao Mountains", [(10.98, 107.55, 18)], [D63, D68]),
    ("phuoc_long", "Phuoc Long Border", [(11.95, 107.00, 18)], [D63, D68]),
    # IV Corps, the Mekong delta
    ("plain_of_reeds", "Plain of Reeds", [(10.75, 105.75, 25), (10.70, 106.05, 18)], [FOUNDING, D63, D68]),
    ("ben_tre", "Ben Tre", [(10.12, 106.35, 14), (9.95, 106.55, 12)], [FOUNDING, D63, D68]),
    ("tra_vinh", "Tra Vinh", [(9.78, 106.40, 12)], [D63, D68]),
    ("ca_mau", "Ca Mau and Nam Can", [(8.75, 105.00, 22)], [FOUNDING, D63, D68]),
    ("chuong_thien", "Chuong Thien", [(9.75, 105.45, 18)], [D63, D68]),
    ("seven_mountains", "Seven Mountains", [(10.48, 104.97, 12)], [D63, D68]),
    # II Corps, the highlands and the central coast
    ("an_lao", "An Lao Valley", [(14.55, 108.85, 14)], [D63, D68]),
    ("kim_son", "Kim Son Valley", [(14.25, 108.88, 10)], [D63, D68]),
    ("chu_pong", "Chu Pong Massif", [(13.55, 107.72, 14)], [D68]),
    ("plei_trap", "Plei Trap Valley", [(14.30, 107.62, 14)], [D68]),
    # I Corps, the northern provinces
    ("do_xa", "Do Xa", [(15.02, 108.32, 18)], [FOUNDING, D63, D68]),
    ("batangan", "Batangan and Son My", [(15.20, 108.85, 12)], [D63, D68]),
    ("song_ve", "Song Ve Valley", [(14.95, 108.68, 12)], [D63, D68]),
    ("que_son", "Que Son Valley", [(15.65, 108.22, 14)], [D63, D68]),
    ("go_noi", "Go Noi Island", [(15.85, 108.22, 8)], [D68]),
    ("a_shau", "A Shau Valley", [(16.20, 107.20, 16)], [D68]),
    ("street_without_joy", "Street Without Joy", [(16.68, 107.32, 12)], [D63, D68]),
    ("ba_long", "Ba Long Valley", [(16.65, 106.92, 10)], [D63]),
    ("hiep_duc", "Hiep Duc", [(15.55, 108.05, 12)], [D63, D68]),
    ("quang_duc", "Quang Duc Border", [(12.25, 107.45, 16)], [D63, D68]),
    ("binh_long", "Binh Long Border", [(11.80, 106.55, 14)], [D68]),
    # the Cambodian border of the highlands, where the trail came out of Laos and Cambodia (Dan, 11 Dec 2026): the hills of
    # Dak To and Ben Het below the tri-border, the border west of Pleiku around Duc Co, and the Darlac border along the Srepok.
    # Listed last, so they take no province from the areas above and are served last when manpower is short.
    ("dak_to", "Dak To Highlands", [(14.66, 107.68, 14)], [D63, D68]),
    ("duc_co", "Duc Co Border", [(13.85, 107.63, 12)], [D63, D68]),
    ("darlac", "Darlac Border", [(12.92, 107.72, 16)], [D63, D68]),
]
POCKET_RADIUS_SCALE = 1.35     # one knob to grow or shrink every base area

# rules that keep the pockets alive
TRAIL = dict(manpower=1500, equipment=300)     # monthly from the North; doubled while North Vietnam is at war with Saigon,
TRAIL_INTERDICTED = 0.5                        # halved for 90 days after each American interdiction campaign
RECRUIT = dict(manpower=1000, cooldown_months=3, max_divisions=90)  # one local battalion per base area every third month
LOCAL_SUPPLIES = dict(pocket_state=3.0, other_rvn_state=1.0, nlf_state=3.0)   # 1 = 0.2 supply, shared by everyone in the state
IDEA_TEXT = {
    "IC_peoples_war": ("People's War",
                       "The Viet Cong live off the villages and the jungle: they need little supply, suffer less when cut off and "
                       "fight hardest on their own ground."),
    "IC_ho_chi_minh_trail": ("Ho Chi Minh Trail",
                             "Men and weapons come down the trail from the North every month, more once North Vietnam is openly at war. "
                             "American bombing of the trail halves the flow for three months."),
}
UNIT_TEXT = {"ic_guerrilla": ("Guerrillas", "Lightly armed fighters who need little supply and are at their best defending jungle, "
                              "marsh and hills, and at their worst in open country.")}
