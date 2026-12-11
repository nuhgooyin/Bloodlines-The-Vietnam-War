"""Stage 14: Bloodlines: The Vietnam War, rebuilt on the Indochina map.

    python3 s14_bloodlines.py [Bloodlines checkout at master] [output folder]

Takes this pipeline's build (stages 1-13) as the base and borrows from Bloodlines 0.2 (the master branch of
github.com/nuhgooyin/Bloodlines-The-Vietnam-War): its leader and general portraits (and the generals added to
scen_data.py from it), its Vietnamese and Khmer name lists, its division-name prefixes, the main-menu logo, the bookmark
pictures, the loading screens and their quotations, the event pictures, its six ideology groups (names and icons; the
groups themselves are in ideology.py), the thumbnail and the credits. The rest of 0.2 stays on master: its map and
history, events, focus trees, national spirits, decisions, politics screen, the copies of 1.8 base-game files, the
militia units and the radio stations. INTEGRATION.md in the output says why.

The output is the repository's new working tree: the mod at the top, the tools in tools/."""
import json
import os
import re
import shutil
import subprocess
import sys

from cfg import BUILD, MOD_NAME, ROOT
import ideology
import portraits
from scen_data import GENERALS, LEADER_CHARS, ERA_ANCHORS, ERA_PACE
from war import PICTURES

HERE = os.path.dirname(os.path.abspath(__file__))


