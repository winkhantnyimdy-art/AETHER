"""CP03-05 Atmospheric Asset Pack builder.
Creates 6 stylized low-poly atmospheric assets for AETHER's sunset floating island:
1. AE_ATM_SunsetCloudBank
2. AE_ATM_GlowingFloraCluster
3. AE_ATM_FireflyPollenSwarm
4. AE_ATM_AutumnLeafDrift
5. AE_ATM_MistRibbonCards
6. AE_ATM_AncientCrystalCluster
"""
import sys, math, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Scripts')
from ae_common import *

OUT_DIR = ROOT / 'Atmosphere'
OUT_DIR.mkdir(parents=True, exist_ok=True)
PACK_BLEND = OUT_DIR / 'AETHER_CP03_05_AtmospherePack_v001.blend'

reset()
asset_coll = collection('AE_CP03_Atmosphere_Assets')
stage_coll = collection('PREVIEW_Staging')

# ------------------------------------------------------------------ shared Atmospheric Pack palette
M = dict(
    # Sunset clouds
    cloud_base=mat('AE_ATM_Cloud_DuskViolet', '#947A9E', 0.92, '#7B6486', 0.45, 3.0, emit='#7A5E88', emit_str=0.14),
    cloud_mid=mat('AE_ATM_Cloud_SunsetPeach', '#F2AD88', 0.88, '#DF8E6E', 0.45, 3.5, emit='#F09A72', emit_str=0.26),
    cloud_top=mat('AE_ATM_Cloud_GoldenCrown', '#FFF0D2', 0.84, '#F7D8A8', 0.40, 4.0, emit='#FFE4B5', emit_str=0.42),
    # Glowing flora & bioluminescence
    flora_leaf=mat('AE_ATM_Flora_TwilightTeal', '#386E66', 0.82, '#28524C', 0.45, 6.0),
    flora_stem=mat('AE_ATM_Flora_StalkJade', '#4C8872', 0.78, '#396B58', 0.40, 6.5),
    flora_vein=mat('AE_ATM_Flora_LumenMint', '#8CF8E4', 0.30, emit='#64F2D8', emit_str=1.35),
    flora_bell=mat('AE_ATM_Flora_LanternCyan', '#82ECFF', 0.25, '#58CEF0', 0.35, 6.0, emit='#5ADFFF', emit_str=1.65),
    # Fireflies & pollen motes
    mote_body=mat('AE_ATM_Firefly_UmberBody', '#4A382E', 0.75, '#362820', 0.40, 8.0),
    firefly_glow=mat('AE_ATM_Firefly_AmberGlow', '#FFE268', 0.20, emit='#FFC83B', emit_str=2.45),
    firefly_wing=mat('AE_ATM_Firefly_WingPale', '#FFF5D6', 0.35, emit='#FFE8A8', emit_str=0.75),
    pollen_cyan=mat('AE_ATM_Pollen_AetherSpark', '#B8FAFF', 0.22, emit='#80F0FF', emit_str=1.95),
    trail_wisp=mat('AE_ATM_Swarm_LightTrail', '#FFEBA8', 0.35, emit='#FFD470', emit_str=0.95),
    # Autumn leaf clusters
    leaf_gold=mat('AE_ATM_Autumn_GoldenOchre', '#E8A638', 0.78, '#CC8B26', 0.45, 6.0),
    leaf_orange=mat('AE_ATM_Autumn_SunsetAmber', '#DE6E32', 0.80, '#BF5622', 0.45, 6.0),
    leaf_crimson=mat('AE_ATM_Autumn_ScarletMaple', '#BC3E3A', 0.82, '#982E2B', 0.45, 6.5),
    leaf_russet=mat('AE_ATM_Autumn_WarmRusset', '#8E4A2E', 0.86, '#6E3720', 0.50, 6.5),
    # Mist & fog ribbon cards
    mist_low=mat('AE_ATM_Mist_TwilightLavender', '#9AB0D6', 0.90, '#7F96BE', 0.40, 2.5, emit='#88A0CA', emit_str=0.30),
    mist_mid=mat('AE_ATM_Mist_DriftAzure', '#C2DCF2', 0.88, '#A6C4E0', 0.40, 3.0, emit='#B2D2EC', emit_str=0.42),
    mist_high=mat('AE_ATM_Mist_HorizonPeach', '#F6DEC8', 0.86, '#E4C4AC', 0.38, 3.5, emit='#F2D2B8', emit_str=0.52),
    # Ancient crystals & shared grounding
    crys_violet=mat('AE_ATM_Crystal_AmethystBase', '#7C58CC', 0.28, '#5E3FA8', 0.40, 5.0, emit='#6E48C2', emit_str=0.68),
    crys_cyan=mat('AE_ATM_Crystal_AetherPrism', '#58DCF6', 0.22, '#3CB8DC', 0.35, 6.0, emit='#44CEF0', emit_str=1.38),
    crys_core=mat('AE_ATM_Crystal_RadiantCore', '#D6FAFF', 0.18, emit='#9CF0FF', emit_str=2.05),
    rune_gold=mat('AE_ATM_Ruin_CarvedGold', '#CCA062', 0.68, '#A87E46', 0.40, 8.0, emit='#E0A854', emit_str=0.45),
    stone_base=mat('AE_ATM_Stone_Weathered', '#7E766C', 0.88, '#645D54', 0.50, 6.0),
    moss_base=mat('AE_ATM_Moss_ForestBed', '#66824E', 0.90, '#4E663A', 0.50, 6.5),
    root_wood=mat('AE_ATM_Wood_AncientRoot', '#6A4E3A', 0.86, '#503929', 0.50, 7.0),
)


