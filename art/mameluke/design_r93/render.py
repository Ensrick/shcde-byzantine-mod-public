"""Proof from the saved/reopened review native; no edited preview pixels."""
from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import fit
S=json.loads((H/'scene_receipt.json').read_text())
assert fit.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
O=Path(S['scene']).parent/'saved_native_proof'
assert not O.exists();O.mkdir()
visible={o.name:o.hide_render for o in bpy.context.scene.objects}
rows=[]
cam=fit.setup_render(16)
views={'front':(0,1,-.02),'right':(1,0,-.02),'back':(0,-1,-.02),
       'left':(-1,0,-.02),'posterior_quarter':(1,-1,-.02)}
bare={fit.HEAD,'CC0_Eyes','CC0_Eyebrows',fit.TORSO}
dressed=bare|{fit.HELMET,fit.WRAP,'Mameluke_CC0_Black_Beard_R11'}
for kind,keep in [('uncovered',bare),('dressed',dressed)]:
    for o in bpy.context.scene.objects:
        if o.type in ['MESH','CURVE']:o.hide_render=o.name not in keep
    for name,d in views.items():
        q=fit.render(cam,O/(kind+'_'+name+'.png'),d,.72,(0,-.315,2.08),720)
        rows.append(dict(key=kind+'_'+name,camera=dict(direction=list(d),ortho_m=.72,target=[0,-.315,2.08]),**q))
        print('## R93 saved-native proof',kind,name,flush=True)
for o in bpy.context.scene.objects:
    if o.name in visible:o.hide_render=visible[o.name]
for name,d in [('mounted_three_quarter',(-.7,1,-.28)),('mounted_side',(1,0,-.12))]:
    q=fit.render(cam,O/(name+'.png'),d,3.3,(0,-.3,1.13),900)
    rows.append(dict(key=name,camera=dict(direction=list(d),ortho_m=3.3,target=[0,-.3,1.13]),**q))
    print('## R93 saved-native proof',name,flush=True)
assert fit.g.sha(S['scene'])==S['scene_sha256']
(H/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],images=rows,
    scope='Direct native Cycles proof using existing production lights. Diagnostic equipment visibility only; all original geometry/materials retained. Native file unmodified. No sprite or gameplay/motion acceptance.'),indent=2))
