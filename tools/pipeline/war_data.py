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
US_WAR_WEARINESS = 0.003      # war support lost each month while American troops fight in Vietnam
US_BOMBING_WEARINESS = 0.0015  # and while the North is being bombed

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
# up. New regiments start part-strength and fill up from the manpower pool and the stockpile, as trained units do.
RVN_ARMY = dict(
    template="ARVN Infantry Regiment",
    saigon_buffer=0.04,           # put_unit_buffers: the share of the army the AI keeps in the Saigon state
    wanted_divisions=100,         # ai_wanted_divisions_factor: +100 % units wanted while at war
    garrison_manpower=5000,       # a regiment is raised in Saigon when no South Vietnamese or American unit is there
    garrison_strength=0.5,        # ... at half strength
    raise_manpower=25000,         # new regiments only from manpower beyond this reserve
    raise_rifles=1000,            # ... and infantry equipment beyond this
    rich_manpower=60000,          # two a month above these
    rich_rifles=3000,
    raise_strength=0.3,           # start at 30 % of manpower and equipment
    max_units=150,                # no new regiments at or above this many units
)

# ------------------------------------------------------------------ the Pathet Lao's support from Hanoi (monthly)
PTL_SUPPORT = dict(manpower_war=600, equipment_war=200, manpower_peace=200, equipment_peace=50)
SIHANOUK_TRAIL = dict(equipment=300, artillery=20)   # extra each month to the Viet Cong while Cambodia lets supplies through

# ------------------------------------------------------------------ texts
NUMBER_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}
CATEGORIES = {
    "IC_vietnam_war_category": ("The War in Vietnam", "The great choices of the war: who fights, who bombs, who negotiates, who goes home."),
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
