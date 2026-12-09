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

TAGS = {
    "VIN": dict(name="North Vietnam", long="the Democratic Republic of Vietnam", adj="North Vietnamese", ideology="communism", color=(170, 40, 40), capital=(21.03, 105.85), pop=17.0e6, culture="asian"),
    "RVN": dict(name="South Vietnam", long="the Republic of Vietnam", adj="South Vietnamese", ideology="neutrality", color=(226, 190, 40), capital=(10.78, 106.70), pop=14.5e6, culture="asian"),
    "LAO": dict(name="Laos", long="the Kingdom of Laos", adj="Laotian", ideology="neutrality", color=(96, 150, 205), capital=(17.97, 102.60), pop=2.2e6, culture="asian"),
    "PTL": dict(name="Pathet Lao", long="the Pathet Lao", adj="Pathet Lao", ideology="communism", color=(226, 120, 176), capital=(20.42, 104.05), pop=0.35e6, culture="asian"),
    "CAM": dict(name="Cambodia", long="the Kingdom of Cambodia", adj="Cambodian", ideology="neutrality", color=(140, 100, 190), capital=(11.56, 104.92), pop=5.7e6, culture="asian"),
    "SIA": dict(name="Thailand", long="the Kingdom of Thailand", adj="Thai", ideology="neutrality", color=(80, 165, 110), capital=(13.75, 100.50), pop=27.0e6, culture="asian"),
    "PRC": dict(name="China", long="the People's Republic of China", adj="Chinese", ideology="communism", color=(200, 90, 80), capital=(23.13, 113.26), pop=75.0e6, culture="asian"),
    "USA": dict(name="United States", long="the United States of America", adj="American", ideology="democratic", color=(50, 80, 160), capital=None, capital_state_name="U.S. Pacific Bases", pop=3.0e6, culture="western_european"),
    "NLF": dict(name="Viet Cong", long="the National Liberation Front of South Vietnam", adj="Viet Cong", ideology="communism", color=(150, 30, 90), capital=None, capital_state_name="War Zone C", pop=0, culture="asian"),
    # the Khmer Rouge own nothing on any start date: a decision releases them in Ratanakiri from January 1968
    "KHR": dict(name="Khmer Rouge", long="the Communist Party of Kampuchea", adj="Khmer Rouge", ideology="communism", color=(105, 30, 30), capital=None, capital_state_name="Ratanakiri", pop=0, culture="asian"),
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

# name, lat, lon, level
NAVAL_BASES = [
    ("Haiphong", 20.86, 106.68, 5), ("Vinh", 18.67, 105.69, 1), ("Dong Hoi", 17.48, 106.62, 1), ("Hon Gai", 20.95, 107.08, 2),
    ("Da Nang", 16.08, 108.22, 5), ("Qui Nhon", 13.77, 109.23, 2), ("Nha Trang", 12.25, 109.19, 2), ("Cam Ranh", 11.92, 109.16, 4), ("Vung Tau", 10.35, 107.08, 3),
    ("Saigon", 10.76, 106.75, 6), ("Rach Gia", 10.01, 105.08, 1), ("Phu Quoc", 10.22, 103.96, 1), ("Con Son", 8.68, 106.60, 1),
    ("Kompong Som", 10.63, 103.50, 3), ("Bangkok", 13.60, 100.58, 5), ("Sattahip", 12.66, 100.90, 4), ("Songkhla", 7.20, 100.60, 2), ("Phuket", 7.88, 98.40, 1),
    ("Canton", 23.08, 113.42, 5), ("Zhanjiang", 21.20, 110.40, 4), ("Haikou", 20.04, 110.33, 2), ("Yulin", 18.23, 109.53, 3), ("Beihai", 21.48, 109.10, 2),
    ("Pattle Island", 16.53, 111.61, 1), ("Woody Island", 16.83, 112.34, 1), ("Subic Bay", None, None, 10),
]
# lat, lon, level
AIR_BASES = [
    (21.04, 105.89, 5), (20.82, 106.72, 3), (18.73, 105.67, 2), (21.39, 103.02, 1),
    (10.82, 106.66, 8), (10.97, 106.82, 6), (16.04, 108.20, 8), (13.97, 108.02, 3), (12.23, 109.19, 3), (10.08, 105.71, 2), (16.40, 107.70, 2), (12.67, 108.12, 2), (11.99, 109.22, 3),
    (13.91, 100.61, 6), (14.93, 102.08, 5), (17.39, 102.79, 5), (15.25, 104.87, 4), (17.38, 104.64, 3), (15.28, 100.30, 4), (12.68, 101.01, 4), (18.77, 98.96, 2), (7.19, 100.61, 2),
    (11.55, 104.84, 3), (13.10, 103.20, 1), (17.99, 102.56, 2), (16.56, 104.76, 2), (15.13, 105.78, 1), (19.90, 102.16, 1), (20.42, 104.05, 1),
    (23.18, 113.27, 4), (25.00, 102.74, 4), (22.61, 108.17, 4), (20.02, 110.35, 3), (21.40, 110.20, 3), (23.40, 103.33, 2), (18.30, 109.41, 2), (25.22, 110.04, 2), (24.21, 109.39, 2),
    (None, None, 10),
]
# extra victory points not in the populated-places list: name, lat, lon, value
EXTRA_VP = [("Khe Sanh", 16.62, 106.73, 3), ("Dien Bien Phu", 21.39, 103.02, 5), ("Dak To", 14.65, 107.83, 1), ("An Loc", 11.65, 106.60, 2), ("Xuan Loc", 10.93, 107.24, 2),
            ("Quang Tri", 16.75, 107.19, 3), ("Cam Ranh", 11.92, 109.16, 3), ("Tchepone", 16.69, 106.22, 2), ("Long Tieng", 19.11, 102.92, 2), ("Sam Neua", 20.42, 104.05, 10),
            ("Phong Saly", 21.68, 102.10, 3), ("Kontum", 14.35, 108.00, 3), ("Ban Me Thuot", 12.67, 108.04, 5), ("Pleiku", 13.98, 108.00, 5), ("Hue", 16.46, 107.59, 10),
            ("Dong Hoi", 17.48, 106.62, 3), ("Lang Son", 21.85, 106.76, 3), ("Lao Cai", 22.48, 103.97, 3), ("Thai Nguyen", 21.59, 105.84, 3), ("Vung Tau", 10.35, 107.08, 3),
            ("Tay Ninh", 11.31, 106.10, 3), ("Bien Hoa", 10.95, 106.82, 5), ("My Tho", 10.36, 106.36, 3), ("Sattahip", 12.66, 100.90, 3), ("Kompong Som", 10.63, 103.50, 5),
            ("Pattle Island", 16.53, 111.61, 1), ("Woody Island", 16.83, 112.34, 1),
            ("Plain of Jars", 19.45, 103.18, 3), ("Pakse", 15.12, 105.80, 5), ("Savannakhet", 16.55, 104.75, 5), ("Luang Prabang", 19.89, 102.14, 10), ("Thakhek", 17.40, 104.80, 2),
            ("Attopeu", 14.81, 106.83, 1), ("Stung Treng", 13.52, 105.97, 2), ("Kratie", 12.49, 106.02, 2), ("Svay Rieng", 11.09, 105.80, 2), ("Mengzi", 23.37, 103.39, 2),
            ("Pingxiang", 22.10, 106.75, 2), ("Hekou", 22.51, 103.96, 1), ("Yulin", 18.23, 109.53, 3), ("Con Son", 8.68, 106.60, 1)]
VP_OVERRIDE = {"Hanoi": 40, "Saigon": 40, "Bangkok": 40, "Phnom Penh": 30, "Vientiane": 25, "Canton": 35, "Kunming": 20, "Nanning": 15,
               "Haiphong": 20, "Da Nang": 15, "Hue": 10, "Chiang Mai": 10, "Nha Trang": 5, "Can Tho": 5, "Qui Nhon": 5, "Vinh": 5,
               "Nam Dinh": 5, "Thanh Hoa": 3, "Battambang": 5, "Siem Reap": 5, "Nakhon Ratchasima": 5, "Udon Thani": 5, "Ubon Ratchathani": 5, "Zhanjiang": 10, "Haikou": 10,
               "Liuzhou": 10, "Guilin": 10, "Songkhla": 5, "Hat Yai": 5}

# industry: name of city -> (industrial_complex, arms_factory, dockyard)
INDUSTRY = {"Hanoi": (2, 1, 0), "Haiphong": (1, 0, 1), "Thai Nguyen": (1, 0, 0), "Saigon": (3, 1, 1), "Da Nang": (1, 0, 0), "Bangkok": (4, 2, 1), "Phnom Penh": (1, 0, 0),
            "Vientiane": (1, 0, 0), "Canton": (4, 2, 1), "Kunming": (2, 1, 0), "Nanning": (1, 0, 0),
            "Liuzhou": (1, 1, 0), "Zhanjiang": (0, 0, 1), "Nakhon Ratchasima": (1, 0, 0), "Chiang Mai": (1, 0, 0)}
# the off-map US base island stands in for the American war economy in the Pacific
US_ISLAND_STATE = dict(category="us_offmap", infrastructure=5, air_base=10, manpower=3000000,
                       industry=dict(industrial_complex=20, arms_factory=24, dockyard=8),
                       resources=dict(oil=120, steel=120, aluminium=60, rubber=40, tungsten=30, chromium=30))
RESOURCES = [  # lat, lon, resource, amount
    (11.65, 106.60, "rubber", 8), (11.30, 106.10, "rubber", 5), (10.95, 107.24, "rubber", 6), (12.00, 105.45, "rubber", 9), (6.10, 100.40, "rubber", 12),
    (5.80, 102.20, "rubber", 6), (7.00, 100.47, "rubber", 9), (8.40, 99.96, "rubber", 6), (6.50, 101.28, "rubber", 5), (12.60, 102.10, "rubber", 3),
    (21.59, 105.84, "steel", 6), (22.67, 106.26, "tungsten", 4), (25.00, 102.74, "steel", 8), (23.36, 103.15, "tungsten", 12), (24.31, 109.40, "steel", 6),
    (23.13, 113.26, "steel", 6), (24.70, 113.60, "tungsten", 10), (19.30, 97.10, "tungsten", 8), (14.08, 98.20, "tungsten", 6), (7.90, 98.35, "tungsten", 5),
    (8.10, 98.90, "tungsten", 3), (20.10, 96.20, "oil", 2), (19.20, 108.90, "steel", 4), (16.80, 96.16, "rubber", 2), (4.90, 100.70, "tungsten", 4),
]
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
    (1, [(10.78, 106.70), (11.16, 106.60), (11.65, 106.60), (11.85, 106.59)]),                           # Saigon - Loc Ninh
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
]
NODE_POINTS = [(21.03, 105.85), (20.86, 106.68), (18.67, 105.69), (21.85, 106.76), (22.48, 103.97), (19.80, 105.78),
               (10.78, 106.70), (16.07, 108.21), (16.46, 107.59), (13.77, 109.22), (12.25, 109.19), (10.36, 106.36), (11.65, 106.60), (10.93, 108.10),
               (11.56, 104.92), (13.10, 103.20), (13.75, 100.50), (14.97, 102.10), (17.41, 102.79), (15.23, 104.86), (16.82, 100.26), (18.79, 98.98), (10.49, 99.18),
               (7.01, 100.47),
               (25.04, 102.71), (23.37, 103.39), (22.82, 108.32), (24.33, 109.41), (25.27, 110.29), (21.27, 110.36), (23.13, 113.26), (24.80, 113.60), (22.58, 114.10),
               (14.35, 100.57), (9.14, 99.33)]
