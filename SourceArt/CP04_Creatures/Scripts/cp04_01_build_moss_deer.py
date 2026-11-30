"""CP04-01 Moss Deer (AE_CRE_MossDeer) builder + fresh-process verification runner.
Usage:
  Build:  blender -b --factory-startup --python cp04_01_build_moss_deer.py -- build
  Verify: blender -b --factory-startup --python cp04_01_build_moss_deer.py -- verify
"""
import sys, math, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures\Scripts')
from ae_cre_common import *

ASSET = 'AE_CRE_MossDeer'
BLEND_PATH = ROOT / 'Production' / f'{ASSET}_v001.blend'
REV_DIR = ROOT / 'Review' / ASSET
VAL_JSON = ROOT / 'Reports' / 'CP04-01_MossDeer_Validation.json'


def build():
    reset()
    coll = collection(ASSET)
    stage = collection('PREVIEW_Staging')
    root = bpy.data.objects.new(f'{ASSET}_ROOT', None)
    root.empty_display_size = 0.25
    coll.objects.link(root)

    M = dict(
        coat_brown=mat('AE_MD_Coat_WarmBrown', '#A67046', 0.82, '#8C5934', 0.45, 5.0),
        coat_dark=mat('AE_MD_Coat_DarkBlaze', '#724528', 0.84, '#5A341D', 0.40, 6.0),
        coat_sock=mat('AE_MD_Coat_LowerLeg', '#BA885E', 0.84, '#9E6E47', 0.40, 6.0),
        fur_cream=mat('AE_MD_Fur_Cream', '#F1DCC0', 0.85, '#DEC4A2', 0.40, 6.0),
        ear_inner=mat('AE_MD_Ear_InnerPeach', '#EBCAB2', 0.84, '#D6B198', 0.35, 7.0),
        nose=mat('AE_MD_Nose_Dark', '#2B1912', 0.45),
        eye_lash=mat('AE_MD_Eye_Lash', '#1E110B', 0.45),
        eye_sclera=mat('AE_MD_Eye_Sclera', '#F3E5D0', 0.35),
        eye_iris=mat('AE_MD_Eye_Iris', '#5C4538', 0.28, '#7A8E9E', 0.50, 12.0),
        eye_pupil=mat('AE_MD_Eye_Pupil', '#0E0806', 0.15),
        eye_glint=mat('AE_MD_Eye_Glint', '#FFFFFF', 0.10, emit='#FFFFFF', emit_str=2.5),
        antler=mat('AE_MD_Antler_Glow', '#FFE6A3', 0.38, '#F6C96B', 0.40, 5.0,
                   emit='#FFC857', emit_str=1.25, rim_col='#FFF3C4', rim_str=1.95, rim_blend=0.42),
        moss_base=mat('AE_MD_Moss_Green', '#5B7D3B', 0.88, '#48662D', 0.50, 6.5),
        moss_light=mat('AE_MD_Moss_LightGreen', '#759B4C', 0.86, '#5F823B', 0.45, 7.5),
        flower_pink=mat('AE_MD_Flower_Pink', '#F4C4D4', 0.72, '#E09FB5', 0.35, 10.0),
        flower_gold=mat('AE_MD_Flower_CenterGold', '#F7CA56', 0.55, emit='#FFD873', emit_str=0.8),
        hoof=mat('AE_MD_Hoof_Dark', '#382A22', 0.62, '#281D17', 0.35, 9.0),
    )

    PARTS = []
    P = lambda name, mb, mods=(('SUB', 1),): add_part(ASSET, name, mb, coll, root, PARTS, mods=mods)

    # 1. Body_Torso: graceful deer barrel from chest (y=-0.27) to rump (y=+0.38)
    torso_mb = MB()
    torso_pts = resample([
        (0, -0.27, 0.585),
        (0, -0.18, 0.575),
        (0, -0.05, 0.575),
        (0, 0.10, 0.585),
        (0, 0.24, 0.600),
        (0, 0.35, 0.590),
        (0, 0.40, 0.565),
    ], 13)
    torso_r = [
        (0.088, 0.095),
        (0.132, 0.145),
        (0.140, 0.150),
        (0.134, 0.144),
        (0.126, 0.136),
        (0.130, 0.140),
        (0.126, 0.134),
        (0.122, 0.130),
        (0.130, 0.138),
        (0.134, 0.140),
        (0.120, 0.124),
        (0.092, 0.094),
        (0.050, 0.052),
    ]
    torso_mb.add(tube(torso_pts, torso_r, 18, True), M['coat_brown'], True)
    P('Body_Torso', torso_mb)

    # 2. Body_Cream_Belly_Chest: plush cream chest bib, throat strip, underbelly, and subtle fawn spots
    belly_mb = MB()
    chest_pts = resample([
        (0, -0.305, 0.865),
        (0, -0.282, 0.745),
        (0, -0.270, 0.635),
        (0, -0.240, 0.535),
        (0, -0.100, 0.468),
        (0, 0.080, 0.475),
        (0, 0.240, 0.498),
        (0, 0.335, 0.535),
    ], 12)
    chest_r = [
        (0.040, 0.028),
        (0.058, 0.042),
        (0.084, 0.062),
        (0.106, 0.076),
        (0.110, 0.065),
        (0.104, 0.055),
        (0.094, 0.050),
        (0.088, 0.046),
        (0.084, 0.044),
        (0.078, 0.042),
        (0.068, 0.038),
        (0.044, 0.028),
    ]
    belly_mb.add(tube(chest_pts, chest_r, 14, True), M['fur_cream'], True)
    # Soft cream rump patch under tail + fawn spots on flanks
    belly_mb.add(uvs(1.0, 14, 10, loc=(0, 0.372, 0.552), scale=(0.082, 0.042, 0.072)), M['fur_cream'], True)
    for sx in (-1, 1):
        for (sy, sz, sr) in [(-0.14, 0.565, 0.015), (0.01, 0.555, 0.014), (0.16, 0.575, 0.016), (0.28, 0.555, 0.015)]:
            belly_mb.add(uvs(1.0, 10, 8, loc=(sx * 0.125, sy, sz), scale=(0.010, sr, sr * 0.82)), M['fur_cream'], True)
    P('Body_Cream_Belly_Chest', belly_mb)

    # 3. Neck: upright graceful deer neck
    neck_mb = MB()
    neck_pts = resample([
        (0, -0.17, 0.595),
        (0, -0.21, 0.685),
        (0, -0.245, 0.775),
        (0, -0.275, 0.865),
        (0, -0.290, 0.925),
    ], 10)
    neck_r = [
        (0.112, 0.118),
        (0.104, 0.110),
        (0.094, 0.100),
        (0.085, 0.092),
        (0.078, 0.085),
        (0.073, 0.080),
        (0.070, 0.076),
        (0.068, 0.074),
        (0.066, 0.072),
        (0.062, 0.068),
    ]
    neck_mb.add(tube(neck_pts, neck_r, 16, True), M['coat_brown'], True)
    P('Neck', neck_mb)

    # 4. Head_Skull_Muzzle: sculpted cranium, brow, tapering muzzle, cream lower cheek/jaw, dark forehead V-blaze, nose
    head_mb = MB()
    head_pts = resample([
        (0, -0.245, 0.955),
        (0, -0.295, 0.968),
        (0, -0.355, 0.958),
        (0, -0.420, 0.932),
        (0, -0.485, 0.914),
        (0, -0.525, 0.908),
    ], 11)
    head_r = [
        (0.070, 0.068),
        (0.092, 0.088),
        (0.096, 0.090),
        (0.092, 0.084),
        (0.082, 0.074),
        (0.068, 0.062),
        (0.056, 0.052),
        (0.048, 0.046),
        (0.042, 0.040),
        (0.036, 0.034),
        (0.025, 0.024),
    ]
    head_mb.add(tube(head_pts, head_r, 18, True), M['coat_brown'], True)
    # Dark brown forehead V-blaze and brow accents (1st Detail callout)
    blaze_pts = resample([
        (0, -0.265, 1.024),
        (0, -0.325, 1.028),
        (0, -0.385, 1.002),
        (0, -0.435, 0.962),
    ], 7)
    blaze_r = [(0.052, 0.020), (0.056, 0.022), (0.046, 0.018), (0.036, 0.016), (0.026, 0.014), (0.016, 0.010), (0.008, 0.006)]
    head_mb.add(tube(blaze_pts, blaze_r, 12, True), M['coat_dark'], True)
    # Cream lower muzzle, jaw, and cheek below the eyes (kept cleanly below z=0.935 so eyes are 100% unobstructed!)
    jaw_pts = resample([
        (0, -0.300, 0.902),
        (0, -0.370, 0.892),
        (0, -0.450, 0.888),
        (0, -0.518, 0.896),
    ], 8)
    jaw_r = [(0.076, 0.038), (0.082, 0.042), (0.072, 0.038), (0.058, 0.034), (0.048, 0.032), (0.042, 0.030), (0.036, 0.026), (0.024, 0.018)]
    head_mb.add(tube(jaw_pts, jaw_r, 14, True), M['fur_cream'], True)
    # Subtle cream brow arch line ABOVE each eye (not covering the eye)
    for sx in (-1, 1):
        brow_pts = [
            Vector((sx * 0.052, -0.398, 0.968)),
            Vector((sx * 0.074, -0.365, 0.986)),
            Vector((sx * 0.080, -0.332, 0.976)),
        ]
        head_mb.add(tube(brow_pts, [0.006, 0.009, 0.006], 8, True), M['fur_cream'], True)
    # Cute dark triangular nose pad at muzzle tip
    head_mb.add(uvs(1.0, 14, 10, loc=(0, -0.528, 0.914), scale=(0.026, 0.020, 0.019)), M['nose'], True)
    P('Head_Skull_Muzzle', head_mb)

    # 5. Eye_L and Eye_R: prominent, soulful almond deer eyes sitting proudly on the surface of the head
    for side, tag in ((1, 'L'), (-1, 'R')):
        em = MB()
        ep = Vector((side * 0.079, -0.366, 0.955))
        en = Vector((side * 0.80, -0.58, 0.12)).normalized()
        # Dark outer eyeliner socket rim
        em.add(orient(uvs(1.0, 18, 12, loc=(0, 0.0, 0.002), scale=(0.030, 0.023, 0.012)), ep, en, (0, 0, 1)), M['eye_lash'], True)
        # Subtle pale sclera outer corner
        em.add(orient(uvs(1.0, 16, 10, loc=(0, 0.0, 0.005), scale=(0.026, 0.019, 0.011)), ep, en, (0, 0, 1)), M['eye_sclera'], True)
        # Rich warm brown/slate-blue iris dome
        em.add(orient(uvs(1.0, 18, 12, loc=(-side * 0.002, 0.0, 0.008), scale=(0.021, 0.018, 0.011)), ep, en, (0, 0, 1)), M['eye_iris'], True)
        # Deep black pupil
        em.add(orient(uvs(1.0, 16, 10, loc=(-side * 0.003, 0.0, 0.011), scale=(0.015, 0.014, 0.010)), ep, en, (0, 0, 1)), M['eye_pupil'], True)
        # Crisp white catchlight glint on upper-front of eye
        em.add(orient(uvs(0.0055, 10, 8, loc=(-side * 0.006, 0.006, 0.018)), ep, en, (0, 0, 1)), M['eye_glint'], True)
        # Thick winged upper eyelash arch (1st Detail callout)
        lash_pts = resample([
            ep + Vector((side * 0.004, -0.026, -0.004)),
            ep + Vector((side * 0.012, -0.012, 0.016)),
            ep + Vector((side * 0.013, 0.012, 0.018)),
            ep + Vector((side * 0.006, 0.032, 0.015)),
        ], 7)
        em.add(tube(lash_pts, [0.0035, 0.0065, 0.0080, 0.0080, 0.0070, 0.0055, 0.0030], 8, True), M['eye_lash'], True)
        P(f'Eye_{tag}', em, mods=())

    # 6. Ear_L and Ear_R: cupped leaf-shaped deer ears with warm brown back and peach-cream inner hollow
    for side, tag in ((1, 'L'), (-1, 'R')):
        ear_mb = MB()
        base_p = Vector((side * 0.072, -0.265, 0.992))
        ear_dir = Vector((side * 0.82, 0.28, 0.50)).normalized()
        up_vec = Vector((0, -0.88, 0.48)).normalized()
        outer_vf = leaf_blade(length=0.185, width=0.052, thick=0.014, curl=-0.012, cup=0.016, rows=9, seg=12)
        inner_vf = leaf_blade(length=0.155, width=0.036, thick=0.006, curl=-0.010, cup=0.012, rows=8, seg=10)
        inner_vf = (xf(inner_vf[0], (0, -0.007, 0.018)), inner_vf[1])
        ear_mb.add(orient(outer_vf, base_p, ear_dir, up_vec), M['coat_brown'], True)
        ear_mb.add(orient(inner_vf, base_p, ear_dir, up_vec), M['ear_inner'], True)
        P(f'Ear_{tag}', ear_mb)

    # 7. Antler_L and Antler_R: backward-sweeping golden-glowing main beam with 3 upward/forward curving tines
    for side, tag in ((1, 'L'), (-1, 'R')):
        ant_mb = MB()
        # Look at Side & 3/4 views in reference: main beam sweeps backward & upward from crown (y=-0.27 -> y=-0.04, z=1.02 -> 1.29)
        beam = resample([
            (side * 0.038, -0.272, 1.015),
            (side * 0.075, -0.220, 1.075),
            (side * 0.122, -0.150, 1.135),
            (side * 0.155, -0.085, 1.200),
            (side * 0.162, -0.040, 1.265),
            (side * 0.145, -0.025, 1.320),
        ], 12)
        beam_r = [0.020, 0.0185, 0.017, 0.016, 0.015, 0.0145, 0.014, 0.013, 0.012, 0.011, 0.0095, 0.0075]
        ant_mb.add(tube(beam, beam_r, 10, True), M['antler'], True)
        ant_mb.add(uvs(0.008, 10, 8, loc=beam[-1]), M['antler'], True)

        # Tine 1: Front brow tine curving forward and upward over the brow
        t1 = resample([
            (side * 0.078, -0.215, 1.080),
            (side * 0.092, -0.265, 1.130),
            (side * 0.085, -0.295, 1.185),
        ], 7)
        ant_mb.add(tube(t1, [0.014, 0.013, 0.012, 0.011, 0.010, 0.0085, 0.0065], 10, True), M['antler'], True)
        ant_mb.add(uvs(0.007, 10, 8, loc=t1[-1]), M['antler'], True)

        # Tine 2: Mid-beam upward/forward tine
        t2 = resample([
            (side * 0.125, -0.145, 1.140),
            (side * 0.132, -0.175, 1.210),
            (side * 0.118, -0.195, 1.275),
        ], 7)
        ant_mb.add(tube(t2, [0.0135, 0.0125, 0.0115, 0.0105, 0.0095, 0.008, 0.0065], 10, True), M['antler'], True)
        ant_mb.add(uvs(0.007, 10, 8, loc=t2[-1]), M['antler'], True)

        # Tine 3: Rear-upper fork tine rising from upper beam
        t3 = resample([
            (side * 0.155, -0.080, 1.205),
            (side * 0.178, -0.095, 1.268),
            (side * 0.170, -0.115, 1.330),
        ], 7)
        ant_mb.add(tube(t3, [0.013, 0.012, 0.011, 0.010, 0.009, 0.0075, 0.006], 10, True), M['antler'], True)
        ant_mb.add(uvs(0.0065, 10, 8, loc=t3[-1]), M['antler'], True)

        ant_mb.add(uvs(1.0, 12, 8, loc=(side * 0.038, -0.272, 1.012), scale=(0.024, 0.024, 0.014)), M['coat_brown'], True)
        P(f'Antler_{tag}', ant_mb)

    # 8. Moss_Mantle: organic rounded moss pillows + overlapping leafy moss fronds draping shoulders, back, and rump
    moss_mb = MB()
    # Sculpted rounded moss cushions conforming to neck base (y=-0.23, z=0.66), shoulders, saddle, and rump (y=+0.39)
    cushions = [
        ((0.0, -0.21, 0.675), (0.118, 0.095, 0.065), (math.radians(-18), 0, 0), M['moss_light']),
        ((0.0, -0.10, 0.655), (0.148, 0.135, 0.078), (math.radians(-6), 0, 0),  M['moss_base']),
        ((0.0,  0.04, 0.652), (0.142, 0.145, 0.075), (0, 0, 0),                 M['moss_light']),
        ((0.0,  0.19, 0.662), (0.140, 0.145, 0.076), (math.radians(4), 0, 0),   M['moss_base']),
        ((0.0,  0.32, 0.652), (0.132, 0.115, 0.070), (math.radians(12), 0, 0),  M['moss_light']),
    ]
    for idx_c, (loc_c, sc_c, rot_c, mat_c) in enumerate(cushions):
        moss_mb.add(uvs(1.0, 16, 12, loc=loc_c, scale=sc_c, rot=rot_c, jit=0.008, seed=idx_c + 10), mat_c, True)
    # Flanking shoulder & hip moss lobes so the mantle hugs the rounded sides of the deer (not flat-topped!)
    for side in (-1, 1):
        for idx_s, (ly, lz, sx, sy, sz, pitch, roll) in enumerate([
            (-0.18, 0.635, 0.068, 0.085, 0.062, -12, side * 32),
            (-0.07, 0.625, 0.076, 0.105, 0.068, -4,  side * 36),
            ( 0.06, 0.622, 0.072, 0.105, 0.066,  0,  side * 36),
            ( 0.19, 0.630, 0.072, 0.105, 0.066,  4,  side * 36),
            ( 0.31, 0.622, 0.066, 0.090, 0.060, 10,  side * 34),
        ]):
            m_use = M['moss_base'] if idx_s % 2 == 0 else M['moss_light']
            moss_mb.add(uvs(1.0, 14, 10, loc=(side * 0.095, ly, lz), scale=(sx, sy, sz),
                            rot=(math.radians(pitch), math.radians(roll), 0), jit=0.006, seed=idx_s + 30), m_use, True)

    # Overlapping broad leaf-tufts hanging down along the lower edge and upper tiers of the moss cape (3rd Detail callout)
    rng = random.Random(42)
    for k in range(28):
        u = (k % 7) / 6.0
        tier = k // 7  # 0..3
        y = lerp(-0.20, 0.35, u) + rng.uniform(-0.015, 0.015)
        r_base = pl([(-0.22, 0.118), (-0.06, 0.146), (0.15, 0.138), (0.32, 0.136), (0.38, 0.102)], y)
        z_center = pl([(-0.22, 0.635), (-0.06, 0.610), (0.15, 0.612), (0.32, 0.618), (0.38, 0.600)], y)
        for side in (-1, 1):
            ang = side * lerp(0.38, 1.12, (tier + 0.4) / 3.8) + rng.uniform(-0.06, 0.06)
            nx, nz = math.sin(ang), math.cos(ang)
            pos = Vector((nx * r_base, y, z_center + nz * r_base * 0.85))
            t_dir = Vector((nx * 0.55, 0.25, -0.78)).normalized()
            n_up = Vector((nx, 0, nz)).normalized()
            tuft_vf = fur_tuft(length=0.088, width=0.046, thick=0.020, droop=0.014, rows=5, seg=8)
            mat_use = M['moss_light'] if (k + tier) % 2 == 0 else M['moss_base']
            moss_mb.add(orient(tuft_vf, pos, t_dir, n_up), mat_use, True)
    P('Moss_Mantle', moss_mb, mods=())

    # 9. Moss_Flowers: visible pale-pink 5-petal forest blossoms and buds nestled on the moss mantle
    fl_mb = MB()
    flower_spots = [
        ((0.078, -0.09, 0.708), (0.55, -0.12, 0.82), 0.032),
        ((-0.082, -0.03, 0.702), (-0.58, 0.05, 0.81), 0.030),
        ((0.085, 0.14, 0.702), (0.60, 0.08, 0.79), 0.034),
        ((-0.075, 0.21, 0.708), (-0.52, 0.15, 0.84), 0.030),
        ((0.025, 0.03, 0.728), (0.18, 0.0, 0.98), 0.028),
    ]
    for pos, nrm, rp in flower_spots:
        flower_5petal(Vector(pos), Vector(nrm), r_petal=rp, r_core=rp * 0.36,
                      mat_petal=M['flower_pink'], mat_core=M['flower_gold'], mb=fl_mb)
    for bpos in [(0.115, -0.15, 0.678), (-0.115, 0.08, 0.675), (0.105, 0.27, 0.680), (-0.095, -0.15, 0.682)]:
        fl_mb.add(uvs(0.012, 10, 8, loc=bpos, scale=(1.0, 1.0, 1.35)), M['flower_gold'], True)
    P('Moss_Flowers', fl_mb, mods=())

    # 10. Tail: short upturned deer tail with mossy top cap and fluffy cream underside
    tail_mb = MB()
    t_pts = resample([
        (0, 0.36, 0.595),
        (0, 0.42, 0.605),
        (0, 0.47, 0.590),
        (0, 0.50, 0.568),
    ], 7)
    t_r = [(0.046, 0.038), (0.052, 0.042), (0.050, 0.040), (0.044, 0.035), (0.035, 0.028), (0.024, 0.020), (0.012, 0.010)]
    tail_mb.add(tube(t_pts, t_r, 14, True), M['fur_cream'], True)
    t_top = [p + Vector((0, 0, 0.014)) for p in t_pts[:-1]]
    tail_mb.add(tube(t_top, [(0.044, 0.022), (0.048, 0.024), (0.044, 0.022), (0.036, 0.018), (0.026, 0.014), (0.014, 0.010)], 12, True), M['moss_base'], True)
    P('Tail', tail_mb)

    # 11. Legs (Front_L, Front_R, Back_L, Back_R) + Hooves with natural warm tan lower legs & z=0.0 ground contact
    for side, tag in ((1, 'L'), (-1, 'R')):
        fl_leg = MB()
        f_upper = resample([
            (side * 0.092, -0.195, 0.565),
            (side * 0.092, -0.190, 0.430),
            (side * 0.088, -0.182, 0.305),
            (side * 0.085, -0.188, 0.165),
        ], 10)
        f_r = [(0.054, 0.062), (0.048, 0.055), (0.042, 0.046), (0.036, 0.038), (0.034, 0.036),
               (0.035, 0.037), (0.031, 0.033), (0.028, 0.030), (0.026, 0.028), (0.025, 0.026)]
        fl_leg.add(tube(f_upper, f_r, 14, True), M['coat_brown'], True)
        f_sock = resample([
            (side * 0.085, -0.188, 0.175),
            (side * 0.084, -0.192, 0.100),
            (side * 0.084, -0.200, 0.040),
        ], 6)
        fl_leg.add(tube(f_sock, [(0.0255, 0.0265), (0.025, 0.026), (0.026, 0.027), (0.025, 0.026), (0.026, 0.028), (0.027, 0.029)], 14, True), M['coat_sock'], True)
        hx, hy = side * 0.084, -0.204
        hoof_prof = [(0.031, 0.0), (0.032, 0.012), (0.029, 0.032), (0.025, 0.048)]
        hv, hf = lathe(hoof_prof, 14, sy=1.18)
        fl_leg.add((xf(hv, (hx, hy, 0.0)), hf), M['hoof'], True)
        P(f'Leg_Front_{tag}', fl_leg)

        bl_leg = MB()
        b_upper = resample([
            (side * 0.098, 0.255, 0.575),
            (side * 0.098, 0.275, 0.445),
            (side * 0.092, 0.325, 0.315),
            (side * 0.088, 0.295, 0.170),
        ], 10)
        b_r = [(0.068, 0.084), (0.062, 0.076), (0.052, 0.064), (0.042, 0.050), (0.038, 0.044),
               (0.039, 0.045), (0.032, 0.036), (0.028, 0.032), (0.026, 0.029), (0.025, 0.027)]
        bl_leg.add(tube(b_upper, b_r, 14, True), M['coat_brown'], True)
        b_sock = resample([
            (side * 0.088, 0.295, 0.180),
            (side * 0.086, 0.278, 0.100),
            (side * 0.086, 0.265, 0.040),
        ], 6)
        bl_leg.add(tube(b_sock, [(0.0255, 0.0275), (0.025, 0.027), (0.026, 0.028), (0.025, 0.027), (0.026, 0.028), (0.027, 0.029)], 14, True), M['coat_sock'], True)
        bhx, bhy = side * 0.086, 0.260
        bhv, bhf = lathe(hoof_prof, 14, sy=1.18)
        bl_leg.add((xf(bhv, (bhx, bhy, 0.0)), bhf), M['hoof'], True)
        P(f'Leg_Back_{tag}', bl_leg)

    bpy.context.view_layer.update()
    lo, hi, _ = world_bbox(PARTS)
    if abs(lo.z) > 1e-5:
        for o in PARTS:
            o.location.z -= lo.z
    bpy.context.view_layer.update()

    setup_creature_stage(PARTS, stage, flying=False, hero_dir=(-0.75, -0.88, 0.12), fill=0.84)
    save_blend(BLEND_PATH, overwrite=True)
    print('BUILT', BLEND_PATH)


if __name__ == '__main__':
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'build'
    if mode == 'build':
        build()
    elif mode == 'verify':
        verify_and_render_creature('CP04-01', ASSET, BLEND_PATH, REV_DIR, VAL_JSON, flying=False)