def make_leaf_blade(length=0.28, width=0.16, thickness=0.014, arch=0.04):
    """Build a closed manifold cambered 3D leaf blade along +Y with pointed tip."""
    prof = [
        (0.00, 0.02, 0.00),
        (0.18, 0.55, 0.35),
        (0.45, 1.00, 0.75),
        (0.72, 0.78, 0.95),
        (0.92, 0.32, 0.88),
        (1.00, 0.00, 0.65),
    ]
    rings = [[Vector((0, 0, 0))]]
    for u, w_k, z_k in prof[:-1]:
        y = u * length
        z_c = z_k * arch
        w = width * 0.5 * w_k
        th = thickness * 0.5 * (1.0 - 0.5 * u)
        ring = [
            Vector((0.0, y, z_c + th * 1.15)),
            Vector((w * 0.6, y, z_c + th * 0.65)),
            Vector((w, y, z_c)),
            Vector((w * 0.6, y, z_c - th * 0.65)),
            Vector((0.0, y, z_c - th * 1.15)),
            Vector((-w * 0.6, y, z_c - th * 0.65)),
            Vector((-w, y, z_c)),
            Vector((-w * 0.6, y, z_c + th * 0.65)),
        ]
        rings.append(ring)
    rings.append([Vector((0, length, prof[-1][2] * arch))])
    return loft(rings, True, False, False)


def make_hex_crystal(radius=0.22, height=1.45, tip_ratio=0.28, seed=1):
    """Build a faceted 6-sided hexagonal quartz/aether crystal prism with chisel apex."""
    z_sh = height * (1.0 - tip_ratio)
    prof = [
        (0.0, 0.0),
        (radius * 1.04, height * 0.04),
        (radius * 0.98, z_sh * 0.52),
        (radius * 0.90, z_sh),
        (radius * 0.36, height * 0.92),
        (0.0, height),
    ]
    v, f = lathe(prof, 6, rfun=lambda t, z, r: r * (1.0 + 0.04 * math.cos(3 * t + seed)))
    v = jitter(v, radius * 0.025, 2.2, seed)
    return v, f


