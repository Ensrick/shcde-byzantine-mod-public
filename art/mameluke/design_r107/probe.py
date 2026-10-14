from pathlib import Path
import sys,json,importlib.util,numpy as np,bpy
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import arm
spec=importlib.util.spec_from_file_location('r106_contacts',H.parent/'design_r106/contacts.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
sys.path.insert(0,str(H.parent/'design_r93'));import fit
x=arm.open_source();scope=c.install_cuff_scope();O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r107/probe_a');assert not O.exists();O.mkdir(parents=True)
views={'quarter':([-.7,1,-.28],[0,-.3,1.13],3.3),'front':([0,1,-.16],[0,-.3,1.15],3.35),'side':([1,0,-.16],[0,-.3,1.15],3.35),'arm':([1,.3,-.12],[-.29,-.25,1.77],.9)}
cam=fit.setup_render(8);s=bpy.context.scene;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True;s.render.use_persistent_data=True;rows=[]
for name,values in [('a',[-25,-18,25,12]),('b',[-25,-22,20,12])]:
 data=arm.set_arm(x,values);data.update({'name':name,'controls':values,'cuff':c.cuff_contacts(scope),'saber':c.saber_contacts(x)});rows.append(data);print('## actual rest arm proof',json.dumps(data),flush=True)
 for view,(direction,target,scale) in views.items():
  fit.old.gk.aim_camera(cam,target,direction,scale);file=O/(name+'_'+view+'.png');fit.old.gk.render_png(cam,file,(640,640))
c.remove_cuff_scope(scope);(H/'probe_a.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
