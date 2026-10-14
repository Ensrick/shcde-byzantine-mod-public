"""Actual altered-surface checks, original motion/hand protection, saved-native gate."""
from pathlib import Path
import sys,json,bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import fit_join as edit
f=edit.f;a=f.c.a
out=f.O/'Mameluke_R103_Lamellar_Wrist_Join.blend';assert not out.exists()
f.open_source();protected=a.snapshot();names=[f.CUFF,edit.COAT];structures={n:f.c.structure(bpy.data.objects[n]) for n in names};original={n:np.array([v.co[:] for v in bpy.data.objects[n].data.vertices],np.float32) for n in names}
modstate={n:[(m.name,m.type,m.show_viewport,m.show_render) for m in bpy.data.objects[n].modifiers] for n in names}
delta=edit.apply();final={n:np.array([v.co[:] for v in bpy.data.objects[n].data.vertices],np.float32) for n in names};scope={}
for n in names:
 ids=set(delta['parts'][n]['changed_vertex_ids']);scope[n]={p.index for p in bpy.data.objects[n].data.polygons if any(i in ids for i in p.vertices)};assert scope[n]
 assert f.c.structure(bpy.data.objects[n])==structures[n]
 assert np.array_equal(original[n][[i for i in range(len(original[n])) if i not in ids]],final[n][[i for i in range(len(original[n])) if i not in ids]])
 bpy.data.objects[n].data.vertices.foreach_set('co',original[n].reshape(-1));bpy.data.objects[n].data.update()
bpy.context.view_layer.update();a.verify_protected(protected)

def attrs(enable):
 for n in names:
  mesh=bpy.data.objects[n].data
  if enable:
   assert 'R103_STABLE_FACE_ID' not in mesh.attributes
   att=mesh.attributes.new('R103_STABLE_FACE_ID','INT','FACE');att.data.foreach_set('value',np.arange(len(mesh.polygons),dtype=np.int32))
  else:mesh.attributes.remove(mesh.attributes['R103_STABLE_FACE_ID'])
  mesh.update()
 bpy.context.view_layer.update()

def contact():
 q,u=f.mesh(bpy.data.objects[f.c.common.HAND]);tree=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True);rows={}
 for n in names:
  ob=bpy.data.objects[n];e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
  try:
   v=np.array([list(e.matrix_world@p.co) for p in m.vertices]);original_face=np.empty(len(m.polygons),np.int32);m.attributes['R103_STABLE_FACE_ID'].data.foreach_get('value',original_face);m.calc_loop_triangles()
   tri=np.array([list(p.vertices) for p in m.loop_triangles if int(original_face[p.polygon_index]) in scope[n]],np.int32);assert len(tri)>20
   pairs=BVHTree.FromPolygons(v.tolist(),tri.tolist(),all_triangles=True).overlap(tree)
   rows[n]={'altered_surface_triangles':len(tri),'whole_actual_mesh_vertices':len(v),'whole_actual_mesh_faces':len(m.polygons),'complete_hand_triangles':len(u),'crossings':f.c.common.crossing_pairs(v,tri,q,u,pairs)}
  finally:e.to_mesh_clear()
 return rows

meta={'source_sha256':f.S['scene_sha256'],'scope_sha256':a.g.digest({n:sorted(ids) for n,ids in scope.items()}),'protected_sha256':a.g.digest(protected),'blender':bpy.app.version_string}
cache=f.O/'source_motion.npz';cachemeta=H/'source_motion_cache.json';baseline=[]
if cache.exists():
 cached=json.loads(cachemeta.read_text(encoding='utf-8'));assert cached['intake']==meta and a.g.sha(cache)==cached['cache_sha256']
 with np.load(cache) as load:values={n:load[n] for n in load.files}
 for i,phase in enumerate(values['phases']):baseline.append({'frame':float(phase),'poses':{n:values['pose_'+n][i] for n in [a.ACTOR,a.HORSE]},'gear':{n:values['gear_'+n][i] for n in [a.SWORD,a.SHIELD]},'hand':values['hand'][i],'contact':cached['contacts'][i]})
 print('## verified immutable-source phase cache',len(baseline),flush=True)
