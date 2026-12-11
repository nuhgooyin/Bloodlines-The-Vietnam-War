"""Data for the war layer: laws, foreign aid, historical mode and the texts of the war's decisions and events.

Design (Dan, December 2026): each bookmark starts as history had it; from then on the war's big choices are decisions
open to the player. With historical mode on, the AI makes the historical choices, so a game watched in observer mode
plays out much as history did. Historical mode is the game's own "Historical Focus" setting; a per-country rule on the
game-rules screen can force a country to historical or free behaviour regardless (and the United States can be set to
hawk or dove). war.py writes the scripts; this file holds the numbers and words.
"""
from scen_data import D54, D63, D68, DATES, RECRUIT

# ------------------------------------------------------------------ laws (conscription, economy) by bookmark
# Trade stays at the game's default (export focus). Recruitable share of the population: volunteer only 1.5 %,
# limited conscription 2.5 %, extensive 5 %, service by requirement 10 %.
LAWS = {
    "VIN": {D54: ("extensive_conscription", "low_economic_mobilisation"), D63: ("extensive_conscription", "partial_economic_mobilisation"),
            D68: ("service_by_requirement", "war_economy")},
    "RVN": {D54: ("limited_conscription", "civilian_economy"), D63: ("extensive_conscription", "low_economic_mobilisation"),
            D68: ("extensive_conscription", "partial_economic_mobilisation")},
    "NLF": {d: ("service_by_requirement", "war_economy") for d in DATES},
    "LAO": {D54: ("volunteer_only", "civilian_economy"), D63: ("limited_conscription", "low_economic_mobilisation"),
            D68: ("extensive_conscription", "low_economic_mobilisation")},
    "PTL": {D54: ("extensive_conscription", "partial_economic_mobilisation"), D63: ("extensive_conscription", "war_economy"),
            D68: ("service_by_requirement", "war_economy")},
    "CAM": {D54: ("volunteer_only", "civilian_economy"), D63: ("volunteer_only", "civilian_economy"), D68: ("limited_conscription", "civilian_economy")},
    "SIA": {D54: ("limited_conscription", "civilian_economy"), D63: ("limited_conscription", "civilian_economy"),
            D68: ("limited_conscription", "low_economic_mobilisation")},
    "PRC": {d: ("limited_conscription", "partial_economic_mobilisation") for d in DATES},
    "USA": {D54: ("limited_conscription", "low_economic_mobilisation"), D63: ("limited_conscription", "low_economic_mobilisation"),
            D68: ("limited_conscription", "partial_economic_mobilisation")},
    "KHR": {d: ("service_by_requirement", "war_economy") for d in DATES},
}
# manpower the Viet Cong start with on top of their own few states: the villages of their base areas
NLF_START_MANPOWER = {D63: 20000, D68: 40000}

# ------------------------------------------------------------------ historical mode
RULE_TAGS = ["USA", "VIN", "RVN", "PRC", "CAM", "LAO", "SIA"]      # countries with their own rule on the game-rules screen
RULE_OF = {"NLF": "VIN", "PTL": "VIN", "KHR": "PRC"}                 # the Viet Cong and Pathet Lao follow Hanoi, the Khmer Rouge Beijing
USA_EXTRA_OPTIONS = ["HAWK", "DOVE"]

