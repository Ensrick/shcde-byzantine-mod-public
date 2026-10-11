"""Fresh uncovered right/back normal-only comparison of frozen shape."""
from pathlib import Path
import bpy,sys,json,numpy as np,hashlib
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent),str(H.parents[1])]
import fit,append_authored_neck,neck_collar_fit,neck_normals
assert hashlib.sha256((H/'neck_collar_fit.py').read_bytes()).hexdigest()=='1519429a37719df989bc548c6b89a284edc3408b7c021c3460c55a9cd26b4f80'
fit.open_source();fit.restore_original_neck_and_skull();append_authored_neck.apply(bpy.data.objects[fit.HEAD],1.49);fit.upright_native_neck(.015);head=bpy.data.objects[fit.HEAD];tor=bpy.data.objects[fit.TORSO];neck_collar_fit.apply(head,tor,fit.head_frame());receipt=neck_normals.apply(head)
for ob in bpy.context.scene.objects:
 if ob.type in ['MESH','CURVE'] and ob not in [head,tor] and ob.name not in ['CC0_Eyes','CC0_Eyebrows']:ob.hide_render=True
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/pose_audit/collar_audit/normals_v2');O.mkdir(parents=True,exist_ok=True);cam=fit.setup_render(10);receipt['renders']=[]
for key,dr in [('right',(1,0,-.05)),('back',(0,-1,-.05))]:
 q=O/(key+'.png');receipt['renders'].append(fit.render(cam,q,dr,.56,(0,-.29,2.07),600));print('## correctednecknormals',key,flush=True)
assert hashlib.sha256(Path(fit.SOURCE['scene']).read_bytes()).hexdigest()==fit.SOURCE['scene_sha256'];(H/'normals_v2_receipt.json').write_text(json.dumps(receipt,separators=(',',':')));print('## NORMALS',receipt['absolute_protected_native_normal_max_error'],receipt['actual_selected_normal_angle_target_max_after'],flush=True)
