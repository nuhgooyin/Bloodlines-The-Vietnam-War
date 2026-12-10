"""Period population and building data for the three bookmarks (22 Jul 1954, 1 Oct 1963, 1 Jan 1968).

Every table names its source. Province figures are spread over the game's provinces inside the territory of the
census unit (mapped onto today's admin-1 units, see the *_MAP tables) by area x terrain; towns with a known
population are placed where they are. See s06_scenario.py (population model) and the README.

Sources
  DRV  1 Mar 1960 census by province and towns: Statistisches Bundesamt, Laenderbericht Nord-Korea / Nord-Vietnam 1963
       (p. 68) and Nord-Vietnam 1969 (pp. 12-13); national series 1955-1967 from the same reports.
  RVN  provinces 1967-1970 (provincial reports) and towns 1960/1967-70: Statistisches Bundesamt, Laenderbericht
       Sued-Vietnam 1972 (pp. 12-13); "about 14 million at the end of 1960" (IDE, The Developing Economies 1963).
  LAO  provinces 1962/1965/1969 and national 1960/1965/1968 (Royal Lao Government estimates): Laenderbericht Laos 1971.
  CAM  17 Apr 1962 census and 1971 estimate by province: statoids.com/ukh.html.
  SIA  1960 and 1970 censuses by changwat: statoids.com/uth.html (1960 figures rounded to 1,000).
  PRC  1953, 1964 and 1982 censuses by province (Wikipedia, "1964 Chinese census", "1982 Chinese census"); the shares
       of each province on the map are estimates from 1990 prefecture census figures (citypopulation.de, Yunnan) and
       county positions against the map's 26 N / 114.87 E edges.
  Towns c. 1960: the reports above; populstat.info (Jan Lahmeyer) for Thai municipalities 1960, Cambodian towns 1962,
       Lao towns 1960s, Chinese cities 1953/1958, South Vietnamese towns 1968 (halved where only 1968 is known).
"""

DATES = ["1954.7.22", "1963.10.1", "1968.1.1"]
YEAR = {"1954.7.22": 1954.55, "1963.10.1": 1963.75, "1968.1.1": 1968.0}

# terrain weight for spreading a census unit's rural population over its provinces (urban counts as plains: towns are
# placed separately, so today's cities do not pull people in)
TERRAIN_WEIGHT = {"plains": 3.0, "urban": 3.0, "marsh": 1.2, "hills": 0.9, "forest": 0.8, "jungle": 0.55, "mountain": 0.35}

# =============================================== North Vietnam ======================================================
# 1 March 1960 census (persons)
DRV_1960 = {
    "Hanoi (city)": 643576, "Haiphong (city)": 369248,
    "Bac Ninh": 520787, "Bac Giang": 523352, "Hai Ninh": 144724, "Vinh Phuc": 593183, "Phu Tho": 505672, "Lao Cai": 102497,
    "Yen Bai": 146924, "Hung Yen": 605539, "Hai Duong": 894208, "Kien An": 442875, "Thai Binh": 1164763, "Son Tay": 380563,
    "Hoa Binh": 236041, "Ha Dong": 882537, "Ha Nam": 480039, "Nam Dinh": 1027358, "Ninh Binh": 459875, "Thanh Hoa": 1598261,
    "Nghe An": 1221842, "Ha Tinh": 689349, "Quang Binh": 342569, "Hong Quang": 171428, "Vinh Linh": 65514,
    "Cao Bang": 274069, "Lang Son": 262956, "Bac Kan": 85964, "Thai Nguyen": 290255, "Tuyen Quang": 154206, "Ha Giang": 199229,
    "Thai-Meo Autonomous Region": 437552,
}
DRV_1960_TOTAL = 15916955
# unit -> {today's admin-1: share}; None = the rest, split by area x terrain among the None entries
DRV_MAP = {
    "Hanoi (city)": {"Ha Noi": 1}, "Haiphong (city)": {"Hai Phong": 1}, "Kien An": {"Hai Phong": 1},
    "Bac Ninh": {"Bac Ninh": 0.75, "Ha Noi": 0.25},            # Gia Lam and Dong Anh went to Hanoi in 1961
    "Bac Giang": {"Bac Giang": 1}, "Hai Ninh": {"Quang Ninh": 1}, "Hong Quang": {"Quang Ninh": 1},
    "Vinh Phuc": {"Vinh Phuc": 0.8, "Ha Noi": 0.2}, "Phu Tho": {"Phu Tho": 1}, "Lao Cai": {"Lao Cai": 1}, "Yen Bai": {"Yen Bai": 1},
    "Hung Yen": {"Dong Bang Song Hong": 1}, "Hai Duong": {"Hai Duong": 1}, "Thai Binh": {"Thai Binh": 1},
    "Son Tay": {"Ha Noi": 1}, "Ha Dong": {"Ha Noi": 1}, "Hoa Binh": {"Hoa Binh": 1}, "Ha Nam": {"Ha Nam": 1},
    "Nam Dinh": {"Nam Dinh": 1}, "Ninh Binh": {"Ninh Binh": 1}, "Thanh Hoa": {"Thanh Hoa": 1}, "Nghe An": {"Nghe An": 1},
    "Ha Tinh": {"Ha Tinh": 1}, "Quang Binh": {"Quang Binh": 1}, "Vinh Linh": {"Quang Tri": 1},
    "Cao Bang": {"Cao Bang": 1}, "Lang Son": {"Lang Son": 1}, "Bac Kan": {"Dong Bac": 1}, "Thai Nguyen": {"Thai Nguyen": 1},
    "Tuyen Quang": {"Tuyen Quang": 1}, "Ha Giang": {"Ha Giang": 1},
    # Lai Chau, Son La and Nghia Lo (now western Yen Bai)
    "Thai-Meo Autonomous Region": {"Yen Bai": 0.15, "Lai Chau": None, "Dien Bien": None, "Son La": None},
}
# national population by bookmark. 1954: 1955 average 13.574 M (after the move south of about 0.9 M people in 1954-55),
# taken back to July 1954 and before the exodus. 1963: the 1960 census taken forward to the 1965 official estimate
# (19.0 M). 1968: official estimate 20.1 M (1967 average) plus half a year.
DRV_NATIONAL = {"1954.7.22": 14.0e6, "1963.10.1": 17.93e6, "1968.1.1": 20.4e6}