# ------------------------------------------------------------------ foreign aid
# Each donor holds a level (0-3) for each recipient in the variable IC_aid_<recipient>. Every month a recipient gets the
# equipment of its level (made by the donor; the donor's own stockpile is not touched, it stands for the whole of its
# industry) and the donor pays the political power. Levels change through decisions; with historical mode on, an AI
# donor follows the schedule below. Amounts per month: infantry, artillery, support, motorized equipment.
AID_PAIRS = [("USA", "RVN"), ("USA", "LAO"), ("USA", "SIA"), ("USA", "CAM"), ("PRC", "VIN")]
AID_AMOUNTS = {
    ("USA", "RVN"): [(400, 20, 20, 0), (1000, 60, 50, 20), (2000, 120, 100, 50)],
    ("USA", "LAO"): [(150, 10, 5, 0), (400, 25, 15, 0), (800, 50, 30, 10)],
    ("USA", "SIA"): [(200, 10, 10, 0), (500, 30, 20, 10), (900, 60, 40, 20)],
    ("USA", "CAM"): [(150, 10, 5, 0), (300, 20, 10, 0), (600, 40, 20, 10)],
    ("PRC", "VIN"): [(600, 30, 20, 0), (1500, 80, 50, 10), (3000, 150, 100, 20)],
}
AID_PP_COST = 2              # political power a month per level and recipient
AID_START = {
    D54: {("USA", "RVN"): 1, ("USA", "LAO"): 1, ("USA", "SIA"): 2, ("USA", "CAM"): 1, ("PRC", "VIN"): 2},
    D63: {("USA", "RVN"): 3, ("USA", "LAO"): 2, ("USA", "SIA"): 2, ("USA", "CAM"): 1, ("PRC", "VIN"): 2},
    D68: {("USA", "RVN"): 3, ("USA", "LAO"): 3, ("USA", "SIA"): 3, ("USA", "CAM"): 0, ("PRC", "VIN"): 3},
}
# historical levels from a date on (the first entry is the start of the 1954 bookmark)
AID_HISTORY = {
    ("USA", "RVN"): [(D54, 1), ("1955.2.12", 2), ("1961.11.15", 3), ("1974.8.1", 2), ("1975.1.1", 1), ("1975.4.10", 0)],
    ("USA", "LAO"): [(D54, 1), ("1955.12.13", 2), ("1964.5.17", 3), ("1973.2.21", 2), ("1974.6.4", 1), ("1975.6.1", 0)],
    ("USA", "SIA"): [(D54, 2), ("1965.1.1", 3), ("1972.1.1", 2)],
    ("USA", "CAM"): [(D54, 1), ("1955.5.16", 2), ("1963.11.20", 0), ("1970.4.22", 2), ("1971.1.1", 3), ("1975.1.1", 1), ("1975.4.12", 0)],
    ("PRC", "VIN"): [(D54, 2), ("1965.4.1", 3)],
}
AID_NAMES = {"RVN": "South Vietnam", "LAO": "Laos", "SIA": "Thailand", "CAM": "Cambodia", "VIN": "North Vietnam"}
AID_IDEA_TEXT = {
    "USA": [("American Aid", "Economic aid and some military equipment from the United States."),
            ("American Military Assistance", "American weapons, vehicles and an advisory group training the army."),
            ("American Advisers", "Full American backing: weapons, aircraft, advisers down to battalion level and money for the army's pay.")],
    "PRC": [("Chinese Aid", "Rifles, ammunition and rice from China."),
            ("Chinese Military Assistance", "Chinese weapons, trucks and advisers."),
            ("China's Full Support", "Everything from rifles to anti-aircraft guns and railway engineers: China is the North's arsenal.")],
}

# ------------------------------------------------------------------ the American build-up: groups loaded by "Send More Troops"
# (historical date, units: name, template, lat, lon). Each group also costs the manpower of its units.
US_BUILDUP = [
    ("1965.7.28", [("1st Infantry Division", "Infantry Division", 11.30, 106.62), ("1st Brigade, 101st Airborne", "Airborne Brigade", 12.25, 109.19),
                   ("ROK Capital Division", "ROK Infantry Division", 13.85, 109.10)]),
    ("1966.3.1", [("4th Infantry Division", "Infantry Division", 13.98, 108.00), ("196th Light Infantry Brigade", "Infantry Brigade", 11.31, 106.10),
                  ("1st Australian Task Force", "Australian Task Force", 10.60, 107.22), ("ROK 2nd Marine Brigade", "ROK Marine Brigade", 15.88, 108.30)]),
    ("1966.9.15", [("9th Infantry Division", "Infantry Division", 10.33, 106.27), ("199th Light Infantry Brigade", "Infantry Brigade", 10.93, 106.88),
                   ("11th Armored Cavalry Regiment", "Armored Cavalry Regiment", 10.93, 107.24), ("ROK 9th Infantry Division", "ROK Infantry Division", 12.55, 109.10)]),
    # the Americal's 196th Brigade and the 101st's 1st Brigade came earlier (1966 and 1965): only the rest come now
    ("1967.9.25", [("11th Light Infantry Brigade", "Infantry Brigade", 15.41, 108.70), ("198th Light Infantry Brigade", "Infantry Brigade", 15.30, 108.80),
                   ("2nd Brigade, 101st Airborne Division", "Airborne Brigade", 10.95, 106.82), ("3rd Brigade, 101st Airborne Division", "Airborne Brigade", 10.95, 106.82)]),
]
# order in which Vietnamization takes the Americans out: every 60 days the American divisions in the first state of this
# list that still has any go home (the 9th Division left the delta first, in July 1969; Saigon is last)
WITHDRAWAL_STATES = ["Dinh Tuong", "Kien Hoa", "Long An", "Vinh Binh", "Kien Phong", "An Giang", "Phong Dinh", "Kien Giang", "Chuong Thien",
                     "Ba Xuyen", "Bac Lieu", "An Xuyen", "U Minh Forest", "Quang Tri", "Binh Duong", "Pleiku", "Kontum", "Pleiku (South)",
                     "Darlac", "Quang Duc", "Tay Ninh", "War Zone C", "Quang Nam", "Da Nang", "Bien Hoa", "Phuoc Long", "Binh Dinh",
                     "Phuoc Tuy", "Quang Ngai", "Thua Thien", "Phu Yen", "Khanh Hoa", "Tuyen Duc", "Ninh Thuan", "Binh Thuan", "Saigon"]
