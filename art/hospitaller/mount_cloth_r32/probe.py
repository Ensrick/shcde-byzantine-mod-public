"""Whole-frame native self-contact and shape measurements, no scene mutation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

p = argparse.ArgumentParser()
p.add_argument('--scene',type=Path,required=True)
p.add_argument('--samples',type=Path,required=True)
p.add_argument('--receipt',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert not a.out.exists()
sha = lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
receipt = json.loads(a.receipt.read_text())
assert receipt['candidate_sha256'] == sha(a.scene)
assert receipt['samples_sha256'] == sha(a.samples)
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
arrays, rows = dict(np.load(a.samples)), {}
for role,entry in receipt['garments'].items():
    obj = bpy.data.objects[entry['native_object']]
    obj.data.calc_loop_triangles()
    triangles = np.array([t.vertices[:] for t in obj.data.loop_triangles])
    edges = np.array([e.vertices[:] for e in obj.data.edges])
    raw, anchors = arrays[role+'::raw'],arrays[role+'::anchors']
    initial_lengths = np.linalg.norm(anchors[0,edges[:,0]]-anchors[0,edges[:,1]],axis=1)
    cloth = next(m for m in obj.modifiers if m.type == 'CLOTH')
    rest_key = cloth.settings.rest_shape_key
    rest = np.array([v.co[:] for v in rest_key.data]) if rest_key else anchors[0]
    rest_lengths = np.linalg.norm(rest[edges[:,0]]-rest[edges[:,1]],axis=1)
    phases = []
    for frame,co in enumerate(raw,1):
        tree = BVHTree.FromPolygons(co.tolist(),triangles.tolist(),all_triangles=True)
        pairs = [(i,j) for i,j in tree.overlap(tree)
                 if i<j and not set(triangles[i]).intersection(triangles[j])]
        ratios = np.linalg.norm(co[edges[:,0]]-co[edges[:,1]],axis=1)/np.maximum(initial_lengths,1e-8)
        phases.append(dict(frame=frame,self_pairs=len(pairs),edge_ratio_max=float(ratios.max()),
            edge_ratio_actual_rest_max=float((np.linalg.norm(co[edges[:,0]]-co[edges[:,1]],axis=1)/np.maximum(rest_lengths,1e-8)).max()),
            z_min=float(co[:,2].min()),z_max=float(co[:,2].max())))
    rows[role] = dict(phases=phases,frames_with_self_pairs=sum(bool(row['self_pairs']) for row in phases),
        maximum_self_pairs=max(row['self_pairs'] for row in phases),
        maximum_edge_ratio=max(row['edge_ratio_max'] for row in phases),
        maximum_actual_rest_edge_ratio=max(row['edge_ratio_actual_rest_max'] for row in phases),
        pinned_error_m=float(np.linalg.norm(raw[:,arrays[role+'::fixed']]-anchors[:,arrays[role+'::fixed']],axis=2).max()))
report = dict(candidate_sha256=sha(a.scene),samples_sha256=sha(a.samples),roles=rows,
    coverage='144 integer native coarse phases for both garments; excluded shared-vertex triangle neighbors',
    limitations=['No dense self-contact or continuous substep certificate',
                 'Actual displayed garment/equipment contacts are separately measured by the preservation audit'])
a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({role:{k:v for k,v in row.items() if k!='phases'} for role,row in rows.items()}))
