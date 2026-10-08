"""Same actual endpoint/surface test on rejected source and saved candidate."""
from pathlib import Path
import bpy,json,numpy as np,hashlib,math,sys
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3];sys.path[:0]=[str(R/'art/cataphract/candidates/rear_trim_r7')]
import common as c
rec=json.loads((H/'scene_receipt.json').read_text());frames=np.arange(1,193.5,.5)
protected={};summary={}
for label,path in [('rejected',rec['source']),('candidate',rec['scene'])]:
 assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==rec['source_sha256' if label=='rejected' else 'sha256']
 bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;o=bpy.data.objects['Cataphract_Lance']
 meshes=[x for x in s.objects if x.type=='MESH' and not x.hide_render and not x.hide_get()];rigs=[x for x in s.objects if x.type=='ARMATURE'];verts=np.array([v.co[:] for v in o.data.vertices]);rows=[];diffs=[]
 assets={'meshes':{x.name:c.mesh_hash(x) for x in s.objects if x.type=='MESH'},'materials':{x.name:c.material_hash(x) for x in bpy.data.materials},'rest_rigs':{x.name:{b.name:np.array(b.matrix_local).tolist() for b in x.data.bones} for x in rigs}}
 if label=='rejected':protected['assets']=assets
 else:assert assets==protected['assets'],'Saved source assets changed'
 for i,f in enumerate(frames):
  s.frame_set(int(f),subframe=float(f)%1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
  hashed={}
  for x in meshes:
   if x==o:continue
   ev=x.evaluated_get(dg);me=ev.to_mesh();co=np.empty((len(me.vertices),3),dtype=np.float32);me.vertices.foreach_get('co',co.ravel());ev.to_mesh_clear()
   hashed[x.name]=hashlib.sha256(co.tobytes()+np.array(ev.matrix_world,dtype=np.float32).tobytes()).hexdigest()
  for x in rigs:hashed['pose:'+x.name]=hashlib.sha256(np.array([b.matrix_basis for b in x.pose.bones],dtype=np.float32).tobytes()).hexdigest()
  if label=='rejected':protected[i]=hashed
  else:diffs.extend([{'frame':float(f),'object':n} for n,v in hashed.items() if protected[i].get(n)!=v])
  m=o.matrix_world;points=verts@np.array(m)[:3,:3].T+np.array(m)[:3,3];butt=np.array(m@Vector((0,0,0)));tip=np.array(m@Vector((0,0,3.3)))
  rows.append({'frame':float(f),'butt':butt.tolist(),'tip':tip.tolist(),'lowest_z':float(points[:,2].min()),'axis_angle_from_ground_deg':math.degrees(math.asin(min(1,abs(float(m.to_3x3().col[2].z))))),'rotation':m.to_quaternion()[:]})
  if i%96==0:print('## saved geometry preservation',label,float(f),len(diffs),flush=True)
 tail=[x for x in rows if x['frame']>=130 and x['frame']<=153]
 angles=[x['axis_angle_from_ground_deg'] for x in rows if 100<=x['frame']<=153];tiptravel=sum(np.linalg.norm(np.array(a['tip'])-b['tip']) for a,b in zip(tail[1:],tail[:-1]));butttravel=sum(np.linalg.norm(np.array(a['butt'])-b['butt']) for a,b in zip(tail[1:],tail[:-1]))
 settled=[x for x in rows if x['frame']>=153];maxdrift=max(np.linalg.norm(np.array(x['tip'])-settled[0]['tip']) for x in settled)
 summary[label]={'rows':rows,'flatness_window':[100,153],'settling_window':[130,153],'late_shaft_angle_max_deg':max(angles),'late_tip_travel_m':float(tiptravel),'late_butt_travel_m':float(butttravel),'final_tip_drift_m':float(maxdrift),'nonpole_geometry_or_rig_differences':diffs,'floor_min_m':min(x['lowest_z'] for x in rows),'settled_flat':bool(max(angles)<.1),'late_tip_travel_under_5mm':bool(tiptravel<.005)}
 if label=='candidate':
  assert not diffs,diffs[:3]
  assert summary[label]['floor_min_m']>=-.002
  assert summary[label]['settled_flat'] and summary[label]['late_tip_travel_under_5mm'],{k:v for k,v in summary[label].items() if k!='rows'}
  assert maxdrift<2e-5
assert not summary['rejected']['settled_flat'] or not summary['rejected']['late_tip_travel_under_5mm'],'Regression must expose rejected motion'
(H/'preservation_and_drop_regression.json').write_text(json.dumps({'candidate_sha256':rec['sha256'],'samples_per_scene':len(frames),'same_test_rejected_red_candidate_green':True,'protected_assets_equal':True,'coverage':'Saved actual193 integers192half phases; all visible nonpole evaluated mesh coordinates/worldmatrices and all local rig poses byte-identical. Full base mesh/UV/weights/materials/rest preserved. Actual pole endpoints/ground/flatness/late travel. Not continuous collision or author/game acceptance.','results':summary},indent=2))
print('## same actual regression RED/GREEN, whole fall protected',flush=True)
