"""CP03-02 Forest Asset Pack builder.
Creates 6 stylized low-poly fantasy forest assets:
1. AE_FOR_AncientTwistedTree
2. AE_FOR_FallenMossyLog
3. AE_FOR_GiantRootCluster
4. AE_FOR_MushroomCluster
5. AE_FOR_FernBushCluster
6. AE_FOR_WildflowerPatch
"""
import sys, math, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Scripts')
from ae_common import *

OUT_DIR = ROOT / 'Forest'
OUT_DIR.mkdir(parents=True, exist_ok=True)
PACK_BLEND = OUT_DIR / 'AETHER_CP03_02_ForestPack_v001.blend'

reset()
asset_coll = collection('AE_CP03_Forest_Assets')
stage_coll = collection('PREVIEW_Staging')

# ------------------------------------------------------------------ shared Forest palette (muted greens, warm bark, restrained accents)
M = dict(
    bark=mat('AE_FOR_Bark_WarmBrown', '#6E503B', 0.88, '#533B2B', 0.55, 4.5),
    bark_dark=mat('AE_FOR_Bark_DeepFurrow', '#4B3527', 0.92, '#38271C', 0.5, 6.0),
    heartwood=mat('AE_FOR_Heartwood_WarmTan', '#B58A63', 0.82, '#966E4B', 0.45, 7.0),
    moss=mat('AE_FOR_Moss_MutedGreen', '#688352', 0.90, '#51693E', 0.5, 6.0),
    moss_light=mat('AE_FOR_Moss_SoftOlive', '#829A63', 0.88, '#69804D', 0.45, 7.0),
    leaf_dark=mat('AE_FOR_Canopy_DeepSage', '#4A6B49', 0.86, '#395539', 0.5, 3.5),
    leaf_mid=mat('AE_FOR_Canopy_MutedGreen', '#618458', 0.85, '#4D6B46', 0.5, 4.0),
    leaf_light=mat('AE_FOR_Canopy_WarmSage', '#7B9B68', 0.84, '#638152', 0.45, 4.5),
    fern=mat('AE_FOR_Fern_FrondGreen', '#5C7F4E', 0.84, '#47653B', 0.5, 6.0),
    stem=mat('AE_FOR_Stem_SoftGreen', '#6B8B59', 0.85, '#547044', 0.4, 8.0),
    soil=mat('AE_FOR_Soil_RichEarth', '#584434', 0.94, '#433326', 0.5, 7.0),
    stone=mat('AE_FOR_Pebble_WarmGray', '#7B756C', 0.86, '#615C54', 0.45, 8.0),
    mush_stem=mat('AE_FOR_Mushroom_CreamStem', '#DFD0B8', 0.84, '#C5B398', 0.45, 7.0),
    mush_gills=mat('AE_FOR_Mushroom_GillTan', '#B89B7A', 0.88, '#9C8060', 0.4, 9.0),
    mush_cap1=mat('AE_FOR_Mushroom_AmberCap', '#C46D45', 0.78, '#A35432', 0.5, 5.0),
    mush_cap2=mat('AE_FOR_Mushroom_RoseOchre', '#B85A52', 0.80, '#96453E', 0.5, 5.5),
    mush_spot=mat('AE_FOR_Mushroom_SpotCream', '#EFE3CE', 0.82),
    fungus=mat('AE_FOR_BracketFungus_Ochre', '#C9935B', 0.82, '#A67442', 0.5, 7.0),
    flw_cream=mat('AE_FOR_Flower_Cream', '#F0E4CC', 0.78),
    flw_coral=mat('AE_FOR_Flower_MutedCoral', '#D97B73', 0.78),
    flw_gold=mat('AE_FOR_Flower_WarmGold', '#DFA84E', 0.76),
    flw_lav=mat('AE_FOR_Flower_SoftLavender', '#9B8EB8', 0.80),
)


