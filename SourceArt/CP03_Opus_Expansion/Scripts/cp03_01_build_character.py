"""CP03-01 Young Explorer reconstruction (editable, unrigged).
Usage: blender -b --factory-startup --python cp03_01_build_character.py -- <out.blend> [preview_dir]
Character faces -Y, Z up, 1.30 m tall, origin at ground centre."""
import sys, math, random
sys.path.insert(0, r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion\Scripts')
from ae_common import *
from mathutils import Vector, Matrix, Quaternion

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[0]
PREVIEW = args[1] if len(args) > 1 else None

reset()
coll = collection('AE_CH_YoungExplorer_CP03')
stage = collection('PREVIEW_Staging')
root = bpy.data.objects.new('AE_CH_YoungExplorer_CP03_ROOT', None)
root.empty_display_size = 0.35
coll.objects.link(root)

# ------------------------------------------------------------------ materials (reference sheet palette)
M = dict(
    hood=mat('AE_CH_Hood_Ivory', '#ECD6B6', 0.88, '#D2B18A', 0.55, 3.8),
    hood_in=mat('AE_CH_Hood_Inner_Shadow', '#5E4735', 0.95, '#463325', 0.45, 5.0),
    scarf=mat('AE_CH_Scarf_SandBeige', '#DEC09C', 0.90, '#C29D76', 0.55, 5.5),
    scarf_dark=mat('AE_CH_Scarf_Fold_Shade', '#B9946E', 0.92, '#9E7B57', 0.5, 6.0),
    coat=mat('AE_CH_Tunic_Cream', '#EAD0AC', 0.88, '#CFB088', 0.55, 4.2),
    panel=mat('AE_CH_Panel_Tan', '#CAA279', 0.88, '#B0875F', 0.5, 5.5),
    bluegray=mat('AE_CH_Inner_BlueGray', '#9EB1B6', 0.88, '#81949B', 0.5, 7.0),
    leather=mat('AE_CH_Leather_Brown', '#6E4636', 0.72, '#553428', 0.5, 8.0),
    leather_tan=mat('AE_CH_Leather_WarmTan', '#9A7250', 0.76, '#7D593C', 0.5, 7.0),
    pouch=mat('AE_CH_Pouch_Leather', '#7D544B', 0.76, '#62403A', 0.55, 6.5),
    pouch_patch=mat('AE_CH_Pouch_WeatheredPatch', '#9BA9A8', 0.88, '#7F8D8D', 0.5, 9.0),
    metal=mat('AE_CH_Metal_WarmGray', '#B5A896', 0.42, '#918576', 0.4, 10.0, metal=0.65),
    pink=mat('AE_CH_Marking_RosePink', '#DC5E6A', 0.82, '#C24B57', 0.35, 8.0),
    red=mat('AE_CH_Charm_Red', '#C43540', 0.50),
    green=mat('AE_CH_Ring_PaleGreen', '#BFD9B6', 0.48, '#9FBFA0', 0.35, 8.0),
    teal=mat('AE_CH_Accent_Teal', '#4B8985', 0.78, '#3B706D', 0.4, 8.0),
    plum=mat('AE_CH_Trousers_DeepPlum', '#513B58', 0.90, '#3D2B44', 0.5, 5.5),
    boot=mat('AE_CH_Boot_Brown', '#8E6343', 0.78, '#734E33', 0.55, 6.5),
    sole=mat('AE_CH_Boot_Sole', '#5A402E', 0.88, '#463122', 0.4, 8.0),
    face=mat('AE_CH_Face_Pale', '#DFC39D', 0.84, '#C8A982', 0.45, 7.0),
    glove=mat('AE_CH_Glove_Cream', '#EAD6B7', 0.85, '#D4BA96', 0.5, 8.0),
    eye_rim=mat('AE_CH_Eye_Rim', '#231814', 0.55),
    eye_white=mat('AE_CH_Eye_Ring', '#E8D6B9', 0.45),
    pupil=mat('AE_CH_Eye_Pupil', '#110C0A', 0.20),
    glint=mat('AE_CH_Eye_Glint', '#FFFFFF', 0.15, emit='#FFFFFF', emit_str=1.8),
    stitch=mat('AE_CH_Seam_Line', '#5A4131', 0.88),
)

PARTS = []


def part(name, mb, mods=(), extra_mats=(), recalc=True, sharp=None):
    ob = mb.build('AE_CH_' + name, coll, origin_ground=False, recalc=recalc, sharp_angle=sharp)
    for m in extra_mats:
        ob.data.materials.append(m)
    ob.parent = root
    for m in mods:
        if m[0] == 'SOLID':
            md = ob.modifiers.new('Solidify', 'SOLIDIFY')
            md.thickness = m[1]; md.offset = m[2]; md.use_even_offset = True
            if len(m) > 3:
                md.material_offset = m[3]; md.material_offset_rim = m[3]
        elif m[0] == 'SUB':
            md = ob.modifiers.new('Subdivision', 'SUBSURF'); md.levels = m[1]; md.render_levels = m[1]
        elif m[0] == 'BEV':
            md = ob.modifiers.new('Bevel', 'BEVEL')
            md.width = m[1]; md.segments = m[2]; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(38)
    PARTS.append(ob)
    return ob


def pl(table, x):
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return lerp(y0, y1, (x - x0) / (x1 - x0))
    return table[-1][1]


def wrap(a):
    return (a + math.pi) % TAU - math.pi


def orient(vf, origin, zaxis, roll_up=None):
    v, f = vf
    z = Vector(zaxis).normalized()
    if roll_up is not None:
        x = Vector(roll_up).cross(z).normalized(); y = z.cross(x)
        R = Matrix((x, y, z)).transposed()
    else:
        R = Vector((0, 0, 1)).rotation_difference(z).to_matrix()
    o = Vector(origin)
    return [R @ Vector(p) + o for p in v], f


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


def band(r_in, r_out, h, seg=24, bulge=0.004):
    prof = [(r_in, 0), (r_out, 0), (r_out + bulge, h * 0.5), (r_out, h), (r_in, h)]
    rings = []
    for r, z in prof:
        rings.append([(math.cos(TAU * j / seg) * r, math.sin(TAU * j / seg) * r, z) for j in range(seg)])
    return loft(rings + [rings[0]], True, False, False)


def flat_strip(p0, p1, w0, w1, n_out, th=0.008, rows=6, cols=4, bow=0.0):
    """Build a solid rectangular cloth strip/panel with thickness `th` between p0 (top) and p1 (bottom)."""
    p0 = Vector(p0); p1 = Vector(p1); n_out = Vector(n_out).normalized()
    d = (p1 - p0).normalized()
    side = n_out.cross(d).normalized()
    front, back = [], []
    for i in range(rows + 1):
        u = i / rows
        c = p0.lerp(p1, u) + n_out * (bow * math.sin(math.pi * u))
        w = lerp(w0, w1, u)
        rf, rb = [], []
        for j in range(cols + 1):
            v = (j / cols - 0.5) * w
            pt = c + side * v + n_out * (0.003 * math.cos((j / cols - 0.5) * math.pi))
            rf.append(pt + n_out * (th * 0.5))
            rb.append(pt - n_out * (th * 0.5))
        front.append(rf); back.append(rb)
    # Build closed solid around perimeter
    verts, faces = [], []
    R, C = rows + 1, cols + 1
    for r in front:
        verts.extend(r)
    for r in back:
        verts.extend(r)
    off = R * C
    for i in range(rows):
        for j in range(cols):
            a = i * C + j; b = a + 1; c = (i + 1) * C + j + 1; d0 = (i + 1) * C + j
            faces.append((a, b, c, d0))
            faces.append((off + d0, off + c, off + b, off + a))
    # perimeter stitching: top, bottom, left, right
    for j in range(cols):
        faces.append((off + j, off + j + 1, j + 1, j))
        b0 = rows * C + j
        faces.append((b0, b0 + 1, off + b0 + 1, off + b0))
    for i in range(rows):
        l0 = i * C; l1 = (i + 1) * C
        faces.append((off + l1, l1, l0, off + l0))
        r0 = i * C + cols; r1 = (i + 1) * C + cols
        faces.append((r0, r1, off + r1, off + r0))
    return verts, faces


# ------------------------------------------------------------------ COAT / TUNIC surface
# Slimmer A-line silhouette so baggy plum trousers are clearly visible below z ~ 0.35
COAT = [(0.30, 0.228), (0.36, 0.218), (0.44, 0.202), (0.52, 0.188), (0.60, 0.178),
        (0.68, 0.170), (0.75, 0.158), (0.79, 0.135)]
SX, SY = 1.08, 0.82


def coat_r(t, z):
    r = pl(COAT, z)
    w = smoothstep(0.66, 0.34, z)
    return r * (1 + 0.032 * w * math.sin(8 * t + 0.5) + 0.018 * w * math.cos(5 * t - 0.8))


def coat_n(t):
    return Vector((math.cos(t) / SX, math.sin(t) / SY, 0)).normalized()


def coat_pt(t, z, off=0.0):
    r = coat_r(t, z)
    return Vector((math.cos(t) * r * SX, math.sin(t) * r * SY, z)) + coat_n(t) * off


# Main cream coat body (z=0.35..0.79) with stepped rectangular hem panels
SEG = 64
zrows = [0.785, 0.755, 0.72, 0.68, 0.635, 0.585, 0.535, 0.485, 0.435, 0.39, 0.355]
rings = [[coat_pt(TAU * j / SEG, z) for j in range(SEG)] for z in zrows]
v, f = loft(rings, True, False, False)
part('Tunic_Coat', MB().add((v, f), M['coat'], True), [('SOLID', 0.011, -1.0), ('SUB', 1)], recalc=False)

# Crisp rectangular tattered hem panels & hanging strips (matching Reference Sheet Component Breakdown)
hem_mb = MB()
# Front-right main cream apron panels (viewer's left, x > 0): extends down to z=0.325 with clean square notches
for (t_deg, w_top, w_bot, z_top, z_bot, off, mat_use) in [
    (-112, 0.095, 0.105, 0.48, 0.325, 0.005, M['coat']),
    (-138, 0.075, 0.082, 0.48, 0.335, 0.004, M['coat']),
    (-162, 0.052, 0.044, 0.46, 0.255, 0.008, M['coat']),   # long outer right ribbon 1
    (-178, 0.042, 0.035, 0.45, 0.285, 0.006, M['coat']),   # outer right ribbon 2
    # Front-left asymmetric tan/sand panels (viewer's right, x < 0)
    (-76,  0.078, 0.085, 0.50, 0.340, 0.012, M['panel']),
    (-52,  0.082, 0.090, 0.50, 0.315, 0.015, M['panel']),
    (-28,  0.068, 0.074, 0.49, 0.300, 0.014, M['panel']),
    (-8,   0.042, 0.034, 0.46, 0.240, 0.012, M['panel']),  # long outer left ribbon 1
    (10,   0.038, 0.030, 0.46, 0.265, 0.010, M['panel']),  # outer left ribbon 2
    # Back tattered panels (y > 0)
    (38,   0.075, 0.082, 0.48, 0.330, 0.006, M['coat']),
    (66,   0.085, 0.092, 0.48, 0.315, 0.008, M['coat']),
    (95,   0.080, 0.086, 0.48, 0.340, 0.005, M['coat']),
    (122,  0.085, 0.090, 0.48, 0.320, 0.007, M['coat']),
    (148,  0.072, 0.078, 0.48, 0.335, 0.005, M['coat']),
]:
    t = math.radians(t_deg)
    p0 = coat_pt(t, z_top, off)
    p1 = coat_pt(t, z_bot, off + 0.012)
    hem_mb.add(flat_strip(p0, p1, w_top, w_bot, coat_n(t), th=0.009, rows=6, cols=4, bow=0.005), mat_use, True)
part('Tunic_Layered_Hem_Panels', hem_mb, [('BEV', 0.002, 1)], sharp=42)


def patch(t0, t1, ztop, zbot, cols, rows, off, ragged=0.0, seed=1, flare=0.0):
    r = random.Random(seed)
    jag = [r.uniform(-ragged, ragged) for _ in range(cols + 1)]
    rings = []
    for i in range(rows + 1):
        ring = []
        for j in range(cols + 1):
            t = lerp(t0, t1, j / cols)
            zt = ztop(t) if callable(ztop) else ztop
            zb = (zbot(t) if callable(zbot) else zbot) + jag[j] * (1 if j % 2 else -0.4)
            z = lerp(zt, zb, i / rows)
            ring.append(coat_pt(t, z, off + flare * i / rows))
        rings.append(ring)
    return loft(rings, closed=False)


# Upper-chest blue-gray inner garment + pleated front lapel under the diagonal strap
bg_mb = MB()
bg_mb.add(patch(-1.76, -1.05, 0.77, 0.50, 8, 8, 0.007, 0.012, 5, 0.006), M['bluegray'], True)
part('Inner_BlueGray_Layer', bg_mb, [('SOLID', 0.008, 0.0), ('SUB', 1)])

# Front-right cream lapel fold (clean broad surface carrying the two pink geometric markings)
lap_mb = MB()
lap_mb.add(patch(-2.45, -1.58, 0.76, 0.36, 10, 10, 0.008, 0.008, 9, 0.008), M['coat'], True)
part('Tunic_FrontRight_Lapel', lap_mb, [('SOLID', 0.009, 0.0), ('SUB', 1)])

# ------------------------------------------------------------------ straps, belt, buckles, shoulder pads
def strap(tz, w, th, off, closed=False):
    P = [coat_pt(t, z, off) for t, z in tz]
    N = [coat_n(t) for t, z in tz]
    n = len(P); rings = []
    for i in range(n):
        if closed:
            a, b = P[i - 1], P[(i + 1) % n]
        else:
            a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
        T = (b - a).normalized(); s = N[i].cross(T).normalized(); nn = N[i]
        rings.append([P[i] - s * w / 2 - nn * th / 2, P[i] + s * w / 2 - nn * th / 2,
                      P[i] + s * w / 2 + nn * th / 2, P[i] - s * w / 2 + nn * th / 2])
    if closed:
        rings.append(rings[0])
    return loft(rings, True, not closed, not closed)


def seg_path(t0, t1, z0, z1, n, skip_last=True):
    m = n - 1 if skip_last else n
    return [(lerp(t0, t1, i / (n - 1)), lerp(z0, z1, i / (n - 1))) for i in range(m)]


# Main diagonal baldric strap: right shoulder (t=-2.35, z=0.775) across front chest to left hip (t=-0.32, z=0.455) and up back
s1 = seg_path(-2.35, -0.32, 0.775, 0.455, 28) + seg_path(-0.32, -2.35 + TAU, 0.455, 0.775, 32)
# Secondary shoulder-to-chest support strap from left shoulder (t=-0.78, z=0.77) meeting main strap near chest
s2 = seg_path(-0.78, -1.52, 0.77, 0.61, 14, skip_last=False)
# Back cross-strap + waist belt (starts at front-center under the right cream apron and wraps around left hip & full back)
s_back = seg_path(-0.78, 0.32 - TAU, 0.77, 0.47, 22, skip_last=False)
belt = seg_path(-1.55, 2.75, 0.495, 0.495, 44, skip_last=False)

mb = MB()
mb.add(strap(s1, 0.048, 0.013, 0.020, True), M['leather'], True)
mb.add(strap(s2, 0.038, 0.011, 0.018, False), M['leather'], True)
mb.add(strap(s_back, 0.040, 0.011, 0.018, False), M['leather'], True)
mb.add(strap(belt, 0.044, 0.012, 0.016, False), M['leather'], True)


def on_coat_angled(vf, t, z, off, angle_rad=0.0):
    n = coat_n(t)
    up = Vector((0, 0, 1))
    side = up.cross(n).normalized()
    up_rot = up * math.cos(angle_rad) + side * math.sin(angle_rad)
    return orient(vf, coat_pt(t, z, off), n, up_rot)


# Segmented leather keepers/pads wrapping across the main diagonal chest strap
for (t_k, z_k) in [(-1.58, 0.625), (-1.28, 0.578), (-0.98, 0.532)]:
    mb.add(on_coat_angled(box((0.024, 0.056, 0.017), bevel=0.004, seg=2), t_k, z_k, 0.021, -0.68), M['leather'], True)
part('Leather_Straps_Belt', mb)


def frame_ring(w, h, wi, hi, th):
    def rect(a, b, z):
        return [Vector((-a, -b, z)), Vector((a, -b, z)), Vector((a, b, z)), Vector((-a, b, z))]
    rings = [rect(wi / 2, hi / 2, 0), rect(w / 2, h / 2, 0), rect(w / 2, h / 2, th), rect(wi / 2, hi / 2, th)]
    return loft(rings + [rings[0]], True, False, False)


mb = MB()
# Prominent angled chest buckle on main diagonal baldric strap (DETAILS: Strap & Buckle)
mb.add(on_coat_angled(frame_ring(0.072, 0.064, 0.042, 0.036, 0.012), -1.86, 0.672, 0.025, -0.68), M['metal'], True)
mb.add(on_coat_angled(box((0.008, 0.044, 0.010), bevel=0.002), -1.86, 0.672, 0.031, -0.68), M['metal'], True)
# Waist belt buckle (center-left)
mb.add(on_coat_angled(frame_ring(0.054, 0.052, 0.032, 0.030, 0.010), -1.48, 0.495, 0.022, 0.0), M['metal'], True)
mb.add(on_coat_angled(box((0.007, 0.034, 0.009), bevel=0.002), -1.48, 0.495, 0.027, 0.0), M['metal'], True)
part('Metal_Buckles', mb)

# ------------------------------------------------------------------ pouches (left hip satchel + back utility pouch)
def build_satchel():
    mb = MB()
    w, h, d = 0.145, 0.148, 0.072
    # Soft rounded satchel body
    mb.add(box((w, d, h), (0, 0, 0), bevel=0.022, seg=3, jit=0.002, seed=1), M['pouch'], True)
    # Weathered pale patch on front-left of satchel (visible in Young_Explorer_Reference.jpg & DETAILS: Pouch)
    mb.add(box((w * 0.42, 0.006, h * 0.36), (-w * 0.18, -d * 0.5 - 0.001, -h * 0.10), bevel=0.003), M['pouch_patch'], True)
    mb.add(box((w * 0.25, 0.006, h * 0.24), (w * 0.18, -d * 0.5 - 0.001, -h * 0.20), bevel=0.003), M['pouch_patch'], True)
    # Overhanging curved top flap with tan trim
    mb.add(box((w * 1.06, d * 1.08, 0.024), (0, 0, h * 0.46), bevel=0.008, seg=2), M['leather_tan'], True)
    mb.add(box((w * 1.04, 0.014, h * 0.52), (0, -d * 0.5 - 0.005, h * 0.18), bevel=0.006, seg=2), M['leather'], True)
    # Front closure strap & metal stud/buckle
    mb.add(box((0.026, 0.010, h * 0.44), (0, -d * 0.5 - 0.012, 0.02), bevel=0.003), M['leather_tan'], True)
    mb.add(frame_ring(0.036, 0.032, 0.020, 0.018, 0.008), M['metal'], True)
    # Move buckle ring to front of strap
    n_b = 16
    for i in range(len(mb.v) - n_b, len(mb.v)):
        v = mb.v[i]
        mb.v[i] = Vector((v.x, -d * 0.5 - 0.018 + v.z, -0.01 + v.y))
    # Side D-rings connecting to shoulder strap
    for sx in (-1, 1):
        mb.add(box((0.014, 0.028, 0.032), (sx * w * 0.52, 0, h * 0.32), bevel=0.003), M['metal'], True)
    t, z, off = -0.38, 0.425, 0.028
    n = coat_n(t)
    yaw = math.atan2(n.x, -n.y) - 0.15
    p = coat_pt(t, z, off + d / 2)
    R = Euler((0.08, -0.10, yaw), 'XYZ').to_matrix()
    mb.v = [R @ v + p for v in mb.v]
    return mb


def build_back_pouch():
    mb = MB()
    w, h, d = 0.105, 0.105, 0.052
    mb.add(box((w, d, h), (0, 0, 0), bevel=0.014, seg=2, jit=0.0015, seed=3), M['pouch'], True)
    mb.add(box((w * 1.04, 0.012, h * 0.48), (0, -d / 2 - 0.004, h * 0.20), bevel=0.004, seg=2), M['leather'], True)
    mb.add(box((0.020, 0.008, h * 0.36), (0, -d / 2 - 0.009, 0.0), bevel=0.002), M['leather_tan'], True)
    mb.add(uvs(0.008, 8, 6, loc=(0, -d / 2 - 0.013, -h * 0.08)), M['metal'], True)
    t, z, off = 0.72, 0.465, 0.020
    n = coat_n(t)
    yaw = math.atan2(n.x, -n.y)
    p = coat_pt(t, z, off + d / 2)
    R = Matrix.Rotation(yaw, 3, 'Z')
    mb.v = [R @ v + p for v in mb.v]
    return mb


part('Pouch_Satchel_Left', build_satchel(), [('SUB', 1)])
part('Pouch_Back', build_back_pouch(), [('SUB', 1)])

# ------------------------------------------------------------------ pink geometric symbols (DETAILS: Fabric Markings)
def poly_ring(corners, sub):
    out = []
    for a, b in zip(corners, corners[1:] + corners[:1]):
        for k in range(sub):
            out.append(Vector(a).lerp(Vector(b), k / sub))
    return out


def circ(n, r):
    return [Vector((math.cos(TAU * j / n) * r, math.sin(TAU * j / n) * r)) for j in range(n)]


def coat_shape(outer, inner, tc, zc, off, th=0.006):
    mp = lambda p, o: coat_pt(tc + p[0] / 0.195, zc + p[1], o)
    if inner is None:
        rings = [[mp((0, 0), off)], [mp(p, off) for p in outer], [mp(p, off + th) for p in outer], [mp((0, 0), off + th)]]
        return loft(rings, True, False, False)
    ib = [mp(p, off) for p in inner]; ob = [mp(p, off) for p in outer]
    ot = [mp(p, off + th) for p in outer]; it = [mp(p, off + th) for p in inner]
    return loft([ib, ob, ot, it, ib], True, False, False)


dia = lambda r: [(0, r), (-r, 0), (0, -r), (r, 0)]
mb = MB()
# Upper front-right rose-pink diamond marking (outer diamond frame + center diamond)
mb.add(coat_shape(poly_ring(dia(0.058), 4), poly_ring(dia(0.036), 4), -2.02, 0.568, 0.019, 0.006), M['pink'], True)
mb.add(coat_shape(poly_ring(dia(0.018), 4), None, -2.02, 0.568, 0.019, 0.006), M['pink'], True)
# Lower front-right rose-pink concentric circle marking (sits cleanly on front of the cream apron panel)
mb.add(coat_shape(circ(28, 0.044), circ(28, 0.024), -2.04, 0.422, 0.020, 0.006), M['pink'], True)
mb.add(coat_shape(circ(20, 0.014), None, -2.04, 0.422, 0.020, 0.006), M['pink'], True)
part('Pink_Geometric_Markings', mb)

# ------------------------------------------------------------------ red charm + pale green ring (DETAILS: Charm & Ring)
mb = MB()
# Red charm hanging just below the chest strap
cp = coat_pt(-1.55, 0.565, 0.036)
mb.add(tube([coat_pt(-1.55, 0.625, 0.028), cp + Vector((0, 0, 0.028))], 0.003, 6), M['leather'], True)
mb.add(orient(band(0.006, 0.010, 0.005, 14, 0.001), cp + Vector((0, 0, 0.024)), (0, -1, 0)), M['metal'], True)
# Hexagonal/talisman red charm body + bottom tab + center ivory dot
mb.add(box((0.026, 0.010, 0.036), cp, bevel=0.004, seg=2), M['red'], True)
mb.add(orient(lathe([(0, 0), (0.006, 0), (0.006, 0.004), (0, 0.004)], 12), cp + Vector((0, -0.005, 0.003)), (0, -1, 0)), M['coat'], True)
mb.add(box((0.014, 0.007, 0.022), cp + Vector((0, 0, -0.026)), bevel=0.002), M['red'], True)

# Pale green jade ring hanging lower on a cord against the inner tan flap
rp = coat_pt(-1.42, 0.435, 0.036)
mb.add(tube([coat_pt(-1.42, 0.535, 0.024), rp + Vector((0, 0, 0.022))], 0.003, 6), M['stitch'], True)
torus = tube([Vector((math.cos(TAU * i / 28) * 0.028, 0, math.sin(TAU * i / 28) * 0.028)) for i in range(28)],
             (0.011, 0.007), 12, closed_path=True)
mb.add((xf(torus[0], rp, (0, 0, 0.12)), torus[1]), M['green'], True)
# Knot loop at top of jade ring
mb.add(box((0.010, 0.012, 0.014), rp + Vector((0, 0, 0.026)), bevel=0.003), M['stitch'], True)
part('Charm_Red_And_Ring_Green', mb)

# ------------------------------------------------------------------ loose dark plum trousers + detailed chunky boots
mb = MB()
mb.add(uvs(1.0, 18, 10, loc=(0, 0.005, 0.39), scale=(0.155, 0.12, 0.10)), M['plum'], True)
for side in (-1, 1):
    path = resample([(side * 0.075, 0, 0.41), (side * 0.095, -0.005, 0.32),
                     (side * 0.102, -0.008, 0.255), (side * 0.100, -0.006, 0.205)], 11)
    # Baggy puff at z=0.25..0.33 with gathered horizontal folds above the boot cuff
    radii = [0.080, 0.088, 0.094, 0.096, 0.093, 0.097, 0.092, 0.095, 0.088, 0.078, 0.070]
    mb.add(tube(path, radii, 18, True,
                rfun=lambda a, b: 1 + 0.055 * math.sin(TAU * b * 4 + a * 8) * math.sin(math.pi * a)), M['plum'], True)
part('Trousers_Plum', mb, [('SUB', 1)])

# Detailed chunky brown boots with side teal panels, central brown bridge, lug sole, cuff & straps (DETAILS: Boot)
FOOT = [
    (0.070, 0.050, 0.032, 0.102),
    (0.048, 0.068, 0.030, 0.140),
    (0.015, 0.074, 0.030, 0.152),
    (-0.022, 0.077, 0.030, 0.138),
    (-0.060, 0.080, 0.030, 0.116),
    (-0.098, 0.078, 0.030, 0.102),
    (-0.132, 0.070, 0.032, 0.092),
    (-0.156, 0.052, 0.034, 0.080),
    (-0.168, 0.028, 0.038, 0.064),
]


def foot_ring(bx, by, y, hw, zb, zt, sx=1.0, sz=1.0, n=20):
    zc = (zb + zt) / 2; hh = (zt - zb) / 2
    return [Vector((bx + p.x * sx, by + y, zc + p.y * sz)) for p in superellipse(n, hw, hh, 3.2)]


for side, tag in ((1, 'L'), (-1, 'R')):
    bx, by = side * 0.102, -0.005
    shell = MB()
    # Main brown leather foot & ankle upper
    shell.add(loft([foot_ring(bx, by, *sec) for sec in FOOT]), M['boot'], True)
    # Brown central toe cap & bridge ridge (so the center of the toe is brown leather while sides are teal!)
    shell.add(box((0.068, 0.115, 0.056), (bx, by - 0.108, 0.076), rot=(math.radians(16), 0, 0), bevel=0.014, seg=2), M['boot'], True)
    # Shaft + split flared cuff wrap at top of boot (z=0.08..0.225)
    sh = lathe([(0.068, 0.075), (0.072, 0.125), (0.076, 0.175), (0.082, 0.215)], 20)
    shell.add((xf(sh[0], (bx, by, 0)), sh[1]), M['boot'], True)
    # Thick split top cuff + raised front tongue
    cuff = band(0.072, 0.092, 0.044, 20, 0.005)
    shell.add((xf(cuff[0], (bx, by, 0.184)), cuff[1]), M['leather_tan'], True)
    shell.add(box((0.064, 0.022, 0.065), (bx, by - 0.076, 0.195), rot=(math.radians(-10), 0, 0), bevel=0.006, seg=2), M['boot'], True)
    part('Boot_%s_Shell' % tag, shell, [('SUB', 1)])

    # Chunky stepped sole + front toe bumper
    sole = MB()
    fp = lambda s, z: [Vector((bx + p.x * s, by - 0.048 + p.y * s, z)) for p in superellipse(24, 0.086, 0.132, 2.8)]
    sole.add(loft([fp(0.95, 0.0), fp(1.02, 0.010), fp(1.02, 0.032), fp(0.97, 0.040)]), M['sole'], True)
    # Front raised sole bumper lip
    sole.add(box((0.092, 0.034, 0.038), (bx, by - 0.162, 0.024), bevel=0.008, seg=2), M['sole'], True)
    part('Boot_%s_Sole' % tag, sole, [('SUB', 1)])

    # Teal side panels on inner & outer flanks of forefoot and heel (DETAILS: Boot)
    acc = MB()
    for s_flank in (-1, 1):
        acc.add(box((0.026, 0.092, 0.054), (bx + s_flank * 0.064, by - 0.082, 0.068),
                    rot=(math.radians(14), math.radians(s_flank * -12), math.radians(s_flank * 6)), bevel=0.008, seg=2), M['teal'], True)
    # Heel teal counter accent
    acc.add(loft([foot_ring(bx, by, *sec, sx=1.04, sz=1.02) for sec in FOOT if sec[0] >= 0.015]), M['teal'], True)
    part('Boot_%s_TealAccents' % tag, acc, [('SUB', 1)])

    # Two wide flat leather straps + chunky lateral buckles
    st = MB()
    for z_st, r_st in ((0.125, 0.081), (0.172, 0.085)):
        b_v, b_f = band(r_st - 0.010, r_st + 0.006, 0.026, 22, 0.003)
        st.add((xf(b_v, (bx, by, z_st - 0.013)), b_f), M['leather'], True)
        st.add(box((0.016, 0.036, 0.032), (bx + side * (r_st + 0.006), by - 0.01, z_st), bevel=0.003), M['metal'], True)
    part('Boot_%s_StrapsBuckles' % tag, st)

# ------------------------------------------------------------------ wide cream sleeves, shoulder pads, notched cuffs, hands
for side, tag in ((1, 'L'), (-1, 'R')):
    ctrl = [(side * 0.135, 0.0, 0.755), (side * 0.225, -0.006, 0.695), (side * 0.305, -0.012, 0.615),
            (side * 0.365, -0.016, 0.545), (side * 0.395, -0.018, 0.505)]
    path = resample(ctrl, 13)
    radii = [lerp(0.084, 0.118, (i / 12) ** 1.35) for i in range(13)]
    sv = tube(path, radii, 22, cap=False,
              rfun=lambda a, b: 1 + 0.055 * math.sin(TAU * b * 5 + a * 6) * (0.3 + 0.7 * a))
    part('Sleeve_%s' % tag, MB().add(sv, M['coat'], True), [('SOLID', 0.014, -1.0), ('SUB', 1)], recalc=False)

    d = (path[-1] - path[-3]).normalized()
    lm = MB()
    # Rolled leather wrist cuff + notched crenellations (DETAILS: Sleeve Cuff)
    cuff_pos = path[-1] - d * 0.042
    lm.add(orient(band(0.104, 0.128, 0.048, 24, 0.006), cuff_pos, d), M['leather_tan'], True)
    for k_tab in range(6):
        ang = TAU * k_tab / 6 + 0.3
        off_t = Vector((math.cos(ang) * 0.118, math.sin(ang) * 0.118, -0.008))
        tab_vf = orient(box((0.028, 0.018, 0.024), off_t, rot=(0, 0, ang), bevel=0.003), cuff_pos, d)
        lm.add(tab_vf, M['leather_tan'], True)
    # Shoulder leather harness pad + tabs at upper arm
    d1 = (path[4] - path[1]).normalized()
    lm.add(orient(band(0.088, 0.106, 0.042, 24, 0.005), path[2], d1), M['leather'], True)
    lm.add(orient(box((0.045, 0.022, 0.055), (0, -0.098, 0.0), bevel=0.004), path[2], d1), M['leather'], True)
    part('Sleeve_%s_LeatherBands' % tag, lm)

    # Stylized hand with cream glove wrap, brown back-patch, 4 fingers + thumb (DETAILS: Sleeve Cuff)
    W = path[-1] - d * 0.015
    Zl = -d; Xl = Vector((side, 0, 0)); Xl = (Xl - Zl * Xl.dot(Zl)).normalized(); Yl = Zl.cross(Xl)
    R = Matrix((Xl, Yl, Zl)).transposed()
    hm = MB()
    hm.add(uvs(1.0, 14, 10, loc=(0, 0, -0.036), scale=(0.024, 0.040, 0.042)), M['glove'], True)
    hm.add(box((0.014, 0.042, 0.042), (-0.018, 0, -0.034), bevel=0.004), M['leather'], True)
    for yy, ln, spread in ((-0.027, 0.045, -0.22), (-0.009, 0.052, -0.06), (0.009, 0.050, 0.08), (0.025, 0.042, 0.20)):
        y = yy * -side
        pts = [(0.0, y, -0.066), (-0.006, y + spread * 0.018 * -side, -0.066 - ln * 0.55), (-0.014, y + spread * 0.032 * -side, -0.066 - ln)]
        hm.add(tube(resample(pts, 5), [0.011, 0.0105, 0.010, 0.0092, 0.008], 8, True), M['glove'], True)
    ty = 0.036 * -side
    hm.add(tube(resample([(-0.004, ty * 0.55, -0.028), (-0.012, ty, -0.048), (-0.020, ty * 1.12, -0.074)], 5),
                [0.0125, 0.012, 0.011, 0.010, 0.009], 8, True), M['glove'], True)
    hm.v = [R @ v + W for v in hm.v]
    part('Hand_%s' % tag, hm, [('SUB', 1)])

# Subtle weathered patch markings on upper sleeves
sm = MB()
for side in (-1, 1):
    p_s = Vector((side * 0.285, -0.095, 0.625))
    sm.add(orient(box((0.032, 0.018, 0.006), bevel=0.002), p_s, (side * 0.4, -0.9, 0.25)), M['panel'], True)
part('Sleeve_Markings', sm)

# ------------------------------------------------------------------ recessed face, large circular eyes, subtle cheek seams
FC = Vector((0, 0.018, 0.960)); FA, FB, FZ = 0.162, 0.148, 0.145
part('Face_Head', MB().add(uvs(1.0, 28, 18, loc=FC, scale=(FA, FB, FZ)), M['face'], True), [('SUB', 1)])


def face_pt(x, z, off=0.0):
    dx = x / FA; dz = (z - FC.z) / FZ
    y = FC.y - FB * math.sqrt(max(0.02, 1 - dx * dx - dz * dz))
    p = Vector((x, y, z))
    n = Vector((x / FA ** 2, (y - FC.y) / FB ** 2, (z - FC.z) / FZ ** 2)).normalized()
    return p + n * off, n


em = MB()
for side in (-1, 1):
    p, n = face_pt(side * 0.066, 0.955, -0.003)
    # Dark outer socket rim
    em.add(orient(lathe([(0, -0.006), (0.045, -0.006), (0.048, 0.003), (0.043, 0.009), (0, 0.0095)], 28), p, n, (0, 0, 1)), M['eye_rim'], True)
    # Warm ivory iris/sclera ring
    em.add(orient(lathe([(0, 0.006), (0.036, 0.006), (0.0355, 0.011), (0.022, 0.0145), (0, 0.015)], 28), p, n, (0, 0, 1)), M['eye_white'], True)
    # Deep black large pupil
    em.add(orient(lathe([(0, 0.013), (0.023, 0.013), (0.0225, 0.0175), (0.012, 0.020), (0, 0.0205)], 24), p, n, (0, 0, 1)), M['pupil'], True)
    # Crisp white circular highlight glint in upper-left of each eye
    em.add(orient(uvs(0.0062, 10, 8, loc=(-0.008, 0.009, 0.0205)), p, n, (0, 0, 1)), M['glint'], True)
part('Eyes', em)

# Subtle carved face seam lines around cheeks/eyes (matching Young_Explorer_Reference.jpg)
st = MB()
for side in (-1, 1):
    # Outer cheek contour seam curving outside each eye down to the scarf
    seam_outer = [face_pt(side * (0.105 + 0.018 * math.sin(math.pi * i / 10)), lerp(1.005, 0.895, i / 10), 0.001)[0] for i in range(11)]
    st.add(tube(seam_outer, 0.0022, 6), M['stitch'], True)
    # Inner under-eye contour seam
    seam_inner = [face_pt(side * lerp(0.032, 0.095, i / 8), 0.915 - 0.012 * math.sin(math.pi * i / 8), 0.001)[0] for i in range(9)]
    st.add(tube(seam_inner, 0.0020, 6), M['stitch'], True)
part('Face_Seams', st)

# ------------------------------------------------------------------ SCARF: thick irregular overlapping folds (DETAILS: Hood & Scarf)
sc = MB()
# 1. Broad lower collar wrap resting on shoulders (z=0.755..0.815)
pts_base = []
for i in range(40):
    t = TAU * i / 40
    wob = 1 + 0.04 * math.sin(3 * t + 0.4)
    pts_base.append(Vector((math.cos(t) * 0.215 * wob, math.sin(t) * 0.195 * wob, 0.772 + 0.014 * math.sin(2 * t))))
sc.add(tube(pts_base, (0.056, 0.042), 14, closed_path=True), M['scarf'], True)

# 2. Diagonal fold sweeping from right-lower (z=0.79) up-left across front to left-upper (z=0.865)
pts_diag1 = []
for i in range(40):
    t = TAU * i / 40
    # At front (t ~ -pi/2), tilts diagonally from right to left
    front_w = math.exp(-((wrap(t + math.pi / 2)) / 1.1) ** 2)
    dx = math.cos(t)
    z = 0.822 - 0.028 * dx * front_w + 0.015 * (-math.sin(t))
    r_mod = 1 + 0.05 * front_w * (0.3 - dx * 0.4)
    pts_diag1.append(Vector((math.cos(t) * 0.205 * r_mod, math.sin(t) * 0.188 * r_mod - 0.010 * front_w, z)))
sc.add(tube(pts_diag1, (0.052, 0.038), 14, closed_path=True,
            rfun=lambda a, b: 1 + 0.14 * math.sin(TAU * a * 3 + 1.2)), M['scarf'], True)

# 3. Counter-diagonal upper-front wrap sweeping across lower face / nose bridge (z=0.84..0.885), arched in center!
pts_top = []
for i in range(40):
    t = TAU * i / 40
    front_w = math.exp(-((wrap(t + math.pi / 2)) / 0.95) ** 2)
    dx = math.cos(t)
    # Arch highest slightly right-of-center at the front nose bridge (z=0.885), dipping at sides under hood cheeks
    z = 0.845 + 0.038 * front_w * math.cos((wrap(t + math.pi / 2) - 0.12) * 1.1) + 0.016 * dx * front_w
    pts_top.append(Vector((math.cos(t) * 0.188, math.sin(t) * 0.172 - 0.022 * front_w, z)))
sc.add(tube(pts_top, (0.048, 0.036), 14, closed_path=True,
            rfun=lambda a, b: 1 + 0.12 * math.cos(TAU * a * 2 + 0.5)), M['scarf'], True)

# 4. Lower-front tucked triangular fold under the diagonal wrap (creates the characteristic dark fold pocket!)
fold_front = resample([
    (0.14, -0.145, 0.805), (0.05, -0.195, 0.785), (-0.04, -0.202, 0.790), (-0.14, -0.155, 0.825)
], 12)
sc.add(tube(fold_front, [(0.032, 0.022) if 1 < i < 10 else (0.020, 0.015) for i in range(12)], 10, True), M['scarf_dark'], True)
part('Scarf_Layers', sc, [('SUB', 1)])

# ------------------------------------------------------------------ HOOD: oversized pointed cowl with inverted-V opening
# Look at Young_Explorer_Reference.jpg & Reference Sheet:
# - Inverted-V / high-arched brow opening (top apex at z=1.045, sweeping down and wide to z=0.855 at |x|=0.24)
# - Wide soft bell flare at cheek/jaw level (z=0.82..0.93, rx up to 0.275), tapering to a pointed peak at z=1.30!
HR = [
    (0.775, 0.228),
    (0.815, 0.262),
    (0.865, 0.276),
    (0.920, 0.272),
    (0.975, 0.256),
    (1.030, 0.232),
    (1.085, 0.200),
    (1.135, 0.162),
    (1.180, 0.122),
    (1.220, 0.082),
    (1.255, 0.046),
    (1.282, 0.018),
    (1.300, 0.000),
]

Z_OPEN_BOT = 0.835
Z_OPEN_TOP = 1.048


def phi_open(z):
    """Half-angle of the front hood opening at height z.
    Forms a wide inverted-V arch: wide at z=0.86..0.91, narrowing linearly to a pointed brow apex at z=1.048."""
    if z <= Z_OPEN_BOT or z >= Z_OPEN_TOP:
        return 0.0
    u = (z - Z_OPEN_BOT) / (Z_OPEN_TOP - Z_OPEN_BOT)  # 0 at bottom, 1 at top brow apex
    if u < 0.16:
        # Smoothly round the bottom cheek corners into the scarf
        s = math.sin((u / 0.16) * (math.pi / 2))
        return 0.98 * s
    else:
        # Inverted-V slope from wide cheek (u=0.16 -> phi=0.98) up to pointed brow apex (u=1.0 -> phi=0.0)
        t = (u - 0.16) / 0.84
        return 0.98 * ((1.0 - t) ** 0.78)


def hood_pt(phi, z):
    """phi=0 is front center (-Y), phi=pi is back center (+Y)."""
    t = phi - math.pi / 2
    r = pl(HR, z)
    # Soft organic cloth folds around lower hood
    wb = smoothstep(1.02, 0.78, z)
    r *= 1 + 0.032 * wb * math.sin(6 * t + 0.8) + 0.018 * math.cos(3 * t + 5 * z)
    # Gentle flare near the opening rim so the cowl frames the face generously
    po = phi_open(z)
    ang_dist = abs(wrap(phi)) - po
    rim_k = math.exp(-max(0.0, ang_dist / 0.42) ** 2) * smoothstep(0.79, 0.85, z) * smoothstep(1.09, 1.01, z)
    r += 0.022 * rim_k
    # Width vs depth aspect + forward visor projection at the upper brow
    x = math.cos(t) * r * 1.04
    y = math.sin(t) * r * 0.95
    # Project the front brow forward (-Y) so side profile has the overhanging visor peak
    front_k = max(0.0, -math.sin(t))
    visor = smoothstep(0.84, 1.03, z) * smoothstep(1.24, 1.04, z)
    y -= 0.048 * front_k * visor
    # Subtle backward & slight right-ward lean of the pointed tip (matching Young_Explorer_Reference.jpg & side view)
    lean = smoothstep(1.02, 1.30, z)
    y += 0.065 * (lean ** 1.5)
    x -= 0.012 * (lean ** 1.8)
    # Soft horizontal fold bulge at z ~ 1.17
    bulge = math.exp(-((z - 1.165) / 0.055) ** 2)
    x *= 1 + 0.06 * bulge
    y -= 0.012 * bulge * front_k
    zz = z + (0.012 * math.sin(4 * t + 0.5) if z < 0.81 else 0.0)
    return Vector((x, y, zz))


zs = ([0.775, 0.795, 0.815]
      + [lerp(Z_OPEN_BOT, Z_OPEN_TOP, i / 20) for i in range(21)]
      + [1.068, 1.092, 1.120, 1.150, 1.180, 1.210, 1.238, 1.262, 1.282, 1.294])
NC = 52
rings = []
for z in zs:
    po = phi_open(z)
    rings.append([hood_pt(lerp(po, TAU - po, j / NC), z) for j in range(NC + 1)])
rings.append([hood_pt(math.pi, 1.300)])
hv, hf = loft(rings, closed=False)
part('Hood_Shell', MB().add((hv, hf), M['hood'], True), [('SOLID', 0.018, -1.0, 1), ('SUB', 1)], extra_mats=[M['hood_in']], recalc=False)

# Open arch rolled hem along the hood opening (tucks cleanly into the scarf at both lower corners)
open_zs = [lerp(Z_OPEN_BOT + 0.004, Z_OPEN_TOP - 0.003, i / 18) for i in range(19)]
left_edge = [hood_pt(phi_open(z) + 0.012, z) for z in open_zs]
right_edge = [hood_pt(TAU - phi_open(z) - 0.012, z) for z in open_zs]
top_apex = [hood_pt(0.0, Z_OPEN_TOP - 0.001)]
arch_pts = resample(left_edge + top_apex + list(reversed(right_edge)), 39)
arch_pts = [p + Vector((0, 0.005, 0)) for p in arch_pts]
arch_radii = [0.014 * (0.55 + 0.45 * math.sin(math.pi * i / (len(arch_pts) - 1))) for i in range(len(arch_pts))]
rim = tube(arch_pts, arch_radii, 10, cap=True, closed_path=False)
part('Hood_Rim_Fold', MB().add(rim, M['hood'], True), [('SUB', 1)])

# Soft sculpted fabric crease ridges on the hood cheeks & upper crown
fm = MB()
for side in (-1, 1):
    for (z0, z1, dphi0, dphi1, rr) in (
        (1.06, 0.89, 0.14, 0.28, 0.010),
        (0.96, 0.82, 0.26, 0.44, 0.011),
    ):
        pts = []
        for i in range(9):
            u = i / 8
            z = lerp(z0, z1, u)
            ph = phi_open(z) + lerp(dphi0, dphi1, u)
            phi = ph if side > 0 else TAU - ph
            pts.append(hood_pt(phi, z))
        rr_list = [rr * math.sin(math.pi * (i + 0.4) / 8.8) for i in range(9)]
        fm.add(tube(pts, rr_list, 8, True), M['hood'], True)
part('Hood_Crease_Folds', fm, [('SUB', 1)])

# ------------------------------------------------------------------ staging (not part of asset)
setup_render((1000, 1200), 64, '#1C1F26', 0.65)
ground(8, '#282C33', 0.0, stage)
light('PREVIEW_Key', 'AREA', (-2.1, -2.6, 2.9), (0, 0, 0), 920, '#FFE9D2', 2.6, stage)
light('PREVIEW_Fill', 'AREA', (2.6, -1.9, 1.5), (0, 0, 0), 340, '#D4E4FF', 3.2, stage)
light('PREVIEW_Rim', 'AREA', (0.7, 2.8, 2.6), (0, 0, 0), 680, '#FFDAB3', 2.2, stage)
for o in stage.objects:
    if o.type == 'LIGHT':
        look_at(o, (0, 0, 0.70))
meshes = [o for o in coll.objects if o.type == 'MESH']
views = {
    '01_Front': (0, -1, 0.06),
    '02_Back': (0, 1, 0.06),
    '03_Left': (1, 0, 0.06),
    '04_Right': (-1, 0, 0.06),
    '05_ThreeQuarter': (-0.75, -1, 0.14),
    '06_ReferenceAngle': (-0.12, -1, 0.22),
    '07_RearThreeQuarter': (0.75, 1, 0.14),
}
for name, d in views.items():
    cam = camera('CAM_' + name, 70, stage)
    frame(cam, meshes, d, 0.88)
bpy.context.scene.camera = bpy.data.objects['CAM_01_Front']
save_new(OUT)
print('CP03_CHAR_SAVED', OUT, len(PARTS))
if PREVIEW:
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = 600, 720
    for nm in ('01_Front', '05_ThreeQuarter', '03_Left', '02_Back'):
        render_to(Path(PREVIEW) / (nm + '.png'), bpy.data.objects['CAM_' + nm])
    print('CP03_CHAR_PREVIEW_DONE')
