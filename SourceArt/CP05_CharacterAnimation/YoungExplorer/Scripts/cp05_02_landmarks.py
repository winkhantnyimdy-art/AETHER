# CP05-02 read-only landmark analysis used to place joints (no save).
import bpy, sys
from mathutils import Vector

def wverts(name):
    o = bpy.data.objects[name]
    return [o.matrix_world @ v.co for v in o.data.vertices]

def stats(name, pts=None):
    pts = pts or wverts(name)
    n = len(pts)
    c = sum(pts, Vector()) / n
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    print(f"{name:34s} n={n:5d} c=({c.x:+.3f},{c.y:+.3f},{c.z:+.3f}) min=({mn.x:+.3f},{mn.y:+.3f},{mn.z:+.3f}) max=({mx.x:+.3f},{mx.y:+.3f},{mx.z:+.3f})")
    return c

for n in ["AE_CH_Hand_L", "AE_CH_Sleeve_L", "AE_CH_Sleeve_L_LeatherBands", "AE_CH_Trousers_Plum",
          "AE_CH_Boot_L_Shell", "AE_CH_Boot_L_Sole", "AE_CH_Tunic_Coat", "AE_CH_Face_Head", "AE_CH_Eyes",
          "AE_CH_Scarf_Layers", "AE_CH_Hood_Shell", "AE_CH_Pouch_Satchel_Left", "AE_CH_Pouch_Back",
          "AE_CH_Leather_Straps_Belt", "AE_CH_Tunic_Layered_Hem_Panels", "AE_CH_Inner_BlueGray_Layer"]:
    stats(n)

# Sleeve L: principal axis via binned centroid along x
pts = wverts("AE_CH_Sleeve_L")
print("Sleeve_L slices by x:")
for i in range(9):
    x0 = 0.08 + i * 0.045; x1 = x0 + 0.045
    s = [p for p in pts if x0 <= p.x < x1]
    if s:
        c = sum(s, Vector()) / len(s)
        print(f"  x[{x0:.3f},{x1:.3f}) n={len(s):3d} c=({c.x:+.3f},{c.y:+.3f},{c.z:+.3f}) zr=[{min(p.z for p in s):.3f},{max(p.z for p in s):.3f}]")

# Hand L slices
pts = wverts("AE_CH_Hand_L")
print("Hand_L slices by z:")
for i in range(6):
    z0 = 0.41 + i * 0.02; z1 = z0 + 0.02
    s = [p for p in pts if z0 <= p.z < z1]
    if s:
        c = sum(s, Vector()) / len(s)
        print(f"  z[{z0:.3f},{z1:.3f}) n={len(s):3d} c=({c.x:+.3f},{c.y:+.3f},{c.z:+.3f})")

# Trousers slices by z, left side only
pts = wverts("AE_CH_Trousers_Plum")
print("Trousers slices by z (x>0):")
for i in range(15):
    z0 = 0.20 + i * 0.02; z1 = z0 + 0.02
    s = [p for p in pts if z0 <= p.z < z1 and p.x > 0]
    if s:
        c = sum(s, Vector()) / len(s)
        print(f"  z[{z0:.3f},{z1:.3f}) n={len(s):3d} c=({c.x:+.3f},{c.y:+.3f},{c.z:+.3f}) xr=[{min(p.x for p in s):.3f},{max(p.x for p in s):.3f}] yr=[{min(p.y for p in s):.3f},{max(p.y for p in s):.3f}]")

pts = wverts("AE_CH_Tunic_Coat")
print("Tunic slices by z:")
for i in range(12):
    z0 = 0.35 + i * 0.04; z1 = z0 + 0.04
    s = [p for p in pts if z0 <= p.z < z1]
    if s:
        c = sum(s, Vector()) / len(s)
        print(f"  z[{z0:.3f},{z1:.3f}) n={len(s):3d} c=({c.x:+.3f},{c.y:+.3f},{c.z:+.3f}) xr=[{min(p.x for p in s):.3f},{max(p.x for p in s):.3f}] yr=[{min(p.y for p in s):.3f},{max(p.y for p in s):.3f}]")

# connected islands per object
import bmesh
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name.startswith("PREVIEW"):
        continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    seen = set(); isl = 0
    for v in bm.verts:
        if v.index in seen: continue
        isl += 1; stack = [v]; seen.add(v.index)
        while stack:
            a = stack.pop()
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index); stack.append(b)
    bm.free()
    print(f"ISLANDS {o.name}: {isl}")
