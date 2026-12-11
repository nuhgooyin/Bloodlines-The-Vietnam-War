"""Stage 6: the scenario set-up on top of the map: strategic regions, countries, state details,
victory points, bases, straits, supply nodes and railways.

Output cache/scenario.json
"""
import json
import heapq
import collections
import numpy as np
from scipy import ndimage as ndi
from cfg import *

# name: the country's official name, as the game shows it (Dan, 11 Dec 2026); the Pathet Lao keep the name the movement gave
# itself. file: the name of its history and country files, unchanged so that installed copies (with the starting
# technologies retime_tech.py wrote) are updated in place, not duplicated.
TAGS = {
    "VIN": dict(name="Democratic Republic of Vietnam", file="North Vietnam", long="the Democratic Republic of Vietnam", adj="North Vietnamese", ideology="communism", color=(170, 40, 40), capital=(21.03, 105.85), pop=17.0e6, culture="asian"),
    "RVN": dict(name="Republic of Vietnam", file="South Vietnam", long="the Republic of Vietnam", adj="South Vietnamese", ideology="neutrality", color=(226, 190, 40), capital=(10.78, 106.70), pop=14.5e6, culture="asian"),
    "LAO": dict(name="Kingdom of Laos", file="Laos", long="the Kingdom of Laos", adj="Laotian", ideology="neutrality", color=(96, 150, 205), capital=(17.97, 102.60), pop=2.2e6, culture="asian"),
    "PTL": dict(name="Pathet Lao", file="Pathet Lao", long="the Pathet Lao", adj="Pathet Lao", ideology="communism", color=(226, 120, 176), capital=(20.42, 104.05), pop=0.35e6, culture="asian"),
    "CAM": dict(name="Kingdom of Cambodia", file="Cambodia", long="the Kingdom of Cambodia", adj="Cambodian", ideology="neutrality", color=(140, 100, 190), capital=(11.56, 104.92), pop=5.7e6, culture="asian"),
    "SIA": dict(name="Kingdom of Thailand", file="Thailand", long="the Kingdom of Thailand", adj="Thai", ideology="military", color=(80, 165, 110), capital=(13.75, 100.50), pop=27.0e6, culture="asian"),
    "PRC": dict(name="People's Republic of China", file="China", long="the People's Republic of China", adj="Chinese", ideology="communism", color=(200, 90, 80), capital=(23.13, 113.26), pop=75.0e6, culture="asian"),
    "USA": dict(name="United States of America", file="United States", long="the United States of America", adj="American", ideology="democratic", color=(50, 80, 160), capital=None, capital_state_name="U.S. Pacific Bases", pop=3.0e6, culture="western_european"),
    "NLF": dict(name="National Liberation Front", file="Viet Cong", long="the National Liberation Front of South Vietnam", adj="Viet Cong", ideology="communism", color=(150, 30, 90), capital=None, capital_state_name="War Zone C", pop=0, culture="asian"),
    # the Khmer Rouge own nothing on any start date: a decision releases them in Ratanakiri from January 1968
    "KHR": dict(name="Communist Party of Kampuchea", file="Khmer Rouge", long="the Communist Party of Kampuchea", adj="Khmer Rouge", ideology="communism", color=(105, 30, 30), capital=None, capital_state_name="Ratanakiri", pop=0, culture="asian"),
}
# countries that own land in the base geometry (NLF only owns land from 1963 on, through the scenario tables below)
GEO_TAGS = ["VIN", "RVN", "LAO", "PTL", "CAM", "SIA", "PRC", "USA"]
DATES = ["1954.7.22", "1963.10.1", "1968.1.1"]
# owners that differ from the geometry, by scenario date (state names)
OWNER_CHANGES = {
    "1963.10.1": {"NLF": ["War Zone C", "U Minh Forest"],
                  "PTL": ["Xieng Khouang", "Khammouane (East)", "Savannakhet (East)", "Savannakhet (East 2)", "Sekong"]},
    "1968.1.1": {"NLF": ["War Zone C", "U Minh Forest"],
                 "PTL": ["Xieng Khouang", "Khammouane (East)", "Savannakhet (East)", "Savannakhet (East 2)", "Sekong", "Saravane",
                         "Attapeu", "Luang Prabang (East)", "Borikhamxay (East)"]},
}
# whole states occupied at the start (none since v0.3.0: the Viet Cong hold province-level pockets, see BASE_AREAS in
# scen_data.py, set by the on_startup script once the wars exist)
CONTROL = {}

LAND_REGIONS = [
    ("Tonkin", 21.2, 106.0, "north"), ("Northwest Tonkin", 21.9, 103.9, "north"), ("North Vietnamese Panhandle", 18.6, 105.5, "north_coast"),
    ("Northern Annam Coast", 15.9, 108.0, "central_coast"), ("Central Highlands", 13.6, 108.0, "south"), ("Southern Annam Coast", 12.0, 109.0, "central_coast"),
    ("Saigon", 11.1, 106.8, "south"), ("Mekong Delta", 9.9, 105.6, "south"), ("Eastern Cambodia", 12.6, 106.3, "south"),
    ("Western Cambodia", 12.6, 103.6, "south"), ("Southern Laos", 15.3, 106.3, "south"), ("Central Laos", 17.7, 104.6, "north_coast"),
    ("Northern Laos", 20.2, 102.6, "north"), ("Khorat Plateau", 16.0, 103.2, "south"), ("Chao Phraya Basin", 14.8, 100.4, "south"),
    ("Northern Thailand", 18.4, 99.5, "north"), ("Kra Isthmus", 9.3, 99.1, "equatorial"), ("Northern Malaya", 5.9, 101.3, "equatorial"),
    ("Tenasserim", 13.2, 98.7, "south"), ("Lower Burma", 17.6, 96.7, "south"), ("Shan Plateau", 21.4, 98.3, "north"),
    ("Upper Burma", 24.0, 96.9, "north"), ("Western Yunnan", 24.3, 100.0, "highland"), ("Eastern Yunnan", 24.3, 103.3, "highland"),
    ("Western Guangxi", 23.6, 107.2, "north"), ("Eastern Guangxi", 23.6, 110.3, "north"), ("Pearl River", 23.2, 113.1, "north"),
    ("Leizhou and Hainan", 20.0, 110.0, "north_coast"), ("Nanling", 25.4, 112.3, "north"),
    ("U.S. Pacific Bases", US_ISLAND["lat"], LON_LEFT + (W - US_ISLAND["dx"]) / PXDX, "equatorial"),
]
SEA_REGIONS = [
    ("Gulf of Tonkin", 19.6, 107.6, "north_coast", "water_shallow_sea"), ("Gulf of Thailand", 10.3, 101.6, "equatorial", "water_shallow_sea"),
    ("Andaman Sea", 10.5, 96.9, "equatorial", "water_deep_ocean"), ("Gulf of Martaban", 15.3, 96.9, "south", "water_shallow_sea"),
    ("Pearl River Approaches", 20.6, 113.4, "north_coast", "water_shallow_sea"), ("Paracel Waters", 16.3, 111.6, "central_coast", "water_deep_ocean"),
    ("Central Vietnamese Coast", 14.0, 110.4, "central_coast", "water_deep_ocean"), ("South Vietnamese Coast", 9.3, 108.0, "south", "water_shallow_sea"),
    ("Spratly Waters", 9.6, 113.3, "equatorial", "water_deep_ocean"), ("South China Sea Basin", 13.2, 113.8, "central_coast", "water_deep_ocean"),
    ("Malayan East Coast", 6.6, 103.6, "equatorial", "water_shallow_sea"), ("Sunda Shelf", 6.2, 108.6, "equatorial", "water_shallow_sea"),
    ("Strait of Malacca", 6.2, 99.3, "equatorial", "water_shallow_sea"),
]
ISLAND_STATES = ["Crescent Group", "Amphitrite Group"]

