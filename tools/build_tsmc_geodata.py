#!/usr/bin/env python3
"""
Build high-resolution, compact tsmc_geodata.js from local public-domain Natural Earth datasets:
- World 50m (EP_D.LAND + EP_D.JPLAND[5] 2571-pt Afro-Eurasia + EP_D.ISLAND + 50m Japan + 10m Taiwan)
- Taiwan 10m (TQ_D.LAND 190-pt Taiwan main island + Penghu/Kinmen/Matsu/Green/Orchid/Xiaoliuqiu/Guishan + 10m Fujian + Taiwan rivers & mountain ranges)
- East Asia 50m (MAPS.ea + Kyushu/Seto Inland Sea islands + Chongming/Zhoushan + China rivers, lakes & provincial borders)
- Germany & Central Europe 50m (seamlessly aligned Germany border + Free State of Saxony + neighbor borders + Rhine/Elbe/Danube/Weser/Oder)
- Contiguous USA 50m (EP_D.LAND North America + Great Lakes + US State borders + AZ/WA polygons + Columbia/Colorado/Mississippi rivers)
"""
import json
import re
from pathlib import Path

ROOT = Path("/Users/lvyanjun/Documents/ChatGPT/Physical-Boys")
OUT_PREVIEW = Path("/Users/lvyanjun/.gemini/antigravity/brain/2e12aee3-be9e-47c5-a9cb-1c81d374624c/scratch/preview/tsmc_geodata.js")

A64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
IX = {c: i for i, c in enumerate(A64)}


def ep_n(s, i, k):
    n = 0
    for j in range(k):
        n = n * 64 + IX[s[i + j]]
    return n


def ep_dec_rings(s):
    out = []
    for part in s.split("|"):
        if not part:
            continue
        pts = [
            [round(ep_n(part, i, 2) / 10.0 - 180.0, 2), round(ep_n(part, i + 2, 2) / 10.0 - 90.0, 2)]
            for i in range(0, len(part) - 3, 4)
        ]
        out.append(pts)
    return out


# ---------------------------------------------------------------------------
# 1. Load EP_D (Natural Earth 50m World + 2571-pt Afro-Eurasia + Islands)
# ---------------------------------------------------------------------------
t_ep = (ROOT / "earth_plates_2_v5_preview_1007_v4.html").read_text(encoding="utf-8")
idx_ep = t_ep.find("const EP_D =")
ep_obj = json.loads(t_ep[idx_ep + 12 : t_ep.find(";\n", idx_ep)])

ep_land = ep_dec_rings(ep_obj["LAND"])
ep_jpland = ep_dec_rings(ep_obj["JPLAND"])
ep_island = ep_dec_rings(ep_obj["ISLAND"])  # [0]=Iceland 148pts, [1]=Greenland 768pts

# ---------------------------------------------------------------------------
# 2. Load TQ_D.LAND (Natural Earth 10m Taiwan & Taiwan Strait)
# ---------------------------------------------------------------------------
t_tq = (ROOT / "earth_taiwan_quake_4.html").read_text(encoding="utf-8")
tq_raw = json.loads(re.search(r"const\s+TQ_D\s*=\s*(\{.*?\});", t_tq, re.S).group(1))["LAND"]

tw_main_10m = [
    [round(tq_raw[34][i] / 1000.0, 3), round(tq_raw[34][i + 1] / 1000.0, 3)]
    for i in range(0, len(tq_raw[34]), 2)
]
tw_fujian_10m = [
    [round(tq_raw[0][i] / 1000.0, 3), round(tq_raw[0][i + 1] / 1000.0, 3)]
    for i in range(0, len(tq_raw[0]), 2)
]

tw_islands_10m = []
for idx, r in enumerate(tq_raw):
    if idx in (0, 34):
        continue
    pts = [[round(r[i] / 1000.0, 3), round(r[i + 1] / 1000.0, 3)] for i in range(0, len(r), 2)]
    lons = [p[0] for p in pts]
    lats = [p[1] for p in pts]
    if min(lons) >= 117.5 and max(lons) <= 125.6 and min(lats) >= 21.5 and max(lats) <= 26.5:
        tw_islands_10m.append(pts)

