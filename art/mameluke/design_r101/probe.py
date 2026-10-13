"""Quick native proof before promoting the geometry fit to a saved candidate."""
from pathlib import Path
import sys,json,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import fit_opening as f
c=f.c;c.open_source();delta,original,final=f.apply()
sys.path.insert(0,str(H.parent/'design_r93'));import fit
prior=json.loads((H.parent/'design_r99_arm_closeup_2026-10-13/receipt.json').read_text(encoding='utf-8'));bank={r['name']:r for r in prior['images']}
out=Path('C:/Users/danjo/Downloads/Mameluke_R101_Sleeve_Fit_Review');assert not out.exists();out.mkdir()
cam=fit.setup_render(8);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
rows=[]
for name in ['grip_detail','arm_oblique']:
 shot=bank[name];fit.old.gk.aim_camera(cam,shot['target'],shot['direction'],shot['ortho_m']);dest=out/(name+'.png');fit.old.gk.render_png(cam,dest,(900,900));rows.append({'view':name,'path':str(dest),'sha256':c.a.g.sha(dest)});print('## Native proof',name,flush=True)
(H/'probe_receipt.json').write_text(json.dumps({'images':rows,'contacts':c.contact()},indent=2),encoding='utf-8')