def repo_of(path):
    """The git repository this pipeline sits in (tools/pipeline of the Bloodlines repo), if it does."""
    try:
        top = subprocess.run(["git", "-C", path, "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return top if os.path.isfile(os.path.join(top, "descriptor.mod")) else None


OLD = sys.argv[1] if len(sys.argv) > 1 else (repo_of(HERE) or os.environ.get("BLOODLINES_REPO"))
if not OLD:
    sys.exit("s14_bloodlines.py: give the Bloodlines repository as the first argument, or set BLOODLINES_REPO")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "bloodlines_build")


def pipeline_files():
    """The pipeline's own files (scripts, run_all.sh, the palette data, its README); not caches or builds."""
    return sorted(f for f in os.listdir(HERE) if f.endswith((".py", ".sh", ".npz")) or f == "README.md")
SRC = os.path.join(BUILD, MOD_NAME)

N_LOADING_TIPS = 163                        # LOADING_TIP_0..162 in the 1.20 game (s13 checks the count)
TITLE = "Bloodlines: The Vietnam War"
FOLDER = "bloodlinesthevietnamwar"          # the mod folder name Bloodlines has always used
WORKSHOP_ID = "1952898975"                  # Bloodlines 0.2's Steam Workshop item
TAGS_DESC = ["Map", "Historical", "Military", "Technologies"]

# Portraits from Bloodlines 0.2: character key -> its picture (the 0.2 file names say who is who)
PORTRAIT_FOR = {
    "VIN_ho_chi_minh": "DRV/Ho_Chi_Minh.dds",
    "RVN_ngo_dinh_diem": "RVN/Ngo_Dinh_Diem.dds",
    "RVN_nguyen_van_thieu": "RVN/Portrait_RVN_Nguyen_Van_Thieu.dds",
    "LAO_souvanna_phouma": "LAO/Souvanna_Phouma.dds",
    "PTL_souphanouvong": "PHL/Souphanouvong.dds",
    "CAM_norodom_sihanouk": "CAM/NorodomSihanouk.dds",
    "PRC_mao_zedong": "PRC/maozedong.dds",
    "USA_dwight_d_eisenhower": "USA/Portrait_USA_Dwight_D_Eisenhower.dds",
    "USA_john_f_kennedy": "USA/Portrait_USA_John_F_Kennedy.dds",
    "USA_lyndon_b_johnson": "USA/Portrait_USA_Lyndon_B_Johnson.dds",
    "NLF_nguyen_huu_tho": "NLF/Nguyen_Huu_Tho.dds",
    "KHR_pol_pot": "KMP/Pol_Pot.dds",
    "VIN_vo_nguyen_giap": "DRV/VoNguyenGiap.dds",
    "VIN_van_tien_dung": "DRV/van_tieng_dung.dds",
    "VIN_hoang_van_thai": "DRV/hoangvanthai.dds",
    "VIN_nguyen_huu_an": "DRV/NguyenHuuAn.dds",
    "NLF_le_duc_anh": "NLF/leducanh.dds",
    "RVN_duong_van_minh": "RVN/duongvanminh.dds",
    "RVN_cao_van_vien": "RVN/Cao_Van_Vien.dds",
    "RVN_ngo_quang_truong": "RVN/Ngo_Quang_Truong.dds",
    "RVN_huynh_van_cao": "RVN/caohuynh.dds",
    "RVN_tran_van_don": "RVN/tranvandon.dds",
    "RVN_le_quang_tung": "RVN/lequangtung.dds",
    "RVN_nguyen_huu_co": "RVN/nguyenhuuco.dds",
    "RVN_ton_that_dinh": "RVN/tonthatdinh.dds",
    "RVN_do_cao_tri": "RVN/do_cao_tri.dds",
    "USA_paul_d_harkins": "USA/Portrait_USA_Paul_D_Harkins.dds",
    "USA_william_westmoreland": "USA/Portrait_USA_William_westmoreland.dds",
    "USA_creighton_abrams": "USA/Portrait_USA_Creighton_AbramsJr.dds",
    "USA_frederick_weyand": "USA/Portrait_USA_Frederick_Carlton_Weyand.dds",
    "USA_william_rosson": "USA/Portrait_USA_William_B_Rosson.dds",
    "LAO_phoumi_nosavan": "LAO/PhoumiNosavan.dds",
    "LAO_vang_pao": "LAO/vangpao.dds",
    "CAM_lon_nol": "CAM/Lon_Nol.dds",
    "PRC_lin_biao": "PRC/Lin_Biao.dds",
    "PRC_peng_dehuai": "PRC/Peng_Dehuai.dds",
    "PRC_zhu_de": "PRC/Zhu_De.dds",
    "PRC_chen_yi": "PRC/chen_yi.dds",
    "USA_richard_nixon": "USA/Portrait_USA_RichardNixon.dds",
}
# Kept for later (leaders who come to power after a bookmark, for the events still to be written): file name = person
SPARE_PORTRAITS = {
    "Ton Duc Thang": "DRV/Portrait_DRV_Ton_Duc_Thang.dds",
    "Pham Van Dong": "DRV/phamvandong.dds",
    "Huynh Tan Phat": "DRV/HuynhTanPhat.dds",
    "Nguyen Cao Ky": "RVN/Cao_Ky.dds",
    "Nguyen Van Thieu (general)": "RVN/nguyenvanthieuarmy.dds",
    "Duong Van Minh (civilian)": "RVN/Portrait_RVN_Doung_van_minh.dds",
    "Ngo Dinh Nhu": "RVN/ngodinhnhu.dds",
    "Nguyen Chanh Thi": "RVN/nguyenchanhthi.dds",
    "Chung Tan Cang": "RVN/Chung_Tan_Cang.dds",
    "Le Quang My": "RVN/lequangmy.dds",
    "Elmo Zumwalt": "USA/Portrait_USA_Elmo_Zumwalt.dds",
    "Cheng Heng": "KHR/Cheng_Heng.dds",
    "Sisowath Youtevong": "CAM/Sisowath_Youtevong.dds",
    "Khieu Samphan": "KMP/KhieuSamphan.dds",
    "Ieng Sary": "KMP/leng_sary.dds",
    "Nuon Chea": "KMP/NuonChea.dds",
    "Tou Samouth": "KMP/portrait_KMP_tou_samouth.dds",
    "Sisavang Vong": "LAO/Sisavang_Vong.dds",
    "Kou Voravong": "LAO/kou_voravong.dds",
    "Phan Boi Chau": "DRV/Phan_Boi_Chau.dds",
    "Nguyen Tuong Tam": "DRV/Nguyen_Tuong_Tam.dds",
}
# Division names: the 0.2 prefixes, for the countries the base game gives none (Cambodia's change with the coup)
DIVISION_NAMES = {
    "RVN": [("ARVN", None)],
    "NLF": [("Viet Cong", None)],
    "PTL": [("Pathet Lao", None)],
    "KHR": [("KRA", None)],
    "LAO": [("RLA", None)],
    "CAM": [("FARK", "NOT = { has_cosmetic_tag = CAM_KHR }"), ("FANK", "has_cosmetic_tag = CAM_KHR")],
}
DIVISION_KINDS = [("INF", "Infantry", '"infantry"', "{p} %d"), ("CAV", "Cavalry", '"cavalry"', "{p} Cavalry %d"),
                  ("MOT", "Motorised", '"motorized"', "{p} Motorised %d"), ("MEC", "Mechanised", '"mechanized"', "{p} Mechanised %d"),
                  ("ARM", "Armoured", '"light_armor" "medium_armor" "heavy_armor" "modern_armor"', "{p} Armoured %d"),
                  ("MAR", "Marine", '"marine"', "{p} Marines %d"), ("MTN", "Mountain", '"mountaineers"', "{p} Rangers %d"),
                  ("PAR", "Airborne", '"paratrooper"', "{p} Airborne %d")]


def run(*cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, check=True, capture_output=True, text=True).stdout


def write(rel, text, bom=False, crlf=False):
    p = os.path.join(OUT, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if crlf:
        text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    with open(p, "wb") as f:
        f.write((b"\xef\xbb\xbf" if bom else b"") + text.encode("utf-8"))


def copy(rel_from, rel_to=None):
    dst = os.path.join(OUT, *(rel_to or rel_from).split("/"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(os.path.join(OLD, *rel_from.split("/")), dst)


def old_names_block(text, tag):
    m = re.search(r"^%s = \{(.*?)^\}" % tag, text, re.M | re.S)
    return m.group(1) if m else None


def spec_text(spec):
    lines = ["{"]
    for i, (k, v) in enumerate(spec.items()):
        end = "," if i < len(spec) - 1 else ""
        if isinstance(v, dict):
            lines.append(f' {json.dumps(k)}: {{')
            lines += [f'  {json.dumps(kk)}: {json.dumps(vv)}' + ("," if j < len(v) - 1 else "") for j, (kk, vv) in enumerate(v.items())]
            lines.append(" }" + end)
        else:
            lines.append(f' {json.dumps(k)}: {json.dumps(v)}{end}')
    return "\n".join(lines + ["}"])


def export_master(repo):
    """master's files, whatever branch the checkout is on: git archive into a scratch folder."""
    dst = os.path.join("/tmp", "bloodlines_master")
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    arch = subprocess.run(["git", "-C", repo, "archive", "master"], check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", dst], input=arch, check=True)
    return dst


def main():
    global OLD
    OLD = export_master(OLD)
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(SRC, OUT)

    # ---- the descriptor and the launcher file ------------------------------------------------------------------
    desc = open(os.path.join(SRC, "descriptor.mod"), encoding="utf-8").read()
    version = re.search(r'version="([^"]+)"', desc).group(1)
    replace = re.findall(r'replace_path="[^"]+"', desc)
    supported = re.search(r'supported_version="[^"]+"', desc).group(0)
    lines = [f'version="{version}"', "tags={"] + [f'\t"{t}"' for t in TAGS_DESC] + ["}", f'name="{TITLE}"', 'picture="thumbnail.png"',
                                                                                   supported] + replace + [f'remote_file_id="{WORKSHOP_ID}"']
    write("descriptor.mod", "\n".join(lines) + "\n")
    write("required files/bloodlinesthevietnamwar.mod", "\n".join(lines) + f'\npath="mod/{FOLDER}/"\n')
    os.remove(os.path.join(OUT, "README.txt"))   # README.md at the top replaces it (below)

    # ---- borrowed pictures ---------------------------------------------------------------------------------------------
    copy("thumbnail.png")
    for f in ("logo_game.dds", "select_date_1936.dds", "select_date_1939.dds"):
        copy("gfx/interface/" + f)
    for f in sorted(os.listdir(os.path.join(OLD, "gfx", "loadingscreens"))):
        copy("gfx/loadingscreens/" + f)
    for f in sorted(os.listdir(os.path.join(OLD, "gfx", "event_pictures"))):
        copy("gfx/event_pictures/" + f)
    # the war's events use 0.2's pictures where it has one for them (the pipeline's build uses the base game's)
    gfx_path = os.path.join(OUT, "interface", "indochina_events.gfx")
    gfx = open(gfx_path, encoding="utf-8", newline="").read()
    for key, (vanilla, ours) in PICTURES.items():
        if ours and f'name = "GFX_IC_event_{key}"' in gfx:
            assert os.path.isfile(os.path.join(OUT, "gfx", "event_pictures", ours + ".dds")), ours
            old_ = f'name = "GFX_IC_event_{key}"\r\n\t\ttexturefile = "gfx/event_pictures/{vanilla}.dds"'
            assert gfx.count(old_) == 1, key
            gfx = gfx.replace(old_, f'name = "GFX_IC_event_{key}"\r\n\t\ttexturefile = "gfx/event_pictures/{ours}.dds"')
    with open(gfx_path, "w", encoding="utf-8", newline="") as f_:
        f_.write(gfx)

    # ---- ideologies: 0.2's icons for its six groups; four of them go over the base game's icons of the same name -------
    os.makedirs(os.path.join(OUT, "gfx", "interface", "ideologies"), exist_ok=True)
    for g in ideology.ORDER:
        shutil.copyfile(os.path.join(OLD, "gfx", "interface", "ideologies", ideology.ICON_02[g] + "_group.dds"),
                        os.path.join(OUT, "gfx", "interface", "ideologies", g + "_group.dds"))
    write("interface/indochina_ideologies.gfx", ideology.sprites_gfx(lambda g: g + "_group"), crlf=True)

    # ---- loading screens: 0.2's quotations in every one of the base game's tip slots -------------------------------------
    old_tips = open(os.path.join(OLD, "localisation", "loading_tips_l_english.yml"), encoding="utf-8-sig").read().replace("\r", "")
    tips = re.findall(r'^ LOADING_TIP_\d+:\d* "(.*)"\s*$', old_tips, flags=re.M)
    assert len(tips) == 9, len(tips)
    tip_lines = ["l_english:", f"# Bloodlines 0.2's loading-screen quotations, repeated through all {N_LOADING_TIPS} of the base game's tip",
                 "# slots so that its own tips never show."]
    tip_lines += [f' LOADING_TIP_{i}:0 "{tips[i % len(tips)]}"' for i in range(N_LOADING_TIPS)]
    for rel in ("localisation/english/replace/bloodlines_loading_tips_l_english.yml", "localisation/replace/bloodlines_loading_tips_l_english.yml"):
        write(rel, "\n".join(tip_lines) + "\n", bom=True)

    # ---- portraits: the 0.2 pictures, by character, built into the mod -------------------------------------------------
    pics = os.path.join(OUT, "tools", "portraits")
    os.makedirs(pics)
    keys = set(LEADER_CHARS) | set(GENERALS)
    for key, rel in PORTRAIT_FOR.items():
        assert key in keys, key
        shutil.copyfile(os.path.join(OLD, "gfx", "leaders", *rel.split("/")), os.path.join(pics, key + ".dds"))
    for name, rel in SPARE_PORTRAITS.items():
        shutil.copyfile(os.path.join(OLD, "gfx", "leaders", *rel.split("/")), os.path.join(pics, name + ".dds"))
    found, notes, failed = portraits.apply(OUT, pics, quiet=True)
    assert not failed, failed
    assert set(found) == set(PORTRAIT_FOR), sorted(set(PORTRAIT_FOR) ^ set(found))
    portraits.TITLE = TITLE
    with open(os.path.join(pics, "WHO_NEEDS_A_PICTURE.txt"), "wb") as f:
        f.write(portraits.who_text(OUT).replace("\n", "\r\n").encode("utf-8"))

    # ---- tools: the two scripts, pointed at this mod ------------------------------------------------------------------
    src = open(os.path.join(BUILD, "retime_tech.py"), encoding="utf-8").read()
    m = re.search(r'SPEC = json\.loads\(r"""\n(.*?)\n"""\)', src, re.S)
    spec = json.loads(m.group(1))
    spec.update(mod_name=FOLDER, mod_title=TITLE)
    src = src[:m.start(1)] + spec_text(spec) + src[m.end(1):]
    src = src.replace("the indochina_map folder next to this script, or in", f"the {FOLDER} folder this script is in, or in")
    src = src.replace('--mod "<indochina_map folder>"', f'--mod "<{FOLDER} folder>"').replace("Technology calendar for the Indochina map mod",
                                                                                                f"Technology calendar for {TITLE} (Indochina map)")
    write("tools/retime_tech.py", src)
    p = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "portraits.py"), encoding="utf-8").read()
    p = p.replace('MOD_FOLDER = "indochina_map"', f'MOD_FOLDER = "{FOLDER}"').replace('PICTURES = "indochina_portraits"', 'PICTURES = "portraits"')
    p = p.replace('TITLE = "the Indochina map mod"', f'TITLE = "{TITLE}"')
    p = p.replace('Leader and general portraits for the Indochina map mod (Hearts of Iron IV).', f'Leader and general portraits for {TITLE} (Hearts of Iron IV).')
    p = p.replace('Put one picture per person in the "indochina_portraits" folder next to this script',
                  'Put one picture per person in the "portraits" folder next to this script (tools/portraits)')
    write("tools/add_portraits.py", p)
    # the pipeline itself, so the repository holds everything that makes the mod (the game ignores tools/)
    os.makedirs(os.path.join(OUT, "tools", "pipeline"))
    for f in pipeline_files():
        shutil.copyfile(os.path.join(HERE, f), os.path.join(OUT, "tools", "pipeline", f))
        if f.endswith(".sh"):
            os.chmod(os.path.join(OUT, "tools", "pipeline", f), 0o755)
    write(".gitignore", "# Python and macOS leftovers; the game ignores them anyway\n__pycache__/\n*.pyc\n.DS_Store\n")

    # ---- names: Vietnamese and Khmer name lists, division names ---------------------------------------------------------
    old_names = open(os.path.join(OLD, "common", "names", "00_names.txt"), encoding="utf-8-sig").read()
    viet, khmer = old_names_block(old_names, "VIN"), old_names_block(old_names, "CMN")
    out = ["# Name lists for the countries the base game has none for. From Bloodlines 0.2 (common/names/00_names.txt).", ""]
    for tag, block in (("RVN", viet), ("NLF", viet), ("KHR", khmer)):
        out += [f"{tag} = {{" + block.rstrip() + "\n}", ""]
    write("common/names/zz_bloodlines_names.txt", "\n".join(out), bom=True)
    for tag, prefixes in DIVISION_NAMES.items():
        o = [f"# Division names for {tag}: the Bloodlines 0.2 prefixes. The base game has no list for this country.", ""]
        for prefix, cond in prefixes:
            for code, label, types, fmt in DIVISION_KINDS:
                o += [f"{tag}_BL_{prefix.replace(' ', '_').upper()}_{code} = {{", f'\tname = "{prefix} {label}"', f"\tfor_countries = {{ {tag} }}",
                      f"\tcan_use = {{ {cond or 'always = yes'} }}", f"\tdivision_types = {{ {types} }}",
                      f'\tfallback_name = "{fmt.format(p=prefix)}"', "}", ""]
        write(f"common/units/names_divisions/{tag}_bloodlines_names_divisions.txt", "\n".join(o), bom=True)

    # ---- credits ------------------------------------------------------------------------------------------------------------
    write("interface/credits.txt", f"""#{TITLE}

#Version {version}

#Created by
nuhgooyin

#Contributors to version 0.2
Noodle9
arrowtt33

#Map data
Natural Earth (public domain)
GSHHG and WDBII rivers via GMT
geoBoundaries (CC BY 4.0)
KDE Marble Atlas elevation (public domain)

#Population and towns
North Vietnam: census of 1 March 1960
South Vietnam: Laenderbericht Sued-Vietnam 1972
Laos: provincial estimates of 1962
Cambodia: census of 1962, estimate of 1971
Thailand: censuses of 1960 and 1970
China: censuses of 1953, 1964 and 1982
Town figures: populstat.info

#From Bloodlines 0.2
Leader and general portraits
Generals
Vietnamese and Khmer name lists
Division names
Main menu logo and loading screens
Bookmark and event pictures

#Bookmarks
22 July 1954
1 October 1963
1 January 1968

#Countries
Democratic Republic of Vietnam
Republic of Vietnam
National Liberation Front
Kingdom of Laos
Pathet Lao
Kingdom of Cambodia
Communist Party of Kampuchea
Kingdom of Thailand
People's Republic of China
United States of America

#Hearts of Iron IV
Paradox Development Studio
Published by Paradox Interactive
""", bom=True)
    # the base game's credits screen reads its first 35 entries whether the file has them or not: with 17 it read past
    # the end and once crashed the main menu ("operator new" on a garbage length, 9 December 2026); s10 checks the count
    n_cred = sum(1 for x in open(os.path.join(OUT, "interface", "credits.txt"), encoding="utf-8-sig").read().splitlines() if x.strip())
    assert n_cred >= 40, n_cred

    # ---- README.md (the repository's front page) and INTEGRATION.md ------------------------------------------------------
    readme = open(os.path.join(SRC, "README.txt"), encoding="utf-8").read().replace("\r\n", "\n")
    body = readme.split("\nTHE MAP\n", 1)[1]
    body = "THE MAP\n" + body
    body = body.replace("common/defines/zz_indochina_map.lua", "common/defines/zz_indochina_map.lua")
    tech = readme.split("\nTECHNOLOGY: A 1945-1975 CALENDAR\n", 1)[1].split("\nTHE MAP\n", 1)[0]
    tech = tech.replace("Keep retime_tech.py next to the indochina_map folder", "retime_tech.py is in tools/").replace(
        "drag retime_tech.py into the window", "drag tools/retime_tech.py into the window").replace(
        "writes re-dated copies into the indochina_map folder", "writes re-dated copies into the mod")
    md = f"""# {TITLE}

A Hearts of Iron IV ({supported.split('"')[1]}) total conversion of the Vietnam War, version {version}, on the Indochina map:
a regional map of mainland Southeast Asia at about 14 km per province, three bookmarks (22 July 1954, 1 October 1963,
1 January 1968), Viet Cong base areas inside South Vietnam, the Khmer Rouge and the Khmer Republic as decisions, and
the technology tree moved onto 1945-1975.

Version 0.2 (2020, Hearts of Iron IV 1.8, on the base game's world map) is on the `master` branch.
See [INTEGRATION.md](INTEGRATION.md) for what came over from it and what stays there.

Test build: not yet played through. Send `error.log` (Documents/Paradox Interactive/Hearts of Iron IV/logs) if anything breaks.

## Install

1. Copy this folder into `Documents/Paradox Interactive/Hearts of Iron IV/mod/` and name it `{FOLDER}`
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

## How it is made

The map, states, history, armies and the two tools are generated by the Python in `tools/pipeline` (see its README).
Everything else (events, focus trees, balance) can be edited directly in the mod's files.

## Technology, the map, the bookmarks

```
TECHNOLOGY: A 1945-1975 CALENDAR
{tech.rstrip()}

{body.rstrip()}
```
"""
    write("README.md", md)

    write("INTEGRATION.md", f"""# How version {version} was put together

The base is the Indochina map ({version}): its own map, states, strategic regions, history for 1954, 1963 and 1968,
orders of battle, characters, decisions, start-up script and technology calendar, all made for Hearts of Iron IV
1.20.x. Nothing of 0.2's map or history could be kept: they are written for the base game's world map and its state
and province numbers, which this map replaces.

## Borrowed from 0.2

| What | Where now |
|---|---|
| Leader and general portraits ({len(PORTRAIT_FOR)} people) | `tools/portraits` (by character key), built into `gfx/leaders/indochina` and `gfx/advisors/indochina` |
| {len([k for k in GENERALS if k in ('VIN_nguyen_huu_an', 'NLF_le_duc_anh', 'RVN_huynh_van_cao', 'RVN_tran_van_don', 'RVN_le_quang_tung', 'RVN_nguyen_huu_co', 'RVN_ton_that_dinh', 'RVN_do_cao_tri', 'USA_frederick_weyand', 'USA_william_rosson', 'PRC_lin_biao', 'PRC_peng_dehuai', 'PRC_zhu_de', 'PRC_chen_yi', 'CAM_sak_sutsakhan', 'CAM_dien_del')])} more generals: Nguyen Huu An, Le Duc Anh, Huynh Van Cao, Tran Van Don, Le Quang Tung, Nguyen Huu Co, Ton That Dinh, Do Cao Tri, Frederick Weyand, William B. Rosson, Lin Biao, Peng Dehuai, Zhu De, Chen Yi, and the Khmer Republic's Sak Sutsakhan and Dien Del (who arrive with Lon Nol's coup) | `common/characters/indochina_characters.txt`, recruited in `history/countries` at the bookmarks they served in |
| Traits for every general (0.2 gave some) | same file; each checked against the game's trait list and the general's role |
| Portraits of {len(SPARE_PORTRAITS)} more people (Ton Duc Thang, Pham Van Dong, Nguyen Cao Ky and others) | `tools/portraits`, unused until events bring them in (Nixon's is in use: the 1968 election) |
| Vietnamese and Khmer name lists | `common/names/zz_bloodlines_names.txt` (RVN, NLF, KHR) |
| Division-name prefixes (ARVN, Viet Cong, Pathet Lao, RLA, KRA; FARK and, after the coup, FANK) | `common/units/names_divisions/*_bloodlines_names_divisions.txt` |
| Main-menu logo, bookmark pictures, loading screens, thumbnail | `gfx/interface`, `gfx/loadingscreens`, `thumbnail.png` |
| Loading-screen quotations (Nixon, Diem, Ho Chi Minh, Thieu and others) | `localisation/english/replace/bloodlines_loading_tips_l_english.yml`, in all {N_LOADING_TIPS} of the game's tip slots |
| The six ideology groups: Constitutional Republic, Authoritarian Democracy, Marxism-Leninism, Nationalism, Military Rule, Constitutional Monarchy, with their sub-ideologies (Maoism, Khmer nationalism, royalism and others), colours and icons | `common/ideologies/00_ideologies.txt` (made by `tools/pipeline/ideology.py`), `gfx/interface/ideologies`, `interface/indochina_ideologies.gfx`. Four groups keep the base game's keys (democratic, communism, fascism, neutrality) under 0.2's names, so the game's laws and scripts that test those keys still work |
| Event pictures | `gfx/event_pictures`; the war's events use them (elections, Kennedy, the coup, Tet, aid, Paris, the Buddhist crisis) through `interface/indochina_events.gfx` |
| Credits | `interface/credits.txt` |

## Left on master, and why

| What | Why |
|---|---|
| Map (`map/`), states, history, orders of battle, bookmarks | Made for the base game's world map; replaced by the Indochina map and its three bookmarks |
| Events | Built on the 1959 bookmark, 0.2's custom ideologies, numbered 1.8 unit leaders and the old state numbers; several share event ids. Replaced by the war layer's events and decisions (`events/indochina_war.txt`), which reuse 0.2's pictures |
| Focus trees (South Vietnam, Khmer Rouge), national spirits, decisions | Tied to those events and ideologies |
| 0.2's ideology file itself and its politics screen | 1.8 copies: the file renames the base game's four groups (its laws, AI peace and scripts test them by name) and uses modifiers 1.20 has dropped, and the screen would break the 1.20 interface. Its groups, names and icons are used instead (above) |
| Copies of 1.8 base-game files (defines, game rules, traits, opinion modifiers, generic decisions and ideas, AI peace, ideas and texticon sprite files, menu and in-game menu screens, localisation) | A copy from 1.8 replaces the 1.20 file of the same name and drops everything added since; with a full 1.8 defines file the game may not start |
| Militia units and the regiment changes | Edits to a 1.8 copy of the base game's infantry file |
| Radio stations (America, World, North and South Vietnam) | The tracks are commercial recordings (Creedence Clearwater Revival, Nancy Sinatra and others), which a mod cannot share without the rights; the station files also empty the base game's own |
| Custom achievements | A framework with no achievements in it |
| Lao name list | Its given names are mostly not Lao |

Anything on master can be brought back with `git checkout master -- <path>`.

## Rebuilding

The map, history, armies and tools are generated by the Python in `tools/pipeline` (see its README). Events, focus
trees and the like can be written straight into the mod's files. `s14_bloodlines.py` rebuilds this whole tree from the
pipeline's build and master; `s13_check_game.py` checks the result against a copy of the game's files.
""")
    print(f"Bloodlines tree written to {OUT}: {len(found)} portraits, {len(GENERALS)} generals")


if __name__ == "__main__":
    main()
