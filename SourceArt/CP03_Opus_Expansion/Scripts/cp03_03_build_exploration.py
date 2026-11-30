"""CP03-03 Exploration Asset Pack builder.
Creates 6 functional stylized low-poly exploration assets:
1. AE_EXP_WoodenSignpost
2. AE_EXP_RopeBridgeVariant
3. AE_EXP_StoneSteps
4. AE_EXP_ExplorerCampsite
5. AE_EXP_WoodenLookoutPlatform
6. AE_EXP_SupplyCrates
"""
import sys, math, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Scripts')
from ae_common import *

OUT_DIR = ROOT / 'Exploration'
OUT_DIR.mkdir(parents=True, exist_ok=True)
PACK_BLEND = OUT_DIR / 'AETHER_CP03_03_ExplorationPack_v001.blend'

reset()
asset_coll = collection('AE_CP03_Exploration_Assets')
stage_coll = collection('PREVIEW_Staging')

# ------------------------------------------------------------------ shared Exploration palette (wood, stone, rope, canvas, iron, lantern glow)
M = dict(
    wood_dark=mat('AE_EXP_Wood_TimberDark', '#634632', 0.84, '#4B3424', 0.5, 5.0),
    wood_mid=mat('AE_EXP_Wood_PlankWarm', '#866043', 0.82, '#6B4B33', 0.5, 5.5),
    wood_light=mat('AE_EXP_Wood_CutBeam', '#A67C58', 0.80, '#8A6444', 0.45, 6.0),
    rope=mat('AE_EXP_Rope_HempTan', '#C4A478', 0.88, '#A6875C', 0.45, 9.0),
    stone=mat('AE_EXP_Stone_WeatheredGray', '#7F7A72', 0.88, '#66615A', 0.5, 6.0),
    stone_dark=mat('AE_EXP_Stone_BaseSlate', '#5E5A54', 0.90, '#494641', 0.45, 7.0),
    moss=mat('AE_EXP_Moss_CreviceGreen', '#688252', 0.90, '#50673E', 0.5, 7.0),
    canvas=mat('AE_EXP_Fabric_CreamCanvas', '#E5CFAF', 0.88, '#C9B08D', 0.45, 5.0),
    canvas_tan=mat('AE_EXP_Fabric_WarmTan', '#C29A72', 0.88, '#A67E58', 0.45, 6.0),
    teal=mat('AE_EXP_Accent_TrailTeal', '#4B8884', 0.80, '#3B6E6B', 0.4, 7.0),
    coral=mat('AE_EXP_Accent_MarkerRose', '#D4626A', 0.82),
    iron=mat('AE_EXP_Metal_ForgedIron', '#524E4A', 0.52, '#3D3A37', 0.4, 10.0, metal=0.65),
    brass=mat('AE_EXP_Metal_WarmBrass', '#B29568', 0.45, '#8F754E', 0.4, 10.0, metal=0.60),
    glow=mat('AE_EXP_Lantern_WarmGlow', '#FFE3A8', 0.25, emit='#FFBA52', emit_str=3.2),
    ember=mat('AE_EXP_Campfire_Ember', '#FF7B38', 0.40, '#C43B1E', 0.5, 8.0, emit='#FF6A28', emit_str=2.2),
    ash=mat('AE_EXP_Campfire_Charcoal', '#332E2B', 0.94),
)


def beam(p0, p1, w, h, up=(0, 0, 1), bevel=0.008):
    """Build a beveled rectangular timber beam between p0 and p1."""
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    z = d.normalized()
    u = Vector(up)
    if abs(z.dot(u)) > 0.98:
        u = Vector((1, 0, 0))
    x = u.cross(z).normalized()
    y = z.cross(x).normalized()
    R = Matrix((x, y, z)).transposed()
    v, f = box((w, h, L), (0, 0, 0), bevel=min(bevel, min(w, h, L) * 0.25), seg=1)
    mid = (p0 + p1) * 0.5
    return [R @ pt + mid for pt in v], f


def rope_ring(center, radius, tube_r=0.018, turns=3, dz=0.028, axis=(0, 0, 1)):
    """Build `turns` stacked rope lashing coils around `center`."""
    mb_v, mb_f = [], []
    c = Vector(center)
    for k in range(turns):
        z_off = (k - (turns - 1) * 0.5) * dz
        ring = [Vector((math.cos(TAU * i / 10) * radius, math.sin(TAU * i / 10) * radius, z_off)) for i in range(10)]
        v, f = orient(tube(ring, tube_r, 5, closed_path=True), c, axis)
        o = len(mb_v)
        mb_v.extend(v)
        mb_f.extend(tuple(idx + o for idx in face) for face in f)
    return mb_v, mb_f