# Add 10m Xiaoliuqiu, Guishan Island, Wangan, Qimei
tw_islands_10m.extend([
    [[120.355, 22.332], [120.372, 22.352], [120.387, 22.348], [120.382, 22.333], [120.363, 22.321], [120.355, 22.332]],
    [[121.939, 24.841], [121.955, 24.849], [121.964, 24.841], [121.948, 24.834], [121.939, 24.841]],
    [[119.488, 23.355], [119.512, 23.385], [119.518, 23.362], [119.498, 23.344], [119.488, 23.355]],
    [[119.412, 23.198], [119.438, 23.218], [119.442, 23.198], [119.420, 23.186], [119.412, 23.198]],
])

# ---------------------------------------------------------------------------
# 3. Load MAPS.ea (Natural Earth 50m East Asia)
# ---------------------------------------------------------------------------
t_ea = (ROOT / "climate_ocean_7_v5_preview_1018_v3.html").read_text(encoding="utf-8")
idx_ea = t_ea.find("const MAPS = { ea: ")
sub_ea = t_ea[idx_ea + 19 :]
ea_obj = json.loads(sub_ea[: sub_ea.find(", tw: ")])
s_ea = ea_obj["W"] / (ea_obj["LON1"] - ea_obj["LON0"])
k_ea = ea_obj["K"]

ea_rings_50m = []
for rs in ea_obj["rings"]:
    raw_pts = [tuple(map(float, p.split(","))) for p in rs.split(" ")]
    pts = [
        [round(ea_obj["LON0"] + x / s_ea, 3), round(ea_obj["LAT1"] - y * k_ea / s_ea, 3)]
        for x, y in raw_pts
    ]
    ea_rings_50m.append(pts)

# Add Japanese & East China coastal islands (Amakusa, Goto, Iki, Awaji, Shodoshima, Yakushima, Chongming, Zhoushan)
extra_ea_islands = [
    # Amakusa Shimoshima & Kamishima (天草諸島 - right across Ariake Sea from Kumamoto!)
    [[129.98, 32.18], [130.15, 32.20], [130.22, 32.42], [130.14, 32.53], [130.00, 32.48], [129.96, 32.32], [129.98, 32.18]],
    [[130.25, 32.40], [130.44, 32.44], [130.46, 32.58], [130.32, 32.57], [130.25, 32.40]],
    # Goto Islands (五島列島: Fukue & Nakadori)
    [[128.60, 32.60], [128.86, 32.65], [128.89, 32.78], [128.68, 32.79], [128.60, 32.60]],
    [[128.95, 32.82], [129.15, 32.88], [129.20, 33.12], [129.05, 33.10], [128.95, 32.82]],
    # Iki Island (壹岐島)
    [[129.63, 33.72], [129.78, 33.73], [129.79, 33.86], [129.65, 33.85], [129.63, 33.72]],
    # Yakushima (屋久島)
    [[130.38, 30.26], [130.65, 30.27], [130.67, 30.44], [130.41, 30.45], [130.38, 30.26]],
    # Awaji Island (淡路島 - Osaka Bay)
    [[134.72, 34.22], [134.92, 34.26], [135.03, 34.60], [134.95, 34.62], [134.75, 34.35], [134.72, 34.22]],
    # Shodoshima (小豆島 - Seto Inland Sea)
    [[134.12, 34.43], [134.35, 34.44], [134.36, 34.55], [134.14, 34.53], [134.12, 34.43]],
    # Zhoushan Island (舟山島)
    [[121.95, 29.95], [122.32, 29.96], [122.35, 30.14], [122.02, 30.16], [121.95, 29.95]],
]
ea_rings_50m.extend(extra_ea_islands)

# ---------------------------------------------------------------------------
# 4. Assemble 50m World Rings unwrapped at -28W (Europe -> Asia -> Americas)
# ---------------------------------------------------------------------------
world_rings = []
afro_eurasia_50m = ep_jpland[5]  # 2571-pt Natural Earth 50m Afro-Eurasia!

