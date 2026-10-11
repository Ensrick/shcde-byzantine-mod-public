"""Check actual equipment against the fitted anatomy before native promotion."""
from pathlib import Path
import bpy,sys,json
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H/'pose_audit'),str(H/'pose_audit/collar_audit'),str(H/'head_audit')]
import fit,append_authored_neck,neck_collar_fit,helmet_fit
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/dressed_trial_v1')
assert not O.exists();O.mkdir()
fit.open_source();fit.restore_original_neck_and_skull()
head=bpy.data.objects[fit.HEAD]
append_authored_neck.apply(head,1.49);fit.upright_native_neck(.015)
neck_collar_fit.apply(head,bpy.data.objects[fit.TORSO],fit.head_frame(),.004,.007)
rig=bpy.data.objects[fit.SOURCE['assembly']['actor_rig']]
helmet_fit.pure_uniform_kit(rig,bpy.data.objects[fit.HELMET],bpy.data.objects[fit.WRAP],1.075,.009)
keep={fit.HEAD,fit.HELMET,fit.WRAP,fit.TORSO,'CC0_Eyes','CC0_Eyebrows','Mameluke_CC0_Black_Beard_R11'}
for o in bpy.context.scene.objects:
    if o.type in ['MESH','CURVE']:o.hide_render=o.name not in keep
cam=fit.setup_render(12);rows=[]
for name,d in [('right',(1,0,-.02)),('back',(0,-1,-.02)),('front',(0,1,-.02))]:
    rows.append(dict(key=name,**fit.render(cam,O/(name+'.png'),d,.60,(0,-.315,2.04),640)))
    print('## R93 dressed anatomical audition',name,flush=True)
(H/'dressed_trial_receipt.json').write_text(json.dumps(dict(images=rows,source_sha256=fit.SOURCE['scene_sha256'],scope='Static in-memory equipment check before native save; source neck texture retained, no motion approval.'),indent=2))
