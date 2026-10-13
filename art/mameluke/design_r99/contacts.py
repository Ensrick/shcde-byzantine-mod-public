"""Actual visible scale equipment; fresh saved samples, not copied old passes."""
from pathlib import Path
import json,sys
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import motion as a
sys.path.insert(0,str(a.R/'art/cataphract/review/shield_collision_r71'));from contact_geometry import crossing_pairs
kind=next((x.split('=')[1] for x in sys.argv if x.startswith('kind=')),'idle')
S=json.loads((H/(kind+'_scene_receipt.json')).read_text());assert a.g.sha(S['scene'])==S['scene_sha256']
def geom(ob,selection=None):
 e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
 try:
  m.calc_loop_triangles();names={g.index:g.name for g in ob.vertex_groups}
  a0=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',a0);a0=a0.reshape(-1,3);w=np.array(e.matrix_world);v=a0@w[:3,:3].T+w[:3,3]
  selected={z.index for z in m.vertices if selection(v[z.index],{names[q.group]:q.weight for q in z.groups})} if selection else None
  t=np.array([list(q.vertices) for q in m.loop_triangles if selected is None or all(i in selected for i in q.vertices)],np.int32)
  assert len(t)>50,('Empty actual surface selector',ob.name)
  return v,t
 finally:e.to_mesh_clear()
def pairs(first,second):
 v,t=first;q,u=second
 hits=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True))
 return crossing_pairs(v,t,q,u,hits)
donor={}
if kind=='walk':
 source=json.loads((H.parent/'design_r83/scene_receipt.json').read_text());assert a.g.sha(source['scene'])==source['scene_sha256']
 bpy.ops.wm.open_mainfile(filepath=source['scene'])
 for f in np.arange(1,33.5,.5):
  a.frame(float(f));donor[float(f)]={n:a.surface(bpy.data.objects[n]) for n in S['display_mapping']}
bpy.ops.wm.open_mainfile(filepath=S['scene']);rows=[]
phases=np.arange(1,33.5,.5) if kind=='walk' else np.arange(1,145.1,4.)
for f in phases:
 a.frame(float(f));shield=geom(bpy.data.objects[a.SHIELD]);horse=geom(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'])
 torso=geom(bpy.data.objects[a.TORSO],lambda co,weights:sum(weights.get(n,0) for n in ['pelvis','spine_01','spine_02','spine_03'])>.9)
 row={'frame':float(f),'shield_vs_actual_scale_chest':pairs(shield,torso),'shield_vs_actual_horse':pairs(shield,horse),'walking_garments':{}}
 if kind=='walk':
  legs=geom(bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF'],lambda co,weights:co[2]<.75 and sum(v for n,v in weights.items() if any(t in n for t in ['LowerLeg','FF','UpperLeg','BackLeg']))>.9)
  for n,new in S['display_mapping'].items():
   row['walking_garments'][new]={'source_actual_surface_error_m':a.err(a.surface(bpy.data.objects[new]),donor[float(f)][n]),'lower_leg_surface_crossings':pairs(geom(bpy.data.objects[new]),legs) if 'Underlap' not in new else None}
 row['failed']=bool(row['shield_vs_actual_scale_chest'] or row['shield_vs_actual_horse'] or any(z['source_actual_surface_error_m']>2e-5 or z['lower_leg_surface_crossings'] for z in row['walking_garments'].values()))
 rows.append(row)
 if (f-1)%8==0:print('## saved visible scale contacts',kind,f,'failed',row['failed'],flush=True)
report={'scene_sha256':S['scene_sha256'],'checks':rows,'failed':[r for r in rows if r['failed']],'scope':'Visible current scale chest (>90percent spine/pelvis weighted), full actual horse versus shield; walk also compares all five saved display surfaces against actual approved source at65 whole/half phases, and sewn barding/trim versus horse lower-leg weighted surfaces. No all-pairs containment/continuous-clearance certificate. Original hand/handle contact and neck seam are separate preserved-mount/native anatomy audits.','author_review':'pending','installed':False}
(H/(kind+'_contacts.json')).write_text(json.dumps(report,indent=2));assert not report['failed'],'Actual saved visible equipment contacts failed; preserve before correction'
print('## complete saved scale contacts',kind,len(rows),flush=True)