# ------------------------------------------------------------------ 1. AE_ATM_SunsetCloudBank
def build_sunset_cloud_bank(loc=(0, 0, 0)):
    mb = MB()
    # Multi-tiered stylized cumulus anvil cloud bank (width ~10.2 m, depth ~4.4 m, height ~4.0 m)
    # Tier 1: Flat-bottomed dusk-violet shadow base puffs (z = 0.0..1.45 m)
    base_puffs = [
        ((0.0,   0.0,  0.62), (2.45, 1.55, 0.62), 10),
        ((-2.15, 0.12, 0.58), (1.85, 1.38, 0.56), 11),
        ((2.20, -0.08, 0.58), (1.92, 1.42, 0.56), 12),
        ((-3.65, 0.22, 0.52), (1.28, 1.05, 0.48), 13),
        ((3.72,  0.15, 0.52), (1.32, 1.08, 0.48), 14),
        ((-0.95, -0.78, 0.54), (1.35, 1.05, 0.50), 15),
        ((1.10,  -0.75, 0.54), (1.40, 1.08, 0.50), 16),
    ]
    for p_loc, p_sc, sd in base_puffs:
        v, f = ico(1.0, 2, p_loc, p_sc, jit=0.04, jscale=1.2, seed=sd)
        # Flatten the underside slightly for that classic stylized horizon cloud base
        v = [Vector((pt.x, pt.y, max(0.02, pt.z if pt.z > 0.38 else 0.02 + (pt.z) * 0.45))) for pt in v]
        mb.add((v, f), M['cloud_base'], True)

    # Tier 2: Warm sunset peach-apricot mid-billows (z = 0.85..2.75 m)
    mid_puffs = [
        ((0.15,  -0.12, 1.65), (2.15, 1.48, 1.05), 20),
        ((-1.65, -0.05, 1.52), (1.68, 1.32, 0.95), 21),
        ((1.82,  -0.08, 1.56), (1.74, 1.35, 0.98), 22),
        ((-2.95,  0.10, 1.24), (1.25, 1.02, 0.78), 23),
        ((3.05,   0.08, 1.28), (1.28, 1.05, 0.80), 24),
        ((-0.55, -0.68, 1.35), (1.22, 0.96, 0.82), 25),
        ((0.88,  -0.65, 1.38), (1.26, 0.98, 0.84), 26),
        # Flanking detached wind-swept cloudlet wisps
        ((-4.55, -0.15, 1.05), (0.82, 0.58, 0.44), 27),
        ((4.62,   0.18, 1.12), (0.86, 0.60, 0.46), 28),
    ]
    for p_loc, p_sc, sd in mid_puffs:
        mb.add(ico(1.0, 2, p_loc, p_sc, jit=0.045, jscale=1.1, seed=sd), M['cloud_mid'], True)

    # Tier 3: Sunlit golden-cream cumulus crown puffs (z = 1.85..3.95 m)
    top_puffs = [
        ((0.08,   0.05, 2.78), (1.65, 1.32, 1.18), 30),
        ((-1.18,  0.02, 2.42), (1.28, 1.12, 0.96), 31),
        ((1.28,   0.04, 2.48), (1.34, 1.15, 1.02), 32),
        ((0.42,  -0.38, 3.18), (1.08, 0.95, 0.84), 33),
        ((-0.52, -0.32, 2.96), (0.96, 0.88, 0.78), 34),
        ((-2.18,  0.08, 1.98), (0.92, 0.82, 0.68), 35),
        ((2.28,   0.06, 2.04), (0.96, 0.85, 0.72), 36),
    ]
    for p_loc, p_sc, sd in top_puffs:
        mb.add(ico(1.0, 2, p_loc, p_sc, jit=0.04, jscale=1.2, seed=sd), M['cloud_top'], True)

    ob = mb.build('AE_ATM_SunsetCloudBank', asset_coll, origin_ground=True)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 2. AE_ATM_GlowingFloraCluster
