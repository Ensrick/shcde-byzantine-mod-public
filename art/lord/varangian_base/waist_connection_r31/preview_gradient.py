"""Actual unsaved waist diagnostic; never accept a pose-only shortcut."""
import bpy, sys, hashlib, json
from pathlib import Path
from mathutils import Vector

own = Path(__file__).parent; repo = own.parents[3]
sys.path[:0] = [str(own), str(own/'audit_waist'), str(repo/'art/tools'),
               str(repo/'art/hoplite/sprites'), str(repo/'art/lord/varangian_base'),
               str(repo/'art/lord/varangian_base/skirt_restore_r29')]
from gradient_profile import apply_profile, SOURCE_SHA
import gear_kit as gk, render_sprites as rs, game_team_tint

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
source = Path(bpy.data.filepath); assert sha(source) == SOURCE_SHA
out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
response = .35 if out.name.endswith('_front35') else (.15 if out.name.endswith('_front15') else 0.)
report = apply_profile(response)
cfg = json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg, 4); rs.setup_lights(cfg, cfg['lighting']['preset']); game_team_tint.apply(1)
s = bpy.context.scene; s.cycles.use_denoising = True; s.render.film_transparent = False
s.render.threads_mode = 'FIXED'; s.render.threads = 2
images = {}
for frame in [240, 280, 330]:
    s.frame_set(frame); bpy.context.view_layer.update()
    for view, direction in [('front', (0, -4, .10)), ('side', (4, 0, .10)), ('rear', (0, 4, .10))]:
        target = Vector((0, -.02, .90)); camera = gk.ensure_camera('R31 gradient '+view)
        camera.location = target+Vector(direction)
        camera.rotation_euler = (target-camera.location).to_track_quat('-Z', 'Y').to_euler()
        camera.data.ortho_scale = .95
        path = out/f'{view}_{frame}.png'; gk.render_png(camera, path, (480, 560)); images[path.name] = sha(path)
    print('## R31 gradient fit', frame, flush=True)
(out/'preview.json').write_text(json.dumps(dict(status='UNSAVED STRIDE DIAGNOSTIC; NOT ACCEPTANCE',
    source=str(source), source_sha256=SOURCE_SHA, profile_sha256=sha(own/'gradient_profile.py'),
    profile=report, images=images, saved_scene=False,
    limits='Fixed lighting, native PBR. Only measured phases; full saved walk required before review.'), indent=2))