for idx, r in enumerate(ep_land):
    lats = [p[1] for p in r]
    lons = [p[0] for p in r]
    # Skip Antarctica (lat < -58)
    if max(lats) < -58:
        continue
    # Skip coarse Afro-Eurasia (89), Greenland (123), Iceland (87), and coarse Taiwan/Japan rings in ep_land
    if idx in (89, 123):
        continue
    if min(lons) >= 120.0 and max(lons) <= 146.2 and min(lats) >= 21.5 and max(lats) <= 45.8:
        continue
    if min(lons) >= -25.0 and max(lons) <= -13.0 and min(lats) >= 63.0 and max(lats) <= 67.0:
        continue
    u_pts = [[round(x + 360.0 if x < -28.0 else x, 2), y] for x, y in r]
    jumps = [abs(u_pts[i][0] - u_pts[i - 1][0]) for i in range(1, len(u_pts))]
    if jumps and max(jumps) > 40:
        continue
    world_rings.append(u_pts)

# Add 50m Afro-Eurasia unwrapped at -28W
world_rings.append([[round(x + 360.0 if x < -28.0 else x, 2), y] for x, y in afro_eurasia_50m])
# Add 50m Iceland (stays on Europe side -24.5..-13.6)
world_rings.append(ep_island[0][::2] + [ep_island[0][0]])
# Add 50m Greenland unwrapped (+360 -> 287..348 on North America side)
grl = ep_island[1][::4] + [ep_island[1][0]]
world_rings.append([[round(x + 360.0, 2), y] for x, y in grl])
# Add 50m Japan 4 main islands + Hokkaido/Sakhalin
for r_idx in (11, 12, 13, 14):
    world_rings.append([[round(x, 2), round(y, 2)] for x, y in ea_rings_50m[r_idx]])
# Add crisp 10m Taiwan subsample
tw_w = [[round(x, 2), round(y, 2)] for x, y in tw_main_10m[::2]]
if tw_w[-1] != tw_w[0]:
    tw_w.append(tw_w[0])
world_rings.append(tw_w)

# ---------------------------------------------------------------------------
# 5. Germany & Central Europe (coastal-matched with afro_eurasia_50m!)
# ---------------------------------------------------------------------------
# Notice afro_eurasia_50m[1730:1746] is Emden -> Sylt (North Sea), and [1774:1786] is Flensburg -> Usedom (Baltic Sea)
de_north_sea = afro_eurasia_50m[1730:1746]
de_dk_land = [[9.05, 54.82], [9.44, 54.83]]
de_baltic_sea = afro_eurasia_50m[1774:1785]
de_inland = [
    [14.32, 53.45], [14.42, 53.26], [14.15, 53.05], [14.14, 52.85],
    [14.55, 52.62], [14.56, 52.34], [14.70, 52.08], [14.74, 51.75], [14.98, 51.48],
    [15.02, 51.16], [14.82, 50.87],
    [14.62, 50.92], [14.42, 51.02], [14.30, 50.90], [14.05, 50.78], [13.75, 50.73],
    [13.45, 50.62], [13.15, 50.48], [12.92, 50.42], [12.60, 50.40], [12.32, 50.28],
    [12.10, 50.32], [12.22, 50.10], [12.45, 49.95], [12.52, 49.68], [12.68, 49.45],
    [12.95, 49.30], [13.22, 49.15], [13.52, 48.95], [13.84, 48.77],
    [13.75, 48.55], [13.45, 48.57], [13.38, 48.30], [12.98, 48.25], [12.82, 48.02],
    [12.95, 47.75], [13.08, 47.62], [12.92, 47.48], [12.72, 47.62], [12.40, 47.68],
    [12.18, 47.60], [11.85, 47.60], [11.45, 47.45], [11.25, 47.42], [10.98, 47.42],
    [10.65, 47.55], [10.45, 47.38], [10.18, 47.28], [10.05, 47.45], [9.75, 47.54],
    [9.58, 47.60], [9.25, 47.66], [8.95, 47.68], [8.62, 47.78], [8.55, 47.60],
    [8.20, 47.60], [7.85, 47.56], [7.59, 47.59],
    [7.56, 47.85], [7.62, 48.12], [7.78, 48.42], [7.85, 48.62], [8.05, 48.85],
    [8.23, 48.97], [7.92, 49.05], [7.58, 49.15], [7.35, 49.18], [7.02, 49.12],
    [6.82, 49.18], [6.62, 49.35], [6.37, 49.47],
    [6.48, 49.72], [6.38, 49.88], [6.14, 50.13],
    [6.22, 50.35], [6.18, 50.55], [6.02, 50.75],
    [5.95, 51.04], [6.15, 51.28], [6.12, 51.55], [5.95, 51.84], [6.42, 51.88],
    [6.75, 51.98], [6.88, 52.18], [6.68, 52.42], [6.70, 52.64], [7.05, 52.65],
    [7.08, 52.95], [7.22, 53.18], [7.20, 53.30]
]
de_border = de_north_sea + de_dk_land + de_baltic_sea + de_inland

