from pathlib import Path
import sys,json
import bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import pose as p
sys.path.insert(0,str(H.parent/'design_r93'));import fit
x=p.open_source();values=p.fit_arm(x)
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r106/probe_e');assert not O.exists();O.mkdir(parents=True)
cam=fit.setup_render(8);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True
views={'quarter':([-.7,1,-.28],[0,-.3,1.13],3.3),'side':([1,0,-.16],[0,-.3,1.15],3.35),'front':([0,1,-.16],[0,-.3,1.15],3.35),'back':([0,-1,-.16],[0,-.3,1.15],3.35),'wrist':([1,.3,-.12],[-.43,-.46,1.74],.8)}
rows=[]
for view,(direction,target,scale) in views.items():
 for t in ([0,1.7,4.8] if view=='quarter' else [0]):
  p.edit(x,1+(t%3.6)*40,t,values);fit.old.gk.aim_camera(cam,target,direction,scale);out=O/(view+'_'+str(t)+'.png');fit.old.gk.render_png(cam,out,(600,600));rows.append({'view':view,'seconds':t,'path':str(out),'sha256':p.a.g.sha(out)})
  print('## probe',view,t,flush=True)
(H/'probe_e.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
