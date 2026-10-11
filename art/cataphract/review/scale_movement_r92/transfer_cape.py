"""Approved cached cloth dynamics fitted to the approved R90 static drape."""
from pathlib import Path
import bpy,json,sys,numpy as np,shutil
from mathutils import Matrix
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';sys.path[:0]=[str(H),str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
from native_keys import keys
gait=sys.argv[-1];rf=H/(gait+'_scene_receipt.json');rec=json.loads(rf.read_text());p=R/rec['scene'];assert c.sha(p)==rec['scene_sha256'];backup=W/(gait+'_Before_Approved_Cape_Transfer.blend');assert not backup.exists();shutil.copy2(p,backup);(W/(gait+'_before_cape_transfer.json')).write_text(json.dumps(rec,indent=2))
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];source=bpy.data.objects['R50_Physics_Cataphract_Native_Cloth_Cloak_R1'];cape=bpy.data.objects['R92_Cataphract_Native_Cloth_Cloak_R1'];before=set(bpy.data.objects);s.frame_set(0);bpy.context.view_layer.update()
ref=json.loads((H.parent/'horse_scale_r91/scene_receipt.json').read_text());assert c.sha(R/ref['scene'])==ref['scene_sha256']
with bpy.data.libraries.load(str(R/ref['scene']),link=False) as (src,dst):dst.objects=['Cataphract_Native_Cloth_Cloak_R1']
reference=dst.objects[0];s.collection.objects.link(reference);bpy.context.view_layer.update();rr=reference.parent;assert rr.type=='ARMATURE'
def raw(ob):
 mods=[(m,m.show_viewport,m.show_render) for m in ob.modifiers]
 for m,_,_ in mods:m.show_viewport=m.show_render=False
 bpy.context.view_layer.update();q=gk.world_mesh(ob)[0]
 for m,v,r in mods:m.show_viewport=v;m.show_render=r
 assert q.shape==(285,3);return q
chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix;refchest=rr.matrix_world@rr.pose.bones['spine_03'].matrix
q=raw(reference);q=(np.c_[q,np.ones(285)]@np.array(chest@refchest.inverted()).T)[:,:3]
for o in list(bpy.data.objects):
 if o not in before:bpy.data.objects.remove(o,do_unlink=True)
q0=raw(source);local=(q-q0)@np.array(chest.to_3x3().inverted()).T;samples=[];raw_source=[]
for f in range(0,129,2):
 s.frame_set(f);bpy.context.view_layer.update();srcq=raw(source);M=np.array((rig.matrix_world@rig.pose.bones['spine_03'].matrix).to_3x3());raw_source.append(srcq);samples.append(srcq+local@M.T)
samples=np.array(samples);assert np.isfinite(samples).all();seam=float(np.linalg.norm(samples[-1]-samples[0],axis=1).max());assert seam<1e-5,('Transferred source loop not closed',seam)
# Baked positions are already world-space. A live chest parent would transform
# them twice on a gait with rider bounce; roots are carried by the cache itself.
cape.parent=None;cape.matrix_world=Matrix.Identity(4)
keys(cape,samples,list(range(0,129,2)),'R92_Approved_Cape_Dynamics_');cape.data.vertices.foreach_set('co',samples[0].astype(np.float32).ravel());cape.data.update()
for n in ['CC0_Head_Only','CC0_Eyes','CC0_Eyebrows']:
 ob=bpy.data.objects.get(n)
 if ob:
  state=ref['original_states'][n];ob.hide_render=state['hide_render'];ob.hide_viewport=state['hide_viewport'];ob.hide_set(state['hide_render'])
s.frame_set(0);bpy.context.view_layer.update();assert all(c.mesh_hash(bpy.data.objects[n])==v for n,v in rec['all_saved_mesh_hashes'].items() if n!=cape.name)
np.savez_compressed(W/(gait+'_approved_cape_transfer.npz'),raw=samples,source=np.array(raw_source),static_fit=q,offset_chest_local=local)
rec['all_saved_mesh_hashes'][cape.name]=c.mesh_hash(cape);rec['cloth_raw_file']=(W/(gait+'_approved_cape_transfer.npz')).relative_to(R).as_posix();rec['cloth_sample_start']=0;rec['native_cloak_endpoint_gap_m']=seam;rec['cape_solver']='Intermediate full-drape transfer; run cape_root_fit before review. Original topology/UV/material/clasp retained; walking R52 native Cloth/filtering and canter R54 PBD source caches, no new native dynamic solve.';rec['cape_fit_max_m']=float(np.linalg.norm(local,axis=1).max());rec['cape_original_approved_motion_source']=rec['motion_source'];rec['native_dynamic_attempt_status']='Walking native probe REJECTED internally:14cm four-cycle seam; extended warmup still20-46cm aftercycles6-11. Setups/raw/logs preserved; do not promote or repeat for canter.'
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True);rec['scene_sha256']=c.sha(p);rf.write_text(json.dumps(rec,indent=2)+'\n');print('## R92 approved cape transferred',gait,'seam',seam,'fit',rec['cape_fit_max_m'],flush=True)