def build_glowing_flora_cluster(loc=(0, 0, 0)):
    mb = MB()
    # Mossy earth & stone root-bed (r ~ 0.85 m)
    mb.add(ico(1.0, 2, (0, 0, 0.08), (0.82, 0.76, 0.12), jit=0.02, seed=1), M['moss_base'], True)
    mb.add(box((0.52, 0.44, 0.22), (-0.28, 0.18, 0.11), rot=(0.08, -0.12, 0.4), bevel=0.04, seg=1, jit=0.01, seed=2), M['stone_base'], True)
    mb.add(box((0.42, 0.36, 0.18), (0.32, -0.22, 0.09), rot=(-0.06, 0.10, -0.5), bevel=0.035, seg=1, jit=0.01, seed=3), M['stone_base'], True)

    # 8 broad rosette leaves with glowing cyan-mint central vein ribs
    for k in range(8):
        ang = TAU * k / 8 + 0.15
        len_l = 0.58 if k % 2 == 0 else 0.46
        w_l = 0.24 if k % 2 == 0 else 0.20
        pitch = math.radians(26 if k % 2 == 0 else 38)
        lv, lf = make_leaf_blade(len_l, w_l, 0.018, 0.06)
        R = Euler((pitch, 0, ang - math.pi / 2), 'XYZ').to_matrix()
        base_p = Vector((math.cos(ang) * 0.12, math.sin(ang) * 0.12, 0.10))
        mb.add(([R @ p + base_p for p in lv], lf), M['flora_leaf'], True)
        # Glowing central vein ridge along upper face of leaf
        v_pts = [R @ Vector((0, u * len_l * 0.90, (u * (1.2 - 0.5 * u)) * 0.06 + 0.012)) + base_p for u in (0.1, 0.35, 0.62, 0.88)]
        mb.add(tube(resample(v_pts, 6), [0.010, 0.009, 0.008, 0.007, 0.005, 0.003], 6, True), M['flora_vein'], True)

    # 5 arching lantern-blossom stalks with hanging glowing cyan bells and golden stamen drops
    stalk_specs = [
        # (yaw_deg, reach_r, peak_z, bell_scale)
        (-25, 0.46, 1.56, 1.00),
        (45,  0.42, 1.38, 0.88),
        (125, 0.44, 1.46, 0.92),
        (-135, 0.38, 1.22, 0.82),
        (10,  0.28, 1.04, 0.74),
    ]
    for idx, (yaw_d, r_ch, z_pk, b_sc) in enumerate(stalk_specs):
        ang = math.radians(yaw_d - 90)
        dx, dy = math.cos(ang), math.sin(ang)
        pts = resample([
            (dx * 0.06, dy * 0.06, 0.10),
            (dx * 0.14, dy * 0.14, z_pk * 0.48),
            (dx * 0.28, dy * 0.28, z_pk * 0.88),
            (dx * (r_ch * 0.82), dy * (r_ch * 0.82), z_pk),
            (dx * r_ch, dy * r_ch, z_pk - 0.14 * b_sc),
        ], 12)
        radii = [lerp(0.032, 0.012, i / 11) * b_sc for i in range(12)]
        mb.add(tube(pts, radii, 8, True), M['flora_stem'], True)

        # Hanging fluted lantern bell at pts[-1]
        tip = pts[-1]
        # Leafy calyx cap above bell
        calyx_prof = [(0.0, 0.02 * b_sc), (0.045 * b_sc, 0.0), (0.095 * b_sc, -0.055 * b_sc), (0.0, -0.055 * b_sc)]
        cv, cf = lathe(calyx_prof, 8)
        mb.add((xf(cv, tip), cf), M['flora_leaf'], True)
        # Fluted glowing cyan bell corolla (z from -0.04 to -0.26 * b_sc)
        bell_prof = [
            (0.0,          -0.04 * b_sc),
            (0.065 * b_sc, -0.06 * b_sc),
            (0.095 * b_sc, -0.14 * b_sc),
            (0.135 * b_sc, -0.23 * b_sc),
            (0.115 * b_sc, -0.25 * b_sc),
            (0.0,          -0.22 * b_sc),
        ]
        bv, bf = lathe(bell_prof, 12, rfun=lambda t, z, r: r * (1.0 + 0.08 * math.cos(6 * t)))
        mb.add((xf(bv, tip), bf), M['flora_bell'], True)
        # Glowing golden stamen droplet hanging just below the bell opening
        mb.add(uvs(0.036 * b_sc, 10, 8, loc=tip + Vector((0, 0, -0.265 * b_sc)), scale=(0.85, 0.85, 1.35)), M['firefly_glow'], True)

    # 4 spiraled glowing fiddlehead shoots & spore orbs around the base
    for k_s in range(4):
        ang_s = TAU * k_s / 4 + 0.6
        dx, dy = math.cos(ang_s), math.sin(ang_s)
        s_pts = resample([
            (dx * 0.18, dy * 0.18, 0.10),
            (dx * 0.26, dy * 0.26, 0.34),
            (dx * 0.32, dy * 0.32, 0.56),
            (dx * 0.25, dy * 0.25, 0.64),
            (dx * 0.21, dy * 0.21, 0.57),
        ], 10)
        mb.add(tube(s_pts, [lerp(0.020, 0.008, i / 9) for i in range(10)], 6, True), M['flora_vein'], True)
        mb.add(uvs(0.028, 8, 6, loc=s_pts[-1]), M['flora_bell'], True)

    ob = mb.build('AE_ATM_GlowingFloraCluster', asset_coll, origin_ground=True)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 3. AE_ATM_FireflyPollenSwarm