WITHDRAWAL_DAYS = 60
VIETNAMIZATION_GIFT = dict(inf=5000, art=300, sup=200, mot=100)

# ------------------------------------------------------------------ US presidential elections
# year: (event date, Republican (token, name), Democrat (token, name), historical winner "R" or "D")
ELECTIONS = {
    1960: ("1960.11.8", ("USA_richard_nixon", "Richard Nixon"), ("USA_john_f_kennedy", "John F. Kennedy"), "D"),
    1964: ("1964.11.3", ("USA_barry_goldwater", "Barry Goldwater"), ("USA_lyndon_b_johnson", "Lyndon B. Johnson"), "D"),
    1968: ("1968.11.5", ("USA_richard_nixon", "Richard Nixon"), ("USA_hubert_humphrey", "Hubert Humphrey"), "R"),
    1972: ("1972.11.7", ("USA_richard_nixon", "Richard Nixon"), ("USA_george_mcgovern", "George McGovern"), "R"),
}
HAWKS = {"USA_barry_goldwater"}
DOVES = {"USA_george_mcgovern"}
USA_PRESIDENTS = ["USA_dwight_d_eisenhower", "USA_john_f_kennedy", "USA_lyndon_b_johnson", "USA_richard_nixon", "USA_barry_goldwater",
                  "USA_hubert_humphrey", "USA_george_mcgovern", "USA_gerald_ford"]
US_BOMBING_WEARINESS = 0.0015  # war support lost each month while the North is being bombed (on top of the commitment's own)

