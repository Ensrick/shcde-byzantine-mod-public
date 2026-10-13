from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert c.a.g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1)
sys.path.insert(0,str(H.parent/'design_r93'));import fit
bank={r['name']:r for r in json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'))['images']}
out=Path('C:/Users/danjo/Downloads/Mameluke_R102_Lamellar_Review');assert not out.exists();out.mkdir();cam=fit.setup_render(8);bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2;bpy.context.scene.cycles.use_denoising=True;bpy.context.scene.render.use_persistent_data=True
rows=[]
for name in ['grip_detail','arm_oblique','arm_side']:
 shot=bank[name];fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);path=out/(name+'.png');fit.old.gk.render_png(cam,path,(900,900));rows.append({'view':name,'path':str(path),'sha256':c.a.g.sha(path)});print('## Lamellar original-camera render',name,flush=True)
(H/'render_receipt.json').write_text(json.dumps({'images':rows,'scene_sha256':S['scene_sha256'],'renderer':'Cycles CPU,8 samples; same original camera and production lights/material nodes.','author_review':'pending','installed':False},indent=2),encoding='utf-8')
