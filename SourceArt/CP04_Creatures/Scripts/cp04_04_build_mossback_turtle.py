"""CP04-04 Mossback Turtle (AE_CRE_MossbackTurtle) builder + fresh-process verification runner.
Usage:
  Build:  blender -b --factory-startup --python cp04_04_build_mossback_turtle.py -- build
  Verify: blender -b --factory-startup --python cp04_04_build_mossback_turtle.py -- verify
"""
import sys, math, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures\Scripts')
from ae_cre_common import *

ASSET = 'AE_CRE_MossbackTurtle'
BLEND_PATH = ROOT / 'Production' / f'{ASSET}_v001.blend'
REV_DIR = ROOT / 'Review' / ASSET
VAL_JSON = ROOT / 'Reports' / 'CP04-04_MossbackTurtle_Validation.json'


def build():
    reset()
    coll = collection(ASSET)
    stage = collection('PREVIEW_Staging')
    root = bpy.data.objects.new(f'{ASSET}_ROOT', None)
    root.empty_display_size = 0.22
    coll.objects.link(root)

    M = dict(
        skin_light=mat('AE_MT_Skin_SandBeige', '#D4B68E', 0.84, '#BFA078', 0.40, 6.0),
        skin_shade=mat('AE_MT_Skin_WarmTan', '#BD9E76', 0.86, '#A68760', 0.40, 6.5),
        skin_scale=mat('AE_MT_Skin_ScaleSpot', '#E8D2B2', 0.80, '#D6BE9C', 0.30, 8.0),
        claw=mat('AE_MT_Toe_ClawTan', '#947654', 0.72, '#7C6042', 0.35, 8.0),
        eye_rim=mat('AE_MT_Eye_Rim', '#221510', 0.45),
        eye_iris=mat('AE_MT_Eye_IrisBrown', '#5A3D2B', 0.28, '#422B1D', 0.35, 10.0),
        eye_pupil=mat('AE_MT_Eye_Pupil', '#0F0907', 0.15),
        eye_glint=mat('AE_MT_Eye_Glint', '#FFFFFF', 0.10, emit='#FFFFFF', emit_str=2.5),
        shell_brown=mat('AE_MT_Shell_Brown', '#764D32', 0.82, '#5E3B24', 0.45, 5.5),
        shell_dark=mat('AE_MT_Shell_GrooveDark', '#4E311E', 0.86, '#3B2314', 0.40, 6.0),
        plastron=mat('AE_MT_Shell_PlastronTan', '#C29664', 0.84, '#AA7E4E', 0.40, 6.0),
        moss_base=mat('AE_MT_Moss_Green', '#628434', 0.88, '#4E6C27', 0.50, 6.5),
        moss_light=mat('AE_MT_Moss_YellowGreen', '#7A9E44', 0.86, '#648534', 0.45, 7.5),
        mush_cap=mat('AE_MT_Mush_CoralRed', '#CC4434', 0.65, '#B23325', 0.38, 6.0),
        mush_spot=mat('AE_MT_Mush_CreamSpot', '#FCF2DF', 0.68, '#EFE0C6', 0.25, 8.0, emit='#FFF6E5', emit_str=0.25),
        mush_stalk=mat('AE_MT_Mush_StalkCream', '#EFE0C8', 0.84, '#DBC4A8', 0.38, 7.0),
        mush_gill=mat('AE_MT_Mush_GillTan', '#CEB292', 0.88, '#B89A7A', 0.40, 9.0),
        flower_pink=mat('AE_MT_Flower_Pink', '#F4C2D2', 0.70, '#E09AB0', 0.35, 10.0),
        sprout_gold=mat('AE_MT_Sprout_GlowGold', '#FFD866', 0.42, emit='#FFCC4D', emit_str=1.6),
    )

    PARTS = []
    P = lambda name, mb, mods=(('SUB', 1),): add_part(ASSET, name, mb, coll, root, PARTS, mods=mods)

    # 1. Shell_Carapace: warm brown domed upper tortoise shell (centered at y=+0.04, z=0.14..0.41)
    car_mb = MB()
    CAR_PROF = [
        (0.000, 0.135),
        (0.245, 0.140),
        (0.285, 0.165),
        (0.278, 0.215),
        (0.255, 0.275),
        (0.212, 0.335),
        (0.145, 0.382),
        (0.068, 0.408),
        (0.000, 0.415),
    ]
    cv, cf = lathe(CAR_PROF, 24, sx=1.02, sy=1.18)
    car_mb.add((xf(cv, (0, 0.04, 0)), cf), M['shell_brown'], True)
    P('Shell_Carapace', car_mb)

    # 2. Shell_Marginal_Scutes: 18 chunky beveled polygonal scute plates ringing the lower rim of the carapace
    scute_mb = MB()
    N_SCUTES = 18
    for k in range(N_SCUTES):
        t = TAU * k / N_SCUTES
        rx, ry = 0.288, 0.335
        px = math.cos(t) * rx
        py = 0.04 + math.sin(t) * ry
        front_arch = max(0.0, -math.sin(t)) ** 2
        pz = 0.168 + 0.028 * front_arch
        n_out = Vector((math.cos(t) / rx, math.sin(t) / ry, -0.32)).normalized()
        up_v = Vector((-math.cos(t) * 0.35, -math.sin(t) * 0.35, 0.92)).normalized()
        sc_vf = box((0.105, 0.042, 0.068), bevel=0.008, seg=2)
        mat_s = M['shell_brown'] if k % 2 == 0 else M['shell_dark']
        scute_mb.add(orient(sc_vf, Vector((px, py, pz)), n_out, up_v), mat_s, True)
    P('Shell_Marginal_Scutes', scute_mb, mods=())

    # 3. Shell_Plastron: flat-bottomed warm ochre-tan belly shell underneath
    plas_mb = MB()
    PLAS_PROF = [
        (0.000, 0.072),
        (0.185, 0.075),
        (0.242, 0.105),
        (0.252, 0.145),
        (0.000, 0.150),
    ]
    pv, pf = lathe(PLAS_PROF, 20, sx=0.96, sy=1.12)
    plas_mb.add((xf(pv, (0, 0.04, 0)), pf), M['plastron'], True)
    P('Shell_Plastron', plas_mb)

    # 4. Moss_Blanket: thick lumpy green moss blanket covering the upper shell + scalloped overhanging moss tufts
    moss_mb = MB()
    MOSS_PROF = [
        (0.000, 0.205),
        (0.268, 0.210),
        (0.276, 0.235),
        (0.258, 0.285),
        (0.218, 0.345),
        (0.152, 0.395),
        (0.072, 0.422),
        (0.000, 0.430),
    ]
    Z_TO_R = [(z, r) for (r, z) in MOSS_PROF[1:]]

    def moss_rfun(t, z, r):
        return r * (1.0 + 0.036 * math.sin(7 * t + z * 12) + 0.024 * math.cos(5 * t - z * 9))

    def moss_surf(t, z, off=0.0):
        r = pl(Z_TO_R, z) * moss_rfun(t, z, 1.0)
        sx, sy = 1.03, 1.18
        p = Vector((math.cos(t) * r * sx, 0.04 + math.sin(t) * r * sy, z))
        n = Vector((math.cos(t) * 0.72, math.sin(t) * 0.62, 0.65)).normalized()
        return p + n * off, n

    mv, mf = lathe(MOSS_PROF, 28, rfun=moss_rfun, sx=1.03, sy=1.18)
    moss_mb.add((xf(mv, (0, 0.04, 0)), mf), M['moss_base'], True)

    # Subtle yellow-green moss cushions conforming tightly to the dome
    for idx_p, (t_deg, z_c, sx, sy, sz, mat_p) in enumerate([
        (-55,  0.345, 0.095, 0.115, 0.032, M['moss_light']),
        ( 45,  0.345, 0.095, 0.115, 0.032, M['moss_light']),
        (135,  0.340, 0.092, 0.110, 0.030, M['moss_light']),
        (-145, 0.340, 0.092, 0.110, 0.030, M['moss_light']),
    ]):
        pc, nc = moss_surf(math.radians(t_deg), z_c, -0.006)
        moss_mb.add(orient(uvs(1.0, 14, 10, scale=(sx, sy, sz), jit=0.004, seed=idx_p + 5), pc, nc, (0, 0, 1)), mat_p, True)

    # Scalloped mossy clumps & leaf-tufts around the lower rim of the moss blanket (3rd Detail callout!)
    for k in range(22):
        t = TAU * k / 22
        rx, ry = 0.272, 0.318
        front_arch = max(0.0, -math.sin(t)) ** 2
        pos = Vector((math.cos(t) * rx, 0.04 + math.sin(t) * ry, 0.228 + 0.022 * front_arch))
        n_out = Vector((math.cos(t), math.sin(t), 0.25)).normalized()
        t_dir = Vector((math.cos(t) * 0.65, math.sin(t) * 0.65, -0.68)).normalized()
        tuft_vf = fur_tuft(length=0.072, width=0.048, thick=0.024, droop=0.012, rows=5, seg=8)
        m_use = M['moss_light'] if k % 2 == 0 else M['moss_base']
        moss_mb.add(orient(tuft_vf, pos, t_dir, n_out), m_use, True)

    # Small embedded bark/stone patches sitting cleanly on the moss surface
    for (t_deg, z_b) in [(-140, 0.315), (30, 0.310), (95, 0.305)]:
        pb, nb = moss_surf(math.radians(t_deg), z_b, 0.002)
        moss_mb.add(orient(box((0.045, 0.032, 0.014), bevel=0.004), pb, nb, (0, 0, 1)), M['shell_brown'], True)
    P('Moss_Blanket', moss_mb, mods=())

    # 5. Mushrooms_Colony: 5 coral-red toadstools with cream stalks, gills, and raised white spots (2nd Detail callout!)
    mush_mb = MB()
    spot_mb = MB()

    def add_toadstool(base_loc, axis_dir, stalk_h, stalk_r, cap_r, cap_h, n_spots=8):
        z_ax = Vector(axis_dir).normalized()
        s_pts = [Vector((0, 0, stalk_h * i / 7)) for i in range(8)]
        s_rad = [stalk_r * (1.05 - 0.18 * (i / 7) + 0.12 * math.sin(math.pi * i / 7)) for i in range(8)]
        mush_mb.add(orient(tube(s_pts, s_rad, 14, True), base_loc, z_ax), M['mush_stalk'], True)

        top_p = Vector(base_loc) + z_ax * (stalk_h * 0.88)
        gill_prof = [(stalk_r * 0.85, 0.0), (cap_r * 0.92, cap_h * 0.18), (0.0, cap_h * 0.22)]
        mush_mb.add(orient(lathe(gill_prof, 18), top_p, z_ax), M['mush_gill'], True)

        cap_prof = [
            (cap_r * 0.92, cap_h * 0.16),
            (cap_r * 1.00, cap_h * 0.28),
            (cap_r * 0.94, cap_h * 0.48),
            (cap_r * 0.76, cap_h * 0.70),
            (cap_r * 0.46, cap_h * 0.88),
            (0.000,        cap_h * 1.00),
        ]
        mush_mb.add(orient(lathe(cap_prof, 20), top_p, z_ax), M['mush_cap'], True)

        # Table mapping radius fraction (0..1) -> height fraction on the upper dome of cap_prof
        r_to_z = [(0.0, 1.00), (0.46, 0.88), (0.76, 0.70), (0.94, 0.48), (1.00, 0.28)]
        spot_rings = ([(0.16, 0.4, 0.18)] +
                      [(0.52, TAU * j / 5 + 0.2, 0.16) for j in range(5)] +
                      [(0.80, TAU * j / max(n_spots - 6, 1) + 0.55, 0.13) for j in range(max(n_spots - 6, 0))])
        for r_frac, ang_s, sr_frac in spot_rings:
            rr = cap_r * r_frac
            zz = cap_h * pl(r_to_z, r_frac)
            sn_local = Vector((math.cos(ang_s) * r_frac * 0.75, math.sin(ang_s) * r_frac * 0.75, 0.68)).normalized()
            sp_local = Vector((math.cos(ang_s) * rr, math.sin(ang_s) * rr, zz)) + sn_local * (cap_r * 0.025)
            s_vf = orient(uvs(1.0, 10, 8, scale=(cap_r * sr_frac, cap_r * sr_frac, cap_r * sr_frac * 0.52)), sp_local, sn_local)
            spot_mb.add(orient(s_vf, top_p, z_ax), M['mush_spot'], True)

    # 1) Hero top-center mushroom
    add_toadstool((0.00, 0.03, 0.415), (0.01, 0.03, 1.0), stalk_h=0.135, stalk_r=0.038, cap_r=0.114, cap_h=0.084, n_spots=10)
    # 2) Medium right-mid mushroom (x < 0)
    p2, _ = moss_surf(math.radians(175), 0.365, -0.010)
    add_toadstool(p2, (-0.36, 0.02, 0.93), stalk_h=0.105, stalk_r=0.028, cap_r=0.082, cap_h=0.062, n_spots=8)
    # 3) Medium left-mid mushroom (x > 0)
    p3, _ = moss_surf(math.radians(15), 0.365, -0.010)
    add_toadstool(p3, (0.35, 0.06, 0.93), stalk_h=0.098, stalk_r=0.026, cap_r=0.078, cap_h=0.060, n_spots=8)
    # 4) Smaller lower-right flank mushroom (x < 0, rear-ish) sitting proudly outside the moss flank
    p4, _ = moss_surf(math.radians(145), 0.315, -0.005)
    add_toadstool(p4, (-0.52, 0.20, 0.83), stalk_h=0.078, stalk_r=0.020, cap_r=0.056, cap_h=0.044, n_spots=7)
    # 5) Smaller lower-left front mushroom (x > 0, front-ish)
    p5, _ = moss_surf(math.radians(-25), 0.320, -0.005)
    add_toadstool(p5, (0.48, -0.18, 0.86), stalk_h=0.074, stalk_r=0.019, cap_r=0.054, cap_h=0.042, n_spots=7)

    P('Mushrooms_Stalks_Caps', mush_mb)
    P('Mushroom_Spots', spot_mb, mods=())

    # 6. Moss_Flowers_Sprouts: pink 5-petal wildflowers sitting cleanly on the outer moss surface + glowing golden sprouts
    fl_mb = MB()
    for (t_deg, z_f, rp) in [
        (-150, 0.305, 0.036),  # Right-front flank (visible in Side, 3/4 Front, Front)
        ( -42, 0.305, 0.036),  # Left-front flank (visible in Hero, Front, 3/4 Front)
        ( 125, 0.308, 0.034),  # Rear-right flank (visible in 3/4 Back, Back)
        (  55, 0.312, 0.032),  # Rear-left flank (visible in Back)
    ]:
        pf, nf = moss_surf(math.radians(t_deg), z_f, 0.006)
        flower_5petal(pf, nf, r_petal=rp, r_core=rp * 0.36,
                      mat_petal=M['flower_pink'], mat_core=M['sprout_gold'], mb=fl_mb)

    # Glowing golden spore-sprouts on front-left shoulder (visible in Hero, Front, 3/4 Front)
    for (t_deg, z_s, sh) in [(-58, 0.335, 0.082), (-50, 0.318, 0.068), (-66, 0.320, 0.062)]:
        ps, ns = moss_surf(math.radians(t_deg), z_s, 0.002)
        sp_dir = (ns * 0.65 + Vector((0, 0, 0.75))).normalized()
        sp_tip = ps + sp_dir * sh
        sp_mid = (ps + sp_tip) * 0.5 + Vector((0.006, -0.006, 0.010))
        fl_mb.add(tube(resample([ps, sp_mid, sp_tip], 6), [0.0045, 0.004, 0.0035, 0.003, 0.0025, 0.002], 6, True), M['moss_light'], True)
        fl_mb.add(uvs(0.011, 10, 8, loc=sp_tip, scale=(0.85, 0.85, 1.35)), M['sprout_gold'], True)
    P('Moss_Flowers_Sprouts', fl_mb, mods=())

    # 7. Head_Neck: rounded boxy-cute tortoise head with sand-beige skin, calm mouth crease, and cheek scale spots
    head_mb = MB()
    h_pts = resample([
        (0, -0.215, 0.165),
        (0, -0.285, 0.175),
        (0, -0.355, 0.188),
        (0, -0.415, 0.182),
        (0, -0.448, 0.168),
    ], 9)
    h_r = [
        (0.078, 0.068),
        (0.088, 0.078),
        (0.098, 0.088),
        (0.102, 0.092),
        (0.098, 0.088),
        (0.088, 0.078),
        (0.074, 0.064),
        (0.056, 0.048),
        (0.032, 0.028),
    ]
    head_mb.add(tube(h_pts, h_r, 18, True), M['skin_light'], True)
    j_pts = resample([
        (0, -0.225, 0.125),
        (0, -0.315, 0.128),
        (0, -0.395, 0.132),
        (0, -0.438, 0.142),
    ], 7)
    j_r = [(0.072, 0.034), (0.082, 0.038), (0.086, 0.038), (0.080, 0.034), (0.068, 0.030), (0.052, 0.024), (0.028, 0.016)]
    head_mb.add(tube(j_pts, j_r, 14, True), M['skin_shade'], True)
    mouth_pts = [
        Vector((-0.065, -0.395, 0.148)),
        Vector((-0.035, -0.435, 0.152)),
        Vector(( 0.000, -0.448, 0.155)),
        Vector(( 0.035, -0.435, 0.152)),
        Vector(( 0.065, -0.395, 0.148)),
    ]
    head_mb.add(tube(resample(mouth_pts, 9), 0.0035, 6, True), M['shell_dark'], True)
    for sx in (-1, 1):
        head_mb.add(uvs(0.005, 8, 6, loc=(sx * 0.022, -0.445, 0.188)), M['shell_dark'], True)
        head_mb.add(uvs(1.0, 10, 8, loc=(sx * 0.088, -0.352, 0.168), scale=(0.008, 0.014, 0.011)), M['skin_scale'], True)
    P('Head_Neck', head_mb)

    # 8. Eye_L and Eye_R: large round glossy dark-brown tortoise eyes with warm iris & crisp catchlight
    for side, tag in ((1, 'L'), (-1, 'R')):
        em = MB()
        ep = Vector((side * 0.076, -0.372, 0.198))
        en = Vector((side * 0.65, -0.74, 0.14)).normalized()
        em.add(orient(uvs(1.0, 18, 12, loc=(0, 0, 0.002), scale=(0.026, 0.026, 0.012)), ep, en, (0, 0, 1)), M['eye_rim'], True)
        em.add(orient(uvs(1.0, 18, 12, loc=(0, 0, 0.005), scale=(0.022, 0.022, 0.011)), ep, en, (0, 0, 1)), M['eye_iris'], True)
        em.add(orient(uvs(1.0, 16, 10, loc=(0, 0.001, 0.008), scale=(0.016, 0.016, 0.010)), ep, en, (0, 0, 1)), M['eye_pupil'], True)
        em.add(orient(uvs(0.0055, 10, 8, loc=(-side * 0.005, 0.006, 0.016)), ep, en, (0, 0, 1)), M['eye_glint'], True)
        P(f'Eye_{tag}', em, mods=())

    # 9. Four Sturdy Columnar Legs (Leg_Front_L/R, Leg_Back_L/R) with scale bumps and 3 rounded toe claws at z=0.0
    for side, tag in ((1, 'L'), (-1, 'R')):
        fl = MB()
        f_pts = resample([
            (side * 0.185, -0.145, 0.155),
            (side * 0.225, -0.165, 0.105),
            (side * 0.235, -0.175, 0.045),
            (side * 0.235, -0.178, 0.005),
        ], 7)
        f_r = [(0.058, 0.062), (0.064, 0.068), (0.066, 0.070), (0.064, 0.068), (0.062, 0.066), (0.064, 0.068), (0.058, 0.062)]
        fl.add(tube(f_pts, f_r, 16, True), M['skin_light'], True)
        for (sz_b, sr_b) in [(0.085, 0.014), (0.055, 0.012)]:
            fl.add(uvs(1.0, 10, 8, loc=(side * 0.245, -0.232, sz_b), scale=(sr_b, 0.008, sr_b * 0.8)), M['skin_scale'], True)
        for t_idx, tx_off in enumerate((-0.032, 0.0, 0.032)):
            ty_off = -0.058 if t_idx == 1 else -0.050
            fl.add(uvs(1.0, 12, 8, loc=(side * 0.235 + tx_off, -0.178 + ty_off, 0.018), scale=(0.018, 0.024, 0.018)), M['claw'], True)
        P(f'Leg_Front_{tag}', fl)

        bl = MB()
        b_pts = resample([
            (side * 0.185, 0.205, 0.155),
            (side * 0.220, 0.220, 0.105),
            (side * 0.228, 0.225, 0.045),
            (side * 0.228, 0.225, 0.005),
        ], 7)
        bl.add(tube(b_pts, f_r, 16, True), M['skin_light'], True)
        for t_idx, tx_off in enumerate((-0.030, 0.0, 0.030)):
            ty_off = -0.054 if t_idx == 1 else -0.046
            bl.add(uvs(1.0, 12, 8, loc=(side * 0.228 + tx_off, 0.225 + ty_off, 0.018), scale=(0.017, 0.022, 0.018)), M['claw'], True)
        P(f'Leg_Back_{tag}', bl)

    # 10. Tail: cute stubby pointed tortoise tail peeking out at back
    tail_mb = MB()
    t_pts = resample([
        (0, 0.315, 0.125),
        (0, 0.365, 0.115),
        (0, 0.405, 0.102),
    ], 6)
    tail_mb.add(tube(t_pts, [(0.038, 0.032), (0.032, 0.028), (0.025, 0.022), (0.018, 0.016), (0.012, 0.010), (0.006, 0.005)], 12, True), M['skin_light'], True)
    P('Tail', tail_mb)

    bpy.context.view_layer.update()
    lo, hi, _ = world_bbox(PARTS)
    if abs(lo.z) > 1e-5:
        for o in PARTS:
            o.location.z -= lo.z
    bpy.context.view_layer.update()

    setup_creature_stage(PARTS, stage, flying=False, hero_dir=(0.68, -0.88, 0.14), fill=0.84)
    save_blend(BLEND_PATH, overwrite=True)
    print('BUILT', BLEND_PATH)


if __name__ == '__main__':
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'build'
    if mode == 'build':
        build()
    elif mode == 'verify':
        verify_and_render_creature('CP04-04', ASSET, BLEND_PATH, REV_DIR, VAL_JSON, flying=False)
