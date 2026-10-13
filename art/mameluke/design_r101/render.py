"""Actual saved candidate, fixed source cameras and five complete-idle phases."""
from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import fit_real_wrist as f
c=f.c;S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert c.a.g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1)
sys.path.insert(0,str(H.parent/'design_r93'));import fit
prior=json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'));bank={r['name']:r for r in prior['images']}
out=Path('C:/Users/danjo/Downloads/Mameluke_R101_Sleeve_Fit_Review/final_review');assert not out.exists();out.mkdir()
cfg=fit.old.R/'art/hoplite/sprites/sprite_config.json';assert c.a.g.sha(cfg)=='dbb18422e54d3e1bdd5ab787f5d92490ecab1be20e7f0c5e9605defa970dd087'
cam=fit.setup_render(8);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
jobs=[('arm_side',1),('arm_oblique',1),('grip_detail',1)]+[('grip_detail',phase) for phase in [37,73,109,145]];rows=[]
for name,phase in jobs:
 c.a.frame(phase);shot=bank[name];fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);dest=out/(name+('_f'+str(phase) if phase!=1 else '')+'.png');fit.old.gk.render_png(cam,dest,(900,900));row={'view':name,'frame':phase,'path':str(dest),'sha256':c.a.g.sha(dest),'contact':c.contact()};assert row['contact']['crossing_pairs']==0;rows.append(row);(H/'render_progress.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print('## Saved native proof',name,phase,flush=True)
(H/'render_receipt.json').write_text(json.dumps({'source_scene_sha256':S['scene_sha256'],'lighting_sha256':c.a.g.sha(cfg),'images':rows,'renderer':'Cycles CPU, 8 samples with denoising, original material nodes, exact preceding cameras. No native file overwritten.','author_review':'pending','installed':False},indent=2),encoding='utf-8');assert c.a.g.sha(S['scene'])==S['scene_sha256']
