"""Native front and fitted-arm detail of the exact combined saved scene."""
import bpy, hashlib, json, sys
from pathlib import Path
from mathutils import Vector

repo = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
sys.path[:0] = [str(repo/'art/tools'), str(repo/'art/hoplite/sprites'), str(repo/'art/lord/varangian_base')]
import gear_kit as gk, render_sprites as rs, game_team_tint

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
source = Path(bpy.data.filepath); scene = bpy.context.scene
cfg = json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg, 8); rs.setup_lights(cfg, cfg['lighting']['preset']); game_team_tint.apply(1)
scene.cycles.use_denoising = True
scene.render.film_transparent = False
scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
scene.frame_set(240); bpy.context.view_layer.update()
views = {
    'front': ((0, -.04, 1.02), (0, -4, .10), 2.05, (640, 720)),
    'arms_detail': ((0, -.07, 1.25), (1.2, -4, .10), 1.12, (900, 720)),
    'waist_detail': ((0, -.04, .95), (0, -4, .10), .85, (900, 720)),
}
files = {}
for name, (target, direction, scale, size) in views.items():
    target = Vector(target); camera = gk.ensure_camera('R30 combined '+name)
    camera.location = target + Vector(direction)
    camera.rotation_euler = (target-camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.ortho_scale = scale
    path = out/(name+'.png'); gk.render_png(camera, path, size); files[path.name] = sha(path)
(out/'render.json').write_text(json.dumps(dict(source=str(source), source_sha256=sha(source), frame=240, files=files,
    scope='Native combined scene, same production lighting/tint, no raster editing; cape hidden/preserved.'), indent=2))
print('## R30 combined stills complete', flush=True)
