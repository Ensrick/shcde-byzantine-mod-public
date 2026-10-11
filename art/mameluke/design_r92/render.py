"""Fresh saved-native full mounted and unobscured neckline proof."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;sys.path[:0]=[str(H.parent/'design_r88'),str(H.parent/'design_r74')]
import guard as g,idle as old
S=json.loads((H/'scene_receipt.json').read_text());assert g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,12);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=1;s.cycles.device='CPU';cam=old.gk.ensure_camera('R92 saved original body assembly')
O=Path(S['scene']).parent/'native_review';O.mkdir(exist_ok=True);rows=[]
sys.path.insert(0,str(old.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
B=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text());assert g.sha(rb.MODEL_BLEND)==B['private_bow_source_sha256'] and g.sha(rb.MODEL_DATA)==B['private_bow_data_sha256']
rb.use_model(bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'],'bow','cavalry')
old.gk.aim_camera(cam,(0,-.3,1.13),(-.7,1,-.28),3.3);q=O/'full_mounted.png';assert not q.exists();old.gk.render_png(cam,q,(800,800));rows.append(dict(name='full_mounted',file=str(q),sha256=g.sha(q)));print('## R92 saved native full mounted',flush=True)
for o in s.objects:
 if o.type in ['MESH','CURVE']:o.hide_render=o.name not in ['CC0_Head_Only','Mameluke_R88_Cataphract_R83_Full_Original_Torso']
old.gk.aim_camera(cam,(0,-.315,2.04),(1,0,-.08),.54);q=O/'unconcealed_neck.png';assert not q.exists();old.gk.render_png(cam,q,(480,480));rows.append(dict(name='unconcealed_neck',file=str(q),sha256=g.sha(q)));print('## R92 saved native continuous neck proof',flush=True)
assert g.sha(S['scene'])==S['scene_sha256'] and g.sha(S['source_scene'])==S['source_sha256']
(H/'render_receipt.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],rows=rows,method='Saved/reopened native Cycles CPU12, hoplite-b sprite lights; detailed bow render-only source under R74 hashes. Not saved to candidate.',author_review='pending',installed=False),indent=2))
