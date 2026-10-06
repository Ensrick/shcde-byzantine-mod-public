"""Render a Lord scene at the rig's REST pose for look comparison (Claude, 2026-10-05).

blender -b <scene.blend> --python compare_look.py -- <out_dir> <label>
Same lights, helmet tint, Eevee settings and cameras as render_review.py, with the rig in
REST position (R20 keeps its own stature modifiers on, as it rendered when approved).
Writes <out_dir>/<label>_<view>.png. The scene is not saved.
"""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector
HERE = Path(__file__).resolve().parent; ART = HERE.parents[1]
sys.path[:0] = [str(ART / 'tools'), str(ART / 'hoplite/sprites')]
import gear_kit as gk, render_sprites as rs

A = sys.argv[sys.argv.index('--') + 1:]
out = Path(A[0]); out.mkdir(parents=True, exist_ok=True); label = A[1]
sc = bpy.context.scene
cfg = json.loads((ART / 'hoplite/sprites/sprite_config.json').read_text()); rs.setup_render(cfg, 8); rs.setup_lights(cfg, cfg['lighting']['preset'])
hp = ART / 'lord/model_edits/hammered_helmet_r37.py'; ns = {'__file__': str(hp)}
exec(compile(hp.read_text().split("if MODE=='build':")[0], str(hp), 'exec'), ns); ns['tint']()
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 32
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']; rig.data.pose_position = 'REST'
for n in ('Lord_Drawn_Spathion',):
    ob = bpy.data.objects.get(n)
    if ob: ob.hide_render = True
bpy.context.view_layer.update()
cam = gk.ensure_camera('Lord look compare'); target = Vector((0, 0, 1.0))
POS = {'front': (0, -6, 1.6), 'quarter': (-4.2, -4.2, 1.6), 'side': (-6, 0, 1.6), 'rear': (0, 6, 1.6)}
for v, loc in POS.items():
    cam.location = loc; cam.rotation_euler = (target - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.4
    gk.render_png(cam, out / f'{label}_{v}.png', (480, 640))
print('## look', label, flush=True)