def build_firefly_pollen_swarm(loc=(0, 0, 0)):
    mb = MB()
    # Lightweight ground-contact mossy stone & fern anchor + ascending helical swarm of reusable low-poly fireflies & pollen motes
    mb.add(ico(1.0, 1, (0, 0, 0.06), (0.48, 0.44, 0.08), jit=0.015, seed=1), M['moss_base'], True)
    mb.add(box((0.36, 0.30, 0.16), (0.05, -0.04, 0.08), bevel=0.03, seg=1, jit=0.008, seed=2), M['stone_base'], True)
    for ang_f in (-0.6, 0.8, 2.3):
        lv, lf = make_leaf_blade(0.36, 0.14, 0.012, 0.04)
        R = Euler((math.radians(32), 0, ang_f), 'XYZ').to_matrix()
        mb.add(([R @ p + Vector((0, 0, 0.08)) for p in lv], lf), M['flora_leaf'], True)

    # 3 graceful ascending S-curve light-trail wisp ribbons (visualizing the swarm current)
    for k_t in range(3):
        ph = TAU * k_t / 3
        t_pts = []
        for i in range(10):
            u = i / 9
            ang = ph + u * 2.4
            r = lerp(0.38, 0.68, math.sin(u * math.pi * 0.85))
            z = lerp(0.24, 1.78, u)
            t_pts.append(Vector((math.cos(ang) * r, math.sin(ang) * r, z)))
        radii = [(lerp(0.004, 0.016, math.sin(math.pi * i / 9)), 0.004) for i in range(10)]
        mb.add(tube(t_pts, radii, 6, True), M['trail_wisp'], True)

    # 9 stylized low-poly winged fireflies spiraling from z = 0.35 m to 1.92 m
    for k in range(9):
        u = k / 8
        ang = k * 1.45 + 0.3
        r = lerp(0.36, 0.82, 0.35 + 0.65 * math.sin(u * math.pi * 0.9))
        pos = Vector((math.cos(ang) * r, math.sin(ang) * r, lerp(0.36, 1.92, u)))
        yaw = ang + math.pi * 0.45
        R = Euler((math.radians(-18), math.radians(10 * math.sin(k)), yaw), 'XYZ').to_matrix()
        # Head/thorax (dark umber) + glowing golden lantern abdomen
        mb.add(([R @ p + pos for p in ico(0.028, 1, (0, -0.025, 0), (0.85, 1.15, 0.82))[0]],
                ico(0.028, 1)[1]), M['mote_body'], True)
        mb.add(([R @ p + pos for p in ico(0.046, 1, (0, 0.032, -0.006), (0.90, 1.35, 0.88))[0]],
                ico(0.046, 1)[1]), M['firefly_glow'], True)
        # Pair of V-spread stylized wings
        for side in (-1, 1):
            wv, wf = box((0.088, 0.036, 0.008), (side * 0.048, -0.005, 0.024),
                         rot=(0.25, side * -0.48, side * 0.22), bevel=0.002, seg=1)
            mb.add(([R @ p + pos for p in wv], wf), M['firefly_wing'], True)

    # 10 floating luminous cyan & gold pollen motes (reusable low-poly icosphere motes)
    rng = random.Random(305)
    for k_p in range(10):
        ang_p = k_p * 1.85 + 0.9
        r_p = rng.uniform(0.25, 0.88)
        z_p = lerp(0.28, 1.86, k_p / 9)
        pos_p = (math.cos(ang_p) * r_p, math.sin(ang_p) * r_p, z_p)
        rad_p = rng.uniform(0.024, 0.038)
        p_mat = M['pollen_cyan'] if k_p % 2 == 0 else M['firefly_glow']
        mb.add(ico(rad_p, 1, pos_p), p_mat, True)

    ob = mb.build('AE_ATM_FireflyPollenSwarm', asset_coll, origin_ground=True)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 4. AE_ATM_AutumnLeafDrift
