"""Freeze/reopen the current equipped Lord and measure it without changing motion.

All assembled third-party geometry stays in the git-ignored local review blend.
No atlas, installation or desktop interaction. Audit findings are diagnostics,
not approval. No borrowed unit's palm calibration is treated as Lord evidence.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
LORD = HERE.parent
ART = LORD.parent
OUT = HERE / 'r0_baseline'
OUT.mkdir(exist_ok=True)
sys.path[:0] = [str(LORD / 'helmet_mask'), str(LORD), str(ART / 'tools'),
               str(ART / 'hoplite' / 'actions'), str(ART / 'hoplite' / 'sprites')]
import anim_cookbook as ac
import b1_common as b1
import gear_kit as gk
import render_sprites as rs
from carrier_slots import Sample, validate_contract, native_slot
import gear
import costume
import mace

mode = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'audit'
assert mode in ('assemble', 'audit', 'stills')
scene = bpy.context.scene
rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
root = bpy.data.objects['Shared_Humanoid_Height']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2), encoding='utf8')


def action_fingerprint(action):
    rows = [(fc.data_path, fc.array_index,
             [(list(k.co), k.interpolation) for k in fc.keyframe_points])
            for fc in ac.channelbag(action).fcurves]
    return hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


contract = validate_contract()
actions = {name: action_fingerprint(bpy.data.actions[name])
           for name in contract['action_frames']}
if mode == 'assemble':
    inputs = [Path(bpy.data.filepath), Path(__file__), LORD / 'carrier_slots.py',
              LORD / 'helmet_mask' / 'gear.py', LORD / 'helmet_mask' / 'costume.py',
              LORD / 'helmet_mask' / 'mace.py', gear.SOURCE,
              ART / 'cataphract' / 'gear' / '_source' / 'prepared' / 'ornate_mace.blend',
              ART / 'cataphract' / 'gear' / 'cat_gear.py', ART / 'tools' / 'gear_kit.py',
              ART / 'tools' / 'anim_cookbook.py', ART / 'hoplite' / 'sprites' / 'render_sprites.py',
              ART / 'hoplite' / 'sprites' / 'sprite_config.json',
              ART / 'hoplite' / 'actions' / 'b1_common.py']
    hashes = {str(p.relative_to(ART.parent)): sha(p) for p in inputs}
    gear.install()
    costume.install()
    mace.install()
    assert actions == {name: action_fingerprint(bpy.data.actions[name]) for name in actions}
    ac.play(rig, bpy.data.actions['Lord_Rough_Calm_Walk'])
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    path = OUT / 'Lord_Equipped_Baseline.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    write('manifest.json', {'status': 'unapproved equipped baseline; no motion edits',
          'scene': str(path.relative_to(ART.parent)), 'scene_sha256': sha(path),
          'inputs': hashes, 'actions': actions, 'slot_contract': contract,
          'environment': {'CATAPHRACT_MACE': mace.cat_gear.MACE['source'],
                          'helmet_radial': gear.RADIAL_SCALE, 'helmet_height': gear.HEIGHT_SCALE,
                          'helmet_top': gear.TOP_Z, 'mace_rest_tilt': mace.REST_TILT},
          'native_guard_slot': 171, 'native_guard_action_frame': native_slot(171).frame,
          'allowed_changes': 'none: local assembly and diagnostics only'})
    print('## Lord baseline assembled; six actions unchanged', flush=True)
    raise SystemExit(0)

manifest = json.loads((OUT / 'manifest.json').read_text())
assert sha(bpy.data.filepath) == manifest['scene_sha256']
assert actions == manifest['actions']
for path, expected in manifest['inputs'].items():
    assert sha(ART.parent / path) == expected, ('input changed', path)
held = bpy.data.objects['Lord_Drawn_Spathion']
held_basis = held.matrix_basis.copy()
right_ik = rig.pose.bones['hand_r'].constraints['Lord_Mace_Right_Hand']
left_ik = rig.pose.bones['hand_l'].constraints['Lord_Mace_Left_Hand']


def pose(action, frame, facing=3):
    armed = action in ('Lord_Rough_Armed_Walk', 'Lord_Rough_Melee', 'Lord_Rough_Defeat')
    dropped = action == 'Lord_Rough_Defeat' and frame >= 21
    armed = armed and not dropped
    for name, visible in [('Lord_Drawn_Spathion', armed),
                          ('Lord_Sheathed_Spathion', not armed and not dropped),
                          ('Lord_Dropped_Spathion', dropped)]:
        obj = bpy.data.objects[name]
        obj.hide_render = obj.hide_viewport = not visible
    grip = armed and not (action == 'Lord_Rough_Defeat' and frame >= 9)
    right_ik.influence = left_ik.influence = int(grip)
    angle = mace._melee_angle(frame) if action == 'Lord_Rough_Melee' else mace.REST_TILT
    held.matrix_basis = (held_basis @ Matrix.Translation((0, 0, 1)) @
                        Matrix.Rotation(math.radians(angle), 4, 'X') @
                        Matrix.Translation((0, 0, -1)))
    ac.play(rig, bpy.data.actions[action])
    scene.frame_set(math.floor(frame), subframe=frame % 1)
    root.rotation_euler.z = b1.facing_turn(facing)
    bpy.context.view_layer.update()
    return grip


def point(name):
    return rig.matrix_world @ rig.pose.bones[name].head


def hand_region(side):
    obj = bpy.data.objects['Male_Peasant_Arms']
    group_names = {g.index: g.name for g in obj.vertex_groups}
    ids = [v.index for v in obj.data.vertices
           if sum(g.weight for g in v.groups if group_names[g.group].endswith('_' + side)
                  and ('hand' in group_names[g.group] or any(s in group_names[g.group]
                       for s in ('thumb', 'index', 'middle', 'ring', 'pinky')))) > .5]
    assert ids, ('empty hand region', side)
    return obj, ids


if mode == 'audit':
    hands = {side: hand_region(side) for side in 'lr'}
    fingers = [p for p in rig.pose.bones if any(s in p.name.lower()
               for s in ('thumb', 'index', 'middle', 'ring', 'pinky'))]
    assert fingers, 'No finger bones selected; protection check unavailable'
    rows = []
    for action, count in contract['action_frames'].items():
        for frame in np.arange(1, count + .01, .5):
            grip = pose(action, float(frame))
            row = {'action': action, 'frame': float(frame), 'gripping': grip}
            all_matrices = [v for p in rig.pose.bones for r in p.matrix for v in r]
            assert all(math.isfinite(v) for v in all_matrices), (action, frame)
            finger_before = {p.name: list(p.matrix_basis) for p in fingers}
            # FK evaluation must preserve the same finger locals; this does not
            # certify hand-surface strain or the placement of the haft in the fist.
            right_ik.influence = left_ik.influence = 0
            bpy.context.view_layer.update()
            assert all(list(p.matrix_basis) == finger_before[p.name] for p in fingers)
            right_ik.influence = left_ik.influence = int(grip)
            bpy.context.view_layer.update()
            row['limb_length_delta_mm'] = max(abs(p.length - p.bone.length) * 1000
               for p in rig.pose.bones if p.name.startswith(('upperarm_', 'lowerarm_', 'thigh_', 'calf_')))
            row['sides'] = {}
            shaft_a = held.matrix_world @ Vector((0, 0, 1))
            shaft_b = held.matrix_world @ Vector((0, 0, 1 + mace.LEFT_GRIP_Z - mace.RIGHT_GRIP_Z))
            shaft_axis = (shaft_a - shaft_b).normalized()
            for side in 'lr':
                s, e, w = [point(n + '_' + side) for n in ('upperarm', 'lowerarm', 'hand')]
                hand = rig.pose.bones['hand_' + side]
                knuckle = rig.matrix_world @ hand.tail
                obj, ids = hands[side]
                co, _ = gk.world_mesh(obj)
                assert len(co) == len(obj.data.vertices), 'Hand topology changed; IDs invalid'
                target = shaft_a if side == 'r' else shaft_b
                hand_dist = np.linalg.norm(co[ids] - np.asarray(target), axis=1)
                delta = w - shaft_a
                axis_distance = (delta - shaft_axis * delta.dot(shaft_axis)).length
                row['sides'][side] = {
                    'elbow_flex_unsigned_deg': math.degrees((e-s).angle(w-e)),
                    'forearm_to_hand_bone_deg': math.degrees((w-e).angle(knuckle-w)),
                    'wrist_to_haft_infinite_axis_mm': axis_distance * 1000,
                    'nominal_grip_to_nearest_hand_surface_mm': float(hand_dist.min() * 1000),
                    'hand_vertices': len(ids)}
            feet, _ = gk.world_mesh(bpy.data.objects['Male_Peasant_Feet'])
            row['boot_min_z_m'] = float(feet[:, 2].min())
            rows.append(row)
    summary = {
        'status': 'diagnostic baseline, not certified or author-approved',
        'scene_sha256': manifest['scene_sha256'], 'samples': len(rows),
        'action_count': len(actions), 'slot_contract': contract,
        'finite_transforms_samples': len(rows), 'unchanged_finger_local_samples': len(rows),
        'finger_bones': len(fingers),
        'max_limb_length_delta_mm': max(r['limb_length_delta_mm'] for r in rows),
        'ik_constraints': [{'side': s, 'chain_count': c.chain_count,
                            'pole_target': c.pole_target.name if c.pole_target else None,
                            'use_stretch': c.use_stretch} for s,c in [('r',right_ik),('l',left_ik)]],
        'untested': ['Lord palm and anatomical wrist calibration', 'signed elbow hinge validity',
                     'true grasp and wrist exclusion volume', 'hand mesh strain',
                     'equipment/body collision and containment', 'foot plant drift and balance',
                     'all-facing clearance', 'live carrier timing'], 'samples_detail': rows}
    write('audit.json', summary)
    print('## Lord diagnostic audit', len(rows), 'keyed/half samples; untested checks explicit', flush=True)
    raise SystemExit(0)

audit = json.loads((OUT / 'audit.json').read_text())
assert audit['scene_sha256'] == manifest['scene_sha256']
cfg = json.loads((ART / 'hoplite' / 'sprites' / 'sprite_config.json').read_text())
rs.setup_render(cfg, 12)
rs.setup_lights(cfg, cfg['lighting']['preset'])
for obj in bpy.data.objects:
    if obj.type == 'MESH' and ('ground' in obj.name.lower() or obj.name == 'Ground'):
        obj.hide_render = True
team_srgb = (.90, .176, .137)
# The game multiplies its unlit color texture by the team color. Preview that
# color on the 3D material by converting the team factor into linear space;
# treating the sRGB factor as linear made the red cloth misleadingly pink.
team_rgb = tuple(v / 12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in team_srgb)
for material in bpy.data.materials:
    if material.get('lord_team_colour'):
        shader = material.node_tree.nodes.get('Principled BSDF')
        colour = shader.inputs['Base Color'].default_value[:]
        shader.inputs['Base Color'].default_value = (*(colour[i]*team_rgb[i] for i in range(3)), 1)
cam = gk.ensure_camera('Lord_Baseline_Review')
scene.camera = cam
guard_sample = native_slot(171)
pose(guard_sample.action, guard_sample.frame, guard_sample.facing)
right = point('hand_r')
left = point('hand_l')
mid = (right + left) * .5
views = {
    'front': ((0,-6,1.1),(0,0,.89),2.35),
    'right_side': ((-6,0,1.1),(0,0,.89),2.35),
    'left_side': ((6,0,1.1),(0,0,.89),2.35),
    'back': ((0,6,1.1),(0,0,.89),2.35),
    'threequarter': ((-4,-6,1.8),(0,0,.89),2.35),
    'grips_front': ((mid.x,-5,mid.z),tuple(mid),.78),
    'grips_side': ((-5,mid.y,mid.z),tuple(mid),.78)}
paths = []
folder = OUT / 'frames'
folder.mkdir(exist_ok=True)
for name,(loc,target,ortho) in views.items():
    cam.location = loc
    cam.rotation_euler = (Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale = ortho
    path = folder / (name + '.png')
    gk.render_png(cam,path,(420,520))
    paths.append(str(path.relative_to(ART.parent)))
    print('## Lord baseline still', name, flush=True)
target_z = (128-80)/(72*math.cos(math.radians(30)))
native = gk.game_camera(target=(0,0,target_z),ortho=256/72,name='Lord_Baseline_Game')
path = folder / 'game.png'
gk.render_png(native,path,(256,256))
paths.append(str(path.relative_to(ART.parent)))
assert actions == {name: action_fingerprint(bpy.data.actions[name]) for name in actions}
assert sha(bpy.data.filepath) == manifest['scene_sha256']
write('render.json', {'scene_sha256':manifest['scene_sha256'],
      'renderer':'Cycles CPU 12 samples; no denoise; Standard/None; hoplite-b lights',
      'team_preview':'3D material tint; sRGB team factor converted to linear; red; source unchanged',
      'action':guard_sample.action,'frame':guard_sample.frame,'native_slot':171,
      'status':'unchanged standing guard baseline for review; no animation loop or new sprites',
      'files':paths})
print('## Lord baseline stills complete', flush=True)
