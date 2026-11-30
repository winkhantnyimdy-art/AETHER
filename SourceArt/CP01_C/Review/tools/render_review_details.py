"""Run in a separate, background Blender process opened on the saved v002 file.
Only in-memory visibility, camera and render settings change. Never saves a .blend.
"""
import bpy
from pathlib import Path
from mathutils import Vector
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Review' / 'Details'
BLEND = ROOT / 'production' / 'AETHER_CP01_C_AssetLibrary_v002.blend'
assert bpy.app.background, 'This review script must never run in the live editing process'
assert Path(bpy.data.filepath).resolve() == BLEND.resolve()
assert hashlib.sha256(BLEND.read_bytes()).hexdigest() == '0ddc67122cbea7eec2d9f0634f64764c21bc58ffbc0d17f0788a1011425efcc1'
OUT.mkdir(exist_ok=True)
scene = bpy.data.scenes['AETHER_AssetLibrary']
bpy.context.window.scene = scene
cam = scene.camera
assert cam is not None and cam.data.type == 'ORTHO'
scene.eevee.taa_render_samples = 48
scene.render.resolution_percentage = 100
assert scene.render.image_settings.file_format == 'PNG'

def mesh_digest():
    h = hashlib.sha256()
    # Reproducible digest of source geometry, transforms and material assignments.
    for ob in sorted((o for o in bpy.data.objects if o.get('asset_category')), key=lambda o: o.name):
        h.update(ob.name.encode())
        h.update(repr(tuple(ob.location)).encode())
        h.update(repr(tuple(ob.rotation_euler)).encode())
        h.update(repr(tuple(ob.scale)).encode())
        for v in ob.data.vertices:
            h.update(repr(tuple(v.co)).encode())
        for p in ob.data.polygons:
            h.update(repr((tuple(p.vertices), p.material_index)).encode())
        h.update(repr([m.name for m in ob.data.materials]).encode())
    return h.hexdigest()

before_mesh = mesh_digest()
shots = []
def render(name, targets, direction, resolution, crop_center=None, crop_width=None):
    output = OUT / (name + '.png')
    assert not output.exists(), f'Refusing to overwrite {output}'
    selected = [bpy.data.objects[n] for n in targets]
    for ob in scene.objects:
        if ob.type not in ('CAMERA', 'LIGHT'):
            ob.hide_render = ob not in selected
    points = [ob.matrix_world @ Vector(p) for ob in selected for p in ob.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    target = Vector(crop_center) if crop_center is not None else (lo + hi) / 2
    cam.location = target + Vector(direction).normalized() * 90
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x, scene.render.resolution_y = resolution
    inv = cam.rotation_euler.to_quaternion().inverted()
    projected = [inv @ (p - target) for p in points]
    dx = 2 * max(abs(p.x) for p in projected)
    dy = 2 * max(abs(p.y) for p in projected)
    aspect = resolution[0] / resolution[1]
    cam.data.ortho_scale = crop_width if crop_width else max(dx, dy * aspect) * 1.20
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True, scene=scene.name)
    shots.append({'file': str(output), 'objects': targets, 'resolution': list(resolution),
                  'type': 'intentional close crop' if crop_center is not None else 'isolated detail render',
                  'camera_only_changes': True})
    print('REVIEW_IMAGE:', output, flush=True)

render('waterfall_closeup', ['AE_ATM_Waterfall_Ribbon'], (.50, -1, .08), (1200, 1500))
render('clouds_closeup', ['AE_ATM_Cloud_A', 'AE_ATM_Cloud_B'], (.15, -1, .35), (1600, 1000))
render('cliff_rim_closeup', ['AE_TRN_Island_Main_45m'], (.28, -1, .28), (1600, 1000),
       crop_center=(0, -12, -3.2), crop_width=21)

after_mesh = mesh_digest()
assert before_mesh == after_mesh, 'Source model data changed in the review process'
sha_after = hashlib.sha256(BLEND.read_bytes()).hexdigest()
assert sha_after == '0ddc67122cbea7eec2d9f0634f64764c21bc58ffbc0d17f0788a1011425efcc1'
record = {'source_blend': str(BLEND), 'source_blend_sha256_after': sha_after,
          'background_process': True, 'blend_saved': False,
          'source_mesh_digest_before': before_mesh, 'source_mesh_digest_after': after_mesh,
          'source_models_unchanged': True, 'detail_renders': shots}
with (OUT / 'render_verification.json').open('x', encoding='utf-8') as f:
    json.dump(record, f, indent=2)
print('REVIEW_RENDER_VERIFIED:', json.dumps(record), flush=True)