def build_autumn_leaf_drift(loc=(0, 0, 0)):
    mb = MB()
    # Weathered stone curb & root segment catching a banked drift of autumn leaves + rising wind-gust leaf swirl
    mb.add(box((0.78, 0.42, 0.24), (-0.42, 0.28, 0.12), rot=(0.05, -0.08, 0.32), bevel=0.04, seg=1, jit=0.012, seed=1), M['stone_base'], True)
    root_pts = resample([(-0.95, 0.05, 0.04), (-0.45, 0.12, 0.16), (0.18, 0.22, 0.12), (0.75, 0.08, 0.04)], 8)
    mb.add(tube(root_pts, [0.065, 0.078, 0.072, 0.064, 0.058, 0.050, 0.042, 0.032], 8, True), M['root_wood'], True)

    # Banked autumn leaf drift cushions on the ground (layered russet, amber, crimson, gold mounds)
    drift_mounds = [
        ((-0.25, -0.05, 0.09), (0.68, 0.52, 0.11), M['leaf_russet'],  10),
        ((0.28,  -0.12, 0.08), (0.62, 0.48, 0.10), M['leaf_orange'],  11),
        ((-0.58, -0.18, 0.08), (0.48, 0.42, 0.09), M['leaf_crimson'], 12),
        ((0.02,   0.08, 0.14), (0.52, 0.40, 0.10), M['leaf_gold'],    13),
        ((0.62,   0.05, 0.07), (0.44, 0.36, 0.08), M['leaf_russet'],  14),
    ]
    for d_loc, d_sc, d_mat, sd in drift_mounds:
        mb.add(ico(1.0, 2, d_loc, d_sc, jit=0.02, seed=sd), d_mat, True)

    leaf_mats = [M['leaf_gold'], M['leaf_orange'], M['leaf_crimson'], M['leaf_russet']]
    rng = random.Random(405)
    # 16 large crisp 3D leaves scattered across the ground drift
    for k in range(16):
        ang = TAU * k / 16 + rng.uniform(-0.18, 0.18)
        r = rng.uniform(0.12, 0.92)
        lx = math.cos(ang) * r * 1.15
        ly = math.sin(ang) * r * 0.85 - 0.06
        lz = 0.12 + max(0.0, 0.10 * (1.0 - r))
        lv, lf = make_leaf_blade(rng.uniform(0.24, 0.34), rng.uniform(0.15, 0.22), 0.016, 0.035)
        rot = (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), rng.uniform(0, TAU))
        mb.add((xf(lv, (lx, ly, lz), rot), lf), leaf_mats[k % 4], True)

    # 14 wind-swept autumn leaves ascending in a dynamic S-curve gust (z = 0.28..1.48 m)
    for k in range(14):
        u = k / 13
        ang = u * 3.6 - 0.8
        r = lerp(0.32, 0.78, math.sin(u * math.pi * 0.85))
        gx = math.cos(ang) * r + 0.18 * u
        gy = math.sin(ang) * r
        gz = lerp(0.26, 1.46, u)
        lv, lf = make_leaf_blade(rng.uniform(0.24, 0.32), rng.uniform(0.15, 0.21), 0.016, 0.045)
        rot = (math.radians(28 + 25 * math.sin(k)), math.radians(22 * math.cos(k)), ang + math.pi * 0.5)
        mb.add((xf(lv, (gx, gy, gz), rot), lf), leaf_mats[(k + 1) % 4], True)

    ob = mb.build('AE_ATM_AutumnLeafDrift', asset_coll, origin_ground=True)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 5. AE_ATM_MistRibbonCards
