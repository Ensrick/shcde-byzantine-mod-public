"""Private anatomical recovery audition; fixed cameras, no native save."""
from pathlib import Path
import json, sys, bpy
H=Path(__file__).resolve().parent
sys.path[:0]=[str(H),str(H/'pose_audit')]
import fit, append_authored_neck
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r93/trial_neck_v1')
assert not O.exists();O.mkdir(parents=True)
rows=[]
def isolate():
    keep={fit.HEAD,'CC0_Eyes','CC0_Eyebrows',fit.TORSO}
    for o in bpy.context.scene.objects:
        if o.type in ['MESH','CURVE']:o.hide_render=o.name not in keep

fit.open_source();isolate();cam=fit.setup_render(10)
rows.append(dict(key='rejected_r92_side',**fit.render(cam,O/'rejected_r92_side.png',(1,0,-.02))))
for seat in [.015,.020]:
    fit.open_source()
    restored=fit.restore_original_neck_and_skull()
    authored=append_authored_neck.apply(bpy.data.objects[fit.HEAD],source_floor=1.49)
    posture=fit.upright_native_neck(seat)
    isolate();cam=fit.setup_render(10)
    key=f'authored_neck_seat_{round(seat*1000)}mm'
    views={'right':(1,0,-.02)}
    if seat==.015:views.update(back=(0,-1,-.02),posterior_quarter=(1,-1,-.02),front=(0,1,-.02))
    for view,d in views.items():
        q=fit.render(cam,O/(key+'_'+view+'.png'),d)
        rows.append(dict(key=key+'_'+view,restored=restored,authored=authored,posture=posture,**q))
        print('## R93 recovered human neck',key,view,flush=True)
assert fit.g.sha(fit.SOURCE['scene'])==fit.SOURCE['scene_sha256']
(H/'trial_neck_receipt.json').write_text(json.dumps(dict(rows=rows,source_sha256=fit.SOURCE['scene_sha256'],scope='Static geometry and native pose audition only; helmet, beard and mail hidden for actual skin/collar proof. No native save, approval or installation.'),indent=2))
