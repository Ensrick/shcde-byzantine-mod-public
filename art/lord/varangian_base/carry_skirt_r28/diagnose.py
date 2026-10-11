"""Actual moving surfaces, raw skirt attachment and source arm positions."""
import bpy,json,sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
s=bpy.context.scene
def surface(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
 pts=[e.matrix_world@v.co for v in m.vertices];tris=[tuple(t.vertices) for t in m.loop_triangles]
 tree=BVHTree.FromPolygons(pts,tris,all_triangles=True);e.to_mesh_clear();return tree
names=['Lord_R12_Articulated_Lamellar_Skirt','Lord_R14_Waist_Cushion','Lord_R14_Belt','Lord_R14_Lamellar_Torso']
report={'source':bpy.data.filepath,'objects':{},'samples':[]}
for n in names:
 o=bpy.data.objects[n];groups={g.index:g.name for g in o.vertex_groups};vs=[]
 for v in o.data.vertices:vs.append(dict(i=v.index,co=list(v.co),w={groups[g.group]:g.weight for g in v.groups}))
 report['objects'][n]={'vertices':vs,'world':[list(r) for r in o.matrix_world],'users':o.data.users,'modifiers':[(m.name,m.type,m.show_viewport) for m in o.modifiers]}
for f in range(240,361):
 s.frame_set(f);bpy.context.view_layer.update();trees={n:surface(bpy.data.objects[n]) for n in names}
 r=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
 report['samples'].append(dict(frame=f,contacts={n:len(trees[names[0]].overlap(trees[n])) for n in names[1:]},joints={side:{b:list(r.matrix_world@r.pose.bones[b+'_'+side].head) for b in ['upperarm','lowerarm','hand']} for side in ['l','r']}))
(out/'diagnosis.json').write_text(json.dumps(report,indent=2))
print('## R28 moving skirt contacts',json.dumps({n:max(x['contacts'][n] for x in report['samples']) for n in names[1:]}),flush=True)
for n,d in report['objects'].items():
 p=np.array([v['co'] for v in d['vertices']]);print('## R28 raw',n,len(p),p.min(axis=0).tolist(),p.max(axis=0).tolist(),d['modifiers'],flush=True)
