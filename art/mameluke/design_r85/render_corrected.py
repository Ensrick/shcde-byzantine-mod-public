"""Eight-facing actual native before/after and close torso comparisons."""
from pathlib import Path
import bpy,numpy as np,json,sys,math,importlib
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);sys.path.insert(0,str(H.parent/'design_r74'));import idle as old
sys.path.insert(0,str(old.R/'art/shared_gear/recurve_bow'));import recurve_bow as rb
S=json.loads((H/'corrected_scene_receipt.json').read_text());assert old.sha(S['scene'])==S['scene_sha256']
source_bow=json.loads((H.parent/'design_r74/saber_render_bow_checks.json').read_text());assert old.sha(rb.MODEL_BLEND)==source_bow['private_bow_source_sha256'] and old.sha(rb.MODEL_DATA)==source_bow['private_bow_data_sha256']
for p,h in json.loads((H/'review_dependencies.json').read_text())['files'].items():assert old.sha(p)==h,p
cfg=json.loads((old.R/'art/hoplite/sprites/sprite_config.json').read_text());rows=[r for r in json.loads((H/'failed_trim_review/render_receipt.json').read_text())['rows'] if r['kind']=='lamellar']
for tag,path,sha in [('scale',S['scene'],S['scene_sha256'])]:
 assert old.sha(path)==sha;bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();importlib.reload(rb);rb.use_model(bpy.data.objects['Mameluke_R38_BR_Cavalry_Bow'],'bow','cavalry')
 old.rs.setup_render(cfg,12);old.rs.setup_lights(cfg,'hoplite-b');s.render.threads=2;cam=old.gk.ensure_camera('Mameluke_R85_Scale_Review')
 rigs=[o for o in s.objects if o.type=='ARMATURE'];pose=np.array([o.matrix_world@b.matrix for o in rigs for b in o.pose.bones])
 for v,d in [('front',(0,1,-.14)),('back',(0,-1,-.14))]:
  dest=O/'review'/tag/f'detail_{v}.png';old.gk.aim_camera(cam,(0,-.36,2.08),d,1.4);old.gk.render_png(cam,dest,(640,640));rows.append(dict(kind=tag,view='detail_'+v,file=str(dest),sha256=old.sha(dest)));print('## R85 rendered',tag,'detail',v,flush=True)
 for k in range(8):
  a=math.radians(k*45);d=(math.sin(a),math.cos(a),-.57735);dest=O/'review'/tag/f'view_{k}.png'
  old.gk.aim_camera(cam,(-.1,-.35,1.4),d,5.5);old.gk.render_png(cam,dest,(640,640));bpy.context.view_layer.update();error=old.matrix_error(pose,[o.matrix_world@b.matrix for o in rigs for b in o.pose.bones]);assert error<2e-6
  rows.append(dict(kind=tag,view=k,file=str(dest),sha256=old.sha(dest),render_pose_error=error));print('## R85 rendered',tag,'facing',k,flush=True)
 assert old.sha(path)==sha
(H/'corrected_render_receipt.json').write_text(json.dumps(dict(source_sha256=I['source_sha256'],scene_sha256=S['scene_sha256'],samples=12,resolution=[640,640],rows=rows,private_bow_in_memory_only=True,private_bow_sha256=old.sha(rb.MODEL_BLEND),lights='Original hoplite-b sprite Cycles configuration',author_review='pending',installed=False),indent=2))
print('## R85b corrected scale views complete; original matched lamellar bank reused',flush=True)
