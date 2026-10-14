"""A slow single scan from four actual V6 poses; no model or grasp edits.

The rejected original action remains intact. Every body channel uses the same
phase blend. Native game timing, fresh cape and author acceptance stay separate.
"""
import bpy, sys, json, hashlib, math
from pathlib import Path
import numpy as np
from mathutils import Quaternion, Euler

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
INSPECTION = OWN.parent
sys.path[:0] = [str(REPO/'art/tools'), str(REPO/'art/lord/varangian_base/skirt_restore_r29'),
               str(REPO/'art/lord/varangian_base/arm_reset_r26'),
               str(REPO/'art/lord/varangian_base/carry_skirt_r28'), str(INSPECTION)]
import anim_cookbook as ac, gear_kit as gk
from model_signature import signature, digest
from guard import source_guard
from clavicle_guard import check_clavicles
from build_v3 import constraint_seal, matrix, pose
SOURCE_SHA = '302f133c65212456fbdd84064315d327b2aa9edd2430d3c8e0f727d538e1b050'
NAME = 'Lord_R39_Inspection_Slow_Scan_R1'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
out = Path(sys.argv[sys.argv.index('--')+1])
out.mkdir(parents=True, exist_ok=False)
source = Path(bpy.data.filepath)
assert sha(source) == SOURCE_SHA
scene = bpy.context.scene
body = bpy.data.objects['Shared_Humanoid_CC0_Rig']
arms = bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
rawarm = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
mace = bpy.data.objects['Lord_Mace']
original = body.animation_data.action
assert original.name == 'Lord_R39_Building_Inspection' and NAME not in bpy.data.actions
original_name = original.name
object_names = [o.name for o in (body, arms, rawarm, mace)]
reset = json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text(encoding='utf-8'))
profile = json.loads(arms['R28_CLAVICLE_PROFILE'])
scene.frame_set(0); bpy.context.view_layer.update()
source_guard(arms, rawarm, reset); check_clavicles(arms, profile)
before = signature()
def main_body_structure():
    return digest(dict(rest=[(b.name,b.parent.name if b.parent else None,matrix(b.matrix_local),b.inherit_scale,b.use_inherit_rotation,b.use_deform) for b in body.data.bones],
        pose=[(p.name,p.rotation_mode,list(p.location),list(p.scale),list(p.rotation_euler),list(p.rotation_quaternion),list(p.lock_location),list(p.lock_rotation),list(p.lock_scale)) for p in body.pose.bones]))
body_structure = main_body_structure()
def protected_categories(actual):
    for category in ('meshes', 'materials', 'bindings'):
        assert actual[category] == before[category], ('Protected category changed', category)
    # The helper's armature digest also includes the active action name. Only
    # main-body binding changes; its complete rest/entry-pose/locks remain exact.
    assert {n:v for n,v in actual['armatures'].items() if n != body.name} == {n:v for n,v in before['armatures'].items() if n != body.name}
    assert main_body_structure() == body_structure, 'Main-body structure/entry pose changed'
