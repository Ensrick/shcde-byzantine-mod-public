"""Locate actual board intersections and disconnected shield hardware."""
import argparse
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('r5_diagnostic_audit', HERE / 'audit.py')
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
    body = bpy.data.objects['Foot R1 | body']
    bp, bf = audit.prior.probe.contact.evaluated(body)
    board = bpy.data.objects[receipt['shield_objects'][0]]
    sp, sf = audit.prior.probe.contact.evaluated(board)
    pairs = audit.prior.probe.contact.crossings(sp, sf, bp, bf)
    vertices = {v for _, j in pairs for v in bf[j]}
    groups = Counter(body.vertex_groups[max(body.data.vertices[v].groups, key=lambda g: g.weight).group].name for v in vertices)
    frame = audit.orientation.shield_frame(receipt)
    front = Vector(frame['painted_normal'])
    center = Vector(frame['paint_center'])
    rows = []
    for name in receipt['shield_objects']:
        obj = bpy.data.objects[name]
        pts = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices])
        evaluated_points, _ = audit.prior.probe.contact.evaluated(obj)
        evaluated_points = np.array([tuple(p) for p in evaluated_points])
        components = audit.orientation.components.components(obj.data)
        component_centers = [sum((obj.matrix_world @ obj.data.vertices[i].co for i in ids), Vector()) / len(ids) for ids in components]
        rows.append(dict(name=name, vertices=len(pts), bounds=[pts.min(0).tolist(), pts.max(0).tolist()],
                         components=len(components), plane_offsets=[(p-center).dot(front) for p in component_centers],
                         modifiers=[dict(name=m.name, type=m.type, mirror_object=m.mirror_object.name if m.type == 'MIRROR' and m.mirror_object else None) for m in obj.modifiers],
                         evaluated_bounds=[evaluated_points.min(0).tolist(), evaluated_points.max(0).tolist()]))
        if name.endswith('| Handle'):
            ids = max(components, key=len)
            grip_points = np.array([tuple(obj.matrix_world @ obj.data.vertices[i].co) for i in ids])
            _, _, axes = np.linalg.svd(grip_points - grip_points.mean(0), full_matrices=False)
            rows[-1]['wood_grip_axis'] = axes[0].tolist()
    visible = [dict(name=o.name, vertices=len(o.data.vertices), center=list(o.matrix_world.translation))
               for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
    result = dict(frame=270, pairs=len(pairs), affected_body_vertices=len(vertices), anatomy=dict(groups),
                  body_vertex_plane_offsets=[(bp[v]-center).dot(front) for v in sorted(vertices)], hardware=rows, visible=visible)
    (args.out / 'diagnostic.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