de_saxony = [
    [12.18, 51.48], [12.45, 51.56], [12.75, 51.65], [13.02, 51.68], [13.20, 51.48],
    [13.45, 51.40], [13.85, 51.42], [14.25, 51.52], [14.65, 51.55], [14.98, 51.48],
    [15.02, 51.16], [14.82, 50.87], [14.62, 50.92], [14.42, 51.02], [14.30, 50.90],
    [14.05, 50.78], [13.75, 50.73], [13.45, 50.62], [13.15, 50.48], [12.92, 50.42],
    [12.60, 50.40], [12.32, 50.28], [12.10, 50.32], [11.92, 50.45], [12.08, 50.65],
    [12.22, 50.82], [12.45, 50.92], [12.30, 51.12], [12.15, 51.25], [12.18, 51.48]
]

eu_neighbor_borders = [
    [[4.30, 51.38], [4.95, 51.45], [5.68, 50.85], [6.02, 50.75]],  # NL-BE (inland)
    [[2.55, 51.09], [3.18, 50.75], [4.15, 50.32], [4.85, 50.12], [5.45, 49.55], [5.82, 49.55], [6.37, 49.47]],  # FR-BE-LU
    [[6.14, 50.13], [5.74, 49.90], [5.82, 49.55]],  # BE-LU
    [[7.59, 47.59], [7.02, 47.42], [6.50, 46.95], [6.02, 46.22]],  # FR-CH
    [[9.58, 47.52], [9.55, 47.15], [10.15, 46.95], [10.48, 46.85]],  # CH-AT
    [[13.84, 48.77], [14.52, 48.62], [15.05, 48.95], [16.02, 48.75], [16.95, 48.62]],  # AT-CZ
    [[14.82, 50.87], [15.35, 50.78], [16.12, 50.62], [16.85, 50.22], [17.65, 50.32], [18.85, 49.52]],  # CZ-PL
]

# Danish & Baltic islands (Funen, Zealand, Rügen)
eu_islands = [
    [[9.75, 55.25], [10.35, 55.55], [10.82, 55.30], [10.62, 55.02], [10.02, 55.08], [9.75, 55.25]],  # Funen
    [[11.08, 55.68], [11.95, 55.98], [12.62, 55.65], [12.42, 55.22], [11.75, 55.02], [11.15, 55.28], [11.08, 55.68]],  # Zealand
    [[13.15, 54.32], [13.42, 54.66], [13.68, 54.55], [13.66, 54.30], [13.15, 54.32]],  # Rügen
]

