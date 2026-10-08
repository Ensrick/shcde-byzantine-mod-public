"""Exact triangle contact locations on a frozen short trial's first frame."""
import argparse
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'mounted_posture_r14'))
import fit
import bpy
import numpy as np
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--samples', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
for o in s.objects:
    o.hide_viewport = False
    o.hide_set(False)
s.frame_set(1)
control = bpy.data.objects['R32 native standing back cape']
control.data.calc_loop_triangles()
faces = [tuple(t.vertices) for t in control.data.loop_triangles]
raw = np.load(a.samples)['raw']
report = []
for frame in (1, 2, 4, 8, min(24, len(raw))):
    s.frame_set(frame)
    points = [Vector(v) for v in raw[frame - 1]]
    rows = []
    for o in bpy.data.collections['R32 current equipped surfaces'].objects:
        other, triangles = fit.evaluated(o)
        pairs = fit.crossings(points, faces, other, triangles)
        ids = sorted({v for i, _ in pairs for v in faces[i]})
        if ids:
            rows.append(dict(name=o.name, crossings=len(pairs), vertex_count=len(ids),
                row_range=[min(v // 41 for v in ids), max(v // 41 for v in ids)],
                vertices=ids, bounds=[raw[frame - 1, ids].min(axis=0).tolist(), raw[frame - 1, ids].max(axis=0).tolist()]))
    report.append(dict(frame=frame, contacts=rows))
    print('R33_EXACT_ENTRY', frame, [(r['name'],r['crossings'],r['row_range']) for r in rows], flush=True)
a.out.write_text(json.dumps(report, indent=2) + '\n')
