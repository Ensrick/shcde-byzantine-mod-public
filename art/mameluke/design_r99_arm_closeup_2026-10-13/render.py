"""Read-only R99 right arm/grip close-ups; original native materials and pose."""
from pathlib import Path
import json, sys, hashlib
import bpy, numpy as np
from mathutils import Vector

H = Path(__file__).resolve().parent
sys.path[:0] = [str(H.parent/'design_r99'), str(H.parent/'design_r93')]
import motion as a, fit
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt = json.loads((H.parent/'design_r99/idle_scene_receipt.json').read_text(encoding='utf-8'))
assert sha(receipt['scene']) == receipt['scene_sha256']
out = Path('C:/Users/danjo/Downloads/Mameluke_R99_Saber_Arm_Closeups')
assert not out.exists(), 'Keep previous evidence; choose a new directory'
out.mkdir()
bpy.ops.wm.open_mainfile(filepath=receipt['scene'])
a.frame(1)
protected = a.snapshot()
r = bpy.data.objects[a.ACTOR]
pose = {n: np.array([b.matrix for b in bpy.data.objects[n].pose.bones]) for n in [a.ACTOR, a.HORSE]}
gear = {n: np.array(bpy.data.objects[n].matrix_world) for n in [a.SWORD, a.SHIELD]}
names = ['upperarm_r', 'lowerarm_r', 'hand_r']
assert all(n in r.pose.bones for n in names)
points = np.array([list(r.matrix_world @ p) for n in names for p in [r.pose.bones[n].head, r.pose.bones[n].tail]])
weapon = a.surface(bpy.data.objects[a.SWORD])
assert len(weapon) > 100
wrist = np.array(r.matrix_world @ r.pose.bones['hand_r'].head)
grip_weapon = weapon[np.linalg.norm(weapon-wrist, axis=1) < .18]
assert len(grip_weapon) > 10, 'Actual saber guard/grip must be in the hand neighborhood'
hand = points[-2:]
arm = np.concatenate([points, weapon])
grip = np.concatenate([hand, grip_weapon])
cfg = fit.old.R/'art/hoplite/sprites/sprite_config.json'
assert sha(cfg) == 'dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
cam = fit.setup_render(20)
s = bpy.context.scene
s.cycles.device = 'CPU'
s.cycles.use_denoising = True
s.render.threads_mode = 'FIXED'
s.render.threads = 2
s.render.use_persistent_data = True
rows = []
jobs = [
    ('arm_side', arm, (1., 0., -.16)),
    ('arm_oblique', arm, (.7, 1., -.2)),
    ('grip_detail', grip, (1., .3, -.12))
]
for name, pts, direction in jobs:
    target = Vector(tuple((pts.min(0)+pts.max(0))/2))
    fit.old.gk.aim_camera(cam, target, direction, 1)
    bpy.context.view_layer.update()
    inv = np.array(cam.matrix_world.inverted())
    projected = pts@inv[:3,:3].T+inv[:3,3]
    lo, hi = projected[:,:2].min(0), projected[:,:2].max(0)
    center = (lo+hi)/2
    target += cam.matrix_world.to_3x3().col[0]*float(center[0])+cam.matrix_world.to_3x3().col[1]*float(center[1])
    scale = float(max(hi-lo)/.72 + .04)
    fit.old.gk.aim_camera(cam, target, direction, scale)
    dest = out/(name+'.png')
    assert not dest.exists()
    fit.old.gk.render_png(cam, dest, (900, 900))
    bpy.context.view_layer.update()
    for n, previous in pose.items():
        assert a.err(previous, np.array([b.matrix for b in bpy.data.objects[n].pose.bones])) < 2e-5
    for n, previous in gear.items():
        assert a.err(previous, bpy.data.objects[n].matrix_world) < 2e-5
    rows.append({'name': name, 'path': str(dest), 'sha256': sha(dest), 'frame': 1, 'direction': list(direction), 'target': list(target), 'ortho_m': scale})
    (H/'progress.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    print('## Close-up complete', name, flush=True)
counts = a.verify_protected(protected)
assert sha(receipt['scene']) == receipt['scene_sha256']
(H/'receipt.json').write_text(json.dumps({'scene':receipt['scene'], 'scene_sha256':receipt['scene_sha256'], 'lighting_sha256':sha(cfg), 'images':rows, 'protected_original_data':counts, 'native_pose_and_gear_preserved':True, 'native_source_unchanged':True, 'saved_scene':False, 'purpose':'Requested static camera close-ups only; not new animation approval or export'}, indent=2), encoding='utf-8')