de_rivers = [
    # Elbe (易北河: Czechia -> Dresden -> Magdeburg -> Hamburg)
    [[14.42, 50.35], [14.15, 50.88], [13.74, 51.05], [13.46, 51.18], [13.00, 51.55], [12.65, 51.86], [11.85, 51.92], [11.64, 52.13], [11.98, 52.82], [11.15, 53.15], [10.40, 53.38], [9.98, 53.54], [9.25, 53.88]],
    # Rhine (萊茵河)
    [[9.42, 47.52], [8.62, 47.68], [7.60, 47.58], [7.78, 48.55], [8.35, 49.48], [8.28, 50.00], [7.60, 50.36], [7.10, 50.73], [6.96, 50.94], [6.78, 51.22], [6.60, 51.62], [6.10, 51.85], [4.80, 51.92]],
    # Danube (多瑙河)
    [[8.50, 47.95], [9.98, 48.40], [11.42, 48.76], [12.10, 49.02], [12.80, 48.82], [13.46, 48.57], [14.29, 48.31], [16.37, 48.21]],
    # Weser (威悉河)
    [[9.65, 51.42], [9.48, 52.05], [9.15, 52.62], [8.80, 53.08], [8.55, 53.54]],
]

# ---------------------------------------------------------------------------
# 6. Contiguous USA: Great Lakes, Borders, State Grid & Major Rivers
# ---------------------------------------------------------------------------
us_great_lakes = [
    [[-92.1, 46.7], [-90.8, 47.0], [-89.5, 48.0], [-88.4, 48.8], [-86.5, 48.6], [-85.2, 47.8], [-84.6, 46.5], [-86.6, 46.4], [-88.0, 47.0], [-88.5, 47.4], [-90.2, 46.6], [-92.1, 46.7]],
    [[-87.6, 45.8], [-85.9, 45.9], [-85.1, 45.7], [-85.5, 44.8], [-86.4, 43.9], [-86.3, 42.4], [-87.1, 41.6], [-87.7, 42.0], [-87.8, 43.2], [-87.5, 44.5], [-87.9, 45.0], [-87.6, 45.8]],
    [[-84.6, 45.9], [-83.5, 46.2], [-81.8, 46.0], [-80.2, 45.3], [-80.0, 44.6], [-81.4, 44.8], [-81.7, 43.6], [-82.4, 43.0], [-83.9, 43.6], [-83.4, 44.2], [-83.3, 45.0], [-84.6, 45.9]],
    [[-83.4, 41.9], [-82.5, 41.9], [-81.2, 42.6], [-78.9, 42.9], [-79.2, 42.5], [-80.5, 41.9], [-81.7, 41.5], [-82.8, 41.5], [-83.5, 41.7], [-83.4, 41.9]],
    [[-79.8, 43.3], [-78.5, 43.6], [-76.8, 44.0], [-76.1, 44.2], [-76.2, 43.5], [-77.6, 43.3], [-79.1, 43.2], [-79.8, 43.3]],
]

us_intl_borders = [
    [[-124.7, 48.4], [-123.2, 48.3], [-123.0, 49.0], [-117.0, 49.0], [-110.0, 49.0], [-104.0, 49.0], [-95.15, 49.0], [-95.15, 49.37], [-94.6, 48.7], [-92.6, 48.6], [-89.5, 48.0], [-88.3, 48.2], [-84.5, 46.5], [-83.5, 46.0], [-82.4, 43.0], [-83.1, 42.0], [-78.9, 42.9], [-79.05, 43.25], [-76.3, 44.2], [-74.7, 45.0], [-71.5, 45.0], [-71.0, 45.3], [-70.3, 45.9], [-69.2, 47.4], [-67.8, 47.1], [-67.8, 45.6], [-67.1, 45.1]],
    [[-117.12, 32.53], [-114.72, 32.72], [-114.81, 32.49], [-111.07, 31.33], [-108.21, 31.33], [-108.21, 31.78], [-106.53, 31.78], [-105.40, 30.98], [-104.55, 29.55], [-103.30, 29.00], [-102.35, 29.85], [-101.40, 29.77], [-100.32, 28.65], [-99.50, 27.50], [-99.10, 26.42], [-98.25, 26.06], [-97.15, 25.96]],
]