# =============================================== South Vietnam ======================================================
# (unit, region, km2, 1967, 1968, 1969, 1970) in thousands; None = not printed. Bien Hoa 1970 and Kien Giang 1970 are
# read from the density column (the scan prints 169,1 and 223,0).
RVN_ROWS = [
    ("An Giang", "S", 1903, 496.6, 496.6, 532.5, 572.6), ("An Xuyen", "S", 5029, 235.4, 245.4, 175.5, 176.1),
    ("Ba Xuyen", "S", 2583, 331.7, 360.7, 362.9, 392.6), ("Bac Lieu", "S", 2559, 259.9, 261.4, 242.4, 293.2),
    ("Bien Hoa", "S", 2407, 417.6, 379.0, 434.7, 469.1), ("Binh Duong", "S", 2033, 235.4, 231.9, 236.3, 254.1),
    ("Binh Long", "S", 2343, 71.0, 73.4, 66.6, 71.1), ("Binh Tuy", "S", 3696, 62.2, 63.1, 63.1, 65.7),
    ("Chau Doc", "S", 2075, 484.6, 484.1, 470.7, 556.5), ("Chuong Thien", "S", 2292, 248.7, 151.9, 221.6, 209.8),
    ("Con Son", "S", 67, 2.1, 3.1, 3.1, 3.4), ("Dinh Tuong", "S", 1557, 548.4, None, 534.6, 545.5),
    ("Gia Dinh", "S", 1445, 1117.0, 1095.5, 1158.7, 1262.7), ("Go Cong", "S", 570, 174.1, 173.0, 179.8, 191.3),
    ("Hau Nghia", "S", 1285, 205.3, None, 169.8, 206.0), ("Kien Giang", "S", 5268, 359.8, 368.4, 401.3, 423.0),
    ("Kien Hoa", "S", 2084, 535.4, 530.5, 546.0, 531.9), ("Kien Phong", "S", 2393, 329.9, 324.4, 328.7, 356.8),
    ("Kien Tuong", "S", 2499, 42.6, 39.9, 42.6, 45.2), ("Long An", "S", 1639, 288.1, 333.5, 334.7, 368.5),
    ("Long Khanh", "S", 4464, 149.7, 147.2, 140.3, 156.4), ("Phong Dinh", "S", 1631, 424.6, 426.1, 435.0, 462.1),
    ("Phuoc Long", "S", 5299, 46.1, 46.1, 39.5, 45.8), ("Phuoc Tuy", "S", 2203, 104.5, 103.7, 104.0, 118.0),
    ("Sa Dec", "S", 818, 268.6, 262.0, 274.6, 295.3), ("Tay Ninh", "S", 3925, 307.2, 285.1, 326.1, 364.0),
    ("Vinh Binh", "S", 2263, 404.1, None, 392.1, 401.3), ("Vinh Long", "S", 1705, 491.4, 486.7, 490.7, 525.6),
    ("Saigon", "S", 70, 1698.4, 1681.9, 1706.9, 1761.3), ("Vung Tau", "S", 67, 74.1, 70.3, 79.3, 68.0),
    ("Binh Dinh", "C", 9526, 931.9, 859.4, None, 873.8), ("Binh Thuan", "C", 4241, 278.4, 266.8, 275.7, 268.5),
    ("Khanh Hoa", "C", 6012, 365.5, 372.6, 384.9, 406.5), ("Ninh Thuan", "C", 3431, 159.6, 155.3, 178.0, 192.7),
    ("Phu Yen", "C", 5233, 339.9, 313.8, 305.7, 320.8), ("Quang Nam", "C", 6547, 645.8, None, 562.9, 621.9),
    ("Quang Ngai", "C", 5718, 579.7, 696.3, 588.6, 552.9), ("Quang Tin", "C", 4861, 409.8, 419.6, 345.8, 391.6),
    ("Quang Tri", "C", 4709, 313.7, 309.1, 298.9, 321.2), ("Thua Thien", "C", 4971, 495.4, 496.3, 444.8, 526.5),
    ("Cam Ranh", "C", 354, 59.0, 66.0, 84.3, 102.2), ("Da Nang", "C", 86, 275.9, 334.2, 363.3, 427.8),
    ("Hue", "C", 16, 139.2, 156.5, 170.9, 209.2),
    ("Darlac", "H", 10552, 222.4, 250.5, 201.7, 232.1), ("Kontum", "H", 10181, 104.2, 101.4, 108.9, 106.2),
    ("Lam Dong", "H", 5504, 66.8, None, 72.8, 87.4), ("Phu Bon", "H", 4785, 54.0, 67.8, 54.0, 59.1),
    ("Pleiku", "H", 8444, 192.7, None, 194.9, 186.5), ("Quang Duc", "H", 5958, 30.4, 28.2, 28.7, 31.5),
    ("Tuyen Duc", "H", 4916, 95.6, None, 97.4, 114.3), ("Da Lat", "H", 72, 84.0, None, None, 89.7),
]
# region totals as printed (1967, 1968, 1969, 1970)
RVN_REGION_TOTAL = {"S": (10414.4, 10282.6, 10494.4, 11211.0), "C": (4994.0, 5091.8, 5206.7, 5215.7), "H": (848.0, 884.9, 842.4, 906.7)}
RVN_MAP = {
    "Saigon": {"Ho Chi Minh city": 1}, "Gia Dinh": {"Ho Chi Minh city": 1},
    "Hau Nghia": {"Long An": 0.55, "Ho Chi Minh city": 0.30, "Tay Ninh": 0.15},      # Duc Hoa / Duc Hue, Cu Chi, Trang Bang
    "Bien Hoa": {"Dong Nam Bo": 0.8, "Ho Chi Minh city": 0.1, "Binh Duong": 0.1}, "Long Khanh": {"Dong Nam Bo": 1},
    "Binh Duong": {"Binh Duong": 0.85, "Binh Phuoc": 0.15}, "Tay Ninh": {"Tay Ninh": 1},
    "Binh Long": {"Binh Phuoc": 1}, "Phuoc Long": {"Binh Phuoc": 1},
    "Long An": {"Long An": 1}, "Kien Tuong": {"Long An": 0.7, "Dong Thap": 0.3},
    "Dinh Tuong": {"Tien Giang": 1}, "Go Cong": {"Tien Giang": 1}, "Kien Phong": {"Dong Thap": 1}, "Sa Dec": {"Dong Thap": 0.7, "Vinh Long": 0.3},
    "An Giang": {"An Giang": 1}, "Chau Doc": {"An Giang": 0.85, "Kien Giang": 0.15}, "Kien Giang": {"Kien Giang": 1},
    "Phong Dinh": {"Can Tho": 0.75, "Hau Giang": 0.25}, "Chuong Thien": {"Hau Giang": 1}, "Vinh Long": {"Vinh Long": 1},
    "Vinh Binh": {"Tra Vinh": 1}, "Kien Hoa": {"Ben Tre": 1}, "Ba Xuyen": {"Soc Trang": 1}, "Bac Lieu": {"Bac Lieu": 1},
    "An Xuyen": {"Ca Mau": 1}, "Phuoc Tuy": {"Ba Ria - Vung Tau": 1}, "Vung Tau": {"Ba Ria - Vung Tau": 1}, "Con Son": {"Ba Ria - Vung Tau": 1},
    "Binh Tuy": {"Binh Thuan": 0.8, "Dong Nam Bo": 0.2}, "Binh Thuan": {"Binh Thuan": 1}, "Ninh Thuan": {"Ninh Thuan": 1},
    "Khanh Hoa": {"Khanh Hoa": 1}, "Cam Ranh": {"Khanh Hoa": 1}, "Phu Yen": {"Phu Yen": 1},
    "Binh Dinh": {"Binh Dinh": 0.92, "Gia Lai": 0.08}, "Quang Ngai": {"Quang Ngai": 1}, "Quang Tin": {"Quang Nam": 1},
    "Quang Nam": {"Quang Nam": 0.85, "Da Nang": 0.15}, "Da Nang": {"Da Nang": 1}, "Thua Thien": {"Thua Thien - Hue": 1},
    "Hue": {"Thua Thien - Hue": 1}, "Quang Tri": {"Quang Tri": 1},
    "Kontum": {"Kon Tum": 1}, "Pleiku": {"Gia Lai": 1}, "Phu Bon": {"Gia Lai": 1}, "Darlac": {"Dak Lak": 1}, "Quang Duc": {"Dak Nong": 1},
    "Tuyen Duc": {"Lam Dong": 1}, "Lam Dong": {"Lam Dong": 1}, "Da Lat": {"Lam Dong": 1},
}
# national population. 1954: c. 12 M in 1955 after the arrival of about 0.9 M people from the North. 1963: about 14 M at
# the end of 1960 taken to the 1968 provincial total. 1968: sum of the provinces (30 June 1968).
RVN_NATIONAL = {"1954.7.22": 11.0e6, "1963.10.1": 14.8e6, "1968.1.1": None}
# the autonomous cities grew with the war; their 1954 and 1963 sizes come from the 1960 town figures (Da Nang 104.8k,
# Hue 103.9k, Da Lat 48.8k; Saigon about 1.25-1.4 M), the rest of the country is scaled to the national total
RVN_CITY_BY_DATE = {
    "Saigon": {"1954.7.22": 1.35e6, "1963.10.1": 1.50e6}, "Da Nang": {"1954.7.22": 0.100e6, "1963.10.1": 0.176e6},
    "Hue": {"1954.7.22": 0.100e6, "1963.10.1": 0.120e6}, "Da Lat": {"1954.7.22": 0.045e6, "1963.10.1": 0.060e6},
    "Cam Ranh": {"1954.7.22": 0.010e6, "1963.10.1": 0.020e6}, "Vung Tau": {"1954.7.22": 0.030e6, "1963.10.1": 0.050e6},
}

