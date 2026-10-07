"""Render a rebuilt-Lord action for review (Claude, 2026-10-05).

blender -b <scene.blend> --python render_review.py -- <out_dir> [step] [views]
Eevee, sprite-config lights, the Lord's helmet tint, 360x480, every <step> frames
(default 2) over the scene range, views from front, quarter, side, rear (default all).
Writes <out_dir>/<view>_<frame>.png. The scene is not saved.
"""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector
HERE = Path(__file__).resolve().parent; ART = HERE.parents[1]
sys.path[:0] = [str(ART / 'tools'), str(ART / 'hoplite/sprites')]
import gear_kit as gk, render_sprites as rs

A = sys.argv[sys.argv.index('--') + 1:]
out = Path(A[0]); out.mkdir(parents=True, exist_ok=True)
step = int(A[1]) if len(A) > 1 else 2
views = A[2].split(',') if len(A) > 2 else ['front', 'quarter', 'side', 'rear']
sc = bpy.context.scene
cfg = json.loads((ART / 'hoplite/sprites/sprite_config.json').read_text()); rs.setup_render(cfg, 8); rs.setup_lights(cfg, cfg['lighting']['preset'])
hp = ART / 'lord/model_edits/hammered_helmet_r37.py'; ns = {'__file__': str(hp)}
exec(compile(hp.read_text().split("if MODE=='build':")[0], str(hp), 'exec'), ns); ns['tint']()
sys.path.insert(0, str(HERE.parent / 'varangian_base')); import game_team_tint; game_team_tint.apply(1)   # team parts in the game's red, matched brightness
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 16
cam = gk.ensure_camera('Lord rebuild review'); target = Vector((0, -.15, 1.05))
POS = {'front': (0, -6, 1.9), 'quarter': (-4.2, -4.2, 1.9), 'side': (-6, 0, 1.9), 'rear': (0, 6, 1.9)}
for v in views:
    cam.location = POS[v]; cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 3.4
    for f in range(sc.frame_start, sc.frame_end + 1, step):
        sc.frame_set(f); bpy.context.view_layer.update()
        gk.render_png(cam, out / f'{v}_{f:03d}.png', (360, 480))
    print('## rendered', v, flush=True)