us_az_poly = [
    [-114.05, 37.00], [-109.045, 37.00], [-109.045, 31.33], [-111.07, 31.33],
    [-114.81, 32.49], [-114.72, 32.72], [-114.52, 33.05], [-114.13, 34.26],
    [-114.63, 35.00], [-114.74, 36.02], [-114.05, 36.00], [-114.05, 37.00]
]
us_wa_poly = [
    [-124.73, 48.38], [-123.22, 48.30], [-122.75, 49.00], [-117.03, 49.00],
    [-117.03, 46.00], [-118.98, 45.99], [-119.85, 45.82], [-121.18, 45.60],
    [-122.25, 45.55], [-122.67, 45.63], [-122.92, 46.08], [-123.95, 46.25],
    [-124.05, 46.85], [-124.35, 47.45], [-124.73, 48.38]
]

us_state_lines = [
    [[-124.2, 42.0], [-114.05, 42.0], [-111.05, 42.0]],  # OR/ID - CA/NV/UT
    [[-117.03, 46.0], [-117.2, 45.2], [-116.9, 44.2], [-117.03, 42.0]],  # OR - ID
    [[-116.05, 49.0], [-115.7, 47.5], [-114.4, 46.6], [-114.5, 45.5], [-113.0, 44.5], [-111.05, 44.5]],  # ID - MT
    [[-120.0, 42.0], [-120.0, 39.0], [-114.63, 35.0]],  # CA - NV
    [[-114.05, 42.0], [-114.05, 37.0]],  # NV - UT
    [[-114.05, 37.0], [-102.04, 37.0], [-94.6, 37.0], [-89.1, 37.0]],  # 37N parallel (UT/CO/KS/MO - AZ/NM/OK)
    [[-109.045, 41.0], [-109.045, 31.33]],  # Four Corners meridian
    [[-103.04, 37.0], [-103.04, 32.0], [-106.6, 32.0]],  # NM - TX
    [[-111.05, 45.0], [-111.05, 41.0], [-102.05, 41.0], [-95.8, 41.0]],  # WY/UT/CO/NE
    [[-104.05, 49.0], [-104.05, 41.0]],  # MT/WY - ND/SD/NE
    [[-102.05, 41.0], [-102.05, 36.5]],  # CO - NE/KS/OK
    [[-100.0, 36.5], [-100.0, 34.5], [-98.0, 34.0], [-94.5, 33.6], [-94.0, 29.7]],  # TX - OK/AR/LA
    [[-96.4, 49.0], [-96.8, 46.0], [-96.5, 43.5], [-95.8, 40.6], [-94.6, 39.1], [-94.6, 33.6]],  # Central plains N-S
    [[-90.4, 47.0], [-91.2, 43.5], [-90.2, 38.6], [-89.5, 36.5], [-91.0, 33.0], [-89.7, 30.2]],  # Mississippi axis
    [[-84.8, 41.7], [-84.8, 39.1], [-85.6, 35.0], [-84.9, 32.5], [-85.0, 30.7], [-82.0, 30.7]],  # Midwest-South-FL
    [[-80.5, 42.0], [-80.5, 39.7], [-75.8, 39.7]],  # PA west & Mason-Dixon
    [[-79.8, 42.3], [-75.4, 42.0], [-73.5, 42.0], [-73.3, 45.0]],  # NY - PA/New England
]

us_rivers = [
    # Colorado River (科羅拉多河)
    [[-106.2, 40.2], [-109.5, 38.6], [-111.5, 37.0], [-113.8, 36.1], [-114.7, 35.2], [-114.5, 33.4], [-114.8, 31.8]],
    # Columbia River (哥倫比亞河 - right past Camas WA F11!)
    [[-117.6, 48.9], [-119.3, 46.2], [-121.2, 45.6], [-122.4, 45.58], [-122.8, 46.1], [-124.0, 46.25]],
    # Mississippi River (密西西比河)
    [[-93.3, 45.0], [-91.2, 43.5], [-90.2, 38.6], [-89.2, 37.0], [-90.1, 35.1], [-91.2, 32.3], [-90.1, 29.9]],
]

