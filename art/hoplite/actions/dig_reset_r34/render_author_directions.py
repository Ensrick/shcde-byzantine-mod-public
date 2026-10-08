"""Render the unchanged v4 hold using anatomical, horizontal cardinal cameras.

This wrapper only changes review cameras. It never saves or fits the model.
The existing production renderer supplies materials, lighting and team colour.
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import render_static

SOURCE_SHA = '0bcf7641edf896d322979ee51e22fd09832b3d34effb694ab7e87169c8acff8e'


def file_sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pose_digest(rig):
    basis = {b.name: [list(row) for row in b.matrix_basis] for b in rig.pose.bones}
    return hashlib.sha256(json.dumps(basis, sort_keys=True).encode()).hexdigest()


def main():
    source = Path(bpy.data.filepath)
    if file_sha(source) != SOURCE_SHA:
        raise RuntimeError('This review must use the unchanged initial_pose_v4.blend')
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    before = pose_digest(rig)
    world = rig.matrix_world
    left = ((world @ rig.pose.bones['thigh_l'].matrix).translation
            - (world @ rig.pose.bones['thigh_r'].matrix).translation)
    left.z = 0
    left.normalize()
    back = Vector((0, 0, 1)).cross(left).normalized()
    front = -back
    directions = {'front': front, 'back': back, 'left': left, 'right': -left}
    render_static.VIEW_OFFSETS.update({name: tuple(direction * 4)
                                       for name, direction in directions.items()})
    render_static.VIEW_OFFSETS['front34'] = tuple((front - left).normalized() * 4)
    render_static.main()
    after = pose_digest(rig)
    if before != after or file_sha(source) != SOURCE_SHA:
        raise RuntimeError('Review changed the pose or source file')
    argv = sys.argv[sys.argv.index('--') + 1:]
    output = Path(argv[argv.index('--out') + 1])
    receipt = {
        'source_sha256_before': SOURCE_SHA,
        'source_sha256_after': file_sha(source),
        'pose_basis_sha256_before': before,
        'pose_basis_sha256_after': after,
        'scene_saved': False,
        'camera_heading_basis': 'Horizontal anatomical left from posed left/right hip joint centres; front = -world_up cross left.',
        'camera_directions': {name: list(direction) for name, direction in directions.items()},
        'front34': 'Halfway between anatomical front and right; horizontal camera.',
        'wrapper_sha256': file_sha(__file__),
        'renderer_sha256': file_sha(render_static.__file__),
    }
    (output / 'direction_receipt.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
