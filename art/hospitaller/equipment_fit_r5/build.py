"""Copy only held equipment: whole-sword scale and an outward-facing heater."""
import argparse
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'tools'))
import anim_cookbook as ac
spec = importlib.util.spec_from_file_location('r5_orientation', HERE / 'orientation.py')
orientation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(orientation)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--factor', type=float, default=1.25)
    parser.add_argument('--shield-axis', choices=['grip', 'board'], default='grip')
    parser.add_argument('--stand-off', type=float, default=.085)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert 1 < args.factor < 1.5
    assert sha(args.source) == '061be1cfa2faac87a6338d14b705905b0f462b402ed0e8625131ce8f39175ba5'
    args.out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads((args.source.parent / 'fit.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    scene, rig = bpy.context.scene, bpy.data.objects['Templar']
    scene.frame_set(270)
    baseline_orientation = orientation.shield_frame(receipt)
    anchor = Vector(receipt['original_grip_anchor_in_hand'])
    sword_delta = Matrix.Translation(anchor) @ Matrix.Scale(args.factor, 4) @ Matrix.Translation(-anchor)
    left = rig.matrix_world @ rig.pose.bones['mixamorig:LeftHand'].matrix
    board = bpy.data.objects[receipt['shield_objects'][0]]
    handle = bpy.data.objects[receipt['shield_objects'][1]]
    ids = max(orientation.components.components(handle.data), key=len)
    axis_object = handle if args.shield_axis == 'grip' else board
    axis_ids = ids if args.shield_axis == 'grip' else range(len(board.data.vertices))
    points = np.array([tuple(axis_object.matrix_world @ axis_object.data.vertices[i].co) for i in axis_ids])
    _, _, axes = np.linalg.svd(points - points.mean(0), full_matrices=False)
    up = Vector(axes[0])
    if up.z < 0:
        up.negate()
    center = Vector(baseline_orientation['handle_center'])
    shield_delta_world = Matrix.Translation(center) @ Matrix.Rotation(math.pi, 4, up) @ Matrix.Translation(-center)
    shield_delta = left.inverted() @ shield_delta_world @ left
    front = (shield_delta_world.to_3x3() @ Vector(baseline_orientation['painted_normal'])).normalized()
    board_shift = left.inverted().to_3x3() @ (front * args.stand_off)
    rows, pieces, source_names = [], [], {}
    object_copies = {}
    for gear in receipt['gear']:
        old = bpy.data.objects[gear['object']]
        obj = old.copy()
        obj.data = old.data.copy()
        obj.name = old.name.replace('Foot R4 |', 'Foot R5 |', 1).replace('R4 shield |', 'R5 shield |', 1)
        scene.collection.objects.link(obj)
        obj.parent = None
        obj.animation_data_clear()
        obj.constraints.clear()
        obj.delta_location = obj.delta_rotation_euler = (0, 0, 0)
        obj.delta_rotation_quaternion = (1, 0, 0, 0)
        obj.delta_scale = (1, 1, 1)
        delta = sword_delta if gear['bone'] == 'RightHand' else shield_delta
        if gear['object'] in [receipt['shield_objects'][i] for i in [0, 3, 4]]:
            delta = Matrix.Translation(board_shift) @ delta
        mount = delta @ Matrix(gear['mount'])
        rows.append(dict(object=obj.name, bone=gear['bone'], mount=[list(r) for r in mount]))
        pieces.append((obj, gear['bone'], mount))
        source_names[obj.name] = old.name
        object_copies[old] = obj
        old.hide_render = old.hide_viewport = True
        old.hide_set(True)
        obj.hide_render = obj.hide_viewport = False
        obj.hide_set(False)
    # Object-level copies do not remap modifier reference objects automatically.
    for old, obj in object_copies.items():
        for modifier in obj.modifiers:
            if modifier.type == 'MIRROR' and modifier.mirror_object:
                assert modifier.mirror_object in object_copies, 'Unresolved external mirror reference'
                modifier.mirror_object = object_copies[modifier.mirror_object]
    bracket_names = []
    if args.stand_off:
        for source_name in receipt['shield_objects'][1:3]:
            source = bpy.data.objects[source_name]
            groups = orientation.components.components(source.data)
            largest = max(groups, key=len)
            for index, group in enumerate(g for g in groups if g is not largest):
                old_center = sum((source.matrix_world @ source.data.vertices[i].co for i in group), Vector()) / len(group)
                base = shield_delta_world @ old_center
                bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.018, depth=args.stand_off + .02,
                                                   location=base + front * (args.stand_off / 2))
                obj = bpy.context.object
                obj.name = 'R5 shield | stand-off ' + source_name.split(' | ')[-1] + ' ' + str(index)
                obj.rotation_mode = 'QUATERNION'
                obj.rotation_quaternion = front.to_track_quat('Z', 'Y')
                obj.data.materials.append(bpy.data.objects[receipt['shield_objects'][3]].data.materials[0])
                bpy.context.view_layer.update()
                mount = left.inverted() @ obj.matrix_world
                pieces.append((obj, 'LeftHand', mount))
                rows.append(dict(object=obj.name, bone='LeftHand', mount=[list(r) for r in mount]))
                bracket_names.append(obj.name)
    bpy.context.view_layer.update()
    keys, previous = {}, {}
    for i in range(151):
        frame = 270 + i / 2
        scene.frame_set(int(frame), subframe=frame % 1)
        for obj, bone, mount in pieces:
            obj.matrix_world = rig.matrix_world @ rig.pose.bones['mixamorig:' + bone].matrix @ mount
            obj.rotation_mode = 'QUATERNION'
            quaternion = obj.rotation_quaternion.copy()
            if obj.name in previous and quaternion.dot(previous[obj.name]) < 0:
                quaternion.negate()
            previous[obj.name] = quaternion.copy()
            channels = keys.setdefault(obj.name, {})
            for path, values in [('location', obj.location), ('rotation_quaternion', quaternion), ('scale', obj.scale)]:
                for index, value in enumerate(values):
                    channels.setdefault((path, index), []).extend((frame, value))
    for obj, _, _ in pieces:
        ac.write_keys(obj.name + ' | unchanged physical hand', obj, keys[obj.name])
    scene.frame_set(270)
    receipt.update(status='PROPOSED R5 whole-sword size and heater orientation; author review pending',
                   source_sha256=sha(args.source), entire_sword_factor=args.factor,
                   sword_scale=receipt['sword_scale'] * args.factor, gear=rows,
                   sword_objects=[o.name for o, b, _ in pieces if b == 'RightHand'],
                   shield_objects=[o.name for o, b, _ in pieces if b == 'LeftHand'],
                   copied_source_objects=source_names,
                   shield_rotation_degrees=180, shield_rotation_axis_world=list(up),
                   shield_fixed_handle_world=list(center), baseline_orientation=baseline_orientation,
                   shield_axis_selection=args.shield_axis, shield_board_stand_off=args.stand_off,
                   stand_off_brackets=bracket_names, mirror_references_remapped=True,
                   new_vertex_edits=0, body_or_finger_edits=0)
    receipt['candidate_orientation'] = orientation.shield_frame(receipt)
    bpy.context.preferences.filepaths.save_version = 0
    saved = args.out / 'foot_equipment_r5.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(saved), compress=True)
    receipt['candidate_sha256'] = sha(saved)
    (args.out / 'fit.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({key: receipt[key] for key in ['candidate_sha256', 'entire_sword_factor', 'baseline_orientation', 'candidate_orientation']}), flush=True)


if __name__ == '__main__':
    main()