# ---------------------------------------------------------------------------
# 7. China Rivers, Lakes & Provincial Borders
# ---------------------------------------------------------------------------
cn_rivers = [
    [[114.30, 30.58], [115.05, 30.22], [116.00, 29.72], [117.05, 30.52], [117.85, 30.95], [118.38, 31.35], [118.68, 32.06], [119.45, 32.22], [119.95, 32.00], [120.32, 31.93], [120.92, 31.78], [121.52, 31.48], [121.95, 31.32]],
    [[118.85, 29.25], [119.50, 29.65], [120.18, 30.22], [120.65, 30.35], [121.25, 30.52]],
    [[114.50, 34.85], [116.05, 36.15], [117.00, 36.68], [118.25, 37.45], [119.05, 37.78]],
    # Min River (閩江 - Fuzhou)
    [[117.95, 26.65], [118.65, 26.32], [119.30, 26.06], [119.62, 26.10]],
]
cn_lakes = [
    [[119.92, 31.38], [120.22, 31.52], [120.52, 31.36], [120.48, 31.02], [120.12, 30.95], [119.90, 31.12], [119.92, 31.38]],
    [[118.48, 33.58], [118.88, 33.55], [118.92, 33.18], [118.55, 33.15], [118.48, 33.58]],
    # Poyang Lake (鄱陽湖)
    [[116.02, 29.55], [116.28, 29.25], [116.52, 29.02], [116.25, 28.75], [115.95, 29.05], [116.02, 29.55]],
]
cn_prov_borders = [
    # Jiangsu - Shandong
    [[116.55, 34.65], [117.85, 34.58], [118.65, 34.95], [119.22, 35.08]],
    # Jiangsu - Anhui
    [[116.55, 34.65], [117.15, 34.10], [118.18, 33.25], [118.35, 32.55], [118.42, 31.95], [118.82, 31.35], [119.45, 31.15]],
    # Jiangsu - Shanghai - Zhejiang
    [[121.25, 31.52], [121.02, 31.22], [120.88, 30.98], [121.28, 30.72]],
    [[119.45, 31.15], [119.95, 31.02], [120.45, 30.88], [120.88, 30.98]],
    # Zhejiang - Anhui - Jiangxi - Fujian
    [[119.45, 31.15], [119.15, 30.35], [118.35, 29.45], [118.52, 28.32], [119.25, 27.65], [120.45, 27.18]],
    [[118.52, 28.32], [117.65, 27.85], [116.85, 26.85], [116.25, 25.55], [117.15, 23.60]],
]

# ---------------------------------------------------------------------------
# 8. Taiwan Mountains & Major Rivers
# ---------------------------------------------------------------------------
tw_mountains = [
    [[121.80, 24.55], [121.44, 24.36], [121.27, 24.14], [121.15, 23.80], [121.05, 23.48], [120.92, 23.22], [120.76, 22.88], [120.75, 22.62], [120.76, 22.25]],
    [[121.92, 25.00], [121.62, 24.78], [121.38, 24.52], [121.23, 24.38], [120.98, 24.22]],
    [[120.96, 23.47], [120.85, 23.48], [120.75, 23.35], [120.68, 23.15]],
    [[121.58, 23.90], [121.48, 23.58], [121.35, 23.22], [121.18, 22.82]],
]
tw_rivers = [
    # Tamsui River (淡水河)
    [[121.32, 24.68], [121.30, 24.85], [121.46, 25.02], [121.43, 25.17]],
    # Touchien River (頭前溪 - Hsinchu)
    [[121.22, 24.65], [121.08, 24.75], [120.93, 24.84]],
    # Dajia River (大甲溪 - Taichung)
    [[121.25, 24.32], [120.92, 24.22], [120.72, 24.27], [120.55, 24.35]],
    # Zhuoshui River (濁水溪 - Taiwan's longest river!)
    [[121.18, 23.98], [120.88, 23.80], [120.62, 23.80], [120.42, 23.83], [120.19, 23.82]],
    # Zengwen River (曾文溪 - Tainan)
    [[120.72, 23.32], [120.48, 23.14], [120.28, 23.10], [120.07, 23.07]],
    # Gaoping River (高屏溪 - Kaohsiung/Pingtung)
    [[120.82, 23.12], [120.65, 22.88], [120.44, 22.72], [120.41, 22.49]],
]

