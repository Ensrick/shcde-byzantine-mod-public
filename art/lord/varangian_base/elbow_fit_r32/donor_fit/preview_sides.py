"""Two cheap true-side views with the exact source elbow preview camera recipe."""
import bpy, sys, json, hashlib, os
from pathlib import Path
from mathutils import Vector
REPO = Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OUT = Path(sys.argv[-1]); OUT.mkdir(parents=True, exist_ok=False)
dependencies = json.loads((REPO/'art/lord/varangian_base/elbow_fit_r32/RENDER_DEPENDENCIES.json').read_text())
for relative, expected in dependencies.items():
    assert hashlib.sha256((REPO/relative).read_bytes()).hexdigest() == expected
sys.path[:0] = [str(REPO/'art/tools'), str(REPO/'art/hoplite/sprites'), str(REPO/'art/lord/varangian_base')]
import gear_kit as gk, render_sprites as rs, game_team_tint
native = Path(bpy.data.filepath); native_sha = hashlib.sha256(native.read_bytes()).hexdigest()
scene = bpy.context.scene; rig = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
cfg = json.loads((REPO/'art/hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg, 4); rs.setup_lights(cfg, cfg['lighting']['preset']); game_team_tint.apply(1)
scene.cycles.use_denoising = True; scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
camera = gk.ensure_camera('R32 source matched elbow camera'); views = {}
scene.frame_set(240); bpy.context.view_layer.update()
elbows = [rig.matrix_world @ rig.pose.bones['lowerarm_'+side].head for side in ['l', 'r']]
focus = sum(elbows, Vector())*.5 + Vector((0., -.015, .050))
for name, direction in [('side_left', (4, 0, .10)), ('side_right', (-4, 0, .10))]:
    camera.location = focus+Vector(direction)
    camera.rotation_euler = (focus-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale = .86
    path = OUT/(name+'.png'); gk.render_png(camera, path, (760, 760))
    views[name] = {'frame': 240, 'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                   'focus': list(focus), 'direction': direction}
    print('## R32 cheap matched side', name, flush=True)
(OUT/'views.json').write_text(json.dumps({'status': 'NATIVE TRUE-SIDE FIT REVIEW; NOT ACCEPTANCE',
    'native': str(native), 'native_sha256': native_sha, 'views': views, 'dependencies': dependencies,
    'recipe_sha256': os.environ.get('LORD_R30_RECIPE_HASH'),
    'scope': 'Four-sample equipped Cycles, source-identical frame240 elbow focus/orthographic scale/camera directions. No native save or raster edit.'}, indent=2), encoding='utf-8')
assert hashlib.sha256(native.read_bytes()).hexdigest() == native_sha
