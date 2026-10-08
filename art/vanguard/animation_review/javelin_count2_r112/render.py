"""Render the complete two-javelin action with frozen production cameras."""
import bpy
import hashlib
import json
import math
import sys
from pathlib import Path
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path[:0] = [str(REPO / 'art/tools'), str(REPO / 'art/hoplite/sprites')]
import anim_cookbook as ac
import render_sprites as rs
m = json.loads((HERE / 'manifest.json').read_text())
# Preview rendering can run alongside independent saved-scene verification.
# Composition/public review remains gated on the completed matching checks.
approval = json.loads((HERE.parent / 'javelin_arm_plane_r111/approval.json').read_text())
assert approval['state'] == '3D-APPROVED' and approval['sha256'] == m['source_sha256']
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == m['sha256']
view = sys.argv[sys.argv.index('--') + 1]
az = {'front_quarter': -25, 'sword_side': -90, 'game': -45}[view]
cfg = json.loads((REPO / 'art/hoplite/game_ready_r1/sprite_config.json').read_text())
ac.play(bpy.data.objects[m['rig']], bpy.data.actions[m['action']])
scene = bpy.context.scene
rs.setup_render(cfg, 6)
rs.setup_lights(cfg, cfg['lighting']['preset'])
scene.cycles.device = 'CPU'
scene.render.threads = 2
scene.render.resolution_x = scene.render.resolution_y = 512
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z = 0
cam = bpy.data.objects.new('R112 Fixed Review Camera', bpy.data.cameras.new('R112 Camera'))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 3.05
elev = cfg['camera'].get('elevation_deg', 35) if view == 'game' else 8
theta = math.radians(az)
offset = Vector((math.sin(theta), -math.cos(theta), math.tan(math.radians(elev)))) * 6
focus = Vector((0, 0, 1.10))
cam.location = focus + offset
cam.rotation_euler = (-offset).to_track_quat('-Z', 'Y').to_euler()
root = Path(m['raw_render_root']) / 'frames' / view
root.mkdir(parents=True, exist_ok=True)
frames = list(range(1, 101, 2))
for f in frames:
    scene.frame_set(f)
    bpy.context.view_layer.update()
    scene.render.filepath = str(root / f'p{f:03d}.png')
    bpy.ops.render.render(write_still=True)
    print('## R112 render', view, f, flush=True)
receipt = {
    'scene_sha256': m['sha256'], 'action': m['action'], 'view': view,
    'frames': frames, 'resolution': [512, 512], 'samples': 6,
    'preview_fps': 20, 'render_root': str(root),
    'camera_world_matrix': [list(r) for r in cam.matrix_world],
    'focus': list(focus), 'ortho_scale': 3.05, 'elevation_deg': elev,
    'projection': 'ORTHO', 'production_lighting': cfg['lighting']
}
(HERE / f'{view}_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