# month: (tmin, tmax, no_phenomenon, rain_light, rain_heavy, mud)
CLIMATE = {
    "south": [(21, 32, .90, .08, .02, .0), (22, 33, .92, .06, .02, .0), (24, 34, .88, .09, .03, .0), (25, 35, .75, .18, .07, .1), (25, 34, .50, .30, .20, .4),
              (25, 33, .40, .33, .27, .6), (24, 32, .38, .34, .28, .7), (24, 32, .36, .34, .30, .8), (24, 32, .34, .33, .33, .9), (23, 31, .42, .32, .26, .8),
              (22, 31, .70, .20, .10, .3), (21, 31, .88, .09, .03, .0)],
    "equatorial": [(23, 31, .55, .27, .18, .4), (23, 32, .70, .20, .10, .2), (24, 33, .72, .19, .09, .1), (24, 33, .62, .25, .13, .2), (24, 33, .50, .30, .20, .4),
                   (24, 32, .52, .29, .19, .4), (24, 32, .52, .29, .19, .4), (24, 32, .50, .30, .20, .4), (24, 32, .44, .32, .24, .5), (23, 31, .36, .34, .30, .7),
                   (23, 30, .32, .34, .34, .8), (23, 30, .40, .32, .28, .6)],
    "central_coast": [(19, 26, .62, .26, .12, .3), (20, 27, .74, .19, .07, .1), (22, 29, .84, .12, .04, .0), (24, 31, .86, .10, .04, .0), (25, 33, .80, .14, .06, .0),
                      (26, 34, .82, .13, .05, .0), (26, 34, .82, .13, .05, .0), (25, 34, .76, .16, .08, .1), (24, 31, .46, .28, .26, .6), (23, 29, .30, .32, .38, .9),
                      (21, 27, .34, .32, .34, .9), (19, 25, .50, .30, .20, .5)],
    "north_coast": [(14, 20, .72, .24, .04, .1), (15, 21, .64, .32, .04, .2), (18, 24, .62, .33, .05, .2), (21, 28, .64, .28, .08, .2), (24, 32, .55, .28, .17, .4),
                    (26, 33, .46, .30, .24, .6), (26, 33, .42, .32, .26, .7), (26, 32, .40, .32, .28, .8), (24, 31, .46, .30, .24, .7), (22, 29, .66, .22, .12, .3),
                    (18, 25, .80, .15, .05, .1), (15, 22, .84, .13, .03, .0)],
    "north": [(11, 20, .80, .17, .03, .0), (13, 22, .76, .20, .04, .1), (16, 26, .72, .22, .06, .1), (20, 30, .62, .26, .12, .2), (23, 32, .48, .30, .22, .5),
              (24, 32, .38, .33, .29, .7), (24, 32, .34, .34, .32, .9), (24, 32, .34, .34, .32, .9), (22, 31, .46, .30, .24, .7), (19, 28, .66, .22, .12, .3),
              (15, 25, .82, .14, .04, .0), (11, 21, .86, .12, .02, .0)],
    "highland": [(3, 16, .88, .10, .02, .0), (5, 18, .86, .12, .02, .0), (8, 22, .82, .15, .03, .0), (11, 25, .74, .20, .06, .1), (15, 26, .55, .28, .17, .4),
                 (17, 25, .38, .34, .28, .7), (17, 25, .34, .34, .32, .9), (17, 25, .36, .34, .30, .8), (15, 24, .46, .30, .24, .6), (12, 21, .62, .25, .13, .3),
                 (7, 18, .82, .14, .04, .0), (3, 16, .90, .08, .02, .0)],
}

from hist_data import AIR_BASES, NAVAL_BASES, INDUSTRY, INFRA_MIN, TOWNS_1960, VP_TIERS, ANTI_AIR
import hist_data as HD
import population as POP

# extra victory points not in the populated-places list: name, lat, lon, value (+ the country it must lie in where a border
# is close)
EXTRA_VP = [("Khe Sanh", 16.62, 106.73, 3), ("Dien Bien Phu", 21.39, 103.02, 5), ("Dak To", 14.65, 107.83, 1), ("An Loc", 11.65, 106.60, 2), ("Xuan Loc", 10.93, 107.24, 2),
            ("Quang Tri", 16.75, 107.19, 3), ("Cam Ranh", 11.92, 109.16, 3), ("Tchepone", 16.69, 106.22, 2), ("Long Tieng", 19.11, 102.92, 2), ("Sam Neua", 20.42, 104.05, 10),
            ("Phong Saly", 21.68, 102.10, 3), ("Kontum", 14.35, 108.00, 3), ("Ban Me Thuot", 12.67, 108.04, 5), ("Pleiku", 13.98, 108.00, 5), ("Hue", 16.46, 107.59, 10),
            ("Dong Hoi", 17.48, 106.62, 3), ("Lang Son", 21.85, 106.76, 3, "VIN"), ("Lao Cai", 22.48, 103.97, 3, "VIN"), ("Thai Nguyen", 21.59, 105.84, 3), ("Vung Tau", 10.35, 107.08, 3),
            ("Tay Ninh", 11.31, 106.10, 3, "RVN"), ("Bien Hoa", 10.95, 106.82, 5), ("My Tho", 10.36, 106.36, 3), ("Sattahip", 12.66, 100.90, 3), ("Kompong Som", 10.63, 103.50, 5),
            ("Pattle Island", 16.53, 111.61, 1), ("Woody Island", 16.83, 112.34, 1),
            ("Plain of Jars", 19.45, 103.18, 3), ("Pakse", 15.12, 105.80, 5, "LAO"), ("Savannakhet", 16.57, 104.76, 5, "LAO"), ("Luang Prabang", 19.89, 102.14, 10), ("Thakhek", 17.40, 104.80, 2, "LAO"),
            ("Attopeu", 14.81, 106.83, 1), ("Stung Treng", 13.52, 105.97, 2, "CAM"), ("Kratie", 12.49, 106.02, 2), ("Svay Rieng", 11.09, 105.80, 2, "CAM"), ("Mengzi", 23.37, 103.39, 2),
            ("Pingxiang", 22.10, 106.75, 2, "PRC"), ("Hekou", 22.51, 103.96, 1, "PRC"), ("Yulin", 18.23, 109.53, 3), ("Con Son", 8.68, 106.60, 1)]
VP_OVERRIDE = {"Hanoi": 40, "Saigon": 40, "Bangkok": 40, "Phnom Penh": 30, "Vientiane": 25, "Canton": 35, "Kunming": 20, "Nanning": 15,
               "Haiphong": 20, "Da Nang": 15, "Hue": 10, "Chiang Mai": 10, "Nha Trang": 5, "Can Tho": 5, "Qui Nhon": 5, "Vinh": 5,
               "Nam Dinh": 5, "Thanh Hoa": 3, "Battambang": 5, "Siem Reap": 5, "Nakhon Ratchasima": 5, "Udon Thani": 5, "Ubon Ratchathani": 5, "Zhanjiang": 10, "Haikou": 10,
               "Liuzhou": 10, "Guilin": 10, "Songkhla": 5, "Hat Yai": 5}
