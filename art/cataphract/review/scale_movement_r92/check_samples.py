"""Independent reopened sample fidelity and loop observations, no rendering."""
from pathlib import Path
import bpy,sys,json,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/rear_trim_r7')]
import gear_kit as gk,common as c
gait=sys.argv[-1];rec=json.loads((H/(gait+'_scene_receipt.json')).read_text());source=np.load(W/(gait+'_source_motion.npz'));raw=np.load(R/rec.get('cloth_raw_file',(W/(gait+'_native_cloak_raw.npz')).relative_to(R).as_posix()))['raw'];start=rec.get('cloth_sample_start',192);bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));s=bpy.context.scene
rig=bpy.data.objects['AnimalArmature'];plume=bpy.data.objects['R50_Physics_Cataphract_Plume'];helm=bpy.data.objects['R92_Cataphract_Helmet'];cape=bpy.data.objects['R92_Cataphract_Native_Cloth_Cloak_R1'];maximum={'horse':0,'cape':0,'plume':0};limits=[]
for i,f in enumerate(range(0,129,2)):
 s.frame_set(f);bpy.context.view_layer.update();M=np.array(helm.matrix_world)@np.array(rec['helmet_mesh_similarity'])@np.linalg.inv(source['helmet'][i]);expected=(np.c_[source['plume_display'][i],np.ones(len(source['plume_display'][i]))]@M.T)[:,:3];actual=gk.world_mesh(plume)[0];assert actual.shape==expected.shape;maximum['plume']=max(maximum['plume'],float(np.max(np.abs(actual-expected))))
 horse=np.array([np.array(rig.matrix_world@b.matrix) for b in rig.pose.bones]);maximum['horse']=max(maximum['horse'],float(np.max(np.abs(horse-source['horse'][i]))))
 # Disable only display thickness/smoothing for the independent raw-cloth check.
 mods=[(m,m.show_viewport,m.show_render) for m in cape.modifiers]
 for m,_,_ in mods:m.show_viewport=m.show_render=False
 bpy.context.view_layer.update();actual=gk.world_mesh(cape)[0];maximum['cape']=max(maximum['cape'],float(np.max(np.abs(actual-raw[start+i]))))
 for m,v,r in mods:m.show_viewport=v;m.show_render=r
assert maximum['horse']<1e-6 and maximum['plume']<3e-6 and maximum['cape']<3e-6,maximum
(H/(gait+'_sample_fidelity.json')).write_text(json.dumps({'scene_sha256':rec['scene_sha256'],'status':'PASS raw sample fidelity only','samples':65,'maximum_errors_m_or_matrix':maximum,'cloth_loop_endpoint_gap_m':float(np.linalg.norm(raw[start+64]-raw[start],axis=1).max()),'limits':'Exact recorded samples do not certify intermediate pose/contacts or visual loop quality. Raw cape tested with display thickness/smoothing disabled; production-material/contact review is separate.'},indent=2)+'\n');print('## R92 reopened sample fidelity',gait,maximum,flush=True)