# =============================================== Laos =============================================================
# Royal Lao Government estimates by province, 1962 (thousands). Luang Prabang's 1962 figure is unreadable in the scan:
# its 1965 figure (372) times Savannakhet's 1962/1965 ratio.
LAOS_1962 = {
    "Savannakhet": 351, "Luang Prabang": 346, "Vientiane": 270, "Thakhek": 199, "Xieng Khouang": 168, "Sayaboury": 163,
    "Sam Neua": 162, "Sedone": 93, "Pakse": 113, "Houakhong": 110, "Phong Saly": 97, "Saravane": 128, "Champassak": 81,
    "Attopeu": 77, "Khong": 52, "Paksane": 39,
}
LAOS_MAP = {
    "Savannakhet": {"Savannakhet": 1}, "Luang Prabang": {"Louangphrabang": 0.7, "Oudomxai": 0.3},
    "Vientiane": {"Vientiane [prefecture]": 0.45, "Vientiane": 0.55}, "Thakhek": {"Khammouan": 0.85, "Bolikhamxai": 0.15},
    "Xieng Khouang": {"Xiangkhoang": 0.85, "Vientiane": 0.15}, "Sayaboury": {"Xaignabouri": 1}, "Sam Neua": {"Houaphan": 1},
    "Sedone": {"Saravan": 0.6, "Champasak": 0.4}, "Pakse": {"Champasak": 1}, "Houakhong": {"Louang Namtha": 0.6, "Bokeo": 0.4},
    "Phong Saly": {"Phongsali": 1}, "Saravane": {"Saravan": 0.75, "Xekong": 0.25}, "Champassak": {"Champasak": 1},
    "Attopeu": {"Attapu": 0.8, "Xekong": 0.2}, "Khong": {"Champasak": 1}, "Paksane": {"Bolikhamxai": 1},
}
# national: 1960 2.337 M, 1965 2.631 M, 1968 2.825 M (mid-year), growth 2.4 % a year
LAOS_NATIONAL = {"1954.7.22": 2.03e6, "1963.10.1": 2.553e6, "1968.1.1": 2.79e6}