# ------------------------------------------------------------------ the American commitment (Dan, 11 Dec 2026)
# Dan: giving the United States the factories, navy and air force it had at the time would let a player throw everything in
# at once. So the United States climbs a ladder of five steps (the variable IC_us_commitment, 0-4). Each step up costs
# political power and needs the public behind it; it opens more of America's industry (the step's national spirit, which
# also stands for the factories the island cannot hold), sends a carrier task force and air wings to the Pacific bases,
# raises the ceiling on American units in Indochina and opens the bombing campaigns. Units above the ceiling cost war support
# every month. When war support falls below the step's line, Congress pushes back (an event): accept the cuts (one step down:
# the step's task force goes home and the units above the new ceiling return to the Pacific bases) or defy Congress at a cost
# in political power and stability. Total War is ahistorical. The 1954 and 1963 bookmarks start at Advisers, 1968 at Full
# Commitment with its forces already in place (Dan's choices, 11 Dec 2026). With historical mode on, an AI United States
# climbs and descends at the historical dates and Congress leaves it alone.
#   ceiling     American units allowed outside the Pacific bases (brigades and regiments; the Korean and Australian
#               contingents count, being paid for by Washington). 18 lets the bases' whole 1954 or 1963 force land on
#               committing; 50 holds the 1968 army (39 units in the field, 11 at the bases).
#   escalate    war support the step needs to be taken; pushback: Congress pushes back below this (None: never)
#   weariness   war support lost each month while Americans fight
#   ships       carrier task force sent when the step is reached and recalled when it is left: (carriers, cruisers, destroyers)
#   planes      aircraft sent the first time the step is reached (they stay): fighter, close support, tactical and strategic
#               bombers, of the designs the game's start provides (forces.PLANES)
US_COMMITMENT = [
    dict(key="advisers", name="Advisers", pic="generic_volunteer_expedition_bonus", ceiling=0, escalate=None, pushback=None, weariness=0.001,
         cost=None, mods=dict(industrial_capacity_factory=0.25, industrial_capacity_dockyard=0.5, consumer_goods_factor=0.2),
         ships=(0, 0, 0), planes={},
         desc="Military advisers, aid and the Seventh Fleet offshore, but no American combat troops in Indochina. Most of the factories "
              "of the continental United States, which this map cannot hold, work for the home market."),
    dict(key="limited_war", name="Limited War", pic="usa_war_department", ceiling=18, escalate=None, pushback=None, weariness=0.002,
         cost=50, mods=dict(industrial_capacity_factory=0.75, industrial_capacity_dockyard=1.0, consumer_goods_factor=0.1),
         ships=(1, 1, 4), planes=dict(fighter=50, cas=50),
         desc="American combat troops fight in Vietnam, within limits: the forces at the Pacific bases, a carrier task force and the "
              "bombing of the North. The draft is not expanded and the reserves stay at home."),
    dict(key="escalation", name="Escalation", pic="usa_department_of_defense", ceiling=30, escalate=0.30, pushback=0.20, weariness=0.003,
         cost=50, mods=dict(industrial_capacity_factory=1.25, industrial_capacity_dockyard=1.5),
         ships=(1, 1, 4), planes=dict(fighter=75, cas=50, tac=25),
         desc="The war is America's now: the first waves of the build-up, another carrier task force, more aircraft and more of the "
              "nation's industry working for the war."),
    dict(key="full_commitment", name="Full Commitment", pic="generic_war_preparation", ceiling=50, escalate=0.35, pushback=0.30,
         weariness=0.004, cost=75, mods=dict(industrial_capacity_factory=1.75, industrial_capacity_dockyard=2.0, consumer_goods_factor=-0.1),
         ships=(1, 1, 6), planes=dict(fighter=75, cas=50, tac=50, strat=20),
         desc="Half a million men in Vietnam: the whole build-up, another carrier task force, B-52s, heavier strikes on the North, and "
              "industry working for the war."),
    dict(key="total_war", name="Total War", pic="generic_reserve_divisions", ceiling=80, escalate=0.50, pushback=0.35, weariness=0.010,
         cost=100, mods=dict(industrial_capacity_factory=2.75, industrial_capacity_dockyard=3.0, consumer_goods_factor=-0.25),
         ships=(2, 2, 8), planes=dict(fighter=150, cas=100, tac=75, strat=40),
         desc="Everything short of the bomb: the reserves and the National Guard called up, the economy on a war footing and the "
              "restrictions on the bombing of the North lifted. The public will not bear it for long."),
]
US_COMMITMENT_COOLDOWN = 120        # days between two changes of step (decisions; a pushback event too)
US_OVER_CEILING = (0.0025, 0.05)    # war support lost each month per unit above the ceiling, and at most
US_TOTAL_WAR_SUPPORT = -0.05        # war support taking the Total War step costs (the call-up)
US_PUSHBACK = dict(defy_pp=75, defy_stability=0.05, defy_grace=180, accept_grace=90, accept_war_support=0.03, accept_stability=0.02)
US_SCALE_BACK_SUPPORT = 0.02        # war support a voluntary step down brings
# historical dates of the steps (Commit U.S. Combat Forces is the first; scaling back follows Nixon's withdrawal announcements)
US_COMMITMENT_HIST = {2: "1965.7.28", 3: "1966.6.29"}
US_SCALE_BACK_HIST = [("1970.4.20", 3), ("1971.4.7", 2)]
# the build-up waves (US_BUILDUP) a step allows: waves 1-2 from Escalation, 3-4 from Full Commitment
US_BUILDUP_LEVEL = [2, 2, 3, 3]
# carrier task forces sent at each step: (carrier, cruiser, destroyers); the 1954 designs, which every bookmark has
US_TASK_FORCE_NAMES = {
    1: (["USS Bon Homme Richard"], ["USS Saint Paul"], ["USS Lofberg", "USS John R. Craig", "USS Buck", "USS Bausell"]),
    2: (["USS Oriskany"], ["USS Los Angeles"], ["USS O'Brien", "USS Hollister", "USS Towers", "USS Agerholm"]),
    3: (["USS Constellation"], ["USS Toledo"], ["USS James E. Kyes", "USS Eversole", "USS Southerland", "USS Uhlmann", "USS Bradford",
                                                 "USS Taussig"]),
    4: (["USS Intrepid", "USS Franklin D. Roosevelt"], ["USS Macon", "USS Bremerton"],
        ["USS Walke", "USS Shields", "USS Fechteler", "USS Wiltsie", "USS Theodore E. Chandler", "USS Brush", "USS Ernest G. Small",
         "USS Joseph P. Kennedy Jr."]),
}
US_TASK_FORCE_DESIGNS = ("essex", "baltimore", "fletcher")     # forces.SHIPS keys
# the aircraft a step sends, by the bookmark the game started from (only that bookmark's history makes its designs)
US_PLANE_ROLES = {
    D54: dict(fighter="F-86 Sabre", cas="AD Skyraider", tac="B-26 Invader", strat="B-29 Superfortress"),
    D63: dict(fighter="F-100 Super Sabre", cas="A-1 Skyraider", tac="B-57 Canberra", strat="B-52 Stratofortress"),
    D68: dict(fighter="F-4 Phantom II", cas="A-4 Skyhawk", tac="F-105 Thunderchief", strat="B-52 Stratofortress"),
}
# the National Guard divisions Total War calls up (to the Pacific bases); stood down when the step is left. create_unit ids:
US_GUARD = dict(divisions=["28th Infantry Division", "38th Infantry Division", "47th Infantry Division"], template="Infantry Division",
                first_id=7401)

