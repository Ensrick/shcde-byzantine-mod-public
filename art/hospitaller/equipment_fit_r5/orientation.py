"""Resolve the actual painted shield surface and authored grip in the fitted scene."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('r5_components', HERE.parent / 'equipment_options_r4/components.py')
components = importlib.util.module_from_spec(spec)
spec.loader.exec_module(components)


def shield_frame(receipt):
    board = bpy.data.objects[receipt['shield_objects'][0]]
    handle = bpy.data.objects[receipt['shield_objects'][1]]
    ids = max(components.components(handle.data), key=len)
    pts = [handle.matrix_world @ handle.data.vertices[i].co for i in ids]
    center = sum(pts, Vector()) / len(pts)
    # Paint and hardware independently identify the front; no assumed donor axis.
    paint = [p for p in board.data.polygons if board.data.materials[p.material_index].get('r4_cross')]
    assert len(paint) == 244
    normal_matrix = board.matrix_world.to_3x3().inverted().transposed()
    normal = sum(((normal_matrix @ p.normal).normalized() * p.area for p in paint), Vector()).normalized()
    paint_center = sum((board.matrix_world @ p.center for p in paint), Vector()) / len(paint)
    spine = bpy.data.objects['Templar'].pose.bones['mixamorig:Spine2']
    torso = bpy.data.objects['Templar'].matrix_world @ spine.head
    outward = (paint_center - torso).normalized()
    return dict(painted_faces=len(paint), handle_vertices=len(ids), handle_center=list(center),
                paint_center=list(paint_center), painted_normal=list(normal),
                torso_reference=list(torso), outward_dot=normal.dot(outward),
                front_to_handle_dot=normal.dot((center - paint_center).normalized()),
                character_forward_dot=normal.dot(Vector((0, -1, 0))))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(args.source), load_ui=False, use_scripts=False)
    bpy.context.scene.frame_set(270)
    receipt = json.loads((args.source.parent / 'fit.json').read_text())
    result = shield_frame(receipt)
    result['orientation_gate'] = 'PASS' if result['outward_dot'] > .2 and result['character_forward_dot'] > .5 and result['front_to_handle_dot'] < -.05 else 'FAIL'
    (args.out / 'orientation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
