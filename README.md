# Bloodlines: The Vietnam War

A Hearts of Iron IV (1.20.*) total conversion of the Vietnam War, version 0.4.1, on the Indochina map:
a regional map of mainland Southeast Asia at about 25 km per province, three bookmarks (22 July 1954, 1 October 1963,
1 January 1968), Viet Cong base areas inside South Vietnam, the Khmer Rouge and the Khmer Republic as decisions, and
the technology tree moved onto 1945-1975.

Version 0.2 (2020, Hearts of Iron IV 1.8, on the base game's world map) is on the `master` branch.
See [INTEGRATION.md](INTEGRATION.md) for what came over from it and what stays there.

Test build: not yet played through. Send `error.log` (Documents/Paradox Interactive/Hearts of Iron IV/logs) if anything breaks.

## Install

1. Copy this folder into `Documents/Paradox Interactive/Hearts of Iron IV/mod/` and name it `bloodlinesthevietnamwar`
   (or keep it where it is and change `path` in the `.mod` file to point at it).
2. Copy `required files/bloodlinesthevietnamwar.mod` into `Documents/Paradox Interactive/Hearts of Iron IV/mod/`.
3. Run `tools/retime_tech.py` once (see Technology). Without it the mod still works, on the base game's 1918-1946 dates.
4. In the launcher, make a playset with only this mod. Start with the launch option `-debug` while testing.

If an older copy is installed, delete it first: copying over it leaves old map and history files behind.

## Leader portraits

The portraits come from version 0.2 (`tools/portraits`), built into `gfx/leaders/indochina` and `gfx/advisors/indochina`.
To add or change one, put a picture in `tools/portraits` named after the person or the character key
(`tools/portraits/WHO_NEEDS_A_PICTURE.txt` lists everyone) and run `tools/add_portraits.py` (Python 3 with Pillow).
Pictures that are already game portraits (156 x 210) are used as they are; other photos are cropped and toned.
Check each picture's licence before you share the mod.

## Technology, the map, the bookmarks

```
TECHNOLOGY: A 1945-1975 CALENDAR
  The base game dates its technology tree 1918-1946, so in 1954 every technology would already be
  "current". retime_tech.py moves the tree onto this mod's years. It needs the game's own technology
  files, which the mod cannot ship, so it reads them from your installation (nothing there changes)
  and writes re-dated copies into the mod.
    1. retime_tech.py is in tools/ (Python 3.8 or later, nothing else).
    2. macOS: open Terminal, type  python3  and a space, drag tools/retime_tech.py into the window, press
       Return (if macOS asks whether Terminal may use your Documents folder, allow it).
       Windows: double-click it. It finds a Steam installation and the mod by itself;
       otherwise name the game folder:  python3 retime_tech.py --game "<Hearts of Iron IV folder>"
       (Steam: right-click Hearts of Iron IV > Manage > Browse local files opens it).
    3. Run it again after every game update and after installing a new version of the mod.
       python3 retime_tech.py --undo puts the base game's dates back.
  What it changes. Names, effects and research costs of the technologies stay the same.
    * each technology's year (researching it earlier costs extra), the dates the AI times its
      research by, and each equipment model's year:
        base game  1918  1936  1937  1938  1939  1940  1941  1942  1943  1944  1945  1946
        this mod   1945  1950  1953  1955  1958  1960  1963  1965  1968  1970  1973  1975
    * the year labels down the side of each technology folder
    * research pace: each technology takes 2.5 times the base game's days and each year ahead of
      time costs 1/2.5 of the penalty, so a year of research covers as much of the tree as a year
      in the base game (common/defines/zz_indochina_research_pace.lua; --pace 1 for the base game's speed)
    * starting technologies: what was current at the bookmark, less these years per group of folders
      (land = infantry, support and artillery; - = none of that group):
                     land      armour         air       naval    industry electronics
        USA             0           0           0           0           0           0
        PRC             2           4           4           6           6           6
        VIN             3           8           8          12          12           8
        RVN             3           6           6           8          12          10
        SIA             5           8           8           8          10          10
        LAO             6          10          10          12          12          12
        CAM             6          10          10          12          12          12
        NLF             6           -           -           -           -           -
        PTL             6           -           -           -           -           -
        KHR             6           -           -           -           -           -
      The insurgents get no vehicles, paratroopers or marines. Doctrines, alternatives the player
      chooses between, and branches of DLCs you do not own are left out. Everyone keeps the support
      companies and artillery their armies start with.
      --no-era keeps the mod's own short lists instead.
  retime_tech_report.txt in the mod folder says what was done and lists anything that did not fit
  your game version. Send it back with error.log if something looks wrong.

THE MAP
  1792 x 2048 px, about 1.14 km per pixel, 95.8E-114.9E, 5N-26N, true to scale at 15.5N.
  3267 provinces: 2829 land (about 25 km across in Indochina and Thailand, larger in China),
  412 sea, 1 lake (Tonle Sap) and thin impassable strips sealing the west and east edges.
  254 states and 43 strategic regions with monsoon weather; 184 victory points,
  53 supply nodes, 5 straits, railways, naval and air bases, about 160 rivers.
  Burma, Malaya, Hong Kong and Macau are impassable grey land with no owner. They are scenery only.
  The island in the south-east corner, "U.S. Pacific Bases", is not real geography: it stands in for
  Okinawa, the Philippines, Guam and Hawaii, and holds the American war economy and reserves.

THE THREE BOOKMARKS
  Geneva, 22 July 1954        Peace. Vietnam divided at the 17th parallel; the State of Vietnam
                              (South Vietnam under its 1954 name) led by Ngo Dinh Diem; the Pathet Lao
                              in Phongsaly and Sam Neua. North Vietnam has a decision to found the
                              National Liberation Front (from May 1959; the AI takes it in December 1960).
  Fall of Diem, 1 Oct 1963    The Viet Cong (own country, tag NLF) hold War Zone C and the U Minh forest
                              and 23 base areas (49 provinces) scattered across the South;
                              they are at war with South Vietnam.
                              The Pathet Lao, holding the Plain of Jars and the trail, are at war with Laos.
                              North Vietnam and the United States are not at war yet: each has a decision
                              to enter (the AI takes them after August 1964 and March 1965).
  Vietnamization, 1 Jan 1968  One war: North Vietnam, the Viet Cong and the Pathet Lao against South Vietnam,
                              the United States, Thailand and Laos. Cambodia stays neutral but lets the
                              North Vietnamese through. American, Thai and North Vietnamese divisions
                              stand where they were deployed (Khe Sanh, the DMZ, the Central Highlands,
                              III Corps, the Delta, the base areas in Laos and Cambodia).
  Cambodia, any bookmark      China has a decision, from 17 January 1968 (the Khmer Rouge's first offensive),
                              to back the Khmer Rouge uprising: they appear as their own country (tag KHR)
                              in Ratanakiri, at war with Cambodia. The AI takes it on that date. Cambodia has
                              a decision from 18 March 1970, Lon Nol's coup: the kingdom becomes the Khmer
                              Republic under Lon Nol, opens its border to the Americans and South Vietnamese
                              and joins South Vietnam's war. The AI takes it on that date. If the Khmer Rouge
                              have not risen by then, they rise with the coup.
  Viet Cong base areas        Pockets of Viet Cong-held provinces inside South Vietnam, after period maps of
                              their war zones and base areas: 23 in 1963, 26 in 1968 (56 provinces), and the
                              first 5 when North Vietnam founds the NLF in the 1954 game. Each starts with one
                              to three local-force battalions. What keeps them alive:
                              - the guerrilla battalion (ic_guerrilla): cheap, light on supply, strong
                                defending jungle, marsh and hills, weak in open country;
                              - People's War: half the out-of-supply and attrition penalties, a quarter less
                                supply used, a bonus defending core territory;
                              - Ho Chi Minh Trail: 1500 men and 300 infantry equipment a month from the North, twice that once
                                North Vietnam is at war with Saigon; the US decision "Bomb the Ho Chi Minh
                                Trail" halves it for 90 days;
                              - local recruitment: a base area whose heart the Viet Cong still hold raises a
                                new local-force battalion every 90 days at most (1000 manpower). Units
                                cut off from their capital get no reinforcements in this game, so this is
                                how pockets replace losses;
                              - more state supply in the countryside (shared by everyone in a state,
                                split by who holds its provinces).
  Divisions on the map: 59 (1954), 122 (1963), 154 (1968). The full list, with locations,
  is in order_of_battle.csv next to this file.

  Countries: North Vietnam VIN, South Vietnam RVN, Viet Cong NLF, Laos LAO, Pathet Lao PTL,
  Cambodia CAM, Thailand SIA, China PRC (Yunnan, Guangxi, Guangdong, Hainan) and the United States USA.
  The Khmer Rouge KHR exist only once their uprising starts.
  All are playable; the bookmark screen lists seven per date, the others can be picked on the map.
  Leaders per date (Diem, Thieu; Eisenhower, Kennedy, Johnson; Phibun, Sarit, Thanom; Ho, Mao,
  Souvanna Phouma, Souphanouvong, Sihanouk, Nguyen Huu Tho) and a few generals per country.

HOW IT IS SET UP (for when you extend it)
  * Owners change by date in history/states (dated blocks); leaders, politics, technology and
    armies change in the dated blocks of history/countries. Starting technologies sit between
    "# >>> IC_ERA_TECHS" and "# <<< IC_ERA_TECHS" lines, which retime_tech.py rewrites.
  * The base game's AI research weights (common/ai_focuses) are kept; builds before 0.4.0 removed
    them, which can leave AI countries with nothing they want to research.
  * Wars, occupied states, military access and the troops standing in other countries' territory
    are created once at game start by common/on_actions/00_on_actions.txt. History files cannot
    declare these because the wars do not exist yet when the history is read.
  * Alliances are co-belligerence plus military access, not factions: factions now go through
    the 1.17+ faction templates, which this build leaves to the base game.
  * Decisions are in common/decisions/indochina_decisions.txt (Vietnam) and indochina_cambodia.txt
    (Cambodia); the Khmer Rouge uprising itself is a scripted effect in
    common/scripted_effects/zz_indochina_effects.txt, shared by both Cambodia decisions.
  * The Khmer Rouge fly the red flag with the yellow Angkor Wat that they adopted in 1976, so they
    can be told apart from the kingdom (in 1968 they still used the royal flag). The Khmer Republic
    uses its October 1970 flag from the day of the coup.

KNOWN LIMITS OF THIS BUILD
  * Land forces only: no navies or air forces yet.
  * Division names and locations are historical where known; Chinese divisions are named after
    their garrison towns because their 1950s-60s locations are approximate. Allied contingents
    from South Korea, Australia and New Zealand are not modelled (they have no country on this map).
  * Manpower, industry and resources are single values for all three dates.
  * No events (the Diem coup of November 1963, the Gulf of Tonkin, Tet), no focus trees beyond a
    five-focus placeholder.
  * Technology is the base game's tree under its own names: retime_tech.py moves the dates, so
    Infantry Equipment I, II and III stay, just in later years. No new technologies yet.
  * Unit speed and air range follow the real map scale (MAP_SCALE_PIXEL_TO_KM in
    common/defines/zz_indochina_map.lua) and may need tuning.

DATA SOURCES
  Natural Earth (public domain): coastline, borders, provinces, cities, colours and shaded relief.
  GSHHG / WDBII via GMT (LGPL / public domain): rivers.
  geoBoundaries (CC BY 4.0): Chinese counties and Burmese districts.
  KDE Marble "Atlas" elevation tiles (public domain): elevation.
```