def build_mist_ribbon_cards(loc=(0, 0, 0)):
    mb = MB()
    # Subtle mossy boundary stones at z = 0.0 so ground-contact origin is exact (min_z = 0.0000 m)
    for sx, sy, sd in [(-1.45, -0.42, 1), (0.15, 0.38, 2), (1.52, -0.28, 3)]:
        mb.add(ico(1.0, 1, (sx, sy, 0.06), (0.34, 0.28, 0.07), jit=0.012, seed=sd), M['moss_base'], True)
        mb.add(box((0.28, 0.22, 0.12), (sx + 0.08, sy, 0.06), bevel=0.025, seg=1, jit=0.006, seed=sd + 10), M['stone_base'], True)

    # 6 undulating S-curved 3D mist/fog ribbon cards at 3 altitude/color bands (ready for UV-scroll / Fresnel fade)
    ribbon_specs = [
        # (x_center, y_center, z_center, length_x, height_z, wave_amp, phase, mat_choice)
        (-0.35, -0.58, 0.32, 4.20, 0.26, 0.24, 0.0, M['mist_low']),
        ( 0.42,  0.48, 0.42, 4.45, 0.28, 0.26, 1.4, M['mist_low']),
        (-0.52,  0.02, 0.78, 4.85, 0.30, 0.28, 0.7, M['mist_mid']),
        ( 0.58, -0.32, 0.96, 4.35, 0.26, 0.24, 2.2, M['mist_mid']),
        (-0.18,  0.32, 1.28, 3.95, 0.24, 0.22, 1.1, M['mist_high']),
        ( 0.25, -0.12, 1.48, 3.45, 0.20, 0.18, 2.8, M['mist_high']),
    ]
    for xc, yc, zc, len_x, h_z, w_amp, ph, r_mat in ribbon_specs:
        pts = []
        radii = []
        N_SEG = 14
        for i in range(N_SEG):
            u = i / (N_SEG - 1)
            x = xc + (u - 0.5) * len_x
            y = yc + w_amp * math.sin(u * math.pi * 2.0 + ph)
            z = zc + 0.08 * math.sin(u * math.pi * 1.5 + ph)
            pts.append(Vector((x, y, z)))
            # Taper softly to points at both ends so silhouette is organic billowy mist, not rectangular planes
            env = math.sin(u * math.pi) ** 0.75
            billow = 1.0 + 0.22 * math.sin(u * math.pi * 3.0 + ph)
            # In tube along +X, N is Y (thickness) and B is Z (vertical ribbon height)
            radii.append((max(0.008, 0.024 * env), max(0.012, h_z * 0.5 * env * billow)))
        mb.add(tube(pts, radii, 8, True), r_mat, True)

    ob = mb.build('AE_ATM_MistRibbonCards', asset_coll, origin_ground=True)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 6. AE_ATM_AncientCrystalCluster
