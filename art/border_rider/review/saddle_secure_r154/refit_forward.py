"""Replace the H forward band kinks; native cape/rigid pole/actors stay fixed."""
import sys,os,json
from pathlib import Path
import bpy,numpy as np
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/body_sling_r152'),str(R/'art/border_rider/review/equipment_idle_r136')]
import inspect_fitting as read,geometry_reader as geo,body_frame,build_sling as shapes,body_sling_clean as seed,propagate as preserve
row=json.loads((O/'standing_aim_0_build_H.json').read_bytes());src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));ref=np.load(P/'_work/body_reference.npz')['points'];newcape=bpy.data.objects['R154_Cape_Saddle_Contact'];old=bpy.data.objects['R154_sling'];states=[]
def world(ob):return geo.world(newcape if ob.name=='BR_R89_Loop_Fitted_Cloth' else ob)
for j in range(120):
 read.frame(691+j);p,_=geo.world(bpy.data.objects['R154_guide']);axis=p[1]-p[0];rot,off,_=body_frame.fit(ref,geo.world(bpy.data.objects['BR_R89_Chest_Clasp'])[0]);seed.COLLAR_HEIGHTS=(p[0,2]+.22,2.075);q,faces,_,_,_=seed.fit(p[0],axis,rot,off,bpy.data.objects,world,shapes);states.append(q)
 if j%20==0:print('## FORWARD COHERENT BAND',j,flush=True)
old.name='R154_sling_H_kinked_checkpoint';old.hide_render=True;old.visible_camera=False
me=bpy.data.meshes.new('R154_Forward_Coherent_Sling');me.from_pydata(states[0].tolist(),[],faces);me.materials.append(old.data.materials[0]);ob=bpy.data.objects.new('R154_sling',me);bpy.context.scene.collection.objects.link(ob)
for i,p in enumerate(states):
 k=ob.shape_key_add(name='R154_coherent_'+str(i));k.data.foreach_set('co',p.astype(np.float32).ravel());k.interpolation='KEY_LINEAR'
 if i==0:ob.data.shape_keys.use_relative=False
for poly in me.polygons:poly.use_smooth=True
d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys;v.targets[0].data_path='eval_time';d.driver.expression='clock'
assert all(preserve.mesh_digest(bpy.data.objects[n])==h for n,h in row['original_mesh_fingerprints'].items());a=preserve.actions();assert all(a.get(n)==h for n,h in row['original_action_fingerprints'].items())
read.frame(691);bpy.context.preferences.filepaths.save_version=0;dest=O/'_work/Border_Rider_standing_aim_0_Secure_R154I.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);row['previous_candidate']=row['candidate'];row['previous_candidate_sha256']=row['candidate_sha256'];row['candidate']=dest.relative_to(R).as_posix();row['candidate_sha256']=read.sha(dest);row['method']='Secured rigid saddle carry and exact H native cape copy; forward band rebuilt as a coherent full surface fit after H row-projection caused shoulder kinks.'
(O/'standing_aim_0_build_I.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8');print('## SAVED',dest.name,flush=True)
