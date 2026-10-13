"""Saved cuff candidate, previous exact close cameras, unmodified native materials."""
from pathlib import Path
import sys,json,bpy,numpy as np
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_layers as c
sys.path.insert(0,str(H.parent/'design_r93'));import fit
S=json.loads((H/'lining_v3_scene_receipt.json').read_text(encoding='utf-8'));assert c.a.g.sha(S['scene'])==S['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1)
prior=json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'))
camera_bank={r['name']:r for r in prior['images']}
out=Path('C:/Users/danjo/Downloads/Mameluke_R100_Cuff_Review')/'lining_v3';assert not out.exists();out.mkdir()
cfg=fit.old.R/'art/hoplite/sprites/sprite_config.json'
assert c.a.g.sha(cfg)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
cam=fit.setup_render(8);s=bpy.context.scene;s.cycles.use_denoising=True;s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=2;s.render.use_persistent_data=True
jobs=[('arm_side',1),('arm_oblique',1),('grip_detail',1),('grip_detail',73),('grip_detail',145)]
rows=[]
for view,f in jobs:
 c.a.frame(float(f));shot=camera_bank[view]
 fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);bpy.context.view_layer.update()
 pose={n:np.array([b.matrix for b in bpy.data.objects[n].pose.bones]) for n in [c.a.ACTOR,c.a.HORSE]}
 gear={n:np.array(bpy.data.objects[n].matrix_world) for n in [c.a.SWORD,c.a.SHIELD]}
 dest=out/(view+('_f'+str(f) if f!=1 else '')+'.png');assert not dest.exists()
 fit.old.gk.render_png(cam,dest,(900,900));bpy.context.view_layer.update()
 assert all(c.a.err(v,np.array([b.matrix for b in bpy.data.objects[n].pose.bones]))<2e-5 for n,v in pose.items())
 assert all(c.a.err(v,bpy.data.objects[n].matrix_world)<2e-5 for n,v in gear.items())
 contact=c.contact();assert contact['crossing_pairs']==0
 rows.append({'view':view,'frame':f,'path':str(dest),'sha256':c.a.g.sha(dest),'contact':contact})
 (H/'render_lining_v3_progress.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
 print('## corrected cuff review',view,f,flush=True)
assert c.a.g.sha(S['scene'])==S['scene_sha256'] and c.a.g.sha(c.S['scene'])==c.S['scene_sha256']
(H/'render_lining_v3_receipt.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'baseline_scene_sha256':c.S['scene_sha256'],'same_cameras_as':'../design_r99_arm_closeup_2026-10-13/receipt.json','renderer':'Cycles CPU, 8 samples with denoising, original node materials and production Hoplite-b lighting','images':rows,'native_pose_and_mounts_preserved':True,'source_and_candidate_native_unchanged':True,'author_review':'pending','installed':False},indent=2),encoding='utf-8')
