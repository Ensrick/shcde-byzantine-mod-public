"""Separate upright rest pose, preserved fists, and rigid hand-relative equipment."""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1]
sys.path.insert(0, str(ART / 'tools'))
import anim_cookbook as ac


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


fit = module('native_fit', HERE.parent / 'mounted_posture_r14/fit.py')
orientation = module('r5_orientation', HERE.parent / 'equipment_fit_r5/orientation.py')
P = 'mixamorig:'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def put(keys, path, values):
    for i, value in enumerate(values):
        keys[(path, i)] = [1, value, 270, value]


def copy_object(old, name):
    new = old.copy()
    new.data = old.data.copy()
    new.name = name
    bpy.context.scene.collection.objects.link(new)
    matrix = old.matrix_world.copy()
    new.parent = None
    new.animation_data_clear()
    new.constraints.clear()
    new.delta_location = new.delta_rotation_euler = (0, 0, 0)
    new.delta_rotation_quaternion = (1, 0, 0, 0)
    new.delta_scale = (1, 1, 1)
    new.matrix_world = matrix
    new.hide_render = new.hide_viewport = False
    new.hide_set(False)
    return new


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--shield-bank', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert sha(args.source) == '9f45bd22b658e626cdd15c4ea7a9dc3167de96f746221b9d7fa34a8bd92daee9'
    donor_path = ART / 'shared_humanoid/assets/UAL1_Standard.glb'
    assert sha(donor_path) == '69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997'
    args.out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads((args.source.parent / 'fit.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    original_actions = [a.name for a in bpy.data.actions]
    for action in bpy.data.actions:
        action.use_fake_user = True
    fists = {b.name: b.rotation_quaternion.copy() for b in rig.pose.bones
             if 'Hand' in b.name and not b.name.endswith('Hand')}
    hand_world = {s: fit.world(rig, rig.pose.bones[P + s + 'Hand']).copy() for s in ('Right', 'Left')}
    initial_orientation = orientation.shield_frame(receipt)
    board = bpy.data.objects[receipt['shield_objects'][0]]
    board_points, _ = fit.evaluated(board)
    assert sha(args.shield_bank) == receipt['shields_sha256']
    with bpy.data.libraries.load(str(args.shield_bank), link=False) as (available, loaded):
        loaded.objects = ['R4 shield | templar_heater | Shield_Main']
    reference_board = loaded.objects[0]
    scene.collection.objects.link(reference_board)
    fit.update()
    shield_up = (board.matrix_world @ reference_board.matrix_world.inverted()).to_3x3() @ Vector((0, 0, 1))
    bpy.data.objects.remove(reference_board, do_unlink=True)
    normal = Vector(initial_orientation['painted_normal']).normalized()
    shield_up = (shield_up - normal * shield_up.dot(normal)).normalized()
    current_basis = Matrix((normal.cross(shield_up), normal, shield_up)).transposed()
    desired_normal = Vector((.50, -.8660254, .03)).normalized()
    desired_up = (Vector((0, 0, 1)) - desired_normal * desired_normal.z).normalized()
    desired_up = Quaternion(desired_normal, math.radians(-15)) @ desired_up
    desired_basis = Matrix((desired_normal.cross(desired_up), desired_normal, desired_up)).transposed()
    shield_q = (desired_basis @ current_basis.inverted()).to_quaternion() @ hand_world['Left'].to_quaternion()

    mapping = {P + a: b for a, b in [('Hips', 'pelvis'), ('Spine', 'spine_01'),
               ('Spine1', 'spine_02'), ('Spine2', 'spine_03'), ('Neck', 'neck_01'), ('Head', 'Head')]}
    for side, suffix in (('Left', 'l'), ('Right', 'r')):
        for a, b in [('Shoulder', 'clavicle'), ('Arm', 'upperarm'), ('ForeArm', 'lowerarm'),
                     ('Hand', 'hand'), ('UpLeg', 'thigh'), ('Leg', 'calf'),
                     ('Foot', 'foot'), ('ToeBase', 'ball'), ('Toe_End', 'ball_leaf')]:
            mapping[P + side + a] = b + '_' + suffix
    before = set(bpy.data.objects)
    before_actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=str(donor_path))
    imported = set(bpy.data.objects) - before
    donor = next(o for o in imported if o.type == 'ARMATURE')
    donor_action = next(a for a in bpy.data.actions if a not in before_actions and a.name.split('.')[0] == 'Idle_Loop')
    ac.play(donor, donor_action)
    adapter = rig.copy()
    adapter.data = rig.data.copy()
    adapter.animation_data_clear()
    scene.collection.objects.link(adapter)
    for target, source in mapping.items():
        adapter.data.bones[target].name = source
    ac.retarget_action(donor, adapter, [0, 1], 'R6 | upright human-authored idle reference', move=('pelvis',))
    scene.frame_set(0)
    pose = {n: (adapter.pose.bones[s].rotation_quaternion.copy(), adapter.pose.bones[s].location.copy())
            for n, s in mapping.items()}
    for obj in [adapter, *imported]:
        bpy.data.objects.remove(obj, do_unlink=True)
    rig.animation_data_clear()
    scene.frame_set(1)
    for bone in rig.pose.bones:
        bone.rotation_mode = 'QUATERNION'
        bone.location = pose[bone.name][1] if bone.name in pose else (0, 0, 0)
        bone.rotation_quaternion = pose[bone.name][0] if bone.name in pose else fists.get(bone.name, Quaternion())
        bone.scale = (1, 1, 1)
    fit.update()
    body = bpy.data.objects['Foot R1 | body']
    for name in ('Spine', 'Spine1', 'Spine2', 'Neck', 'Head'):
        bone = rig.pose.bones[P + name]
        axis = (fit.position(rig, bone, True) - fit.position(rig, bone)).normalized()
        fit.set_rotation(rig, bone, axis.rotation_difference(Vector((0, 0, 1))) @ fit.world(rig, bone).to_quaternion())
    lateral = rig.matrix_world.to_3x3() @ Vector((1,0,0))
    lateral.z = 0
    lateral.normalize()
    for side, sign in (('Left', 1), ('Right', -1)):
        bone = rig.pose.bones[P + side + 'Shoulder']
        axis = (fit.position(rig,bone,True)-fit.position(rig,bone)).normalized()
        direction = (lateral*sign + Vector((0,0,-.22 if side=='Left' else 0))).normalized()
        fit.set_rotation(rig,bone,axis.rotation_difference(direction) @ fit.world(rig,bone).to_quaternion())
    floor = min(p.z for p in fit.evaluated(body)[0])
    hips = rig.pose.bones[P + 'Hips']
    hips.location += (rig.matrix_world @ hips.bone.matrix_local).to_3x3().inverted() @ Vector((0, 0, -floor))
    fit.update()
    checks = {}
    print('UPRIGHT BODY', json.dumps({n: list(fit.position(rig, rig.pose.bones[P+n]))
          for n in ('Hips', 'RightArm', 'LeftArm', 'Head')}), flush=True)
    shoulder = fit.position(rig, rig.pose.bones[P + 'RightArm'])
    checks['Right'] = fit.limb(rig, 'Right', 'arm', shoulder + Vector((-.28, -.15, -1.05)),
                               shoulder + Vector((-.24, -.35, -.50)))
    right = rig.pose.bones[P + 'RightHand']
    hand_q = fit.world(rig, right).to_quaternion()
    neutral_axis = hand_q @ Vector((0,1,0))
    backward = Vector((-lateral.y,lateral.x,0))
    bend = neutral_axis.rotation_difference(backward)
    bent_axis = Quaternion().slerp(bend, min(1, math.radians(25)/neutral_axis.angle(backward))) @ neutral_axis
    hand_q = neutral_axis.rotation_difference(bent_axis) @ hand_q
    axis_local = Vector(receipt['sword_axis_in_hand']).normalized()
    axis = hand_q @ axis_local
    hand_axis = hand_q @ Vector((0, 1, 0))
    down = Vector((-.3, -.6, -1)).normalized()
    projected = (axis - hand_axis * axis.dot(hand_axis)).normalized()
    target = (down - hand_axis * down.dot(hand_axis)).normalized()
    roll = math.atan2(hand_axis.dot(projected.cross(target)), projected.dot(target))
    fit.set_rotation(rig, right, Quaternion(hand_axis, roll) @ hand_q)

    # Search coupled hand/board poses, not a board offset independent of its grasp.
    left_shoulder = fit.position(rig, rig.pose.bones[P + 'LeftArm'])
    helmet_points, _ = fit.evaluated(bpy.data.objects['Helmet'])
    helmet_bottom = min(p.z for p in helmet_points)
    board_local = [hand_world['Left'].inverted() @ p for p in board_points]
    options = []
    local_array = np.array([tuple(p) for p in board_local])
    head_array = np.array([tuple(p) for p in helmet_points])
    for yaw in (-50, -40, -30, -20, -10, 0, 10, 20, 30, 40, 50):
        n = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0))
        for roll_deg in range(-40, 101, 5):
            u = Quaternion(n, math.radians(roll_deg)) @ Vector((0, 0, 1))
            basis = Matrix((n.cross(u), n, u)).transposed()
            q = (basis @ current_basis.inverted()).to_quaternion() @ hand_world['Left'].to_quaternion()
            axis = q @ Vector((0, 1, 0))
            for outward in (10, 20, 30, 40, 50, 60, 70):
                for forward in (0, 10, 20, 30, 40, 50, 60):
                    dx, dy = math.sin(math.radians(outward)), -math.sin(math.radians(forward))
                    if dx*dx + dy*dy >= .96:
                        continue
                    elbow = left_shoulder + Vector((dx, dy, -math.sqrt(1-dx*dx-dy*dy))) * .615673
                    for wrist_angle in (0, 10, 20, 30):
                        toward_down = axis.rotation_difference(Vector((0, 0, -1)))
                        factor = min(1, math.radians(wrist_angle)/max(1e-6, axis.angle(Vector((0,0,-1)))))
                        forearm_axis = Quaternion().slerp(toward_down, factor) @ axis
                        wrist = elbow + forearm_axis * .7715745
                        if not (2.55 < wrist.z < 3.32 and .10 < wrist.x < 1.05 and -.85 < wrist.y < .25):
                            continue
                        posed = local_array @ np.array(q.to_matrix()).T + np.array(wrist)
                        high = posed[posed[:, 2] > helmet_bottom-.05]
                        gaps = []
                        for angle in (0, 45):
                            ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
                            head_x = head_array[:,0]*ca+head_array[:,1]*sa
                            high_x = high[:,0]*ca+high[:,1]*sa
                            gap = 1 if not len(high) else max(high_x.min()-head_x.max(), head_x.min()-high_x.max())
                            gaps.append(float(gap))
                        if min(gaps) < .10:
                            continue
                        score = abs(roll_deg)*.012 + abs(outward-30)*.007 + abs(wrist.z-2.95) + float(posed[:,2].max())*.12 + wrist_angle*.025
                        options.append((score, q, wrist, elbow, dict(yaw=yaw, roll=roll_deg, outward=outward,
                                       forward=forward, wrist_axis_angle=wrist_angle, projected_head_gaps=gaps,
                                       top=float(posed[:,2].max()))))
    assert options, 'No reachable neutral-wrist shield pose clears the helmet in front and game-oblique views'
    _, board_faces = fit.evaluated(board)
    chosen = None
    best_contact = None
    for row in sorted(options, key=lambda row: row[0]):
        _, candidate_q, wrist, elbow, detail = row
        fit.limb(rig, 'Left', 'arm', wrist, elbow, straight_hand=False)
        fit.set_rotation(rig, rig.pose.bones[P+'LeftHand'], candidate_q)
        body_points, body_faces = fit.evaluated(body)
        raw = [wrist + candidate_q @ p for p in board_local]
        front = Vector((math.sin(math.radians(detail['yaw'])), -math.cos(math.radians(detail['yaw'])), 0))
        crossings = None
        for stand_off in (0, .04, .08, .12):
            posed = [p+front*stand_off for p in raw]
            crossings = fit.crossings(posed,board_faces,body_points,body_faces)
            if not crossings:
                detail['extra_board_stand_off'] = stand_off
                break
        if best_contact is None or len(crossings) < best_contact['crossings']:
            dominant = {}
            vertices = {v for _,f in crossings for v in body_faces[f]}
            for index in vertices:
                vertex = body.data.vertices[index]
                group = max(vertex.groups, key=lambda g:g.weight)
                name = body.vertex_groups[group.group].name
                dominant[name] = dominant.get(name,0)+1
            best_contact = dict(crossings=len(crossings), affected_body_groups=dominant, pose=detail)
            print('SHIELD SURFACE SEARCH', json.dumps(best_contact), flush=True)
        if not crossings:
            chosen = row
            break
    (args.out / 'shield_search.json').write_text(json.dumps(dict(options=len(options), best_contact=best_contact),indent=2)+'\n')
    assert chosen, 'No head-clear candidate passes the actual shield/body triangle check'
    _, shield_q, left_target, left_elbow, shield_selection = chosen
    print('SHIELD COUPLED SEARCH', json.dumps(shield_selection), 'target', list(left_target), flush=True)
    checks['Left'] = fit.limb(rig, 'Left', 'arm', left_target, left_elbow, straight_hand=False)
    fit.set_rotation(rig, rig.pose.bones[P + 'LeftHand'], shield_q)
    left_world = fit.world(rig, rig.pose.bones[P + 'LeftHand'])
    shifted_board = [left_world @ hand_world['Left'].inverted() @ p for p in board_points]
    print('SHIELD HEIGHT', max(p.z for p in shifted_board), 'helmet bottom', helmet_bottom, flush=True)

    anchor = Vector(receipt['original_grip_anchor_in_hand'])
    scale = Matrix.Translation(anchor) @ Matrix.Scale(1.10, 4) @ Matrix.Translation(-anchor)
    extra_stand_off = shield_selection['extra_board_stand_off']
    front_hand = hand_world['Left'].inverted().to_3x3() @ Vector(initial_orientation['painted_normal'])
    copies, rows = {}, []
    for gear in receipt['gear']:
        old = bpy.data.objects[gear['object']]
        new = copy_object(old, old.name.replace('R5', 'R6'))
        mount = Matrix(gear['mount'])
        if gear['bone'] == 'RightHand':
            mount = scale @ mount
        elif gear['object'].endswith(('Shield_Main','Studs','Studs_Middle')):
            mount = Matrix.Translation(front_hand*extra_stand_off) @ mount
        elif 'stand-off' in gear['object']:
            mount = Matrix.Translation(front_hand*extra_stand_off/2) @ mount @ Matrix.Diagonal((1,1,(.105+extra_stand_off)/.105,1))
        new.matrix_world = fit.world(rig, rig.pose.bones[P + gear['bone']]) @ mount
        copies[old] = new
        rows.append(dict(object=new.name, source=old.name, bone=gear['bone'], mount=[list(r) for r in mount]))
        old.hide_render = old.hide_viewport = True
        old.hide_set(True)
    for old, new in copies.items():
        for modifier in new.modifiers:
            if modifier.type == 'MIRROR' and modifier.mirror_object:
                modifier.mirror_object = copies[modifier.mirror_object]
    for obj in scene.objects:
        if 'frozen native display' in obj.name:
            obj.hide_render = obj.hide_viewport = True
            obj.hide_set(True)
    keys = {}
    for bone in rig.pose.bones:
        prefix = f'pose.bones["{bone.name}"]'
        for path, values in [('rotation_quaternion', bone.rotation_quaternion), ('location', bone.location), ('scale', bone.scale)]:
            put(keys, prefix + '.' + path, values)
    ac.write_keys('Foot R6 | relaxed sword-down pose review', rig, keys)
    scene.frame_set(270)
    fit.update()
    output = args.out / 'rest_prepared_r6.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
    result = dict(status='Static relaxed pose candidate; author review pending', source_sha256=sha(args.source),
        candidate_sha256=sha(output), reference=dict(asset='UAL1_Standard.glb', clip='Idle_Loop', frame=0,
        license='CC0', transfer='semantic rest-aware body pose; separately fitted native arms', sha256=sha(donor_path)),
        whole_sword_factor_from_r5=1.10, gear=rows, original_actions=original_actions,
        finger_quaternions={n: list(q) for n, q in fists.items()}, limb_checks=checks,
        shield_pose_search=shield_selection,
        extra_board_stand_off=extra_stand_off,
        shield_up_method='normalized authored board +Z mapped through unchanged mesh transform; painted face normal',
        cloth_status='not yet fitted; original combat display hidden', complete_animation=False)
    (args.out / 'fit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(output=str(output), limbs=checks)), flush=True)


if __name__ == '__main__':
    main()
