from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'design_r100'));import cuff_layers as c
sys.path.insert(0,str(H.parent/'design_r93'));import fit
S=json.loads((H/'scene_receipt.json').read_text(encoding='utf-8'));assert c.a.g.sha(S['scene'])==S['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=S['scene']);c.a.frame(1)
out=Path('C:/Users/danjo/Downloads/Mameluke_R102_Lamellar_Review');out.mkdir(exist_ok=True);cam=fit.setup_render(8);bpy.context.scene.render.threads_mode='FIXED';bpy.context.scene.render.threads=2;bpy.context.scene.cycles.use_denoising=True;bpy.context.scene.render.use_persistent_data=True
rows=[]
for name,direction in [('mounted_quarter',(-.7,1,-.28)),('mounted_back',(0,-1,-.16))]:
 fit.old.gk.aim_camera(cam,(0,-.3,1.13),direction,3.3);path=out/(name+'.png');assert not path.exists();fit.old.gk.render_png(cam,path,(900,900));rows.append({'view':name,'path':str(path),'sha256':c.a.g.sha(path)});print('## Full lamellar appearance',name,flush=True)
(H/'full_render_receipt.json').write_text(json.dumps({'images':rows,'scene_sha256':S['scene_sha256'],'renderer':'Original production Cycles materials/lights,8 samples; original R88 mounted review cameras.','author_review':'pending','installed':False},indent=2),encoding='utf-8')
