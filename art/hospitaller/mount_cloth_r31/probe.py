"""Read-only native/detail shape and self-contact inspection of the rejected cape."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'mounted_posture_r14'))
import fit

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

p = argparse.ArgumentParser()
p.add_argument('--scene', type=Path, required=True)
p.add_argument('--samples', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
p.add_argument('--receipt',type=Path)
p.add_argument('--contacts',action='store_true')
p.add_argument('--all-frames',action='store_true')
p.add_argument('--contact-frames',type=int,nargs='+',default=[1,28,49])
a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
assert not a.out.exists()
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
if a.receipt:
    receipt = json.loads(a.receipt.read_text())
    assert sha(a.scene) == receipt['candidate_sha256']
    assert sha(a.samples) == receipt['samples_sha256']
else:
    assert sha(a.scene) == '14e32d1b8bcd6ca85cf1db452f0d7b1a79cc8b83e8668bd9f283894c336d8234'
    assert sha(a.samples) == '88beafa700d7e8d15e50cf280f612377897c1ff9bf7fd0daa067be4b20ea3507'
bpy.ops.wm.open_mainfile(filepath=str(a.scene))
s = bpy.context.scene
native = bpy.data.objects['R31 native material cape' if a.receipt else 'R30 free native back cape']
cloth = next(m for m in native.modifiers if m.type == 'CLOTH')
native.data.calc_loop_triangles()
tris = np.array([t.vertices[:] for t in native.data.loop_triangles])
edges = np.array([e.vertices[:] for e in native.data.edges])
data = dict(np.load(a.samples))
raw, anchors = data['back cape::raw'], data['back cape::anchors']
display = data['back cape::display'][:, :5265]
protected = bpy.data.objects['R24 chest-carried back cape']
dense_tris = np.array([(f.vertices[0],f.vertices[i],f.vertices[i+1])
    for f in protected.data.polygons if max(f.vertices) < 5265
    for i in range(1,len(f.vertices)-1)])

def self_pairs(co,triangles):
    tree = BVHTree.FromPolygons(co.tolist(),triangles.tolist(),all_triangles=True)
    return [(i,j) for i,j in tree.overlap(tree)
            if i < j and not set(triangles[i]).intersection(triangles[j])]

def settings(obj):
    return {p.identifier:(list(getattr(obj,p.identifier)) if getattr(p,'is_array',False) else getattr(obj,p.identifier))
        for p in obj.bl_rna.properties
        if not p.is_readonly and p.type not in ('POINTER','COLLECTION') and p.identifier != 'rna_type'}

def shape(co):
    pairs = self_pairs(co,tris)
    lengths = np.linalg.norm(co[edges[:,0]]-co[edges[:,1]],axis=1)
    ratios = lengths / np.maximum(np.linalg.norm(anchors[0,edges[:,0]]-anchors[0,edges[:,1]],axis=1),1e-8)
    return dict(self_crossing_pairs=len(pairs),crossing_rows=sorted(set(int(v//41) for i,j in pairs for v in tris[[i,j]].ravel())),
                edge_ratio_min=float(ratios.min()),edge_ratio_max=float(ratios.max()),
                edge_ratio_p95=float(np.percentile(ratios,95)),
                worst_edge_vertices=edges[ratios.argmax()].tolist(),
                hem_below_collar_m=float(co[:41,2].mean()-co[-41:,2].mean()))

distance = np.linalg.norm(anchors[0,:,None]-anchors[0,None,:],axis=2)
neighbors = np.eye(len(anchors[0]),dtype=bool)
for tri in tris:
    for i in tri:
        neighbors[i,tri] = True
distance[neighbors] = np.inf
frames = list(range(1,145)) if a.all_frames else sorted(set([1,10,19,28,37,49,61,79,103,144]+a.contact_frames))
phases = {str(f):dict(raw=shape(raw[f-1]),anchors=shape(anchors[f-1]),
                      detailed_outer_self_pairs=len(self_pairs(display[f-1],dense_tris)))
          for f in frames}
report = dict(source_sha256=sha(a.scene),samples_sha256=sha(a.samples),
    frames=phases,cloth=settings(cloth.settings),collision=settings(cloth.collision_settings),
    rest_non_face_neighbor_min_m=float(distance.min()),
    rest_non_face_neighbor_under_double_self_distance=int(np.count_nonzero(np.triu(distance<2*cloth.collision_settings.self_distance_min,1))),
    native_points=len(native.data.vertices),native_triangles=len(tris),display_points=display.shape[1],
    starting_native_regression=dict(self_crossings=phases['1']['raw']['self_crossing_pairs'],
        max_edge_ratio=phases['1']['raw']['edge_ratio_max'],
        passed=phases['1']['raw']['self_crossing_pairs'] == 0 and phases['1']['raw']['edge_ratio_max'] < 2),
    limitations=['Coarse triangle crossings are not complete dense-layer contacts',
                 'Edge ratios and hem height do not certify natural cloth',
                 'Shared triangle vertices excluded; no containment or continuous collision proof'])
if a.contacts:
    surfaces = list(bpy.data.collections['R29 actual equipped surfaces'].objects)
    for obj in surfaces:
        obj.hide_viewport = False
        obj.hide_set(False)
        for mod in obj.modifiers:
            if mod.type in ('CLOTH','COLLISION'):
                mod.show_viewport = mod.show_render = False
    contacts = {}
    for frame in a.contact_frames:
        s.frame_set(frame)
        row = {}
        for kind,points in (('rest',anchors[frame-1]),('native',raw[frame-1])):
            hits = {}
            for obj in surfaces:
                other,faces = fit.evaluated(obj)
                pairs = fit.crossings([Vector(v) for v in points],tris.tolist(),other,faces)
                if pairs:
                    vertices = {v for i,j in pairs for v in tris[i]}
                    hits[obj.name] = dict(pairs=len(pairs),rows=sorted(set(int(v//41) for v in vertices)),
                                         hard_sewn_vertices=int(sum(data['back cape::fixed'][v] for v in vertices)))
            row[kind] = hits
        contacts[str(frame)] = row
        print('R31_CONTACT_PROBE',frame,json.dumps(row),flush=True)
    report['contact_sources'] = contacts
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