# ------------------------------------------------------------------ the Anti-communist Forces (the American faction)
# The game puts a created, loaded or teleported unit only in a province held by its owner or an ally: the same faction,
# or overlord and subject (1.20.1, create_unit and teleport_armies). Military access and fighting the same war do not
# count, so without a faction the American build-up never appeared and the troops sent from the Pacific bases went back
# to them (December 2026). The United States forms the faction with South Vietnam when it commits its forces (and at the
# 1968 start); Thailand joins with its volunteers; it is dismantled when the United States leaves the war.
FREE_WORLD = dict(template="IC_faction_template_free_world", name="Anti-communist Forces", manifest="IC_free_world_manifest",
                  manifest_name="Hold the South",
                  manifest_desc="Keep the states of South Vietnam in the hands of the Republic and its allies.",
                  icon="GFX_faction_logo_generic_democratic")
FREE_WORLD_CLOSED = ("LAO", "CAM")   # never invited and never asking (the AI): Laos and Cambodia stay out of the faction

# ------------------------------------------------------------------ South Vietnam's AI army (Dan, 11 Dec 2026)
# Dan's 1963 game: the AI left Saigon empty, and sat on its manpower and rifles without training anything. The AI
# strategies (war.py) ask for a garrison in Saigon and for more units; while that AI is at war, monthly checks back them
# up. Nothing is given away (Dan asked, 11 Dec): a new regiment starts empty (start_strength) and fills up from South
# Vietnam's own manpower pool and stockpile, as a trained unit does.
RVN_ARMY = dict(
    template="ARVN Infantry Regiment",
    saigon_buffer=0.04,           # put_unit_buffers: the share of the army the AI keeps in the Saigon state
    wanted_divisions=100,         # ai_wanted_divisions_factor: +100 % units wanted while at war
    garrison_manpower=5000,       # a regiment is raised in Saigon when no South Vietnamese or American unit is there
    raise_manpower=25000,         # new regiments only from manpower beyond this reserve
    raise_rifles=1000,            # ... and infantry equipment beyond this
    rich_manpower=60000,          # two a month above these
    rich_rifles=3000,
    start_strength=0.01,          # share of manpower and equipment a new regiment starts with (the rest comes from the pool)
    max_units=150,                # no new regiments at or above this many units
)