# air bases near a border: the country whose side they must be placed on
AIR_TAG = {"Savannakhet": "LAO", "Pakse": "LAO", "Wattay": "LAO", "Luang Prabang": "LAO", "Long Tieng": "LAO", "Sam Neua": "PTL",
           "Nakhon Phanom": "SIA", "Udorn": "SIA", "Ubon": "SIA", "Dien Bien Phu": "VIN", "Kep": "VIN", "Ningming": "PRC", "Mengzi": "PRC",
           "Battambang": "CAM", "Pochentong": "CAM", "Pleiku": "RVN", "Ban Me Thuot": "RVN", "Khe Sanh": "RVN", "Tay Ninh": "RVN",
           "Lai Khe": "RVN", "Dong Ha": "RVN", "Kontum": "RVN", "Siem Reap": "CAM", "Yen Bai": "VIN", "Hoa Lac": "VIN", "Bai Thuong": "VIN",
           "Dong Hoi": "VIN"}
# period spellings for victory points named after Natural Earth places
VP_NAME = {"Play Ku": "Pleiku", "Kon Tum": "Kontum", "Buon Me Thuot": "Ban Me Thuot", "Pakxe": "Pakse", "Louangphrabang": "Luang Prabang",
           "Xam Nua": "Sam Neua", "Phongsali": "Phong Saly", "Attapu": "Attopeu", "Stoeng Treng": "Stung Treng", "Kracheh": "Kratie",
           "Kampong Cham": "Kompong Cham", "Kampong Thum": "Kompong Thom", "Kampong Spoe": "Kompong Speu", "Xaignabouri": "Sayaboury",
           "Saravan": "Saravane", "Ban Houayxay": "Houei Sai", "Louang Namtha": "Nam Tha", "Lao Chi": "Lao Cai", "Hon Quan": "An Loc",
           "Krong Koh Kong": "Koh Kong", "Thu Dau Mot": "Phu Cuong"}

# the off-map US base island stands in for the American war economy in the Pacific
# the island stands for the forces the United States could send to Asia: 20 million people give a draft pool of 500,000 under
# limited conscription (the peacetime draft ran from 1948 to 1973)
# The game allows at most 15 levels of a building and 25 factories (civilian, military, dockyard) in one state; more
# made 1.20.1 crash at game start (the island had 20/24/8). The rest of America's industry is the
# American commitment's national spirits (war.py, war_data.US_COMMITMENT): the island's factories and dockyards produce more.
US_ISLAND_STATE = dict(category="us_offmap", infrastructure=5, air_base=10, manpower=20000000,
                       industry=dict(industrial_complex=10, arms_factory=12, dockyard=3),
                       resources=dict(oil=120, steel=120, aluminium=60, rubber=40, tungsten=30, chromium=30))
RESOURCES = [  # lat, lon, resource, amount
    (11.65, 106.60, "rubber", 8), (11.30, 106.10, "rubber", 5), (10.95, 107.24, "rubber", 6), (12.00, 105.45, "rubber", 9),
    (7.00, 100.47, "rubber", 9), (8.40, 99.96, "rubber", 6), (6.50, 101.28, "rubber", 5), (12.60, 102.10, "rubber", 3),
    (21.59, 105.84, "steel", 6), (22.67, 106.26, "tungsten", 4), (25.00, 102.74, "steel", 8), (23.36, 103.15, "tungsten", 12), (24.31, 109.40, "steel", 6),
    (23.13, 113.26, "steel", 6), (24.70, 113.60, "tungsten", 10), (7.90, 98.35, "tungsten", 5),
    (8.10, 98.90, "tungsten", 3), (19.20, 108.90, "steel", 4),
]   # the game has no tin: the Gejiu and southern Thai tin mines count as tungsten. Malaya and Burma are filler and have none.
# railway chains: level, [(lat, lon), ...]; supply nodes are placed at the waypoints marked True in NODE_POINTS
RAILWAYS = [
    (3, [(21.03, 105.85), (20.94, 106.33), (20.86, 106.68)]),                                             # Hanoi - Haiphong
    (2, [(21.03, 105.85), (21.27, 106.19), (21.85, 106.76), (22.10, 106.75), (22.38, 107.37), (22.82, 108.32)]),   # Hanoi - Lang Son - Pingxiang - Nanning
    (2, [(21.03, 105.85), (21.31, 105.40), (21.71, 104.87), (22.48, 103.97), (23.37, 103.39), (23.71, 103.25), (24.35, 102.54), (25.04, 102.71)]),  # Hanoi - Lao Cai - Kunming
    (1, [(21.03, 105.85), (21.59, 105.84)]),                                                             # Hanoi - Thai Nguyen
    (2, [(21.03, 105.85), (20.42, 106.17), (20.25, 105.97), (19.80, 105.78), (18.67, 105.69)]),          # Hanoi - Nam Dinh - Thanh Hoa - Vinh
    (1, [(16.82, 107.10), (16.46, 107.59), (16.07, 108.21), (15.12, 108.80), (13.77, 109.22), (13.09, 109.30), (12.25, 109.19), (11.57, 108.99), (10.93, 108.10), (10.93, 107.24), (10.95, 106.82), (10.78, 106.70)]),
    (3, [(10.95, 106.82), (10.78, 106.70)]),                                                             # Bien Hoa - Saigon
    (1, [(10.78, 106.70), (10.54, 106.41), (10.36, 106.36)]),                                            # Saigon - My Tho
    (1, [(10.78, 106.70), (11.16, 106.60), (11.65, 106.60), (11.85, 106.59)], {"RVN"}),                  # Saigon - Loc Ninh (Route 13 by the 1960s)
    (1, [(11.57, 108.99), (11.76, 108.60), (11.94, 108.44)]),                                            # Thap Cham - Da Lat
    (1, [(11.56, 104.92), (12.25, 104.67), (12.54, 103.92), (13.10, 103.20), (13.59, 102.97), (13.66, 102.56), (13.69, 102.50)]),   # Phnom Penh - Battambang - Poipet
    (2, [(13.75, 100.50), (13.69, 101.07), (14.05, 101.37), (13.69, 102.50)]),                           # Bangkok - Aranyaprathet
    (3, [(13.75, 100.50), (14.35, 100.57), (14.53, 100.91)]),                                            # Bangkok - Ayutthaya - Saraburi
    (2, [(14.35, 100.57), (15.19, 100.13), (15.70, 100.14), (16.82, 100.26), (17.62, 100.10), (18.29, 99.49), (18.58, 99.01), (18.79, 98.98)]),   # northern line
    (2, [(14.53, 100.91), (14.97, 102.10), (16.43, 102.83), (17.41, 102.79), (17.88, 102.74)]),          # north-eastern line to Nong Khai
    (2, [(14.97, 102.10), (14.99, 103.10), (14.88, 103.49), (15.12, 104.32), (15.23, 104.86)]),          # Korat - Ubon
    (2, [(13.75, 100.50), (13.82, 100.06), (13.54, 99.82), (13.11, 99.94), (12.57, 99.96), (11.81, 99.80), (10.49, 99.18), (9.14, 99.33), (8.16, 99.67), (7.62, 100.07), (7.01, 100.47)]),   # southern line
    (1, [(13.82, 100.06), (14.02, 99.53), (14.24, 99.07)]),                                              # Kanchanaburi branch
    (1, [(8.16, 99.67), (8.43, 99.96)]),                                                                 # Nakhon Si Thammarat branch
    (2, [(25.04, 102.71), (25.49, 103.80), (25.90, 104.10)]),                                            # Kunming - Qujing (towards Guiyang)
    (3, [(22.82, 108.32), (23.10, 109.60), (24.33, 109.41), (25.27, 110.29), (25.95, 111.10)]),          # Nanning - Liuzhou - Guilin (towards Hengyang)
    (2, [(24.33, 109.41), (24.70, 108.08), (25.95, 107.50)]),                                            # Liuzhou - Hechi (towards Guiyang)
    (2, [(23.10, 109.60), (22.63, 110.15), (21.67, 110.28), (21.27, 110.36)]),                           # Litang - Yulin - Zhanjiang
    (3, [(23.13, 113.26), (23.70, 113.05), (24.80, 113.60), (25.80, 113.10)]),                           # Canton - Shaoguan (towards Hengyang)
    (3, [(23.13, 113.26), (23.02, 113.75), (22.58, 114.10)]),                                            # Canton - Shenzhen (Hong Kong border)
    (2, [(7.01, 100.47), (6.66, 100.32)]),                                                               # Hat Yai - Padang Besar
    (1, [(7.01, 100.47), (6.54, 101.28), (6.03, 101.96)]),                                               # Hat Yai - Sungai Kolok
    # off-map junctions: Canton's main line and the Hunan-Guangxi line met at Hengyang (26.9 N), the Kunming and
    # Guizhou-Guangxi lines at Guiyang (26.6 N), both just north of the map; these links along the top edge stand in
    # for them (the Kunming-Guiyang railway opened in 1966, before that a highway: level 1)
    (3, [(25.80, 113.10), (25.88, 112.10), (25.95, 111.10)], {"PRC"}),                                  # Hengyang stand-in
    (1, [(25.90, 104.10), (25.93, 105.80), (25.95, 107.50)], {"PRC"}),                                  # Guiyang stand-in
    # level-1 links standing in for the main roads to hubs with no railway (HOI4 has no roads; a hub needs a rail or
    # river route to its capital)
    (1, [(13.77, 109.22), (13.95, 108.66), (13.98, 108.00)], {"RVN"}),                                  # Route 19: Qui Nhon - An Khe - Pleiku
    (1, [(14.35, 108.00), (13.98, 108.00), (12.67, 108.04)], {"RVN"}),                                  # Route 14: Kontum - Pleiku - Ban Me Thuot
    (1, [(12.49, 109.13), (12.67, 108.04)], {"RVN"}),                                                   # Route 21: Ninh Hoa - Ban Me Thuot
    (1, [(10.36, 106.36), (10.25, 105.97), (10.03, 105.78)], {"RVN"}),                                  # Route 4: My Tho - Vinh Long - Can Tho
    (1, [(21.03, 105.85), (20.81, 105.34), (21.33, 103.91), (21.59, 103.42), (21.39, 103.02)], {"VIN"}),  # Routes 6/41: Hanoi - Son La - Dien Bien Phu
    (1, [(17.97, 102.60), (18.38, 103.66), (17.40, 104.80), (16.57, 104.76), (15.12, 105.80)], {"LAO"}),  # Route 13 south: Vientiane - Pakse
    (1, [(17.97, 102.60), (18.92, 102.45), (19.89, 102.14)], {"LAO"}),                                  # Route 13 north: Vientiane - Luang Prabang
    (1, [(11.56, 104.92), (11.45, 104.52), (10.63, 103.50)], {"CAM"}),                                  # Route 4: Phnom Penh - Kompong Som (1955-59)
]
NODE_POINTS = [(21.03, 105.85), (20.86, 106.68), (18.67, 105.69), (21.85, 106.76), (22.48, 103.97), (19.80, 105.78),
               (10.78, 106.70), (16.07, 108.21), (16.46, 107.59), (13.77, 109.22), (12.25, 109.19), (10.36, 106.36), (11.65, 106.60), (10.93, 108.10),
               (11.56, 104.92), (13.10, 103.20), (13.75, 100.50), (14.97, 102.10), (17.41, 102.79), (15.23, 104.86), (16.82, 100.26), (18.79, 98.98), (10.49, 99.18),
               (7.01, 100.47),
               (25.04, 102.71), (23.37, 103.39), (22.82, 108.32), (24.33, 109.41), (25.27, 110.29), (21.27, 110.36), (23.13, 113.26), (24.80, 113.60), (22.58, 114.10),
               (14.35, 100.57), (9.14, 99.33)]
