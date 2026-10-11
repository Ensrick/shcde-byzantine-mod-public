"""Actual native full outfit, eight full-mount and four unobscured rider views."""
from pathlib import Path
import bpy,json,sys,math,importlib,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
sys.path.insert(0,str(old.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
receipt=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'scene_receipt.json'
S=json.loads((H/receipt).read_text());assert old.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
bow=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text());assert old.sha(rb.MODEL_BLEND)==bow['private_bow_source_sha256'] and old.sha(rb.MODEL_DATA)==bow['private_bow_data_sha256'];rb.use_model(bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'],'bow','cavalry')
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());old.rs.setup_render(cfg,12);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=2;cam=old.gk.ensure_camera('R87_Complete_Nordwar_Review');rows=[];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];pose=old.c.rig_hash(rig)
label=Path(S['scene']).stem;quick='--quick' in sys.argv
prior={}
if '--resume' in sys.argv:
 rr=json.loads((H/('render_'+receipt)).read_text(encoding='utf-8'));assert rr['scene_sha256']==S['scene_sha256']
 for row in rr['rows']:assert old.sha(row['file'])==row['sha256'];prior[row['view']]=row
for k in ([1] if quick else range(8)):
 if k in prior:rows.append(prior[k]);print('## kept exact reviewed mounted frame',k,flush=True);continue
 a=math.radians(k*45);d=(math.sin(a),math.cos(a),-.57735);dest=O/label/f'full_{k}.png';old.gk.aim_camera(cam,(-.1,-.35,1.4),d,5.5);old.gk.render_png(cam,dest,(640,640));assert old.c.rig_hash(rig)==pose
 rows.append(dict(view=k,file=str(dest),sha256=old.sha(dest)));print('## R86 full facing',k,flush=True)
# Horse and tack hidden only in memory to show below-head outfit and boots.
for o in s.objects:
 if o.type not in ['MESH','CURVE']:continue
 if o.name.startswith(('Cataphract_R','Kenchoo_','Mameluke_R56_')):o.hide_render=True
for k in ([0,2,4] if quick else [0,2,4,6]):
 if 'rider_'+str(k) in prior:rows.append(prior['rider_'+str(k)]);print('## kept exact reviewed rider frame',k,flush=True);continue
 a=math.radians(k*45);d=(math.sin(a),math.cos(a),-.10);dest=O/label/f'rider_{k}.png';old.gk.aim_camera(cam,(0,-.33,1.63),d,2.45);old.gk.render_png(cam,dest,(640,800));assert old.c.rig_hash(rig)==pose
 rows.append(dict(view='rider_'+str(k),file=str(dest),sha256=old.sha(dest)));print('## R86 unobscured rider',k,flush=True)
assert old.sha(S['scene'])==S['scene_sha256'];(H/('render_'+receipt)).write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],rows=rows,author_review='pending',installed=False,private_bow_in_memory_only=True,isolated_rider_views='Horse/tack visibility changed in memory only. Original saved mounted outfit scene unchanged.'),indent=2))