else:
 attrs(True)
 for phase in np.arange(1,145.1,.5):
  a.frame(float(phase));baseline.append({'frame':float(phase),'poses':{n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones]) for n in [a.ACTOR,a.HORSE]},'gear':{n:np.array(bpy.data.objects[n].matrix_world) for n in [a.SWORD,a.SHIELD]},'hand':a.surface(bpy.data.objects[f.c.common.HAND]),'contact':contact()})
  if (phase-1)%24==0:print('## actual source garment surfaces',phase,flush=True)
 attrs(False);a.verify_protected(protected)
 data={'phases':np.array([row['frame'] for row in baseline]),'hand':np.array([row['hand'] for row in baseline])}
 data.update({'pose_'+n:np.array([row['poses'][n] for row in baseline]) for n in [a.ACTOR,a.HORSE]});data.update({'gear_'+n:np.array([row['gear'][n] for row in baseline]) for n in [a.SWORD,a.SHIELD]})
 cache.parent.mkdir(parents=True,exist_ok=True);np.savez_compressed(cache,**data);cachemeta.write_text(json.dumps({'intake':meta,'cache':str(cache),'cache_sha256':a.g.sha(cache),'contacts':[row['contact'] for row in baseline]},indent=2),encoding='utf-8')
a.frame(1)
for n in names:bpy.data.objects[n].data.vertices.foreach_set('co',final[n].reshape(-1));bpy.data.objects[n].data.update()
bpy.context.view_layer.update()
for n in names:protected['meshes'][n]=a.g.geo(bpy.data.objects[n])
counts=a.verify_protected(protected)

def check(label):
 rows=[];attrs(True)
 for expected in baseline:
  a.frame(expected['frame']);pose=max(a.err(v,np.array([b.matrix for b in bpy.data.objects[n].pose.bones])) for n,v in expected['poses'].items());gear=max(a.err(v,bpy.data.objects[n].matrix_world) for n,v in expected['gear'].items());hand=a.err(expected['hand'],a.surface(bpy.data.objects[f.c.common.HAND]));assert max(pose,gear,hand)<2e-5
  actual=contact()
  for n,row in actual.items():
   before=expected['contact'][n];assert row['crossings']<=before['crossings'],('Actual fixed-scope contact regression',label,n,expected['frame'],before,row)
   assert (row['whole_actual_mesh_vertices'],row['whole_actual_mesh_faces'])==(before['whole_actual_mesh_vertices'],before['whole_actual_mesh_faces'])
  rows.append({'frame':expected['frame'],'pose_error':pose,'gear_error':gear,'original_hand_surface_error_m':hand,'source_contact':expected['contact'],'candidate_contact':actual})
  if (expected['frame']-1)%24==0:print('## actual saved-cuff guard',label,expected['frame'],flush=True)
 attrs(False)
 for n in names:
  assert f.c.structure(bpy.data.objects[n])==structures[n]
  assert modstate[n]==[(m.name,m.type,m.show_viewport,m.show_render) for m in bpy.data.objects[n].modifiers]
  assert np.array_equal(final[n],np.array([v.co[:] for v in bpy.data.objects[n].data.vertices],np.float32))
 a.verify_protected(protected);return rows

candidate=check('candidate');a.frame(1);out.parent.mkdir(parents=True,exist_ok=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out));digest=a.g.sha(out)
bpy.ops.wm.open_mainfile(filepath=str(out));reopened=check('saved/reopened');assert a.g.sha(f.S['scene'])==f.S['scene_sha256']
(H/'mesh_delta_final.json').write_text(json.dumps(delta,indent=2),encoding='utf-8')
receipt={'scene':str(out),'scene_sha256':digest,'source':{'scene':f.S['scene'],'sha256':f.S['scene_sha256']},'operation':delta['operation'],'changed_vertices':{n:len(delta['parts'][n]['changed_vertex_ids']) for n in names},'topology_UV_original_skin_weights_modifiers_preserved':True,'original_hand_geometry_visibility_all_fingers_and_grip_preserved':True,'protected_data':counts,'source_vs_candidate_checks':candidate,'saved_reopened_checks':reopened,'coverage':'Current complete3.6s attentive saber idle;289 half-frame source/candidate phases and289 saved/reopened phases. Contacts use every actual polygon incident on changed original vertices and the entire rendered hand mesh, with stable source face IDs through coat masks. No position-dependent contact subset or missing-face pass. Other actions/outfits/variants remain open.','author_review':'pending','registry_promoted':False,'installed':False}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print('## original lamellar saved/reopened',digest,flush=True)