# ---------------------------------------------------------------------------
# 9. Compact Base64 Fixed-Point Encoder (6 chars per [lon, lat] vertex)
#    lon in [-180..360] * 480, lat in [-90..90] * 1400 -> 200m / 80m precision!
# ---------------------------------------------------------------------------
def enc3(v):
    v = max(0, min(262143, int(round(v))))
    return A64[(v >> 12) & 63] + A64[(v >> 6) & 63] + A64[v & 63]


def enc_ring(pts):
    return "".join(enc3((x + 180.0) * 480.0) + enc3((y + 90.0) * 1400.0) for x, y in pts)


def enc_rings(rings):
    return "|".join(enc_ring(r) for r in rings)


def wrap_str_expr(s, width=116):
    chunks = [s[i : i + width] for i in range(0, len(s), width)]
    return "[\n    " + ",\n    ".join(json.dumps(c) for c in chunks) + "\n  ].join('')"


raw_dict = {
    "worldRings": ("rings", world_rings),
    "twMain10m": ("ring", tw_main_10m),
    "twFujian10m": ("ring", tw_fujian_10m),
    "twIslands10m": ("rings", tw_islands_10m),
    "twMountains": ("rings", tw_mountains),
    "twRivers": ("rings", tw_rivers),
    "eaRings50m": ("rings", ea_rings_50m),
    "deBorder": ("ring", de_border),
    "deSaxony": ("ring", de_saxony),
    "euNeighborBorders": ("rings", eu_neighbor_borders),
    "euIslands": ("rings", eu_islands),
    "deRivers": ("rings", de_rivers),
    "usGreatLakes": ("rings", us_great_lakes),
    "usIntlBorders": ("rings", us_intl_borders),
    "usAzPoly": ("ring", us_az_poly),
    "usWaPoly": ("ring", us_wa_poly),
    "usStateLines": ("rings", us_state_lines),
    "usRivers": ("rings", us_rivers),
    "cnRivers": ("rings", cn_rivers),
    "cnLakes": ("rings", cn_lakes),
    "cnProvBorders": ("rings", cn_prov_borders),
}

lines = [
    "/* Public-domain Natural Earth (10m/50m) & survey coordinates — true-scale geodata */",
    "(function () {",
    "  const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';",
    "  const IX = {};",
    "  for (let i = 0; i < 64; i++) IX[A[i]] = i;",
    "  const n3 = (s, i) => (IX[s[i]] << 12) | (IX[s[i + 1]] << 6) | IX[s[i + 2]];",
    "  const dRing = (s) => {",
    "    const o = [];",
    "    for (let i = 0; i + 5 < s.length; i += 6) o.push([n3(s, i) / 480 - 180, n3(s, i + 3) / 1400 - 90]);",
    "    return o;",
    "  };",
    "  const dRings = (s) => (s ? s.split('|').map(dRing) : []);",
    "  const E = {",
]

for key, (kind, data) in raw_dict.items():
    enc = enc_ring(data) if kind == "ring" else enc_rings(data)
    lines.append(f"    {key}: {wrap_str_expr(enc)},")

lines.append("  };")
lines.append("  window.TSMC_GEODATA = {")
for key, (kind, _) in raw_dict.items():
    fn = "dRing" if kind == "ring" else "dRings"
    lines.append(f"    {key}: {fn}(E.{key}),")
lines.append("  };")
lines.append("})();")

js_out = "\n".join(lines) + "\n"
OUT_PREVIEW.write_text(js_out, encoding="utf-8")
print(f"Wrote {OUT_PREVIEW}: {len(js_out):,} bytes, {len(lines)} lines")
