"""Bounded rotation search around the actual wood grip, with untouched anatomy."""
import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('r5_scan_audit', HERE / 'audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    receipt = json.loads((args.source.parent / 'fit.json').read_text())
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    bpy.context.scene.frame_set(270)
    rig, body = bpy.data.objects['Templar'], bpy.data.objects['Foot R1 | body']
    left = rig.matrix_world @ rig.pose.bones['mixamorig:LeftHand'].matrix
    handle = bpy.data.objects[receipt['shield_objects'][1]]
    ids = max(audit.orientation.components.components(handle.data), key=len)
    points = np.array([tuple(handle.matrix_world @ handle.data.vertices[i].co) for i in ids])
    _, _, axes = np.linalg.svd(points - points.mean(0), full_matrices=False)
    center, axis = Vector(points.mean(0)), Vector(axes[0])
    board = bpy.data.objects[receipt['shield_objects'][0]]
    board.animation_data_clear()
    old = next(g for g in receipt['gear'] if g['object'] == board.name)
    source_normal = Vector(audit.orientation.shield_frame(receipt)['painted_normal'])
    results = []
    for offset in [i * .025 for i in range(11)]:
        angle = 180
        delta_world = Matrix.Translation(center) @ Matrix.Rotation(math.radians(angle), 4, axis) @ Matrix.Translation(-center)
        front = delta_world.to_3x3() @ source_normal
        delta_world = Matrix.Translation(front * offset) @ delta_world
        mount = left.inverted() @ delta_world @ left @ Matrix(old['mount'])
        phases = []
        for frame in [270, 285, 300, 315, 330, 345]:
            bpy.context.scene.frame_set(frame)
            board.matrix_world = rig.matrix_world @ rig.pose.bones['mixamorig:LeftHand'].matrix @ mount
            bpy.context.view_layer.update()
            sp, sf = audit.prior.probe.contact.evaluated(board)
            bp, bf = audit.prior.probe.contact.evaluated(body)
            phases.append(len(audit.prior.probe.contact.crossings(sp, sf, bp, bf)))
        results.append(dict(angle=angle, board_offset=offset, crossings=phases, maximum=max(phases)))
    report = dict(handle_vertices=len(ids), handle_axis_world=list(axis), handle_center_world=list(center), trials=results)
    (args.out / 'scan.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
