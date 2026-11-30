"""AETHER CP04 shared Blender creature toolkit: procedural organic mesh builders, stylized URP-compatible
materials (with optional LayerWeight rim glow / translucency), turnaround staging, and fresh-process validation.
Pure bpy/bmesh/mathutils - no external packages."""
import bpy, bmesh, math, random, json, hashlib
from mathutils import Vector, Matrix, Euler, noise
from pathlib import Path

ROOT = Path(r'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures')
TAU = math.tau


# ----------------------------------------------------------------------------- colour / materials
def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0])


def _sock(node, name, typ=None, out=False):
    for s in (node.outputs if out else node.inputs):
        if s.name == name and (typ is None or s.type == typ):
            return s
    raise KeyError(name)


def mat(name, hexcol, rough=0.82, hex2=None, var=0.35, scale=5.0, metal=0.0,
        emit=None, emit_str=0.0, detail=3.0, alpha=1.0, rim_col=None, rim_str=0.0, rim_blend=0.45):
    """Stylized Principled material with subtle procedural variation and optional Fresnel rim luminescence."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    if hasattr(m, 'use_nodes'):
        try:
            m.use_nodes = True
        except Exception:
            pass
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (700, 0)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.location = (350, 0)
    nt.links.new(_sock(b, 'BSDF', out=True), _sock(out, 'Surface'))
    c1 = lin(hexcol)
    _sock(b, 'Roughness').default_value = rough
    _sock(b, 'Metallic').default_value = metal
    if alpha < 1.0:
        try:
            _sock(b, 'Alpha').default_value = alpha
            if hasattr(m, 'surface_render_method'):
                m.surface_render_method = 'BLENDED'
            elif hasattr(m, 'blend_method'):
                m.blend_method = 'BLEND'
        except Exception:
            pass
    if hex2:
        tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-750, 100)
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.location = (-550, 100)
        _sock(nz, 'Scale').default_value = scale
        _sock(nz, 'Detail').default_value = detail
        nt.links.new(_sock(tc, 'Object', out=True), _sock(nz, 'Vector'))
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.location = (-350, 100)
        _sock(mr, 'From Min').default_value = 0.5 - var * 0.5
        _sock(mr, 'From Max').default_value = 0.5 + var * 0.5
        nt.links.new(nz.outputs[0], _sock(mr, 'Value'))
        mx = nt.nodes.new('ShaderNodeMix'); mx.location = (-50, 100)
        mx.data_type = 'RGBA'
        _sock(mx, 'A', 'RGBA').default_value = c1
        _sock(mx, 'B', 'RGBA').default_value = lin(hex2)
        nt.links.new(_sock(mr, 'Result', out=True), _sock(mx, 'Factor', 'VALUE'))
        nt.links.new(_sock(mx, 'Result', 'RGBA', out=True), _sock(b, 'Base Color'))
    else:
        _sock(b, 'Base Color').default_value = c1

    if rim_col and rim_str > 0.0:
        lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.location = (-350, -220)
        _sock(lw, 'Blend').default_value = rim_blend
        em_mix = nt.nodes.new('ShaderNodeMix'); em_mix.location = (0, -220)
        em_mix.data_type = 'RGBA'
        base_em = lin(emit) if emit else (0.0, 0.0, 0.0, 1.0)
        _sock(em_mix, 'A', 'RGBA').default_value = base_em
        _sock(em_mix, 'B', 'RGBA').default_value = lin(rim_col)
        nt.links.new(_sock(lw, 'Facing', out=True), _sock(em_mix, 'Factor', 'VALUE'))
        nt.links.new(_sock(em_mix, 'Result', 'RGBA', out=True), _sock(b, 'Emission Color'))
        _sock(b, 'Emission Strength').default_value = max(emit_str, rim_str)
    elif emit:
        _sock(b, 'Emission Color').default_value = lin(emit)
        _sock(b, 'Emission Strength').default_value = emit_str

    m.diffuse_color = (c1[0], c1[1], c1[2], alpha)
    m.roughness = rough
    return m


# ----------------------------------------------------------------------------- math & vector helpers
def V(*a):
    return Vector(a[0]) if len(a) == 1 else Vector(a)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def pl(table, x):
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return lerp(y0, y1, (x - x0) / max(x1 - x0, 1e-9))
    return table[-1][1]


def wrap(a):
    return (a + math.pi) % TAU - math.pi


def xf(verts, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), pivot=(0, 0, 0)):
    if not hasattr(scale, '__len__'):
        scale = (scale, scale, scale)
    R = Euler(rot, 'XYZ').to_matrix()
    p = Vector(pivot); L = Vector(loc)
    out = []
    for v in verts:
        q = Vector(v) - p
        q = Vector((q.x * scale[0], q.y * scale[1], q.z * scale[2]))
        out.append(R @ q + p + L)
    return out


def mirror_x(vf):
    """Mirror a (verts, faces) tuple across X=0 and flip face winding so normals stay outward."""
    verts, faces = vf
    mv = [Vector((-v.x, v.y, v.z)) for v in verts]
    mf = [tuple(reversed(f)) for f in faces]
    return mv, mf


def jitter(verts, amt=0.02, scale=1.5, seed=0, axes=(1, 1, 1)):
    off = Vector((seed * 13.7, seed * 7.1, seed * 3.3))
    out = []
    for v in verts:
        v = Vector(v)
        n = noise.noise_vector(v * scale + off)
        out.append(v + Vector((n.x * amt * axes[0], n.y * amt * axes[1], n.z * amt * axes[2])))
    return out


# ----------------------------------------------------------------------------- mesh generators -> (verts, faces)
def loft(rings, closed=True, cap0=True, cap1=True):
    """Bridge rings (lists of points). A ring of length 1 is a pole (fan)."""
    verts, faces, idx = [], [], []
    for r in rings:
        idx.append(list(range(len(verts), len(verts) + len(r))))
        verts.extend(Vector(p) for p in r)
    for a, b in zip(idx[:-1], idx[1:]):
        if len(a) == 1 and len(b) > 1:
            n = len(b)
            for j in range(n if closed else n - 1):
                faces.append((a[0], b[(j + 1) % n], b[j]))
        elif len(b) == 1 and len(a) > 1:
            n = len(a)
            for j in range(n if closed else n - 1):
                faces.append((a[j], a[(j + 1) % n], b[0]))
        else:
            n = len(a)
            for j in range(n if closed else n - 1):
                faces.append((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    if closed:
        if cap0 and len(idx[0]) > 2:
            faces.append(tuple(reversed(idx[0])))
        if cap1 and len(idx[-1]) > 2:
            faces.append(tuple(idx[-1]))
    return verts, faces


def lathe(profile, seg=12, rfun=None, sx=1.0, sy=1.0, cap0=True, cap1=True, phase=0.0):
    """profile: [(r, z)] bottom->top. r==0 creates a pole. rfun(theta, z, r)->r."""
    rings = []
    for r, z in profile:
        if r <= 1e-6:
            rings.append([(0, 0, z)])
            continue
        ring = []
        for j in range(seg):
            t = TAU * j / seg + phase
            rr = rfun(t, z, r) if rfun else r
            ring.append((math.cos(t) * rr * sx, math.sin(t) * rr * sy, z))
        rings.append(ring)
    return loft(rings, True, cap0, cap1)


def frames(path):
    """Parallel-transport frames along a polyline -> list of (tangent, normal, binormal)."""
    P = [Vector(p) for p in path]
    T = []
    for i in range(len(P)):
        a = P[max(i - 1, 0)]; b = P[min(i + 1, len(P) - 1)]
        t = (b - a)
        T.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N = [T[0].cross(ref).normalized()]
    for i in range(1, len(P)):
        q = T[i - 1].rotation_difference(T[i])
        n = q @ N[-1]
        n = (n - T[i] * n.dot(T[i])).normalized()
        N.append(n)
    return [(T[i], N[i], T[i].cross(N[i]).normalized()) for i in range(len(P))]


def tube(path, radii, seg=8, cap=True, closed_path=False, prof=None, twist=0.0, rfun=None):
    """Sweep along path. radii: float | (rx, ry) | list of float | list of (rx, ry). prof: 2D unit profile."""
    P = [Vector(p) for p in path]
    if closed_path:
        P2 = P + [P[0]]
        F = frames([P[-1]] + P2 + [P[1]])[1:-1]
    else:
        F = frames(P)
    if prof is None:
        prof = [(math.cos(TAU * j / seg), math.sin(TAU * j / seg)) for j in range(seg)]
    rings = []
    n = len(P)
    is_seq = isinstance(radii, list) or (isinstance(radii, tuple) and not (len(radii) == 2 and isinstance(radii[0], (int, float)) and n != 2))
    for i in range(n):
        r = radii[i] if is_seq else radii
        rx, ry = (r if isinstance(r, (list, tuple)) else (r, r))
        T, N, B = F[i]
        a = twist * i / max(n - 1, 1)
        ca, sa = math.cos(a), math.sin(a)
        ring = []
        for j, (u, v) in enumerate(prof):
            uu, vv = u * ca - v * sa, u * sa + v * ca
            k = rfun(i / max(n - 1, 1), j / len(prof)) if rfun else 1.0
            ring.append(P[i] + N * (uu * rx * k) + B * (vv * ry * k))
        rings.append(ring)
    if closed_path:
        verts, faces = loft(rings + [rings[0]], True, False, False)
        m = len(prof); nr = len(rings)
        verts = verts[:nr * m]
        faces = [tuple(i % (nr * m) for i in f) for f in faces]
        return verts, faces
    return loft(rings, True, cap, cap)


def bm_lists(bm):
    bm.verts.ensure_lookup_table()
    v = [x.co.copy() for x in bm.verts]
    f = [tuple(x.index for x in face.verts) for face in bm.faces]
    bm.free()
    return v, f


def ico(radius=1.0, subdiv=1, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), jit=0.0, jscale=1.5, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    v, f = bm_lists(bm)
    if jit:
        v = jitter(v, jit, jscale, seed)
    return xf(v, loc, rot, scale), f


def uvs(radius=1.0, seg=12, rings=8, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), jit=0.0, seed=0, jscale=1.5):
    prof = []
    for i in range(rings + 1):
        a = -math.pi / 2 + math.pi * i / rings
        prof.append((math.cos(a) * radius if 0 < i < rings else 0.0, math.sin(a) * radius))
    v, f = lathe(prof, seg)
    if jit:
        v = jitter(v, jit, jscale, seed)
    return xf(v, loc, rot, scale), f


def box(size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, seg=1, jit=0.0, seed=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bevel, segments=seg, affect='EDGES', profile=0.5)
    v, f = bm_lists(bm)
    if jit:
        v = jitter(v, jit, 3.0, seed)
    return xf(v, loc, rot), f


def superellipse(n, rx, ry, p=4.0, z=0.0):
    out = []
    for j in range(n):
        t = TAU * j / n
        c, s = math.cos(t), math.sin(t)
        out.append(Vector((math.copysign(abs(c) ** (2 / p), c) * rx, math.copysign(abs(s) ** (2 / p), s) * ry, z)))
    return out


def band(r_in, r_out, h, seg=24, bulge=0.004):
    prof = [(r_in, 0), (r_out, 0), (r_out + bulge, h * 0.5), (r_out, h), (r_in, h)]
    rings = []
    for r, z in prof:
        rings.append([(math.cos(TAU * j / seg) * r, math.sin(TAU * j / seg) * r, z) for j in range(seg)])
    return loft(rings + [rings[0]], True, False, False)


def resample(pts, n, smooth_iters=2):
    P = [Vector(p) for p in pts]
    L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    out = []
    for i in range(n):
        s = L[-1] * i / max(n - 1, 1)
        k = 0
        while k < len(L) - 2 and L[k + 1] < s:
            k += 1
        t = (s - L[k]) / max(L[k + 1] - L[k], 1e-9)
        out.append(P[k].lerp(P[k + 1], t))
    for _ in range(smooth_iters):
        if n > 2:
            out = [out[0]] + [(out[i - 1] + out[i] * 2 + out[i + 1]) / 4 for i in range(1, n - 1)] + [out[-1]]
    return out


def orient(vf, origin, zaxis, roll_up=None):
    v, f = vf
    z = Vector(zaxis).normalized()
    if roll_up is not None:
        x = Vector(roll_up).cross(z)
        if x.length < 1e-6:
            x = Vector((1, 0, 0)).cross(z)
        x.normalize()
        y = z.cross(x).normalized()
        R = Matrix((x, y, z)).transposed()
    else:
        R = Vector((0, 0, 1)).rotation_difference(z).to_matrix()
    o = Vector(origin)
    return [R @ Vector(p) + o for p in v], f


def leaf_blade(length=0.22, width=0.085, thick=0.012, curl=0.03, cup=0.012, rows=9, seg=10):
    """Build a closed 3D botanical leaf/petal/ear blade along +Z from (0,0,0) to (0,0,length)."""
    rings = [[Vector((0, 0, 0))]]
    for i in range(1, rows):
        u = i / rows
        z = u * length
        # Leaf width envelope: wide in middle, pointed tip
        w = width * (math.sin(math.pi * (u ** 0.78)) ** 0.85)
        th = thick * (1.0 - 0.65 * u)
        cy = curl * (u ** 1.7)
        ring = []
        for j in range(seg):
            a = TAU * j / seg
            x = math.cos(a) * w
            # Cup the upper/lower surfaces slightly
            y_cup = cup * (math.cos(a) ** 2) * math.sin(math.pi * u)
            y = math.sin(a) * th + cy - y_cup
            ring.append(Vector((x, y, z)))
        rings.append(ring)
    rings.append([Vector((0, curl, length))])
    return loft(rings, True, False, False)


def fur_tuft(length=0.065, width=0.038, thick=0.018, droop=0.012, rows=5, seg=8):
    """Build a sculpted stylized fur/moss lock pointing along +Z with gentle droop along -Y."""
    rings = [[Vector((0, 0, 0))]]
    for i in range(1, rows):
        u = i / rows
        z = u * length
        env = math.sin(math.pi * (u ** 0.65)) * (1.0 - 0.25 * u)
        w = width * env
        th = thick * env
        dy = -droop * (u ** 1.6)
        ring = []
        for j in range(seg):
            a = TAU * j / seg
            ring.append(Vector((math.cos(a) * w, math.sin(a) * th + dy, z)))
        rings.append(ring)
    rings.append([Vector((0, -droop, length))])
    return loft(rings, True, False, False)


def flower_5petal(center, normal, r_petal=0.022, r_core=0.008, mat_petal=None, mat_core=None, mb=None):
    """Add a cute 5-petal stylized forest blossom oriented to `normal` at `center`."""
    c_vf = uvs(r_core, 10, 6, scale=(1.0, 1.0, 0.55))
    mb.add(orient(c_vf, center + Vector(normal).normalized() * 0.003, normal), mat_core, True)
    for k in range(5):
        ang = TAU * k / 5
        p_vf = uvs(1.0, 10, 6, loc=(math.cos(ang) * r_petal * 0.72, math.sin(ang) * r_petal * 0.72, 0.001),
                   scale=(r_petal * 0.58, r_petal * 0.44, r_petal * 0.20), rot=(0, 0, ang))
        mb.add(orient(p_vf, center, normal), mat_petal, True)


# ----------------------------------------------------------------------------- mesh builder
class MB:
    """Accumulates parts (with material + smooth flag) into a single mesh."""

    def __init__(self):
        self.v, self.f, self.m, self.s, self.mats = [], [], [], [], []

    def add(self, vf, material, smooth=True):
        verts, faces = vf
        o = len(self.v)
        self.v.extend(Vector(p) for p in verts)
        if material not in self.mats:
            self.mats.append(material)
        mi = self.mats.index(material)
        for face in faces:
            self.f.append(tuple(i + o for i in face)); self.m.append(mi); self.s.append(smooth)
        return self

    def build(self, name, coll=None, origin_ground=False, origin_center=False, sharp_angle=None, recalc=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in self.v], [], self.f)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', self.m)
        me.polygons.foreach_set('use_smooth', self.s)
        me.update()
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.faces.ensure_lookup_table()
            seen = set()
            for f in bm.faces:
                if f.index in seen:
                    continue
                stack = [f]; seen.add(f.index); comp = []
                while stack:
                    g = stack.pop(); comp.append(g)
                    for e in g.edges:
                        for h in e.link_faces:
                            if h.index not in seen:
                                seen.add(h.index); stack.append(h)
                if all(len(e.link_faces) == 2 for g in comp for e in g.edges):
                    vol = 0.0
                    for g in comp:
                        vs = [x.co for x in g.verts]
                        for k in range(1, len(vs) - 1):
                            vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
                    if vol < 0:
                        bmesh.ops.reverse_faces(bm, faces=comp)
            bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if not all(len(e.link_faces) == 2 for e in f.edges)])
        bm.to_mesh(me); bm.free()
        me.validate()
        if sharp_angle is not None and hasattr(me, 'set_sharp_from_angle'):
            me.set_sharp_from_angle(angle=math.radians(sharp_angle))
        ob = bpy.data.objects.new(name, me)
        (coll or bpy.context.scene.collection).objects.link(ob)
        if origin_ground and len(me.vertices) > 0:
            xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
            c = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
            me.transform(Matrix.Translation(-c))
            ob.location = c
        elif origin_center and len(me.vertices) > 0:
            xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
            c = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
            me.transform(Matrix.Translation(-c))
            ob.location = c
        return ob


def add_part(prefix, name, mb, coll, root, parts_list, mods=(), extra_mats=(), recalc=True, sharp=None):
    ob = mb.build(f'{prefix}_{name}', coll, origin_ground=False, origin_center=True, recalc=recalc, sharp_angle=sharp)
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
    parts_list.append(ob)
    return ob


# ----------------------------------------------------------------------------- scene / render / turnaround
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = 'METRIC'
    return s


def collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def setup_render(res=(1000, 1000), samples=64, world='#1E222B', world_str=0.70):
    s = bpy.context.scene
    s.render.engine = 'BLENDER_EEVEE'
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    ee = s.eevee
    if hasattr(ee, 'taa_render_samples'):
        ee.taa_render_samples = samples
    for attr, val in (('use_raytracing', True), ('use_shadows', True), ('use_gtao', True)):
        if hasattr(ee, attr):
            try:
                setattr(ee, attr, val)
            except Exception:
                pass
    try:
        s.view_settings.view_transform = 'AgX'
        s.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    w = bpy.data.worlds.new('AE_CP04_World'); s.world = w
    if hasattr(w, 'use_nodes'):
        try:
            w.use_nodes = True
        except Exception:
            pass
    bg = [n for n in w.node_tree.nodes if n.type == 'BACKGROUND']
    if not bg:
        bgn = w.node_tree.nodes.new('ShaderNodeBackground')
        o = [n for n in w.node_tree.nodes if n.type == 'OUTPUT_WORLD'] or [w.node_tree.nodes.new('ShaderNodeOutputWorld')]
        w.node_tree.links.new(bgn.outputs[0], o[0].inputs[0]); bg = [bgn]
    bg[0].inputs[0].default_value = lin(world)
    bg[0].inputs[1].default_value = world_str
    w.color = lin(world)[:3]
    return s


def light(name, kind, loc, rot, energy, color='#FFFFFF', size=1.0, coll=None, angle=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = lin(color)[:3]
    if kind == 'AREA':
        ld.size = size
    if kind == 'SUN' and angle is not None:
        ld.angle = math.radians(angle)
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc; ob.rotation_euler = [math.radians(a) for a in rot]
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def camera(name, lens=68, coll=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 500
    ob = bpy.data.objects.new(name, cd)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def world_bbox(objs):
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        ev = o.evaluated_get(dg)
        pts.extend(ev.matrix_world @ Vector(c) for c in ev.bound_box)
    lo = Vector([min(p[k] for p in pts) for k in range(3)])
    hi = Vector([max(p[k] for p in pts) for k in range(3)])
    return lo, hi, pts


def frame(cam, objs, direction, fill=0.84, target_offset=(0, 0, 0)):
    """Place camera along `direction` (from target to camera) so objs fill `fill` of frame."""
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    lo, hi, pts = world_bbox(objs)
    c = (lo + hi) / 2 + Vector(target_offset)
    d = Vector(direction).normalized()
    R = (hi - lo).length / 2
    fov = cam.data.angle
    dist = R / math.tan(fov / 2) * 1.15
    for _ in range(6):
        cam.location = c + d * dist
        look_at(cam, c)
        bpy.context.view_layer.update()
        ext = 0.0
        for p in pts:
            q = world_to_camera_view(s, cam, p)
            ext = max(ext, abs(q.x - 0.5) * 2, abs(q.y - 0.5) * 2)
        dist *= (ext / fill) ** 0.9
    cam.location = c + d * dist
    look_at(cam, c)
    return dist


def ground(size=10, hexcol='#282C35', z=0.0, coll=None, name='PREVIEW_Ground'):
    m = mat('PREVIEW_Ground_Mat', hexcol, 0.98)
    vf = lathe([(0, z), (size * 0.15, z), (size * 0.4, z), (size * 0.7, z), (size, z)], 64)
    mb = MB().add(vf, m, False)
    ob = mb.build(name, coll, origin_ground=False)
    return ob


def setup_creature_stage(meshes, stage, flying=False, hero_dir=(-0.68, -1.0, 0.14), fill=0.84):
    """Set up cozy fantasy 3-point lighting, preview ground, and 6 turnaround cameras matching CP04 360 sheet."""
    setup_render((1000, 1000), 64, '#1C2028', 0.68)
    ground(9.0, '#272B33', 0.0, stage)
    lo, hi, _ = world_bbox(meshes)
    center = (lo + hi) * 0.5
    light('PREVIEW_Key', 'AREA', (-2.2, -2.5, center.z + 2.2), (0, 0, 0), 880, '#FFEAD2', 2.6, stage)
    light('PREVIEW_Fill', 'AREA', (2.5, -1.8, center.z + 1.1), (0, 0, 0), 360, '#D2E4FF', 3.0, stage)
    light('PREVIEW_Rim', 'AREA', (0.6, 2.7, center.z + 2.0), (0, 0, 0), 720, '#FFD8B0', 2.4, stage)
    for o in stage.objects:
        if o.type == 'LIGHT':
            look_at(o, center)
    views = {
        '01_Front': (0.0, -1.0, 0.09),
        '02_ThreeQuarterFront': (0.72, -0.88, 0.14),
        '03_Side': (1.0, 0.0, 0.08),
        '04_ThreeQuarterBack': (-0.72, 0.88, 0.14),
        '05_Back': (0.0, 1.0, 0.09),
        '06_HeroAngle': hero_dir,
    }
    for vname, d in views.items():
        cam = camera('CAM_' + vname, 68, stage)
        frame(cam, meshes, d, fill=fill)
    bpy.context.scene.camera = bpy.data.objects['CAM_02_ThreeQuarterFront']


def render_to(path, cam):
    s = bpy.context.scene
    s.camera = cam
    s.render.filepath = str(path)
    s.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
    return sha(path)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def save_blend(path, overwrite=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        raise RuntimeError('Refusing to overwrite ' + str(path))
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    return sha(path)


# ----------------------------------------------------------------------------- validation
def audit_object(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    base = ob.data
    base.calc_loop_triangles()
    rep = {'name': ob.name, 'base_triangles': len(base.loop_triangles), 'triangles': len(me.loop_triangles),
           'vertices': len(me.vertices), 'faces': len(me.polygons), 'modifiers': [m.type for m in ob.modifiers]}
    mw = ob.matrix_world
    co = [mw @ v.co for v in me.vertices]
    lo = [min(c[k] for c in co) for k in range(3)]; hi = [max(c[k] for c in co) for k in range(3)]
    rep['dimensions_m'] = [round(hi[k] - lo[k], 4) for k in range(3)]
    rep['origin'] = [round(x, 4) for x in ob.location]
    rep['min_z_world'] = round(lo[2], 4)
    rep['materials'] = [s.material.name if s.material else None for s in ob.material_slots]
    rep['empty_material_slots'] = sum(1 for s in ob.material_slots if s.material is None)
    nslots = len(ob.material_slots)
    rep['bad_material_index_faces'] = sum(1 for p in me.polygons if p.material_index >= max(nslots, 1))
    rep['nan_vertices'] = sum(1 for v in me.vertices if any(math.isnan(x) for x in v.co))
    rep['degenerate_faces'] = sum(1 for p in me.polygons if p.area < 1e-10)
    rep['zero_normals'] = sum(1 for p in me.polygons if p.normal.length < 0.5)
    bm = bmesh.new(); bm.from_mesh(me)
    rep['non_manifold_edges'] = sum(1 for e in bm.edges if not e.is_manifold)
    rep['loose_vertices'] = sum(1 for v in bm.verts if not v.link_edges)
    seen = set(); inv = 0; closed = 0; comps = 0
    for f in bm.faces:
        if f.index in seen:
            continue
        comps += 1
        stack = [f]; seen.add(f.index); comp = []
        while stack:
            g = stack.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index); stack.append(h)
        if all(len(e.link_faces) == 2 for g in comp for e in g.edges):
            closed += 1
            vol = 0.0
            for g in comp:
                vs = [x.co for x in g.verts]
                for k in range(1, len(vs) - 1):
                    vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6
            if vol < 0:
                inv += 1
    rep['components'] = comps; rep['closed_components'] = closed; rep['inverted_closed_components'] = inv
    bm.free()
    ev.to_mesh_clear()
    issues = []
    if rep['empty_material_slots'] or rep['bad_material_index_faces'] or nslots == 0:
        issues.append('material')
    if rep['nan_vertices'] or rep['zero_normals']:
        issues.append('invalid_normals_or_coords')
    if rep['inverted_closed_components']:
        issues.append('inverted_normals')
    if rep['triangles'] == 0:
        issues.append('empty_mesh')
    warns = []
    if rep['degenerate_faces']:
        warns.append('degenerate_faces')
    rep['issues'] = issues; rep['warnings'] = warns
    rep['status'] = 'BLOCKED' if issues else ('WARN' if warns else 'PASS')
    return rep


def protected_check():
    base = json.loads((ROOT / 'Reports' / 'baseline_hashes.json').read_text(encoding='utf-8-sig'))
    proj = ROOT.parents[1]
    changed, missing = [], []
    for e in base:
        p = proj / e['path']
        if not p.exists():
            missing.append(e['path']); continue
        if hashlib.sha256(p.read_bytes()).hexdigest().upper() != e['sha256'].upper():
            changed.append(e['path'])
    return {'files_checked': len(base), 'changed': changed, 'missing': missing,
            'status': 'PASS' if not changed and not missing else 'BLOCKED'}


def verify_and_render_creature(checkpoint, asset_name, blend_path, rev_subdir, out_json_path, flying=False):
    """Reopen a saved creature .blend in the current (fresh) Blender process, validate all meshes, render 6 views."""
    blend_path = Path(blend_path)
    rev_dir = Path(rev_subdir)
    rev_dir.mkdir(parents=True, exist_ok=True)
    if Path(bpy.data.filepath).resolve() != blend_path.resolve():
        bpy.ops.wm.open_mainfile(filepath=str(blend_path))

    coll = bpy.data.collections.get(asset_name)
    if coll is None:
        raise RuntimeError(f'Missing collection {asset_name}')

    meshes = sorted([o for o in coll.objects if o.type == 'MESH'], key=lambda o: o.name)
    if not meshes:
        raise RuntimeError(f'No mesh objects found in {asset_name}')

    armatures = [o.name for o in bpy.data.objects if o.type == 'ARMATURE']
    actions = [a.name for a in bpy.data.actions]
    if armatures or actions:
        raise RuntimeError(f'{asset_name} must not be rigged or animated yet')

    audits = [audit_object(o) for o in meshes]
    lo, hi, _ = world_bbox(meshes)
    dims = [round(hi[k] - lo[k], 4) for k in range(3)]
    base_tris = sum(a['base_triangles'] for a in audits)
    eval_tris = sum(a['triangles'] for a in audits)
    eval_verts = sum(a['vertices'] for a in audits)
    used_mats = sorted({m for a in audits for m in a['materials'] if m})
    issues = [a['name'] + ':' + ','.join(a['issues']) for a in audits if a['issues']]

    if not flying and abs(lo.z) > 0.005:
        issues.append(f'ground_contact_offset({lo.z:.4f})')
    elif flying and lo.z < 0.0:
        issues.append(f'flying_below_ground({lo.z:.4f})')

    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = 1000, 1000
    s.render.resolution_percentage = 100

    views = [
        '01_Front',
        '02_ThreeQuarterFront',
        '03_Side',
        '04_ThreeQuarterBack',
        '05_Back',
        '06_HeroAngle',
    ]
    renders = []
    for v in views:
        cam = bpy.data.objects['CAM_' + v]
        out_png = rev_dir / f'{asset_name}_{v}.png'
        h = render_to(out_png, cam)
        renders.append({'view': v, 'file': str(out_png), 'sha256': h, 'bytes': out_png.stat().st_size})
        print(f'{checkpoint}_RENDERED', v, flush=True)

    prot = protected_check()
    status = 'PASS' if (not issues and prot['status'] == 'PASS') else 'BLOCKED'

    report = {
        'checkpoint': checkpoint,
        'asset_name': asset_name,
        'status': status,
        'flying_creature': flying,
        'blender_version': bpy.app.version_string,
        'blend_file': str(blend_path),
        'blend_sha256': sha(blend_path),
        'blend_bytes': blend_path.stat().st_size,
        'fresh_process_reopened': True,
        'mesh_part_count': len(meshes),
        'base_triangles': base_tris,
        'evaluated_triangles': eval_tris,
        'evaluated_vertices': eval_verts,
        'material_count': len(used_mats),
        'materials': used_mats,
        'dimensions_m': dims,
        'min_z_world_m': round(lo.z, 4),
        'max_z_world_m': round(hi.z, 4),
        'armatures': len(armatures),
        'actions': len(actions),
        'geometry_issues': issues,
        'protected_files': prot,
        'renders': renders,
        'parts': audits,
    }
    Path(out_json_path).write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'{checkpoint}_VALIDATED', status, 'parts=', len(meshes), 'base_tris=', base_tris, 'eval_tris=', eval_tris, 'mats=', len(used_mats))
    return report
