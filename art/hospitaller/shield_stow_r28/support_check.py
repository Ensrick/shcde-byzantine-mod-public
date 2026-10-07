"""Independent saved-scene support regression, including an injected floating case."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'mounted_posture_r14'))
import fit
p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--candidate',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()

def check(path,shift=Vector()):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene=bpy.context.scene
    for o in scene.objects:
        o.hide_viewport=False
        o.hide_set(False)
    scene.frame_set(1)
    fit.update()
    supports=[bpy.data.objects[n] for n in ('Kenchoo_Body_CC0_Gaits_PROOF',
        'R12 | front dark cloth equal print','R12 | turned neck seam',
        'Crusader R6 | layered saddle underside','Crusader R6 | saddle-tucked front split mail hem')]
    trees=[]
    for o in supports:
        p,f=fit.evaluated(o)
        trees.append((o.name,BVHTree.FromPolygons(p,f,all_triangles=True),p,f))
    selected=[o for o in scene.objects if o.type=='MESH' and not o.hide_render
        and o.name.startswith('R21 transfer | ') and not any(s in o.name.lower() for s in ('lance','pennon','pennant','swallowtail'))]
    assert len(selected)==5
    rows=[]
    for o in selected:
        p,f=fit.evaluated(o)
        p=[v+shift for v in p]
        probes=p+[sum((p[i] for i in tri),Vector())/3 for tri in f]
        closest=None
        crossings=0
        for name,tree,tp,tf in trees:
            for point in probes:
                hit=tree.find_nearest(point)
                if closest is None or hit[3]<closest['distance_m']:
                    closest=dict(support=name,point=list(point),nearest=list(hit[0]),distance_m=hit[3])
            crossings+=len(fit.crossings(p,f,tp,tf))
        rows.append(dict(object=o.name,vertices=len(p),sample_count=len(probes),closest=closest,crossings=crossings))
    closest=min(rows,key=lambda row:row['closest']['distance_m'])
    accepted=closest['closest']['distance_m']<.015 and sum(row['crossings'] for row in rows)==0
    return dict(scene_sha256=sha(path),injected_shift_m=list(shift),storage_fit_pass=accepted,
                minimum_distance_m=closest['closest']['distance_m'],contact_object=closest['object'],
                support_object=closest['closest']['support'],rows=rows)

source=check(a.source)
candidate=check(a.candidate)
injected=check(a.candidate,Vector((.20,0,0)))
assert not source['storage_fit_pass'], 'Regression failed to reject actual R27 floating baseline'
assert candidate['storage_fit_pass'], 'Candidate has no storage support'
assert not injected['storage_fit_pass'], 'Regression failed to reject introduced floating gap'
a.out.write_text(json.dumps(dict(baseline=source,candidate=candidate,injected_floating=injected,
    scope='Static frame-1 shield assembly support only, not complete animation approval',
    limitations=['Sparse surface probes, not a continuous signed-distance or support-force certificate',
                 'Other two shield shapes are not validated in this selected look']),indent=2))
print('SUPPORT_REGRESSION',source['storage_fit_pass'],candidate['storage_fit_pass'],injected['storage_fit_pass'],flush=True)
