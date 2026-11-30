"""CP04-02 Puffling (AE_CRE_Puffling) builder + fresh-process verification runner.
Usage:
  Build:  blender -b --factory-startup --python cp04_02_build_puffling.py -- build
  Verify: blender -b --factory-startup --python cp04_02_build_puffling.py -- verify
"""
import sys, math, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures\Scripts')
from ae_cre_common import *

ASSET = 'AE_CRE_Puffling'
BLEND_PATH = ROOT / 'Production' / f'{ASSET}_v001.blend'
REV_DIR = ROOT / 'Review' / ASSET
VAL_JSON = ROOT / 'Reports' / 'CP04-02_Puffling_Validation.json'


def build():
    reset()
    coll = collection(ASSET)
    stage = collection('PREVIEW_Staging')
    root = bpy.data.objects.new(f'{ASSET}_ROOT', None)
    root.empty_display_size = 0.20
    coll.objects.link(root)

    M = dict(
        fur_light=mat('AE_PF_Fur_CreamLight', '#F6E5D0', 0.88, '#E8CFB2', 0.35, 5.5),
        fur_mid=mat('AE_PF_Fur_WarmBeige', '#ECD5BA', 0.88, '#DABBA0', 0.38, 6.0),
        fur_shade=mat('AE_PF_Fur_LowerShade', '#DFC2A4', 0.90, '#CCA988', 0.40, 6.5),
        blush=mat('AE_PF_Cheek_Blush', '#E8A092', 0.86, '#D98B7C', 0.30, 8.0),
        eye_rim=mat('AE_PF_Eye_Rim', '#24150E', 0.45),
        eye_iris=mat('AE_PF_Eye_Chestnut', '#5E3922', 0.30, '#452816', 0.35, 10.0),
        eye_pupil=mat('AE_PF_Eye_Pupil', '#110A07', 0.15),
        eye_glint=mat('AE_PF_Eye_Glint', '#FFFFFF', 0.10, emit='#FFFFFF', emit_str=2.2),
        nose_mouth=mat('AE_PF_Nose_Brown', '#583624', 0.65),
        leaf_top=mat('AE_PF_Leaf_BrightGreen', '#A2C258', 0.76, '#89AA44', 0.40, 6.0),
        leaf_under=mat('AE_PF_Leaf_OliveGreen', '#70903C', 0.82, '#5B782F', 0.40, 6.5),
        leaf_vein=mat('AE_PF_Leaf_VeinLight', '#BBD86E', 0.72, '#A2C258', 0.30, 8.0),
        foot=mat('AE_PF_Foot_OrangeTan', '#DA8649', 0.78, '#C06F36', 0.40, 8.0),
    )

    PARTS = []
    P = lambda name, mb, mods=(('SUB', 1),): add_part(ASSET, name, mb, coll, root, PARTS, mods=mods)

    # Plush pear-bun body profile: z from 0.032 to 0.405
    BODY_PROF = [
        (0.000, 0.032),
        (0.125, 0.042),
        (0.192, 0.080),
        (0.222, 0.135),
        (0.228, 0.195),
        (0.214, 0.255),
        (0.185, 0.312),
        (0.140, 0.358),
        (0.078, 0.388),
        (0.000, 0.402),
    ]

    def body_rfun(t, z, r):
        # Soft organic plush fur lobes built directly into the core silhouette
        w = smoothstep(0.38, 0.08, z)
        return r * (1.0 + 0.036 * w * math.sin(16 * t + z * 22) + 0.022 * math.cos(11 * t - z * 16))

    # 1. Body_Core: plush sculpted fur body
    core_mb = MB()
    cv, cf = lathe(BODY_PROF, 40, rfun=body_rfun, sx=1.03, sy=1.05)
    core_mb.add((cv, cf), M['fur_mid'], True)
    # Soft lighter cream upper crown and front face cushion
    core_mb.add(uvs(1.0, 24, 16, loc=(0, -0.025, 0.255), scale=(0.195, 0.205, 0.148), jit=0.004, seed=3), M['fur_light'], True)
    P('Body_Core', core_mb)

    # 2. Fur_Tufts_Layered: broad, soft, tangential fur locks hugging the body contour (feathered silhouette, not pine-cone spikes!)
    tuft_mb = MB()
    rng = random.Random(108)
    tiers = [
        (0.095, 0.195, 20, 0.082, 0.056, M['fur_shade'], -0.25),
        (0.148, 0.220, 22, 0.086, 0.058, M['fur_shade'], -0.05),
        (0.202, 0.224, 24, 0.088, 0.058, M['fur_mid'],    0.15),
        (0.258, 0.210, 22, 0.082, 0.054, M['fur_mid'],    0.35),
        (0.312, 0.184, 20, 0.074, 0.050, M['fur_light'],  0.55),
        (0.355, 0.142, 16, 0.064, 0.044, M['fur_light'],  0.75),
    ]
    for z_t, r_t, count, t_len, t_wid, mat_t, nz_surf in tiers:
        phase = rng.uniform(0, TAU)
        for j in range(count):
            t = TAU * j / count + phase + rng.uniform(-0.03, 0.03)
            x = math.cos(t) * r_t * 0.96
            y = math.sin(t) * r_t * 0.98
            # Keep the front face window clean around eyes/nose/mouth
            if y < -0.145 and abs(x) < 0.105 and 0.185 <= z_t <= 0.315:
                continue
            pos = Vector((x, y, z_t))
            n_rad = Vector((math.cos(t), math.sin(t), 0)).normalized()
            n_surf = (n_rad + Vector((0, 0, nz_surf))).normalized()
            # Meridian downward tangent along the surface + slight outward tip flare (0.24) so tufts hug the coat smoothly!
            down_tang = Vector((n_rad.x * nz_surf, n_rad.y * nz_surf, -1.0)).normalized()
            t_dir = (down_tang * 0.82 + n_rad * 0.26).normalized()
            f_vf = fur_tuft(length=t_len, width=t_wid, thick=t_wid * 0.42, droop=0.004, rows=5, seg=8)
            tuft_mb.add(orient(f_vf, pos, t_dir, n_surf), mat_t, True)

    # Extra soft cheek-framing fur locks sweeping outward/downward on left & right sides (silhouette framing!)
    for side in (-1, 1):
        for (cz, cy, rad_x, flare_x, ln, wd, mat_c) in [
            (0.135, -0.05, 0.205, 0.55, 0.085, 0.052, M['fur_shade']),
            (0.185, -0.06, 0.218, 0.58, 0.088, 0.054, M['fur_mid']),
            (0.238, -0.07, 0.212, 0.55, 0.084, 0.050, M['fur_light']),
            (0.288, -0.08, 0.192, 0.50, 0.076, 0.046, M['fur_light']),
            (0.245, -0.155, 0.135, 0.48, 0.070, 0.042, M['fur_light']),
        ]:
            pos = Vector((side * rad_x, cy, cz))
            t_dir = Vector((side * flare_x, 0.15, -0.78)).normalized()
            n_up = Vector((side, -0.2, 0.2)).normalized()
            f_vf = fur_tuft(length=ln, width=wd, thick=wd * 0.42, droop=0.005, rows=5, seg=8)
            tuft_mb.add(orient(f_vf, pos, t_dir, n_up), mat_c, True)
    P('Fur_Tufts_Layered', tuft_mb, mods=())

    # 3. Topknot_Tuft: cute spiky cream fur locks between the leaf ears on top of the head
    tk_mb = MB()
    for (tx, ty, tz, dx, dy, dz, ln, wd) in [
        (0.0,    -0.065, 0.378,  0.0,   -0.42, 0.90, 0.076, 0.036),
        (-0.028, -0.052, 0.374, -0.36, -0.32, 0.88, 0.068, 0.032),
        (0.028,  -0.052, 0.374,  0.36, -0.32, 0.88, 0.068, 0.032),
        (0.0,    -0.032, 0.385,  0.0,   0.08,  0.99, 0.064, 0.030),
    ]:
        f_vf = fur_tuft(length=ln, width=wd, thick=wd * 0.46, droop=0.008, rows=5, seg=8)
        tk_mb.add(orient(f_vf, Vector((tx, ty, tz)), Vector((dx, dy, dz)).normalized(), (0, -1, 0)), M['fur_light'], True)
    P('Topknot_Tuft', tk_mb)

    # 4. Eye_L and Eye_R: large glossy vertical-oval dark brown eyes with chestnut lower iris and dual glints
    for side, tag in ((1, 'L'), (-1, 'R')):
        em = MB()
        ep = Vector((side * 0.056, -0.214, 0.252))
        en = Vector((side * 0.26, -0.96, 0.06)).normalized()
        em.add(orient(uvs(1.0, 20, 14, loc=(0, 0, 0.002), scale=(0.025, 0.032, 0.012)), ep, en, (0, 0, 1)), M['eye_rim'], True)
        em.add(orient(uvs(1.0, 20, 14, loc=(0, -0.002, 0.006), scale=(0.021, 0.027, 0.011)), ep, en, (0, 0, 1)), M['eye_iris'], True)
        em.add(orient(uvs(1.0, 18, 12, loc=(0, 0.002, 0.009), scale=(0.016, 0.021, 0.010)), ep, en, (0, 0, 1)), M['eye_pupil'], True)
        em.add(orient(uvs(0.0060, 10, 8, loc=(-0.005, 0.009, 0.017)), ep, en, (0, 0, 1)), M['eye_glint'], True)
        em.add(orient(uvs(0.0030, 8, 6, loc=(0.005, -0.009, 0.016)), ep, en, (0, 0, 1)), M['eye_glint'], True)
        P(f'Eye_{tag}', em, mods=())

    # 5. Face_Nose_Mouth & Cheek_Blush
    face_mb = MB()
    np = Vector((0, -0.222, 0.238))
    nn = Vector((0, -0.98, 0.10)).normalized()
    face_mb.add(orient(uvs(1.0, 14, 10, loc=(0, 0, 0.005), scale=(0.013, 0.009, 0.008)), np, nn, (0, 0, 1)), M['nose_mouth'], True)
    for sx in (-1, 1):
        w_pts = [
            Vector((0, -0.224, 0.232)),
            Vector((sx * 0.009, -0.223, 0.224)),
            Vector((sx * 0.018, -0.220, 0.230)),
        ]
        face_mb.add(tube(w_pts, 0.0028, 8, True), M['nose_mouth'], True)
    P('Face_Nose_Mouth', face_mb, mods=())

    blush_mb = MB()
    for side in (-1, 1):
        bp = Vector((side * 0.094, -0.200, 0.226))
        bn = Vector((side * 0.44, -0.89, 0.05)).normalized()
        blush_mb.add(orient(uvs(1.0, 16, 10, loc=(0, 0, 0.004), scale=(0.025, 0.016, 0.008)), bp, bn, (0, 0, 1)), M['blush'], True)
    P('Cheek_Blush', blush_mb)

    # 6. Ear_Leaf_Main_L / R and Ear_Leaf_Sub_L / R (swept backward at ~38 deg in Side profile, sub-leaves visible below!)
    def build_sculpted_leaf(length, width, thick, curl, cup):
        mb = MB()
        up_vf = leaf_blade(length=length, width=width, thick=thick, curl=curl, cup=cup, rows=12, seg=14)
        mb.add(up_vf, M['leaf_top'], True)
        # Olive-green underside keel (at +Y in local leaf space)
        un_vf = leaf_blade(length=length * 0.92, width=width * 0.78, thick=thick * 0.65, curl=curl, cup=cup * 0.7, rows=10, seg=12)
        mb.add((xf(un_vf[0], (0, 0.005, length * 0.03)), un_vf[1]), M['leaf_under'], True)
        # Raised central midrib stem on upper/front face (-Y in local leaf space)
        stem_pts = [Vector((0, curl * ((i / 10) ** 1.7) - cup * 0.55 * math.sin(math.pi * i / 10) - thick * 0.65, length * i / 10)) for i in range(11)]
        stem_r = [lerp(0.010, 0.003, i / 10) for i in range(11)]
        mb.add(tube(stem_pts, stem_r, 8, True), M['leaf_vein'], True)
        for u_v in (0.28, 0.50, 0.70):
            z0 = length * u_v
            y0 = curl * (u_v ** 1.7) - cup * 0.55 * math.sin(math.pi * u_v) - thick * 0.55
            w_here = width * (math.sin(math.pi * (u_v ** 0.78)) ** 0.85) * 0.78
            for s_v in (-1, 1):
                v_pts = [
                    Vector((0, y0, z0)),
                    Vector((s_v * w_here * 0.55, y0 + 0.002, z0 + length * 0.06)),
                    Vector((s_v * w_here, y0 + 0.005, z0 + length * 0.11)),
                ]
                mb.add(tube(v_pts, [0.0042, 0.0032, 0.0018], 6, True), M['leaf_vein'], True)
        return mb

    for side, tag in ((1, 'L'), (-1, 'R')):
        # Main large leaf ear: sweeps outward, backward (+Y), and upward (+Z) matching Side & 3/4 views
        main_leaf = build_sculpted_leaf(length=0.285, width=0.088, thick=0.015, curl=0.020, cup=0.014)
        base_p = Vector((side * 0.042, -0.045, 0.365))
        ear_dir = Vector((side * 0.62, 0.44, 0.65)).normalized()
        roll_up = Vector((-side * 0.22, -0.82, 0.52)).normalized()
        main_leaf.v = orient((main_leaf.v, []), base_p, ear_dir, roll_up)[0]
        P(f'Ear_Leaf_Main_{tag}', main_leaf)

        # Secondary sprout leaf below/behind each main ear: flares outward, backward, and slightly downward!
        sub_leaf = build_sculpted_leaf(length=0.185, width=0.058, thick=0.012, curl=0.016, cup=0.010)
        sub_p = Vector((side * 0.068, -0.025, 0.338))
        sub_dir = Vector((side * 0.82, 0.52, 0.16)).normalized()
        sub_up = Vector((-side * 0.15, -0.55, 0.82)).normalized()
        sub_leaf.v = orient((sub_leaf.v, []), sub_p, sub_dir, sub_up)[0]
        P(f'Ear_Leaf_Sub_{tag}', sub_leaf)

    # 7. Foot_L and Foot_R: stubby orange-tan hopping feet with 3 rounded toes resting on z=0.0
    for side, tag in ((1, 'L'), (-1, 'R')):
        fm = MB()
        fx, fy = side * 0.088, -0.038
        fm.add(uvs(1.0, 16, 10, loc=(fx, fy, 0.026), scale=(0.044, 0.058, 0.026)), M['foot'], True)
        for (tx_off, ty_off, tr) in [(-0.022, -0.050, 0.016), (0.0, -0.058, 0.018), (0.022, -0.050, 0.016)]:
            fm.add(uvs(1.0, 12, 8, loc=(fx + tx_off, fy + ty_off, 0.016), scale=(tr, tr * 1.25, 0.016)), M['foot'], True)
        P(f'Foot_{tag}', fm)

    # 8. Tail_Puff: fluffy round pom-pom tail on lower back (3rd Detail callout)
    tail_mb = MB()
    tc = Vector((0, 0.232, 0.148))
    tail_mb.add(uvs(0.058, 16, 12, loc=tc, scale=(1.08, 1.0, 0.96), jit=0.004, seed=9), M['fur_light'], True)
    for k in range(12):
        ang = TAU * k / 12
        r_ring = 0.036 if k % 2 == 0 else 0.022
        tp = tc + Vector((math.cos(ang) * r_ring, 0.022, math.sin(ang) * r_ring))
        td = Vector((math.cos(ang) * 0.45, 0.82, math.sin(ang) * 0.40 - 0.15)).normalized()
        f_vf = fur_tuft(length=0.052, width=0.034, thick=0.018, droop=0.005, rows=4, seg=8)
        tail_mb.add(orient(f_vf, tp, td, (0, 0, 1)), M['fur_light'], True)
    P('Tail_Puff', tail_mb, mods=())

    bpy.context.view_layer.update()
    lo, hi, _ = world_bbox(PARTS)
    if abs(lo.z) > 1e-5:
        for o in PARTS:
            o.location.z -= lo.z
    bpy.context.view_layer.update()

    setup_creature_stage(PARTS, stage, flying=False, hero_dir=(0.58, -0.92, 0.12), fill=0.84)
    save_blend(BLEND_PATH, overwrite=True)
    print('BUILT', BLEND_PATH)


if __name__ == '__main__':
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'build'
    if mode == 'build':
        build()
    elif mode == 'verify':
        verify_and_render_creature('CP04-02', ASSET, BLEND_PATH, REV_DIR, VAL_JSON, flying=False)
