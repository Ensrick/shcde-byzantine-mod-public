"""Guarded R17 starting-pose still: apply a fitted pose to the sleeve-joined R16 scene, gate, optionally save, render.

Usage: blender -b ../../sleeve_join_r1/out/r16_sleeve_join.blend --python render_still.py -- POSE.json EXPECTED_FK.json OUTDIR TAG [save]
Gates (any failure refuses before saving/rendering): frozen profile/skins (sleeves = frozen sleeve join),
native anatomy, Blender/FK match, actual palm/shaft contacts, both hands' full matrices relative to the
shovel equal to the R16 (= R14) grasp, elbows clear of the head. Cameras use the R16 focus so frames align.
"""
import bpy, sys, json, math, hashlib
from pathlib import Path
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
A = H.parent
R13 = A / 'dig_complete_r13'
R14 = A / 'dig_grip_r14'
sys.path[:0] = [str(H)]
from contact_guard_r17 import ContactGuardR17

PRINTS_SHA = '174aee5940450c83100ce51181bc4cdfee793fd496b640fe2023ce17c0621786'
R16_FOCUS = Vector((-0.149877667427063, -0.325516939163208, 0.9498326778411865))
argv = sys.argv[sys.argv.index('--') + 1:]
pose_path, fk_path, out, tag = Path(argv[0]), Path(argv[1]), Path(argv[2]), argv[3]
save = len(argv) > 4 and argv[4] == 'save'
out.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.frame_set(1)
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
source = Path(bpy.data.filepath)
sourcehash = hashlib.sha256(source.read_bytes()).hexdigest()
g = ContactGuardR17(rig, R14 / 'surface_calibration.json', PRINTS_SHA)
g.check()
for o in bpy.data.objects:
    if o.animation_data:
        o.animation_data.action = None
        for track in o.animation_data.nla_tracks:
            track.mute = True
pose = json.loads(pose_path.read_text())
tool = Matrix(pose['tool'])
mount = Matrix(json.loads((R13 / 'out/cycle_checks.json').read_text())['equipment']['shield_mount'])


def apply():
    for n, v in g.profile['reference_basis'].items():
        rig.pose.bones[n].matrix_basis = Matrix(v)
    for n, v in pose['body'].items():
        rig.pose.bones[n].rotation_euler = [math.radians(x) for x in v['euler']]
        rig.pose.bones[n].location = v.get('location', [0, 0, 0])
    bpy.data.objects['B3_Shovel'].matrix_world = rig.matrix_world @ tool


g.attempt_pose(apply)
bpy.context.view_layer.update()
bpy.data.objects['Byzantine_Left_Forearm_Shield'].matrix_world = rig.matrix_world @ rig.pose.bones['spine_02'].matrix @ mount
for o in bpy.data.objects:
    if o.name.startswith('B3_Soil'):
        o.hide_render = True
expected = json.loads(fk_path.read_text())
fk_err = 0
for n, m in expected.items():
    err = max(abs(rig.pose.bones[n].matrix[i][j] - m[i][j]) for i in range(4) for j in range(4))
    fk_err = max(fk_err, err)
    assert err < .001, ('Blender/FK mismatch', n, err)
contacts = g.require_dig_contacts()
assert contacts['r']['actual_palm_facing'] > .80
shovel = rig.matrix_world.inverted() @ bpy.data.objects['B3_Shovel'].matrix_world
lock = {}
for s in 'lr':
    rel = shovel.inverted() @ rig.pose.bones['hand_' + s].matrix
    ref = Matrix(pose['locked_grip']['hand_rel_tool'][s])
    lock[s] = max(abs(rel[i][j] - ref[i][j]) for i in range(4) for j in range(4))
    assert lock[s] < 1e-5, ('Grip relative to shovel changed', s, lock[s])
head = rig.pose.bones['Head'].head
elbows = {s: rig.pose.bones['lowerarm_' + s].head for s in 'lr'}
for s in 'lr':
    assert (elbows[s] - head).length > .20, 'Elbow crowds head ' + s
blade = shovel @ Vector((0, 0, 1.3))
anatomy = g.observation()
if save:
    rig['r17_review_scope'] = 'R17 starting pose: R14 grasp locked relative to shovel; body/arms/stance retuned; sleeve_join_r1; author review pending; no motion accepted.'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / f'hoplite_dig_start_{tag}.blend'), compress=True)
cam = scene.camera
scene.render.resolution_x = scene.render.resolution_y = 640
scene.render.resolution_percentage = 100
scene.cycles.samples = 24
scene.render.threads_mode = 'FIXED'
scene.render.threads = 2
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == 'OPTIX'
scene.cycles.device = 'GPU'
for name, offset in [('front', (0, -4, .5)), ('right', (-4, 0, .5)), ('oblique', (-2, -4, 1.1)), ('left', (4, -.6, .6))]:
    off = Vector(offset)
    cam.location = R16_FOCUS + off
    cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
    cam.data.ortho_scale = 1.12 if name != 'left' else 1.3
    scene.render.filepath = str(out / f'{tag}_{name}.png')
    bpy.ops.render.render(write_still=True)
off = Vector((-2.8, -4, 1.5))
cam.location = Vector((-.15, -.25, .72)) + off
cam.rotation_euler = (-off).to_track_quat('-Z', 'Y').to_euler()
cam.data.ortho_scale = 2.05
scene.render.filepath = str(out / f'{tag}_full.png')
bpy.ops.render.render(write_still=True)
assert hashlib.sha256(source.read_bytes()).hexdigest() == sourcehash, 'Source scene changed'
pb = rig.pose.bones
mets = {s: {'elbow_minus_shoulder_z_m': (elbows[s] - pb['upperarm_' + s].head).z} for s in 'lr'}
(out / f'{tag}_checks.json').write_text(json.dumps({
    'source': str(source), 'source_sha256': sourcehash, 'pose': str(pose_path), 'saved': save,
    'native_anatomy': anatomy, 'actual_contacts': contacts, 'grip_relative_to_shovel_max_error': lock,
    'blender_fk_max_error': fk_err, 'blade_tip_rig_space': list(blade), 'elbows': mets,
    'author_approved': False, 'installed': False,
    'scope': 'Single starting pose only; no complete-loop acceptance, shared bank, sprites or installation'}, indent=2) + '\n')
print('R17_STILL_RENDERED', tag, json.dumps(lock), 'fk', fk_err, 'blade', list(blade), flush=True)
