"""Complete original carry walk, fixed production appearance; output __VIEW."""
import bpy
import json
import sys
import hashlib
from pathlib import Path
from mathutils import Vector

repo = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
own = Path(__file__).resolve().parent
out = Path(sys.argv[-1])
out.mkdir(parents=True, exist_ok=False)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
deps = json.loads((own / 'RENDER_DEPENDENCIES.json').read_text(encoding='utf-8'))
for name, expected in deps.items():
    assert sha(repo / name) == expected, ('Rendering dependency changed', name)
sys.path[:0] = [str(repo / 'art/tools'), str(repo / 'art/hoplite/sprites'),
               str(repo / 'art/lord/varangian_base')]
import gear_kit as gk
import render_sprites as rs
import game_team_tint

source = Path(bpy.data.filepath)
s = bpy.context.scene
view = out.name.rsplit('__', 1)[-1]
directions = dict(quarter=(3, -4, .10), right_quarter=(-3, -4, .10),
                  left_side=(4, 0, .10))
assert view in directions
cfg = json.loads((repo / 'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg, 4)
rs.setup_lights(cfg, cfg['lighting']['preset'])
game_team_tint.apply(1)
s.cycles.use_denoising = True
s.render.film_transparent = False
s.render.threads_mode = 'FIXED'
s.render.threads = 2
cam = gk.ensure_camera('R32 ' + view)
target = Vector((0, -.04, 1.02))
cam.location = target + Vector(directions[view])
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.ortho_scale = 2.05
s.frame_set(240)
bpy.context.view_layer.update()
gk.render_png(cam, out / (view + '.png'), (640, 720))
folder = out / (view + '_walk')
folder.mkdir()
files = {}
for index, frame in enumerate(range(240, 360, 2)):
    s.frame_set(frame)
    bpy.context.view_layer.update()
    p = folder / f'{index:03d}.png'
    gk.render_png(cam, p, (360, 432))
    files[p.name] = sha(p)
    if index % 15 == 0:
        print('## R32 full carry', view, index, '/60', flush=True)
(out / 'render.json').write_text(json.dumps(dict(
    source=str(source), source_sha256=sha(source), view=view,
    dependencies=deps, still_sha256=sha(out / (view + '.png')), frames=files,
    native_frames=[240, 360], native_fps=60, playback_fps=30, duration_ms=2000,
    scope='Complete saved native carry, unchanged production lighting/tint/materials. Cape held hidden for elbow fitting. No raster retouch or export.'
), indent=2), encoding='utf-8')
print('## R32 complete saved view', view, flush=True)
