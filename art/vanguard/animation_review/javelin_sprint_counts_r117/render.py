"""Complete count-specific sprint, with the approved R106 camera bank."""
import bpy
import hashlib
import json
import sys
from pathlib import Path
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path[:0] = [str(REPO / 'art/tools'), str(REPO / 'art/hoplite/sprites')]
import anim_cookbook as ac
import render_sprites as rs
count = int(sys.argv[sys.argv.index('--') + 1])
m = json.loads((HERE / f'manifest{count}.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == m['sha256']
approval = json.loads((HERE.parent / 'javelin_carry_r106/approval_sprint.json').read_text())
assert approval['state'] == '3D-APPROVED' and approval['sha256'] == m['source_sha256']
ac.play(bpy.data.objects[m['rig']], bpy.data.actions[m['action']])
scene = bpy.context.scene
cfg = json.loads((REPO / 'art/hoplite/game_ready_r1/sprite_config.json').read_text())
rs.setup_render(cfg, 6)
rs.setup_lights(cfg, cfg['lighting']['preset'])
scene.cycles.device = 'CPU'
scene.render.threads = 2
scene.render.resolution_x = scene.render.resolution_y = 512
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z = 0  # Preview only; matches approved R106.
cam = bpy.data.objects.new('R117 Fixed Review Camera', bpy.data.cameras.new('R117 Camera'))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = 'ORTHO'
for view in ('front_quarter', 'sword_side'):
    reference = json.loads((HERE.parent / f'javelin_carry_r106/sprint_{view}_receipt.json').read_text())
    assert reference['sha256'] == m['source_sha256']
    cam.location = Vector(reference['camera'])
    cam.rotation_euler = (Vector(reference['focus']) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = reference['ortho_scale']
    root = Path(m['raw_render_root']) / 'frames' / view
    root.mkdir(parents=True, exist_ok=True)
    assert not list(root.glob('p*.png')), 'Never overwrite complete review frames.'
    for f in reference['frames']:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        scene.render.filepath = str(root / f'p{f:03d}.png')
        bpy.ops.render.render(write_still=True)
        print('## R117 render', count, view, f, flush=True)
    receipt = {
        'scene_sha256': m['sha256'], 'source_sha256': m['source_sha256'], 'view': view,
        'frames': reference['frames'], 'preview_fps': m['preview_fps'], 'render_root': str(root),
        'camera': reference['camera'], 'focus': reference['focus'], 'ortho_scale': reference['ortho_scale'],
        'resolution': [512, 512], 'samples': 6, 'production_lighting': cfg['lighting'],
        'camera_source': f'../javelin_carry_r106/sprint_{view}_receipt.json'
    }
    (HERE / f'count{count}_{view}_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
