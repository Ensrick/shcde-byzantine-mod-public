"""Actual saved-candidate production renders; fixed preceding source cameras."""
from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import cuff_fit as f
sys.path.insert(0,str(H.parent/'design_r93'));import fit
S=json.loads((H/'scene_receipt.json').read_text());assert f.c.a.g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);f.c.a.frame(1)
config=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/hoplite/sprites/sprite_config.json');assert f.c.a.g.sha(config)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text())['images']};out=f.O/'review';assert not out.exists();out.mkdir()
cam=fit.setup_render(8);scene=bpy.context.scene;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.cycles.use_denoising=True;scene.render.use_persistent_data=True;rows=[]
shots=[('grip_detail',1,bank['grip_detail']),('arm_oblique',1,bank['arm_oblique']),('arm_side',1,bank['arm_side']),('mounted_quarter',1,{'direction':[-.7,1,-.28],'target':[0,-.3,1.13],'ortho_m':3.3}),('mounted_back',1,{'direction':[0,-1,-.16],'target':[0,-.3,1.13],'ortho_m':3.3}),('grip_mid',73,bank['grip_detail']),('grip_end',145,bank['grip_detail'])]
for name,phase,shot in shots:
 f.c.a.frame(phase);fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);path=out/(name+'.png');fit.old.gk.render_png(cam,path,(900,900));rows.append({'view':name,'frame':phase,'path':str(path),'sha256':f.c.a.g.sha(path),'camera':shot});(H/'render_progress.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print('## actual saved-native view',name,flush=True)
(H/'render_receipt.json').write_text(json.dumps({'scene_sha256':S['scene_sha256'],'images':rows,'config_sha256':f.c.a.g.sha(config),'renderer':'Cycles CPU2 threads,8 samples, original production lights/material nodes; no image reconstruction.','author_review':'pending','installed':False},indent=2),encoding='utf-8')
