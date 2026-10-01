"""Locate shoulder contacts and the hanging helmet mail on the current candidate."""
import sys,json
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from build import b1,beard_variant,PART
sys.path.insert(0,str(HERE.parents[1]/'sprites'))
import render_sprites as rs
ctx=b1.Ctx();obj=bpy.data.objects[PART]
components=np.array([v.value for v in obj.data.attributes['guard_source_component'].data])
helmet=bpy.data.objects['Byzantine_Fitted_Helmet']
print('## Helmet materials',[(i,m.name) for i,m in enumerate(helmet.data.materials)])
for i,m in enumerate(helmet.data.materials):
    ids={v for p in helmet.data.polygons if p.material_index==i for v in p.vertices}
    points=np.array([list(helmet.data.vertices[v].co) for v in ids])
    print('## Helmet region',i,len(ids),points.min(axis=0),points.max(axis=0))
print('## Helmet parent',helmet.parent.name,helmet.parent_type,helmet.parent_bone,list(map(list,helmet.matrix_basis)))
for name in ('Male_Peasant_Arms',PART,'Male_Peasant_Body'):
    o=bpy.data.objects[name]
    print('## Matrix',name,list(map(list,o.matrix_world)))
print('## Arm bones',{n:{'head':list(ctx.rig.data.bones[n].head_local),'tail':list(ctx.rig.data.bones[n].tail_local)} for n in ('upperarm_l','upperarm_r','clavicle_l','clavicle_r')})
obj.data.calc_loop_triangles()
tri_components=np.array([components[t.vertices[0]] for t in obj.data.loop_triangles])
shoulders=set(range(108,146))-{113,132}
report=[]
for source,action,phases in [('b6_rest_relaxed/D3/rest.json','Hoplite_B6_Rest_Relaxed_D3_Phases',[20]),('run_candidate/round2/run.json','Hoplite_Run_Phases',list(range(16))),('b3/walk.json','Hoplite_B3_Walk_Phases',list(range(16)))]:
    poses,_,_=rs.load_block({'blocks':{'clip':{'source':source,'action':action}}},'clip')
    for phase in phases:
        b1.apply_pose(ctx,poses[phase]);co,tris=b1.gk.world_mesh(obj)
        mask=np.array([c in shoulders for c in tri_components]);selected=tris[mask]
        tree=BVHTree.FromPolygons(co.tolist(),selected.tolist(),all_triangles=True)
        row={'action':action,'phase':phase,'contacts':{}}
        for name in ('Male_Peasant_Arms','Hoplite_Guard_Undershirt','Byzantine_Fitted_Helmet',beard_variant.OBJECT):
            other,ot=b1.gk.world_mesh(bpy.data.objects[name]);pairs=tree.overlap(BVHTree.FromPolygons(other.tolist(),ot.tolist(),all_triangles=True))
            touched=sorted({a for a,b in pairs});cs={}
            for a in touched:
                c=int(tri_components[mask][a]);cs[c]=cs.get(c,0)+1
            row['contacts'][name]={'pairs':len(pairs),'components':cs}
        report.append(row)
(HERE/'probe.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## Contact maxima',{n:max(r['contacts'][n]['pairs'] for r in report) for n in report[0]['contacts']})