def build_ancient_crystal_cluster(loc=(0, 0, 0)):
    mb = MB()
    # Weathered ruin-stone & moss geode pedestal with carved gold geometric ring collar
    mb.add(ico(1.0, 2, (0, 0, 0.10), (1.08, 0.98, 0.14), jit=0.025, seed=1), M['moss_base'], True)
    sv, sf = lathe([(0, 0.0), (0.96, 0.0), (0.92, 0.24), (0.72, 0.42), (0, 0.42)], 8, phase=math.pi / 8)
    mb.add((jitter(sv, 0.015, 2.0, 2), sf), M['stone_base'], False)
    # Carved golden rune collar around pedestal top
    gv, gf = band(0.68, 0.76, 0.08, 8, 0.005)
    mb.add((xf(gv, (0, 0, 0.30)), gf), M['rune_gold'], False)

    # Central towering hexagonal Aether Crystal Spire + 8 radiating secondary prisms + 6 basal shards
    crystals = [
        # (pos_xyz, radius, height, rot_xyz_deg, mat_choice, seed)
        (( 0.00,  0.00, 0.28), 0.26, 2.38, ( 4,  -3,  15), M['crys_core'],   10),
        ((-0.24, -0.18, 0.30), 0.19, 1.72, (16, -22,  35), M['crys_cyan'],   11),
        (( 0.26, -0.14, 0.30), 0.18, 1.58, (14,  24, -20), M['crys_cyan'],   12),
        (( 0.08,  0.26, 0.30), 0.20, 1.65, (-20,  8,  50), M['crys_violet'], 13),
        ((-0.32,  0.20, 0.26), 0.16, 1.32, (-18, -28, 110), M['crys_cyan'],  14),
        (( 0.34,  0.18, 0.26), 0.16, 1.26, (-16,  30, -65), M['crys_violet'], 15),
        ((-0.44, -0.05, 0.22), 0.14, 1.05, ( 8, -38,  12), M['crys_violet'], 16),
        (( 0.45, -0.04, 0.22), 0.14, 0.98, ( 6,  40, -18), M['crys_cyan'],   17),
        (( 0.00, -0.36, 0.22), 0.15, 1.08, (34,   2,   5), M['crys_violet'], 18),
        # 6 smaller outer basal shards
        ((-0.58, -0.28, 0.14), 0.10, 0.62, (28, -42,  20), M['crys_violet'], 20),
        (( 0.56, -0.26, 0.14), 0.10, 0.58, (26,  44, -25), M['crys_violet'], 21),
        ((-0.52,  0.38, 0.14), 0.11, 0.66, (-30, -35, 45), M['crys_cyan'],   22),
        (( 0.54,  0.36, 0.14), 0.10, 0.60, (-28,  38, -40), M['crys_violet'], 23),
        ((-0.18, -0.52, 0.14), 0.09, 0.52, (42, -12,  10), M['crys_cyan'],   24),
        (( 0.22, -0.50, 0.14), 0.09, 0.48, (40,  15, -15), M['crys_violet'], 25),
    ]
    for c_pos, c_rad, c_h, c_rot, c_mat, sd in crystals:
        cv, cf = make_hex_crystal(c_rad, c_h, 0.28, sd)
        rot_r = tuple(math.radians(a) for a in c_rot)
        mb.add((xf(cv, c_pos, rot_r), cf), c_mat, False)

    # 3 small floating resonant crystal shards hovering around the upper spire
    for fx, fy, fz, fr, fh, sd in [
        (-0.46, -0.18, 1.88, 0.065, 0.32, 31),
        ( 0.48,  0.12, 2.04, 0.060, 0.28, 32),
        ( 0.08, -0.42, 2.22, 0.055, 0.26, 33),
    ]:
        # Double-ended bipyramid floating crystal shard
        fv, ff = lathe([(0, 0.0), (fr, fh * 0.45), (fr * 0.85, fh * 0.62), (0, fh)], 6)
        mb.add((xf(fv, (fx, fy, fz), (0.2, -0.15, sd * 0.4)), ff), M['crys_core'], False)

    ob = mb.build('AE_ATM_AncientCrystalCluster', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# Build all 6 Atmospheric assets spaced along X
ASSETS = [
    build_sunset_cloud_bank((-16.0, 0.0, 0.0)),
    build_glowing_flora_cluster((-8.0, 0.0, 0.0)),
    build_firefly_pollen_swarm((-3.5, 0.0, 0.0)),
    build_autumn_leaf_drift((1.5, 0.0, 0.0)),
    build_mist_ribbon_cards((7.5, 0.0, 0.0)),
    build_ancient_crystal_cluster((14.0, 0.0, 0.0)),
]

# Setup warm sunset twilight lighting suitable for atmospheric assets
setup_render((1400, 1000), 48, '#282330', 0.80)
ground(56, '#322E36', 0.0, stage_coll)
light('PREVIEW_Sun', 'SUN', (-10, -10, 12), (52, 0, -36), 3.4, '#FFCEA0', coll=stage_coll, angle=6.0)
light('PREVIEW_Fill', 'AREA', (11, -12, 8), (55, 0, 35), 850, '#C4D8FF', 10.0, stage_coll)
light('PREVIEW_Rim', 'AREA', (0, 14, 9), (-45, 0, 180), 750, '#FFB884', 8.0, stage_coll)

for ob in ASSETS:
    cam = camera('CAM_' + ob.name, 55, stage_coll)
    frame(cam, [ob], (-0.62, -1.0, 0.42), 0.84)

cam_all = camera('CAM_Atmosphere_Ensemble', 45, stage_coll)
frame(cam_all, ASSETS, (-0.20, -1.0, 0.36), 0.88)
bpy.context.scene.camera = cam_all

if PACK_BLEND.exists():
    PACK_BLEND.unlink()
save_new(PACK_BLEND)
print('CP03_05_PACK_SAVED', PACK_BLEND, len(ASSETS))
