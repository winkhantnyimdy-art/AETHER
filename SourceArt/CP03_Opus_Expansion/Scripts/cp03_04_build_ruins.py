"""CP03-04 Ancient Ruins Asset Pack builder.
Creates 6 stylized low-poly ancient ruin assets reclaimed by nature:
1. AE_RUIN_BrokenStoneArch
2. AE_RUIN_MossyPillars
3. AE_RUIN_AncientShrine
4. AE_RUIN_CarvedStoneMarkers
5. AE_RUIN_RuinedWallSections
6. AE_RUIN_StoneLanterns
"""
import sys, math, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Scripts')
from ae_common import *

OUT_DIR = ROOT / 'Ruins'
OUT_DIR.mkdir(parents=True, exist_ok=True)
PACK_BLEND = OUT_DIR / 'AETHER_CP03_04_RuinsPack_v001.blend'

reset()
asset_coll = collection('AE_CP03_Ruins_Assets')
stage_coll = collection('PREVIEW_Staging')

# ------------------------------------------------------------------ shared Ancient Ruins palette (weathered warm-gray/sandstone, moss, subtle carvings)
M = dict(
    stone_light=mat('AE_RUIN_Stone_WarmLimestone', '#9E9589', 0.86, '#827A6E', 0.5, 5.0),
    stone_mid=mat('AE_RUIN_Stone_WeatheredAshlar', '#837B70', 0.88, '#6A6359', 0.55, 5.5),
    stone_dark=mat('AE_RUIN_Stone_DeepBasalt', '#625C54', 0.90, '#4B4640', 0.5, 6.5),
    carve_gold=mat('AE_RUIN_Carving_MutedOchre', '#C89D66', 0.72, '#A67E4C', 0.45, 8.0),
    carve_teal=mat('AE_RUIN_Carving_AncientTeal', '#528B86', 0.78, '#3F6E6A', 0.4, 8.0),
    carve_rose=mat('AE_RUIN_Carving_FadedRose', '#C46870', 0.80, '#A25057', 0.4, 8.0),
    moss=mat('AE_RUIN_Moss_ReclaimedGreen', '#688350', 0.90, '#50683C', 0.5, 6.0),
    moss_light=mat('AE_RUIN_Moss_WarmOlive', '#849C62', 0.88, '#6B824C', 0.45, 6.5),
    root=mat('AE_RUIN_Vine_AncientRoot', '#6B4F3B', 0.86, '#523B2B', 0.5, 7.0),
    soil=mat('AE_RUIN_Earth_ForestFloor', '#564537', 0.94, '#423429', 0.5, 7.0),
    glow=mat('AE_RUIN_Lantern_SunsetGlow', '#FFDF9E', 0.25, emit='#FFA948', emit_str=3.0),
)


def diamond_relief(mb, center, radius, th, normal_dir, mat_outer, mat_inner=None):
    """Add a subtle geometric diamond relief carving on a stone face."""
    pts = [(0, radius, 0), (-radius, 0, 0), (0, -radius, 0), (radius, 0, 0)]
    pts_in = [(0, radius * 0.62, 0), (-radius * 0.62, 0, 0), (0, -radius * 0.62, 0), (radius * 0.62, 0, 0)]
    r_b = [Vector((p[0], p[1], 0)) for p in pts]
    r_t = [Vector((p[0], p[1], th)) for p in pts]
    ri_b = [Vector((p[0], p[1], 0)) for p in pts_in]
    ri_t = [Vector((p[0], p[1], th)) for p in pts_in]
    vf = loft([ri_b, r_b, r_t, ri_t, ri_b], True, False, False)
    mb.add(orient(vf, center, normal_dir, (0, 0, 1)), mat_outer, False)
    if mat_inner:
        dot = lathe([(0, 0), (radius * 0.28, 0), (radius * 0.28, th), (0, th)], 4)
        mb.add(orient(dot, center, normal_dir, (0, 0, 1)), mat_inner, False)


def ring_relief(mb, center, r_out, r_in, th, normal_dir, mat_ring, mat_dot=None):
    """Add a concentric circle relief carving on a stone face."""
    vf = band(r_in, r_out, th, 20, 0.001)
    mb.add(orient(vf, center, normal_dir, (0, 0, 1)), mat_ring, True)
    if mat_dot:
        dot = lathe([(0, 0), (r_in * 0.52, 0), (r_in * 0.52, th), (0, th)], 16)
        mb.add(orient(dot, center, normal_dir, (0, 0, 1)), mat_dot, True)