# =============================================== Cambodia ==========================================================
# 17 April 1962 census and 1971 estimate (persons)
CAM_1962 = {
    "Battambang": 552588, "Kompong Cham": 819764, "Kompong Chhnang": 272796, "Kompong Speu": 307998, "Kompong Thom": 320849,
    "Kampot": 339917, "Kandal": 709312, "Koh Kong": 38688, "Kratie": 126179, "Kep": 7545, "Sihanoukville": 6578,
    "Mondulkiri": 14325, "Phnom Penh": 403500, "Pursat": 182181, "Prey Veng": 486608, "Ratanakiri": 48359, "Siem Reap": 310305,
    "Stung Treng": 34471, "Svay Rieng": 287831, "Takeo": 467635,
}
CAM_1971 = {
    "Battambang": 671000, "Kompong Cham": 999000, "Kompong Chhnang": 333000, "Kompong Speu": 374000, "Kompong Thom": 390000,
    "Kampot": 414000, "Kandal": 859000, "Koh Kong": 48000, "Kratie": 154000, "Sihanoukville": 8000, "Mondulkiri": 18000,
    "Phnom Penh": 479000, "Pursat": 219000, "Prey Veng": 592000, "Ratanakiri": 60000, "Siem Reap": 380000, "Stung Treng": 42000,
    "Svay Rieng": 352000, "Takeo": 566000,
}
CAM_MAP = {
    "Battambang": {"Batdambang": 0.62, "Banteay Meanchey": 0.33, "Krong Pailin": 0.05},
    "Siem Reap": {"Siemreab": 0.8, "Otdar Mean Chey": 0.12, "Banteay Meanchey": 0.08},
    "Kompong Cham": {"Kampong Cham": 1}, "Kompong Chhnang": {"Kampong Chhnang": 1}, "Kompong Speu": {"Kampong Spoe": 1},
    "Kompong Thom": {"Kampong Thum": 1}, "Kampot": {"Kampot": 0.9, "Krong Preah Sihanouk": 0.1},
    "Kandal": {"Kandal": 0.85, "Phnom Penh": 0.15}, "Koh Kong": {"Kaoh Kong": 1}, "Kratie": {"Kracheh": 1}, "Kep": {"Kep": 1},
    "Sihanoukville": {"Krong Preah Sihanouk": 1}, "Mondulkiri": {"Mondol Kiri": 1}, "Phnom Penh": {"Phnom Penh": 1},
    "Pursat": {"Pouthisat": 1}, "Prey Veng": {"Prey Veng": 1}, "Ratanakiri": {"Rotanokiri": 1},
    "Stung Treng": {"Stoeng Treng": 0.55, "Preah Vihear": 0.45}, "Svay Rieng": {"Svay Rieng": 1}, "Takeo": {"Takev": 1},
}
CAM_CENSUS_YEAR, CAM_EST_YEAR = 1962.29, 1971.5
CAM_1954_GROWTH = 0.0279     # 1950 estimate (4.07 M) to the 1962 census

