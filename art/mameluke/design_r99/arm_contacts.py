"""Actual visible forearm armor versus chest, source-relative, read-only."""
from pathlib import Path
import sys,json
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
sys.path.insert(0,str(a.R/'art/cataphract/review/shield_collision_r71'))
from contact_geometry import crossing_pairs
def surface(side):
    ob=bpy.data.objects[a.TORSO];e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
    try:
        names={g.index:g.name for g in ob.vertex_groups};v=np.array([list(e.matrix_world@q.co) for q in m.vertices]);m.calc_loop_triangles()
        group=['pelvis','spine_01','spine_02','spine_03'] if side=='chest' else ['lowerarm_'+side]
        selected={q.index for q in m.vertices if sum(w.weight for w in q.groups if names[w.group] in group)>.85}
        t=np.array([list(q.vertices) for q in m.loop_triangles if all(i in selected for i in q.vertices)],np.int32)
        assert len(t)>50,('Nonempty visible anatomical coverage required',side,len(t))
        return v,t
    finally:e.to_mesh_clear()
def hits(pair,other):
    v,t=pair;q,u=other
    candidates=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True))
    return crossing_pairs(v,t,q,u,candidates)
records={}
for role,parent in [('relaxed','design_r98'),('attentive','design_r99')]:
    receipt=json.loads((H.parent/parent/'idle_scene_receipt.json').read_text(encoding='utf-8'));assert a.g.sha(receipt['scene'])==receipt['scene_sha256']
    bpy.ops.wm.open_mainfile(filepath=receipt['scene']);rows=[]
    for f in np.arange(1,145.1,4.):
        a.frame(float(f));chest=surface('chest');arms={side:surface(side) for side in ['l','r']}
        rows.append({'frame':float(f),'chest_triangles':len(chest[1]),'forearm_triangles':{side:len(v[1]) for side,v in arms.items()},'crossings':{side:hits(v,chest) for side,v in arms.items()}})
    records[role]={'scene_sha256':receipt['scene_sha256'],'checks':rows}
failed=[{'phase':y['frame'],'baseline':x['crossings'],'candidate':y['crossings']} for x,y in zip(records['relaxed']['checks'],records['attentive']['checks']) if any(y['crossings'][side]>x['crossings'][side] for side in ['l','r'])]
report={'sources':records,'new_contact_failures':failed,'coverage':'Actual visible scale full-body forearm (>85% lowerarm weights) surfaces against chest core (>85% pelvis/spine),37 phases each. Nonempty triangles required. Source-relative triangle-crossing comparison; not continuous clearance, containment, unseen underlayers or a universal anatomical guarantee.','author_review':'pending','installed':False}
(H/'arm_contacts.json').write_text(json.dumps(report,indent=2),encoding='utf-8');assert not failed,'New actual forearm/chest crossings; preserve before correction'
print('Actual visible scale forearm/chest source-relative check complete',len(records['attentive']['checks']),flush=True)