# ------------------------------------------------------------------ the Pathet Lao's support from Hanoi (monthly)
PTL_SUPPORT = dict(manpower_war=600, equipment_war=200, manpower_peace=200, equipment_peace=50)
SIHANOUK_TRAIL = dict(equipment=300, artillery=20)   # extra each month to the Viet Cong while Cambodia lets supplies through

# ------------------------------------------------------------------ texts
NUMBER_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
CATEGORIES = {
    "IC_vietnam_war_category": ("The War in Vietnam", "The great choices of the war: who fights, who bombs, who negotiates, who goes home."),
    "IC_us_commitment_category": (
        "American Commitment",
        "How far the United States goes in Vietnam. Each step up costs political power and needs the public behind it. It puts more "
        "of America's industry to work for the war, sends a carrier task force and air wings to the Pacific bases and raises the "
        "ceiling on American units in Indochina. Units above the ceiling cost war support every month, and so does the war itself, "
        "more at each step. When war support falls below the line for the current step, Congress pushes back.\\n\\n"
        "Commitment: §Y[IC_us_level_name]§!\\n"
        "American units in Indochina: §Y[?USA.IC_us_in_theatre|0]§! of §Y[?USA.IC_us_ceiling|0]§! allowed[IC_us_ceiling_status]\\n"
        "At the Pacific bases: §Y[?USA.IC_us_at_home|0]§!\\n"
        "[IC_us_pushback_line]"),
    "IC_aid_category": ("Foreign Aid", "How much of your arsenal to give your allies each month. Aid costs political power; cutting it saves that, "
                                       "but your allies will feel it."),
    "IC_saigon_category": ("Saigon Politics", "Sects, coups and reforms: who holds power in the South and how."),
    "IC_laos_category": ("Laos", "The war for Laos: neutrality, the Pathet Lao and the secret war."),
    "IC_cambodia_category": ("Cambodia", "Sihanouk's neutrality, the trail through Cambodia, the Khmer Rouge and Lon Nol."),
    "IC_base_areas_category": ("Viet Cong Base Areas",
                               "The Viet Cong's base areas in the South. While the Viet Cong hold an area's heart, the province at its "
                               f"centre, it raises a Local Force battalion every {NUMBER_WORDS[RECRUIT['cooldown_months']]} months for "
                               f"{RECRUIT['manpower']:,} manpower, as long as they are at war with Saigon and field fewer than "
                               f"{RECRUIT['max_divisions']} units. The icons on the map mark the states that have base areas: hover over "
                               "one to see where each area stands."),
}
RULE_TEXT = {
    "group": ("Vietnam War", ""),
    "DEFAULT": ("Follow the Historical Focus setting", "Historical with Historical Focus on, free with it off."),
    "HISTORICAL": ("Historical", "Makes the historical choices at the historical dates."),
    "DYNAMIC": ("Free", "Weighs every choice against the situation, whatever the Historical Focus setting."),
    "HAWK": ("Hawk", "Escalates early, stays in Vietnam to the end and comes back if Saigon is falling."),
    "DOVE": ("Dove", "Avoids sending ground troops, cuts its losses and leaves early."),
}

# ------------------------------------------------------------------ for the validators
# the base game's laws (s10 knows only the mod's own ideas)
VANILLA_LAWS = {"disarmed_nation", "volunteer_only", "limited_conscription", "extensive_conscription", "service_by_requirement", "all_adults_serve",
                "scraping_the_barrel", "civilian_economy", "low_economic_mobilisation", "partial_economic_mobilisation", "war_economy",
                "tot_economic_mobilisation", "isolation", "closed_economy", "limited_exports", "export_focus", "free_trade"}
# countries whose territory a country's runtime orders of battle may use (troops sent to an ally)
HOSTS = {"USA": {"RVN", "LAO", "SIA"}, "SIA": {"RVN", "LAO"}, "VIN": {"PTL", "LAO", "CAM", "RVN"}, "PRC": {"VIN"}}
# manpower of each battalion, for the cost of runtime orders of battle (base game values; ic_guerrilla is the mod's)
BATTALION_MANPOWER = {"infantry": 1000, "artillery_brigade": 500, "engineer": 300, "recon": 500, "artillery": 300, "field_hospital": 500,
                      "logistics_company": 500, "motorized": 1200, "marine": 1000, "paratrooper": 1000, "cavalry": 1000, "ic_guerrilla": 600}
