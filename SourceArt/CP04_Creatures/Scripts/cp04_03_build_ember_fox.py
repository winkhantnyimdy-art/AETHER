"""CP04-03 Ember Fox (AE_CRE_EmberFox) builder + fresh-process verification runner.
Usage:
  Build:  blender -b --factory-startup --python cp04_03_build_ember_fox.py -- build
  Verify: blender -b --factory-startup --python cp04_03_build_ember_fox.py -- verify
"""
import sys, math, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures\Scripts')
from ae_cre_common import *

ASSET = 'AE_CRE_EmberFox'
BLEND_PATH = ROOT / 'Production' / f'{ASSET}_v001.blend'
REV_DIR = ROOT / 'Review' / ASSET
VAL_JSON = ROOT / 'Reports' / 'CP04-03_EmberFox_Validation.json'


def build():
    reset()
    coll = collection(ASSET)
    stage = collection('PREVIEW_Staging')
    root = bpy.data.objects.new(f'{ASSET}_ROOT', None)
    root.empty_display_size = 0.22
    coll.objects.link(root)

    M = dict(
        fur_orange=mat('AE_EF_Fur_BurntOrange', '#DC6934', 0.80, '#C25322', 0.42, 5.5),
        fur_cream=mat('AE_EF_Fur_Cream', '#F6DFC4', 0.84, '#E4C8A8', 0.38, 6.0),
        fur_spot=mat('AE_EF_Fur_AmberSpot', '#FAD4A6', 0.82, '#EAB982', 0.30, 7.0),
        fur_dark=mat('AE_EF_Fur_DarkTip', '#38231E', 0.78, '#261714', 0.35, 7.0),
        ear_inner=mat('AE_EF_Ear_InnerCream', '#F5D8B8', 0.84, '#E0C09C', 0.35, 7.0),
        nose=mat('AE_EF_Nose_Charcoal', '#221512', 0.42),
        eye_lash=mat('AE_EF_Eye_Lash', '#1C100D', 0.45),
        eye_sclera=mat('AE_EF_Eye_Sclera', '#F5E6D2', 0.35),
        eye_iris=mat('AE_EF_Eye_Amber', '#BA6820', 0.28, '#DF8B32', 0.40, 10.0),
        eye_pupil=mat('AE_EF_Eye_Pupil', '#100907', 0.15),
        eye_glint=mat('AE_EF_Eye_Glint', '#FFFFFF', 0.10, emit='#FFFFFF', emit_str=2.5),
        scarf_plum=mat('AE_EF_Scarf_Plum', '#583E66', 0.86, '#452F52', 0.45, 6.0),
        scarf_light=mat('AE_EF_Scarf_LavenderFold', '#725282', 0.86, '#5C406B', 0.40, 6.5),
        gold=mat('AE_EF_Medallion_Gold', '#EBA640', 0.36, '#C88428', 0.35, 8.0, metal=0.45, emit='#FFAC38', emit_str=0.35),
        ruby=mat('AE_EF_Medallion_Ruby', '#E3524A', 0.30, emit='#FF6255', emit_str=1.10),
        tail_orange=mat('AE_EF_Tail_WarmOrange', '#DF622C', 0.68, '#EC7E38', 0.40, 5.0,
                        emit='#FF6E24', emit_str=0.42, rim_col='#FFB85C', rim_str=0.85, rim_blend=0.42),
        tail_gold=mat('AE_EF_Tail_FlameGold', '#FFA834', 0.52, '#FFC44D', 0.40, 5.0,
                      emit='#FF9E2C', emit_str=0.72, rim_col='#FFE28A', rim_str=1.25, rim_blend=0.40),
        tail_swirl=mat('AE_EF_Tail_SwirlBright', '#FFF09E', 0.38, emit='#FFE270', emit_str=1.55),
    )

    PARTS = []
    P = lambda name, mb, mods=(('SUB', 1),): add_part(ASSET, name, mb, coll, root, PARTS, mods=mods)

    # 1. Body_Torso: compact agile fox torso + cream underbelly + cream-gold back spots
    torso_mb = MB()
    t_pts = resample([
        (0, -0.165, 0.305),
        (0, -0.095, 0.278),
        (0,  0.000, 0.272),
        (0,  0.105, 0.280),
        (0,  0.195, 0.275),
        (0,  0.235, 0.260),
    ], 11)
    t_r = [
        (0.072, 0.076),
        (0.092, 0.098),
        (0.096, 0.102),
        (0.090, 0.096),
        (0.084, 0.090),
        (0.082, 0.088),
        (0.085, 0.092),
        (0.088, 0.094),
        (0.082, 0.088),
        (0.068, 0.072),
        (0.044, 0.046),
    ]
    torso_mb.add(tube(t_pts, t_r, 18, True), M['fur_orange'], True)
    # Cream chest & underbelly strip
    b_pts = resample([
        (0, -0.175, 0.235),
        (0, -0.085, 0.202),
        (0,  0.035, 0.200),
        (0,  0.155, 0.215),
    ], 8)
    b_r = [(0.056, 0.032), (0.068, 0.038), (0.070, 0.038), (0.065, 0.036), (0.060, 0.034), (0.055, 0.032), (0.048, 0.028), (0.034, 0.022)]
    torso_mb.add(tube(b_pts, b_r, 14, True), M['fur_cream'], True)
    # Flush cream-amber spots along upper flanks/rump
    for sx in (-1, 1):
        for (sy, sz, sr) in [(0.02, 0.312, 0.015), (0.09, 0.322, 0.017), (0.16, 0.310, 0.015), (0.12, 0.285, 0.013)]:
            torso_mb.add(uvs(1.0, 10, 8, loc=(sx * 0.080, sy, sz), scale=(0.006, sr, sr * 0.85)), M['fur_spot'], True)
    P('Body_Torso', torso_mb)

    # 2. Head_Skull_Muzzle: unified diamond-wedge fox head with smooth cream cheek ruffs, pointed snout, nose & flush brow spots
    head_mb = MB()
    # Sculpted upper orange cranium & snout bridge
    h_pts = resample([
        (0, -0.095, 0.438),
        (0, -0.155, 0.452),
        (0, -0.215, 0.435),
        (0, -0.275, 0.408),
        (0, -0.335, 0.392),
        (0, -0.368, 0.388),
    ], 11)
    h_r = [
        (0.076, 0.070),
        (0.118, 0.102),
        (0.132, 0.106),
        (0.126, 0.095),
        (0.102, 0.078),
        (0.074, 0.060),
        (0.052, 0.046),
        (0.040, 0.036),
        (0.032, 0.030),
        (0.024, 0.024),
        (0.015, 0.015),
    ]
    head_mb.add(tube(h_pts, h_r, 20, True), M['fur_orange'], True)

    # Upper orange cheek-slope bridging cranium down to the outer cheek ruffs
    for side in (-1, 1):
        u_ruff = resample([
            (side * 0.075, -0.195, 0.435),
            (side * 0.128, -0.182, 0.420),
            (side * 0.168, -0.168, 0.408),
        ], 6)
        ur_rad = [(0.044, 0.042), (0.038, 0.036), (0.030, 0.028), (0.022, 0.020), (0.014, 0.012), (0.006, 0.006)]
        head_mb.add(tube(u_ruff, ur_rad, 12, True), M['fur_orange'], True)

    # Unified lower cream face mask + diamond cheek ruffs:
    c_pts = resample([
        (0, -0.120, 0.385),
        (0, -0.175, 0.388),
        (0, -0.225, 0.386),
        (0, -0.285, 0.380),
        (0, -0.345, 0.379),
        (0, -0.366, 0.382),
    ], 9)
    c_r = [
        (0.092, 0.038),
        (0.138, 0.052),
        (0.146, 0.056),
        (0.122, 0.048),
        (0.085, 0.038),
        (0.055, 0.032),
        (0.038, 0.026),
        (0.026, 0.020),
        (0.014, 0.014),
    ]
    head_mb.add(tube(c_pts, c_r, 18, True), M['fur_cream'], True)

    # Pointed lateral cheek ruff tips blended smoothly into the cream cheek mask
    for side in (-1, 1):
        ruff = resample([
            (side * 0.092, -0.198, 0.392),
            (side * 0.142, -0.180, 0.392),
            (side * 0.176, -0.165, 0.398),
            (side * 0.196, -0.152, 0.405),
        ], 7)
        r_rad = [(0.052, 0.048), (0.044, 0.040), (0.032, 0.030), (0.022, 0.020), (0.014, 0.012), (0.008, 0.007), (0.003, 0.003)]
        head_mb.add(tube(ruff, r_rad, 12, True), M['fur_cream'], True)

        # Flush teardrop brow markings oriented tangentially to the forehead surface (1st Detail callout!)
        bp1 = Vector((side * 0.042, -0.258, 0.478))
        bn1 = Vector((side * 0.35, -0.78, 0.52)).normalized()
        head_mb.add(orient(uvs(1.0, 12, 8, loc=(0, 0, 0.001), scale=(0.012, 0.018, 0.004)), bp1, bn1, (0, 0, 1)), M['fur_spot'], True)
        bp2 = Vector((side * 0.020, -0.238, 0.498))
        bn2 = Vector((side * 0.18, -0.72, 0.66)).normalized()
        head_mb.add(orient(uvs(1.0, 10, 8, loc=(0, 0, 0.001), scale=(0.008, 0.014, 0.003)), bp2, bn2, (0, 0, 1)), M['fur_spot'], True)

    # Dark charcoal nose button at tip of snout
    head_mb.add(uvs(1.0, 14, 10, loc=(0, -0.372, 0.392), scale=(0.022, 0.017, 0.016)), M['nose'], True)
    P('Head_Skull_Muzzle', head_mb)

    # 3. Eye_L and Eye_R: large expressive slanted fox eyes with dark winged upper lash, warm amber iris, pupil & glint
    for side, tag in ((1, 'L'), (-1, 'R')):
        em = MB()
        ep = Vector((side * 0.068, -0.262, 0.432))
        en = Vector((side * 0.54, -0.82, 0.16)).normalized()
        em.add(orient(uvs(1.0, 18, 12, loc=(0, 0, 0.002), scale=(0.030, 0.023, 0.011)), ep, en, (0, 0, 1)), M['eye_lash'], True)
        em.add(orient(uvs(1.0, 16, 10, loc=(0, 0, 0.005), scale=(0.026, 0.019, 0.010)), ep, en, (0, 0, 1)), M['eye_sclera'], True)
        em.add(orient(uvs(1.0, 18, 12, loc=(-side * 0.002, 0, 0.008), scale=(0.021, 0.018, 0.010)), ep, en, (0, 0, 1)), M['eye_iris'], True)
        em.add(orient(uvs(1.0, 16, 10, loc=(-side * 0.003, 0, 0.011), scale=(0.015, 0.014, 0.009)), ep, en, (0, 0, 1)), M['eye_pupil'], True)
        em.add(orient(uvs(0.0055, 10, 8, loc=(-side * 0.006, 0.006, 0.017)), ep, en, (0, 0, 1)), M['eye_glint'], True)
        lash = resample([
            ep + Vector((-side * 0.014, -0.020, -0.006)),
            ep + Vector((side * 0.004, -0.018, 0.015)),
            ep + Vector((side * 0.022, -0.004, 0.019)),
            ep + Vector((side * 0.032,  0.014, 0.016)),
        ], 7)
        em.add(tube(lash, [0.003, 0.0065, 0.0080, 0.0080, 0.0070, 0.0050, 0.0025], 8, True), M['eye_lash'], True)
        P(f'Eye_{tag}', em, mods=())

    # 4. Ear_L and Ear_R: wide, forward-facing cupped triangular fox ears (broad X width, dark tips, cream inner hollow!)
    for side, tag in ((1, 'L'), (-1, 'R')):
        ear_mb = MB()
        base_p = Vector((side * 0.068, -0.162, 0.482))
        ear_dir = Vector((side * 0.34, -0.05, 0.94)).normalized()
        roll_up = Vector((0, -1, 0))
        # Note: in tube() along Z, rx is along Y (depth) and ry is along X (width)! So put width in ry!
        e_pts = [Vector((0, 0.006 * (i / 10) ** 1.5, 0.210 * i / 10)) for i in range(11)]
        e_r = [(0.024 * (1.0 - 0.65 * (i / 10)),
                0.072 * (math.sin(math.pi * (0.16 + 0.84 * (i / 10)) ** 0.78) ** 0.82)) for i in range(11)]
        ear_mb.add(orient(tube(e_pts[:7], e_r[:7], 16, True), base_p, ear_dir, roll_up), M['fur_orange'], True)
        ear_mb.add(orient(tube(e_pts[5:], e_r[5:], 16, True), base_p, ear_dir, roll_up), M['fur_dark'], True)
        # Wide cream-peach inner ear hollow facing forward (-Y in local space -> +Y in orient with roll_up=(0,-1,0))
        in_pts = [Vector((0, 0.012 + 0.004 * (i / 8) ** 1.5, 0.015 + 0.150 * i / 8)) for i in range(9)]
        in_r = [(0.012 * (1.0 - 0.6 * (i / 8)),
                 0.050 * (math.sin(math.pi * (0.18 + 0.82 * (i / 8)) ** 0.8) ** 0.85)) for i in range(9)]
        ear_mb.add(orient(tube(in_pts, in_r, 14, True), base_p, ear_dir, roll_up), M['ear_inner'], True)
        P(f'Ear_{tag}', ear_mb)

    # 5. Neck_Scarf_Plum & Scarf_Diamond_Medallion (2nd Detail callout: V-shaped purple bandana bib + prominent gold/ruby diamond!)
    scarf_mb = MB()
    ring_p = []
    for j in range(32):
        t = TAU * j / 32
        front_k = max(0.0, -math.sin(t))
        ring_p.append(Vector((math.cos(t) * 0.088, -0.140 + math.sin(t) * 0.095, 0.342 - 0.025 * front_k)))
    scarf_mb.add(tube(ring_p, (0.022, 0.018), 12, closed_path=True), M['scarf_light'], True)

    bib_pts = resample([
        (0, -0.222, 0.335),
        (0, -0.240, 0.295),
        (0, -0.242, 0.252),
        (0, -0.230, 0.215),
    ], 8)
    bib_r = [
        (0.018, 0.078),
        (0.020, 0.072),
        (0.020, 0.062),
        (0.018, 0.050),
        (0.016, 0.038),
        (0.014, 0.026),
        (0.011, 0.016),
        (0.007, 0.007),
    ]
    scarf_mb.add(tube(bib_pts, bib_r, 14, True), M['scarf_plum'], True)
    P('Neck_Scarf_Plum', scarf_mb)

    # Prominent Gold & Ruby Diamond Medallion sitting proudly on the front of the V-bib (2nd Detail callout!)
    med_mb = MB()
    mp = Vector((0, -0.266, 0.278))
    mn = Vector((0, -0.98, -0.16)).normalized()
    r_d = 0.034
    corners = [Vector((0, r_d * 1.15, 0)), Vector((-r_d, 0, 0)), Vector((0, -r_d * 1.15, 0)), Vector((r_d, 0, 0))]
    for c0, c1 in zip(corners, corners[1:] + corners[:1]):
        bar = tube([c0, c1], (0.0075, 0.0060), 8, True)
        med_mb.add(orient(bar, mp, mn, (0, 0, 1)), M['gold'], True)
    gem_vf = box((0.034, 0.038, 0.014), (0, 0, 0.002), rot=(0, 0, math.radians(45)), bevel=0.003, seg=2)
    med_mb.add(orient(gem_vf, mp, mn, (0, 0, 1)), M['ruby'], True)
    for side in (-1, 1):
        sp = Vector((side * 0.092, -0.105, 0.312))
        sn = Vector((side * 0.92, -0.25, 0.28)).normalized()
        med_mb.add(orient(box((0.022, 0.034, 0.010), bevel=0.002), sp, sn, (0, 0, 1)), M['scarf_plum'], True)
        med_mb.add(orient(box((0.012, 0.012, 0.012), (0, -0.006, 0.002), rot=(0, 0, math.radians(45)), bevel=0.002), sp, sn, (0, 0, 1)), M['gold'], True)
    P('Scarf_Diamond_Medallion', med_mb, mods=())

    # 6. Legs (Front_L, Front_R, Back_L, Back_R) with dark chocolate-charcoal stockings & paws at z=0.0
    for side, tag in ((1, 'L'), (-1, 'R')):
        fl = MB()
        fu = resample([
            (side * 0.062, -0.135, 0.255),
            (side * 0.062, -0.140, 0.175),
            (side * 0.060, -0.145, 0.105),
        ], 7)
        fl.add(tube(fu, [(0.038, 0.042), (0.034, 0.038), (0.030, 0.033), (0.026, 0.028), (0.024, 0.026), (0.022, 0.024), (0.021, 0.022)], 12, True), M['fur_orange'], True)
        fs = resample([
            (side * 0.060, -0.145, 0.112),
            (side * 0.058, -0.148, 0.055),
            (side * 0.058, -0.152, 0.018),
        ], 6)
        fl.add(tube(fs, [(0.0215, 0.0225), (0.020, 0.021), (0.019, 0.020), (0.020, 0.021), (0.022, 0.024), (0.024, 0.026)], 12, True), M['fur_dark'], True)
        paw_vf = lathe([(0.026, 0.0), (0.028, 0.010), (0.024, 0.024), (0.0, 0.026)], 14, sy=1.22)
        fl.add((xf(paw_vf[0], (side * 0.058, -0.158, 0.0)), paw_vf[1]), M['fur_dark'], True)
        P(f'Leg_Front_{tag}', fl)

        bl = MB()
        bu = resample([
            (side * 0.068, 0.155, 0.265),
            (side * 0.068, 0.175, 0.185),
            (side * 0.064, 0.198, 0.115),
        ], 7)
        bl.add(tube(bu, [(0.048, 0.058), (0.044, 0.052), (0.036, 0.042), (0.030, 0.034), (0.026, 0.030), (0.023, 0.026), (0.021, 0.023)], 12, True), M['fur_orange'], True)
        bs = resample([
            (side * 0.064, 0.198, 0.122),
            (side * 0.062, 0.185, 0.060),
            (side * 0.062, 0.175, 0.018),
        ], 6)
        bl.add(tube(bs, [(0.0215, 0.0235), (0.020, 0.022), (0.019, 0.021), (0.020, 0.022), (0.022, 0.024), (0.024, 0.026)], 12, True), M['fur_dark'], True)
        bl.add((xf(paw_vf[0], (side * 0.062, 0.170, 0.0)), paw_vf[1]), M['fur_dark'], True)
        P(f'Leg_Back_{tag}', bl)

    # 7. Luminous Fire Tail (Tail_Flame_Base, Tail_Flame_Core, Tail_Flame_Swirls)
    # Slimmer in X (rx up to 0.092) and tall in Z/Y (ry up to 0.132) with warm orange base, golden-amber core, and bright yellow spiral swirls!
    tail_path = resample([
        (0, 0.205, 0.268),
        (0, 0.265, 0.232),
        (0, 0.345, 0.218),
        (0, 0.425, 0.248),
        (0, 0.478, 0.315),
        (0, 0.488, 0.398),
        (0, 0.448, 0.465),
        (0, 0.398, 0.492),
        (0, 0.368, 0.478),
    ], 18)
    tail_radii = [
        (0.038, 0.044),
        (0.056, 0.068),
        (0.074, 0.095),
        (0.088, 0.118),
        (0.094, 0.132),
        (0.096, 0.138),
        (0.092, 0.134),
        (0.086, 0.126),
        (0.078, 0.114),
        (0.068, 0.100),
        (0.058, 0.086),
        (0.048, 0.072),
        (0.038, 0.056),
        (0.028, 0.042),
        (0.020, 0.030),
        (0.013, 0.019),
        (0.008, 0.011),
        (0.004, 0.005),
    ]
    tb_mb = MB()
    tb_mb.add(tube(tail_path[:11], tail_radii[:11], 18, True), M['tail_orange'], True)
    P('Tail_Flame_Base', tb_mb)

    tc_mb = MB()
    gold_path = [p + Vector((0, 0.008, 0.008)) for p in tail_path[5:]]
    gold_r = [(rx * 0.98, ry * 1.02) for (rx, ry) in tail_radii[5:]]
    tc_mb.add(tube(gold_path, gold_r, 18, True), M['tail_gold'], True)
    P('Tail_Flame_Core', tc_mb)

    # Distinct raised pale-yellow spiral flame swirls on both flanks + outer flame flicks (3rd Detail callout!)
    sw_mb = MB()
    for side in (-1, 1):
        swirl_pts = []
        for i in range(18):
            u = i / 17
            ang = u * TAU * 1.25 - 0.5
            r_s = lerp(0.082, 0.012, u ** 0.85)
            cy = 0.415 + math.cos(ang) * r_s
            cz = 0.312 + math.sin(ang) * r_s
            # Sit proudly outside the tail flank (rx ~ 0.094) so the bright yellow spiral reads clearly!
            cx = side * lerp(0.098, 0.072, u)
            swirl_pts.append(Vector((cx, cy, cz)))
        sw_r = [(0.012, 0.016 * math.sin(math.pi * (i + 0.5) / 18)) for i in range(18)]
        sw_mb.add(tube(swirl_pts, sw_r, 10, True), M['tail_swirl'], True)

        # Outer flame flicks along the tail silhouette
        flick1 = resample([
            (0, 0.365, 0.195),
            (0, 0.445, 0.185),
            (0, 0.505, 0.225),
        ], 6)
        sw_mb.add(tube(flick1, [(0.024, 0.022), (0.028, 0.026), (0.024, 0.022), (0.018, 0.016), (0.011, 0.010), (0.004, 0.004)], 10, True), M['tail_gold'], True)

        flick2 = resample([
            (0, 0.475, 0.345),
            (0, 0.535, 0.395),
            (0, 0.552, 0.448),
        ], 6)
        sw_mb.add(tube(flick2, [(0.022, 0.020), (0.026, 0.024), (0.022, 0.020), (0.016, 0.014), (0.010, 0.009), (0.004, 0.004)], 10, True), M['tail_swirl'], True)
    P('Tail_Flame_Swirls', sw_mb)

    bpy.context.view_layer.update()
    lo, hi, _ = world_bbox(PARTS)
    if abs(lo.z) > 1e-5:
        for o in PARTS:
            o.location.z -= lo.z
    bpy.context.view_layer.update()

    setup_creature_stage(PARTS, stage, flying=False, hero_dir=(0.68, -0.88, 0.12), fill=0.84)
    save_blend(BLEND_PATH, overwrite=True)
    print('BUILT', BLEND_PATH)


if __name__ == '__main__':
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'build'
    if mode == 'build':
        build()
    elif mode == 'verify':
        verify_and_render_creature('CP04-03', ASSET, BLEND_PATH, REV_DIR, VAL_JSON, flying=False)
