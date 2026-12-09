"""Stage 7: the 8-bit heightmap (sea level = 95) with relief detail taken from Natural Earth's shaded relief."""
import numpy as np
from scipy import ndimage as ndi
from cfg import *


def main():
    Wd = np.load(cpath("world.npz"))
    land, sea, lake, wall = Wd["land"], Wd["sea"], Wd["lake"], Wd["wall"]
    elev = Wd["elev"].astype(np.float64)
    solid = elev > 0
    solid &= ~lake
    yy, xx = np.mgrid[0:H, 0:W]
    lon, lat = xy2ll(xx + 0.5, yy + 0.5)

    # ---- detail: high-pass of the shaded relief (real ridges and valleys at ~1.9 km) --------------
    sr = np.load(DATA + "/SR_HR_crop.npy").astype(np.float64)      # 94..117E, 28..3N at 60 px/deg
    sx = (lon - 94.0) * 60.0 - 0.5
    sy = (28.0 - lat) * 60.0 - 0.5
    srg = ndi.map_coordinates(sr, [sy, sx], order=3, mode="nearest")
    hp = srg - ndi.gaussian_filter(srg, 7.0)
    hp = ndi.gaussian_filter(hp, 0.6)
    # scale the bump with local ruggedness so plains stay flat
    rug = ndi.gaussian_filter(np.abs(hp), 6.0)
    rug_n = np.clip(rug / (np.percentile(rug[solid], 92) + 1e-6), 0, 1.2)
    bump = np.clip(hp, -45, 45) * (0.035 + 0.075 * rug_n)

    v_land = 97.0 + 110.0 * np.clip(elev, 0, None) / 3500.0
    v_land = 97.0 + 110.0 * (np.clip(elev, 0, 5200) / 3500.0) ** 0.72
    v_land = v_land + bump
    v_land = ndi.gaussian_filter(v_land, 0.55)
    depth = np.clip(elev, -9000, 0)
    v_sea = 94.0 - 62.0 * (1.0 - np.exp(depth / 900.0))
    v_sea = ndi.gaussian_filter(v_sea, 1.2)

    hm = np.where(solid, np.clip(v_land, 96.6, 252), np.clip(v_sea, 12, 93.6))
    hm[lake] = 92.0
    # soften the lake shore a little
    hm_u8 = np.clip(np.round(hm), 0, 255).astype(np.uint8)
    hm_u8[solid & (hm_u8 < 97)] = 97
    hm_u8[~solid & (hm_u8 > 94)] = 94
    np.save(cpath("heightmap.npy"), hm_u8)
    np.save(cpath("heightmap_f.npy"), hm.astype(np.float32))
    print("heightmap: land", int(hm_u8[solid].min()), "..", int(hm_u8[solid].max()), " water", int(hm_u8[~solid].min()), "..", int(hm_u8[~solid].max()))

    # hillshade preview (light from the north-west)
    from PIL import Image
    z = hm.astype(np.float64) * 0.9
    gy, gx = np.gradient(z)
    az, alt = np.radians(315.0), np.radians(45.0)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    shade = np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - aspect)
    shade = np.clip(shade, 0, 1)
    img = np.zeros((H, W, 3), np.uint8)
    e = np.clip(elev, 0, 3000) / 3000.0
    base = np.stack([150 + 90 * e, 175 + 50 * e, 120 + 110 * e], -1)
    img[:] = np.clip(base * (0.45 + 0.75 * shade[..., None]), 0, 255)
    img[~solid] = (50, 80, 130)
    Image.fromarray(img).save(cpath("dbg_hillshade.png"))
    x0, y0 = ll2xy(102.0, 23.6)
    x1, y1 = ll2xy(109.5, 18.0)
    Image.fromarray(img[int(y0):int(y1), int(x0):int(x1)]).save(cpath("dbg_hillshade_tonkin.png"))


if __name__ == "__main__":
    main()
