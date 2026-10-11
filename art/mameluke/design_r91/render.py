"""Reopened saved-native review, fixed source framing and sprite lights."""
from pathlib import Path
import bpy,json,sys
from mathutils import Vector
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,idle as old
S=json.loads((H/'scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
# Assert the saved fit is the same operation reviewed in the in-memory trial.
T=json.loads((H/'trial_receipt.json').read_text());assert S['fit']==T['fit']
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,12);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU'
cam=old.gk.ensure_camera('R91 saved upper fit review');rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];target=rig.matrix_world@rig.pose.bones['Head'].head+Vector((0,0,-.015))
O=Path(S['scene']).parent/'native_review';O.mkdir(exist_ok=True);rows=[]
for n,d in [('right',(1,0,-.06)),('left',(-1,0,-.06)),('quarter',(-.7,1,-.20))]:
 old.gk.aim_camera(cam,target,d,.96);p=O/(n+'.png');assert not p.exists();old.gk.render_png(cam,p,(640,640));rows.append(dict(name=n,file=str(p),sha256=g.sha(p),target=list(target),direction=d,ortho=.96));print('## R91 saved native view',n,flush=True)
sys.path.insert(0,str(old.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
B=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text());assert g.sha(rb.MODEL_BLEND)==B['private_bow_source_sha256'] and g.sha(rb.MODEL_DATA)==B['private_bow_data_sha256']
rb.use_model(bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'],'bow','cavalry')
old.gk.aim_camera(cam,(0,-.3,1.13),(-.7,1,-.28),3.3);p=O/'full_mounted.png';assert not p.exists();old.gk.render_png(cam,p,(800,800));rows.append(dict(name='full_mounted',file=str(p),sha256=g.sha(p),target=[0,-.3,1.13],direction=[-.7,1,-.28],ortho=3.3));print('## R91 saved native full mounted',flush=True)
assert g.sha(S['scene'])==S['scene_sha256'] and g.sha(S['source_scene'])==S['source_sha256']
(H/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],rows=rows,method='Saved/reopened native Cycles CPU12 with original hoplite-b sprite lights. Bow detailed render-only source under R74 hashes for full mounted only; not saved to the candidate.',author_review='pending',installed=False),indent=2))