def add_lantern(mb, top_pt):
    """Add a hanging explorer lantern suspended from `top_pt`."""
    p = Vector(top_pt)
    # Chain link
    mb.add(tube([p, p + Vector((0, 0, -0.10))], 0.010, 6), M['iron'], True)
    # Top cap hood
    cap_v, cap_f = lathe([(0.0, -0.16), (0.15, -0.16), (0.14, -0.14), (0.02, -0.08), (0.0, -0.08)], 10)
    mb.add((xf(cap_v, p), cap_f), M['iron'], True)
    # Glowing core
    mb.add(box((0.14, 0.14, 0.18), p + Vector((0, 0, -0.25)), bevel=0.015), M['glow'], True)
    # Bottom base & 4 corner bars
    mb.add(box((0.18, 0.18, 0.035), p + Vector((0, 0, -0.355)), bevel=0.006), M['iron'], True)
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.add(box((0.016, 0.016, 0.20), p + Vector((sx * 0.075, sy * 0.075, -0.25))), M['iron'], True)


# ------------------------------------------------------------------ 1. AE_EXP_WoodenSignpost
def build_wooden_signpost(loc=(0, 0, 0)):
    mb = MB()
    # Stone cairn base & earth footing (distinguishes from CP01-C simple 2-board signpost)
    mb.add(lathe([(0, 0.0), (0.68, 0.0), (0.62, 0.10), (0.42, 0.18), (0.0, 0.20)], 14,
                 rfun=lambda t, z, r: r * (1 + 0.08 * math.sin(5 * t))), M['stone_dark'], True)
    for k in range(6):
        ang = TAU * k / 6 + 0.2
        mb.add(ico(1.0, 1, (math.cos(ang) * 0.34, math.sin(ang) * 0.34, 0.16), (0.20, 0.16, 0.14), (0, 0, ang), jit=0.015, seed=k), M['stone'], True)

    # Main chamfered vertical timber post (height 2.65 m) + pointed finial cap
    mb.add(box((0.18, 0.18, 2.55), (0, 0, 1.32), bevel=0.022, seg=1), M['wood_dark'], True)
    mb.add(lathe([(0.13, 2.58), (0.14, 2.62), (0.0, 2.76)], 4, phase=math.pi / 4), M['wood_light'], False)
    # Diagonal timber braces at base
    for sx, sy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        mb.add(beam((sx * 0.32, sy * 0.32, 0.12), (sx * 0.08, sy * 0.08, 0.68), 0.08, 0.08), M['wood_mid'], True)
    mb.add(rope_ring((0, 0, 0.68), 0.12, 0.016, 3, 0.025), M['rope'], True)

    # 3 directional arrow boards at distinct heights & angles + painted trail emblems
    signs = [
        (2.18,  0.0,  0.88, 0.24, M['wood_mid'], M['teal']),
        (1.82,  1.15, 0.78, 0.22, M['wood_light'], M['coral']),
        (1.48, -0.85, 0.82, 0.22, M['wood_mid'], M['teal']),
    ]
    for z_s, yaw, length, height, wmat, amat in signs:
        # Arrow-tipped board (pentagonal profile extruded in Y)
        hw = 0.022
        pts_front = [
            Vector((-0.14, -hw, z_s - height * 0.5)),
            Vector((length * 0.78, -hw, z_s - height * 0.5)),
            Vector((length, -hw, z_s)),
            Vector((length * 0.78, -hw, z_s + height * 0.5)),
            Vector((-0.14, -hw, z_s + height * 0.5)),
        ]
        pts_back = [Vector((p.x, hw, p.z)) for p in pts_front]
        v_s, f_s = loft([pts_front, pts_back], True, True, True)
        R = Matrix.Rotation(yaw, 3, 'Z')
        mb.add(([R @ p for p in v_s], f_s), wmat, False)
        # Painted chevron/diamond trail emblem on front & back of arrow
        for side_y in (-1, 1):
            emb_v, emb_f = box((0.12, 0.010, 0.11), (length * 0.55, side_y * (hw + 0.004), z_s), rot=(0, math.pi / 4, 0), bevel=0.002)
            mb.add(([R @ p for p in emb_v], emb_f), amat, False)
        # Rope lashing + iron bracket around post at sign height
        mb.add(rope_ring((0, 0, z_s), 0.115, 0.015, 2, 0.024), M['rope'], True)

    # Top curved timber/iron lantern arm + hanging lantern
    mb.add(beam((0, 0, 2.38), (-0.62, 0, 2.52), 0.075, 0.075), M['wood_dark'], True)
    mb.add(beam((-0.10, 0, 2.12), (-0.42, 0, 2.46), 0.055, 0.055), M['iron'], True)
    add_lantern(mb, (-0.58, 0, 2.48))

    ob = mb.build('AE_EXP_WoodenSignpost', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 2. AE_EXP_RopeBridgeVariant
def build_rope_bridge_variant(loc=(0, 0, 0)):
    mb = MB()
    L_SPAN = 7.2
    W_BRIDGE = 1.65
    SAG = 0.34

    def z_cat(x):
        u = x / (L_SPAN * 0.5)
        return 0.52 - SAG * (1.0 - u * u)

    # Stone abutment landings at both ends (x = ±3.65 m)
    for sx in (-1, 1):
        ax = sx * (L_SPAN * 0.5 + 0.25)
        mb.add(box((0.95, W_BRIDGE + 0.55, 0.48), (ax, 0, 0.24), bevel=0.05, seg=1, jit=0.015, seed=10 + sx), M['stone'], True)
        # Approach stone step
        mb.add(box((0.55, W_BRIDGE + 0.25, 0.24), (ax + sx * 0.58, 0, 0.12), bevel=0.04, seg=1), M['stone_dark'], True)
        # Twin heavy anchor bollards with rope coils & iron caps
        for sy in (-1, 1):
            bx, by = sx * (L_SPAN * 0.5), sy * (W_BRIDGE * 0.5 + 0.08)
            mb.add(box((0.22, 0.22, 1.55), (bx, by, 0.82), bevel=0.025, seg=1), M['wood_dark'], True)
            mb.add(box((0.25, 0.25, 0.06), (bx, by, 1.60), bevel=0.01), M['iron'], True)
            mb.add(rope_ring((bx, by, 0.58), 0.135, 0.020, 3, 0.032), M['rope'], True)
            mb.add(rope_ring((bx, by, 1.38), 0.135, 0.020, 3, 0.032), M['rope'], True)

    # Twin bottom suspension cables + twin top handrail cables + intermediate safety ropes
    xs = [lerp(-L_SPAN * 0.5, L_SPAN * 0.5, i / 20) for i in range(21)]
    for sy in (-1, 1):
        yb = sy * (W_BRIDGE * 0.5 - 0.06)
        yh = sy * (W_BRIDGE * 0.5 + 0.08)
        deck_cable = [Vector((x, yb, z_cat(x) - 0.05)) for x in xs]
        hand_cable = [Vector((x, yh, z_cat(x) + 0.86)) for x in xs]
        mid_cable = [Vector((x, yh, z_cat(x) + 0.44)) for x in xs]
        mb.add(tube(deck_cable, 0.028, 8, True), M['rope'], True)
        mb.add(tube(hand_cable, 0.026, 8, True), M['rope'], True)
        mb.add(tube(mid_cable, 0.016, 6, True), M['rope'], True)

    # 17 cambered wooden deck planks + vertical rope hangers & stanchion posts
    N_PLANKS = 17
    for i in range(N_PLANKS):
        u = (i + 0.5) / N_PLANKS
        x = lerp(-L_SPAN * 0.46, L_SPAN * 0.46, u)
        z = z_cat(x)
        tilt_y = math.atan2(2 * SAG * x / ((L_SPAN * 0.5) ** 2), 1.0)
        yaw_j = 0.018 * math.sin(i * 2.3)
        p_mat = M['wood_mid'] if i % 2 == 0 else M['wood_light']
        mb.add(box((0.32, W_BRIDGE, 0.055), (x, 0, z), rot=(0, -tilt_y, yaw_j), bevel=0.008, seg=1), p_mat, True)
        # Rope bindings at plank ends
        for sy in (-1, 1):
            yb = sy * (W_BRIDGE * 0.5 - 0.06)
            yh = sy * (W_BRIDGE * 0.5 + 0.08)
            mb.add(rope_ring((x, yb, z), 0.05, 0.012, 2, 0.02, axis=(1, 0, 0)), M['rope'], True)
            if i % 2 == 0:
                # Vertical rope hanger + wooden spreader post every 2nd plank
                mb.add(tube([Vector((x, yb, z)), Vector((x, yh, z + 0.86))], 0.014, 6, True), M['rope'], True)
                mb.add(rope_ring((x, yh, z + 0.86), 0.036, 0.012, 2, 0.018, axis=(1, 0, 0)), M['rope'], True)

    ob = mb.build('AE_EXP_RopeBridgeVariant', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 3. AE_EXP_StoneSteps
def build_stone_steps(loc=(0, 0, 0)):
    mb = MB()
    N_STEPS = 8
    W_STEP = 2.15
    STEP_H = 0.21
    STEP_D = 0.46

    # Earth & stone under-slope foundation bed so steps have solid ground contact along the incline
    for i in range(N_STEPS):
        u = i / (N_STEPS - 1)
        y = lerp(-1.65, 1.55, u)
        top_z = (i + 1) * STEP_H
        x_curve = 0.18 * math.sin(u * math.pi)
        # Supporting rubble block beneath each tread down to z=0
        if top_z > STEP_H:
            mb.add(box((W_STEP - 0.12, STEP_D * 1.05, top_z - STEP_H * 0.5),
                       (x_curve, y, (top_z - STEP_H * 0.5) * 0.5), bevel=0.03, seg=1, jit=0.012, seed=i), M['stone_dark'], True)
        # 2 or 3 dressed heavy stone slabs forming each step tread
        n_slabs = 2 if i % 2 == 0 else 3
        slab_w = W_STEP / n_slabs
        for k in range(n_slabs):
            sx = x_curve + (k - (n_slabs - 1) * 0.5) * slab_w
            s_mat = M['stone'] if (i + k) % 2 == 0 else M['stone_dark']
            mb.add(box((slab_w - 0.025, STEP_D + 0.04, STEP_H + 0.02),
                       (sx, y, top_z - STEP_H * 0.5),
                       rot=(0, 0, 0.02 * math.sin(i * 3 + k)), bevel=0.028, seg=1, jit=0.008, seed=20 + i * 3 + k), s_mat, True)
        # Moss cushion in the step riser crevice
        if i % 2 == 0:
            mx = x_curve + (0.45 if i % 4 == 0 else -0.45)
            mb.add(ico(1.0, 1, (mx, y - STEP_D * 0.45, top_z + 0.02), (0.28, 0.12, 0.05), jit=0.01, seed=50 + i), M['moss'], True)

    # Low stepped stone cheek walls / curbs flanking both sides of the stair flight
    for side in (-1, 1):
        for i in range(4):
            u = (i + 0.5) / 4
            y = lerp(-1.55, 1.45, u)
            z_top = lerp(0.52, 1.88, u)
            x_w = side * (W_STEP * 0.5 + 0.24) + 0.18 * math.sin(u * math.pi)
            mb.add(box((0.42, 0.92, z_top), (x_w, y, z_top * 0.5), bevel=0.04, seg=1, jit=0.015, seed=80 + side * 10 + i), M['stone'], True)
            mb.add(ico(1.0, 1, (x_w, y, z_top + 0.03), (0.18, 0.32, 0.06), jit=0.01, seed=90 + i), M['moss'], True)

    # Carved trail waymarker bollard stone at the bottom right entrance of the steps
    mb.add(box((0.34, 0.34, 0.78), (W_STEP * 0.5 + 0.32, -1.85, 0.39), rot=(0, 0, 0.15), bevel=0.04, seg=1), M['stone'], True)
    mb.add(box((0.16, 0.02, 0.16), (W_STEP * 0.5 + 0.32, -2.02, 0.56), rot=(0, math.pi / 4, 0.15), bevel=0.003), M['teal'], True)

    ob = mb.build('AE_EXP_StoneSteps', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 4. AE_EXP_ExplorerCampsite
def build_explorer_campsite(loc=(0, 0, 0)):
    mb = MB()
    # Ground campsite clearing pad
    mb.add(lathe([(0, 0.0), (1.95, 0.0), (1.88, 0.05), (1.45, 0.08), (0.0, 0.09)], 20,
                 rfun=lambda t, z, r: r * (1 + 0.06 * math.sin(5 * t + 0.4))), M['stone_dark'], True)

    # 1. A-Frame Explorer Tent (centered around x=-0.55, y=0.35)
    tx, ty = -0.55, 0.35
    t_yaw = math.radians(-22)
    R_t = Matrix.Rotation(t_yaw, 3, 'Z')

    def tent_xf(vf):
        v, f = vf
        return [R_t @ pt + Vector((tx, ty, 0.05)) for pt in v], f

    W_T, L_T, H_T = 1.65, 2.05, 1.55
    # Ridgepole & front/back A-frame shear poles
    mb.add(tent_xf(beam((0, -L_T * 0.58, H_T + 0.04), (0, L_T * 0.58, H_T + 0.04), 0.075, 0.075)), M['wood_dark'], True)
    for sy in (-1, 1):
        yv = sy * L_T * 0.52
        mb.add(tent_xf(beam((-W_T * 0.56, yv, 0.0), (0.08, yv, H_T + 0.18), 0.065, 0.065)), M['wood_mid'], True)
        mb.add(tent_xf(beam((W_T * 0.56, yv, 0.0), (-0.08, yv, H_T + 0.18), 0.065, 0.065)), M['wood_mid'], True)

    # Sloping A-frame canvas roof panels with realistic sag
    rows, cols = 8, 8
    for side in (-1, 1):
        rings_f, rings_b = [], []
        for i in range(rows + 1):
            u = i / rows
            y = lerp(-L_T * 0.5, L_T * 0.5, u)
            rf, rb = [], []
            for j in range(cols + 1):
                v = j / cols
                sag = -0.06 * math.sin(math.pi * v) * (1 + 0.3 * math.sin(math.pi * u))
                x = side * lerp(0.0, W_T * 0.52, v)
                z = lerp(H_T, 0.18, v) + sag
                n_vec = Vector((side * 0.8, 0, 0.6)).normalized()
                pt = Vector((x, y, z))
                rf.append(pt + n_vec * 0.012)
                rb.append(pt - n_vec * 0.012)
            rings_f.append(rf); rings_b.append(rb)
        # Closed canvas panel
        for r_set, rev in ((rings_f, False), (rings_b, True)):
            vv, ff = loft(r_set, closed=False)
            if rev:
                ff = [tuple(reversed(face)) for face in ff]
            mb.add(tent_xf((vv, ff)), M['canvas'], True)
        # Teal expedition stripe band along the lower tent eave + corner guy ropes & stakes
        mb.add(tent_xf(beam((side * W_T * 0.44, -L_T * 0.5, 0.42), (side * W_T * 0.44, L_T * 0.5, 0.42), 0.025, 0.12)), M['teal'], True)
        for sy in (-1, 1):
            p_eave = Vector((side * W_T * 0.50, sy * L_T * 0.46, 0.22))
            p_stake = Vector((side * (W_T * 0.50 + 0.28), sy * L_T * 0.46, 0.02))
            mb.add(tent_xf(tube([p_eave, p_stake], 0.010, 6)), M['rope'], True)
            mb.add(tent_xf(beam(p_stake + Vector((0, 0, -0.02)), p_stake + Vector((-side * 0.05, 0, 0.16)), 0.035, 0.035)), M['wood_light'], True)

    # Rolled-up canvas doorway bundle tied at front entrance + interior bedroll mat
    mb.add(tent_xf(tube([Vector((-0.38, -L_T * 0.52, 0.85)), Vector((0.0, -L_T * 0.52, H_T - 0.05))], 0.065, 10)), M['canvas_tan'], True)
    mb.add(tent_xf(box((0.72, 1.45, 0.08), (0.0, 0.05, 0.04), bevel=0.02)), M['canvas_tan'], True)
    mb.add(tent_xf(tube([Vector((-0.34, -0.58, 0.09)), Vector((0.34, -0.58, 0.09))], 0.09, 10)), M['teal'], True)

    # 2. Stone-ringed Campfire + Glowing Embers + Wooden Tripod Cooking Pot (at x=0.82, y=-0.45)
    fx, fy = 0.82, -0.45
    for k in range(10):
        ang = TAU * k / 10
        mb.add(ico(1.0, 1, (fx + math.cos(ang) * 0.46, fy + math.sin(ang) * 0.46, 0.11),
                   (0.16, 0.13, 0.10), (0, 0, ang), jit=0.015, seed=30 + k), M['stone'], True)
    ash_v, ash_f = lathe([(0, 0.04), (0.38, 0.04), (0.32, 0.12), (0, 0.14)], 12)
    mb.add((xf(ash_v, (fx, fy, 0)), ash_f), M['ash'], True)
    # Crossed firewood logs & glowing ember core
    for k in range(4):
        ang = math.pi * k / 4 + 0.2
        dx, dy = math.cos(ang) * 0.30, math.sin(ang) * 0.30
        mb.add(beam((fx - dx, fy - dy, 0.10), (fx + dx, fy + dy, 0.22), 0.085, 0.085), M['wood_dark'], True)
    mb.add(ico(1.0, 1, (fx, fy, 0.16), (0.20, 0.20, 0.12), jit=0.02, seed=44), M['ember'], True)

    # Tripod cooking frame + hanging iron pot over fire
    apex = Vector((fx, fy, 1.32))
    for k in range(3):
        ang = TAU * k / 3 + 0.35
        foot = Vector((fx + math.cos(ang) * 0.66, fy + math.sin(ang) * 0.66, 0.04))
        top = apex + Vector((-math.cos(ang) * 0.08, -math.sin(ang) * 0.08, 0.10))
        mb.add(beam(foot, top, 0.048, 0.048), M['wood_mid'], True)
    mb.add(rope_ring(apex, 0.09, 0.015, 3, 0.022), M['rope'], True)
    mb.add(tube([apex, Vector((fx, fy, 0.62))], 0.010, 6), M['iron'], True)
    pot_v, pot_f = lathe([(0, 0.42), (0.16, 0.44), (0.21, 0.54), (0.18, 0.66), (0.20, 0.68), (0.16, 0.68), (0.14, 0.48), (0, 0.48)], 14)
    mb.add((xf(pot_v, (fx, fy, 0)), pot_f), M['iron'], True)

    # 3. Camp log bench seat near fire (x=0.75, y=0.68)
    mb.add(beam((0.25, 0.78, 0.18), (1.28, 0.42, 0.18), 0.24, 0.22, bevel=0.05), M['wood_mid'], True)

    ob = mb.build('AE_EXP_ExplorerCampsite', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 5. AE_EXP_WoodenLookoutPlatform
def build_wooden_lookout_platform(loc=(0, 0, 0)):
    mb = MB()
    W_P = 2.8
    D_P = 2.8
    H_DECK = 2.55
    H_ROOF = 4.55

    # 4 corner stone footings + heavy vertical stilt posts + roof support columns
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx * W_P * 0.5, sy * D_P * 0.5
            mb.add(box((0.52, 0.52, 0.28), (px, py, 0.14), bevel=0.04, seg=1, jit=0.01, seed=10 + sx * 3 + sy), M['stone'], True)
            mb.add(box((0.22, 0.22, H_ROOF), (px, py, H_ROOF * 0.5 + 0.05), bevel=0.02, seg=1), M['wood_dark'], True)
            mb.add(rope_ring((px, py, H_DECK), 0.15, 0.018, 3, 0.028), M['rope'], True)
            mb.add(rope_ring((px, py, H_DECK + 0.95), 0.14, 0.016, 2, 0.024), M['rope'], True)

    # X-brace timber struts on all 4 sides below deck
    for side in (-1, 1):
        # Front & back X-braces
        y = side * D_P * 0.5
        mb.add(beam((-W_P * 0.48, y, 0.28), (W_P * 0.48, y, H_DECK - 0.12), 0.11, 0.11), M['wood_mid'], True)
        mb.add(beam((W_P * 0.48, y, 0.28), (-W_P * 0.48, y, H_DECK - 0.12), 0.11, 0.11), M['wood_mid'], True)
        # Left & right X-braces
        x = side * W_P * 0.5
        mb.add(beam((x, -D_P * 0.48, 0.28), (x, D_P * 0.48, H_DECK - 0.12), 0.11, 0.11), M['wood_mid'], True)
        mb.add(beam((x, D_P * 0.48, 0.28), (x, -D_P * 0.48, H_DECK - 0.12), 0.11, 0.11), M['wood_mid'], True)

    # Perimeter ledger beams + floor joists + 11 deck planks at z = H_DECK
    for sy in (-1, 1):
        mb.add(box((W_P + 0.45, 0.18, 0.22), (0, sy * D_P * 0.5, H_DECK - 0.12), bevel=0.015), M['wood_dark'], True)
    for sx in (-1, 1):
        mb.add(box((0.18, D_P + 0.45, 0.22), (sx * W_P * 0.5, 0, H_DECK - 0.12), bevel=0.015), M['wood_dark'], True)
    for i in range(11):
        y = lerp(-D_P * 0.56, D_P * 0.56, i / 10)
        pmat = M['wood_mid'] if i % 2 == 0 else M['wood_light']
        mb.add(box((W_P + 0.42, 0.26, 0.065), (0, y, H_DECK + 0.03), bevel=0.008), pmat, True)

    # Safety railings on back, left, right + half-front (leaving ladder opening at front-left x = -0.65)
    z_rail_top = H_DECK + 0.96
    z_rail_mid = H_DECK + 0.50
    for z_r in (z_rail_top, z_rail_mid):
        # Back rail
        mb.add(beam((-W_P * 0.5, D_P * 0.5, z_r), (W_P * 0.5, D_P * 0.5, z_r), 0.09, 0.09), M['wood_light'], True)
        # Left & right rails
        for sx in (-1, 1):
            mb.add(beam((sx * W_P * 0.5, -D_P * 0.5, z_r), (sx * W_P * 0.5, D_P * 0.5, z_r), 0.09, 0.09), M['wood_light'], True)
        # Front-right rail (leaving front-left open for ladder)
        mb.add(beam((0.05, -D_P * 0.5, z_r), (W_P * 0.5, -D_P * 0.5, z_r), 0.09, 0.09), M['wood_light'], True)
    # Center railing stanchions
    for (rx, ry) in ((0, D_P * 0.5), (-W_P * 0.5, 0), (W_P * 0.5, 0), (0.05, -D_P * 0.5)):
        mb.add(box((0.12, 0.12, 1.02), (rx, ry, H_DECK + 0.52), bevel=0.012), M['wood_dark'], True)

    # Pitched gable timber & canvas canopy roof at top (z = H_ROOF..H_ROOF + 0.85)
    H_PEAK = H_ROOF + 0.82
    mb.add(beam((-W_P * 0.58, 0, H_PEAK), (W_P * 0.58, 0, H_PEAK), 0.14, 0.14), M['wood_dark'], True)
    for sx in (-1, 1):
        x_g = sx * W_P * 0.5
        mb.add(beam((x_g, -D_P * 0.56, H_ROOF - 0.05), (x_g, 0, H_PEAK), 0.12, 0.12), M['wood_mid'], True)
        mb.add(beam((x_g, D_P * 0.56, H_ROOF - 0.05), (x_g, 0, H_PEAK), 0.12, 0.12), M['wood_mid'], True)
    # Two sloped canvas/timber roof planes + teal trim valance
    for sy in (-1, 1):
        p_top = Vector((0, 0, H_PEAK + 0.04))
        p_eave = Vector((0, sy * (D_P * 0.58), H_ROOF - 0.06))
        mid = (p_top + p_eave) * 0.5
        slope_len = (p_eave - p_top).length
        ang_x = math.atan2(p_eave.z - p_top.z, p_eave.y - p_top.y)
        mb.add(box((W_P + 0.56, slope_len, 0.06), mid, rot=(ang_x, 0, 0), bevel=0.01), M['canvas'], True)
        mb.add(box((W_P + 0.58, 0.05, 0.16), p_eave + Vector((0, 0, -0.06)), bevel=0.008), M['teal'], True)

    # Slanted wooden climbing ladder on front-left (x = -0.68, y = -2.35..-1.40, z = 0..H_DECK + 0.45)
    lx = -0.68
    for sx in (-1, 1):
        mb.add(beam((lx + sx * 0.32, -D_P * 0.5 - 0.92, 0.04), (lx + sx * 0.32, -D_P * 0.5 + 0.02, H_DECK + 0.42), 0.08, 0.10), M['wood_dark'], True)
    for r_i in range(9):
        u = (r_i + 0.8) / 9.5
        ry = lerp(-D_P * 0.5 - 0.92, -D_P * 0.5 + 0.02, u)
        rz = lerp(0.04, H_DECK + 0.42, u)
        mb.add(beam((lx - 0.32, ry, rz), (lx + 0.32, ry, rz), 0.055, 0.055), M['wood_light'], True)

    # Hanging trail lantern on front-right corner post
    mb.add(beam((W_P * 0.5, -D_P * 0.5, H_DECK + 1.85), (W_P * 0.5 + 0.45, -D_P * 0.5 - 0.35, H_DECK + 1.98), 0.07, 0.07), M['wood_dark'], True)
    add_lantern(mb, (W_P * 0.5 + 0.42, -D_P * 0.5 - 0.32, H_DECK + 1.95))

    ob = mb.build('AE_EXP_WoodenLookoutPlatform', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# ------------------------------------------------------------------ 6. AE_EXP_SupplyCrates
def build_supply_crates(loc=(0, 0, 0)):
    mb = MB()

    def add_crate(center, sx, sy, sz, yaw=0.0, emblem_mat=None):
        c = Vector(center)
        R = Matrix.Rotation(yaw, 3, 'Z')

        def c_xf(vf):
            v, f = vf
            return [R @ pt + c for pt in v], f

        # Inner plank core
        mb.add(c_xf(box((sx * 0.92, sy * 0.92, sz * 0.92), (0, 0, 0), bevel=0.01)), M['wood_mid'], True)
        # Outer corner frame rails (12 edges) + diagonal face braces + iron corner brackets
        ft = 0.065
        for z_s in (-1, 1):
            for y_s in (-1, 1):
                mb.add(c_xf(box((sx, ft, ft), (0, y_s * (sy - ft) * 0.5, z_s * (sz - ft) * 0.5), bevel=0.006)), M['wood_light'], True)
            for x_s in (-1, 1):
                mb.add(c_xf(box((ft, sy, ft), (x_s * (sx - ft) * 0.5, 0, z_s * (sz - ft) * 0.5), bevel=0.006)), M['wood_light'], True)
        for x_s in (-1, 1):
            for y_s in (-1, 1):
                mb.add(c_xf(box((ft, ft, sz), (x_s * (sx - ft) * 0.5, y_s * (sy - ft) * 0.5, 0), bevel=0.006)), M['wood_light'], True)
                for z_s in (-1, 1):
                    mb.add(c_xf(box((ft * 1.35, ft * 1.35, ft * 1.35),
                                    (x_s * (sx - ft * 0.8) * 0.5, y_s * (sy - ft * 0.8) * 0.5, z_s * (sz - ft * 0.8) * 0.5), bevel=0.004)), M['iron'], True)
        # Diagonal braces on front & back faces
        for y_s in (-1, 1):
            mb.add(c_xf(beam((-sx * 0.42, y_s * sy * 0.47, -sz * 0.42), (sx * 0.42, y_s * sy * 0.47, sz * 0.42), 0.04, 0.06)), M['wood_light'], True)
        if emblem_mat:
            mb.add(c_xf(box((0.16, 0.015, 0.16), (0, -sy * 0.48, 0), rot=(0, math.pi / 4, 0), bevel=0.003)), emblem_mat, True)

    # Wooden pallet base on ground (z = 0.0..0.11 m)
    for x_b in (-0.82, 0.0, 0.82):
        mb.add(box((0.12, 1.55, 0.06), (x_b, 0.0, 0.03), bevel=0.006), M['wood_dark'], True)
    for i in range(7):
        y_p = lerp(-0.72, 0.72, i / 6)
        mb.add(box((1.95, 0.18, 0.045), (0.0, y_p, 0.082), bevel=0.005), M['wood_mid'] if i % 2 == 0 else M['wood_light'], True)

    # 3 varied crates + 1 top stacked crate + coopered barrel + canvas supply sack + teal tarp
    add_crate((-0.38, 0.12, 0.555), 0.92, 0.88, 0.90, yaw=0.08, emblem_mat=M['teal'])
    add_crate((0.52, -0.18, 0.425), 0.72, 0.68, 0.64, yaw=-0.22, emblem_mat=M['coral'])
    add_crate((-0.32, 0.15, 1.255), 0.56, 0.54, 0.50, yaw=0.32, emblem_mat=None)

    # Coopered wooden barrel with iron hoops (at x=0.55, y=0.45)
    bx, by, bz = 0.55, 0.45, 0.105
    b_prof = [(0.0, bz), (0.26, bz), (0.31, bz + 0.22), (0.33, bz + 0.42), (0.31, bz + 0.62), (0.26, bz + 0.84), (0.0, bz + 0.84)]
    bv, bf = lathe(b_prof, 16)
    mb.add((xf(bv, (bx, by, 0)), bf), M['wood_dark'], True)
    for hz in (0.18, 0.36, 0.58, 0.76):
        hr = 0.28 if hz in (0.18, 0.76) else 0.325
        hv, hf = band(hr - 0.01, hr + 0.012, 0.036, 16, 0.002)
        mb.add((xf(hv, (bx, by, bz + hz)), hf), M['iron'], True)

    # Bulging rope-tied canvas supply sack (front-left x=-0.52, y=-0.48)
    sx, sy, sz = -0.52, -0.48, 0.105
    mb.add(ico(1.0, 2, (sx, sy, sz + 0.24), (0.28, 0.25, 0.26), jit=0.02, seed=19), M['canvas'], True)
    mb.add(rope_ring((sx, sy, sz + 0.44), 0.10, 0.015, 2, 0.02), M['rope'], True)
    neck_v, neck_f = lathe([(0, sz + 0.45), (0.08, sz + 0.45), (0.15, sz + 0.56), (0.0, sz + 0.56)], 10)
    mb.add((xf(neck_v, (sx, sy, 0)), neck_f), M['canvas_tan'], True)

    # Rolled teal expedition tarpaulin resting across the crates
    tarp_pts = resample([(-0.08, -0.25, 0.82), (0.22, -0.18, 0.79), (0.58, -0.10, 0.78)], 7)
    mb.add(tube(tarp_pts, 0.085, 10, True), M['teal'], True)
    mb.add(rope_ring((0.05, -0.22, 0.80), 0.092, 0.012, 2, 0.018, axis=(1, 0.2, 0)), M['rope'], True)
    mb.add(rope_ring((0.42, -0.14, 0.785), 0.092, 0.012, 2, 0.018, axis=(1, 0.2, 0)), M['rope'], True)

    ob = mb.build('AE_EXP_SupplyCrates', asset_coll, origin_ground=True, sharp_angle=42)
    ob.location = Vector(loc)
    return ob


# Build all 6 Exploration assets spaced along X
ASSETS = [
    build_wooden_signpost((-14.0, 0.0, 0.0)),
    build_rope_bridge_variant((-7.0, 0.0, 0.0)),
    build_stone_steps((0.5, 0.0, 0.0)),
    build_explorer_campsite((6.5, 0.0, 0.0)),
    build_wooden_lookout_platform((13.0, 0.0, 0.0)),
    build_supply_crates((18.5, 0.0, 0.0)),
]

# Setup warm golden-hour exploration lighting & cameras
setup_render((1400, 1000), 48, '#262B32', 0.78)
ground(50, '#32373E', 0.0, stage_coll)
light('PREVIEW_Sun', 'SUN', (-9, -11, 14), (48, 0, -34), 3.4, '#FFE5BD', coll=stage_coll, angle=5.5)
light('PREVIEW_Fill', 'AREA', (11, -12, 8), (55, 0, 35), 850, '#CBE2FF', 10.0, stage_coll)
light('PREVIEW_Rim', 'AREA', (0, 14, 9), (-45, 0, 180), 650, '#FFD8A8', 8.0, stage_coll)

for ob in ASSETS:
    cam = camera('CAM_' + ob.name, 55, stage_coll)
    frame(cam, [ob], (-0.68, -1.0, 0.44), 0.84)

cam_all = camera('CAM_Exploration_Ensemble', 45, stage_coll)
frame(cam_all, ASSETS, (-0.22, -1.0, 0.38), 0.88)
bpy.context.scene.camera = cam_all

save_new(PACK_BLEND)
print('CP03_03_PACK_SAVED', PACK_BLEND, len(ASSETS))