# ------------------------------------------------------------------ 1. AE_RUIN_BrokenStoneArch
def build_broken_stone_arch(loc=(0, 0, 0)):
    mb = MB()
    SPAN = 3.2
    PIER_H = 2.45
    ARCH_R = SPAN * 0.5

    # Twin stepped plinths & coursed stone piers (x = ±1.60 m)
    for side in (-1, 1):
        px = side * ARCH_R
        # Earth & moss base bed
        mb.add(ico(1.0, 1, (px, 0, 0.08), (0.92, 0.85, 0.12), jit=0.02, seed=10 + side), M['soil'], True)
        # Stepped plinth
        mb.add(box((1.22, 1.18, 0.34), (px, 0, 0.17), bevel=0.04, seg=1, jit=0.012, seed=12 + side), M['stone_dark'], True)
        mb.add(box((1.02, 0.98, 0.28), (px, 0, 0.46), bevel=0.035, seg=1, jit=0.010, seed=14 + side), M['stone_mid'], True)
        # 4 stacked ashlar pier blocks + impost capital at z = PIER_H
        for k in range(4):
            bz = 0.60 + k * 0.42 + 0.21
            w = lerp(0.88, 0.78, k / 3)
            smat = M['stone_light'] if (k + (0 if side < 0 else 1)) % 2 == 0 else M['stone_mid']
            mb.add(box((w, 0.84, 0.40), (px + 0.015 * math.sin(k * 2), 0, bz),
                       rot=(0, 0, 0.02 * math.cos(k + side)), bevel=0.03, seg=1, jit=0.008, seed=20 + side * 5 + k), smat, True)
        # Molded impost cornice block at z = PIER_H
        mb.add(box((0.98, 0.94, 0.24), (px, 0, PIER_H), bevel=0.03, seg=1, jit=0.008, seed=35 + side), M['stone_light'], True)
        # Subtle geometric diamond relief on front & back of pier
        for sy in (-1, 1):
            diamond_relief(mb, (px, sy * 0.425, 1.52), 0.22, 0.018, (0, sy, 0), M['carve_gold'], M['carve_teal'])
        # Moss blanket on plinth ledge & impost cap
        mb.add(ico(1.0, 1, (px + side * 0.28, -0.25, 0.62), (0.34, 0.28, 0.09), jit=0.015, seed=40 + side), M['moss'], True)
        mb.add(ico(1.0, 1, (px, 0.05, PIER_H + 0.14), (0.42, 0.38, 0.10), jit=0.015, seed=42 + side), M['moss_light'], True)

    # Arch voussoir stones with a wide open fractured gap at the upper-right crown:
    # Left side rises from pi-0.12 to pi*0.58 (just left of the apex); right side stops low at pi*0.18!
    left_angles = [lerp(math.pi - 0.12, math.pi * 0.58, i / 4) for i in range(5)]
    right_angles = [lerp(0.10, math.pi * 0.18, i / 1) for i in range(2)]
    for idx, ang in enumerate(left_angles + right_angles):
        cx = math.cos(ang) * ARCH_R
        cz = PIER_H + 0.12 + math.sin(ang) * ARCH_R
        # Tangent rotation around Y so wedge aligns with the arch curve
        rot_y = -(ang - math.pi * 0.5)
        smat = M['stone_light'] if idx % 2 == 0 else M['stone_mid']
        mb.add(box((0.46, 0.78, 0.54), (cx, 0, cz), rot=(0, rot_y, 0), bevel=0.032, seg=1, jit=0.010, seed=60 + idx), smat, True)
        if idx in (2, 4, 5, 7):
            mb.add(ico(1.0, 1, (cx, 0, cz + 0.26), (0.28, 0.32, 0.09), jit=0.015, seed=80 + idx), M['moss'], True)

    # Creeping root/vine climbing up the left pier
    vine_pts = resample([(-1.95, -0.35, 0.05), (-1.78, -0.44, 0.95), (-1.58, -0.45, 1.85), (-1.35, -0.42, 2.75)], 10)
    mb.add(tube(vine_pts, [lerp(0.085, 0.032, i / 9) for i in range(10)], 8, True), M['root'], True)

    # Fallen keystone & broken arch blocks resting on mossy earth below the gap (x = 0.15..0.95)
    mb.add(ico(1.0, 1, (0.45, -0.05, 0.07), (0.95, 0.75, 0.10), jit=0.02, seed=91), M['moss'], True)
    mb.add(box((0.56, 0.74, 0.48), (0.35, -0.08, 0.24), rot=(0.12, -0.28, 0.35), bevel=0.035, seg=1, jit=0.012, seed=92), M['stone_light'], True)
    diamond_relief(mb, (0.35, -0.45, 0.26), 0.16, 0.016, (0.1, -0.98, 0.15), M['carve_gold'])
    mb.add(box((0.44, 0.62, 0.38), (0.88, 0.18, 0.19), rot=(-0.15, 0.22, -0.42), bevel=0.03, seg=1, jit=0.010, seed=93), M['stone_mid'], True)
    mb.add(ico(1.0, 1, (0.38, -0.05, 0.48), (0.28, 0.24, 0.08), jit=0.015, seed=94), M['moss_light'], True)

    ob = mb.build('AE_RUIN_BrokenStoneArch', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 2. AE_RUIN_MossyPillars
def build_mossy_pillars(loc=(0, 0, 0)):
    mb = MB()
    # Shared mossy stone pavement foundation & soil mounds
    mb.add(ico(1.0, 2, (0, 0, 0.08), (1.85, 1.15, 0.12), jit=0.025, seed=1), M['soil'], True)
    for px, py, sx, sy, sd in [(-1.18, 0.0, 0.98, 0.98, 2), (0.05, 0.12, 0.94, 0.94, 3), (1.18, -0.08, 0.90, 0.90, 4)]:
        mb.add(box((sx, sy, 0.26), (px, py, 0.13), rot=(0, 0, 0.06 * sd), bevel=0.035, seg=1, jit=0.01, seed=sd), M['stone_dark'], True)

    def add_drum(x, y, z_bot, h, r, tilt=(0, 0, 0), smat=M['stone_light'], sd=1):
        prof = [(r * 1.02, 0.0), (r * 0.98, h * 0.15), (r * 0.98, h * 0.85), (r * 1.02, h)]
        v, f = lathe(prof, 10, rfun=lambda t, z, rr: rr * (1 + 0.035 * math.cos(10 * t)))
        v = jitter(v, 0.008, 2.5, sd)
        mb.add((xf(v, (x, y, z_bot), tilt), f), smat, False)

    # Pillar 1 (Left, x=-1.18): Tall standing column (3.75 m) with carved band, capital & lush mossy crown
    p1x, p1y = -1.18, 0.0
    pb_v, pb_f = lathe([(0, 0.24), (0.48, 0.24), (0.46, 0.42), (0.38, 0.52), (0.0, 0.52)], 10)
    mb.add((xf(pb_v, (p1x, p1y, 0)), pb_f), M['stone_mid'], False)
    for k in range(5):
        add_drum(p1x, p1y, 0.50 + k * 0.54, 0.53, lerp(0.36, 0.31, k / 4),
                 tilt=(0.01 * (k % 2), -0.01, k * 0.2), smat=M['stone_light'] if k % 2 == 0 else M['stone_mid'], sd=10 + k)
    # Carved gold geometric collar ring on Pillar 1
    cv, cf = band(0.31, 0.365, 0.14, 12, 0.008)
    mb.add((xf(cv, (p1x, p1y, 2.05)), cf), M['carve_gold'], False)
    # Stepped capital + thick moss cap at top of Pillar 1 (z = 3.20..3.78 m)
    mb.add(box((0.84, 0.84, 0.28), (p1x, p1y, 3.32), bevel=0.035, seg=1, jit=0.01, seed=19), M['stone_light'], True)
    mb.add(ico(1.0, 2, (p1x, p1y, 3.56), (0.48, 0.46, 0.20), jit=0.025, seed=20), M['moss'], True)

    # Pillar 2 (Center, x=0.05, y=0.12): Mid-height fractured column (2.15 m) + fallen top drum on the ground in front
    p2x, p2y = 0.05, 0.12
    for k in range(3):
        add_drum(p2x, p2y, 0.24 + k * 0.56, 0.55, lerp(0.36, 0.33, k / 2),
                 tilt=(-0.02, 0.03 * (k == 2), k * 0.4), smat=M['stone_mid'] if k % 2 == 0 else M['stone_light'], sd=30 + k)
    mb.add(ico(1.0, 2, (p2x, p2y, 1.96), (0.36, 0.34, 0.14), jit=0.02, seed=35), M['moss_light'], True)
    # Fallen drum & broken capital lying in front (y = -0.52)
    add_drum(0.18, -0.55, 0.34, 0.62, 0.32, tilt=(math.radians(82), math.radians(18), math.radians(-28)), smat=M['stone_light'], sd=38)
    mb.add(ico(1.0, 1, (0.22, -0.42, 0.64), (0.28, 0.22, 0.09), jit=0.015, seed=39), M['moss'], True)

    # Pillar 3 (Right, x=1.18, y=-0.08): Low weathered stump (1.22 m) wrapped in roots & moss
    p3x, p3y = 1.18, -0.08
    for k in range(2):
        add_drum(p3x, p3y, 0.24 + k * 0.48, 0.47, 0.35 - k * 0.02, tilt=(0.03, -0.02, k * 0.5), smat=M['stone_mid'], sd=50 + k)
    mb.add(ico(1.0, 2, (p3x, p3y, 1.24), (0.39, 0.37, 0.16), jit=0.02, seed=55), M['moss'], True)
    root_pts = resample([(p3x + 0.48, p3y - 0.32, 0.04), (p3x + 0.36, p3y - 0.18, 0.58), (p3x + 0.12, p3y + 0.28, 1.15)], 8)
    mb.add(tube(root_pts, [lerp(0.08, 0.035, i / 7) for i in range(8)], 8, True), M['root'], True)

    ob = mb.build('AE_RUIN_MossyPillars', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 3. AE_RUIN_AncientShrine
def build_ancient_shrine(loc=(0, 0, 0)):
    mb = MB()
    # Two-tier octagonal stone dais platform + front steps
    for r_tier, z0, z1, smat in ((1.55, 0.0, 0.26, M['stone_dark']), (1.22, 0.24, 0.50, M['stone_mid'])):
        v, f = lathe([(0, z0), (r_tier, z0), (r_tier * 0.97, z1), (0, z1)], 8, phase=math.pi / 8)
        mb.add((jitter(v, 0.01, 2.0, int(r_tier * 10)), f), smat, False)
    # Front stair steps (-Y)
    for k in range(3):
        mb.add(box((0.92, 0.36, 0.16), (0, -1.18 - (2 - k) * 0.28, 0.08 + k * 0.15), bevel=0.025, seg=1), M['stone_light'], True)

    # 4 corner tapered stone pillars supporting an ancient lintel ring & pyramidal shrine roof
    H_COL = 2.15
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * 0.72, sy * 0.72
            mb.add(box((0.34, 0.34, 0.22), (px, py, 0.60), bevel=0.025, seg=1), M['stone_dark'], True)
            # Column shaft (front-right column has a chipped notch for organic ruin asymmetry)
            mb.add(box((0.25, 0.25, H_COL - 0.68), (px, py, 0.70 + (H_COL - 0.68) * 0.5),
                       bevel=0.025, seg=1, jit=0.008, seed=10 + sx * 3 + sy), M['stone_light'], True)
            mb.add(box((0.36, 0.36, 0.20), (px, py, H_COL + 0.08), bevel=0.025, seg=1), M['stone_mid'], True)

    # Stone architrave lintel beams + stepped pyramidal canopy roof (z = 2.18..3.45 m)
    for sy in (-1, 1):
        mb.add(box((1.86, 0.32, 0.26), (0, sy * 0.72, H_COL + 0.30), bevel=0.03, seg=1, jit=0.01, seed=20 + sy), M['stone_mid'], True)
    for sx in (-1, 1):
        mb.add(box((0.32, 1.86, 0.26), (sx * 0.72, 0, H_COL + 0.30), bevel=0.03, seg=1, jit=0.01, seed=25 + sx), M['stone_mid'], True)

    # Stepped pyramidal stone roof with carved finial & overgrown moss cushions
    roof_prof = [
        (1.38, H_COL + 0.42),
        (1.32, H_COL + 0.62),
        (0.96, H_COL + 0.92),
        (0.54, H_COL + 1.18),
        (0.18, H_COL + 1.36),
        (0.0,  H_COL + 1.52),
    ]
    rv, rf = lathe(roof_prof, 4, phase=math.pi / 4)
    mb.add((jitter(rv, 0.015, 1.8, 33), rf), M['stone_light'], False)
    # Front pediment geometric relief
    diamond_relief(mb, (0, -0.88, H_COL + 0.30), 0.16, 0.018, (0, -1, 0), M['carve_gold'], M['carve_teal'])

    # Central sacred altar pedestal + ancient carved relic monolith with glowing/teal inlays
    mb.add(box((0.62, 0.62, 0.68), (0, 0, 0.84), bevel=0.03, seg=1), M['stone_dark'], True)
    mb.add(box((0.72, 0.72, 0.14), (0, 0, 1.22), bevel=0.02, seg=1), M['stone_light'], True)
    # Relic monolith crystal/stele + floating/mounted stone ring
    relic_v, relic_f = lathe([(0, 1.28), (0.18, 1.32), (0.22, 1.68), (0.14, 1.98), (0, 2.12)], 6)
    mb.add((relic_v, relic_f), M['carve_teal'], False)
    ring_relief(mb, (0, -0.18, 1.65), 0.14, 0.08, 0.025, (0, -1, 0), M['carve_gold'], M['glow'])

    # Moss blankets draped over roof slopes and dais corners
    for pos, sc, sd in [
        ((-0.55, -0.45, H_COL + 0.72), (0.48, 0.42, 0.14), 41),
        ((0.48,  0.38,  H_COL + 0.82), (0.52, 0.44, 0.15), 42),
        ((0.0,   0.0,   H_COL + 1.38), (0.32, 0.32, 0.14), 43),
        ((-0.95, -0.85, 0.52),         (0.38, 0.32, 0.10), 44),
        ((0.92,  -0.78, 0.52),         (0.34, 0.28, 0.09), 45),
    ]:
        mb.add(ico(1.0, 2, pos, sc, jit=0.02, seed=sd), M['moss'] if sd % 2 else M['moss_light'], True)

    ob = mb.build('AE_RUIN_AncientShrine', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 4. AE_RUIN_CarvedStoneMarkers
def build_carved_stone_markers(loc=(0, 0, 0)):
    mb = MB()
    # Mossy earth & stone slab foundation bed
    mb.add(ico(1.0, 2, (0, 0, 0.08), (1.32, 0.92, 0.12), jit=0.02, seed=1), M['moss'], True)
    mb.add(box((1.55, 0.95, 0.22), (0, 0, 0.11), bevel=0.04, seg=1, jit=0.012, seed=2), M['stone_dark'], True)

    def add_stele(cx, cy, w_bot, w_top, d, h, yaw=0.0, roll=0.0, smat=M['stone_light'], sd=1):
        # Tapered hexagonal-top monolith stele
        rings = [
            superellipse(12, w_bot * 0.5, d * 0.5, 3.5, 0.18),
            superellipse(12, w_bot * 0.48, d * 0.48, 3.5, h * 0.45),
            superellipse(12, w_top * 0.5, d * 0.44, 3.5, h * 0.86),
            superellipse(12, w_top * 0.22, d * 0.32, 2.5, h),
            [Vector((0, 0, h + 0.04))],
        ]
        v, f = loft(rings, True, True, False)
        v = jitter(v, 0.008, 2.5, sd)
        mb.add((xf(v, (cx, cy, 0), (0, roll, yaw)), f), smat, False)

    # 1. Central Hero Stele (height 2.08 m) with carved diamond & concentric circle reliefs (echoing Young Explorer symbols!)
    add_stele(0.0, 0.05, 0.68, 0.52, 0.30, 2.04, yaw=0.04, roll=-0.02, smat=M['stone_light'], sd=10)
    diamond_relief(mb, (0.0, -0.10, 1.42), 0.18, 0.020, (0, -1, 0), M['carve_rose'], M['carve_gold'])
    ring_relief(mb, (0.0, -0.10, 0.88), 0.15, 0.085, 0.020, (0, -1, 0), M['carve_teal'], M['carve_gold'])
    # Back carvings too so all angles read richly
    diamond_relief(mb, (0.0, 0.20, 1.25), 0.16, 0.018, (0, 1, 0), M['carve_gold'], M['carve_teal'])

    # 2. Left Tilted Companion Marker (height 1.38 m)
    add_stele(-0.78, -0.08, 0.48, 0.36, 0.24, 1.36, yaw=0.22, roll=-0.10, smat=M['stone_mid'], sd=20)
    diamond_relief(mb, (-0.75, -0.20, 0.86), 0.12, 0.016, (-0.22, -0.97, 0.05), M['carve_gold'])

    # 3. Right Weathered Marker (height 1.15 m)
    add_stele(0.76, -0.05, 0.46, 0.38, 0.24, 1.12, yaw=-0.25, roll=0.12, smat=M['stone_mid'], sd=30)
    ring_relief(mb, (0.73, -0.17, 0.72), 0.11, 0.06, 0.016, (0.25, -0.96, 0.05), M['carve_teal'])

    # Moss caps on top of the stelae & offering stones at base
    for pos, sc, sd in [
        ((0.02, 0.05, 2.06), (0.22, 0.16, 0.07), 41),
        ((-0.84, -0.08, 1.36), (0.20, 0.15, 0.07), 42),
        ((0.82, -0.05, 1.12), (0.20, 0.15, 0.07), 43),
        ((-0.38, -0.35, 0.24), (0.24, 0.18, 0.12), 44),
        ((0.42, -0.32, 0.22), (0.20, 0.16, 0.10), 45),
    ]:
        mb.add(ico(1.0, 1, pos, sc, jit=0.015, seed=sd), M['moss_light'] if sd < 44 else M['stone_light'], True)

    ob = mb.build('AE_RUIN_CarvedStoneMarkers', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 5. AE_RUIN_RuinedWallSections
def build_ruined_wall_sections(loc=(0, 0, 0)):
    mb = MB()
    # Continuous stepped stone footing along main wall (X: -2.35..2.35) + short return corner at left (Y: 0..1.15)
    mb.add(box((4.85, 0.82, 0.32), (0.0, 0.0, 0.16), bevel=0.04, seg=1, jit=0.012, seed=1), M['stone_dark'], True)
    mb.add(box((0.82, 1.25, 0.32), (-2.02, 0.55, 0.16), bevel=0.04, seg=1, jit=0.012, seed=2), M['stone_dark'], True)

    # Coursed ashlar wall blocks with organic stepped ruin silhouette (tall on left/center around window, stepping down to right)
    # Course 1 (z = 0.32..0.82) — full length
    for k, (x, w) in enumerate([(-1.75, 1.22), (-0.42, 1.32), (0.92, 1.28), (1.98, 0.78)]):
        mb.add(box((w, 0.64, 0.48), (x, 0, 0.56), bevel=0.03, seg=1, jit=0.01, seed=10 + k),
               M['stone_mid'] if k % 2 == 0 else M['stone_light'], True)
    # Carved geometric frieze string-course at z = 0.85
    mb.add(box((4.15, 0.70, 0.14), (-0.28, 0, 0.86), bevel=0.02, seg=1), M['carve_gold'], True)

    # Courses 2..4 framing an ancient arched window opening at x = -0.35 (z = 0.94..2.35)
    # Left wall pier (x = -2.35..-0.95) up to z = 2.62 m + short L-return corner
    for c_i, (x, y, sx, sy, zc, h, smat) in enumerate([
        (-1.68, 0.0,  1.32, 0.62, 1.18, 0.50, M['stone_light']),
        (-1.62, 0.0,  1.20, 0.62, 1.68, 0.48, M['stone_mid']),
        (-1.72, 0.0,  0.98, 0.60, 2.16, 0.46, M['stone_light']),
        (-1.82, 0.0,  0.68, 0.58, 2.54, 0.34, M['stone_mid']),
        # Left L-corner return blocks
        (-2.02, 0.62, 0.62, 0.88, 0.56, 0.48, M['stone_light']),
        (-2.02, 0.58, 0.60, 0.78, 1.08, 0.52, M['stone_mid']),
        (-2.02, 0.52, 0.58, 0.64, 1.58, 0.46, M['stone_light']),
        # Right of window pier (x = 0.25..1.65) stepping down toward the right
        (0.88,  0.0,  1.24, 0.62, 1.18, 0.50, M['stone_mid']),
        (0.76,  0.0,  1.02, 0.62, 1.68, 0.48, M['stone_light']),
        (0.48,  0.0,  0.62, 0.60, 2.14, 0.44, M['stone_mid']),
        (1.88,  0.0,  0.72, 0.60, 1.12, 0.38, M['stone_light']),
        # Window arch lintel block spanning across x = -1.05..0.35 at z = 2.18
        (-0.35, 0.0,  1.42, 0.66, 2.22, 0.38, M['stone_light']),
    ]):
        mb.add(box((sx, sy, h), (x, y, zc), bevel=0.03, seg=1, jit=0.01, seed=30 + c_i), smat, True)

    # Carved diamond emblems flanking the window opening
    diamond_relief(mb, (-1.35, -0.32, 1.68), 0.16, 0.016, (0, -1, 0), M['carve_teal'])
    diamond_relief(mb, (0.68, -0.32, 1.68), 0.16, 0.016, (0, -1, 0), M['carve_teal'])

    # Moss blankets capping the stepped broken wall tops + fallen blocks at right base
    for pos, sc, sd in [
        ((-1.82, 0.0, 2.72), (0.38, 0.32, 0.09), 61),
        ((-0.35, 0.0, 2.42), (0.62, 0.34, 0.10), 62),
        ((0.92,  0.0, 1.94), (0.36, 0.30, 0.09), 63),
        ((1.88,  0.0, 1.32), (0.38, 0.30, 0.09), 64),
        ((-2.02, 0.52, 1.82), (0.30, 0.34, 0.09), 65),
    ]:
        mb.add(ico(1.0, 1, pos, sc, jit=0.015, seed=sd), M['moss'] if sd % 2 else M['moss_light'], True)

    # Fallen tumbled wall stones on the ground in front-right
    mb.add(box((0.52, 0.44, 0.34), (1.42, -0.56, 0.17), rot=(0.08, -0.15, 0.38), bevel=0.03, seg=1, jit=0.01, seed=71), M['stone_light'], True)
    mb.add(box((0.42, 0.38, 0.28), (2.05, -0.45, 0.14), rot=(-0.10, 0.18, -0.25), bevel=0.025, seg=1, jit=0.01, seed=72), M['stone_mid'], True)

    ob = mb.build('AE_RUIN_RuinedWallSections', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 6. AE_RUIN_StoneLanterns
def build_stone_lanterns(loc=(0, 0, 0)):
    mb = MB()
    # Mossy stone garden pad & stepping stones
    mb.add(ico(1.0, 2, (0, 0, 0.06), (1.12, 0.85, 0.09), jit=0.02, seed=1), M['moss'], True)

    def add_stone_lantern(cx, cy, scale_k=1.0, tilt=(0, 0, 0), sd=1):
        sub = MB()
        s = scale_k
        # 1. Hexagonal stepped base & lotus pedestal (z = 0.0..0.42*s)
        sub.add(lathe([(0, 0.0), (0.44 * s, 0.0), (0.42 * s, 0.16 * s), (0.30 * s, 0.28 * s),
                       (0.34 * s, 0.38 * s), (0.0, 0.38 * s)], 6), M['stone_dark'], False)
        # 2. Tapered hexagonal shaft with carved gold collar (z = 0.38..1.02*s)
        sub.add(lathe([(0.20 * s, 0.38 * s), (0.17 * s, 0.98 * s), (0.28 * s, 1.08 * s), (0.0, 1.08 * s)], 6), M['stone_mid'], False)
        cv, cf = band(0.17 * s, 0.21 * s, 0.08 * s, 6, 0.004)
        sub.add((xf(cv, (0, 0, 0.66 * s)), cf), M['carve_gold'], False)
        # 3. Slotted stone firebox housing with warm glowing inner core (z = 1.08..1.48*s)
        z_fb = 1.08 * s
        h_fb = 0.38 * s
        sub.add(lathe([(0, z_fb + 0.02 * s), (0.16 * s, z_fb + 0.02 * s), (0.16 * s, z_fb + h_fb - 0.02 * s), (0, z_fb + h_fb - 0.02 * s)], 6), M['glow'], True)
        for k in range(6):
            ang = TAU * k / 6 + math.pi / 6
            px, py = math.cos(ang) * 0.22 * s, math.sin(ang) * 0.22 * s
            sub.add(box((0.065 * s, 0.065 * s, h_fb), (px, py, z_fb + h_fb * 0.5), rot=(0, 0, ang), bevel=0.008 * s), M['stone_light'], True)
        # 4. Broad hexagonal pagoda canopy roof + finial jewel + moss cushion on eave (z = 1.46..1.92*s)
        z_rf = z_fb + h_fb
        roof_prof = [
            (0.46 * s, z_rf),
            (0.48 * s, z_rf + 0.07 * s),
            (0.32 * s, z_rf + 0.22 * s),
            (0.14 * s, z_rf + 0.32 * s),
            (0.08 * s, z_rf + 0.36 * s),
            (0.12 * s, z_rf + 0.42 * s),
            (0.0,      z_rf + 0.48 * s),
        ]
        rv, rf = lathe(roof_prof, 6)
        sub.add((jitter(rv, 0.006 * s, 3.0, sd), rf), M['stone_light'], False)
        sub.add(ico(1.0, 1, (0.14 * s, -0.08 * s, z_rf + 0.18 * s), (0.22 * s, 0.18 * s, 0.07 * s), jit=0.01, seed=sd + 5), M['moss_light'], True)

        R = Euler(tilt, 'XYZ').to_matrix()
        sub.v = [R @ v + Vector((cx, cy, 0.04)) for v in sub.v]
        for vi, fi, mi, smi in zip([sub.v], [sub.f], [sub.m], [sub.s]):
            pass
        # Append sub into mb
        o = len(mb.v)
        mb.v.extend(sub.v)
        for m in sub.mats:
            if m not in mb.mats:
                mb.mats.append(m)
        for face, m_idx, sm in zip(sub.f, sub.m, sub.s):
            mb.f.append(tuple(i + o for i in face))
            mb.m.append(mb.mats.index(sub.mats[m_idx]))
            mb.s.append(sm)

    # Tall primary temple stone lantern (left-center, 1.92 m) + smaller tilted companion lantern (right, 1.32 m)
    add_stone_lantern(-0.42, 0.06, scale_k=1.0, tilt=(0.01, -0.02, 0.15), sd=10)
    add_stone_lantern(0.56, -0.12, scale_k=0.68, tilt=(0.05, 0.08, -0.35), sd=20)

    # Flagstone stepping stones between the lanterns
    for (sx, sy, r_s, sd) in [(-0.05, -0.38, 0.26, 31), (0.28, 0.28, 0.22, 32)]:
        mb.add(box((r_s * 1.4, r_s * 1.1, 0.10), (sx, sy, 0.05), rot=(0, 0, sd * 0.5), bevel=0.025, seg=1), M['stone_mid'], True)

    ob = mb.build('AE_RUIN_StoneLanterns', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# Build all 6 Ancient Ruins assets spaced along X
ASSETS = [
    build_broken_stone_arch((-14.0, 0.0, 0.0)),
    build_mossy_pillars((-7.5, 0.0, 0.0)),
    build_ancient_shrine((-1.5, 0.0, 0.0)),
    build_carved_stone_markers((4.0, 0.0, 0.0)),
    build_ruined_wall_sections((10.0, 0.0, 0.0)),
    build_stone_lanterns((16.0, 0.0, 0.0)),
]

# Setup warm sunset lighting suitable for ancient ruins reclaimed by nature
setup_render((1400, 1000), 48, '#2B262D', 0.78)
ground(50, '#353134', 0.0, stage_coll)
light('PREVIEW_Sun', 'SUN', (-10, -10, 12), (52, 0, -36), 3.6, '#FFD29E', coll=stage_coll, angle=6.0)
light('PREVIEW_Fill', 'AREA', (11, -12, 8), (55, 0, 35), 800, '#C8D8FF', 10.0, stage_coll)
light('PREVIEW_Rim', 'AREA', (0, 14, 9), (-45, 0, 180), 700, '#FFC68A', 8.0, stage_coll)

for ob in ASSETS:
    cam = camera('CAM_' + ob.name, 55, stage_coll)
    frame(cam, [ob], (-0.65, -1.0, 0.42), 0.84)

cam_all = camera('CAM_Ruins_Ensemble', 45, stage_coll)
frame(cam_all, ASSETS, (-0.22, -1.0, 0.38), 0.88)
bpy.context.scene.camera = cam_all

save_new(PACK_BLEND)
print('CP03_04_PACK_SAVED', PACK_BLEND, len(ASSETS))