seals = {o.name: constraint_seal(o) for o in bpy.data.objects if o.type == 'ARMATURE'}
fists = {o.name: {p.name: matrix(p.matrix_basis) for p in o.pose.bones
                   if any(x in p.name for x in ('thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))}
         for o in (body, arms)}
assert len(fists[arms.name]) == 40
held_arm = pose(arms)
grasp = np.asarray(mace.matrix_world.inverted() @ arms.matrix_world @ arms.pose.bones['hand_l'].matrix)
targets = {}
for f in (0., 23., 30.5, 135.):
    scene.frame_set(int(f), subframe=f%1); bpy.context.view_layer.update()
    targets[f] = pose(body)
assert targets[0.] == targets[135.], 'Source recovery is not exact'
lower_names = {'root','pelvis','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r','ball_l','ball_r'}
lower_names.update(n for n in targets[0.] if n.startswith('VG_ANAT_LEG_'))
lower_names.intersection_update(targets[0.])
assert len(lower_names) >= 10
lower_pose = {n: targets[0.][n] for n in lower_names}
assert all({n: target[n] for n in lower_names} == lower_pose for target in targets.values()), 'Source targets change fixed lower body'

def ease(t):
    return t*t*t*(t*(t*6.-15.)+10.)

def phase(f):
    if f <= 75: return 0., 23., ease(f/75.)
    if f <= 105: return 23., 23., 0.
    if f <= 195: return 23., 30.5, ease((f-105.)/90.)
    if f <= 225: return 30.5, 30.5, 0.
    return 30.5, 135., ease((f-225.)/60.)

keys = {}
last_eulers = {}
def key(path, values, f):
    for i, v in enumerate(values): keys.setdefault((path, i), []).extend([f, float(v)])

body.animation_data.action = None
assert all(track.mute for track in body.animation_data.nla_tracks), 'Unexpected active source NLA'
for f in np.arange(0., 285.01, .5):
    left, right, blend = phase(float(f))
    for p in body.pose.bones:
        a, b = targets[left][p.name], targets[right][p.name]
        assert a['mode'] == b['mode'] == p.rotation_mode
        for prop in ('location', 'scale'):
            av, bv = a[prop], b[prop]
            value = av if av == bv else [x + blend*(y-x) for x, y in zip(av, bv)]
            setattr(p, prop, value)
        rot = 'q' if p.rotation_mode == 'QUATERNION' else 'e'
        if a[rot] == b[rot]:
            value = a[rot]
        else:
            qa = Quaternion(a['q']) if rot == 'q' else Euler(a['e'], p.rotation_mode).to_quaternion()
            qb = Quaternion(b['q']) if rot == 'q' else Euler(b['e'], p.rotation_mode).to_quaternion()
            q = qa.slerp(qb, float(blend))
            value = q if rot == 'q' else q.to_euler(p.rotation_mode, last_eulers.get(p.name))
        if rot == 'q': p.rotation_quaternion = value
        else:
            p.rotation_euler = value
            last_eulers[p.name] = p.rotation_euler.copy()
        prefix = f'pose.bones["{p.name}"].'
        key(prefix+'location', p.location, f); key(prefix+'scale', p.scale, f)
        key(prefix+('rotation_quaternion' if rot == 'q' else 'rotation_euler'),
            p.rotation_quaternion if rot == 'q' else p.rotation_euler, f)
    bpy.context.view_layer.update()
    source_guard(arms, rawarm, reset); check_clavicles(arms, profile)
    assert pose(arms) == held_arm, 'Static arm carry changed'

action = ac.write_keys(NAME, body, keys); action.use_fake_user = True
scene.frame_start = 0; scene.frame_end = 285; scene.render.fps = 60; scene.render.fps_base = 1
scene.frame_set(0); bpy.context.view_layer.update()
after = signature()
protected_categories(after)
assert {n: after['actions'].get(n) for n in before['actions']} == before['actions'], 'Original actions changed'
assert set(after['actions']) - set(before['actions']) == {NAME}
candidate = out/'Lord_R39_Inspection_Slow_Scan_R1.blend'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(candidate), compress=True)
candidate_sha = sha(candidate)
bpy.ops.wm.open_mainfile(filepath=str(candidate)); scene = bpy.context.scene
body, arms, rawarm, mace = [bpy.data.objects[n] for n in object_names]
scene.frame_set(0); bpy.context.view_layer.update()
saved = signature()
protected_categories(saved)
assert {n: saved['actions'].get(n) for n in before['actions']} == before['actions']
assert body.animation_data.action.name == NAME
assert {o.name: constraint_seal(o) for o in bpy.data.objects if o.type == 'ARMATURE'} == seals
boot = bpy.data.objects['Varangian_Armour_BG']
v0, _ = gk.world_mesh(boot); ids = np.flatnonzero(v0[:,2] < v0[:,2].min()+.012)
assert len(ids) > 25
sole0 = v0[ids].copy()
head0 = np.asarray(body.matrix_world @ body.pose.bones['Head'].matrix)[:3,:3]
previous = {}; rows = []; peak = 0.
for f in np.arange(0., 285.01, .5):
    scene.frame_set(int(f), subframe=float(f%1)); bpy.context.view_layer.update()
    source_guard(arms, rawarm, reset); check_clavicles(arms, profile)
    assert pose(arms) == held_arm
    assert {n: pose(body)[n] for n in lower_names} == lower_pose, 'Saved fixed lower body changed'
    for rn, values in fists.items():
        for n, value in values.items():
            assert np.max(abs(np.asarray(bpy.data.objects[rn].pose.bones[n].matrix_basis)-value)) < 2e-6
    error = float(np.max(abs(np.asarray(mace.matrix_world.inverted() @ arms.matrix_world @ arms.pose.bones['hand_l'].matrix)-grasp)))
    assert error < 2e-5
    for p in body.pose.bones:
        q = p.matrix_basis.to_quaternion()
        if p.name in previous:
            step = math.degrees(q.rotation_difference(previous[p.name]).angle)
            step = min(step, 360.-step); peak = max(peak, step)
            assert step < 3., ('Abrupt saved half-frame rotation', f, p.name, step)
        previous[p.name] = q.copy()
    vertices, _ = gk.world_mesh(boot)
    drift = float(np.linalg.norm(vertices[ids]-sole0, axis=1).max()); assert drift < 2e-6
    head = np.asarray(body.matrix_world @ body.pose.bones['Head'].matrix)[:3,:3]
    delta = head @ np.linalg.inv(head0)
    yaw = float(np.degrees(np.arctan2(delta[1,0], delta[0,0])))
    rows.append(dict(frame=float(f), head_yaw_deg=yaw, paired_grasp_matrix_error=error, actual_sole_displacement_m=drift))
    if f % 30 == 0: print('SLOW_SCAN_SAVED_SAMPLE', f, flush=True)
assert len(rows) == 571
for low, high, sign in ((0.,75.,1), (105.,195.,-1), (225.,285.,1)):
    values = [r['head_yaw_deg'] for r in rows if low <= r['frame'] <= high]
    assert min(sign*(b-a) for a,b in zip(values,values[1:])) > -.0001, ('Head scan reverses within a glance',low,high)
speeds = [abs(b['head_yaw_deg']-a['head_yaw_deg'])*120. for a,b in zip(rows,rows[1:])]
for low, high in ((75.,105.), (195.,225.)):
    plateau = [r['head_yaw_deg'] for r in rows if low <= r['frame'] <= high]
    assert max(plateau)-min(plateau) < .0001, 'Look pause changed'
for f in (286,315,405):
    scene.frame_set(f); bpy.context.view_layer.update()
    assert pose(body) == targets[135.], ('Saved recovery does not hold', f)
assert sha(source) == SOURCE_SHA and sha(candidate) == candidate_sha
report = dict(status='COMPLETE saved temporal correction; production pixels, cape and author verdict pending',
    source=str(source), source_sha256=SOURCE_SHA, candidate=str(candidate), candidate_sha256=candidate_sha,
    recipe_sha256=sha(__file__), action=NAME, fps=60, frames=[0,285], duration_seconds=4.75,
    source_pose_frames=[0,23,30.5,135], original_active_action_preserved=original_name,
    protected_categories=['meshes','materials','bindings','armatures','all_original_actions','all_native_constraints','original_fists','static_arm_carry'],
    motion_samples=len(rows), actual_sole_vertices=len(ids), maximum_half_frame_joint_step_deg=peak,
    head_max_yaw_speed_deg_per_second=max(speeds), monotonic_excursion_phases=[[0,75],[105,195],[225,285]],
    rows=rows, pauses_frames=[[75,105],[195,225]], post_action_hold_frames=[286,315,405],
    limitations='All571 half-frame native guard, fists, two-hand relative grip, actual equipped sole and angular-continuity checks. No complete contact/containment audit or cape. 4.75s review timing is not approved native2.25s mapping. Original inspection and R38 walking assets unchanged.')
(out/'RESULT.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print('SLOW_SCAN_COMPLETE', candidate, candidate_sha, flush=True)
