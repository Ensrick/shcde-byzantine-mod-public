"""Prop-only X from frozen W: rekey one fixed shield mount, never run IK.

Rig, shovel and soil dense animation arrays must match before, after and after
saved reopen. This does not certify every-frame equipment clearance.
"""
import argparse
import copy
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

H = Path(__file__).resolve().parent
ROOT = H.parents[3]
W = H / 'out/hoplite_natural_arms_r38_w.blend'
RECIPE_W = H / 'recipe_full_w.json'
STOW = H / 'out/stow_w2.json'
PINS = {
    W: '25c408aea331c1e9052b03a6d2b9ead77fc5360a859eacb3073a1acbce1a3476',
    RECIPE_W: 'ee33f182b706294bb05020d7cf59da27e510fb12289e0144b26b14808d95e56a',
    H / 'out/build_w.json': '2bdc1c3f611ec09670a58e81c59d936108146d6c40119a21bb272575358077dc',
    H / 'build_cycle_w.py': '13d2faaaf12c6f7bcd1a7d7241f201746601a10e634815f6354e47312708ecc6',
    H / 'motion_controller_w.py': 'c300e8d555c8c8076d20509a34eda4f2ab949c2d518af8b86afbc0c8998287d7',
    STOW: '6f058a316e92aaf269fd9c4596375bbe2335999c5cc228730dfb457c948aa3ef',
    H / 'probe_shield_stow_w2.py': '62467795f797331f19fb056f92501f9d125f3dc33c5948fd71c7ded37f779686',
    H / 'out/stow_w2_frame257.blend': '3036a65e9950b461cf24ce25b7b71acca0b4261f33c0566173ed5fd3295c8058',
}
OWNERS = ('Shared_Humanoid_CC0_Rig', 'B3_Shovel', 'B3_Soil_Lump')
SHIELD = 'Byzantine_Left_Forearm_Shield'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pin(path):
    path = Path(path).resolve()
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def animation_arrays(name):
    obj = bpy.data.objects[name]
    data = obj.animation_data
    if data is None or data.action is None or data.nla_tracks or data.drivers:
        raise ValueError('Dense single action without NLA/drivers required: '+name)
    rows = []
    for curve in sorted(data.action.fcurves, key=lambda c: (c.data_path, c.array_index)):
        if curve.modifiers:
            raise ValueError('Unexpected curve modifier: '+name)
        points = []
        for point in curve.keyframe_points:
            points.append({'co': list(point.co), 'handle_left': list(point.handle_left),
                           'handle_right': list(point.handle_right), 'interpolation': point.interpolation,
                           'handle_left_type': point.handle_left_type, 'handle_right_type': point.handle_right_type,
                           'easing': point.easing, 'type': point.type,
                           'amplitude': point.amplitude, 'back': point.back, 'period': point.period})
        rows.append({'data_path': curve.data_path, 'array_index': curve.array_index,
                     'extrapolation': curve.extrapolation, 'mute': curve.mute, 'points': points})
    return {'action_name': data.action.name, 'blend_type': data.action_blend_type,
            'action_influence': data.action_influence, 'extrapolation': data.action_extrapolation,
            'curves': rows}


def summarize(arrays):
    return {name: {'stable_channel_array_sha256': digest(value), 'action_name': value['action_name'],
                   'curve_count': len(value['curves']),
                   'key_counts': sorted({len(c['points']) for c in value['curves']})}
            for name, value in arrays.items()}


def merr(a, b):
    return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))


p = argparse.ArgumentParser()
p.add_argument('--out-scene', default=str(H / 'out/hoplite_natural_arms_r38_x.blend'))
p.add_argument('--out-recipe', default=str(H / 'recipe_full_x.json'))
p.add_argument('--out-report', default=str(H / 'out/rebind_shield_x.json'))
a = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
native, recipe_path, report_path = [Path(x).resolve() for x in (a.out_scene, a.out_recipe, a.out_report)]
for path in (native, recipe_path, report_path):
    if path.exists():
        raise ValueError('Fresh X output required: '+path.relative_to(ROOT).as_posix())
for path, expected in PINS.items():
    if sha(path) != expected:
        raise ValueError('Frozen W/W2 input changed: '+path.relative_to(ROOT).as_posix())
stow = json.loads(STOW.read_bytes())
for flag in ('four_pose_stow_geometry_passed', 'original_raw_asset_fingerprints_unchanged',
             'sampled_native_body_and_contact_preserved', 'completed'):
    if stow[flag] is not True:
        raise ValueError('W2 proof incomplete: '+flag)
for relative, expected in stow['source_pins'].items():
    if sha(ROOT / relative) != expected:
        raise ValueError('Frozen W2 provenance changed: '+relative)
if stow['script_sha256'] != PINS[H / 'probe_shield_stow_w2.py']:
    raise ValueError('W2 script lineage changed')
