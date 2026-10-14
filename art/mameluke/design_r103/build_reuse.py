"""Current-lamellar local cuff carrier: original hand and full idle protected."""
from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import replace_cuff as r
f=r.f;a=f.c.a
out=f.O/'Mameluke_R103_Lamellar_Local_Fitted_Cuff.blend';assert not out.exists()
f.open_source();protected=a.snapshot();original=bpy.data.objects[f.CUFF]
source_coords=np.array([v.co[:] for v in original.data.vertices],np.float32)
source_groups={g.name:{v.index:q.weight for v in original.data.vertices for q in v.groups if q.group==g.index} for g in original.vertex_groups}
source_polys=[(p.vertices[:],p.material_index,p.use_smooth) for p in original.data.polygons]
source_uv={l.name:[q.uv[:] for q in l.data] for l in original.data.uv_layers}
before=[]
for phase in np.arange(1,145.1,.5):
 a.frame(float(phase));before.append({'frame':float(phase),'poses':{n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones]) for n in [a.ACTOR,a.HORSE]},'gear':{n:np.array(bpy.data.objects[n].matrix_world) for n in [a.SWORD,a.SHIELD]},'hand':a.surface(bpy.data.objects[f.c.common.HAND]),'contact':f.contacts()})
 if (phase-1)%24==0:print('## cuff carrier source',phase,flush=True)
a.frame(1);delta=r.apply();protected['meshes'][f.CUFF]=a.g.geo(original);counts=a.verify_protected(protected)

def structure():
 ob=bpy.data.objects[f.CUFF]
 assert np.array_equal(source_coords,np.array([v.co[:] for v in ob.data.vertices],np.float32))
 assert source_polys==[(p.vertices[:],p.material_index,p.use_smooth) for p in ob.data.polygons]
 assert source_uv=={l.name:[q.uv[:] for q in l.data] for l in ob.data.uv_layers}
 for n,weights in source_groups.items():
  g=ob.vertex_groups[n];assert weights=={v.index:q.weight for v in ob.data.vertices for q in v.groups if q.group==g.index}
 for row in delta['added']:
  assert a.g.geo(bpy.data.objects[row['source']])==row['source_geometry_sha256']

def contacts():
 q,u=f.local(bpy.data.objects[f.c.common.HAND]);tree=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True);rows=[]
 for n in [f.CUFF]+[p['object'] for p in delta['added']]:
  v,t=f.local(bpy.data.objects[n]);pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(tree);station,_=f.c.inside(v);distal=[p for p in pairs if float(station[t[p[0]]].mean())>=0]
  rows.append({'object':n,'triangles':len(t),'hand_triangles':len(u),'crossings':f.c.common.crossing_pairs(v,t,q,u,pairs),'distal_crossings':f.c.common.crossing_pairs(v,t,q,u,distal)})
 return {'layers':rows,'crossings':sum(p['crossings'] for p in rows),'distal_crossings':sum(p['distal_crossings'] for p in rows)}

def check(label):
 rows=[]
 for expected in before:
  a.frame(expected['frame']);p=max(a.err(v,np.array([b.matrix for b in bpy.data.objects[n].pose.bones])) for n,v in expected['poses'].items());g=max(a.err(v,bpy.data.objects[n].matrix_world) for n,v in expected['gear'].items());h=a.err(expected['hand'],a.surface(bpy.data.objects[f.c.common.HAND]));assert max(p,g,h)<2e-5
  contact=contacts();assert contact['crossings']<=expected['contact']['crossings'],('Contact regression',label,expected['contact'],contact)
  rows.append({'frame':expected['frame'],'pose_error':p,'gear_error':g,'original_hand_surface_error_m':h,'source_contact':expected['contact'],'candidate_contact':contact})
  if (expected['frame']-1)%24==0:print('## full cuff carrier check',label,expected['frame'],flush=True)
 structure();a.verify_protected(protected);return rows

candidate=check('candidate');a.frame(1);out.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out));digest=a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));reopened=check('saved/reopened');assert a.g.sha(f.S['scene'])==f.S['scene_sha256']
(H/'reuse_delta.json').write_text(json.dumps(delta,indent=2),encoding='utf-8')
receipt={'scene':str(out),'scene_sha256':digest,'source':{'scene':f.S['scene'],'sha256':f.S['scene_sha256']},'operation':delta['operation'],'lamellar_hidden_vertices':len(delta['lamellar_hidden_vertices']),'new_cuff_parts':delta['added'],'original_raw_bracer_coords_topology_UV_skin_weights_unchanged':True,'hand_raw_geometry_visibility_fingers_pose_unchanged':True,'protected_data':counts,'source_vs_candidate_checks':candidate,'saved_reopened_checks':reopened,'coverage':'Current complete3.6s attentive saber idle;289 half-frame source/candidate phases and289 saved/reopened checks. All actual original hand surfaces and rider/horse poses/gear retained. Broad contacts no increase; other actions/variants and complete garment clearance remain separate.','author_review':'pending','registry_promoted':False,'installed':False}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('## native fitted-cuff saved/reopened',digest,flush=True)
