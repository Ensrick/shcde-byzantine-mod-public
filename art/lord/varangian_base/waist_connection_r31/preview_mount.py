"""Unsaved native comparison of held R30 and a matched upper-skirt mount."""
import bpy, sys, hashlib, json
from pathlib import Path
from mathutils import Vector

own = Path(__file__).parent; repo = own.parents[3]
sys.path[:0] = [str(own), str(repo/'art/tools'), str(repo/'art/hoplite/sprites'),
               str(repo/'art/lord/varangian_base'), str(repo/'art/lord/varangian_base/skirt_restore_r29')]
from profile import SOURCE_SHA, FIELD_PATH, FIELD_SHA, SKIRT, upper_mount, apply_weights
from protected_skirt import snapshot, check_skirt
import gear_kit as gk, render_sprites as rs, game_team_tint

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
source = Path(bpy.data.filepath)
assert sha(source) == SOURCE_SHA and sha(FIELD_PATH) == FIELD_SHA
out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
obj = bpy.data.objects[SKIRT]; original = snapshot(obj); updates = upper_mount(original)
cfg = json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg, 4); rs.setup_lights(cfg, cfg['lighting']['preset']); game_team_tint.apply(1)
scene = bpy.context.scene; scene.cycles.use_denoising = True; scene.render.film_transparent = False
scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
records = {}; original_copy = obj.data
for case in ['held_R30', 'matched_upper_mount']:
    if case != 'held_R30':
        obj.data = original_copy.copy(); apply_weights(obj, updates)
        check_skirt(obj, original, updates)
    for frame in [240, 270, 300]:
        scene.frame_set(frame); bpy.context.view_layer.update()
        for view, direction in [('front', (0, -4, .10)), ('side', (4, 0, .10))]:
            target = Vector((0, -.02, .90)); camera = gk.ensure_camera('R31 attachment '+view)
            camera.location = target+Vector(direction)
            camera.rotation_euler = (target-camera.location).to_track_quat('-Z', 'Y').to_euler()
            camera.data.ortho_scale = .95
            path = out/f'{case}_{view}_{frame}.png'; gk.render_png(camera, path, (480, 560))
            records[path.name] = sha(path)
        print('## R31 unsaved mount review', case, frame, flush=True)
obj.data = original_copy
assert snapshot(obj) == original
(out/'preview.json').write_text(json.dumps(dict(status='UNSAVED NATIVE ATTACHMENT COMPARISON; NOT ACCEPTANCE',
    source=str(source), source_sha256=SOURCE_SHA, field_sha256=FIELD_SHA,
    changed_region='Skirt weights above0.80m only; all waist and other model/rig geometry held',
    images=records, saved_scene=False, limits='Fixed stride phase diagnostic only. Full saved rig/motion and author fit checks pending.'), indent=2))