# =============================================== Thailand ==========================================================
# 25 April 1960 and 1 April 1970 censuses (thousands); "Bangkok" = Phra Nakhon + Thon Buri (merged in 1972)
THA_1960_1970 = {
    "Ang Thong": (198, 217), "Bangkok": (2136, 3051), "Buri Ram": (584, 797), "Chachoengsao": (323, 338), "Chai Nat": (245, 256),
    "Chaiyaphum": (486, 626), "Chanthaburi": (158, 211), "Chiang Mai": (798, 1024), "Chiang Rai": (812, 1086), "Chon Buri": (392, 542),
    "Chumphon": (175, 235), "Kalasin": (427, 573), "Kamphaeng Phet": (173, 333), "Kanchanaburi": (233, 321), "Khon Kaen": (844, 1025),
    "Krabi": (94, 148), "Lampang": (472, 616), "Lamphun": (250, 318), "Loei": (211, 326), "Lop Buri": (336, 433),
    "Mae Hong Son": (81, 104), "Maha Sarakham": (499, 613), "Nakhon Nayok": (154, 161), "Nakhon Pathom": (370, 411),
    "Nakhon Phanom": (436, 561), "Nakhon Ratchasima": (1095, 1547), "Nakhon Sawan": (648, 758), "Nakhon Si Thammarat": (730, 927),
    "Nan": (240, 310), "Narathiwat": (266, 326), "Nong Khai": (257, 442), "Nonthaburi": (196, 254), "Pathum Thani": (190, 233),
    "Pattani": (282, 330), "Phangnga": (93, 135), "Phatthalung": (234, 298), "Phetchabun": (320, 513), "Phetchaburi": (238, 278),
    "Phichit": (389, 440), "Phitsanulok": (352, 492), "Phrae": (299, 365), "Phra Nakhon Si Ayutthaya": (479, 501), "Phuket": (76, 100),
    "Prachin Buri": (335, 421), "Prachuap Khiri Khan": (152, 249), "Ranong": (38, 59), "Ratchaburi": (411, 464), "Rayong": (148, 250),
    "Roi Et": (668, 780), "Sakon Nakhon": (427, 598), "Samut Prakan": (235, 325), "Samut Sakhon": (166, 158), "Samut Songkhram": (162, 159),
    "Saraburi": (304, 342), "Satun": (70, 131), "Sing Buri": (154, 162), "Si Sa Ket": (601, 790), "Songkhla": (500, 621),
    "Sukhothai": (316, 394), "Suphan Buri": (491, 561), "Surat Thani": (325, 434), "Surin": (582, 747), "Tak": (168, 217),
    "Trang": (240, 326), "Trat": (66, 94), "Ubon Ratchathani": (1131, 1480), "Udon Thani": (744, 1118), "Uthai Thani": (146, 177),
    "Uttaradit": (260, 321), "Yala": (149, 199),
}
THA_CENSUS_YEARS = (1960.32, 1970.25)
# changwat split since 1970 -> today's admin-1 (shares by area x terrain); every other changwat maps to its own name
THA_SPLITS = {
    "Bangkok": ["Bangkok Metropolis"], "Ubon Ratchathani": ["Ubon Ratchathani", "Yasothon", "Amnat Charoen"],
    "Nakhon Phanom": ["Nakhon Phanom", "Mukdahan"], "Chiang Rai": ["Chiang Rai", "Phayao"], "Udon Thani": ["Udon Thani", "Nong Bua Lam Phu"],
    "Prachin Buri": ["Prachin Buri", "Sa Kaeo"], "Nong Khai": ["Nong Khai", "Bueng Kan"],
}

# =============================================== China (on the map) ================================================
# census populations (persons) 1953 / 1964 / 1982 and the estimated share of each province on the map
PRC_CENSUS = {   # province: (1953, 1964, 1982, share on the map, admin-1 units)
    # Guangdong's figures include Hainan (a province of its own since 1988): about 7.5 % of the total (9.5 % in 1990,
    # after decades of faster growth), and about 67.5 % on the mainland part of the map (east of 114.87 E lie Chaoshan,
    # Meizhou and Shanwei)
    "Guangdong": (34770059, 42800849, 59299220, 0.675, ["Guangdong"]),
    "Hainan": (34770059, 42800849, 59299220, 0.075, ["Hainan"]),
    "Guangxi": (19560822, 20845017, 36420960, 0.985, ["Guangxi"]),
    "Yunnan": (17472737, 20509525, 32553817, 0.76, ["Yunnan"]),
    "Guizhou": (15037310, 17140521, 28552997, 0.20, ["Guizhou"]),
    "Hunan": (33226954, 37182286, 54008851, 0.09, ["Hunan"]),
    "Jiangxi": (16772865, 21068019, 33184827, 0.06, ["Jiangxi"]),
}
PRC_CENSUS_YEARS = (1953.5, 1964.5, 1982.5)