# supply hubs at ports and road towns (lat, lon, country): fed by sea or by the road links above
PORT_NODES = [(17.97, 102.60, "LAO"), (16.57, 104.76, "LAO"), (15.12, 105.80, "LAO"), (19.89, 102.14, "LAO"), (20.42, 104.05, "PTL"), (10.63, 103.50, "CAM"),
              (10.03, 105.78, "RVN"), (12.67, 108.04, "RVN"), (13.98, 108.00, "RVN"), (20.04, 110.33, "PRC"), (18.23, 109.53, "PRC"), (21.39, 103.02, "VIN"),
              (11.92, 109.16, "RVN"), (12.66, 100.90, "SIA"), (7.88, 98.40, "SIA"), (None, None, "USA")]


def island_coords():
    """(lat, lon) of the US base island's centre and of its west-coast bay (same geometry as stage 1)."""
    cy = (LAT_TOP - US_ISLAND["lat"]) * PXDY
    cx = W - US_ISLAND["dx"]
    lon_c, lat_c = xy2ll(cx, cy)
    lon_b, lat_b = xy2ll(cx - 0.55 * US_ISLAND["rx"] - 6, cy + 0.18 * US_ISLAND["ry"])
    return (float(lat_c), float(lon_c)), (float(lat_b), float(lon_b))