def resample(pts, n):
    P = [Vector(p) for p in pts]
    L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    out = []
    for i in range(n):
        s = L[-1] * i / (n - 1)
        k = 0
        while k < len(L) - 2 and L[k + 1] < s:
            k += 1
        t = (s - L[k]) / max(L[k + 1] - L[k], 1e-9)
        out.append(P[k].lerp(P[k + 1], t))
    for _ in range(2):
        out = [out[0]] + [(out[i - 1] + out[i] * 2 + out[i + 1]) / 4 for i in range(1, n - 1)] + [out[-1]]
    return out


def orient(vf, origin, zaxis):
    v, f = vf
    z = Vector(zaxis).normalized()
    R = Vector((0, 0, 1)).rotation_difference(z).to_matrix()
    o = Vector(origin)
    return [R @ Vector(p) + o for p in v], f


# ------------------------------------------------------------------ 1. AE_FOR_AncientTwistedTree
def build_ancient_twisted_tree(loc=(0, 0, 0)):
    mb = MB()
    # Ground earth & moss mound at base
    mb.add(lathe([(0, 0.0), (1.85, 0.0), (1.75, 0.14), (1.25, 0.28), (0.0, 0.34)], 18,
                 rfun=lambda t, z, r: r * (1 + 0.10 * math.sin(5 * t + 0.6))), M['moss'], True)

    # Main spiraling gnarled trunk (z=0.0..4.8 m)
    trunk_pts = []
    for i in range(16):
        u = i / 15
        z = u * 4.75
        ang = u * 2.4
        rad_sway = 0.28 * math.sin(u * math.pi * 1.1)
        trunk_pts.append((math.cos(ang) * rad_sway, math.sin(ang) * rad_sway, z))
    trunk_radii = [lerp(0.92, 0.34, (i / 15) ** 0.72) * (1 + 0.12 * math.exp(-i * 0.45)) for i in range(16)]
    mb.add(tube(trunk_pts, trunk_radii, 14, cap=True, twist=1.6,
                rfun=lambda a, b: 1 + 0.11 * math.sin(TAU * b * 5 + a * 7) * (1 - 0.3 * a)), M['bark'], True)

    # 6 flaring buttress roots radiating from trunk base into ground
    for k in range(6):
        ang = TAU * k / 6 + 0.25 * math.sin(k * 2.1)
        ca, sa = math.cos(ang), math.sin(ang)
        perp_x, perp_y = -sa, ca
        r_len = 1.65 + 0.35 * (k % 2)
        h_start = 1.35 + 0.25 * (k % 3)
        pts = resample([
            (ca * 0.45, sa * 0.45, h_start),
            (ca * 0.95 + perp_x * 0.18, sa * 0.95 + perp_y * 0.18, h_start * 0.52),
            (ca * 1.38 + perp_x * 0.25, sa * 1.38 + perp_y * 0.25, 0.22),
            (ca * r_len + perp_x * 0.15, sa * r_len + perp_y * 0.15, 0.02),
        ], 9)
        r_list = [(lerp(0.28, 0.10, i / 8), lerp(0.38, 0.12, i / 8)) for i in range(9)]
        mb.add(tube(pts, r_list, 9, True), M['bark'], True)
        # Moss cushion on upper crest of root
        mp = pts[3] + Vector((0, 0, 0.12))
        mb.add(ico(1.0, 1, mp, (0.32, 0.22, 0.12), (0, 0, ang), jit=0.02, seed=10 + k), M['moss_light'], True)

    # Hollow bark knot cavity on the front of the trunk
    cav_p = Vector((0.08, -0.72, 1.45))
    mb.add(orient(band(0.22, 0.36, 0.16, 14, 0.04), cav_p, (0.1, -1.0, 0.15)), M['bark_dark'], True)
    mb.add(orient(lathe([(0, 0), (0.23, 0), (0.23, 0.06), (0, 0.06)], 12), cav_p + Vector((0, 0.05, 0)), (0.1, -1.0, 0.15)), M['heartwood'], True)

    # 5 primary twisted boughs + secondary branches + softly rounded stylized foliage clouds
    bough_specs = [
        ((0.08, -0.05, 3.85), (1.95, -1.25, 5.25), 0.34, 0.14, 1),
        ((-0.10, 0.05, 3.95), (-1.85, -1.10, 5.45), 0.32, 0.13, 2),
        ((0.05, 0.12, 4.15), (1.55, 1.75, 5.65), 0.30, 0.13, 3),
        ((-0.08, 0.10, 4.25), (-1.75, 1.45, 5.55), 0.30, 0.12, 4),
        ((0.0, 0.0, 4.55), (0.15, 0.10, 6.35), 0.28, 0.12, 5),
    ]
    canopy_mats = [M['leaf_dark'], M['leaf_mid'], M['leaf_light']]
    for p0, p2, r0, r1, sd in bough_specs:
        p0 = Vector(p0); p2 = Vector(p2)
        mid = (p0 + p2) * 0.5 + Vector((0.25 * math.sin(sd * 2), 0.25 * math.cos(sd * 2), 0.35))
        pts = resample([p0, mid, p2], 9)
        radii = [lerp(r0, r1, i / 8) for i in range(9)]
        mb.add(tube(pts, radii, 9, True, twist=0.8), M['bark'], True)
        # Moss patch on bough elbow
        mb.add(ico(1.0, 1, mid + Vector((0, 0, 0.12)), (0.34, 0.24, 0.12), jit=0.02, seed=20 + sd), M['moss'], True)
        # 2 sub-branches per bough
        for sb in (-1, 1):
            sp0 = pts[5]
            sp1 = p2 + Vector((sb * 0.65, sb * -0.45 * (sd % 2 * 2 - 1), 0.35))
            mb.add(tube(resample([sp0, (sp0 + sp1) * 0.5 + Vector((0, 0, 0.18)), sp1], 6),
                        [r1 * 0.85, r1 * 0.7, r1 * 0.55, r1 * 0.45, r1 * 0.35, r1 * 0.28], 7, True), M['bark'], True)
            # Secondary foliage puff
            cm = canopy_mats[(sd + (1 if sb > 0 else 0)) % 3]
            mb.add(ico(1.0, 2, sp1 + Vector((0, 0, 0.28)), (1.15, 1.05, 0.68), jit=0.06, jscale=1.2, seed=40 + sd * 3 + sb), cm, True)
        # Main bough foliage cloud
        mb.add(ico(1.0, 2, p2 + Vector((0, 0, 0.42)), (1.55, 1.42, 0.88), jit=0.08, jscale=1.1, seed=60 + sd),
               canopy_mats[sd % 3], True)
        # Upper accent crown puff
        mb.add(ico(1.0, 2, p2 + Vector((0.15 * sb, -0.12, 0.92)), (1.05, 0.95, 0.62), jit=0.06, jscale=1.3, seed=80 + sd),
               canopy_mats[(sd + 1) % 3], True)

    ob = mb.build('AE_FOR_AncientTwistedTree', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 2. AE_FOR_FallenMossyLog
def build_fallen_mossy_log(loc=(0, 0, 0)):
    mb = MB()
    # Mossy forest floor bed under the log
    mb.add(ico(1.0, 2, (0.0, 0.0, 0.08), (2.15, 0.68, 0.12), jit=0.03, jscale=1.5, seed=1), M['soil'], True)

    # Curved hollow log body (length ~ 4.3 m along X, resting at z=0.0..1.18 m)
    N_ARC = 16
    N_LEN = 18
    r_out = 0.48
    r_in = 0.36
    outer_rings, inner_rings = [], []
    for i in range(N_LEN):
        u = i / (N_LEN - 1)
        x = lerp(-2.05, 2.05, u)
        y_curve = 0.22 * math.sin(u * math.pi)
        z_curve = 0.48 + 0.08 * math.sin(u * math.pi * 1.2 - 0.3)
        taper = 1.0 - 0.16 * u + 0.08 * math.exp(-((u - 0.1) / 0.15) ** 2)
        # Splintered jagged ends at i==0 and i==N_LEN-1
        ro_ring, ri_ring = [], []
        for j in range(N_ARC):
            ang = TAU * j / N_ARC
            jag = 0.0
            if i == 0:
                jag = -0.18 * (j % 2) - 0.08 * math.sin(3 * ang)
            elif i == N_LEN - 1:
                jag = 0.18 * (j % 2) + 0.09 * math.cos(3 * ang)
            furrow = 1 + 0.05 * math.sin(7 * ang + u * 3.0)
            ro = r_out * taper * furrow
            ri = r_in * taper * (1 + 0.03 * math.cos(5 * ang))
            ro_ring.append(Vector((x + jag, y_curve + math.cos(ang) * ro, max(0.01, z_curve + math.sin(ang) * ro))))
            ri_ring.append(Vector((x + jag * 0.7, y_curve + math.cos(ang) * ri, max(0.05, z_curve + math.sin(ang) * ri))))
        outer_rings.append(ro_ring)
        inner_rings.append(ri_ring)

    # Stitch outer bark cylinder + inner heartwood cavity + end rims into a closed hollow tube
    v_bark, f_bark = loft(outer_rings, True, False, False)
    v_hw, f_hw = loft(list(reversed(inner_rings)), True, False, False)
    mb.add((v_bark, f_bark), M['bark'], True)
    mb.add((v_hw, f_hw), M['heartwood'], True)
    # Connect front and back splintered rims
    rim0 = loft([inner_rings[0], outer_rings[0]], True, False, False)
    rim1 = loft([outer_rings[-1], inner_rings[-1]], True, False, False)
    mb.add(rim0, M['heartwood'], True)
    mb.add(rim1, M['heartwood'], True)

    # Broken branch stub sticking up from upper-left of log
    stub_pts = resample([(-0.85, 0.12, 0.82), (-0.98, 0.22, 1.08), (-1.08, 0.28, 1.26)], 6)
    mb.add(tube(stub_pts, [0.18, 0.15, 0.13, 0.12, 0.11, 0.10], 10, True), M['bark'], True)
    mb.add(orient(lathe([(0, 0), (0.09, 0), (0.09, 0.02), (0, 0.02)], 10), stub_pts[-1], (-0.3, 0.2, 1.0)), M['heartwood'], True)

    # Thick rounded moss blankets draped along the top spine of the log
    for (x_m, y_m, z_m, sx, sy, sz, sd) in [
        (-1.25, 0.08, 0.94, 0.62, 0.42, 0.16, 11),
        (-0.25, 0.18, 0.98, 0.78, 0.46, 0.18, 12),
        (0.85,  0.14, 0.91, 0.68, 0.40, 0.16, 13),
        (1.55,  0.05, 0.85, 0.42, 0.34, 0.14, 14),
    ]:
        mb.add(ico(1.0, 2, (x_m, y_m, z_m), (sx, sy, sz), jit=0.025, jscale=2.0, seed=sd),
               M['moss'] if sd % 2 else M['moss_light'], True)

    # Shelf / bracket fungi clusters along the side of the log
    for (x_f, y_f, z_f, r_f, ang_z) in [
        (-0.55, -0.32, 0.56, 0.16, -1.4),
        (-0.38, -0.30, 0.64, 0.13, -1.5),
        (-0.22, -0.31, 0.52, 0.11, -1.3),
        (0.65,  -0.30, 0.54, 0.15, -1.6),
        (0.82,  -0.28, 0.62, 0.12, -1.4),
    ]:
        mb.add(ico(1.0, 1, (x_f, y_f, z_f), (r_f, r_f * 0.75, 0.038), (0, 0, ang_z), jit=0.005, seed=31), M['fungus'], True)

    # Small fern tuft sprouting on the mossy log crest
    for k in range(6):
        ang = TAU * k / 6 + 0.3
        p0 = Vector((0.15, 0.18, 1.04))
        p1 = p0 + Vector((math.cos(ang) * 0.24, math.sin(ang) * 0.24, 0.16))
        p2 = p0 + Vector((math.cos(ang) * 0.42, math.sin(ang) * 0.42, 0.08))
        mb.add(tube(resample([p0, p1, p2], 6), [(0.045, 0.012), (0.055, 0.012), (0.05, 0.010), (0.04, 0.009), (0.025, 0.007), (0.01, 0.004)], 6, True), M['fern'], True)

    ob = mb.build('AE_FOR_FallenMossyLog', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 3. AE_FOR_GiantRootCluster
def build_giant_root_cluster(loc=(0, 0, 0)):
    mb = MB()
    # Central knotted root crown mound & earth base
    mb.add(lathe([(0, 0.0), (1.75, 0.0), (1.62, 0.15), (1.15, 0.28), (0.0, 0.32)], 16,
                 rfun=lambda t, z, r: r * (1 + 0.12 * math.sin(4 * t + 1.1))), M['soil'], True)
    mb.add(ico(1.0, 2, (0, 0, 0.95), (0.68, 0.62, 0.78), jit=0.06, jscale=1.5, seed=7), M['bark'], True)

    # 7 tall arching serpentine roots radiating and diving into the earth (height up to 2.35 m)
    root_configs = [
        (0.0,   2.15, 2.28, 0.32, 0.25, 1),
        (0.88,  1.95, 1.95, 0.28, -0.22, 2),
        (1.78,  2.20, 2.35, 0.34, 0.30, 3),
        (2.68,  1.85, 1.75, 0.26, -0.18, 4),
        (3.55,  2.10, 2.15, 0.30, 0.24, 5),
        (4.48,  1.90, 1.85, 0.27, -0.25, 6),
        (5.38,  2.05, 2.05, 0.29, 0.20, 7),
    ]
    for ang, span, h_peak, r_base, sway, sd in root_configs:
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa, ca
        pts = resample([
            (ca * 0.25, sa * 0.25, 1.15),
            (ca * (span * 0.38) + px * sway, sa * (span * 0.38) + py * sway, h_peak),
            (ca * (span * 0.72) - px * sway * 0.6, sa * (span * 0.72) - py * sway * 0.6, h_peak * 0.52),
            (ca * span, sa * span, 0.04),
        ], 12)
        radii = [lerp(r_base, r_base * 0.42, i / 11) * (1 + 0.14 * math.sin(math.pi * i / 11)) for i in range(12)]
        mb.add(tube(pts, radii, 10, True, twist=0.7,
                    rfun=lambda a, b: 1 + 0.10 * math.sin(TAU * b * 4 + a * 6)), M['bark'], True)
        # Secondary root tendril branching off mid-span
        b_ang = ang + (0.32 if sd % 2 else -0.32)
        bca, bsa = math.cos(b_ang), math.sin(b_ang)
        sub_pts = resample([
            pts[5],
            (bca * (span * 0.78), bsa * (span * 0.78), h_peak * 0.36),
            (bca * (span * 0.95), bsa * (span * 0.95), 0.03),
        ], 7)
        mb.add(tube(sub_pts, [r_base * 0.55 * lerp(1.0, 0.4, i / 6) for i in range(7)], 8, True), M['bark_dark'], True)
        # Moss blanket on top of the root arch
        arch_top = pts[3] + Vector((0, 0, radii[3] * 0.85))
        mb.add(ico(1.0, 1, arch_top, (0.36, 0.24, 0.13), (0, 0, ang), jit=0.02, seed=50 + sd),
               M['moss'] if sd % 2 else M['moss_light'], True)
        # Nestled boulder/pebble under the root arch
        rock_p = Vector((ca * (span * 0.55), sa * (span * 0.55), 0.18))
        mb.add(ico(1.0, 1, rock_p, (0.28, 0.24, 0.20), jit=0.03, seed=70 + sd), M['stone'], True)

    ob = mb.build('AE_FOR_GiantRootCluster', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 4. AE_FOR_MushroomCluster
def build_mushroom_cluster(loc=(0, 0, 0)):
    mb = MB()
    # Mossy forest soil cushion base
    mb.add(lathe([(0, 0.0), (0.68, 0.0), (0.64, 0.07), (0.45, 0.14), (0.0, 0.17)], 16,
                 rfun=lambda t, z, r: r * (1 + 0.10 * math.sin(5 * t + 0.5))), M['moss'], True)

    # 9 stylized toadstools of varied heights, leans, and cap proportions
    mushrooms = [
        # (x, y, h, r_cap, cap_h, lean_x, lean_y, cap_mat, spots)
        (0.02,  0.00, 0.92, 0.34, 0.24,  0.06, -0.04, M['mush_cap1'], True),
        (-0.28, 0.12, 0.72, 0.26, 0.19, -0.10,  0.06, M['mush_cap2'], True),
        (0.28,  0.16, 0.64, 0.24, 0.17,  0.12,  0.08, M['mush_cap1'], True),
        (-0.16, -0.24, 0.52, 0.20, 0.15, -0.06, -0.10, M['mush_cap1'], True),
        (0.22, -0.22, 0.44, 0.17, 0.13,  0.08, -0.08, M['mush_cap2'], False),
        (-0.42, -0.08, 0.36, 0.14, 0.11, -0.12, -0.04, M['mush_cap1'], False),
        (0.42, -0.04, 0.32, 0.13, 0.10,  0.11, -0.02, M['mush_cap2'], False),
        (0.04,  0.34, 0.38, 0.15, 0.12,  0.02,  0.11, M['mush_cap1'], False),
        (-0.04, -0.40, 0.26, 0.11, 0.09, -0.02, -0.08, M['mush_cap2'], False),
    ]
    for idx, (x, y, h, rc, ch, lx, ly, cmat, has_spots) in enumerate(mushrooms):
        p0 = Vector((x, y, 0.06))
        p1 = Vector((x + lx * 0.45, y + ly * 0.45, h * 0.55))
        p2 = Vector((x + lx, y + ly, h))
        stem_pts = resample([p0, p1, p2], 8)
        rs = rc * 0.28
        stem_radii = [rs * (1.28 - 0.35 * (i / 7) + 0.18 * math.sin(math.pi * i / 7)) for i in range(8)]
        mb.add(tube(stem_pts, stem_radii, 12, True), M['mush_stem'], True)

        # Cap orientation along stem tip tangent
        t_dir = (stem_pts[-1] - stem_pts[-2]).normalized()
        # Underside gills cone + rounded outer dome cap
        gill_prof = [(rs * 0.85, -ch * 0.12), (rc * 0.92, 0.0), (0.0, ch * 0.08)]
        mb.add(orient(lathe(gill_prof, 16, rfun=lambda t, z, r: r * (1 + 0.04 * math.sin(6 * t + idx))), p2, t_dir), M['mush_gills'], True)
        cap_prof = [
            (rc * 0.92, 0.0),
            (rc * 1.02, ch * 0.22),
            (rc * 0.86, ch * 0.58),
            (rc * 0.48, ch * 0.86),
            (0.0, ch * 1.0),
        ]
        mb.add(orient(lathe(cap_prof, 16, rfun=lambda t, z, r: r * (1 + 0.04 * math.sin(5 * t + idx))), p2, t_dir), cmat, True)

        if has_spots:
            for k in range(6):
                ang = TAU * k / 6 + idx * 0.7
                r_sp = rc * (0.48 if k % 2 == 0 else 0.72)
                z_sp = ch * (0.76 if k % 2 == 0 else 0.48)
                sp_local = Vector((math.cos(ang) * r_sp, math.sin(ang) * r_sp, z_sp))
                v_sp, f_sp = ico(rc * 0.11, 1, sp_local, (1.0, 1.0, 0.45))
                mb.add(orient((v_sp, f_sp), p2, t_dir), M['mush_spot'], True)

    ob = mb.build('AE_FOR_MushroomCluster', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 5. AE_FOR_FernBushCluster
def build_fern_bush_cluster(loc=(0, 0, 0)):
    mb = MB()
    # Ground moss & soil bed
    mb.add(ico(1.0, 2, (0, 0, 0.08), (0.95, 0.88, 0.12), jit=0.02, seed=2), M['soil'], True)

    # Softly rounded stylized bush foliage mounds in 3 muted green tones
    mounds = [
        ((0.0, 0.05, 0.52), (0.68, 0.62, 0.48), M['leaf_mid'], 1),
        ((-0.48, 0.18, 0.42), (0.52, 0.48, 0.38), M['leaf_dark'], 2),
        ((0.46, 0.15, 0.44), (0.54, 0.46, 0.40), M['leaf_light'], 3),
        ((-0.24, -0.35, 0.36), (0.46, 0.42, 0.32), M['leaf_light'], 4),
        ((0.28, -0.32, 0.38), (0.44, 0.40, 0.34), M['leaf_dark'], 5),
        ((0.02, 0.12, 0.84), (0.48, 0.44, 0.36), M['leaf_light'], 6),
    ]
    for pos, sc, m_use, sd in mounds:
        mb.add(ico(1.0, 2, pos, sc, jit=0.045, jscale=1.6, seed=sd), m_use, True)

    # 2 radiating fern rosettes (14 arching broad ribbon fronds with curled tips)
    rosettes = [((-0.32, -0.12, 0.12), 8, 0.82, 0.0), ((0.35, -0.08, 0.12), 7, 0.74, 0.4)]
    flat_prof = [(math.cos(TAU * j / 8), 0.22 * math.sin(TAU * j / 8)) for j in range(8)]
    for center, n_fronds, span, ph in rosettes:
        c = Vector(center)
        for k in range(n_fronds):
            ang = TAU * k / n_fronds + ph
            ca, sa = math.cos(ang), math.sin(ang)
            L = span * (0.85 + 0.18 * math.sin(k * 2.3))
            H = 0.55 + 0.18 * math.cos(k * 1.7)
            pts = resample([
                c,
                c + Vector((ca * L * 0.35, sa * L * 0.35, H * 0.78)),
                c + Vector((ca * L * 0.75, sa * L * 0.75, H)),
                c + Vector((ca * L, sa * L, H * 0.52)),
            ], 8)
            radii = [(0.05 + 0.09 * math.sin(math.pi * (i / 7) ** 0.8), 0.016) for i in range(8)]
            mb.add(tube(pts, radii, prof=flat_prof, cap=True), M['fern'] if k % 2 == 0 else M['moss_light'], True)

    ob = mb.build('AE_FOR_FernBushCluster', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 6. AE_FOR_WildflowerPatch
def build_wildflower_patch(loc=(0, 0, 0)):
    mb = MB()
    # Low mossy earth hummocks
    for pos, sc, sd in [((0, 0, 0.05), (0.78, 0.68, 0.08), 1), ((-0.35, 0.18, 0.04), (0.45, 0.38, 0.07), 2),
                       ((0.38, -0.15, 0.04), (0.48, 0.40, 0.07), 3)]:
        mb.add(ico(1.0, 1, pos, sc, jit=0.015, seed=sd), M['moss'], True)

    # Broad basal leaves & grass blades
    rng = random.Random(42)
    for k in range(22):
        ang = TAU * k / 22 + rng.uniform(-0.1, 0.1)
        dist = rng.uniform(0.08, 0.68)
        bx, by = math.cos(ang) * dist, math.sin(ang) * dist
        lean = rng.uniform(0.18, 0.36)
        h = rng.uniform(0.26, 0.52)
        l_ang = ang + rng.uniform(-0.4, 0.4)
        pts = resample([
            (bx, by, 0.03),
            (bx + math.cos(l_ang) * lean * 0.5, by + math.sin(l_ang) * lean * 0.5, h * 0.65),
            (bx + math.cos(l_ang) * lean, by + math.sin(l_ang) * lean, h),
        ], 5)
        mb.add(tube(pts, [(0.028 * (1 - i / 5.5), 0.008) for i in range(5)], 6, True),
               M['stem'] if k % 2 else M['fern'], True)

    # 13 stylized wildflowers with 5-petal star/cup corollas & golden centers
    flowers = [
        (0.00,  0.00, 0.76, 0.11, M['flw_cream'], M['flw_gold']),
        (-0.24, 0.16, 0.68, 0.10, M['flw_coral'], M['flw_gold']),
        (0.25,  0.14, 0.64, 0.10, M['flw_lav'],   M['flw_gold']),
        (-0.18, -0.22, 0.60, 0.095, M['flw_gold'], M['flw_cream']),
        (0.20, -0.20, 0.58, 0.095, M['flw_cream'], M['flw_coral']),
        (-0.46, -0.04, 0.52, 0.088, M['flw_lav'],  M['flw_gold']),
        (0.46,  0.02, 0.54, 0.090, M['flw_coral'], M['flw_gold']),
        (0.02,  0.34, 0.56, 0.092, M['flw_gold'],  M['flw_cream']),
        (-0.04, -0.38, 0.48, 0.085, M['flw_cream'], M['flw_gold']),
        (-0.36, 0.32, 0.46, 0.082, M['flw_coral'], M['flw_gold']),
        (0.36, -0.32, 0.44, 0.080, M['flw_lav'],   M['flw_gold']),
        (-0.56, -0.22, 0.40, 0.075, M['flw_cream'], M['flw_gold']),
        (0.54,  0.24, 0.42, 0.078, M['flw_gold'],  M['flw_coral']),
    ]
    for idx, (fx, fy, fh, fr, pmat, cmat) in enumerate(flowers):
        lx = 0.08 * math.cos(idx * 1.9)
        ly = 0.08 * math.sin(idx * 1.9)
        p0 = Vector((fx, fy, 0.04))
        p1 = Vector((fx + lx * 0.5, fy + ly * 0.5, fh * 0.55))
        p2 = Vector((fx + lx, fy + ly, fh))
        s_pts = resample([p0, p1, p2], 6)
        mb.add(tube(s_pts, [0.016, 0.015, 0.014, 0.013, 0.012, 0.014], 6, True), M['stem'], True)
        t_dir = (s_pts[-1] - s_pts[-2]).normalized()
        # Flower center button
        mb.add(orient(uvs(fr * 0.34, 10, 6, scale=(1, 1, 0.65)), p2, t_dir), cmat, True)
        # 5 rounded petals arranged around the center
        for p_i in range(5):
            pa = TAU * p_i / 5 + idx * 0.3
            px = math.cos(pa) * fr * 0.62
            py = math.sin(pa) * fr * 0.62
            pv, pf = ico(1.0, 1, (px, py, fr * 0.10), (fr * 0.48, fr * 0.34, fr * 0.14), (0, math.radians(-18), pa))
            mb.add(orient((pv, pf), p2, t_dir), pmat, True)

    ob = mb.build('AE_FOR_WildflowerPatch', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# Build all 6 assets spaced cleanly along X in the master library scene
ASSETS = [
    build_ancient_twisted_tree((-12.0, 0.0, 0.0)),
    build_fallen_mossy_log((-5.0, 0.0, 0.0)),
    build_giant_root_cluster((1.5, 0.0, 0.0)),
    build_mushroom_cluster((6.5, 0.0, 0.0)),
    build_fern_bush_cluster((10.0, 0.0, 0.0)),
    build_wildflower_patch((13.5, 0.0, 0.0)),
]

# Setup warm stylized forest lighting & cameras
setup_render((1400, 1000), 48, '#232A2E', 0.75)
ground(45, '#2E3630', 0.0, stage_coll)
light('PREVIEW_Sun', 'SUN', (-8, -10, 14), (48, 0, -32), 3.2, '#FFE6C2', coll=stage_coll, angle=6.0)
light('PREVIEW_Fill', 'AREA', (10, -12, 8), (55, 0, 35), 800, '#C8E2FF', 10.0, stage_coll)
light('PREVIEW_Rim', 'AREA', (0, 14, 9), (-45, 0, 180), 600, '#FFD9A8', 8.0, stage_coll)

for ob in ASSETS:
    cam = camera('CAM_' + ob.name, 55, stage_coll)
    frame(cam, [ob], (-0.68, -1.0, 0.42), 0.84)

cam_all = camera('CAM_Forest_Ensemble', 45, stage_coll)
frame(cam_all, ASSETS, (-0.25, -1.0, 0.38), 0.88)
bpy.context.scene.camera = cam_all

save_new(PACK_BLEND)
print('CP03_02_PACK_SAVED', PACK_BLEND, len(ASSETS))