# =============================================== towns c. 1960 =====================================================
# Natural Earth place name -> (population c. 1960 in thousands, note). Used for victory points and placed as towns in
# the population model. None = no period figure (the place gets the smallest victory point).
TOWNS_1960 = {
    # North Vietnam, 1 March 1960 census (Hanoi and Haiphong with suburbs) and populstat 1960/61
    "Hanoi": (643.6, "1960"), "Haiphong": (369.2, "1960"), "Nam Dinh": (86, "1960"), "Vinh": (44, "1960"), "Hong Gai": (35, "1960"),
    "Cam Pha": (32, "1960"), "Thanh Hoa": (31, "1960"), "Son Tay": (19.2, "1960/61"), "Thai Binh": (14.7, "1960/61"),
    # South Vietnam: 1960 (Laenderbericht) or half the 1968 figure (populstat)
    "Saigon": (1251, "1960/61"), "Da Nang": (104.8, "1960"), "Hue": (103.9, "1960"), "Qui Nhon": (30.9, "1960"), "My Tho": (40.1, "1960"),
    "Nha Trang": (49.2, "1960"), "Can Tho": (49.3, "1960"), "Da Lat": (48.8, "1960"), "Bien Hoa": (37.8, "1960"), "Phan Thiet": (55.2, "1960"),
    "Long Xuyen": (23.3, "1960"), "Truc Giang": (15.6, "1960"), "Play Ku": (7.2, "1960"), "Vinh Long": (30.7, "1960/61"), "Cao Lanh": (16.5, "1960/61"),
    "Buon Me Thuot": (34.4, "1968/2"), "Tuy Hoa": (31.8, "1968/2"), "Kon Tum": (16.8, "1968/2"), "Rach Gia": (33.4, "1968/2"),
    "Ca Mau": (26.2, "1968/2"), "Bac Lieu": (26.9, "1968/2"), "Tay Ninh": (11.5, "1968/2"), "Tan An": (19.1, "1968/2"),
    "Tra Vinh": (24.3, "1968/2"), "Quang Ngai": (7.1, "1968/2"), "Quang Tri": (8.0, "1968/2"), "Phan Rang": (13.1, "1968/2"),
    "Vung Tau": (35.2, "1968/2"), "Soc Trang": (29.5, "1968/2"), "Chau Doc": (18.6, "1968/2"), "Thu Dau Mot": (14.2, "1968/2"),
    # Thailand, municipal areas at the 1960 census (populstat)
    "Bangkok": (1703.3, "1960 Krung Thep + Thon Buri"), "Chiang Mai": (65.6, "1960"), "Nakhon Ratchasima": (41.0, "1960"),
    "Lampang": (36.5, "1960"), "Hat Yai": (35.5, "1960"), "Nakhon Sawan": (34.9, "1960"), "Chon Buri": (32.5, "1960"),
    "Songkhla": (31.0, "1960"), "Phitsanulok": (30.4, "1960"), "Udon Thani": (30.0, "1960"), "Nakhon Pathom": (28.4, "1960"),
    "Phuket": (28.2, "1960"), "Samut Sakhon": (27.8, "1960"), "Ubon Ratchathani": (27.1, "1960"), "Nakhon Si Thammarat": (25.9, "1960"),
    "Phetchaburi": (24.7, "1960"), "Ayutthaya": (24.6, "1960"), "Samut Prakan": (21.8, "1960"), "Lop Buri": (21.2, "1960"),
    "Nong Khai": (21.1, "1960"), "Ratchaburi": (20.4, "1960"), "Surat Thani": (19.7, "1960"), "Khon Kaen": (19.6, "1960"),
    "Chachoengsao": (19.8, "1960"), "Phayao": (18.0, "1960"), "Yala": (18.1, "1960"), "Saraburi": (17.6, "1960"),
    "Narathiwat": (17.5, "1960"), "Trang": (17.2, "1960"), "Pattani": (16.8, "1960"), "Hua Hin": (17.1, "1960"), "Sakhon Nakhon": (16.5, "1960"),
    "Phrae": (16.0, "1960"), "Maha Sarakham": (15.7, "1960"), "Nakhon Phanom": (14.8, "1960"), "Supham Buri": (13.9, "1960"),
    "Surin": (13.9, "1960"), "Nan": (13.8, "1960"), "Prachin Buri": (13.4, "1960"), "Tak": (13.3, "1960"), "Kanchanaburi": (13.0, "1960"),
    "Roi Et": (12.9, "1960"), "Samut Songkhram": (12.8, "1960"), "Buriram": (12.6, "1960"), "Chiang Rai": (11.7, "1960"),
    "Aranyaprathet": (11.1, "1960"), "Kalasin": (11.0, "1960"), "Chanthaburi": (10.8, "1960"), "Lamphun": (10.6, "1960"),
    "Uthai Thani": (10.7, "1960"), "Phatthalung": (10.4, "1960"), "Rayong": (9.7, "1960"), "Yasothon": (9.7, "1960"),
    "Chaiyaphum": (9.6, "1960"), "Sisaket": (9.5, "1960"), "Chumphon": (9.3, "1960"), "Phichit": (9.3, "1960"), "Uttaradit": (9.1, "1960"),
    "Sukhothai": (8.6, "1960"), "Sing Buri": (8.4, "1960"), "Nakhon Nayok": (8.0, "1960"), "Loei": (7.3, "1960"),
    "Kamphaeng Phet": (7.2, "1960"), "Ang Thong": (6.5, "1960"), "Prachuap Khiri Khan": (6.3, "1960"), "Ranong": (6.0, "1960"),
    "Phetchabun": (5.9, "1960"), "Phangnga": (4.8, "1960"), "Chainat": (4.7, "1960"), "Satun": (4.4, "1960"), "Trat": (3.8, "1960"),
    "Krabi": (2.7, "1960"), "Nonthaburi": (18.2, "1964/65"), "Mae Hong Son": (4.0, "1970"),
    # Cambodia, 1962 census (populstat)
    "Phnom Penh": (394.0, "1962"), "Battambang": (38.8, "1962"), "Kampong Cham": (28.5, "1962"), "Pursat": (14.3, "1962"),
    "Kompong Chhnang": (12.8, "1962"), "Kampot": (12.6, "1962"), "Kracheh": (11.9, "1962"), "Takeo": (11.3, "1962"),
    "Svay Rieng": (11.2, "1962"), "Siem Reap": (10.2, "1962"), "Kampong Thum": (9.7, "1962"), "Prey Veng": (8.8, "1962"),
    "Kampong Spoe": (7.5, "1962"), "Stoeng Treng": (3.4, "1962"),
    # Laos (populstat: Vientiane about 100k around 1960, the others 1966)
    "Vientiane": (100, "c.1960"), "Savannakhet": (30, "1966"), "Pakxe": (19, "1966"), "Louangphrabang": (15, "c.1960"),
    # China, 1953 census or 1958 (populstat)
    "Canton": (1598.9, "1953"), "Kunming": (698.9, "1953"), "Nanning": (195.0, "1953"), "Liuzhou": (159.0, "1953"),
    "Guilin": (145.0, "1953"), "Zhanjiang": (166.0, "1953"), "Haikou": (135.0, "1953"), "Foshan": (122.0, "1953"),
    "Wuzhou": (114.0, "1953"), "Shaoguan": (81.7, "1953"), "Jiangmen": (110.0, "1958"), "Gejiu": (180.0, "1958"),
    "Huizhou": (73.0, "1958"), "Zhaoqing": (70.0, "1958"), "Beihai": (80.0, "1950/51"), "Yangjiang": (50.0, "1950/51"),
}
# victory points from the c. 1960 population (thousands), smallest tier first
VP_TIERS = [(300, 15), (120, 10), (60, 5), (25, 3), (0, 1)]

