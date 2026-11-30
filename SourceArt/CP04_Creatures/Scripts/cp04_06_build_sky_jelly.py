"""CP04-06 Sky Jelly (AE_CRE_SkyJelly) builder + fresh-process verification runner.
Usage:
  Build:  blender -b --factory-startup --python cp04_06_build_sky_jelly.py -- build
  Verify: blender -b --factory-startup --python cp04_06_build_sky_jelly.py -- verify
"""
import sys, math, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures\Scripts')
from ae_cre_common import *

ASSET = 'AE_CRE_SkyJelly'
BLEND_PATH = ROOT / 'Production' / f'{ASSET}_v001.blend'
REV_DIR = ROOT / 'Review' / ASSET
VAL_JSON = ROOT / 'Reports' / 'CP04-06_SkyJelly_Validation.json'


def build():
    reset()
    coll = collection(ASSET)
    stage = collection('PREVIEW_Staging')
    root = bpy.data.objects.new(f'{ASSET}_ROOT', None)
    root.empty_display_size = 0.22
    coll.objects.link(root)

    M = dict(
        bell_dome=mat('AE_SJ_Bell_AzureViolet', '#4C8CE0', 0.28, '#726CE0', 0.60, 4.2,
                      emit='#3D78CC', emit_str=0.32, alpha=1.0,
                      rim_col='#B0F0FF', rim_str=0.95, rim_blend=0.36),
        bell_rim=mat('AE_SJ_Bell_RimCyanGlow', '#CCF8FF', 0.25, '#8CE8FF', 0.35, 5.0,
                     emit='#7AE6FF', emit_str=0.95, rim_col='#E8FDFF', rim_str=1.15, rim_blend=0.35),
        inner_core=mat('AE_SJ_Inner_SpiritCore', '#4674B8', 0.42, '#625CC2', 0.45, 5.0,
                       emit='#3A64AC', emit_str=0.32),
        eye_glow=mat('AE_SJ_SpiritEye_Gold', '#FFE45C', 0.16, emit='#FFC82E', emit_str=1.85),
        spot_glow=mat('AE_SJ_Biolum_Spot', '#E4FCFF', 0.18, emit='#9CF2FF', emit_str=1.65),
        sigil_gold=mat('AE_SJ_Sigil_OrangeGold', '#F69638', 0.28, '#D97220', 0.35, 8.0,
                       emit='#FF8C24', emit_str=1.15),
        sigil_gem=mat('AE_SJ_Sigil_VioletGem', '#7C68D8', 0.28, emit='#6A54CC', emit_str=0.55),
        tent_violet=mat('AE_SJ_Tentacle_Lavender', '#8E62DC', 0.38, '#AD74E8', 0.42, 4.5,
                        emit='#7A4EC8', emit_str=0.38, rim_col='#B4EEFF', rim_str=0.85, rim_blend=0.32),
        tent_cyan=mat('AE_SJ_Tentacle_CyanTip', '#78DEFF', 0.32, '#A2F0FF', 0.38, 5.0,
                      emit='#5CD4FF', emit_str=0.82, rim_col='#DFFBFF', rim_str=1.10, rim_blend=0.35),
    )

    PARTS = []
    P = lambda name, mb, mods=(('SUB', 1),): add_part(ASSET, name, mb, coll, root, PARTS, mods=mods)

    # 1. Bell_Outer_Dome: umbrella bell with 10 radial lobes and scalloped lower skirt (z=0.51..0.79, r_max=0.278)
    N_LOBES = 10
    Z_RIM = 0.515
    Z_TOP = 0.790

    def bell_pt(t, u):
        """u in [0..1] from rim (u=0) to apex (u=1)."""
        s = math.sin(u * math.pi / 2)
        z = Z_RIM + (Z_TOP - Z_RIM) * (s ** 0.86)
        # Smooth bell profile with gently flared skirt near u=0
        c = math.cos(u * math.pi / 2)
        r_base = 0.264 * (c ** 0.74) + 0.016 * ((1.0 - u) ** 3.2)
        # 10 radial lobes (cos(-pi/2 * 10) = cos(-5pi) = -1, so use -cos so front at -pi/2 is a raised arch!)
        lobe = -math.cos(N_LOBES * t)
        r_mod = 1.0 + 0.028 * lobe * math.sin(math.pi * (1.0 - u * 0.75))
        z_scallop = 0.015 * lobe * ((1.0 - u) ** 2.6)
        return Vector((math.cos(t) * r_base * r_mod, math.sin(t) * r_base * r_mod, z + z_scallop))

    bell_mb = MB()
    SEG_B = 60
    U_STEPS = 18
    outer_rings = []
    for i in range(U_STEPS):
        u = i / U_STEPS
        outer_rings.append([bell_pt(TAU * j / SEG_B, u) for j in range(SEG_B)])
    outer_rings.append([Vector((0, 0, Z_TOP))])
    # Give the umbrella bell real 3D thickness by bridging to an inner concave ceiling
    inner_rings = [[Vector((0, 0, Z_TOP - 0.022))]]
    for i in range(U_STEPS - 1, -1, -1):
        u = i / U_STEPS
        ring_in = []
        for j in range(SEG_B):
            t = TAU * j / SEG_B
            p_out = bell_pt(t, u)
            n_in = Vector((-math.cos(t) * 0.7, -math.sin(t) * 0.7, -0.7)).normalized()
            th = lerp(0.012, 0.024, u)
            ring_in.append(p_out + n_in * th)
        inner_rings.append(ring_in)
    all_rings = [outer_rings[-1]] + list(reversed(outer_rings[:-1])) + list(reversed(inner_rings[1:])) + [inner_rings[0]]
    bell_mb.add(loft(all_rings, True, False, False), M['bell_dome'], True)
    P('Bell_Outer_Dome', bell_mb)

    # 2. Bell_Scalloped_Rim: thick glowing cyan-white wavy rim tube around the umbrella edge
    rim_mb = MB()
    rim_pts = [bell_pt(TAU * j / 80, 0.008) for j in range(80)]
    rim_mb.add(tube(rim_pts, (0.018, 0.015), 12, closed_path=True), M['bell_rim'], True)
    P('Bell_Scalloped_Rim', rim_mb)

    # 3. Spirit_Eye_L and Spirit_Eye_R: vertical glowing golden oval eyes on the lower-front of the bell (1st Detail callout!)
    for side, tag in ((1, 'L'), (-1, 'R')):
        em = MB()
        t_eye = -math.pi / 2 + side * 0.29
        p_surf = bell_pt(t_eye, 0.21)
        n_surf = Vector((math.cos(t_eye) * 0.86, math.sin(t_eye) * 0.86, 0.34)).normalized()
        eye_vf = uvs(1.0, 16, 12, loc=(0, 0, 0.005), scale=(0.017, 0.035, 0.011))
        em.add(orient(eye_vf, p_surf, n_surf, (0, 0, 1)), M['eye_glow'], True)
        P(f'Spirit_Eye_{tag}', em, mods=())

    # 4. Bell_Glow_Spots: bioluminescent cyan-white spots on the dome + golden diamond mark on upper flank
    sp_mb = MB()
    rng = random.Random(606)
    for k in range(22):
        u_s = rng.uniform(0.24, 0.80)
        t_s = TAU * k / 22 + rng.uniform(-0.08, 0.08)
        # Keep clear of the front eyes
        if abs(wrap(t_s + math.pi / 2)) < 0.48 and u_s < 0.44:
            continue
        ps = bell_pt(t_s, u_s)
        ns = Vector((math.cos(t_s) * 0.78, math.sin(t_s) * 0.78, 0.62)).normalized()
        sr = rng.uniform(0.009, 0.016)
        sp_mb.add(orient(uvs(1.0, 10, 8, loc=(0, 0, 0.003), scale=(sr, sr, 0.006)), ps, ns, (0, 0, 1)), M['spot_glow'], True)
    P('Bell_Glow_Spots', sp_mb, mods=())

    # 5. Inner_Spirit_Core & Core_Diamond_Medallion (hanging under center of bell at z=0.31..0.54)
    core_mb = MB()
    c_prof = [
        (0.000, 0.315),
        (0.028, 0.328),
        (0.076, 0.375),
        (0.102, 0.430),
        (0.118, 0.485),
        (0.126, 0.540),
        (0.000, 0.555),
    ]
    core_mb.add(lathe(c_prof, 20), M['inner_core'], True)
    # 4 small pointed petal/frill tips at bottom of the central core (z=0.29..0.37)
    for k_f in range(4):
        ang_f = TAU * k_f / 4 + math.pi / 4
        fp = [
            Vector((math.cos(ang_f) * 0.058, math.sin(ang_f) * 0.058, 0.390)),
            Vector((math.cos(ang_f) * 0.064, math.sin(ang_f) * 0.064, 0.340)),
            Vector((math.cos(ang_f) * 0.046, math.sin(ang_f) * 0.046, 0.295)),
        ]
        core_mb.add(tube(resample(fp, 6), [(0.024, 0.014), (0.022, 0.013), (0.018, 0.011), (0.013, 0.008), (0.008, 0.005), (0.003, 0.002)], 10, True), M['tent_violet'], True)
    P('Inner_Spirit_Core', core_mb)

    # Golden-orange Diamond Medallion on front AND back of the central core (2nd Detail callout & Turnaround!)
    # Placed cleanly at z=0.415 below the raised front/back bell arch (z=0.530) so 100% of the diamond is visible!
    med_mb = MB()
    for y_dir in (-1, 1):
        mp = Vector((0, y_dir * 0.096, 0.415))
        mn = Vector((0, y_dir, -0.10)).normalized()
        # Outer golden-orange diamond ring (4 bars forming a clean hollow diamond frame)
        r_d = 0.045
        corners = [Vector((0, r_d * 1.25, 0)), Vector((-r_d * 0.94, 0, 0)), Vector((0, -r_d * 1.25, 0)), Vector((r_d * 0.94, 0, 0))]
        for c0, c1 in zip(corners, corners[1:] + corners[:1]):
            bar = tube([c0, c1], (0.0085, 0.0065), 8, True)
            med_mb.add(orient(bar, mp, mn, (0, 0, 1)), M['sigil_gold'], True)
        # Inner violet crystal diamond
        gem_vf = box((0.038, 0.050, 0.010), (0, 0, -0.002), rot=(0, 0, math.radians(45)), bevel=0.003)
        med_mb.add(orient(gem_vf, mp, mn, (0, 0, 1)), M['sigil_gem'], True)
    P('Core_Diamond_Medallion', med_mb, mods=())

    # 6. Tentacles_Main_Ribbon_L / R & Tentacles_Outer_Cyan (undulating S-curved ribbon tentacles with bioluminescent spots)
    for side, tag in ((1, 'L'), (-1, 'R')):
        rib_mb = MB()
        # 4 main lavender-to-cyan ribbon tentacles per side (parted at 36 deg in front/back so the diamond medallion is framed cleanly)
        tent_specs = [
            # (angle_deg_from_front, r_start, z_end, out_flare, back_drift, wave_amp, phase)
            (side * 36,  0.122, 0.160, 0.058,  0.035, 0.038, 0.2),
            (side * 74,  0.136, 0.138, 0.074,  0.045, 0.045, 1.1),
            (side * 114, 0.134, 0.152, 0.068,  0.040, 0.042, 2.0),
            (side * 148, 0.122, 0.172, 0.054,  0.030, 0.036, 2.9),
        ]
        for ang_deg, r0, z_bot, flare, b_drift, w_amp, ph in tent_specs:
            ang = math.radians(ang_deg - 90)  # 0 deg is front (-Y)
            rx_dir, ry_dir = math.cos(ang), math.sin(ang)
            pts = []
            for i in range(14):
                u = i / 13
                z = lerp(0.495, z_bot, u)
                # S-wave radial undulation + graceful backward drift (seen in Side view!)
                r_cur = r0 + flare * math.sin(math.pi * u * 0.85) + w_amp * math.sin(u * math.pi * 2.1 + ph)
                sway_t = 0.025 * math.cos(u * math.pi * 1.8 + ph)
                tx_dir, ty_dir = -ry_dir, rx_dir
                x = rx_dir * r_cur + tx_dir * sway_t
                y = ry_dir * r_cur + ty_dir * sway_t + b_drift * (u ** 1.3)
                pts.append(Vector((x, y, z)))
            # Flattened ribbon profile tapering to a delicate pointed tip
            radii = [(lerp(0.030, 0.004, (i / 13) ** 0.85) * (1.0 + 0.15 * math.sin(math.pi * i / 13)),
                      lerp(0.012, 0.003, (i / 13) ** 0.85)) for i in range(14)]
            # Upper 70% in glowing lavender-violet, lower 40% tip in glowing cyan
            rib_mb.add(tube(pts[:10], radii[:10], 12, True, twist=0.45 * side), M['tent_violet'], True)
            rib_mb.add(tube(pts[8:], radii[8:], 12, True, twist=0.25 * side), M['tent_cyan'], True)
            # Glowing bioluminescent cyan-white spots along the outer face of each main tentacle (3rd Detail box!)
            for idx_sp, r_sp in ((3, 0.0075), (5, 0.0065), (7, 0.0055)):
                p_sp = pts[idx_sp] + Vector((rx_dir * 0.009, ry_dir * 0.009, 0))
                rib_mb.add(uvs(r_sp, 8, 6, loc=p_sp), M['spot_glow'], True)
        P(f'Tentacles_Main_Ribbon_{tag}', rib_mb)

    # Outer shorter cyan feeler tentacles flaring from the outer bell margin + bioluminescent tentacle dots
    outer_mb = MB()
    for ang_deg in (-135, -65, -20, 20, 65, 135):
        ang = math.radians(ang_deg - 90)
        rx_d, ry_d = math.cos(ang), math.sin(ang)
        pts = []
        for i in range(9):
            u = i / 8
            z = lerp(0.495, 0.295, u)
            r_c = 0.175 + 0.048 * math.sin(math.pi * u * 0.75) - 0.022 * (u ** 2)
            pts.append(Vector((rx_d * r_c, ry_d * r_c + 0.02 * u, z)))
        radii = [(lerp(0.018, 0.003, u_i / 8), lerp(0.008, 0.002, u_i / 8)) for u_i in range(9)]
        outer_mb.add(tube(pts, radii, 10, True), M['tent_cyan'], True)
    P('Tentacles_Outer_Cyan', outer_mb)

    bpy.context.view_layer.update()
    # Hero angle in reference sheet for Sky Jelly is front-slightly-3/4 (-0.28, -0.96, 0.08)
    setup_creature_stage(PARTS, stage, flying=True, hero_dir=(-0.28, -0.96, 0.08), fill=0.85)
    save_blend(BLEND_PATH, overwrite=True)
    print('BUILT', BLEND_PATH)


if __name__ == '__main__':
    mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'build'
    if mode == 'build':
        build()
    elif mode == 'verify':
        verify_and_render_creature('CP04-06', ASSET, BLEND_PATH, REV_DIR, VAL_JSON, flying=True)
