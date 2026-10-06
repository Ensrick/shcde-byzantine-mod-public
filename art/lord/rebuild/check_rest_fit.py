"""Lord rebuild check (Claude, 2026-10-05): baked assets over the clean base body at rest.

Run on the shared base: blender -b <Byzantine_Spearman_UniformScale_CANDIDATE.blend> \
  --python check_rest_fit.py -- <assets.blend> <out_dir>
Appends Lord_Assets_Rest.blend, hides the spearman gear, renders front/side/back with
the base body in a flat grey so misplaced assets show. Saves nothing but PNGs.
"""
import bpy, sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import gear_kit as gk

lib, out = Path(sys.argv[-2]), Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=True)
with bpy.data.libraries.load(str(lib)) as (src, dst):
    dst.collections = ['Lord_Rebuild_Assets']
coll = dst.collections[0]
bpy.context.scene.collection.children.link(coll)
for ob in bpy.data.objects:
    if ob.type == 'MESH' and (ob.name.startswith('Byzantine_') or ob.name.startswith('Shield_') or ob.name == 'Shared_Humanoid_Rectangular_Buckle'):
        ob.hide_render = True
grey = bpy.data.materials.new('base grey'); grey.diffuse_color = (.35, .55, .35, 1)
for n in ('Male_Peasant_Body', 'Male_Peasant_Arms', 'Male_Peasant_Legs', 'Male_Peasant_Feet', 'CC0_Head_Only'):
    ob = bpy.data.objects[n]
    for s in ob.material_slots:
        s.link = 'OBJECT'; s.material = grey
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'
sc.render.resolution_x, sc.render.resolution_y = 600, 900
cam = gk.ensure_camera('Rebuild check')
for name, loc in {'front': (0, -6, 1.0), 'side': (-6, 0, 1.0), 'back': (0, 6, 1.0)}.items():
    cam.location = loc; cam.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.3
    sc.camera = cam; sc.render.filepath = str(out / f'rest_fit_{name}.png'); bpy.ops.render.render(write_still=True)
print('## rendered', out, flush=True)