# =============================================== buildings by bookmark ==============================================
# (lat, lon, (1954, 1963, 1968) level, name). Levels never fall between bookmarks.
AIR_BASES = [
    (21.04, 105.89, (4, 4, 6), "Gia Lam / Phuc Yen"), (20.82, 106.72, (3, 3, 3), "Cat Bi / Kien An"), (18.73, 105.67, (1, 1, 2), "Vinh"),
    (21.39, 103.02, (1, 1, 1), "Dien Bien Phu"), (21.39, 106.26, (0, 0, 3), "Kep"),
    (10.82, 106.66, (4, 6, 9), "Tan Son Nhut"), (10.97, 106.82, (2, 4, 8), "Bien Hoa"), (16.04, 108.20, (3, 4, 9), "Da Nang"),
    (13.97, 108.02, (0, 2, 4), "Pleiku"), (12.23, 109.19, (2, 3, 4), "Nha Trang"), (10.08, 105.71, (0, 1, 3), "Binh Thuy"),
    (16.40, 107.70, (1, 1, 3), "Phu Bai"), (12.67, 108.12, (1, 1, 2), "Ban Me Thuot"), (11.99, 109.22, (0, 0, 7), "Cam Ranh Bay"),
    (15.41, 108.70, (0, 0, 4), "Chu Lai"), (11.63, 108.95, (0, 0, 5), "Phan Rang"), (13.04, 109.33, (0, 0, 4), "Tuy Hoa"),
    (13.91, 100.61, (5, 6, 7), "Don Muang"), (14.93, 102.08, (2, 4, 7), "Korat"), (17.39, 102.79, (1, 3, 7), "Udorn"),
    (15.25, 104.87, (1, 2, 7), "Ubon"), (17.38, 104.64, (0, 1, 5), "Nakhon Phanom"), (15.28, 100.30, (1, 4, 7), "Takhli"),
    (12.68, 101.01, (0, 0, 8), "U-Tapao"), (18.77, 98.96, (2, 2, 2), "Chiang Mai"), (7.19, 100.61, (1, 2, 2), "Songkhla"),
    (11.55, 104.84, (2, 3, 3), "Pochentong"), (13.10, 103.20, (1, 1, 1), "Battambang"), (17.99, 102.56, (1, 2, 3), "Wattay"),
    (16.56, 104.76, (1, 2, 2), "Savannakhet"), (15.13, 105.78, (1, 1, 2), "Pakse"), (19.90, 102.16, (1, 1, 2), "Luang Prabang"),
    (20.42, 104.05, (1, 1, 1), "Sam Neua"), (19.11, 102.92, (0, 1, 3), "Long Tieng"),
    (23.18, 113.27, (3, 4, 4), "Canton"), (25.00, 102.74, (3, 4, 4), "Kunming"), (22.61, 108.17, (2, 3, 4), "Nanning"),
    (20.02, 110.35, (2, 3, 3), "Haikou"), (21.40, 110.20, (2, 3, 3), "Zhanjiang"), (23.40, 103.33, (1, 2, 2), "Mengzi"),
    (18.30, 109.41, (1, 2, 2), "Sanya"), (25.22, 110.04, (1, 2, 2), "Guilin"), (24.21, 109.39, (1, 2, 2), "Liuzhou"),
    (22.13, 107.07, (0, 0, 3), "Ningming"),
    # added in 0.4.3: fields in states that had none although they mattered (II and I Corps, the delta, the North's MiG bases)
    (14.00, 109.05, (0, 0, 4), "Phu Cat"), (13.76, 109.22, (1, 1, 2), "Qui Nhon"), (13.95, 108.65, (0, 0, 3), "An Khe"),
    (16.65, 106.73, (0, 1, 2), "Khe Sanh"), (16.82, 107.10, (0, 1, 3), "Dong Ha"), (14.35, 108.00, (1, 1, 2), "Kontum"),
    (11.33, 106.10, (0, 1, 2), "Tay Ninh"), (11.27, 106.62, (0, 0, 2), "Lai Khe"), (10.37, 107.09, (1, 2, 3), "Vung Tau"),
    (9.60, 105.97, (1, 2, 3), "Soc Trang"), (15.12, 108.80, (1, 1, 2), "Quang Ngai"),
    (19.90, 105.38, (0, 1, 2), "Bai Thuong"), (21.70, 104.88, (0, 0, 2), "Yen Bai"), (21.07, 105.52, (0, 0, 2), "Hoa Lac"),
    (17.52, 106.59, (1, 1, 1), "Dong Hoi"), (13.41, 103.81, (1, 1, 1), "Siem Reap"),
    (None, None, (10, 10, 10), "U.S. Pacific Bases"),
]
# (name, lat, lon, (1954, 1963, 1968) level)
NAVAL_BASES = [
    ("Haiphong", 20.86, 106.68, (5, 5, 5)), ("Vinh", 18.67, 105.69, (1, 1, 1)), ("Dong Hoi", 17.48, 106.62, (1, 1, 1)), ("Hon Gai", 20.95, 107.08, (2, 2, 2)),
    ("Da Nang", 16.08, 108.22, (3, 3, 6)), ("Qui Nhon", 13.77, 109.23, (1, 2, 4)), ("Nha Trang", 12.25, 109.19, (2, 2, 2)), ("Cam Ranh", 11.92, 109.16, (1, 1, 6)),
    ("Vung Tau", 10.35, 107.08, (2, 3, 4)), ("Saigon", 10.76, 106.75, (5, 5, 7)), ("Rach Gia", 10.01, 105.08, (1, 1, 1)), ("Phu Quoc", 10.22, 103.96, (1, 1, 1)),
    ("Con Son", 8.68, 106.60, (1, 1, 1)),
    ("Kompong Som", 10.63, 103.50, (0, 3, 3)), ("Bangkok", 13.60, 100.58, (5, 5, 5)), ("Sattahip", 12.66, 100.90, (2, 3, 5)), ("Songkhla", 7.20, 100.60, (2, 2, 2)),
    ("Phuket", 7.88, 98.40, (1, 1, 1)),
    ("Canton", 23.08, 113.42, (5, 5, 5)), ("Zhanjiang", 21.20, 110.40, (3, 4, 4)), ("Haikou", 20.04, 110.33, (2, 2, 2)), ("Yulin", 18.23, 109.53, (3, 3, 3)),
    ("Beihai", 21.48, 109.10, (2, 2, 2)), ("Pattle Island", 16.53, 111.61, (1, 1, 1)), ("Woody Island", 16.83, 112.34, (1, 1, 1)),
    # the Marines' supply ports in northern I Corps, built from 1967
    ("Cua Viet", 16.90, 107.18, (0, 0, 2)), ("Tan My", 16.55, 107.63, (0, 0, 2)),
    ("Subic Bay", None, None, (10, 10, 10)),
]
# town -> ((civilian, military, dockyard) in 1954, 1963, 1968)
INDUSTRY = {
    "Hanoi": ((1, 0, 0), (2, 1, 0), (2, 1, 0)), "Haiphong": ((1, 0, 1), (1, 0, 1), (1, 0, 1)), "Nam Dinh": ((1, 0, 0), (1, 0, 0), (1, 0, 0)),
    "Thai Nguyen": ((0, 0, 0), (1, 0, 0), (1, 0, 0)), "Viet Tri": ((0, 0, 0), (1, 0, 0), (1, 0, 0)),
    "Saigon": ((2, 1, 1), (3, 1, 1), (3, 1, 1)), "Bien Hoa": ((0, 0, 0), (0, 0, 0), (1, 0, 0)), "Da Nang": ((0, 0, 0), (0, 0, 0), (1, 0, 0)),
    "Bangkok": ((3, 1, 1), (4, 2, 1), (5, 2, 1)), "Nakhon Ratchasima": ((0, 0, 0), (1, 0, 0), (1, 0, 0)), "Chiang Mai": ((0, 0, 0), (1, 0, 0), (1, 0, 0)),
    "Phnom Penh": ((1, 0, 0), (1, 0, 0), (1, 0, 0)), "Vientiane": ((0, 0, 0), (1, 0, 0), (1, 0, 0)),
    # south China, raised in 0.4.3 to at least the base game's 1936 level for the same ground (9 civilian, 4 military), then
    # the first five-year plans (Liuzhou steel 1958, Gejiu tin, the Maoming refinery) and the Third Front (1964-)
    "Canton": ((4, 2, 1), (5, 2, 1), (6, 3, 1)), "Kunming": ((3, 1, 0), (4, 2, 0), (4, 2, 0)), "Nanning": ((1, 0, 0), (2, 0, 0), (2, 1, 0)),
    "Liuzhou": ((1, 0, 0), (2, 1, 0), (2, 2, 0)), "Guilin": ((1, 0, 0), (1, 0, 0), (1, 0, 0)), "Zhanjiang": ((0, 0, 1), (1, 0, 1), (1, 0, 1)),
    "Gejiu": ((0, 0, 0), (1, 0, 0), (1, 0, 0)), "Maoming": ((0, 0, 0), (0, 0, 0), (1, 0, 0)),
}
# anti-aircraft defences (state building, levels 1-5) by town and bookmark: Hanoi's air defences were the densest in
# the world by 1967 (guns, SA-2 sites, MiG bases); the bridges and railway yards of the panhandle were ringed with guns
ANTI_AIR = {
    "Hanoi": (0, 1, 5), "Haiphong": (0, 1, 4), "Thanh Hoa": (0, 0, 3), "Vinh": (0, 0, 3), "Dong Hoi": (0, 0, 2), "Thai Nguyen": (0, 0, 3),
    "Viet Tri": (0, 0, 2), "Nam Dinh": (0, 0, 2), "Bac Giang": (0, 0, 2),
    "Canton": (1, 2, 2), "Nanning": (0, 1, 2), "Kunming": (1, 1, 1), "Zhanjiang": (0, 1, 1), "Haikou": (0, 1, 1),
}
# infrastructure floor by state and bookmark, on top of the rule (capital 3; 2 above 250 people per km2 or with a factory)
INFRA_MIN = {
    "1963.10.1": {"Saigon": 3, "Bien Hoa": 2, "Da Nang": 2, "Nakhon Ratchasima": 2, "Bangkok Metropolis": 3},
    "1968.1.1": {"Saigon": 4, "Bien Hoa": 3, "Da Nang": 3, "Khanh Hoa": 3, "Binh Dinh": 2, "Thua Thien": 2, "Quang Tri": 2, "Phuoc Tuy": 2,
                 "Ninh Thuan": 2, "Phu Yen": 2, "Pleiku": 2, "Quang Nam": 2, "Binh Duong": 2,
                 "Bangkok Metropolis": 4, "Nakhon Ratchasima": 3, "Udon Thani": 2, "Ubon Ratchathani": 2, "Nakhon Phanom": 2, "Nakhon Sawan": 2,
                 "Chon Buri": 2, "Khon Kaen": 2},
}