mount = Matrix(stow['mount_proposal']['proposed_spine02_mount'])
R = json.loads(RECIPE_W.read_bytes())
X = copy.deepcopy(R)
X['action_name'] = 'Hoplite_Natural_Arms_R38_X'
X['prop_rebinding_only'] = True
X['body_motion_base'] = {'native': pin(W), 'recipe': pin(RECIPE_W), 'build_receipt': pin(H / 'out/build_w.json'),
                         'builder': pin(H / 'build_cycle_w.py'), 'controller': pin(H / 'motion_controller_w.py')}
X['shield_stow_reference'] = pin(STOW)
X['shield_stow_status'] = 'DECLARED_FIXED_PROP_STATION_CANDIDATE_UNAPPROVED'
X['prop_rebinding_script'] = pin(__file__)
X['body_tool_soil_action_names_preserved'] = True
recipe_path.write_text(json.dumps(X, indent=2)+'\n', encoding='utf-8')
bpy.ops.wm.open_mainfile(filepath=str(W))
scene = bpy.context.scene
if scene.get('hoplite_motion_recipe_sha256') != PINS[RECIPE_W] or scene.get('hoplite_motion_scope') != 'complete':
    raise ValueError('W native recipe/scope binding changed')
count = round(R['duration']*R['fps']*R['native_samples_per_frame'])+1
times = [1+j/R['native_samples_per_frame'] for j in range(count)]
before = {name: animation_arrays(name) for name in OWNERS}
for name, value in before.items():
    for curve in value['curves']:
        if len(curve['points']) != count or any(abs(point['co'][0]-t)>1e-6 for point,t in zip(curve['points'],times)):
            raise ValueError('Frozen dense W key coverage changed: '+name)
rig, shield = bpy.data.objects[OWNERS[0]], bpy.data.objects[SHIELD]
if shield.parent is not None or shield.constraints:
    raise ValueError('W shield must be an unconstrained unparented keyed prop')
shield.animation_data_clear()
shield.rotation_mode = 'QUATERNION'
previous = None
max_mount_error = 0.0
for frame in times:
    scene.frame_set(math.floor(frame), subframe=frame%1)
    spine = rig.matrix_world @ rig.pose.bones['spine_02'].matrix
    shield.matrix_world = spine @ mount
    bpy.context.view_layer.update()
    q = shield.rotation_quaternion.copy()
    if previous is not None and q.dot(previous)<0:
        q.negate()
        shield.rotation_quaternion = q
    previous = q.copy()
    max_mount_error = max(max_mount_error, merr(spine.inverted() @ shield.matrix_world, mount))
    for channel in ('location', 'rotation_quaternion', 'scale'):
        shield.keyframe_insert(data_path=channel, frame=frame, group=SHIELD)
action = shield.animation_data.action
action.name = X['action_name']+'_'+SHIELD
shield_action_name = action.name
for curve in action.fcurves:
    for point in curve.keyframe_points:
        point.interpolation = 'LINEAR'
scene.frame_set(1)
after = {name: animation_arrays(name) for name in OWNERS}
if before != after or max_mount_error>2e-5:
    raise ValueError('Prop rebind changed protected curves or lost fixed mount')
scene['hoplite_motion_status'] = 'COMPLETE_REVIEW_CANDIDATE_AUTHOR_PENDING'
scene['hoplite_motion_scope'] = 'complete'
scene['hoplite_motion_recipe_sha256'] = sha(recipe_path)
scene['hoplite_declared_shield_stow_sha256'] = PINS[STOW]
scene['hoplite_prop_rebinding_only'] = True
scene['hoplite_body_motion_base_sha256'] = PINS[W]
bpy.ops.wm.save_as_mainfile(filepath=str(native))
native_pin = pin(native)
bpy.ops.wm.open_mainfile(filepath=str(native))
saved = {name: animation_arrays(name) for name in OWNERS}
if before != saved:
    raise ValueError('Saved reopen changed protected dense curve arrays')
report = {
    'schema': 'hoplite_r38_prop_only_rebind_x/1',
    'scope': 'Only shield transform channels rekeyed. No IK or body/tool/soil animation edits; no full equipment or author approval.',
    'inputs': [pin(path) for path in PINS]+[pin(__file__)],
    'body_tool_soil_arrays_before': summarize(before),
    'body_tool_soil_arrays_after': summarize(after),
    'body_tool_soil_arrays_saved_reopened': summarize(saved),
    'all_protected_channel_arrays_bit_identical': True,
    'protected_action_names_unchanged': True,
    'native_half_frame_keys': count,
    'shield_action': shield_action_name,
    'fixed_spine02_mount': [list(row) for row in mount],
    'maximum_keyed_mount_matrix_error': max_mount_error,
    'body_motion_base': X['body_motion_base'],
    'saved_native': native_pin,
    'recipe': pin(recipe_path),
    'author_approved': False, 'installed': False,
    'limitations': ['W2 was reviewed in four static native views. Full X all-frame surfaces remain independently pending.',
                    'The left-offset curved shield has a lower-back air gap; fixed mounting is not an author style approval.'],
}
report_path.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
for path, expected in PINS.items():
    if sha(path)!=expected:
        raise ValueError('Frozen W/W2 input changed during extraction')
print('R38_PROP_ONLY_X_SAVED', native_pin, pin(recipe_path), pin(report_path), flush=True)