# supply hubs away from any railway (ports / river towns): they are fed by their naval base or simply act as local depots
PORT_NODES = [(17.97, 102.60), (16.55, 104.75), (15.12, 105.80), (19.89, 102.14), (20.42, 104.05), (10.63, 103.50), (10.03, 105.78), (12.67, 108.04), (13.98, 108.00),
              (20.04, 110.33), (18.23, 109.53), (21.39, 103.02), (11.92, 109.16), (12.66, 100.90), (7.88, 98.40), (None, None)]


def island_coords():
    """(lat, lon) of the US base island's centre and of its west-coast bay (same geometry as stage 1)."""
    cy = (LAT_TOP - US_ISLAND["lat"]) * PXDY
    cx = W - US_ISLAND["dx"]
    lon_c, lat_c = xy2ll(cx, cy)
    lon_b, lat_b = xy2ll(cx - 0.55 * US_ISLAND["rx"] - 6, cy + 0.18 * US_ISLAND["ry"])
    return (float(lat_c), float(lon_c)), (float(lat_b), float(lon_b))


def main():
    (ILAT, ILON), (BLAT, BLON) = island_coords()
    global NAVAL_BASES, AIR_BASES, PORT_NODES
    NAVAL_BASES = [(n, BLAT, BLON, l) if la is None else (n, la, lo, l) for n, la, lo, l in NAVAL_BASES]
    AIR_BASES = [(ILAT, ILON, l) if la is None else (la, lo, l) for la, lo, l in AIR_BASES]
    PORT_NODES = [(ILAT, ILON) if la is None else (la, lo) for la, lo in PORT_NODES]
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

    def prov_at(lat, lon, want="land", coastal_only=False, tag=None, maxr=40):
        x, y = ll2xy(lon, lat)
        x, y = int(round(float(x))), int(round(float(y)))
        x = min(max(x, 0), W - 1)
        y = min(max(y, 0), H - 1)
        def ok(pid):
            p = P[pid - 1]
            if p["type"] != want:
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
        if s["name"] in ISLAND_STATES:
            continue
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
    # lakes and walls: the region of their land or sea neighbours
    prov_region = {}
    for r, rg in enumerate(regions):
        for pid in rg["provinces"]:
            prov_region[pid] = r
    pending = [p["id"] for p in P if p["type"] == "lake"]
    for _ in range(6):
        rest = []
        for pid in pending:
            nb = [prov_region[j] for j in adj[pid] if j in prov_region]
            if nb:
                r = collections.Counter(nb).most_common(1)[0][0]
                prov_region[pid] = r
                regions[r]["provinces"].append(pid)
            else:
                rest.append(pid)
        pending = rest
        if not pending:
            break
    assert not pending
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
    vps = {}       # prov -> (value, name)
    def put_vp(pid, val, name):
        if pid is None:
            return
        if pid not in vps or val > vps[pid][0]:
            vps[pid] = (val, name)
    for pl in places:
        if not pl.get("prov") or fil_prov[pl["prov"]]:
            continue
        pop = pl["pop"]
        v = 20 if pop >= 3e6 else 10 if pop >= 1e6 else 5 if pop >= 4e5 else 3 if pop >= 1.5e5 else 1 if pop >= 4e4 else 0
        if pl["name"] in VP_OVERRIDE:
            v = VP_OVERRIDE[pl["name"]]
        if v > 0:
            put_vp(pl["prov"], v, pl["name"])
    for nm, la, lo, v in EXTRA_VP:
        pid = prov_at(la, lo)
        if pid and not fil_prov[pid]:
            put_vp(pid, v, nm)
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
    tf = {"plains": 3.0, "urban": 30.0, "jungle": 0.55, "forest": 0.8, "hills": 0.9, "mountain": 0.35, "marsh": 1.2}
    city_w = collections.defaultdict(float)
    for pl in places:
        if pl.get("state"):
            boom = {"Shenzhen": 0.05, "Dongguan": 0.1, "Zhuhai": 0.05, "Zhongshan": 0.2, "Foshan": 0.4, "Huizhou": 0.3, "Jiangmen": 0.4, "Haikou": 0.3, "Sanya": 0.1,
                    "Pattaya": 0.1, "Hat Yai": 0.5, "Bien Hoa": 0.3, "Vung Tau": 0.3, "Can Tho": 0.5, "Nha Trang": 0.5, "Da Nang": 0.5, "Vientiane": 0.5}
            city_w[pl["state"]] += boom.get(pl["name"], 1.0) * min(max(pl["pop"], 1000), 4e6) ** 0.5
    wts = {}
    for s in states:
        w = sum(P[i - 1]["area"] * tf[P[i - 1]["terrain"]] for i in s["provinces"])
        wts[s["id"]] = w + 16.0 * city_w[s["id"]]
    tot_by_tag = collections.defaultdict(float)
    for s in states:
        tot_by_tag[s["tag"]] += wts[s["id"]]
    tot_rvn_nlf = tot_by_tag["RVN"]
    ind_by_state = collections.defaultdict(lambda: [0, 0, 0])
    for pl in places:
        if pl["name"] in INDUSTRY and pl.get("state"):
            a = INDUSTRY[pl["name"]]
            cur = ind_by_state[pl["state"]]
            ind_by_state[pl["state"]] = [max(cur[0], a[0]), max(cur[1], a[1]), max(cur[2], a[2])]
    res_by_state = collections.defaultdict(dict)
    for la, lo, res, amt in RESOURCES:
        pid = prov_at(la, lo)
        if pid and not fil_prov[pid]:
            sid = P[pid - 1]["state"]
            res_by_state[sid][res] = res_by_state[sid].get(res, 0) + amt
    air_by_state = collections.defaultdict(int)
    for la, lo, lvl in AIR_BASES:
        pid = prov_at(la, lo)
        if pid:
            air_by_state[P[pid - 1]["state"]] = max(air_by_state[P[pid - 1]["state"]], lvl)
    naval = {}
    for nm, la, lo, lvl in NAVAL_BASES:
        pid = prov_at(la, lo, coastal_only=True, tag=tag_at(la, lo), maxr=30)
        if pid is None:
            print("  naval base not placed:", nm)
            continue
        naval[pid] = max(naval.get(pid, 0), lvl)
    for s in states:
        tag = s["tag"]
        if tag == "FIL":
            s.update(manpower=1, category="wasteland", infrastructure=0, industry={}, air_base=0, resources={}, naval={}, vps=[], impassable=True)
            continue
        if tag == "USA":
            u = US_ISLAND_STATE
            s.update(manpower=u["manpower"], category=u["category"], infrastructure=u["infrastructure"], industry=dict(u["industry"]),
                     air_base=u["air_base"], resources=dict(u["resources"]), impassable=False,
                     naval={str(pid): lvl for pid, lvl in naval.items() if P[pid - 1]["state"] == s["id"]},
                     vps=[(pid, v, nm) for pid, (v, nm) in vps.items() if P[pid - 1]["state"] == s["id"]])
            continue
        s["impassable"] = False
        mp = TAGS[tag]["pop"] * wts[s["id"]] / tot_by_tag[tag]
        s["manpower"] = int(max(300, round(mp, -2)))
        m = s["manpower"]
        tiny = s["area"] < 80
        if tiny:
            cat = "tiny_island"
        else:
            cat = ("pastoral" if m < 6e4 else "rural" if m < 3.5e5 else "town" if m < 9e5 else "large_town" if m < 1.8e6 else "city" if m < 3.2e6
                   else "large_city" if m < 5.5e6 else "metropolis" if m < 9e6 else "megalopolis")
        ind = ind_by_state.get(s["id"], [0, 0, 0])
        if not s["coastal"]:
            ind[2] = 0
        slots = {"tiny_island": 0, "pastoral": 1, "rural": 2, "town": 4, "large_town": 5, "city": 6, "large_city": 8, "metropolis": 10, "megalopolis": 12}
        order_c = list(slots)
        while sum(ind) > slots[cat]:
            cat = order_c[order_c.index(cat) + 1]
        s["category"] = cat
        cap = any(TAGS[t]["capital_state"] == s["id"] for t in GEO_TAGS)      # not the Viet Cong or Khmer Rouge base areas
        dens = m / max(1, s["area"])
        s["infrastructure"] = 3 if cap else 2 if (dens > 260 or sum(ind) > 0) else 1
        if tiny:
            s["infrastructure"] = 1
        s["industry"] = dict(industrial_complex=ind[0], arms_factory=ind[1], dockyard=ind[2])
        s["air_base"] = air_by_state.get(s["id"], 0)
        s["resources"] = res_by_state.get(s["id"], {})
        s["naval"] = {str(pid): lvl for pid, lvl in naval.items() if P[pid - 1]["state"] == s["id"]}
        s["vps"] = [(pid, v, nm) for pid, (v, nm) in vps.items() if P[pid - 1]["state"] == s["id"]]
        s["region"] = prov_region[s["provinces"][0]] + 1 if False else None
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

    # ---------------- railways & supply nodes ---------------------------------------------------------------------
    def route(a, b):
        """Shortest path over adjacent land provinces from a to b."""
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
                pj = P[j - 1]
                step = np.hypot(P[i - 1]["cx"] - pj["cx"], P[i - 1]["cy"] - pj["cy"])
                step *= {"mountain": 1.9, "hills": 1.35, "jungle": 1.25, "marsh": 1.3}.get(pj["terrain"], 1.0)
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
    for lvl, chain in RAILWAYS:
        pts = [prov_at(la, lo) for la, lo in chain]
        path = []
        ok = True
        for a, b in zip(pts[:-1], pts[1:]):
            seg = route(a, b)
            if seg is None:
                ok = False
                break
            path = path + seg if not path else path + seg[1:]
        if not ok or len(path) < 2:
            print("  railway could not be routed:", chain[0], chain[-1])
            continue
        # drop loops
        clean = []
        for p_ in path:
            if p_ in clean:
                clean = clean[: clean.index(p_) + 1]
            else:
                clean.append(p_)
        if len(clean) < 2:
            continue
        rails.append(dict(level=lvl, provinces=clean))
        rail_provs |= set(clean)
    nodes = []
    for la, lo in NODE_POINTS:
        pid = prov_at(la, lo)
        if pid in rail_provs and pid not in nodes:
            nodes.append(pid)
        elif pid not in nodes:
            # snap to the nearest railway province among neighbours
            nb = [j for j in adj[pid] if j in rail_provs]
            if nb and nb[0] not in nodes:
                nodes.append(nb[0])
    for la, lo in PORT_NODES:
        pid = prov_at(la, lo)
        if pid and pid not in nodes and not fil_prov[pid]:
            nodes.append(pid)
    for tag, d in TAGS.items():
        if d["capital_prov"] not in nodes and P[d["capital_prov"] - 1]["area"] > 60:
            nodes.append(d["capital_prov"])
    print("railways:", len(rails), "lines,", len(rail_provs), "provinces; supply nodes:", len(nodes))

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

    json.dump(dict(tags=TAGS, dates=DATES, regions=regions, states=states, straits=straits, railways=rails, supply_nodes=nodes, pockets=pockets,
                   naval={str(k): v for k, v in naval.items()}, vps={str(k): v for k, v in vps.items()}, climate=CLIMATE),
              open(cpath("scenario.json"), "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