def main():
    (ILAT, ILON), (BLAT, BLON) = island_coords()
    # the off-map island's bases have no coordinates in the tables: put them on the island (levels are per bookmark)
    naval_bases = [(n, BLAT, BLON, l) if la is None else (n, la, lo, l) for n, la, lo, l in NAVAL_BASES]
    air_bases = [(ILAT, ILON, l, nm) if la is None else (la, lo, l, nm) for la, lo, l, nm in AIR_BASES]
    port_nodes = [(ILAT, ILON, t) if la is None else (la, lo, t) for la, lo, t in PORT_NODES]
    Wd = np.load(cpath("world.npz"))
    prov = Wd["prov"]
    wj = json.load(open(cpath("world.json")))
    P = wj["provinces"]
    states = wj["states"]
    places = wj["places"]
    N = len(P)
    types = [None] + [p["type"] for p in P]
    is_land = np.array([False] + [p["type"] == "land" for p in P])
    is_sea = np.array([False] + [p["type"] == "sea" for p in P])
    adj = [None] + [{int(k): v for k, v in p["adj"].items()} for p in P]
    st_by_id = {s["id"]: s for s in states}
    coastal = np.array([False] + [p["coastal"] and p["type"] == "land" for p in P])
    fil_prov = np.array([False] + [p["type"] == "land" and st_by_id[p["state"]]["tag"] == "FIL" for p in P])
    st_by_name = {s["name"]: s for s in states}
    wall_set = set(wj["wall_ids"])

    def prov_at(lat, lon, want="land", coastal_only=False, tag=None, maxr=40):
        x, y = ll2xy(lon, lat)
        x, y = int(round(float(x))), int(round(float(y)))
        x = min(max(x, 0), W - 1)
        y = min(max(y, 0), H - 1)
        def ok(pid):
            p = P[pid - 1]
            if p["type"] != want or pid in wall_set:      # nothing is ever placed on the edge walls
                return False
            if coastal_only and not p["coastal"]:
                return False
            if tag and st_by_id[p["state"]]["tag"] != tag:
                return False
            return True
        pid = int(prov[y, x])
        if ok(pid):
            return pid
        for r in range(1, maxr + 1):
            y0, y1, x0, x1 = max(0, y - r), min(H, y + r + 1), max(0, x - r), min(W, x + r + 1)
            sub = prov[y0:y1, x0:x1]
            ids = np.unique(sub)
            cands = [int(i) for i in ids if ok(int(i))]
            if cands:
                best, bd = None, 1e18
                for c in cands:
                    ys, xs = np.where(sub == c)
                    d = ((ys + y0 - y) ** 2 + (xs + x0 - x) ** 2).min()
                    if d < bd:
                        best, bd = c, d
                return best
        return None

    def tag_at(lat, lon):
        pid = prov_at(lat, lon)
        return st_by_id[P[pid - 1]["state"]]["tag"] if pid else None

    # ---------------- strategic regions ------------------------------------------------------------------
    state_adj = collections.defaultdict(set)
    for p in P:
        if p["type"] != "land":
            continue
        for j in adj[p["id"]]:
            if types[j] == "land" and P[j - 1]["state"] != p["state"]:
                state_adj[p["state"]].add(P[j - 1]["state"])
    seeds = np.array([ll2xy(lo, la) for _, la, lo, _ in LAND_REGIONS], dtype=np.float64).reshape(-1, 2)
    reg_of_state = {}
    for s in states:
        if s["name"] in ISLAND_STATES or s.get("wall"):
            continue                       # island states join a sea region; the edge walls get regions of their own
        d = np.hypot(seeds[:, 0] - s["cx"], seeds[:, 1] - s["cy"])
        reg_of_state[s["id"]] = int(np.argmin(d))
    # connectivity fix: every state must touch its region's main body
    for _ in range(8):
        changed = False
        for r in range(len(LAND_REGIONS)):
            members = [sid for sid, rr in reg_of_state.items() if rr == r]
            if not members:
                continue
            # components
            seen = set()
            comps = []
            for m in members:
                if m in seen:
                    continue
                comp = {m}
                stack = [m]
                while stack:
                    a = stack.pop()
                    for b in state_adj[a]:
                        if b not in comp and reg_of_state.get(b) == r:
                            comp.add(b)
                            stack.append(b)
                seen |= comp
                comps.append(comp)
            if len(comps) <= 1:
                continue
            comps.sort(key=lambda c: -sum(st_by_id[x]["area"] for x in c))
            for comp in comps[1:]:
                for sid in comp:
                    nb = [reg_of_state[b] for b in state_adj[sid] if b in reg_of_state and reg_of_state[b] != r]
                    if nb:
                        reg_of_state[sid] = collections.Counter(nb).most_common(1)[0][0]
                        changed = True
        if not changed:
            break
    # sea regions: grow over the sea-province graph from the province nearest to each seed
    sea_ids = [p["id"] for p in P if p["type"] == "sea"]
    sea_seed = []
    for nm, la, lo, _, _ in SEA_REGIONS:
        sea_seed.append(prov_at(la, lo, want="sea", maxr=200))
    dist = {i: 1e18 for i in sea_ids}
    sreg = {}
    pq = []
    for r, sp in enumerate(sea_seed):
        dist[sp] = 0.0
        sreg[sp] = r
        heapq.heappush(pq, (0.0, sp, r))
    while pq:
        d, i, r = heapq.heappop(pq)
        if d > dist[i] or sreg.get(i) != r:
            continue
        for j in adj[i]:
            if types[j] != "sea":
                continue
            nd = d + np.hypot(P[i - 1]["cx"] - P[j - 1]["cx"], P[i - 1]["cy"] - P[j - 1]["cy"])
            if nd < dist[j]:
                dist[j] = nd
                sreg[j] = r
                heapq.heappush(pq, (nd, j, r))
    unreached = [i for i in sea_ids if i not in sreg]
    assert not unreached, unreached[:10]
    regions = []
    for r, (nm, la, lo, clim) in enumerate(LAND_REGIONS):
        sts = [sid for sid, rr in reg_of_state.items() if rr == r]
        provs = [pid for sid in sts for pid in st_by_id[sid]["provinces"]]
        regions.append(dict(name=nm, climate=clim, states=sts, provinces=provs, naval_terrain=None, kind="land"))
    nland = len(regions)
    for r, (nm, la, lo, clim, nt) in enumerate(SEA_REGIONS):
        provs = [i for i in sea_ids if sreg[i] == r]
        regions.append(dict(name=nm, climate=clim, states=[], provinces=provs, naval_terrain=nt, kind="sea"))
    # island states join the sea region around them
    for s in states:
        if s["name"] in ISLAND_STATES:
            p0 = P[s["provinces"][0] - 1]
            seaneigh = [j for j in adj[p0["id"]] if types[j] == "sea"]
            r = nland + sreg[seaneigh[0]]
            regions[r]["states"].append(s["id"])
            regions[r]["provinces"].extend(s["provinces"])
            reg_of_state[s["id"]] = r
    # lakes: the land region of their neighbours (or of a neighbouring lake that has one), never a sea region.
    # The base game puts no lake in a sea region, and its naval AI takes any province of a sea region as a place for a
    # fleet: a task force in a lake has no sea zone, and 1.20.1 crashed setting a new fleet's home base (December 2026).
    # No lake may touch the sea either (stage 10 checks it): ships sail from the sea into a lake, and the AI formed a fleet
    # of task forces lying in the old wall lakes at the map's east edge, which crashed 1.20.1 and 1.20.2 the same way.
    # The edge walls are impassable land now, in two states of their own (stage 3), and each gets a land region of its
    # own, so that no other region stretches along the map's edge.
    prov_region = {}
    for r, rg in enumerate(regions):
        for pid in rg["provinces"]:
            prov_region[pid] = r
    pending = [p["id"] for p in P if p["type"] == "lake"]
    for _ in range(40):
        rest = []
        for pid in pending:
            nb = [prov_region[j] for j in adj[pid] if j in prov_region and regions[prov_region[j]]["kind"] == "land"]
            if nb:
                r = collections.Counter(nb).most_common(1)[0][0]
                prov_region[pid] = r
                regions[r]["provinces"].append(pid)
            else:
                rest.append(pid)
        if len(rest) == len(pending):
            break
        pending = rest
    assert not pending, f"lakes with no land region next to them: {pending}"
    for s in states:
        if not s.get("wall"):
            continue
        seas = [prov_region[j] for pid in s["provinces"] for j in adj[pid] if j in prov_region and regions[prov_region[j]]["kind"] == "sea"]
        clim = regions[collections.Counter(seas).most_common(1)[0][0]]["climate"] if seas else regions[0]["climate"]
        regions.append(dict(name=s["name"], climate=clim, states=[s["id"]], provinces=list(s["provinces"]), naval_terrain=None, kind="land"))
        for pid in s["provinces"]:
            prov_region[pid] = len(regions) - 1
        reg_of_state[s["id"]] = len(regions) - 1
    regions = [rg for rg in regions if rg["provinces"]]
    for i, rg in enumerate(regions, start=1):
        rg["id"] = i
        xs = [P[p - 1]["cx"] for p in rg["provinces"]]
        ys = [P[p - 1]["cy"] for p in rg["provinces"]]
        rg["cx"], rg["cy"] = float(np.mean(xs)), float(np.mean(ys))
    assert sum(len(rg["provinces"]) for rg in regions) == N
    print("strategic regions:", len(regions), " land:", sum(1 for r in regions if r["kind"] == "land"), " sea:", sum(1 for r in regions if r["kind"] == "sea"))
    for rg in regions:
        print(f"   {rg['id']:2d} {rg['name']:28s} states={len(rg['states']):3d} provinces={len(rg['provinces'])}")

    # ---------------- victory points -----------------------------------------------------------------------
    # every mapped town gets at least 1; towns with a population figure from about 1960 (TOWNS_1960) get the tier of
    # that figure; capitals, bases and political centres are set by hand (VP_OVERRIDE) and battle sites and road towns
    # missing from the place list come from EXTRA_VP. A province keeps the largest value offered for it.
    vps = {}       # prov -> (value, name)
    def put_vp(pid, val, name, prefer=False):
        if pid is None:
            return
        if pid not in vps or val > vps[pid][0] or (prefer and val == vps[pid][0]):
            vps[pid] = (val, name)
    def tier(k):
        return next(v for lim, v in VP_TIERS if k >= lim)
    for pl in places:
        if not pl.get("prov") or fil_prov[pl["prov"]]:
            continue
        nm = pl["name"]
        v = VP_OVERRIDE[nm] if nm in VP_OVERRIDE else tier(TOWNS_1960[nm][0]) if nm in TOWNS_1960 else 1
        put_vp(pl["prov"], v, VP_NAME.get(nm, nm))
    # each town's victory point must lie in the country the town is in (Vietnam split at the Ben Hai, 17.0 N)
    home_of = {"LAO": ("LAO", "PTL"), "KHM": ("CAM",), "THA": ("SIA",), "CHN": ("PRC",)}
    for pl in places:
        if pl.get("prov") and not fil_prov[pl["prov"]]:
            want = (("VIN",) if pl["lat"] > 17.0 else ("RVN",)) if pl["a3"] == "VNM" else home_of.get(pl["a3"], ())
            got = st_by_id[P[pl["prov"] - 1]["state"]]["tag"]
            if got not in want:
                print(f"  WARNING: {pl['name']} ({pl['a3']}) lies in a province of {got}")
    for e in EXTRA_VP:
        nm, la, lo, v = e[:4]
        tg = e[4] if len(e) > 4 else None
        pid = prov_at(la, lo, tag=tg)
        if pid is None or fil_prov[pid]:
            print("  victory point not placed:", nm)
            continue
        put_vp(pid, v, nm, prefer=True)
    for tag, d in TAGS.items():
        if d["capital"] is None:
            s_ = st_by_name[d["capital_state_name"]]
            pid = max(s_["provinces"], key=lambda i: P[i - 1]["area"])
        else:
            pid = prov_at(d["capital"][0], d["capital"][1], tag=tag, maxr=80)
        assert pid, tag
        d["capital_prov"] = pid
        d["capital_state"] = P[pid - 1]["state"]
        cur = vps.get(pid, (0, None))
        nm = cur[1] or st_by_id[d["capital_state"]]["name"]
        put_vp(pid, max(cur[0], 5 if tag in ("NLF", "KHR") else 15), nm)
    print("victory points:", len(vps), " total value:", sum(v for v, _ in vps.values()))

    # ---------------- states: population, category, buildings, resources -------------------------------------
    # population by bookmark from the census tables (hist_data.py, population.py); the Paracels have no settled people
    island_ex = {s["id"] for s in states if s["name"] in ISLAND_STATES}
    ppop, prep = POP.compute(P, prov, states, places, prov_at, exclude_states=island_ex)
    pop_state = collections.defaultdict(lambda: {d: 0.0 for d in DATES})
    for pid, dd in ppop.items():
        for d, v in dd.items():
            pop_state[P[pid - 1]["state"]][d] += v
    for c, r in prep.items():
        print(f"  census {c}: " + ", ".join(f"{d} {v / 1e6:.2f}M" for d, v in r.items()))
    nd = len(DATES)
    names_found = {pl["name"] for pl in places if pl.get("state")}
    missing = [n for n in INDUSTRY if n not in names_found]
    assert not missing, f"industry towns not on the map: {missing}"
    ind_by_state = collections.defaultdict(lambda: [[0, 0, 0] for _ in DATES])     # state -> per bookmark (civ, mil, dock)
    for pl in places:
        if pl["name"] in INDUSTRY and pl.get("state"):
            cur = ind_by_state[pl["state"]]
            ind_by_state[pl["state"]] = [[max(a, b) for a, b in zip(cur[k], INDUSTRY[pl["name"]][k])] for k in range(nd)]
    res_by_state = collections.defaultdict(dict)
    for la, lo, res, amt in RESOURCES:
        pid = prov_at(la, lo)
        if pid and not fil_prov[pid]:
            sid = P[pid - 1]["state"]
            res_by_state[sid][res] = res_by_state[sid].get(res, 0) + amt
    aa_by_state = collections.defaultdict(lambda: [0] * nd)
    missing = [n for n in ANTI_AIR if n not in names_found]
    assert not missing, f"anti-air towns not on the map: {missing}"
    for pl in places:
        if pl["name"] in ANTI_AIR and pl.get("state"):
            aa_by_state[pl["state"]] = [max(a, b) for a, b in zip(aa_by_state[pl["state"]], ANTI_AIR[pl["name"]])]
    air_by_state = collections.defaultdict(lambda: [0] * nd)
    for la, lo, lv, nm in air_bases:
        pid = prov_at(la, lo, tag=AIR_TAG.get(nm))
        if pid is None or fil_prov[pid]:
            print("  air base not placed:", nm)
            continue
        sid = P[pid - 1]["state"]
        air_by_state[sid] = [max(a, b) for a, b in zip(air_by_state[sid], lv)]
    naval = {}       # province -> level per bookmark (0 = no base yet)
    for nm, la, lo, lv in naval_bases:
        pid = prov_at(la, lo, coastal_only=True, tag=tag_at(la, lo), maxr=30)
        if pid is None:
            print("  naval base not placed:", nm)
            continue
        naval[pid] = [max(a, b) for a, b in zip(naval.get(pid, [0] * nd), lv)]
    for d, mins in INFRA_MIN.items():
        bad = [n for n in mins if n not in st_by_name]
        assert not bad, f"INFRA_MIN {d}: unknown states {bad}"
    slots = {"tiny_island": 0, "pastoral": 1, "rural": 2, "town": 4, "large_town": 5, "city": 6, "large_city": 8, "metropolis": 10, "megalopolis": 12}
    order_c = list(slots)
    for s in states:
        tag = s["tag"]
        s["naval"] = {str(pid): lv for pid, lv in naval.items() if P[pid - 1]["state"] == s["id"]}
        s["vps"] = [(pid, v, nm) for pid, (v, nm) in vps.items() if P[pid - 1]["state"] == s["id"]]
        if tag == "FIL":
            s.update(manpower=1, pop={d: 1 for d in DATES}, category="wasteland", infrastructure=0, industry={}, air_base=0, resources={},
                     naval={}, vps=[], impassable=True, dated={})
            continue
        if tag == "USA":
            u = US_ISLAND_STATE
            ind = dict(u["industry"])
            s.update(manpower=u["manpower"], pop={d: u["manpower"] for d in DATES}, category=u["category"], infrastructure=u["infrastructure"],
                     industry=ind, air_base=u["air_base"], resources=dict(u["resources"]), impassable=False,
                     dated={d: dict(infrastructure=u["infrastructure"], air_base=u["air_base"], anti_air_building=0, **ind) for d in DATES})
            continue
        s["impassable"] = False
        s["pop"] = {d: int(max(300, round(pop_state[s["id"]][d], -2))) for d in DATES}
        s["manpower"] = s["pop"][DATES[0]]
        m = max(s["pop"].values())
        tiny = s["area"] < 80
        if tiny:
            cat = "tiny_island"
        else:
            cat = ("pastoral" if m < 6e4 else "rural" if m < 3.5e5 else "town" if m < 9e5 else "large_town" if m < 1.8e6 else "city" if m < 3.2e6
                   else "large_city" if m < 5.5e6 else "metropolis" if m < 9e6 else "megalopolis")
        ind = [list(x) for x in ind_by_state.get(s["id"], [[0, 0, 0] for _ in DATES])]
        for x in ind:
            if not s["coastal"]:
                x[2] = 0
        while max(sum(x) for x in ind) > slots[cat]:
            cat = order_c[order_c.index(cat) + 1]
        s["category"] = cat
        cap = any(TAGS[t]["capital_state"] == s["id"] for t in GEO_TAGS if t != "PTL")   # not the guerrilla capitals
        air = air_by_state.get(s["id"], [0] * nd)
        dated, prev = {}, None
        for k, d in enumerate(DATES):
            dens = s["pop"][d] / max(1, s["area"])
            inf = 1 if tiny else 3 if cap else 2 if (dens > 250 or sum(ind[k]) > 0) else 1
            inf = max(inf, INFRA_MIN.get(d, {}).get(s["name"], 0))
            cur = dict(infrastructure=inf, industrial_complex=ind[k][0], arms_factory=ind[k][1], dockyard=ind[k][2], air_base=air[k],
                       anti_air_building=aa_by_state.get(s["id"], [0] * nd)[k])
            if prev:          # buildings never fall between bookmarks
                cur = {b: max(v, prev[b]) for b, v in cur.items()}
            dated[d] = prev = cur
        s["dated"] = dated
        b0 = dated[DATES[0]]
        s["infrastructure"] = b0["infrastructure"]
        s["industry"] = dict(industrial_complex=b0["industrial_complex"], arms_factory=b0["arms_factory"], dockyard=b0["dockyard"])
        s["air_base"] = b0["air_base"]
        s["resources"] = res_by_state.get(s["id"], {})
        s["region"] = None
    for rg in regions:
        for sid in rg["states"]:
            st_by_id[sid]["region"] = rg["id"]
    assert all(s["region"] for s in states)

    # ---------------- straits ----------------------------------------------------------------------------------
    land_mask = is_land[prov]
    comp, ncomp = ndi.label(land_mask, structure=np.ones((3, 3)))
    csize = ndi.sum(land_mask, comp, index=np.arange(1, ncomp + 1))
    main = 1 + int(np.argmax(csize))
    straits = []
    def add_strait(a, b, name):
        if a is None or b is None or a == b or b in adj[a] or fil_prov[a] or fil_prov[b]:
            return False
        common = [j for j in adj[a] if types[j] == "sea" and j in adj[b]]
        if common:
            through = max(common, key=lambda j: min(adj[a][j], adj[b][j]))
        else:
            # no sea province touches both shores: use the sea next to either shore that lies closest to the midpoint
            mx = 0.5 * (P[a - 1]["cx"] + P[b - 1]["cx"])
            my = 0.5 * (P[a - 1]["cy"] + P[b - 1]["cy"])
            cand = [j for j in list(adj[a]) + list(adj[b]) if types[j] == "sea"]
            if not cand:
                return False
            through = min(cand, key=lambda j: (P[j - 1]["cx"] - mx) ** 2 + (P[j - 1]["cy"] - my) ** 2)
        if any((s["a"], s["b"]) in ((a, b), (b, a)) for s in straits):
            return False
        straits.append(dict(a=a, b=b, through=through, name=name))
        return True
    ok = add_strait(prov_at(20.25, 110.18, coastal_only=True), prov_at(20.03, 110.33, coastal_only=True), "Qiongzhou Strait")
    print("  Qiongzhou Strait:", ok)
    ok = add_strait(prov_at(10.40, 104.05, coastal_only=True), prov_at(10.39, 104.48, coastal_only=True), "Phu Quoc - Ha Tien")
    print("  Phu Quoc strait:", ok)
    d_main = ndi.distance_transform_edt(comp != main, return_indices=True)
    for c in range(1, ncomp + 1):
        if c == main or csize[c - 1] < 150:
            continue
        ys, xs = np.where(comp == c)
        d = d_main[0][ys, xs]
        j = int(np.argmin(d))
        if d[j] > 7.5:
            continue
        a = int(prov[ys[j], xs[j]])
        ty, tx = d_main[1][0][ys[j], xs[j]], d_main[1][1][ys[j], xs[j]]
        b = int(prov[ty, tx])
        nm = f"{st_by_id[P[a - 1]['state']]['name']} strait"
        if add_strait(a, b, nm):
            pass
    print("straits:", [(s["name"], s["a"], s["b"], s["through"]) for s in straits])

    # ---------------- owners and occupation by scenario date -------------------------------------------------------
    for s in states:
        s["owners"] = {d: (None if s["tag"] == "FIL" else s["tag"]) for d in DATES}
        s["controllers"] = {}
    for d, ch in OWNER_CHANGES.items():
        for tag, names in ch.items():
            for nm in names:
                assert nm in st_by_name, f"unknown state {nm}"
                st_by_name[nm]["owners"][d] = tag
    for d, ch in CONTROL.items():
        for tag, names in ch.items():
            for nm in names:
                assert nm in st_by_name, f"unknown state {nm}"
                st_by_name[nm]["controllers"][d] = tag
    for d in DATES:
        cnt = collections.Counter(s["owners"][d] for s in states if s["owners"][d])
        print(f"  {d}: owners {dict(cnt)}; occupied {sum(1 for s in states if d in s['controllers'])}")

    # ---------------- Viet Cong base areas: pockets of provinces inside South Vietnam ---------------------------------
    from scen_data import BASE_AREAS, FOUNDING, LOCAL_SUPPLIES, POCKET_RADIUS_SCALE
    towns = {pid for pid, (v, nm) in vps.items() if v >= 5}
    cand = [p["id"] for p in P if p["type"] == "land" and p.get("state")
            and all(st_by_id[p["state"]]["owners"][d] == "RVN" for d in DATES)
            and p["id"] not in towns and p["id"] not in naval]
    cxy = np.array([[P[i - 1]["cx"], P[i - 1]["cy"]] for i in cand], float)
    pockets, taken = {}, {}
    for key, name, circles, when in BASE_AREAS:
        sel = []
        for la, lo, rkm in circles:
            x, y = [float(v) for v in ll2xy(lo, la)]
            d2 = ((cxy - (x, y)) ** 2).sum(1)
            sel += [cand[k] for k in np.nonzero(d2 <= (rkm * POCKET_RADIUS_SCALE / KM_PER_PX) ** 2)[0]]
        x0, y0 = [float(v) for v in ll2xy(circles[0][1], circles[0][0])]
        d0 = ((cxy - (x0, y0)) ** 2).sum(1)
        heart = next(cand[int(k)] for k in np.argsort(d0) if cand[int(k)] not in taken)   # nearest province not in an earlier pocket
        sel = sorted((set(sel) | {heart}) - set(taken), key=lambda i: (P[i - 1]["cx"] - x0) ** 2 + (P[i - 1]["cy"] - y0) ** 2)
        assert sel[0] == heart
        for i in sel:
            taken[i] = key
        pockets[key] = dict(key=key, name=name, provinces=sel, heart=sel[0], states=sorted({P[i - 1]["state"] for i in sel}), dates=when)
    for d in DATES[1:] + [FOUNDING]:
        act = [pk for pk in pockets.values() if d in pk["dates"]]
        print(f"  base areas {d}: {len(act)} pockets, {sum(len(pk['provinces']) for pk in act)} provinces "
              f"(sizes {sorted(len(pk['provinces']) for pk in act)})")
    pocket_states = {sid for pk in pockets.values() for sid in pk["states"]}
    for s in states:
        if s["owners"][DATES[1]] == "NLF":
            s["local_supplies"] = LOCAL_SUPPLIES["nlf_state"]
        elif s["tag"] == "RVN":
            s["local_supplies"] = LOCAL_SUPPLIES["pocket_state" if s["id"] in pocket_states else "other_rvn_state"]
        else:
            s["local_supplies"] = 0.0

    # ---------------- railways & supply nodes ---------------------------------------------------------------------
    pocket_dates = collections.defaultdict(set)
    for pk in pockets.values():
        for i in pk["provinces"]:
            pocket_dates[i] |= set(pk["dates"])

    def route(a, b, tags=None):
        """Shortest path over adjacent land provinces from a to b; with tags, only through those countries' states,
        avoiding where possible states that change hands and Viet Cong base areas."""
        if a == b:
            return [a]
        dist = {a: 0.0}
        prev = {}
        pq = [(0.0, a)]
        tx, ty = P[b - 1]["cx"], P[b - 1]["cy"]
        while pq:
            d, i = heapq.heappop(pq)
            if i == b:
                break
            if d > dist[i]:
                continue
            for j in adj[i]:
                if types[j] != "land" or fil_prov[j]:
                    continue
                if tags and st_by_id[P[j - 1]["state"]]["tag"] not in tags:
                    continue
                pj = P[j - 1]
                step = np.hypot(P[i - 1]["cx"] - pj["cx"], P[i - 1]["cy"] - pj["cy"])
                step *= {"mountain": 1.9, "hills": 1.35, "jungle": 1.25, "marsh": 1.3}.get(pj["terrain"], 1.0)
                if tags:              # keep clear of base areas and handed-over states where there is a way round
                    bad = sum(1 for d_ in DATES if d_ in pocket_dates.get(j, ()) or st_by_id[pj["state"]]["owners"][d_] not in tags)
                    step *= 1.0 + 12.0 * bad
                nd = d + step
                if nd < dist.get(j, 1e18):
                    dist[j] = nd
                    prev[j] = i
                    heapq.heappush(pq, (nd, j))
        if b not in prev:
            return None
        out = [b]
        while out[-1] != a:
            out.append(prev[out[-1]])
        return out[::-1]

    rails = []
    rail_provs = set()
    for rw in RAILWAYS:
        lvl, chain = rw[:2]
        tags = rw[2] if len(rw) > 2 else None
        one = next(iter(tags)) if tags and len(tags) == 1 else None
        pts = [prov_at(la, lo, tag=one) for la, lo in chain]
        path = []
        ok = True
        for a, b in zip(pts[:-1], pts[1:]):
            seg = route(a, b, tags)
            if seg is None:
                ok = False
                break
            path = path + seg if not path else path + seg[1:]
        if not ok or len(path) < 2:
            print("  railway could not be routed:", chain[0], chain[-1])
            continue
        # where the path doubles back (a branch to a waypoint and back), start a new line at the junction so that every
        # waypoint stays on the network
        seen, cur = set(), []
        for p_ in path:
            if p_ in seen:
                if len(cur) >= 2:
                    rails.append(dict(level=lvl, provinces=cur, tags=sorted(tags) if tags else None))
                cur = [p_]
            else:
                cur.append(p_)
                seen.add(p_)
        if len(cur) >= 2:
            rails.append(dict(level=lvl, provinces=cur, tags=sorted(tags) if tags else None))
        rail_provs |= seen
    # ports off the railway get a link to the nearest railway province of their country, at that line's level: one in
    # the port's own state if there is one within reach (Saigon's port joined the Vung Tau branch, cut by War Zone D,
    # when provinces became denser), otherwise any. Reach: 4 provinces of 25 km (cfg.LIN_DENSITY).
    rail_level = collections.defaultdict(int)
    for r_ in rails:
        for p_ in r_["provinces"]:
            rail_level[p_] = max(rail_level[p_], r_["level"])
    reach_hops = int(np.ceil(4 * LIN_DENSITY))
    for pid in sorted(naval):
        if pid in rail_provs:
            continue
        t_ = st_by_id[P[pid - 1]["state"]]["tag"]
        dist_, prev_, pq_, hit = {pid: 0}, {}, [(0, pid)], None
        own = P[pid - 1]["state"]
        found = []
        while pq_:
            dd, i = heapq.heappop(pq_)
            if i in rail_provs:
                found.append((dd, i))
                if P[i - 1]["state"] == own:
                    break
                continue
            if dd >= reach_hops:
                continue
            for j in adj[i]:
                if types[j] == "land" and st_by_id[P[j - 1]["state"]]["tag"] == t_ and j not in dist_:
                    dist_[j] = dd + 1
                    prev_[j] = i
                    heapq.heappush(pq_, (dd + 1, j))
        if found:
            same = [f_ for f_ in found if P[f_[1] - 1]["state"] == own]
            hit = (same or found)[0][1]
        if hit is None:
            continue
        seg = route(pid, hit, {t_})
        if seg and len(seg) >= 2:
            lv_ = rail_level[hit] if P[hit - 1]["state"] == TAGS[t_].get("capital_state") else min(2, rail_level[hit])
            rails.append(dict(level=lv_, provinces=seg, tags=[t_]))
            rail_provs |= set(seg)
            for p_ in seg:
                rail_level[p_] = max(rail_level[p_], lv_)
            print(f"  port link: {st_by_id[P[pid - 1]['state']]['name']} ({pid}) -> {hit}, {len(seg) - 1} steps, level {lv_}")
    nodes = []
    for la, lo in NODE_POINTS:
        pid = prov_at(la, lo)
        if pid in rail_provs and pid not in nodes:
            nodes.append(pid)
        elif pid not in nodes:
            # snap to the nearest railway province within one 25 km province (cfg.LIN_DENSITY steps)
            ring, seen_n = [pid], {pid}
            for _ in range(int(np.ceil(LIN_DENSITY))):
                ring = [j for i in ring for j in adj[i] if j not in seen_n and types[j] == "land" and not seen_n.add(j)]
                nb = [j for j in ring if j in rail_provs]
                if nb:
                    if nb[0] not in nodes:
                        nodes.append(nb[0])
                    break
            else:
                print("  supply node not on a railway, left out:", la, lo)
    for la, lo, t in port_nodes:
        pid = prov_at(la, lo, coastal_only=True, tag=t, maxr=30)      # a hub at a port goes on the naval base
        if pid not in naval:
            pid = prov_at(la, lo, tag=t)
        if pid is None or fil_prov[pid]:
            print("  supply node not placed:", la, lo, t)
        elif pid not in nodes:
            nodes.append(pid)
    for tag, d in TAGS.items():
        if d["capital_prov"] not in nodes and P[d["capital_prov"] - 1]["area"] > 60:
            nodes.append(d["capital_prov"])
    print("railways:", len(rails), "lines,", len(rail_provs), "provinces; supply nodes:", len(nodes))
    # a country keeps the provinces its roads run through inside states it has lost to an enemy on a start date (the
    # Royal Lao government held the Mekong valley and Route 13 in 1968 although the Pathet Lao held the hills behind)
    corridors = {d: collections.defaultdict(list) for d in DATES}
    for r_ in rails:
        if not r_.get("tags") or len(r_["tags"]) != 1:
            continue
        t_ = r_["tags"][0]
        for d in DATES:
            for p_ in r_["provinces"]:
                o_ = st_by_id[P[p_ - 1]["state"]]["owners"][d]
                if o_ != t_ and p_ not in corridors[d][t_] and d not in pocket_dates.get(p_, ()):
                    corridors[d][t_].append(p_)
    corridors = {d: dict(v) for d, v in corridors.items() if v}
    for d, v in corridors.items():
        for t_, ps in v.items():
            print(f"  {d}: {t_} holds {len(ps)} road provinces in states it does not own: "
                  + ", ".join(f"{p_} ({st_by_id[P[p_ - 1]['state']]['name']})" for p_ in ps))

    json.dump(dict(tags=TAGS, dates=DATES, regions=regions, states=states, straits=straits, railways=rails, supply_nodes=nodes, pockets=pockets,
                   corridors=corridors,
                   naval={str(k): v for k, v in naval.items()}, vps={str(k): v for k, v in vps.items()}, climate=CLIMATE),
              open(cpath("scenario.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
