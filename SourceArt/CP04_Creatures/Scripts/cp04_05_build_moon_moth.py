"""CP04-05 Moon Moth (AE_CRE_MoonMoth) builder + fresh-process verification runner.
Usage:
  Build:  blender -b --factory-startup --python cp04_05_build_moon_moth.py -- build
  Verify: blender -b --factory-startup --python cp04_05_build_moon_moth.py -- verify
"""
import sys, math, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures\Scripts')
from ae_cre_common import *

ASSET = 'AE_CRE_MoonMoth'
BLEND_PATH = ROOT / 'Production' / f'{ASSET}_v001.blend'
REV_DIR = ROOT / 'Review' / ASSET
VAL_JSON = ROOT / 'Reports' / 'CP04-05_MoonMoth_Validation.json'


def build():
    reset()
    coll = collection(ASSET)
    stage = collection('PREVIEW_Staging')
    root = bpy.data.objects.new(f'{ASSET}_ROOT', None)
    root.empty_display_size = 0.22
    coll.objects.link(root)

    M = dict(
        fur_cream=mat('AE_MM_Fur_Cream', '#F5E4CC', 0.85, '#E2C8A8', 0.38, 6.0),
        thorax_tan=mat('AE_MM_Thorax_WarmTan', '#B48E74', 0.84, '#9A745C', 0.40, 6.5),
        abdomen_lav=mat('AE_MM_Abdomen_Lavender', '#8672A2', 0.82, '#6E5B8A', 0.40, 6.5),
        eye_dark=mat('AE_MM_Eye_DarkTeal', '#112028', 0.20),
        eye_teal=mat('AE_MM_Eye_TealGlow', '#388892', 0.26, emit='#42AAB6', emit_str=0.80),
        eye_glint=mat('AE_MM_Eye_Glint', '#FFFFFF', 0.10, emit='#FFFFFF', emit_str=2.5),
        antenna_glow=mat('AE_MM_Antenna_GoldGlow', '#FFD86B', 0.38, '#F2B23E', 0.35, 6.0,
                         emit='#FFC444', emit_str=1.25, rim_col='#FFF0A8', rim_str=1.75, rim_blend=0.42),
        wing_blue=mat('AE_MM_Wing_DuskBlue', '#5578B4', 0.65, '#6C64A8', 0.55, 4.0,
                      emit='#42609E', emit_str=0.22, rim_col='#92B8F2', rim_str=0.45, rim_blend=0.42),
        wing_violet=mat('AE_MM_Wing_Periwinkle', '#7464AA', 0.66, '#8E68AA', 0.50, 4.5,
                        emit='#625098', emit_str=0.22, rim_col='#C498E8', rim_str=0.45, rim_blend=0.42),
        wing_rim=mat('AE_MM_Wing_RimPeachGold', '#F5AD6E', 0.48, '#E2826E', 0.45, 5.0,
                     emit='#FF9E58', emit_str=0.85, rim_col='#FFDCA0', rim_str=1.35, rim_blend=0.40),
        wing_vein=mat('AE_MM_Wing_VeinLight', '#92BCE6', 0.55, emit='#82B2E8', emit_str=0.55),
        moon_glow=mat('AE_MM_Moon_PatternGold', '#FFE478', 0.35, emit='#FFD44C', emit_str=1.55),
    )

    PARTS = []
    P = lambda name, mb, mods=(('SUB', 1),): add_part(ASSET, name, mb, coll, root, PARTS, mods=mods)

    # 1. Head: cute round fuzzy cream moth head at (0, -0.085, 0.515)
    head_mb = MB()
    head_mb.add(uvs(1.0, 22, 16, loc=(0, -0.088, 0.518), scale=(0.056, 0.052, 0.050)), M['fur_cream'], True)
    for sx in (-1, 0, 1):
        f_vf = fur_tuft(length=0.032, width=0.018, thick=0.010, droop=0.004, rows=4, seg=8)
        head_mb.add(orient(f_vf, Vector((sx * 0.012, -0.105, 0.555)), Vector((sx * 0.25, -0.45, 0.85)).normalized(), (0, -1, 0)), M['fur_cream'], True)
    P('Head', head_mb)

    # 2. Eye_L and Eye_R: large glossy dark-teal compound eyes with glowing cyan-teal rim & white glint (1st Detail callout)
    for side, tag in ((1, 'L'), (-1, 'R')):
        em = MB()
        ep = Vector((side * 0.038, -0.122, 0.512))
        en = Vector((side * 0.52, -0.84, 0.08)).normalized()
        em.add(orient(uvs(1.0, 18, 12, loc=(0, 0, 0.001), scale=(0.022, 0.024, 0.012)), ep, en, (0, 0, 1)), M['eye_teal'], True)
        em.add(orient(uvs(1.0, 18, 12, loc=(-side * 0.002, 0.002, 0.004), scale=(0.018, 0.020, 0.011)), ep, en, (0, 0, 1)), M['eye_dark'], True)
        em.add(orient(uvs(0.0052, 10, 8, loc=(-side * 0.005, 0.006, 0.014)), ep, en, (0, 0, 1)), M['eye_glint'], True)
        P(f'Eye_{tag}', em, mods=())

    # 3. Antenna_L and Antenna_R: glowing golden feathered leaf-plume antennae (1st Detail callout)
    for side, tag in ((1, 'L'), (-1, 'R')):
        ant_mb = MB()
        base_p = Vector((side * 0.020, -0.088, 0.555))
        ant_dir = Vector((side * 0.52, -0.12, 0.84)).normalized()
        roll_up = Vector((0, -1, 0))
        s_pts = [Vector((0, -0.008 * math.sin(math.pi * i / 10), 0.175 * i / 10)) for i in range(11)]
        s_r = [lerp(0.008, 0.003, i / 10) for i in range(11)]
        ant_mb.add(orient(tube(s_pts, s_r, 8, True), base_p, ant_dir, roll_up), M['antenna_glow'], True)
        plume_vf = leaf_blade(length=0.148, width=0.036, thick=0.009, curl=-0.010, cup=0.006, rows=10, seg=12)
        plume_vf = (xf(plume_vf[0], (0, 0, 0.028)), plume_vf[1])
        ant_mb.add(orient(plume_vf, base_p, ant_dir, roll_up), M['antenna_glow'], True)
        for k_b in range(5):
            u_b = 0.25 + k_b * 0.14
            z_b = 0.028 + 0.148 * u_b
            w_b = 0.036 * math.sin(math.pi * (u_b ** 0.78)) * 1.08
            for sb in (-1, 1):
                b_pts = [Vector((0, -0.004, z_b - 0.008)), Vector((sb * w_b, -0.002, z_b + 0.012))]
                ant_mb.add(orient(tube(b_pts, [0.004, 0.002], 6, True), base_p, ant_dir, roll_up), M['antenna_glow'], True)
        P(f'Antenna_{tag}', ant_mb)

    # 4. Thorax_Fluff_Collar & Abdomen & Legs_Tucked
    th_mb = MB()
    th_mb.add(uvs(1.0, 20, 14, loc=(0, -0.068, 0.468), scale=(0.072, 0.064, 0.048), jit=0.003, seed=2), M['fur_cream'], True)
    for k_c in range(12):
        ang_c = TAU * k_c / 12
        cp = Vector((math.cos(ang_c) * 0.062, -0.068 + math.sin(ang_c) * 0.054, 0.462))
        cd = Vector((math.cos(ang_c) * 0.65, math.sin(ang_c) * 0.65, -0.55)).normalized()
        f_vf = fur_tuft(length=0.042, width=0.026, thick=0.014, droop=0.005, rows=4, seg=8)
        th_mb.add(orient(f_vf, cp, cd, (0, 0, 1)), M['fur_cream'], True)
    th_mb.add(uvs(1.0, 18, 12, loc=(0, -0.055, 0.415), scale=(0.056, 0.052, 0.058)), M['thorax_tan'], True)
    for sx in (-1, 1):
        chev = [Vector((0, -0.106, 0.402)), Vector((sx * 0.026, -0.102, 0.428))]
        th_mb.add(tube(chev, [0.006, 0.004], 8, True), M['wing_rim'], True)
    P('Thorax_Fluff_Collar', th_mb)

    ab_mb = MB()
    ab_pts = resample([
        (0, -0.038, 0.395),
        (0, -0.022, 0.345),
        (0, -0.008, 0.295),
        (0,  0.005, 0.248),
    ], 9)
    ab_r = [(0.046, 0.044), (0.048, 0.046), (0.045, 0.043), (0.040, 0.038), (0.034, 0.032),
            (0.028, 0.026), (0.020, 0.019), (0.012, 0.012), (0.005, 0.005)]
    ab_mb.add(tube(ab_pts, ab_r, 16, True, rfun=lambda a, b: 1.0 + 0.06 * math.sin(a * TAU * 5)), M['abdomen_lav'], True)
    P('Abdomen', ab_mb)

    leg_mb = MB()
    for side in (-1, 1):
        for idx_l, z_l in enumerate((0.445, 0.418, 0.392)):
            lp = [
                Vector((side * 0.038, -0.088, z_l)),
                Vector((side * 0.058, -0.112, z_l - 0.022)),
                Vector((side * 0.042, -0.118, z_l - 0.048)),
            ]
            leg_mb.add(tube(resample(lp, 5), [0.007, 0.006, 0.005, 0.004, 0.003], 8, True), M['fur_cream'], True)
        tas = resample([
            (side * 0.042, -0.055, 0.385),
            (side * 0.068, -0.045, 0.305),
            (side * 0.082, -0.035, 0.235),
        ], 6)
        leg_mb.add(tube(tas, [0.005, 0.004, 0.0035, 0.004, 0.006, 0.003], 8, True), M['wing_rim'], True)
    P('Legs_Tucked', leg_mb)

    # 5. Exact wing midplane Y function so front & back patterns sit identically proud of both surfaces!
    def wing_y(x, y_base=0.0):
        return y_base + 0.095 * (abs(x) / 0.45) ** 1.3

    def build_wing_slab(poly_xz, thick=0.010, y_base=0.0):
        cx = sum(p[0] for p in poly_xz) / len(poly_xz)
        cz = sum(p[1] for p in poly_xz) / len(poly_xz)
        rings = []
        for frac, y_side in [(0.0, -1.0), (0.55, -1.0), (0.92, -0.7), (1.0, 0.0), (0.92, 0.7), (0.55, 1.0), (0.0, 1.0)]:
            if frac <= 1e-5:
                rings.append([Vector((cx, wing_y(cx, y_base) + y_side * thick * 0.5, cz))])
            else:
                r_pts = []
                for (px, pz) in poly_xz:
                    x = lerp(cx, px, frac)
                    z = lerp(cz, pz, frac)
                    r_pts.append(Vector((x, wing_y(x, y_base) + y_side * thick * 0.5, z)))
                rings.append(r_pts)
        return loft(rings, True, False, False)

    # 6. Forewing_L / R and Forewing_Patterns_L / R (Crescent Moon + Golden Rim + Veins on BOTH Front & Back faces!)
    fw_base_poly = [
        (0.038, 0.468),
        (0.115, 0.535),
        (0.225, 0.605),
        (0.345, 0.652),
        (0.425, 0.662),
        (0.452, 0.638),
        (0.442, 0.585),
        (0.395, 0.520),
        (0.315, 0.465),
        (0.215, 0.432),
        (0.115, 0.425),
        (0.042, 0.438),
    ]
    fw_pts_2d = [(v.x, v.y) for v in resample([Vector((x, z, 0)) for (x, z) in fw_base_poly + [fw_base_poly[0]]], 36)][:-1]

    for side, tag in ((1, 'L'), (-1, 'R')):
        poly_s = [(side * x, z) for (x, z) in fw_pts_2d]
        if side < 0:
            poly_s = list(reversed(poly_s))
        fw_mb = MB()
        fw_mb.add(build_wing_slab(poly_s, thick=0.010, y_base=0.0), M['wing_blue'], True)
        rim_path = [Vector((side * x, wing_y(x, 0.0), z)) for (x, z) in fw_pts_2d]
        fw_mb.add(tube(rim_path, 0.010, 10, closed_path=True), M['wing_rim'], True)
        P(f'Forewing_{tag}', fw_mb)

        # Forewing patterns embedded through the full thickness of the wing so they shine equally on Front AND Back!
        fp_mb = MB()
        mc_x, mc_z = side * 0.255, 0.545
        cres_pts = []
        for j in range(15):
            u = j / 14
            ang = lerp(-math.pi * 0.72, math.pi * 0.72, u)
            rot_a = ang + (0.35 if side > 0 else math.pi - 0.35)
            px = mc_x + math.cos(rot_a) * 0.046
            pz = mc_z + math.sin(rot_a) * 0.046
            cres_pts.append(Vector((px, wing_y(px, 0.0), pz)))
        # Isotropic circular cross-section (radius up to 0.012 > half-slab 0.005) so it protrudes cleanly on BOTH front & back!
        cres_r = [max(0.0058, 0.0135 * math.sin(math.pi * (j + 0.3) / 14.6)) for j in range(15)]
        fp_mb.add(tube(cres_pts, cres_r, 12, True), M['moon_glow'], True)

        # 3 glowing golden teardrop/star spots near outer wingtip (protruding on both sides)
        for (sx, sz, sr) in [(0.365, 0.608, 0.014), (0.398, 0.572, 0.011), (0.340, 0.505, 0.010)]:
            px = side * sx
            fp_mb.add(uvs(1.0, 10, 8, loc=(px, wing_y(px, 0.0), sz), scale=(sr * 1.2, 0.0085, sr * 0.85)), M['moon_glow'], True)

        # Delicate raised wing veins radiating from shoulder (protruding on both sides)
        for (vx1, vz1, vx2, vz2) in [
            (0.055, 0.455, 0.205, 0.545),
            (0.055, 0.450, 0.315, 0.525),
            (0.055, 0.445, 0.265, 0.462),
        ]:
            v_pts = resample([Vector((side * vx1, wing_y(vx1, 0.0), vz1)), Vector((side * vx2, wing_y(vx2, 0.0), vz2))], 6)
            for k_v in range(len(v_pts)):
                v_pts[k_v].y = wing_y(v_pts[k_v].x, 0.0)
            fp_mb.add(tube(v_pts, 0.0068, 8, True), M['wing_vein'], True)
        P(f'Forewing_Patterns_{tag}', fp_mb, mods=())

    # 7. Hindwing_L / R and Hindwing_Patterns_L / R (Rounded lower wing + Swallowtail Streamer + Circular Moon Ring!)
    hw_base_poly = [
        (0.036, 0.432),
        (0.125, 0.422),
        (0.235, 0.405),
        (0.285, 0.368),
        (0.278, 0.318),
        (0.222, 0.282),
        (0.152, 0.272),
        (0.118, 0.215),
        (0.095, 0.145),
        (0.072, 0.215),
        (0.055, 0.305),
        (0.034, 0.385),
    ]
    hw_pts_2d = [(v.x, v.y) for v in resample([Vector((x, z, 0)) for (x, z) in hw_base_poly + [hw_base_poly[0]]], 36)][:-1]
    HW_Y_OFF = 0.016

    for side, tag in ((1, 'L'), (-1, 'R')):
        poly_s = [(side * x, z) for (x, z) in hw_pts_2d]
        if side < 0:
            poly_s = list(reversed(poly_s))
        hw_mb = MB()
        hw_mb.add(build_wing_slab(poly_s, thick=0.010, y_base=HW_Y_OFF), M['wing_violet'], True)
        rim_path = [Vector((side * x, wing_y(x, HW_Y_OFF), z)) for (x, z) in hw_pts_2d]
        hw_mb.add(tube(rim_path, 0.009, 10, closed_path=True), M['wing_rim'], True)
        P(f'Hindwing_{tag}', hw_mb)

        # Hindwing patterns: glowing circular Moon Ring in main lobe + secondary dot + streamer vein (protruding on BOTH sides!)
        hp_mb = MB()
        rc_x, rc_z = side * 0.178, 0.348
        ring_pts = []
        for j in range(20):
            ang = TAU * j / 20
            px = rc_x + math.cos(ang) * 0.030
            pz = rc_z + math.sin(ang) * 0.030
            ring_pts.append(Vector((px, wing_y(px, HW_Y_OFF), pz)))
        hp_mb.add(tube(ring_pts, 0.0082, 10, closed_path=True), M['moon_glow'], True)
        px2 = side * 0.242
        hp_mb.add(uvs(1.0, 10, 8, loc=(px2, wing_y(px2, HW_Y_OFF), 0.342), scale=(0.011, 0.0082, 0.011)), M['moon_glow'], True)
        # Vein running down into the swallowtail streamer
        sv_pts = resample([Vector((side * 0.055, wing_y(0.055, HW_Y_OFF), 0.405)), Vector((side * 0.095, wing_y(0.095, HW_Y_OFF), 0.185))], 6)
        for k_v in range(len(sv_pts)):
            sv_pts[k_v].y = wing_y(sv_pts[k_v].x, HW_Y_OFF)
        hp_mb.add(tube(sv_pts, [0.0065, 0.0062, 0.0060, 0.0058, 0.0055, 0.0050], 8, True), M['wing_vein'], True)
        P(f'Hindwing_Patterns_{tag}', hp_mb, mods=())

    bpy.context.view_layer.update()
    setup_creature_stage(PARTS, stage, flying=True, hero_dir=(0.28, -0.96, 0.10), fill=0.86)
    save_blend(BLEND_PATH, overwrite=True)
    print('BUILT', BLEND_PATH)


if __name__ == '__main__':
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'build'
    if mode == 'build':
        build()
    elif mode == 'verify':
        verify_and_render_creature('CP04-05', ASSET, BLEND_PATH, REV_DIR, VAL_JSON, flying=True)
