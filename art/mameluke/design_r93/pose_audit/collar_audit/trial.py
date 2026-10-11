"""One bounded fitted-source-neck native audition, no saved model."""
from pathlib import Path
import bpy,sys,json,numpy as np,hashlib
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent),str(H.parents[1])]
import fit,append_authored_neck,neck_collar_fit
fit.open_source();fit.restore_original_neck_and_skull();added=append_authored_neck.apply(bpy.data.objects[fit.HEAD],1.49);pose=fit.upright_native_neck(.015)
head=bpy.data.objects[fit.HEAD];tor=bpy.data.objects[fit.TORSO];frame=fit.head_frame()
body_before=neck_collar_fit.world_vertices(tor);receipt=neck_collar_fit.apply(head,tor,frame);assert np.array_equal(body_before,neck_collar_fit.world_vertices(tor));receipt['armor_evaluated_coords_exact_after_local_neck_fit']=True;receipt['native_pose']=pose;receipt['recovered_source']=added
for ob in bpy.context.scene.objects:
 if ob.type in ['MESH','CURVE'] and ob not in [head,tor] and ob.name not in ['CC0_Eyes','CC0_Eyebrows']:ob.hide_render=True
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/pose_audit/collar_audit/trial_v1');O.mkdir(parents=True,exist_ok=True);cam=fit.setup_render(10);receipt['renders']=[]
for key,dr in [('front',(0,1,-.05)),('right',(1,0,-.05)),('back',(0,-1,-.05)),('posterior_quarter',(1,-1,-.05))]:
 q=O/(key+'.png');receipt['renders'].append(fit.render(cam,q,dr,.56,(0,-.29,2.07),600));print('## fittedauthoredneck',key,flush=True)
assert hashlib.sha256(Path(fit.SOURCE['scene']).read_bytes()).hexdigest()==fit.SOURCE['scene_sha256'];(H/'trial_v1_receipt.json').write_text(json.dumps(receipt,separators=(',',':')));print('## FIT',len(receipt['actually_changed_existing_source_vertex_ids']),len(receipt['actually_changed_vertex_ids']),receipt['protected_strong_head_decoded_normal_max_error'],flush=True)
